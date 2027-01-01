//! Fights (stages, monsters, skills) and the account parts: ranks, curves, gear, classes, companions,
//! the starting kit, rating tables, relics, appearance, seasons.
use crate::regions::Region;
use crate::val::{omap_obj, parse, pysum, OMap, Val};
use crate::world::*;
use crate::{arr, obj};
use std::collections::{BTreeSet, HashMap, HashSet};

// ---------------------------------------------------------------- ranks
pub fn ranks(w: &World) -> Val {
    let subs = subranks();
    let mut caps: HashMap<String, Vec<Vec<Val>>> = HashMap::new();
    for r in &w.d.t("TbSystemLevelLimitInfo").rows {
        let b = r.get("PlayerBlessLevel");
        if !b.is_null() && b.i() == 0 {
            caps.entry(r.get("SubRank").key()).or_default().push(
                ["PlayerLevel", "SkillLevel", "EquipLevel", "PetLevel", "TreasureLevel"].iter().map(|k| r.get(k).clone()).collect(),
            );
        }
    }
    let info = w.d.t("TbPlayerSubRankInfo");
    let xpf = w.level_numbers(2);
    let mult = w.level_numbers(6);
    let scale: HashMap<String, f64> =
        w.d.t("TbFightRankOffsetDamageInfo").rows.iter().map(|r| (r.get("Rank").key(), r.get("DamageScale").f() / 10000.0)).collect();
    let pick = |v: &Val, i: usize| v.arr().get(i).or_else(|| v.arr().last()).unwrap().clone();
    let mut out = Vec::new();
    for (i, s) in subs.iter().enumerate() {
        if s == "None" {
            out.push(obj! {"sub" => s.clone(), "name" => s.clone(), "level_limit" => 0i64, "equip_cap" => 0i64,
                "pet_cap" => 0i64, "era" => 0i64, "rank_scale" => 1.0, "mult" => 1.0, "promo" => Val::Obj(vec![])});
            continue;
        }
        let Some(row) = info.first("SubRank", &Val::from(s.as_str())) else { break };
        let mut c = caps.get(s).cloned().unwrap_or_default();
        c.sort_by_key(|x| x.iter().map(|v| v.i()).collect::<Vec<_>>());
        let top = c.last().cloned().unwrap_or_else(|| {
            vec![row.get("LevelLimit").clone(), Val::Int(0), Val::Int(0), Val::Int(0), Val::Int(0)]
        });
        let promo = or_json(row.get("Items"), "{}");
        let mut p = OMap::new();
        for (k, v) in promo.obj() {
            p.set(k.parse::<i64>().unwrap(), v.clone());
        }
        out.push(obj! {
            "sub" => s.clone(), "name" => rank_name(w, s), "level_limit" => row.get("LevelLimit"),
            "skill_cap" => &top[1], "equip_cap" => &top[2], "pet_cap" => &top[3], "relic_cap" => &top[4],
            "era" => rank_of_sub(i), "rank_scale" => scale.get(&rank_of_name(s)).copied().unwrap_or(0.0),
            "mult" => pick(&mult, i), "xpf" => pick(&xpf, i), "promo" => omap_obj(&p),
        });
    }
    Val::Arr(out)
}

pub fn rank_name(w: &World, sub: &str) -> String {
    if sub == "None" || sub == "Norank" {
        return "No Rank".into();
    }
    if let Some(n) = w.game_name("rank", sub) {
        return n.clone();
    }
    let i = subranks().iter().position(|s| s == sub).unwrap() - 2;
    if i < 21 {
        format!("{} {}", ERA_EN[i / 3], "I".repeat(i % 3 + 1))
    } else {
        format!("{} step {}", ERA_EN[7 + (i - 21) / 3], (i - 21) % 3 + 1)
    }
}

/// battle_sim.rank_scale: "Bronze1" -> "Bronze", "Godtouched1_2" -> "Godtouched1".
pub fn rank_of_name(sub: &str) -> String {
    let trim_digits = |s: &str| s.trim_end_matches(|c: char| c.is_ascii_digit()).to_string();
    let rank = match sub.rsplit_once('_') {
        Some((a, b)) if !b.is_empty() && b.chars().all(|c| c.is_ascii_digit()) => a.to_string(),
        Some(_) => sub.to_string(),
        None => trim_digits(sub),
    };
    if rank == "Godtouched" || rank == "Demigod" {
        sub.split('_').next().unwrap().to_string()
    } else {
        rank
    }
}

// ---------------------------------------------------------------- fights
/// Element a skill's in-game text says it deals: an element, "None" (physical) or "" (no damage named).
pub struct SkillText(HashMap<String, String>);

