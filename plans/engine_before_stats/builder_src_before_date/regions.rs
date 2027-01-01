//! planner.build_static + export_planner_model.regions/cond_tree: what is placed in every map region,
//! its entrance fight and its access conditions.
use crate::data::msgpack;
use crate::val::{parse, OMap, Val};
use crate::world::*;
use crate::{arr, obj};
use std::collections::{HashMap, HashSet};

pub struct Fight {
    pub n: i64,
    pub kind: String,
    /// item -> [fixed, ranked] of one placement
    pub loot: OMap<i64, [f64; 2]>,
}

pub struct Region {
    pub m: i64,
    pub r: i64,
    pub name: String,
    pub tag: Val,
    pub level: Val,
    pub sub: Val,
    pub limit: Val,
    pub adj: Val,
    pub goddess: i64,
    pub lost: i64,
    pub objs: i64,
    pub loot: OMap<i64, [f64; 2]>,
    pub fights: OMap<i64, Fight>,
    pub ent: i64,
}

type Cells = HashMap<(i64, i64), i64>;

/// work/cfg/unlock/<map>.g.bin: cell -> region (inner cells win over border cells).
fn cells(w: &World, map: i64) -> Cells {
    let p = w.d.path(&format!("work/cfg/unlock/{map}.g.bin"));
    let b = std::fs::read(&p).unwrap_or_else(|e| panic!("cannot read {}: {e}", p.display()));
    let top = msgpack(&b, &mut 0);
    let d = top.at(1);
    let mut cm = Cells::new();
    for pass in 0..2 {
        for kv in d.arr() {
            let reg = kv.at(0).i();
            let (inner, border) = (kv.at(1).at(0), kv.at(1).at(1));
            for c in (if pass == 0 { border } else { inner }).arr() {
                let cell = (c.at(0).i(), c.at(1).i());
                if pass == 0 {
                    cm.entry(cell).or_insert(reg);
                } else {
                    cm.insert(cell, reg);
                }
            }
        }
    }
    cm
}

pub struct Reward {
    pub item: Option<i64>,
    pub value: f64,
    pub ranked: bool,
}

/// planner._ev for one row; None where the row is skipped.
fn reward(r: &Val) -> Reward {
    let mut out = Reward { item: None, value: 0.0, ranked: false };
    if !r.get("item_id").s().is_empty() && r.get("condition").s().is_empty() {
        if let (Ok(p), Ok(c)) = (r.get("prob").s().parse::<f64>(), r.get("count").s().parse::<f64>()) {
            let (lo, hi) = (r.get("roll_min").s(), r.get("roll_max").s());
            let avg = if !lo.is_empty() && !hi.is_empty() {
                (lo.parse::<f64>().unwrap() + hi.parse::<f64>().unwrap()) / 2.0
            } else {
                1.0
            };
            out.item = Some(r.get("item_id").i());
            out.value = p * c * avg;
            out.ranked = r.get("mult").s().contains("subrank:6");
        }
    }
    out
}

fn ev(rows: &[&Reward]) -> OMap<i64, [f64; 2]> {
    let mut out: OMap<i64, [f64; 2]> = OMap::new();
    for r in rows {
        if let Some(item) = r.item {
            out.entry(item, || [0.0, 0.0])[r.ranked as usize] += r.value;
        }
    }
    out
}

/// What one reward rule pays, as `reward` reads a row of it: rows with a condition left out, rank-scaled ones apart.
pub fn rule_rewards(w: &World, rule: &Val) -> Vec<Reward> {
    let mut out = Vec::new();
    for r in w.d.t("TbRewardRuleInfo").by("Id", rule) {
        if r.get("Condition").truthy() { continue; }
        let (weights, scales) = (r.get("WeightList").arr(), r.get("SubRankCountId").arr());
        let total: f64 = weights.iter().map(|x| x.f()).sum();
        for (k, ((i, wt), n)) in r.get("IdList").arr().iter().zip(weights).zip(r.get("CountList").arr()).enumerate() {
            let value = r.get("Percent").f() * wt.f() / total * n.f();
            if value > 0.0 { out.push(Reward { item: Some(i.i()), value, ranked: scales.get(k).is_some_and(|x| x.i() == 6) }); }
        }
    }
    out
}

