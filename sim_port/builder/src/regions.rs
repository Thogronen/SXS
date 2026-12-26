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

struct Reward {
    item: Option<i64>,
    value: f64,
    ranked: bool,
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
pub fn build_static(w: &World) -> Vec<Region> {
    let cms: HashMap<i64, Cells> = w.maps.iter().map(|&m| (m, cells(w, m))).collect();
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
    let mut rows: Vec<&Val> = table.rows.iter().filter(|r| w.maps.contains(&r.get("ClassId").i())).collect();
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
    let maps: HashSet<i64> = w.maps.iter().copied().collect();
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
        if !path.is_empty() {
            let sid = entrance_of(m, r, &regs, &cms[&m], &path).sid;
            out.entry((m, r), || unreachable!()).ent = sid;
        }
    }
    out.vals
}

/// The Python copy's cache (data\planner_regions.json), for data roots without the placement files.
pub fn from_cache(w: &World) -> Vec<Region> {
    let loot = |v: &Val| {
        let mut m = OMap::new();
        for (k, x) in v.obj() {
            m.set(k.parse().unwrap(), [x.at(0).f(), x.at(1).f()]);
        }
        m
    };
    w.d.json("data/planner_regions.json")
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
        .collect()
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
                    }
                }
                out
            })
            .collect(),
    )
}