impl SkillText {
    pub fn load(w: &World) -> SkillText {
        let mut m = HashMap::new();
        for r in w.d.csv("data/strings_en_zh.csv") {
            let key = r.get("key_or_source").s();
            if key.ends_with("_func_desc") {
                m.insert(key.to_string(), element(r.get("english").s()));
            }
        }
        SkillText(m)
    }
    pub fn element(&self, sid: i64) -> String {
        self.0.get(&format!("item_{sid}_func_desc")).cloned().unwrap_or_default()
    }
}

/// re.search(r"\b(Wind|Water|Fire|Light|Dark|Physical)\s+(?:DMG|damage)", text without <tags>, re.I)
fn element(text: &str) -> String {
    let mut plain: Vec<char> = Vec::new();
    let c: Vec<char> = text.chars().collect();
    let mut i = 0;
    while i < c.len() {
        if c[i] == '<' {
            if let Some(n) = c[i..].iter().position(|x| *x == '>') {
                i += n + 1;
                continue;
            }
        }
        plain.push(c[i]);
        i += 1;
    }
    let at = |i: usize, word: &str| {
        word.chars().enumerate().all(|(n, w)| plain.get(i + n).is_some_and(|x| x.to_ascii_lowercase() == w))
    };
    for i in 0..plain.len() {
        if i > 0 && (plain[i - 1].is_alphanumeric() || plain[i - 1] == '_') {
            continue;
        }
        for word in ["Wind", "Water", "Fire", "Light", "Dark", "Physical"] {
            if !at(i, &word.to_ascii_lowercase()) {
                continue;
            }
            let mut j = i + word.len();
            let start = j;
            while plain.get(j).is_some_and(|x| x.is_whitespace()) {
                j += 1;
            }
            if j > start && (at(j, "dmg") || at(j, "damage")) {
                return if word == "Physical" { "None".into() } else { word.into() };
            }
        }
    }
    String::new()
}

pub struct SkillEntry {
    pub fac: Val,
    pub rp: Val,
    pub el: String,
}

pub fn skill_entry(w: &World, text: &SkillText, sid: i64) -> Option<SkillEntry> {
    let ec = w.d.t("TbSkillInfo").first("ClassId", &Val::Int(sid))?.get("EcEntityId").clone();
    let props = w.d.t("TbEntityProp");
    let Some(ent) = props.first("EntityId", &ec) else {
        return Some(SkillEntry { fac: Val::Obj(vec![]), rp: Val::Int(0), el: text.element(sid) });
    };
    let fac = ent.get("PropFactors").obj().iter().filter(|(k, _)| k.starts_with("Skill") || k == "CD").cloned().collect();
    Some(SkillEntry { fac: Val::Obj(fac), rp: ent.get("RankPropId").clone(), el: text.element(sid) })
}

pub struct Fights {
    pub stages: Val,
    pub groups: Val,
    pub skills: Val,
    pub role: Val,
    pub rank_props: Vec<i64>,
}

pub fn fights(w: &World, text: &SkillText, stat: &[Region]) -> Fights {
    let mut sids = BTreeSet::new();
    for d in stat {
        sids.extend(d.fights.keys.iter().copied());
        if d.ent != 0 {
            sids.insert(d.ent);
        }
    }
    let (stage_t, group_t) = (w.d.t("TbStageInfo"), w.d.t("TbMonsterGroupInfo"));
    let mut stages = OMap::new();
    let mut groups: OMap<String, Val> = OMap::new();
    let mut skills: OMap<String, Val> = OMap::new();
    let mut used = HashSet::new();
    let mut rank_props = Vec::new();
    let elements = if w.parity { Default::default() } else { crate::fight_rules::element_statuses(w) };
    for sid in sids {
        let Some(row) = stage_t.first("Id", &Val::Int(sid)) else { continue };
        let (waves, group, add) = (row.get("WaveMonsterIds"), row.get("MonsterGroupNo"), row.get("MonsterLevelAdd"));
        let add = if add.truthy() { add.clone() } else { Val::Int(0) };
        stages.set(sid, obj! {"waves" => waves, "group" => group, "rounds" => row.get("MaxRound"), "add" => add});
        for wave in waves.arr() {
            for mid in wave.arr() {
                let key = format!("{}_{}", mid.key(), group.key());
                if groups.has(&key) {
                    continue;
                }
                let Some(g) = group_t.by("MonsterId", mid).into_iter().find(|g| g.get("GroupNo") == group) else { continue };
                let cfg = g.get("PropCfg");
                let sk = g.get("ActiveSkills");
                used.insert(cfg.get("PropGroupId").i());
                let mut entry = obj! {"skills" => sk, "pg" => cfg.get("PropGroupId"), "factors" => cfg.get("PropFactors")};
                if let (Some(elm), Val::Obj(m)) = (crate::fight_rules::element_taken(w, &elements, g.get("PassiveSkills")), &mut entry) {
                    m.push(("elm".to_string(), elm));
                }
                groups.set(key, entry);
                for s in sk.arr() {
                    if skills.has(&s.key()) {
                        continue;
                    }
                    if let Some(e) = skill_entry(w, text, s.i()) {
                        if e.rp.truthy() {
                            rank_props.push(e.rp.i());
                        }
                        skills.set(s.key(), obj! {"fac" => e.fac, "rp" => e.rp, "el" => e.el});
                    }
                }
            }
        }
    }
    used.insert(1); // the player's own combat constants, one curve per sub rank
    let mut role: OMap<String, Val> = OMap::new();
    for r in &w.d.t("TbRolePropGroupInfo").rows {
        if used.contains(&r.get("ID").i()) {
            role.set(format!("{}|{}", r.get("ID").key(), r.get("SubRank").key()), r.get("LevelPropID").clone());
        }
    }
    Fights { stages: omap_obj(&stages), groups: omap_obj(&groups), skills: omap_obj(&skills), role: omap_obj(&role), rank_props }
}