/// The floors of a ruin (TbRuinInfo), one entry per fight on the way down: (stage, what is taken once it is won). A floor's
/// chests pay; where one thing may be chosen from rules, the first. A floor without monsters belongs to the fight before it.
/// Not counted: the Techniques and Charms to choose from, and gear by rank.
fn ruin_floors(w: &World, ruin: i64) -> Vec<(i64, OMap<i64, [f64; 2]>)> {
    let (ruins, awards) = (w.d.t("TbRuinInfo"), w.d.t("TbAppendEntityAwardInfo"));
    let mut floors: Vec<&Val> = ruins.rows.iter().filter(|r| r.get("Id").i() == ruin).collect();
    floors.sort_by_key(|r| r.get("Layer").i());
    let mut out: Vec<(i64, OMap<i64, [f64; 2]>)> = Vec::new();
    for f in floors {
        let sid = f.get("StageId");
        if w.d.t("TbStageInfo").one("Id", sid.clone()).get("WaveMonsterIds").arr().iter().any(|x| !x.arr().is_empty()) { out.push((sid.i(), OMap::new())); }
        let Some((_, loot)) = out.last_mut() else { continue };
        for placed in w.d.t("TbStagePartInfoAppendEntity").by("Id", sid) {
            for id in placed.get("AppendIdList").arr() {
                let award = awards.one("Id", id.clone());
                let rules = award.get("AwardRuleIdList").arr();
                let rules = if award.get("Type").s() == "Chest" { rules } else { &rules[..rules.len().min(1)] };
                for rule in rules {
                    for (k, v) in ev(&rule_rewards(w, rule).iter().collect::<Vec<_>>()).iter() {
                        let o = loot.entry(*k, || [0.0, 0.0]);
                        o[0] += v[0];
                        o[1] += v[1];
                    }
                }
            }
        }
    }
    out
}

struct Reg {
    level: Val,
    sub: Val,
    adj: Val,
    tag: Val,
    limit: Val,
}

struct Place {
    inst: i64,
    class: i64,
    pos: (i64, i64),
    sid: i64,
}

fn dist2(a: (i64, i64), b: (i64, i64)) -> i64 {
    (a.0 - b.0) * (a.0 - b.0) + (a.1 - b.1) * (a.1 - b.1)
}

/// entrance_sim.entrance_of: the placement the walk meets first.
fn entrance_of<'a>(m: i64, r: i64, regs: &OMap<(i64, i64), Reg>, cm: &Cells, items: &[&'a Place]) -> &'a Place {
    let reg = regs.get(&(m, r)).unwrap();
    let adj: Vec<i64> = reg.adj.arr().iter().map(|a| a.i()).collect();
    let low: Vec<i64> = adj.iter().copied().filter(|a| *a < r).collect();
    let main = low.iter().copied().filter(|a| regs.get(&(m, *a)).unwrap().tag.s() == "Main");
    let prev = main.max().or_else(|| low.iter().copied().max());
    match prev {
        None => {
            // arrival region: start from the far side of the exit
            let next: Vec<(i64, i64)> = cm.iter().filter(|(_, v)| adj.contains(v)).map(|(c, _)| *c).collect();
            if next.is_empty() {
                return items[0];
            }
            let key = |p: &Place| next.iter().map(|c| dist2(p.pos, *c)).min().unwrap();
            let mut best = items[0];
            for p in &items[1..] {
                if key(p) > key(best) {
                    best = p;
                }
            }
            best
        }
        Some(prev) => {
            let border: Vec<(i64, i64)> = cm.iter().filter(|(_, v)| **v == prev).map(|(c, _)| *c).collect();
            assert!(!border.is_empty(), "region {m}:{r}: no cells for region {prev}");
            items
                .iter()
                .copied()
                .min_by_key(|p| (border.iter().map(|c| dist2(p.pos, *c)).min().unwrap(), p.inst))
                .unwrap()
        }
    }
}

/// planner.build_static, computed from the placements (the Python copy of this is cached in data\planner_regions.json).
pub fn build_static(w: &World) -> Vec<Region> { build_static_of(w, &w.maps) }

