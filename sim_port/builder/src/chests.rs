//! `chests` and the island coin shops kingdom_offers.csv does not cover (neither is in the Python exporter).
use crate::val::{OMap, Val};
use crate::world::*;
use crate::obj;
use crate::arr;
use std::collections::{BTreeMap, HashMap};

/// The planner's class (the class whose rewards events.rs takes).
const PROFESSION: &str = "Fashi";

/// Expected items of one reward rule: the first row (by Order) that applies to the class, Percent x weight share x count.
/// Pity minimums (IndexMininum) and rank multipliers (SubRankCountId) are not applied.
fn add_rule(rows: &[&Val], out: &mut OMap<i64, f64>) {
    let applies = |r: &&&Val| {
        let p = r.get("Condition").get("Profession");
        p.is_null() || p.s() == PROFESSION
    };
    let Some(row) = rows.iter().filter(applies).min_by_key(|r| r.get("Order").i()) else { return };
    let weights = row.get("WeightList").arr();
    let sum: f64 = weights.iter().map(|x| x.f()).sum();
    for (k, item) in row.get("IdList").arr().iter().enumerate() {
        let (Some(weight), Some(count)) = (weights.get(k), row.get("CountList").arr().get(k)) else { continue };
        if item.i() > 0 && sum > 0.0 {
            *out.entry(item.i(), || 0.0) += row.get("Percent").f().min(1.0) * weight.f() / sum * count.f();
        }
    }
}

/// What the home's animals and leaf piles pay in an ordinary day, [[item, expected]] (T: TbHomeRandomRewardTypeInfo,
/// SlotInfo, GroupInfo, TbChestInfo). A: one appears per refresh interval and every one is picked up; it takes any
/// slot of its kind that needs no furniture.
pub fn home_rewards(w: &World) -> Val {
    let mut rules: HashMap<i64, Vec<&Val>> = HashMap::new();
    let table = w.d.t("TbRewardRuleInfo");
    for r in &table.rows {
        rules.entry(r.get("Id").i()).or_default().push(r);
    }
    let (groups, chests) = (w.d.t("TbHomeRandomRewardGroupInfo"), w.d.t("TbChestInfo"));
    let slots: Vec<i64> = w.d.t("TbHomeRandomRewardSlotInfo").rows.iter()
        .filter(|s| { let f = s.get("FurnitureLimit"); f.is_null() || f.s().is_empty() || f.s() == "None" })
        .flat_map(|s| s.get("GroupIds").arr().iter().map(|g| g.i()))
        .collect();
    let mut out: OMap<i64, f64> = OMap::new();
    for kind in &w.d.t("TbHomeRandomRewardTypeInfo").rows {
        let name = kind.get("RandomRewardType").s();
        let per_day = 86400.0 / ((kind.get("MinRefreshInterval").f() + kind.get("MaxRefreshInterval").f()) / 2.0);
        let of_kind: Vec<i64> = slots.iter().copied().filter(|g| groups.one("GroupId", *g).get("RandomRewardType").s() == name).collect();
        for &group in &of_kind {
            let mut chest: OMap<i64, f64> = OMap::new();
            if let Some(rows) = rules.get(&groups.one("GroupId", group).get("RuleId").i()) {
                add_rule(rows, &mut chest);
            }
            for (id, n) in chest.keys.iter().zip(&chest.vals) {
                let mut give: OMap<i64, f64> = OMap::new();
                for rule in chests.one("ClassId", *id).get("RewardRules").arr() {
                    if let Some(rows) = rules.get(&rule.i()) {
                        add_rule(rows, &mut give);
                    }
                }
                for (item, count) in give.keys.iter().zip(&give.vals) {
                    *out.entry(*item, || 0.0) += count * n * per_day / of_kind.len() as f64;
                }
            }
        }
    }
    Val::Arr(out.keys.iter().zip(&out.vals).map(|(k, v)| Val::Arr(vec![Val::Int(*k), Val::Float(*v)])).collect())
}