// ---------------------------------------------------------------- curves
pub fn curves(w: &World, ids: &BTreeSet<i64>) -> Val {
    let mut out = Vec::new();
    for &cid in ids {
        let Some(levels) = w.curves.map.get(&cid) else { continue };
        let props: BTreeSet<&str> = levels.values().flatten().map(|(p, _)| &**p).collect();
        if props.is_empty() {
            continue;
        }
        // the whole curve: Season Levels go on past the last ordinary level (facts FG147)
        let last = *levels.keys().last().unwrap();
        let top = if w.parity { last.min(w.max_lv as i64) } else { last };
        let cols: Vec<(String, Val)> = props
            .iter()
            .map(|p| {
                let col: Vec<Val> = (0..=top)
                    .map(|l| Val::Int(w.curves.row(cid, l).iter().find(|x| &*x.0 == *p).map(|x| x.1).unwrap_or(0)))
                    .collect();
                (p.to_string(), Val::Arr(col))
            })
            .collect();
        out.push((cid.to_string(), Val::Obj(cols)));
    }
    Val::Obj(out)
}

// ---------------------------------------------------------------- gear
fn item_row(w: &World, cid: &Val) -> Option<Val> {
    w.d.t("TbItemInfo").first("ClassId", cid).cloned()
}

pub fn equip(w: &World, cid: i64) -> Val {
    let t = w.d.t("TbEquipInfo");
    let e = t.one("ClassId", cid);
    let item_type = item_row(w, &Val::Int(cid)).unwrap_or_else(|| panic!("equipment {cid} is not an item")).get("ItemType").clone();
    let pool = w.d.t("TbEquipTypeInfo").one("ItemType", item_type).get("OtherPropTypes").clone();
    obj! {"id" => cid, "main" => e.get("MainPropType"), "mc" => e.get("MainPropId"), "sc" => e.get("SecPropId"),
        "secs" => e.get("SecPropTypes"), "weights" => e.get("SecPropWeights"), "pool" => pool, "oc" => e.get("OtherPropId"),
        "bm" => e.get("BlessMainPropId"), "bs" => e.get("BlessSecPropId"), "bo" => e.get("BlessOtherPropId")}
}

/// (ClassId, MainPropId, LevelLimit) of every piece of one item type.
fn pieces_of(w: &World, itype: &str) -> Vec<(i64, i64, i64)> {
    w.d.t("TbEquipInfo")
        .rows
        .iter()
        .filter(|e| item_row(w, e.get("ClassId")).is_some_and(|i| i.get("ItemType").s() == itype))
        .filter(|e| !e.get("MainPropId").is_null())
        .map(|e| (e.get("ClassId").i(), e.get("MainPropId").i(), e.get("LevelLimit").i()))
        .collect()
}

/// The gear type a class wears in each slot, in the order of `GEAR_SLOTS` (T: TbEquipTypeInfo EquipPos, Professions).
/// A first class has no Off-Hand of its own: it counts as the one of the class it promotes to first.
pub fn gear_slots(w: &World, class: &str) -> Vec<String> {
    let own = || GEAR_SLOTS.iter().map(|s| s.to_string()).collect::<Vec<_>>();
    if w.parity { return own(); }
    let (types, profs) = (w.d.t("TbEquipTypeInfo"), w.d.t("TbProfessionBaseInfo"));
    let worn = |class: &str, pos: &str| types.rows.iter()
        .find(|t| t.get("EquipPos").s() == pos && t.get("Professions").arr().iter().any(|p| p.s() == class)).map(|t| t.get("ItemType").s().to_string());
    ["Weapon", "Helmet", "Clothes", "Boot", "SecondWeapon"].iter().map(|pos| worn(class, pos)
        .or_else(|| profs.rows.iter().filter(|r| r.get("PrePro").s() == class).find_map(|r| worn(r.get("Profession").s(), pos)))
        .unwrap_or_else(|| panic!("no {pos} for {class}"))).collect()
}