fn build_static_of(w: &World, maps: &[i64]) -> Vec<Region> {
    let cms: HashMap<i64, Cells> = maps.iter().map(|&m| (m, cells(w, m))).collect();
    let mut caps: HashMap<i64, String> = HashMap::new();
    for r in w.d.csv("data/entities/entity_caps.csv") {
        caps.insert(r.get("class_id").i(), r.get("stage_type").s().to_string());
    }
    let mut byclass: HashMap<i64, Vec<Reward>> = HashMap::new();
    let mut bystage: HashMap<(i64, i64), Vec<Reward>> = HashMap::new();
    for r in w.d.csv("data/entities/entity_rewards.csv") {
        let c = r.get("class_id").i();
        let source = r.get("source").s();
        if source == "class_rule" {
            byclass.entry(c).or_default().push(reward(&r));
        } else if (source == "stage" || source == "stage_monster") && r.get("extra").s().starts_with("stage ") {
            let sid: i64 = r.get("extra").s().split_whitespace().nth(1).unwrap().parse().unwrap();
            bystage.entry((c, sid)).or_default().push(reward(&r));
        }
    }

    // TbMapRegionInfo order by ClassId, Region
    let table = w.d.t("TbMapRegionInfo");
    let mut rows: Vec<&Val> = table.rows.iter().filter(|r| maps.contains(&r.get("ClassId").i())).collect();
    rows.sort_by_key(|r| (r.get("ClassId").i(), r.get("Region").i()));
    let mut regs: OMap<(i64, i64), Reg> = OMap::new();
    for r in rows {
        regs.set(
            (r.get("ClassId").i(), r.get("Region").i()),
            Reg {
                level: r.get("Level").clone(),
                sub: r.get("SubRank").clone(),
                adj: r.get("AdjacentRegions").clone(),
                tag: r.get("RegionTag").clone(),
                limit: r.get("LimitLevel").clone(),
            },
        );
    }

    let mut names: HashMap<(i64, i64), String> = HashMap::new();
    for r in w.d.csv("data/entities/region_requirements.csv") {
        names.insert((r.get("map").i(), r.get("region").i()), r.get("name").s().to_string());
    }
    let mut prog: HashMap<i64, (i64, String)> = HashMap::new();
    for r in &w.d.t("TbEntityExtendParameterInfo").rows {
        let wt = r.get("WorldStageType");
        let wt = if wt.is_null() { "None".to_string() } else { wt.key() };
        prog.insert(r.get("EntityClassId").i(), (r.get("Progress").i(), wt));
    }

    let mut out: OMap<(i64, i64), Region> = OMap::new();
    for (&(m, r), reg) in regs.iter() {
        out.set(
            (m, r),
            Region {
                m,
                r,
                name: names.get(&(m, r)).cloned().unwrap_or_else(|| format!("{m}:{r}")),
                tag: reg.tag.clone(),
                level: reg.level.clone(),
                sub: reg.sub.clone(),
                limit: reg.limit.clone(),
                adj: reg.adj.clone(),
                goddess: 0,
                lost: 0,
                objs: 0,
                loot: OMap::new(),
                fights: OMap::new(),
                ent: 0,
            },
        );
    }

    let mut place: OMap<(i64, i64), Vec<Place>> = OMap::new();
    let text = w.d.text("data/entities/map_instances.jsonl");
    let maps: HashSet<i64> = maps.iter().copied().collect();
    for line in text.lines() {
        if line.is_empty() {
            continue;
        }
        let p = parse(line);
        let (m, c) = (p.get("map").i(), p.get("class").i());
        if !maps.contains(&m) || p.get("pos").is_null() {
            continue;
        }
        let pos_v = p.get("pos").arr();
        if pos_v.len() != 2 || pos_v.iter().any(|x| x.f().fract() != 0.0) {
            continue;
        }
        let pos = (pos_v[0].i(), pos_v[1].i());
        let Some(&reg) = cms[&m].get(&pos) else { continue };
        let nm = p.get("name").s();
        let s = p.get("comps").get("LoStageBehStageComponent");
        let sid_v = s.at(0).at(0);
        let sid = if sid_v.truthy() { sid_v.i() } else { 0 };
        let d = out.entry((m, reg), || panic!("placement in unknown region {m}:{reg}"));
        if c == 6010 || c == 6011 {
            if c == 6010 {
                d.goddess += 1;
            } else {
                d.lost += 1;
            }
            continue;
        }
        let ruin = p.get("comps").get("LoStageBehRuinStageComponent").at(0);
        if !w.parity && ruin.truthy() {
            for (sid, loot) in ruin_floors(w, ruin.i()) {
                let f = d.fights.entry(sid, || Fight { n: 0, kind: "ruin".into(), loot: OMap::new() });
                f.n += 1;
                f.loot = loot;
            }
        }
        let fight = (path_kind(c).is_some() || extra_kind(c).is_some()) && sid != 0;
        let (pr, wt) = prog.get(&c).map(|(a, b)| (*a, b.as_str())).unwrap_or((0, ""));
        let elig = pr > 0 && c != 5011 && !wt.starts_with("Tap"); // the day-1 route walk's rule (Progress > 0)
        let cap = caps.get(&c).map(|s| s.as_str()).unwrap_or("");
        let old = fight
            || ((8000..9000).contains(&c) && ![8601, 8602, 8606].contains(&c) && !(cap.starts_with("Tap") || cap.starts_with("Touch")));
        if !fight && !old && !elig {
            continue;
        }
        let loot = {
            let mut rows: Vec<&Reward> = byclass.get(&c).map(|v| v.iter().collect()).unwrap_or_default();
            if sid != 0 {
                rows.extend(bystage.get(&(c, sid)).into_iter().flatten());
            }
            if fight || old { ev(&rows) } else { OMap::new() }
        };
        if fight {
            let f = d.fights.entry(sid, || Fight {
                n: 0,
                kind: path_kind(c).or_else(|| extra_kind(c)).unwrap().to_string(),
                loot: OMap::new(),
            });
            f.n += 1;
            for (k, v) in loot.iter() {
                *f.loot.entry(*k, || [0.0, 0.0]) = *v; // per placement
            }
            place.entry((m, reg), Vec::new).push(Place { inst: p.get("inst").i(), class: c, pos, sid });
        } else if old {
            d.objs += if nm.contains('公') { 0 } else { 1 }; // public nodes respawn: loot only, no one-time XP
            for (k, v) in loot.iter() {
                let o = d.loot.entry(*k, || [0.0, 0.0]);
                o[0] += v[0];
                o[1] += v[1];
            }
        }
    }
    for (&(m, r), items) in place.iter() {
        let path: Vec<&Place> = items.iter().filter(|p| path_kind(p.class).is_some()).collect();
        if !path.is_empty() && w.maps.contains(&m) {
            let sid = entrance_of(m, r, &regs, &cms[&m], &path).sid;
            out.entry((m, r), || unreachable!()).ent = sid;
        }
    }
    out.vals
}

