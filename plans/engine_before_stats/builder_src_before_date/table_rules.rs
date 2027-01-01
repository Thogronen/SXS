//! `table_rules`: values the planner used to type (export_planner_model.py table_rules).
use crate::val::{omap_obj, OMap, Val};
use crate::world::*;
use crate::{arr, obj};
use std::collections::{BTreeMap, BTreeSet, HashMap};

pub fn table_rules(w: &World) -> Val {
    let d = &w.d;
    // object XP: reward rule 1; the planner multiplies it by ranks[].xpf
    let object_xp = d.t("TbRewardRuleInfo").one("Id", 1i64).get("CountList").at(0).clone();

    // props with a ScoreLevelGroupId are multiplied by a level number (CalcCombatRatingByProps)
    let mut props = Vec::new();
    let mut ids = BTreeSet::new();
    for r in &d.t("TbPropCfgInfo").rows {
        if r.get("ScoreLevelGroupId").i() > 0 {
            props.push(r.get("PropType").s().to_string());
            ids.insert(r.get("ScoreLevelGroupId").i());
        }
    }
    props.sort();
    assert_eq!(ids.len(), 1, "more than one score level group: {ids:?}");
    let group_id = *ids.iter().next().unwrap();
    let mut group: HashMap<String, i64> = HashMap::new();
    for r in &d.t("TbScoreLevelGroupInfo").rows {
        if r.get("ID").i() == group_id {
            group.insert(r.get("SubRank").key(), r.get("LevelNumberID").i());
        }
    }
    let by_rank: Vec<i64> = subranks().iter().map(|s| group.get(s).copied().unwrap_or(0)).collect();
    let used: BTreeSet<i64> = by_rank.iter().copied().filter(|&i| i != 0).collect();
    let nums = Val::Obj(used.iter().map(|&i| (i.to_string(), Val::Arr(w.level_numbers(i).arr().iter().take(if w.parity { w.max_lv + 1 } else { usize::MAX }).cloned().collect()))).collect());
    let score_scale = obj! {"props" => props, "by_rank" => by_rank, "nums" => nums};

    let settings = d.t("TbGameSettings");
    let setting = settings.rows[0].get("PetSetting");
    let mut orig: BTreeMap<String, i64> = BTreeMap::new();
    for r in &d.t("TbSkillRankInfo").rows {
        let rank = r.get("Rank").i();
        let e = orig.entry(r.get("Quality").key()).or_insert(rank);
        *e = (*e).min(rank);
    }
    let quality = |item: &Val, up: &Val| -> String {
        let k = item.key();
        if up.has(&k) && up.get(&k).truthy() {
            up.get(&k).key()
        } else {
            w.items.iter().find(|(id, _)| id.to_string() == k).unwrap_or_else(|| panic!("no item {k}")).1.quality.key()
        }
    };
    let skill_at = |line: i64, q: &str| -> Val { w.level_numbers(line).at(orig[q] as usize).clone() };
    let mut pets = d.t("TbPetInfo").rows.clone();
    pets.sort_by_key(|r| r.get("ClassId").i());
    let mut skills: OMap<String, Val> = OMap::new();
    for p in &pets {
        let curve = p.get("LevelPropId").get("0").key();
        if skills.keys.contains(&curve) {
            continue;
        }
        // by phase, a later row replacing an earlier one in place
        let mut evo: OMap<String, &Val> = OMap::new();
        let table = d.t("TbPetEvolutionInfo");
        for r in table.by("ClassId", p.get("ClassId")) {
            evo.set(r.get("EvolutionPhase").key(), r);
        }
        let Some(child) = evo.keys.iter().position(|k| k == "Childhood") else { continue };
        let support = evo.vals[child].get("SupportSkills");
        if !support.truthy() {
            continue;
        }
        // A: the skills are at the rank they start with (never upgraded)
        let mut adult = evo.vals[0];
        for &e in &evo.vals {
            if e.get("EvolutionLevel").i() > adult.get("EvolutionLevel").i() {
                adult = e;
            }
        }
        let entity = adult.get("EntitySkill");
        let ent_value = if entity.truthy() {
            skill_at(p.get("EntitySkillLevelId").i(), &quality(entity, adult.get("EvolutionSkillQuality")))
        } else {
            Val::Float(0.0)
        };
        let assist = skill_at(p.get("SupportSkillLevelId").i(), &quality(support.at(0), &Val::Obj(vec![])));
        skills.set(curve, arr![assist, ent_value, adult.get("EvolutionLevel")]);
    }
    let pet = obj! {"slots" => setting.get("PetFormationPropChangeFactor"), "idle" => setting.get("PetIdlePropChangeFactor"), "skills" => omap_obj(&skills)};

    // promotion items: the chance a monster drops one (rules below 100%)
    let need: BTreeSet<i64> = d
        .t("TbPlayerSubRankInfo")
        .rows
        .iter()
        .flat_map(|r| r.get("Items").obj().iter().map(|(k, _)| k.parse::<i64>().unwrap()))
        .collect();
    let mut drop: OMap<String, f64> = OMap::new();
    for r in &d.t("TbRewardRuleInfo").rows {
        if !(r.get("Percent").f() < 1.0) {
            continue;
        }
        let weights = r.get("WeightList").arr();
        let sum: f64 = weights.iter().map(|x| x.f()).sum();
        for (k, item) in r.get("IdList").arr().iter().enumerate() {
            if need.contains(&item.i()) {
                let share = if sum != 0.0 { weights[k].f() / sum } else { 1.0 };
                let chance: f64 = format!("{:.4}", r.get("Percent").f() * share).parse().unwrap();
                let e = drop.entry(item.i().to_string(), || 0.0);
                *e = e.max(chance);
            }
        }
    }
    let promo_drop = Val::Obj(drop.keys.iter().zip(&drop.vals).map(|(k, v)| (k.clone(), Val::Float(*v))).collect());

    obj! {"object_xp" => object_xp, "score_scale" => score_scale, "pet" => pet, "promo_drop" => promo_drop, "season_days" => season_days(w), "consts" => consts(w), "statue" => statue(w)}
}