/// The classes a line ends in whose gear differs from `GEAR_SLOTS` in some slot: the second class of every line.
pub fn other_lines(w: &World) -> Vec<String> {
    if w.parity { return vec![]; }
    let profs = w.d.t("TbProfessionBaseInfo");
    let after = |name: &str| profs.rows.iter().filter(|r| r.get("PrePro").s() == name && r.get("Profession").s() != "None").map(|r| r.get("Profession").s().to_string()).collect::<Vec<_>>();
    after("None").iter().flat_map(|base| after(base)).filter(|c| gear_slots(w, c) != GEAR_SLOTS).collect()
}

/// The piece of type `itype` that stands where `cid` does: same curve, level, cap and quality.
fn twin(w: &World, cid: i64, itype: &str) -> i64 {
    let t = w.d.t("TbEquipInfo");
    let of = |id: i64| { let e = t.one("ClassId", id); (e.get("MainPropId").i(), e.get("Level").i(), e.get("LevelLimit").i(), item_row(w, &Val::Int(id)).unwrap().get("Quality").key()) };
    let want = of(cid);
    if item_row(w, &Val::Int(cid)).unwrap().get("ItemType").s() == itype { return cid; }
    pieces_of(w, itype).iter().map(|p| p.0).filter(|&id| of(id) == want).min().unwrap_or_else(|| panic!("no {itype} like {cid}"))
}

/// Weapon, Helmet, Clothes, Boot on armour curve `mc`, then the Off-Hand on curve mc+500 where one exists.
fn tier_gear(w: &World, mc: i64, slots: &[String]) -> Val {
    let mut out = Vec::new();
    for (n, itype) in slots.iter().enumerate() {
        let curve = if n == 4 { mc + 500 } else { mc };
        match pieces_of(w, itype).iter().filter(|p| p.1 == curve && p.2 > 0).map(|p| p.0).max() {
            Some(c) => out.push(equip(w, c)),
            None if n == 4 => {}
            None => panic!("no {itype} on curve {curve}"),
        }
    }
    Val::Arr(out)
}

/// planner._tier_gear(mc): no level-limit filter, falls back to the nearest lower curve.
fn legacy_gear(w: &World, mc: i64) -> Vec<i64> {
    let picks: Vec<i64> = GEAR_SLOTS[..4]
        .iter()
        .filter_map(|itype| {
            let p = pieces_of(w, itype);
            p.iter()
                .filter(|p| p.1 == mc)
                .map(|p| p.0)
                .max()
                .or_else(|| p.iter().filter(|p| p.1 <= mc).map(|p| (p.1, p.0)).max().map(|x| x.1))
        })
        .collect();
    assert!(picks.len() >= 4, "no full gear set on curve {mc}");
    picks
}

/// (export row with level, cap, quality; item type)
pub fn gear_piece(w: &World, cid: i64) -> (Val, String) {
    let t = w.d.t("TbEquipInfo");
    let e = t.one("ClassId", cid);
    let i = item_row(w, &Val::Int(cid)).unwrap_or_else(|| panic!("equipment {cid} is not an item"));
    let Val::Obj(mut o) = equip(w, cid) else { unreachable!() };
    o.push(("level".into(), e.get("Level").clone()));
    o.push(("cap".into(), e.get("LevelLimit").clone()));
    o.push(("quality".into(), i.get("Quality").clone()));
    o.push(("bless".into(), e.get("BlessLevel").clone()));
    (Val::Obj(o), i.get("ItemType").s().to_string())
}

pub fn gear(w: &World) -> Val {
    let starter: Vec<Val> = STARTER_GEAR.iter().map(|&c| equip(w, c)).collect();
    let route: Vec<Val> = ROUTE_GEAR.iter().map(|&c| equip(w, c)).collect();
    let legacy: Vec<Val> = legacy_gear(w, 1004)
        .into_iter()
        .map(|c| {
            let Val::Obj(mut o) = equip(w, c) else { unreachable!() };
            o.iter_mut().find(|x| x.0 == "oc").unwrap().1 = Val::Int(1100);
            Val::Obj(o)
        })
        .collect();
    let tiers: Vec<(String, Val)> = (1002..1019).step_by(2).map(|mc| (mc.to_string(), tier_gear(w, mc, &gear_slots(w, "Shushi")))).collect();
    // the same for the lines that wear other weapons or Off-Hands
    let by_line: Vec<(String, Val)> = other_lines(w).into_iter().map(|line| {
        let slots = gear_slots(w, &line);
        let like = |ids: &[i64]| Val::Arr(ids.iter().zip(&slots).map(|(&c, t)| equip(w, twin(w, c, t))).collect());
        let tiers: Vec<(String, Val)> = (1002..1019).step_by(2).map(|mc| (mc.to_string(), tier_gear(w, mc, &slots))).collect();
        (line, obj! {"starter" => like(&STARTER_GEAR), "route" => like(&ROUTE_GEAR), "tiers" => Val::Obj(tiers)})
    }).collect();
    let mut out = obj! {"starter" => starter, "route" => route, "legacy" => legacy, "tiers" => Val::Obj(tiers)};
    if let (Val::Obj(o), false) = (&mut out, w.parity) { o.push(("lines".into(), Val::Obj(by_line))); }
    out
}