/// The Python copy's cache (data\planner_regions.json), for data roots without the placement files.
/// Supplements any map in `w.maps` missing from the old cached JSON (e.g. Map 25 Nova) via `build_static` when placements exist.
pub fn from_cache(w: &World) -> Vec<Region> {
    let loot = |v: &Val| {
        let mut m = OMap::new();
        for (k, x) in v.obj() {
            m.set(k.parse().unwrap(), [x.at(0).f(), x.at(1).f()]);
        }
        m
    };
    let mut cached: Vec<Region> = w.d.json("data/planner_regions.json")
        .values()
        .map(|d| {
            let mut fights = OMap::new();
            for (sid, f) in d.get("fights").obj() {
                fights.set(sid.parse().unwrap(), Fight { n: f.get("n").i(), kind: f.get("kind").s().into(), loot: loot(f.get("loot")) });
            }
            Region {
                m: d.get("map").i(),
                r: d.get("r").i(),
                name: d.get("name").s().into(),
                tag: d.get("tag").clone(),
                level: d.get("level").clone(),
                sub: d.get("sub").clone(),
                limit: d.get("limit").clone(),
                adj: d.get("adj").clone(),
                goddess: d.get("goddess").i(),
                lost: d.get("lost").i(),
                objs: d.get("objs").i(),
                loot: loot(d.get("loot")),
                fights,
                ent: d.get("ent").i(),
            }
        })
        .collect();
    if !w.parity {
        let covered: HashSet<i64> = cached.iter().map(|r| r.m).collect();
        let have_placements = w.d.path("data/entities/map_instances.jsonl").exists() && w.d.path("work/cfg/unlock").exists();
        if have_placements && w.maps.iter().any(|m| !covered.contains(m)) {
            for r in build_static(w) {
                if !covered.contains(&r.m) {
                    cached.push(r);
                }
            }
        }
    }
    cached
}

// ---------------------------------------------------------------- access conditions
struct Conds {
    cond: HashMap<i64, Val>,
    or: HashSet<i64>,
}