/// The Lost Goddess Statue met in Destiny exploration (not the map's Lost Statues, which give idle income only):
/// its chance per Destiny Fruit and pity count, the token that summons it, and what one visit is worth on average
/// (stats, character levels, skill ranks).
fn statue(w: &World) -> Val {
    let d = &w.d;
    // Lost Goddess Statue's Token: the exploration it opens holds the statue alone
    const TOKEN: i64 = 2016;
    let tokens = d.t("TbExploreTokenGroupInfo");
    let groups = d.t("TbExploreEntityGroupInfo");
    let entity = groups.one("Id", tokens.one("ItemId", TOKEN).get("ExploreGroups").at(0).i()).get("EntityGroups").at(0).i();
    // the throw without a token: the share of its weight that leads to the same entity group
    let free = tokens.one("ItemId", 0i64);
    let (mut hit, mut all, mut pity) = (0.0, 0.0, 0);
    for (i, (g, weight)) in free.get("ExploreGroups").arr().iter().zip(free.get("ExploreWeights").arr()).enumerate() {
        all += weight.f();
        let inside = groups.one("Id", g.i()).get("EntityGroups");
        if inside.arr().iter().any(|e| e.i() == entity) {
            hit += weight.f();
            // the client shows this as the pity count (ExploreProbabilityContent)
            pity = free.get("ExploreMininums").at(i).i();
        }
    }
    // the statue draws one reward type by weight
    let settings = &d.t("TbGameSettings").rows[0];
    let types = settings.get("LostGoddnessAwardWeights");
    let total: f64 = ["GemLevel", "SkillRank", "CharacterLevel", "PlayerProp", "HangUpEfficiency", "SkillNextQuailty", "TreasureAwaken", "PetSkillMax", "NpcFriendshipMax"]
        .iter().map(|k| types.get(k).f()).sum();
    let options = settings.get("LostGoddnessPropAwardWeights").arr();
    let option_total: f64 = options.iter().map(|o| o.get("Wegiht").f()).sum();
    let mut stats: BTreeMap<String, f64> = BTreeMap::new();
    for o in options {
        let share = types.get("PlayerProp").f() / total * o.get("Wegiht").f() / option_total;
        for p in o.get("Props").arr() {
            let prop = p.get("PropType").s();
            let value = w.curves.row(p.get("PropId").i(), p.get("Level").i()).iter().find(|x| &*x.0 == prop).map(|x| x.1).unwrap_or(0);
            *stats.entry(prop.to_string()).or_insert(0.0) += share * value as f64;
        }
    }
    let stats = Val::Obj(stats.iter().map(|(k, v)| (k.clone(), Val::Float(*v))).collect());
    let level_up = types.get("CharacterLevel").f() / total * settings.get("LostGoddnessLevelUpCount").f();
    let skill_up = types.get("SkillRank").f() / total;
    obj! {"per_throw" => Val::Float(hit / all), "pity" => pity, "token" => TOKEN, "stats" => stats, "level_up" => Val::Float(level_up), "skill_up" => Val::Float(skill_up)}
}