// ---------------------------------------------------------------- classes, companions, kit
/// (export block, level curves used)
pub fn prof(w: &World) -> (Val, Vec<i64>) {
    let mut m: OMap<String, (Val, Val)> = OMap::new();
    for r in &w.d.t("TbProfessionBaseInfo").rows {
        m.set(r.get("Profession").key(), (r.get("LevelPropId").clone(), r.get("FeatureProps").clone()));
    }
    let mut lps = Vec::new();
    let out = m
        .sorted()
        .into_iter()
        .filter(|(c, _)| c.as_str() != "None")
        .map(|(c, (lp, feat))| {
            lps.push(lp.i());
            (c.clone(), obj! {"level_prop" => lp, "feature" => feat})
        })
        .collect();
    (Val::Obj(out), lps)
}

pub fn partner_stats(w: &World) -> Val {
    let npc = w.d.t("TbNpcInfo");
    let out = DAY1_PARTNERS
        .iter()
        .map(|n| {
            let id = PARTNER_IDS.iter().find(|x| x.0 == *n).unwrap().1;
            let lp = npc.one("Id", id).get("LevelPropId").i();
            let mut levels = vec![Val::Obj(vec![])];
            for lv in 1..101 {
                let stats = w
                    .curves
                    .row(lp, lv)
                    .iter()
                    .filter(|(p, _)| !p.starts_with("Travel"))
                    .map(|(p, raw)| (p.to_string(), Val::Float(w.scaled(p, *raw))))
                    .collect();
                levels.push(Val::Obj(stats));
            }
            (n.to_string(), Val::Arr(levels))
        })
        .collect();
    Val::Obj(out)
}

pub fn resonance(w: &World) -> Val {
    Val::Arr(w.d.t("TbEquipResonanceInfo").rows.iter().map(|r| arr![r.get("EquipCount"), r.get("EquipLevel"), r.get("Effect")]).collect())
}

/// entrance_sim.STARTER + PULLED[0]: (skill, element, hits, area, each)
const KIT: [(i64, &str, i64, i64, bool); 4] =
    [(10000, "Water", 1, 1, false), (10028, "Fire", 1, 3, false), (10035, "Water", 1, 1, false), (10072, "Fire", 3, 3, true)];

pub fn kit(w: &World, text: &SkillText) -> (Val, Vec<i64>) {
    let mut rps = Vec::new();
    let out: Vec<Val> = KIT
        .iter()
        .map(|&(sid, el, hits, area, each)| {
            let e = skill_entry(w, text, sid).unwrap_or_else(|| panic!("no skill {sid}"));
            let quality = w.items.get(&sid).unwrap().quality.clone();
            let start = w
                .d
                .t("TbSkillRankInfo")
                .by("Quality", &quality)
                .iter()
                .map(|r| r.get("Rank").i())
                .min()
                .unwrap();
            if e.rp.truthy() {
                rps.push(e.rp.i());
            }
            obj! {"id" => sid, "el" => el, "start_rank" => start, "fac" => e.fac, "rp" => e.rp,
                "n_hits" => hits, "area" => area, "each" => each}
        })
        .collect();
    (Val::Arr(out), rps)
}

// ---------------------------------------------------------------- rating and relics
pub fn rating_tables(w: &World) -> Val {
    let mut cfg: OMap<String, Val> = OMap::new();
    for r in &w.d.t("TbPropCfgInfo").rows {
        let base = r.get("ScoreBase");
        let base = if base.truthy() { base.clone() } else { Val::Null };
        cfg.set(
            r.get("PropType").key(),
            arr![r.get("Score"), base, r.get("CombatRatingSort"), r.get("Float").truthy(), r.get("IsBattleProp").truthy()],
        );
    }
    let settings = w.d.t("TbGameSettings");
    let s = &settings.rows[0];
    let quality = Val::Obj(crate::table_rules::quality_curves(w).into_iter().map(|(q, c)| (q.to_string(), Val::Int(c))).collect());
    let subrank = Val::Obj(subranks().into_iter().skip(1).enumerate().map(|(i, n)| (n, Val::from(i + 1))).collect());
    obj! {
        "cfg" => omap_obj(&cfg), "rank_score" => s.get("SkillRankScore"), "level_score" => s.get("SkillLevelScore"),
        "rank_factors" => s.get("SkillProfessionRankFactors"), "rank_nums" => w.level_numbers(s.get("SkillRankAttack").i()),
        "slots" => s.get("SkillTypes"), "deduct" => s.get("CombatRatingDeductProps"), "quality" => quality,
        "subrank" => subrank,
    }
}