/// -> {k: level|sub|era|day|region|map|and|or|unknown}; unknown (story keys) never blocks, as planner.py.
fn cond_tree(w: &World, cs: &Conds, c: &Val, cid: Option<i64>, depth: u32) -> Val {
    let mut keys: Vec<&str> = c.obj().iter().map(|(k, _)| k.as_str()).filter(|k| *k != "Jumpable").collect();
    keys.sort();
    if keys.is_empty() || depth > 8 {
        return obj! {"k" => "true"};
    }
    if keys == ["Ids"] {
        let parts: Vec<Val> = c
            .get("Ids")
            .arr()
            .iter()
            .map(|i| match cs.cond.get(&i.i()) {
                Some(x) => cond_tree(w, cs, x, Some(i.i()), depth + 1),
                None => cond_tree(w, cs, &obj! {"missing" => i}, None, depth + 1),
            })
            .collect();
        let or = cid.is_some_and(|id| cs.or.contains(&id));
        return obj! {"k" => if or { "or" } else { "and" }, "parts" => parts};
    }
    if keys == ["Level", "Op"] {
        return obj! {"k" => "level", "op" => c.get("Op"), "v" => c.get("Level")};
    }
    if keys.contains(&"Rank") && keys.contains(&"Days") && matches!(c.get("Rank"), Val::Str(_)) {
        return match w.era_start.get(&c.get("Rank").key()) {
            Some(&day) if day != 0 => obj! {"k" => "day", "v" => Val::Int(day).add(c.get("Days"))},
            _ => obj! {"k" => "false"},
        };
    }
    if keys == ["MapClassId", "Progress", "Region"] || keys == ["MapClassId", "Region"] {
        return obj! {"k" => "region", "m" => c.get("MapClassId"), "r" => c.get("Region")};
    }
    if keys == ["MapClassId"] {
        return if c.get("MapClassId").i() == 10 {
            obj! {"k" => "true"}
        } else {
            obj! {"k" => "map", "m" => c.get("MapClassId")}
        };
    }
    // a story that must have played, placed by `place_stories`
    if keys.contains(&"StoryKey") && (keys.contains(&"Status") || (keys.contains(&"Op") && c.get("Op").s() == ">=")) {
        return obj! {"k" => "story", "key" => c.get("StoryKey")};
    }
    obj! {"k" => "unknown"}
}

/// The area each story plays in (data/story_triggers.csv). A story no table sets shares the area of the one named
/// like it (the talk before a battle and the one after it).
fn story_places(w: &World) -> HashMap<String, (i64, i64)> {
    let num = |t: &str| t.chars().take_while(|c| c.is_ascii_digit()).collect::<String>().parse::<i64>().ok();
    let mut out = HashMap::new();
    for r in w.d.csv("data/story_triggers.csv") {
        let at = r.get("where");
        let at = at.s();
        let map = at.strip_prefix("map ").and_then(num);
        let region = at.split_once(", region ").and_then(|x| num(x.1));
        if let (Some(m), Some(r2)) = (map, region) {
            out.entry(r.get("story").s().to_string()).or_insert((m, r2));
        }
    }
    out
}

fn stem(key: &str) -> &str {
    ["AfterBattle", "BeforeBattle", "Finish", "After", "Before"].iter().find_map(|x| key.strip_suffix(x)).unwrap_or(key)
}

/// Each story lock as an area to clear: where the story plays, or, when the tables give no place (A: it follows play
/// on the way there), the area before the locked one.
fn place_stories(c: &Val, places: &HashMap<String, (i64, i64)>, here: (i64, i64), before: Option<i64>) -> Val {
    match c.get("k").s() {
        "and" | "or" => {
            let parts: Vec<Val> = c.get("parts").arr().iter().map(|x| place_stories(x, places, here, before)).collect();
            obj! {"k" => c.get("k"), "parts" => parts}
        }
        "story" => {
            let key = c.get("key").s();
            let found = places.get(key).copied().or_else(|| places.iter().filter(|x| x.1.0 == here.0 && stem(x.0) == stem(key)).map(|x| *x.1).min());
            match found.filter(|x| *x != here) {
                Some((m, r)) => obj! {"k" => "region", "m" => m, "r" => r},
                None => match before {
                    Some(r) => obj! {"k" => "region", "m" => here.0, "r" => r},
                    None => obj! {"k" => "unknown"},
                },
            }
        }
        _ => c.clone(),
    }
}