/// {chest item id: {give: {item: expected count}, choose: [{item: count}], picks}} for chests that cost only themselves.
pub fn chests(w: &World) -> Val {
    let mut rules: HashMap<i64, Vec<&Val>> = HashMap::new();
    let table = w.d.t("TbRewardRuleInfo");
    for r in &table.rows {
        rules.entry(r.get("Id").i()).or_default().push(r);
    }
    let mut out: BTreeMap<i64, Val> = BTreeMap::new();
    for c in &w.d.t("TbChestInfo").rows {
        let id = c.get("ClassId").i();
        let cost = c.get("CostItems").obj();
        if cost.len() != 1 || cost[0].0 != id.to_string() || cost[0].1.f() != 1.0 {
            continue;
        }
        let mut give: OMap<i64, f64> = OMap::new();
        for (item, count) in c.get("Rewards").obj() {
            *give.entry(item.parse().unwrap(), || 0.0) += count.f();
        }
        for rule in c.get("RewardRules").arr() {
            if let Some(rows) = rules.get(&rule.i()) {
                add_rule(rows, &mut give);
            }
        }
        let choose: Vec<Val> = c.get("OptionalRewards").obj().iter().map(|(k, v)| Val::Obj(vec![(k.clone(), v.clone())])).collect();
        let picks = if choose.is_empty() { Val::Int(0) } else { c.get("OptionCount").clone() };
        let give = Val::Obj(give.keys.iter().zip(&give.vals).map(|(k, v)| (k.to_string(), Val::Float(*v))).collect());
        out.insert(id, obj! {"give" => give, "choose" => choose, "picks" => picks});
    }
    out.extend(crate::events::prize_chests(w));
    Val::Obj(out.into_iter().map(|(k, v)| (k.to_string(), v)).collect())
}

/// Relics and Technique shards that come as something else, in what the planner follows: {item: [what, how much]}.
/// A relic counts as one of its colour (99902 to 99904, see account.rs), random relic shards as the part of a relic they are
/// (T: TbRandomTreasureExchangeInfo), Technique shards of one's choice as Skill Shard Vouchers at the shop's rate (item 4).
/// A: so do shards of a random Technique. Named shards outside a chest with a choice are left out: they may be of no use.
pub fn worth(w: &World, voucher_shards: i64) -> Val {
    let relic = |quality: &str| match quality { "Purple" => Some(99902i64), "Orange" => Some(99903), "Gold" => Some(99904), _ => None };
    let lot = 1.0 / voucher_shards as f64;
    let mut out: BTreeMap<i64, (i64, f64)> = BTreeMap::new();
    let mut parts: HashMap<String, f64> = HashMap::new();
    for r in &w.d.t("TbRandomTreasureExchangeInfo").rows {
        let id = r.get("ItemId").i();
        let Some(i) = w.items.get(&id) else { continue };
        if i.kind.s() == "RandomTreasurePiece" { parts.insert(i.quality.key(), r.get("RequireCount").f()); }
    }
    for (id, i) in w.items.iter() {
        match i.kind.s() {
            "Treasure" => if let Some(b) = relic(&i.quality.key()) { out.insert(*id, (b, 1.0)); },
            "RandomTreasurePiece" => if let Some(b) = relic(&i.quality.key()) { out.insert(*id, (b, 1.0 / parts[&i.quality.key()])); },
            "CommonItemPiece" => { out.insert(*id, (4, lot)); }
            _ => {}
        }
    }
    for r in &w.d.t("TbRandomRewardInfo").rows {
        let s = r.get("RandomItemRangeSelector");
        if !s.has("DefaultGachaIds") { continue; }
        if let Some(b) = relic(&s.get("Quality").key()) {
            out.insert(r.get("Id").i(), (b, if s.get("IsPiece").truthy() { 1.0 / parts[&s.get("Quality").key()] } else { 1.0 }));
        }
    }
    for c in &w.d.t("TbChestInfo").rows {
        let options = c.get("OptionalRewards").obj();
        let kinds: Vec<(String, String, f64)> = options.iter().filter_map(|(k, v)| w.items.get(&k.parse().unwrap()).map(|i| (i.kind.s().to_string(), i.quality.key(), v.f()))).collect();
        let (Some(first), picks) = (kinds.first(), c.get("OptionCount").f()) else { continue };
        if kinds.len() != options.len() || kinds.iter().any(|k| k.2 != first.2) { continue; }
        if kinds.iter().all(|k| k.0.ends_with("SkillPiece")) {
            out.insert(c.get("ClassId").i(), (4, picks * first.2 * lot));
        } else if kinds.iter().all(|k| k.0 == "Treasure" && k.1 == first.1) {
            if let Some(b) = relic(&first.1) { out.insert(c.get("ClassId").i(), (b, picks * first.2)); }
        }
    }
    Val::Obj(out.into_iter().map(|(k, (what, n))| (k.to_string(), crate::arr![what, n])).collect())
}

/// shop id -> (map, coin) for every island shop: TbMapNationShopInfo names the level groups, and the map is the number in
/// the group's background picture (map_NN_...).
pub fn nation_shops(w: &World) -> BTreeMap<i64, (i64, i64)> {
    let levels = w.d.t("TbShopLevelGroupInfo");
    let mut out = BTreeMap::new();
    for n in &w.d.t("TbMapNationShopInfo").rows {
        let group = n.get("Id");
        let image = n.get("TitleBgImage").s();
        let map: i64 = image
            .split("map_")
            .nth(1)
            .and_then(|s| s.split('_').next())
            .and_then(|s| s.parse().ok())
            .unwrap_or_else(|| panic!("no map number in nation shop picture {image}"));
        for level in levels.by("Id", group) {
            let coin = level.get("Currencies").obj().first().and_then(|(k, _)| k.parse().ok()).expect("nation shop without a coin");
            out.insert(level.get("ShopId").i(), (map, coin));
        }
    }
    out
}