pub fn relics(w: &World) -> Val {
    let chests = w.d.t("TbChestInfo");
    let mut per_draw: OMap<String, Val> = OMap::new();
    for cid in crate::table_rules::relic_chests(w) {
        for (k, v) in chests.one("ClassId", cid).get("CostItems").obj() {
            per_draw.set(k.clone(), v.clone());
        }
    }
    let quality = |cid: i64| w.items.get(&cid).map(|i| i.quality.clone()).unwrap_or_else(|| Val::from("Blue"));

    let mut odds: OMap<String, OMap<String, Val>> = OMap::new();
    for r in &w.d.t("TbGachaPityProbabilityInfo").rows {
        if r.get("GroupType").s() == "Treasure" && r.get("GachaType").s().to_ascii_lowercase().contains("treasure") {
            odds.entry(r.get("GachaType").key(), OMap::new).set(r.get("Quality").key(), Val::Float(r.get("PityProbability").f() / 10000.0));
        }
    }

    let mut suits: Vec<(Vec<i64>, Val)> = Vec::new();
    for r in &w.d.t("TbTreasureSuitInfo").rows {
        let t = r.get("Treasures").arr();
        if t.len() == 4 {
            suits.push((t.iter().map(|x| x.i()).collect(), quality(t[0].i())));
        }
    }
    let gacha = w.d.t("TbTreasureGachaInfo");
    let mut rows: Vec<&Val> = gacha.rows.iter().collect();
    rows.sort_by_key(|r| r.get("Order").i());
    let pools: Vec<Val> = rows
        .iter()
        .map(|r| {
            let rids: Vec<i64> = r.get("ChestGachaItems").arr().iter().map(|x| x.i()).collect();
            let set: HashSet<i64> = rids.iter().copied().collect();
            let mut q: OMap<String, i64> = OMap::new();
            for &x in &rids {
                *q.entry(quality(x).key(), || 0) += 1;
            }
            let mut s: OMap<String, i64> = OMap::new();
            for (members, qual) in &suits {
                if members.iter().all(|m| set.contains(m)) {
                    *s.entry(qual.key(), || 0) += 1;
                }
            }
            obj! {"gacha_id" => r.get("ChestGachaId").i(), "order" => r.get("Order").i(), "map_id" => r.get("MapClassId").i(),
                "q_counts" => omap_obj(&q), "s_counts" => omap_obj(&s)}
        })
        .collect();

    let treasures = w.d.t("TbTreasureInfo");
    let mut hits: OMap<String, i64> = OMap::new();
    for r in &treasures.rows {
        for col in ["LevelPropTypes", "StarPropTypes"] {
            for p in r.get(col).arr() {
                *hits.entry(p.key(), || 0) += 1;
            }
        }
    }
    let n = treasures.rows.len().max(1) as f64;
    let share = Val::Obj(hits.iter().map(|(p, c)| (p.clone(), Val::Float(*c as f64 / n))).collect());

    let levels = w.d.t("TbTreasureLevelInfo");
    let mut rows: Vec<&Val> = levels.rows.iter().collect();
    rows.sort_by_key(|r| r.get("Level").i());
    let costs: Vec<Val> = rows
        .iter()
        .map(|r| {
            let mats = r.get("Materials").obj().iter().map(|(k, v)| (k.clone(), Val::Int(v.i()))).collect();
            arr![r.get("Level").i(), Val::Obj(mats)]
        })
        .collect();

    // A relic of one colour bought outright (the Mysterious Merchant): counted as a badge of its own that draws exactly that.
    // 99902..99904 are not item ids in the game.
    if !w.parity {
        for (id, kind, quality) in [("99902", "PurpleRelic", "Purple"), ("99903", "OrangeRelic", "Orange"), ("99904", "GoldRelic", "Gold")] {
            per_draw.set(id.to_string(), Val::Int(1));
            odds.entry(kind.to_string(), OMap::new).set(quality.to_string(), Val::Float(1.0));
        }
    }
    let odds = Val::Obj(odds.iter().map(|(k, v)| (k.clone(), omap_obj(v))).collect());
    obj! {"badges_per_draw" => omap_obj(&per_draw), "odds" => odds, "pools" => pools, "level_costs" => costs, "prop_share" => share}
}