/// export_planner_model.regions (with unlocks.region_rows' condition lists).
pub fn regions(w: &World, stat: &[Region]) -> Val {
    let cs = Conds {
        cond: w.d.t("TbConditionInfo").rows.iter().map(|r| (r.get("ClassId").i(), r.get("Condition").clone())).collect(),
        or: w
            .d
            .json("data/entities/composite_types.json")
            .obj()
            .iter()
            .filter(|(_, v)| v.s() == "Or")
            .map(|(k, _)| k.parse().unwrap())
            .collect(),
    };
    let rows: HashMap<(i64, i64), Val> = w
        .d
        .t("TbMapRegionInfo")
        .rows
        .iter()
        .map(|r| ((r.get("ClassId").i(), r.get("Region").i()), r.clone()))
        .collect();
    // a lost goddess statue also adds to one Cart income of its region (GoddessActivePropAwardDict); the last key wins
    let mut statue: HashMap<(i64, i64), Val> = HashMap::new();
    for r in &w.d.t("TbMapRegionInfo").rows {
        for (k, v) in r.get("GoddessActivePropAwardDict").obj() {
            if k != "HangUpExpAddPercent" && k.starts_with("HangUp") {
                let name = k.get("HangUp".len()..k.len().saturating_sub("AddPercent".len())).unwrap_or("").to_string();
                statue.insert((r.get("ClassId").i(), r.get("Region").i()), arr![name, v.f() / 10000.0]);
            }
        }
    }
    let mut order: Vec<&Region> = stat.iter().collect();
    order.sort_by_key(|d| (d.m, d.r));
    let loot = |l: &OMap<i64, [f64; 2]>| -> Val { Val::Arr(l.sorted().iter().map(|(k, v)| arr![**k, v[0], v[1]]).collect()) };
    let places = story_places(w);
    let doors = if w.parity { HashMap::new() } else { barrier_doors(w) };
    Val::Arr(
        order
            .iter()
            .map(|d| {
                let row = &rows[&(d.m, d.r)];
                let mut conds: Vec<Val> = Vec::new();
                let aid = row.get("AccessibleConditionId");
                if aid.truthy() {
                    let c = cs.cond.get(&aid.i()).unwrap_or_else(|| panic!("no condition {}", aid.i()));
                    conds.push(cond_tree(w, &cs, c, Some(aid.i()), 0));
                }
                let lvl = row.get("LimitLevel");
                if lvl.truthy() {
                    conds.push(cond_tree(w, &cs, &obj! {"Level" => lvl, "Op" => ">="}, None, 0));
                }
                let srank = row.get("LimitServerRank");
                if !srank.is_null() && srank.s() != "None" {
                    let off = row.get("LimitServerRankUnlockDayOffset");
                    let off = if off.truthy() { off.clone() } else { Val::Int(0) };
                    let c = obj! {"Rank" => srank, "Days" => off, "IsOnlyRank" => false, "Op" => ">="};
                    conds.push(cond_tree(w, &cs, &c, None, 0));
                }
                let before = d.adj.arr().iter().map(|a| a.i()).filter(|a| *a < d.r).max();
                let conds: Vec<Val> = conds.iter().map(|c| place_stories(c, &places, (d.m, d.r), before)).collect();
                let fights: Vec<Val> = d
                    .fights
                    .iter()
                    .map(|(s, f)| obj! {"sid" => *s, "n" => f.n, "kind" => f.kind.clone(), "loot" => loot(&f.loot)})
                    .collect();
                let mut out = obj! {
                    "map" => d.m, "r" => d.r, "name" => d.name.clone(), "tag" => &d.tag, "level" => &d.level, "sub" => &d.sub,
                    "limit" => &d.limit, "adj" => &d.adj, "goddess" => d.goddess, "lost" => d.lost, "objs" => d.objs,
                    "ent" => d.ent, "loot" => loot(&d.loot), "fights" => fights, "conds" => conds,
                    "cart" => statue.get(&(d.m, d.r)).cloned().unwrap_or_else(|| arr!["", 0i64]),
                };
                if !w.parity {
                    if let Val::Obj(m) = &mut out {
                        m.push(("rcmd".to_string(), crate::fight_rules::recommended(w, row)));
                        m.push(("order".to_string(), row.get("Order").clone()));
                        m.push(("door".to_string(), Val::Float(doors.get(&(d.m, d.r)).copied().unwrap_or(0.0))));
                    }
                }
                out
            })
            .collect(),
    )
}

