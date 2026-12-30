//! Shared inputs, and every value the Python chain sets by hand (copied, not new; see NOTES.md).
use crate::data::{Curves, Data};
use crate::val::{parse, OMap, Val};
use std::collections::{HashMap, HashSet};

// ---------------------------------------------------------------- copied from the Python chain
pub const STARTER_GEAR: [i64; 4] = [20500, 22000, 22500, 23000]; // entrance_sim
pub const ROUTE_GEAR: [i64; 4] = [20504, 22004, 22504, 23004];
pub const GEAR_SLOTS: [&str; 5] = ["Wand", "Helmet", "Clothes", "Boot", "Book"];
pub const DAY1_PARTNERS: [&str; 4] = ["Killian", "Hermes", "Qin", "Akane"];
pub const PARTNER_IDS: [(&str, i64); 6] =
    [("Akane", 8402), ("Chief", 8404), ("Hermes", 8406), ("Qin", 8408), ("Killian", 8409), ("Karlos", 8421)]; // companions
pub const DAY1_AFFINITY: [(i64, i64); 4] = [(10, 2), (20, 5), (27, 8), (40, 12)];
pub const AFF_LATER: [(i64, i64); 8] = [(50, 14), (70, 20), (100, 28), (130, 36), (160, 44), (190, 52), (220, 60), (250, 68)];
pub const CLASS_LV: [(i64, i64); 6] = [(1, 1), (12, 3), (15, 5), (20, 6), (27, 8), (40, 10)];
pub const CLASS_LV_LATER: [(i64, i64); 8] = [(50, 14), (70, 20), (100, 30), (130, 40), (160, 50), (190, 60), (220, 70), (250, 80)];
pub const PATH_CLASSES: [(i64, &str); 10] = [
    (5001, "minion"), (5002, "minion"), (5003, "elite"), (5004, "elite"), (5005, "boss"), (5006, "boss"),
    (8600, "camp"), (8601, "camp"), (8602, "camp"), (8606, "camp"),
];
pub const EXTRA_CLASSES: [(i64, &str); 6] =
    [(5013, "chest mob"), (5014, "chest mob"), (5015, "chest mob"), (6026, "story rift"), (6320, "cave"), (6321, "cave")];
pub const READY_AT_START: [i64; 1] = [10046]; // battle_sim
pub const ELEMENTS: [&str; 5] = ["Wind", "Water", "Fire", "Light", "Dark"];
pub const PVP_GAP: f64 = 0.3;
pub const SUBRANK: &str = "Bronze1"; // battle_sim's character: only for rules.json PLAYER_RANK_SCALE
pub const SUBRANK_IDX: usize = 5;

pub fn path_kind(c: i64) -> Option<&'static str> {
    PATH_CLASSES.iter().find(|x| x.0 == c).map(|x| x.1)
}
pub fn extra_kind(c: i64) -> Option<&'static str> {
    EXTRA_CLASSES.iter().find(|x| x.0 == c).map(|x| x.1)
}

/// unlocks.SUBRANKS
pub fn subranks() -> Vec<String> {
    let mut v = vec!["None".to_string(), "Norank".to_string()];
    for r in ["Blackiron", "Bronze", "Silver", "Gold", "Saint", "Legend", "Angel"] {
        for i in 1..=3 {
            v.push(format!("{r}{i}"));
        }
    }
    for r in ["Godtouched1", "Godtouched2", "Godtouched3", "Demigod1", "Demigod2", "Demigod3"] {
        for i in 1..=3 {
            v.push(format!("{r}_{i}"));
        }
    }
    v
}
pub const RANKS: [&str; 15] = ["None", "Norank", "Blackiron", "Bronze", "Silver", "Gold", "Saint", "Legend", "Angel",
    "Godtouched1", "Godtouched2", "Godtouched3", "Demigod1", "Demigod2", "Demigod3"];
pub const ERA_EN: [&str; 13] = ["Apprentice", "Elite", "Expert", "Champion", "Master", "Paragon", "Saint",
    "Ethereal I", "Ethereal II", "Ethereal III", "Ascendant I", "Ascendant II", "Ascendant III"]; // RANKS[2..]

/// Index into RANKS for an index into SUBRANKS.
pub fn rank_of_sub(i: usize) -> usize {
    if i < 2 {
        return i;
    }
    let i = i - 2;
    if i < 21 { 2 + i / 3 } else { 9 + (i - 21) / 3 }
}

// ---------------------------------------------------------------- loaded once
pub struct Item {
    pub name: Val,
    pub quality: Val,
    pub kind: Val,
}

pub struct World {
    pub d: Data,
    /// Furthest player level with data in TbLevelExp[1] (length - 2, since indices 0 and 1 are 0).
    pub max_lv: usize,
    /// the start island and every island with a relic pool (TbTreasureGachaInfo.MapClassId)
    pub maps: Vec<i64>,
    pub curves: Curves,
    /// Reproduce the Python builder exactly, without the fixes it does not have yet (--python-parity).
    pub parity: bool,
    /// Props stored as fractions (TbPropCfgInfo.Float).
    pub floats: HashSet<String>,
    /// the `items` view: id -> name (English where there is one), quality
    pub items: OMap<i64, Item>,
    pub game_names: HashMap<(String, String), String>,
    /// server day each rank era starts (TbRankKeepTimeInfo, OpenTest)
    pub era_start: OMap<String, i64>,
    pub map_companions: OMap<i64, Vec<String>>,
    pub comp_curve: HashMap<String, i64>,
    pub reward_rules: HashMap<i64, (Val, Val, Val)>,
}