// ---------------------------------------------------------------- classes, appearance, seasons
pub fn class_data(w: &World) -> Val {
    let (costs, profs) = (w.d.t("TbProfessionLevelCostInfo"), w.d.t("TbProfessionBaseInfo"));
    let mut out: Vec<(String, Val)> = Vec::new();
    let level_costs = |name: &str, top: i64| -> Val {
        let mut rows = costs.by("Profession", &Val::from(name));
        rows.sort_by_key(|r| r.get("Level").i());
        Val::Arr(rows.iter().filter(|r| r.get("Level").i() <= top).map(|r| arr![r.get("Level"), pysum(r.get("UpgradeCost").values())]).collect())
    };
    let pool = |name: &str| { let p = profs.one("Profession", name).get("Skills"); p.arr().len().max(p.obj().len()) };
    let gate = |name: &str| { let g = profs.one("Profession", name).get("PromoteConditon"); arr![g.get("ProfessionLevel"), g.get("TotalProfessionLevel")] };
    // the Mage-line blocks the Python exporter wrote
    for name in ["Fashi", "Shushi"] {
        out.push((name.into(), obj! {"cost" => level_costs(name, 130), "pool" => pool(name)}));
    }
    out.push(("gate2".into(), gate("Shushi")));
    out.push(("gate3".into(), gate("Modaoshi")));
    if w.parity { return Val::Obj(out); }
    // every line: the class each one promotes from (T: TbProfessionBaseInfo.PrePro), what it asks and where its tutor is
    let names: HashMap<String, String> = w.d.csv("data/game_names.csv").iter().filter(|r| r.get("source_key").s().starts_with("profession_name_"))
        .map(|r| (r.get("file_name").s().to_string(), r.get("game_name").s().to_string())).collect();
    let after = |name: &str| -> Vec<String> {
        profs.rows.iter().filter(|r| r.get("PrePro").s() == name && r.get("Profession").s() != "None").map(|r| r.get("Profession").s().to_string()).collect()
    };
    let num = |t: &str| t.chars().take_while(|c| c.is_ascii_digit()).collect::<String>().parse::<i64>().ok();
    // the tutor stands on TbNpcInfo.MapGroupId; the area is in data/story_triggers.csv where the meeting is scripted
    let tutor = |name: &str| -> Val {
        let id = profs.one("Profession", name).get("NpcId").i();
        if id == 0 { return Val::Arr(vec![]); }
        let map = w.d.t("TbNpcInfo").one("Id", id).get("MapGroupId").i();
        let npc = format!("entity_{id}_name");
        let region = w.d.csv("data/story_triggers.csv").iter().filter(|r| r.get("how").s().contains(&npc)).filter_map(|r| {
            let at = r.get("where");
            let at = at.s();
            (at.strip_prefix("map ").and_then(num)? == map).then(|| at.split_once(", region ").and_then(|x| num(x.1))).flatten()
        }).min();
        arr![map, region.unwrap_or(0)]
    };
    let mut lines: Vec<(String, Val)> = Vec::new();
    for base in after("None") {
        for second in after(&base) {
            let mut chain = vec![base.clone(), second.clone()];
            while let Some(next) = after(chain.last().unwrap()).into_iter().next() { chain.push(next); }
            let steps = chain.iter().map(|n| obj! {
                "id" => n.clone(), "name" => names.get(n).cloned().unwrap_or_else(|| "next".into()),
                "cost" => level_costs(n, i64::MAX), "pool" => pool(n), "gate" => gate(n), "tutor" => tutor(n)}).collect();
            lines.push((second, Val::Arr(steps)));
        }
    }
    out.push(("lines".into(), Val::Obj(lines)));
    Val::Obj(out)
}

pub fn appearance(w: &World) -> Val {
    let mut lv: HashMap<i64, Val> = HashMap::new();
    for r in &w.d.t("TbAppearancePropInfo").rows {
        lv.insert(r.get("Level").i(), r.get("Attribuate").clone());
    }
    let exp = w.level_exp(6);
    let exp: Vec<Val> = exp.arr().iter().take(lv.len() + 1).cloned().collect();
    let top = *lv.keys().max().unwrap();
    let attr: Vec<Val> = (0..=top).map(|i| lv.get(&i).cloned().unwrap_or_else(|| parse("{}"))).collect();
    obj! {"exp" => exp, "attr" => attr}
}

/// Appearance exp a first copy of each cosmetic adds.
pub fn appearance_items(w: &World) -> Val {
    let items = w.d.t("TbItemInfo");
    let mut out: OMap<String, Val> = OMap::new();
    for r in &w.d.t("TbFashionExpGroupInfo").rows {
        let (quals, exps) = (r.get("FashionQualityList").arr(), r.get("FashionExpList").arr());
        let exp: HashMap<String, Val> = quals.iter().zip(exps).map(|(q, e)| (q.key(), e.clone())).collect();
        for t in r.get("FashionItemTypeList").arr() {
            for i in items.by("ItemType", t) {
                let q = i.get("Quality");
                if !q.is_null() {
                    if let Some(e) = exp.get(&q.key()) {
                        out.set(i.get("ClassId").key(), e.clone());
                    }
                }
            }
        }
    }
    omap_obj(&out)
}