/// The Power a barrier door asks: the client turns away anyone below it, unless their rank is above the area's
/// (ECStageConCombatRatingView.CheckInteraction). Its number is TbLevelNumber at the area's level, on the curve of the
/// placement or else of the door itself (StageConCombatRatingComponent). Every one stands in the side area it closes off.
fn barrier_doors(w: &World) -> HashMap<(i64, i64), f64> {
    const PART: &str = "StageConCombatRatingComponent";
    let mut out = HashMap::new();
    if !w.d.path("data/entities/map_instances.jsonl").exists() || !w.d.path("work/cfg/unlock").exists() {
        return out;
    }
    let mut own: HashMap<i64, i64> = HashMap::new();
    for line in w.d.text("data/entities/entities.jsonl").lines().filter(|l| l.contains(PART)) {
        let e = parse(line);
        if e.get("in_catalog").truthy() {
            own.insert(e.get("id").i(), e.get("comps").get(PART).at(0).i());
        }
    }
    let curves: HashMap<i64, Val> = w.d.t("TbLevelNumber").rows.iter().map(|r| (r.get("Id").i(), r.get("Nums").clone())).collect();
    let level: HashMap<(i64, i64), i64> =
        w.d.t("TbMapRegionInfo").rows.iter().map(|r| ((r.get("ClassId").i(), r.get("Region").i()), r.get("Level").i())).collect();
    let mut cms: HashMap<i64, Cells> = HashMap::new();
    for line in w.d.text("data/entities/map_instances.jsonl").lines().filter(|l| l.contains(PART)) {
        let p = parse(line);
        let m = p.get("map").i();
        if !w.maps.contains(&m) {
            continue;
        }
        let pos = p.get("pos").arr();
        let Some(&r) = cms.entry(m).or_insert_with(|| cells(w, m)).get(&(pos[0].i(), pos[1].i())) else { continue };
        let set = p.get("comps").get("LoStageConCombatRatingComponent").at(0).i();
        let curve = if set > 0 { set } else { own[&p.get("class").i()] };
        let nums = curves.get(&curve).unwrap_or_else(|| panic!("barrier door in {m}:{r}: no curve {curve}")).arr();
        let asks = nums[(level[&(m, r)].max(0) as usize).min(nums.len() - 1)].f();       // LevelNumberParser.GetNumber
        let had = out.entry((m, r)).or_insert(0.0f64);
        *had = had.max(asks);
    }
    out
}

/// What the areas off the main islands (season islands, towers, underground maps) pay once, in the order they open:
/// {rank, days: server rank and days after it, sub: rank asked, power: for a quick clear, objs, loot: [item, fixed, ranked]}.
/// Dates and Power as `side_statues`; the fights count as won at the Power for a quick clear.
pub fn side_areas(w: &World) -> Val {
    let main: HashSet<i64> = w.maps.iter().copied().collect();
    let table = w.d.t("TbMapRegionInfo");
    let mut rows: Vec<&Val> = table.rows.iter().filter(|r| !main.contains(&r.get("ClassId").i())).collect();
    rows.sort_by_key(|r| (r.get("ClassId").i(), r.get("Region").i()));
    let dated: HashSet<i64> = rows.iter().filter(|r| r.get("LimitServerRank").truthy() && r.get("LimitServerRank").s() != "None").map(|r| r.get("ClassId").i()).collect();
    // a map without a cell file has nothing placed on it either (map 26, only the way to its parts)
    let placed: HashSet<i64> = w.d.text("data/entities/map_instances.jsonl").lines().filter(|l| !l.is_empty()).map(|l| parse(l).get("map").i()).collect();
    let mut maps: Vec<i64> = dated.into_iter().filter(|m| placed.contains(m)).collect();
    maps.sort();
    let found: HashMap<(i64, i64), Region> = build_static_of(w, &maps).into_iter().map(|r| ((r.m, r.r), r)).collect();
    let (mut map, mut open, mut asked): (i64, Option<(String, i64)>, f64) = (-1, None, 0.0);
    let mut out: Vec<(i64, i64, Val)> = Vec::new();
    for r in rows {
        let m = r.get("ClassId").i();
        if m != map { (map, open, asked) = (m, None, 0.0); }
        asked = asked.max(r.get("FastStageCombatRating").f());
        let rank = r.get("LimitServerRank");
        if rank.truthy() && rank.s() != "None" {
            let days = r.get("LimitServerRankUnlockDayOffset");
            let days = if days.truthy() { days.i() } else { 0 };
            let days = open.as_ref().filter(|o| o.0 == rank.s()).map_or(days, |o| o.1.max(days));
            open = Some((rank.s().to_string(), days));
        }
        let (Some((rank, days)), Some(d)) = (&open, found.get(&(m, r.get("Region").i()))) else { continue };
        let mut loot: OMap<i64, [f64; 2]> = OMap::new();
        let mut objs = d.objs;
        for (l, n) in std::iter::once((&d.loot, 1)).chain(d.fights.iter().map(|(_, f)| (&f.loot, f.n))) {
            for (k, v) in l.iter() {
                let o = loot.entry(*k, || [0.0, 0.0]);
                o[0] += v[0] * n as f64;
                o[1] += v[1] * n as f64;
            }
        }
        for (_, f) in d.fights.iter().filter(|(_, f)| f.kind != "ruin") { objs += f.n; }
        if objs == 0 && loot.iter().next().is_none() { continue; }
        let loot = Val::Arr(loot.sorted().iter().map(|(k, v)| arr![**k, v[0], v[1]]).collect());
        out.push((*days, asked as i64, obj! {"map" => m, "rank" => rank.as_str(), "days" => *days, "sub" => r.get("SubRank").clone(), "power" => asked, "objs" => objs, "loot" => loot}));
    }
    out.sort_by_key(|x| (x.0, x.1));
    Val::Arr(out.into_iter().map(|x| x.2).collect())
}