/// Plain numbers the planner used to type.
fn consts(w: &World) -> Val {
    let d = &w.d;
    let money = d.t("TbGameSettings").rows[0].get("MoneyId").i();
    let stamina = d.t("TbGameSettings").rows[0].get("AutoIncreasePropItemList").at(1).i();
    let items = d.t("TbItemInfo");
    let regen = items.one("ClassId", stamina).get("Effects").at(0).clone();

    // Cart incomes in TbHangUpInfo order: [item, player level it opens at, Rolla value of one]
    let mut rows: Vec<Val> = d.t("TbHangUpInfo").rows.iter()
        .filter(|r| r.get("BindFurniture").s() == "Cart" && r.get("RewardType").s() == "SingleOutput").cloned().collect();
    rows.sort_by_key(|r| r.get("Id").i());
    let carts: Vec<Val> = rows.iter().map(|r| {
        let rule = d.t("TbHangUpRewardInfo").one("Id", r.get("RewardId").i()).get("RewardRuleId").clone();
        let item = d.t("TbRewardRuleInfo").one("Id", rule).get("IdList").at(0).i();
        let price = items.one("ClassId", item).get("Price").get(&money.to_string()).f();
        let value = if item == money { 1.0 } else { price };
        arr![item, r.get("UnlockCondition").get("Level").i(), Val::Float(value)]
    }).collect();

    let treats: Vec<Val> = d.t("TbPetFoodInfo").rows.iter().map(|r| arr![r.get("Id").i(), r.get("Exp").clone()]).collect();
    let slots: i64 = d.t("TbGameSettings").rows[0].get("SkillTypes").values().map(|v| v.i()).sum();

    // what one paid action gives at multiplier 1, from the entity classes that cost stamina
    let mut cost = 0;
    let mut paid = BTreeSet::new();
    for r in &d.t("TbEntityExtendParameterInfo").rows {
        for c in r.get("CostItems").arr() {
            for x in c.get("CostItems").arr() {
                if x.get("ItemId").i() == stamina {
                    cost = x.get("Amount").i();
                    paid.insert(r.get("EntityClassId").i());
                }
            }
        }
    }
    let mut seen = BTreeSet::new();
    let mut tap: BTreeMap<i64, f64> = BTreeMap::new();
    for r in &d.csv("data/entities/entity_rewards.csv") {
        let (class, item) = (r.get("\u{feff}class_id").s().parse::<i64>().or_else(|_| r.get("class_id").s().parse()).unwrap_or(0), r.get("item_id").s().parse::<i64>().unwrap_or(0));
        if !paid.contains(&class) || item == 0 || !r.get("condition").s().is_empty() || !seen.insert((class, r.get("rule").s().to_string(), item)) {
            continue;
        }
        let num = |k: &str| r.get(k).s().parse::<f64>().unwrap_or(0.0);
        let roll = if r.get("roll_min").s().is_empty() { 1.0 } else { (num("roll_min") + num("roll_max")) / 2.0 };
        *tap.entry(item).or_insert(0.0) += num("prob") * num("count") * roll;
    }
    let tap = Val::Obj(tap.iter().map(|(i, v)| (i.to_string(), Val::Float(*v))).collect());

    let level = |c: &Val| c.get("Level").i();
    let bed_level = level(d.t("TbFurnitureInfo").one("ClassId", 4000i64).get("UnlockCondition"));
    let daily_level = d.t("TbTaskInfo").rows.iter().filter(|r| r.get("RefreshType").s() == "Daily")
        .map(|r| level(r.get("AcquestCondition"))).filter(|&l| l > 0).min().unwrap_or(0);

    obj! {"stamina_cap" => regen.get("MaxCount").clone(), "stamina_regen" => regen.get("IncreaseSpeed").clone(), "stamina_cost" => cost,
        "store_hours" => d.t("TbFurnitureLevelRuleInfo").by("Id", &Val::Int(2))[0].get("MaxStoreTimeThread").clone(),
        "carts" => carts, "treats" => treats, "skill_slots" => slots, "tap" => tap, "bed_level" => bed_level, "daily_level" => daily_level}
}

/// The rank-bonus curve of each gear quality: what most pieces of that quality use (TbEquipInfo.MainRankPropId).
pub fn quality_curves(w: &World) -> Vec<(&'static str, i64)> {
    ["White", "Blue", "Purple", "Orange", "Gold"].into_iter().map(|q| {
        let mut n: BTreeMap<i64, usize> = BTreeMap::new();
        for r in &w.d.t("TbEquipInfo").rows {
            if w.items.get(&r.get("ClassId").i()).is_some_and(|i| i.quality.key() == q) {
                *n.entry(r.get("MainRankPropId").i()).or_insert(0) += 1;
            }
        }
        (q, *n.iter().max_by_key(|x| *x.1).expect("no gear of a quality").0)
    }).collect()
}

