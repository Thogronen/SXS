//! `pet_roll`: what one Fantomon summon can give (not in the Python exporter).
use crate::val::Val;
use crate::world::World;
use crate::{arr, obj};
use std::collections::BTreeSet;

/// The player-level condition of the Fantomon chest (facts PT025). No table column links the chest to it.
const OPEN_CONDITION: i64 = 3050;
/// The Fantomon shop and the universal Fantomon shards, Epic and Legendary (facts PT005, PT036).
const SHOP: i64 = 7;
const GENERAL: [i64; 2] = [1799, 1798];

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

    // the odds the game publishes, with the guarantees in them (TbGachaPityProbabilityInfo)
    let pity = w.d.t("TbGachaPityProbabilityInfo");
    let shown = |quality: &str, kind: &str| pity.rows.iter().find(|r| r.get("GachaType").s() == "Pet" && r.get("Quality").s() == quality && r.get("GroupType").s() == kind)
        .unwrap_or_else(|| panic!("no published odds for {quality} {kind}")).get("PityProbability").f() / 10000.0;
    let (mut odds, mut stuff) = (Vec::new(), Vec::new());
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
        if found[0] >= 0 {
            odds.push(Val::Float(shown(if found[0] == 0 { "Purple" } else { "Orange" }, if found[1] == 0 { "Pet" } else { "PetPiece" })));
        } else {
            // materials of a pool, one of them each time, or one item as it is
            let (ids, n) = match pools.first("Id", entry) { Some(p) => (p.get("IdList").arr().to_vec(), (p.get("MinCount").f() + p.get("MaxCount").f()) / 2.0), None => (vec![entry.clone()], 1.0) };
            let quality = w.items.get(&ids[0].i()).unwrap_or_else(|| panic!("Fantomon drop {:?} is no item", ids[0])).quality.s().to_string();
            let chance = shown(&quality, if quality == "Orange" { "Other" } else { "PetAbilityFood" });
            odds.push(Val::Float(chance));
            for i in &ids { stuff.push(arr![i.clone(), chance * n / ids.len() as f64]); }
        }
        out.extend(found.map(Val::Int));
        rows.push(Val::Arr(out));
    }
    obj! {"item" => item, "level" => level, "every" => chest.get("GachaTimesOfReward").at(0).clone(), "rows" => rows, "shown" => odds, "stuff" => stuff}
}

/// The Fantomon shop: {coin, goods: [[item, count, price, stock a week or -1, chance to be on offer, quality of the Fantomon (or its
/// shard) or "", its merge count, pieces it is worth, season from which it is sold or 0, day of that season]]}.
pub fn pet_shop(w: &World) -> Val {
    let shops = w.d.t("TbShopInfo");
    let (goods, groups, pets, conditions) = (w.d.t("TbShopGoodsInfo"), w.d.t("TbShopGoodsGroupInfo"), w.d.t("TbPetInfo"), w.d.t("TbConditionInfo"));
    let sells = |s: &Val| -> Vec<(Val, f64, Val)> { s.get("GroupIdList").arr().iter().flat_map(|g| {
        let g = groups.one("GroupId", g.i()); let list = g.get("ShopGoodsList").arr(); let n = list.len() as f64;
        list.iter().map(|x| (goods.one("Id", x.i()).clone(), 1.0 / n, g.get("Condition").clone())).collect::<Vec<_>>() }).collect() };
    let shop = shops.one("Id", SHOP);
    assert_eq!(shop.get("RefreshCycleType").s(), "Weekly", "the Fantomon shop is no longer a weekly one");
    let rows = sells(shop);
    let coin = rows[0].0.get("Currency").i();
    assert!(rows.iter().all(|r| r.0.get("Currency").i() == coin), "the Fantomon shop takes several coins");
    let out: Vec<Val> = rows.iter().map(|(g, share, cond)| {
        let item = g.get("ItemId").i();
        let (mut season, mut day) = (0, 0);
        for id in cond.get("Ids").arr() { let c = conditions.one("ClassId", id.i()); let c = c.get("Condition"); if c.get("Season").i() > 0 { season = c.get("Season").i(); day = c.get("Days").i(); } }
        let whole = pets.first("ClassId", &Val::Int(item));
        let quality = w.items.get(&item).map(|i| i.quality.s().to_string()).unwrap_or_default();
        // universal shards: as many as a Fantomon of that quality takes
        let general = pets.rows.iter().find(|p| GENERAL.contains(&item) && p.get("GeneralPetPieceQuality").s() == quality);
        let merge = whole.or(general).map_or(0, |p| p.get("PieceMergeCount").i());
        arr![item, g.get("Count").i(), g.get("OriginalPrice").i(), g.get("Inventory").i(), *share, if merge > 0 { quality } else { String::new() }, merge, if whole.is_some() { merge } else { 1 }, season, day]
    }).collect();
    obj! {"coin" => coin, "goods" => out}
}