/// Lost Goddess Statues off the main islands (season islands, towers and underground maps), in the order they open:
/// [server rank, days after it, rank asked, Power for a quick clear, Bed EXP share, Cart, Cart share]. A region with no
/// date of its own opens with the one before it, and one without a fight asks what the ones before it asked.
pub fn side_statues(w: &World) -> Val {
    let main: HashSet<i64> = w.maps.iter().copied().collect();
    let table = w.d.t("TbMapRegionInfo");
    let mut rows: Vec<&Val> = table.rows.iter().filter(|r| !main.contains(&r.get("ClassId").i())).collect();
    rows.sort_by_key(|r| (r.get("ClassId").i(), r.get("Region").i()));
    let (mut map, mut open, mut asked): (i64, Option<(String, i64)>, f64) = (-1, None, 0.0);
    let mut out: Vec<(i64, i64, Val)> = Vec::new();
    for r in rows {
        if r.get("ClassId").i() != map {
            map = r.get("ClassId").i();
            (open, asked) = (None, 0.0);
        }
        asked = asked.max(r.get("FastStageCombatRating").f());
        let rank = r.get("LimitServerRank");
        if rank.truthy() && rank.s() != "None" {
            let days = r.get("LimitServerRankUnlockDayOffset");
            let days = if days.truthy() { days.i() } else { 0 };
            // a later region is never open before the one that leads to it
            let days = open.as_ref().filter(|o| o.0 == rank.s()).map_or(days, |o| o.1.max(days));
            open = Some((rank.s().to_string(), days));
        }
        let award = r.get("GoddessActivePropAwardDict");
        let (Some((rank, days)), true) = (&open, award.truthy()) else { continue };
        let (mut exp, mut cart, mut share) = (0.0, String::new(), 0.0);
        for (k, v) in award.obj() {
            if k == "HangUpExpAddPercent" {
                exp = v.f() / 10000.0;
            } else if let Some(name) = k.strip_prefix("HangUp").and_then(|k| k.strip_suffix("AddPercent")) {
                (cart, share) = (name.to_string(), v.f() / 10000.0);
            }
        }
        if exp > 0.0 {
            out.push((*days, asked as i64, arr![rank.as_str(), *days, r.get("SubRank").clone(), asked, exp, cart, share]));
        }
    }
    out.sort_by_key(|x| (x.0, x.1));
    Val::Arr(out.into_iter().map(|x| x.2).collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn side_statues_open_by_day_and_power() {
        let w = World::load(crate::data::Data::new(std::path::PathBuf::from("../..")));
        let all = side_statues(&w);
        let of = |rank: &str| all.arr().iter().filter(|x| x.at(0).s() == rank).cloned().collect::<Vec<_>>();
        let (first, second) = (of("Silver"), of("Gold"));
        assert_eq!((first.len(), second.len()), (38, 101));
        assert!(first.iter().chain(&second).all(|x| (x.at(4).f() - 0.01).abs() < 1e-9));
        assert_eq!((first[0].at(1).i(), first[0].at(2).s(), first[0].at(3).f()), (14, "Silver3", 0.0));
        assert!(first[1..].iter().all(|x| x.at(3).f() > 1e6), "only the landing has no fight before it");
        assert_eq!((second.last().unwrap().at(1).i(), second.last().unwrap().at(3).f()), (58, 76450500.0));
        assert!(second.windows(2).all(|x| x[0].at(1).i() <= x[1].at(1).i()));
    }
}