impl World {
    pub fn load(d: Data) -> World {
        let curves = Curves::load(&d);
        let floats = d.t("TbPropCfgInfo").rows.iter().filter(|r| r.get("Float").truthy()).map(|r| r.get("PropType").key()).collect();

        let mut zh2en: HashMap<String, String> = HashMap::new();
        for r in d.csv("data/strings_en_zh.csv") {
            let (en, zh) = (r.get("english").s(), r.get("chinese").s());
            if !en.is_empty() && !zh.is_empty() && !zh2en.contains_key(zh) {
                zh2en.insert(zh.into(), en.into());
            }
        }
        let item_en: HashMap<i64, String> = d
            .csv("data/items.csv")
            .iter()
            .filter(|r| !r.get("name_en").s().is_empty())
            .map(|r| (r.get("id").i(), r.get("name_en").s().to_string()))
            .collect();
        let rows = d.t("TbItemInfo");
        let cjk = |s: &str| s.chars().any(|c| ('\u{3400}'..='\u{9fff}').contains(&c));
        let has_en = rows.rows.iter().any(|r| cjk(r.get("Name").s()) && zh2en.contains_key(r.get("Name").s()));
        let mut items = OMap::new();
        for r in &rows.rows {
            let id = r.get("ClassId").i();
            let zh = r.get("Name");
            let mut en = None;
            if has_en {
                en = item_en.get(&id).or_else(|| zh2en.get(zh.s())).cloned();
            }
            let name = en.map(Val::Str).unwrap_or_else(|| zh.clone());
            items.set(id, Item { name, quality: r.get("Quality").clone(), kind: r.get("ItemType").clone() });
        }

        let game_names = d
            .csv("data/game_names.csv")
            .iter()
            .map(|r| ((r.get("group").s().to_string(), r.get("file_name").s().to_string()), r.get("game_name").s().to_string()))
            .collect();

        let keep: HashMap<String, i64> = d
            .t("TbRankKeepTimeInfo")
            .rows
            .iter()
            .filter(|r| r.get("ReleaseType").s() == "OpenTest")
            .map(|r| (r.get("Rank").key(), r.get("RankKeepDays").i()))
            .collect();
        let mut era_start = OMap::new();
        let mut day = 1;
        for r in &RANKS[2..] {
            if let Some(k) = keep.get(*r) {
                era_start.set(r.to_string(), day);
                day += k;
            }
        }

        // affinity_partners.csv: partners with a map and a stat curve
        let mut map_companions: OMap<i64, Vec<String>> = OMap::new();
        let mut comp_curve = HashMap::new();
        for r in d.csv("data/affinity_partners.csv") {
            let (m, c) = (r.get("map").s().trim(), r.get("curve").s().trim());
            if let (Ok(m), Ok(c)) = (m.parse::<i64>(), c.parse::<i64>()) {
                map_companions.entry(m, Vec::new).push(r.get("name").s().to_string());
                comp_curve.insert(r.get("name").s().to_string(), c);
            }
        }

        let mut reward_rules = HashMap::new();
        for r in &d.t("TbRewardRuleInfo").rows {
            reward_rules.insert(r.get("Id").i(), (r.get("IdList").clone(), r.get("WeightList").clone(), r.get("CountList").clone()));
        }

        // A: the island before the first relic island is the start island
        let mut maps: Vec<i64> = d.t("TbTreasureGachaInfo").rows.iter().map(|r| r.get("MapClassId").i()).collect();
        maps.sort();
        maps.dedup();
        maps.insert(0, maps[0] - 1);
        // an island is taken only once its map files are extracted (work/cfg/unlock); release roots have none and use
        // the region cache
        if d.path("work/cfg/unlock").exists() {
            maps.retain(|m| {
                let have = d.path(&format!("work/cfg/unlock/{m}.g.bin")).exists();
                if !have { eprintln!("island {m} left out: no map files extracted for it"); }
                have
            });
        }

        let max_lv = d.t("TbLevelExp").one("Id", 1i64).get("Exp").arr().len().saturating_sub(2);
        World { maps, parity: false, max_lv, d, curves, floats, items, game_names, era_start, map_companions, comp_curve, reward_rules }
    }

    pub fn game_name(&self, group: &str, name: &str) -> Option<&String> {
        self.game_names.get(&(group.to_string(), name.to_string()))
    }

    pub fn scaled(&self, prop: &str, raw: i64) -> f64 {
        if self.floats.contains(prop) { raw as f64 / 10000.0 } else { raw as f64 }
    }

    /// TbLevelNumber[id].Nums
    pub fn level_numbers(&self, id: i64) -> Val {
        self.d.t("TbLevelNumber").one("Id", id).get("Nums").clone()
    }
    /// TbLevelExp[id].Exp
    pub fn level_exp(&self, id: i64) -> Val {
        self.d.t("TbLevelExp").one("Id", id).get("Exp").clone()
    }
}

/// A JSON cell, or `default` where the cell is empty (`json.loads(x or default)`).
pub fn or_json(v: &Val, default: &str) -> Val {
    if v.truthy() || matches!(v, Val::Arr(_) | Val::Obj(_)) { v.clone() } else { parse(default) }
}
