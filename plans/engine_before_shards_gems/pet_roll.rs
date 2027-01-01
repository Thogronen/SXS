//! `pet_roll`: what one Fantomon summon can give (not in the Python exporter).
use crate::val::Val;
use crate::world::World;
use crate::obj;
use std::collections::BTreeSet;

/// The player-level condition of the Fantomon chest (facts PT025). No table column links the chest to it.
const OPEN_CONDITION: i64 = 3050;

/// {item, level, every, rows: [[weight, minimum in the normal rule, minimum in the every-th rule, quality, pieces per
/// drop, Fantomon in the pool, merge count]]}. Quality 0 Purple, 1 Orange, -1 neither a Fantomon nor its shard (then the
/// last three are 0); pieces 0 = a whole Fantomon.
pub fn pet_roll(w: &World) -> Val {
    let gacha = w.d.t("TbGachaInfo");
    let chest_id = gacha.one("GachaType", "Pet").get("ChestId").i();
    let chests = w.d.t("TbChestInfo");
    let chest = chests.one("ClassId", chest_id);
    let item: i64 = chest.get("CostItems").obj().first().and_then(|(k, _)| k.parse().ok()).expect("Fantomon chest costs nothing");
    let rules = w.d.t("TbRewardRuleInfo");
    let normal = rules.one("Id", chest.get("RewardRules").at(0).i());
    let guaranteed = rules.one("Id", chest.get("GachaRewardOfTimes").at(0).at(0).i());
    assert_eq!(normal.get("IdList"), guaranteed.get("IdList"), "the two Fantomon rules list different entries");
    let level = w.d.t("TbConditionInfo").one("ClassId", OPEN_CONDITION).get("Condition").get("Level").clone();

    let (pools, pets) = (w.d.t("TbRandomRewardInfo"), w.d.t("TbPetInfo"));
    let mut rows = Vec::new();
    for (k, entry) in normal.get("IdList").arr().iter().enumerate() {
        let mut out = vec![
            normal.get("WeightList").at(k).clone(),
            normal.get("IndexMininum").at(k).clone(),
            guaranteed.get("IndexMininum").at(k).clone(),
        ];
        let mut found = [-1i64, 0, 0, 0];
        if let Some(pool) = pools.first("Id", entry) {
            let ids = pool.get("IdList").arr();
            let whole: Vec<&Val> = ids.iter().filter_map(|i| pets.first("ClassId", i)).collect();
            let shards: Vec<&Val> = ids.iter().filter_map(|i| pets.first("PetPieceId", i)).collect();
            let (members, pieces) = if !whole.is_empty() && whole.len() == ids.len() {
                (whole, 0)
            } else if !shards.is_empty() && shards.len() == ids.len() {
                (shards, pool.get("MinCount").i())
            } else {
                (Vec::new(), 0)
            };
            if !members.is_empty() {
                let quality = match pool.get("Quality").s() {
                    "Purple" => 0,
                    "Orange" => 1,
                    other => panic!("Fantomon pool {entry:?} of quality {other}"),
                };
                let merge: BTreeSet<i64> = members.iter().map(|p| p.get("PieceMergeCount").i()).collect();
                assert_eq!(merge.len(), 1, "Fantomon pool {entry:?} has several merge counts");
                found = [quality, pieces, ids.len() as i64, *merge.iter().next().unwrap()];
            }
        }
        out.extend(found.map(Val::Int));
        rows.push(Val::Arr(out));
    }
    obj! {"item" => item, "level" => level, "every" => chest.get("GachaTimesOfReward").at(0).clone(), "rows" => rows}
}