/// [[cumulative affinity, sub-rank needed]] by companion level (Killian's curve).
pub fn friendship(w: &World) -> Val {
    let nid = PARTNER_IDS.iter().find(|x| x.0 == "Killian").unwrap().1;
    let t = w.d.t("TbNpcFriendshipLevelInfo");
    let mut rows = t.by("Id", &Val::Int(nid));
    rows.sort_by_key(|r| r.get("Level").i());
    Val::Arr(rows.iter().map(|r| arr![r.get("FriendshipExp"), r.get("SubRankLimit")]).collect())
}

pub struct Season {
    pub season: i64,
    pub rank: String,
    pub out: Val,
}

/// Season levels: XP and more levels past the top sub-rank's cap of the era, converted at season end.
pub fn seasons(w: &World) -> Vec<Season> {
    let cfg = w.d.t("TbAstrologicalSeasonConfig");
    let mut rows: Vec<&Val> = cfg.rows.iter().collect();
    rows.sort_by_key(|r| r.get("Season").i());
    let (bless, cost_t, caps_t) =
        (w.d.t("TbLevelBlessInfo"), w.d.t("TbSkillSlotUpgradeBlessInfo"), w.d.t("TbSystemLevelLimitInfo"));
    rows.iter()
        .map(|r| {
            let rank = r.get("Rank").key();
            let by_level = |t: &crate::data::Table| {
                let mut v: Vec<Val> = t.by("Rank", &Val::from(rank.as_str())).into_iter().cloned().collect();
                v.sort_by_key(|x| x.get("BlessLevel").i());
                v
            };
            let exp: Vec<Val> = by_level(&bless).iter().map(|x| x.get("Exp").clone()).collect();
            let skill_cost: Vec<Val> = by_level(&cost_t).iter().map(|x| pysum(x.get("LevelCostItems").values())).collect();
            // the last sub-rank: "Angel" -> "Angel3", "Godtouched1" -> "Godtouched1_3" (the older Python list had "Godtouched13")
            let step = if !w.parity && rank.ends_with(|c: char| c.is_ascii_digit()) { "_" } else { "" };
            let sub = format!("{rank}{step}3");
            let level_count = exp.len() as i64;
            let mut caps: HashMap<i64, Val> = HashMap::new();
            for x in caps_t.by("SubRank", &Val::from(sub.as_str())) {
                caps.insert(x.get("PlayerBlessLevel").i(), x.get("SkillBlessLevel").clone());
            }
            let skill_cap: Vec<Val> =
                (0..=exp.len() as i64).map(|i| caps.get(&i).cloned().unwrap_or(Val::Int(0))).collect();
            let score = obj! {"player" => r.get("BlessPlayerLevelScoreRate"), "equip" => r.get("BlessEquipLevelScoreRate"),
                "skill" => r.get("BlessSkillLevelScoreRate"), "pet" => r.get("BlessPetLevelScoreRate"),
                "relic" => r.get("BlessTreasureLevelScoreRate")};
            let mut out = obj! {"season" => r.get("Season"), "rank" => rank.clone(), "sub" => sub.clone(),
                "base" => r.get("BaseBlessAwardCount"), "exp" => exp, "skill_cost" => skill_cost,
                "skill_cap" => skill_cap, "score" => score};
            // the other season level types, by season level like skill_cost and skill_cap (not in the Python exporter)
            if !w.parity {
                let cap = |col: &str| -> Val {
                    let by: HashMap<i64, Val> = caps_t
                        .by("SubRank", &Val::from(sub.as_str()))
                        .iter()
                        .map(|x| (x.get("PlayerBlessLevel").i(), x.get(col).clone()))
                        .collect();
                    Val::Arr((0..=level_count).map(|i| by.get(&i).cloned().unwrap_or(Val::Int(0))).collect())
                };
                let gear = by_level(&w.d.t("TbEquipUpgradeBlessMatInfo"));
                let relic = by_level(&w.d.t("TbTreasureBlessInfo"));
                let pet = by_level(&w.d.t("TbPetUpgradeBlessInfo"));
                let column = |rows: &[Val], col: &str| Val::Arr(rows.iter().map(|x| x.get(col).clone()).collect());
                if let Val::Obj(m) = &mut out {
                    let mut put = |k: &str, v: Val| m.push((k.to_string(), v));
                    put("equip_cost", column(&gear, "Items"));
                    put("equip_poses", gear.first().map(|x| x.get("EquipPoses").clone()).unwrap_or(Val::Arr(vec![])));
                    put("equip_cap", cap("EquipBlessLevel"));
                    put("relic_cost", column(&relic, "LevelCostItems"));
                    put("relic_cap", cap("TreasureBlessLevel"));
                    put("pet_exp", column(&pet, "Exp"));
                    put("pet_cap", cap("PetBlessLevel"));
                    put("star_divisor", r.get("SourceStarRateMatrial").clone());
                }
            }
            Season {
                season: r.get("Season").i(),
                rank: rank.clone(),
                out,
            }
        })
        .collect()
}