/// One shop's goods as island offer rows [map, coin, coins spent to unlock, item, count, price, stock], priced as
/// scripts\shop_wiki.py does for kingdom_offers.csv: list price x the first sub-rank discount.
pub fn shop_rows(w: &World, shop: i64, map: i64, coin: i64) -> Vec<Vec<Val>> {
    let level = w.d.t("TbShopLevelGroupInfo").one("ShopId", shop).get("ExpBoundary").clone();
    let (shops, goods_t, off_t) = (w.d.t("TbShopInfo"), w.d.t("TbShopGoodsInfo"), w.d.t("TbShopGoodsPriceOffInfo"));
    let mut out = Vec::new();
    for goods in shops.one("Id", shop).get("FixedGoodsList").arr() {
        for g in goods_t.by("Id", goods) {
            let off = off_t
                .by("Id", goods)
                .into_iter()
                .find(|p| p.get("SubRank").i() == 1)
                .and_then(|p| p.get("PriceOffList").arr().first().map(|x| x.f()))
                .unwrap_or(1.0);
            let price = (g.get("OriginalPrice").f() * off).round_ties_even() as i64;
            let stock = if g.get("Inventory").i() < 0 { Val::Int(999) } else { g.get("Inventory").clone() };
            out.push(vec![Val::Int(map), Val::Int(coin), level.clone(), g.get("ItemId").clone(), g.get("Count").clone(),
                Val::Int(price), stock]);
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The rows derived from the tables equal kingdom_offers.csv for every shop it covers.
    #[test]
    fn matches_kingdom_offers() {
        let w = World::load(crate::data::Data::new(std::path::PathBuf::from("../..")));
        let shops = nation_shops(&w);
        let mut want: BTreeMap<i64, Vec<String>> = BTreeMap::new();
        for r in w.d.csv("data/kingdom_offers.csv") {
            let n = |k: &str| r.get(k).i();
            let stock = if r.get("stock_lifetime").s() == "unlimited" { 999 } else { n("stock_lifetime") };
            want.entry(n("shop_id")).or_default().push(format!("{:?}",
                [n("map_id"), n("coin_id"), n("coins_spent_to_unlock_level"), n("item_id"), n("count"), n("price_coins"), stock]));
        }
        assert!(!want.is_empty());
        for (shop, mut rows) in want {
            let (map, coin) = shops[&shop];
            let mut got: Vec<String> = shop_rows(&w, shop, map, coin)
                .iter()
                .map(|r| format!("{:?}", r.iter().map(|x| x.i()).collect::<Vec<_>>()))
                .collect();
            got.sort();
            rows.sort();
            assert_eq!(got, rows, "shop {shop}");
        }
    }
}

/// Guild plots: what one seed, chick or sheep brings (T: TbLegionMapHangUpMaterialInfo; the material draws by the
/// odds of TbRandomRewardInfo). The item planted has the row's id. A: tool levels are not counted and plot time never
/// binds, only the Guild Token to buy with.
pub fn crops(w: &World) -> Val {
    let rolls = w.d.t("TbRandomRewardInfo");
    let mut out: Vec<(String, Val)> = Vec::new();
    for r in &w.d.t("TbLegionMapHangUpMaterialInfo").rows {
        let mut got: BTreeMap<i64, f64> = BTreeMap::new();
        for (k, v) in r.get("PetFoodReward").obj() { *got.entry(k.parse().unwrap()).or_insert(0.0) += v.f(); }
        for (k, v) in r.get("InteractionReward").obj() { *got.entry(k.parse().unwrap()).or_insert(0.0) += v.f() * r.get("InteractionCount").f(); }
        for (k, v) in r.get("PetAbilityFoodReward").obj() {
            let row = rolls.one("Id", k.parse::<i64>().unwrap());
            let weights = row.get("WeightOfIdList").arr();
            let total: f64 = weights.iter().map(|x| x.f()).sum();
            for (item, weight) in row.get("IdList").arr().iter().zip(weights) { *got.entry(item.i()).or_insert(0.0) += v.f() * weight.f() / total; }
        }
        out.push((r.get("Id").i().to_string(), Val::Arr(got.into_iter().map(|(i, v)| arr![i, Val::Float(v)]).collect())));
    }
    Val::Obj(out)
}