/// Per gear quality: [bonus to the main stats, extra lines, average roll of a line].
pub fn quality(w: &World) -> Val {
    let tidy = |x: f64| {
        let x = (x * 1e6).round() / 1e6;
        if x.fract() == 0.0 { Val::Int(x as i64) } else { Val::Float(x) }
    };
    let mean = |v: &Val| v.arr().iter().map(|x| x.f()).sum::<f64>() / v.arr().len() as f64;
    Val::Obj(quality_curves(w).into_iter().map(|(q, curve)| {
        let ranks = w.d.t("TbEquipRankInfo");
        let row = ranks.rows.iter()
            .find(|r| r.get("Quality").key() == q && r.get("Index").i() == 0).expect("no TbEquipRankInfo row");
        let bonus = w.curves.row(curve, 1).first().map_or(0, |x| x.1) as f64 / 10000.0;
        let lines = mean(row.get("RankOtherPropNums"));
        let roll = if lines > 0.0 { mean(row.get("RankOtherPropRange")) } else { 0.0 };
        (q.to_string(), arr![tidy(bonus), tidy(lines), tidy(roll)])
    }).collect())
}

/// Refinement (TbEquipPurifyCostInfo): Divinecraft Stones by number of locked lines, the season it opens in
/// (TbFunctionLimitInfo EquipPurify) and, for each quality it takes, the two ends of a line's roll.
pub fn refine(w: &World) -> Val {
    let limits = w.d.t("TbFunctionLimitInfo");
    let gate = limits.rows.iter().find(|r| r.get("Type").key() == "EquipPurify").expect("no EquipPurify limit");
    let gate = crate::or_json(gate.get("Condition"), "{}");
    let mut costs: Vec<(i64, Val)> = w.d.t("TbEquipPurifyCostInfo").rows.iter()
        .map(|r| (r.get("Count").i(), r.get("Cost").obj().iter().next().expect("no Refinement cost").1.clone())).collect();
    costs.sort_by_key(|x| x.0);
    let item = w.d.t("TbEquipPurifyCostInfo").rows[0].get("Cost").obj().iter().next().map(|x| x.0.to_string()).expect("no Refinement item");
    let ranks = w.d.t("TbEquipRankInfo");
    let order = ["Gold", "Red", "Rainbow"];
    let least = order.iter().position(|q| *q == gate.get("Quality").key()).expect("unknown least quality");
    let ranges = Val::Obj(order[least..].iter().map(|q| {
        let row = ranks.rows.iter().find(|r| r.get("Quality").key() == *q && r.get("Index").i() == 0).expect("no TbEquipRankInfo row");
        let v = row.get("RankOtherPropRange").arr();
        (q.to_string(), arr![v[0].clone(), v[v.len() - 1].clone()])
    }).collect());
    crate::obj! {
        "item" => item.parse::<i64>().expect("item id"), "first_season" => gate.get("SeasonId").i(),
        "costs" => Val::Arr(costs.into_iter().map(|x| x.1).collect()), "ranges" => ranges,
    }
}

/// Relic chests: each is opened by a relic badge that opens no other chest.
pub fn relic_chests(w: &World) -> Vec<i64> {
    let items = w.d.t("TbItemInfo");
    let mut by_cost: BTreeMap<i64, Vec<i64>> = BTreeMap::new();
    for r in &w.d.t("TbChestInfo").rows {
        for (k, _) in r.get("CostItems").obj() {
            by_cost.entry(k.parse().unwrap()).or_default().push(r.get("ClassId").i());
        }
    }
    let mut out: Vec<i64> = by_cost.iter()
        .filter(|(item, chests)| chests.len() == 1 && items.one("ClassId", **item).get("ItemType").key() == "GoddessCard")
        .map(|(_, chests)| chests[0])
        .collect();
    out.sort();
    out
}

/// The guild shop.
pub fn guild_shop_id(w: &World) -> i64 {
    w.d.t("TbShopInfo").rows.iter().find(|r| r.get("Type").key() == "Legion").expect("no guild shop").get("Id").i()
}

/// The general shop: the everyday shop whose refresh costs Rolla.
pub fn general_shop_id(w: &World) -> i64 {
    let money = w.d.t("TbGameSettings").rows[0].get("MoneyId").i();
    w.d.t("TbShopInfo").rows.iter()
        .find(|r| r.get("Type").key() == "Normal" && r.get("RefreshCurrency").at(0).i() == money)
        .expect("no general shop").get("Id").i()
}

/// Length of the last era: RankKeepDays of the last OpenTest row of TbRankKeepTimeInfo.
pub fn season_days(w: &World) -> Val {
    let t = w.d.t("TbRankKeepTimeInfo");
    let row = t.rows.iter().rev().find(|r| r.get("ReleaseType").key() == "OpenTest").expect("no OpenTest row in TbRankKeepTimeInfo");
    row.get("RankKeepDays").clone()
}
