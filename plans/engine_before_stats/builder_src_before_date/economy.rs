//! Where resources come from and what they buy: shops, Vault, Trading Post, gear sources, mop-up tools,
//! daily map nodes, achievements, dishes.
use crate::account::{gear_piece, gear_slots, other_lines};
use crate::val::{omap_obj, pysum, OMap, Val};
use crate::world::*;
use crate::{arr, obj};
use std::collections::{BTreeMap, HashMap, HashSet};

/// Python sorted() on lists/tuples of numbers and strings.
pub fn pycmp(a: &Val, b: &Val) -> std::cmp::Ordering {
    use std::cmp::Ordering::Equal;
    match (a, b) {
        (Val::Arr(x), Val::Arr(y)) => {
            x.iter().zip(y).map(|(p, q)| pycmp(p, q)).find(|o| *o != Equal).unwrap_or_else(|| x.len().cmp(&y.len()))
        }
        (Val::Str(x), Val::Str(y)) => x.cmp(y),
        _ => a.f().partial_cmp(&b.f()).unwrap_or(Equal),
    }
}

/// {"item": n} -> [[item, n]] in file order
fn pairs(v: &Val) -> Vec<Val> {
    v.obj().iter().map(|(k, x)| arr![k.parse::<i64>().unwrap(), x]).collect()
}

fn or_999(stock: &Val, unlimited: bool) -> Val {
    if unlimited { Val::Int(999) } else { stock.clone() }
}

/// Island kingdom shop goods (data/kingdom_offers.csv, its table columns only).
fn island_offers(w: &World) -> Vec<Vec<Val>> {
    let mut rows: Vec<Vec<Val>> = w.d.csv("data/kingdom_offers.csv")
        .iter()
        .map(|r| {
            let n = |k: &str| Val::Int(r.get(k).i());
            let stock = if r.get("stock_lifetime").s() == "unlimited" { Val::Int(999) } else { n("stock_lifetime") };
            vec![n("map_id"), n("coin_id"), n("coins_spent_to_unlock_level"), n("item_id"), n("count"), n("price_coins"), stock]
        })
        .collect();
    for (shop, (map, coin)) in uncovered_shops(w) {
        rows.extend(crate::chests::shop_rows(w, shop, map, coin));
    }
    rows
}

/// Island shops the CSV has no rows for (none in parity mode).
fn uncovered_shops(w: &World) -> BTreeMap<i64, (i64, i64)> {
    if w.parity {
        return BTreeMap::new();
    }
    let covered: HashSet<i64> = w.d.csv("data/kingdom_offers.csv").iter().map(|r| r.get("shop_id").i()).collect();
    crate::chests::nation_shops(w).into_iter().filter(|(shop, _)| !covered.contains(shop)).collect()
}

/// gift item -> affinity (TbNpcGiftInfo)
fn gift_map(w: &World) -> OMap<i64, Val> {
    let mut m = OMap::new();
    for r in &w.d.t("TbNpcGiftInfo").rows {
        m.set(r.get("ClassId").i(), r.get("Friendship").clone());
    }
    m
}

pub fn gifts(w: &World) -> Val {
    Val::Arr(w.d.t("TbNpcGiftInfo").rows.iter().map(|r| arr![r.get("ClassId"), r.get("Friendship")]).collect())
}

/// Companion gifts sold for island coins, in the island offer layout with unlimited stock.
fn island_gifts(w: &World) -> Vec<Vec<Val>> {
    let mut maps: BTreeMap<i64, (i64, i64)> = BTreeMap::new();
    for r in w.d.csv("data/kingdom_offers.csv") {
        maps.insert(r.get("shop_id").i(), (r.get("map_id").i(), r.get("coin_id").i()));
    }
    maps.extend(uncovered_shops(w));
    let value = gift_map(w);
    let (levels, shops, goods_t) = (w.d.t("TbShopLevelGroupInfo"), w.d.t("TbShopInfo"), w.d.t("TbShopGoodsInfo"));
    let mut out = Vec::new();
    for (shop, (map_id, coin)) in maps {
        let level = levels.first("ShopId", &Val::Int(shop)).map(|l| l.get("ExpBoundary").clone()).unwrap_or(Val::Int(0));
        let fixed = shops.one("Id", shop).get("FixedGoodsList");
        for goods in fixed.arr() {
            for g in goods_t.by("Id", goods) {
                let cur = g.get("Currency");
                if value.has(&g.get("ItemId").i()) && !cur.is_null() && cur.i() == coin {
                    out.push(vec![Val::Int(map_id), Val::Int(coin), level.clone(), g.get("ItemId").clone(),
                        g.get("Count").clone(), g.get("OriginalPrice").clone(), Val::Int(999)]);
                }
            }
        }
    }
    out
}

pub fn island(w: &World) -> Val {
    let gift = gift_map(w);
    let mut out: Vec<Val> = island_offers(w).into_iter().filter(|r| !gift.has(&r[3].i())).map(Val::Arr).collect();
    out.extend(island_gifts(w).into_iter().map(Val::Arr));
    Val::Arr(out)
}

/// [companion journal item, affinity it gives its companion] (gift value x journal factor 2)
pub fn journals(w: &World) -> Val {
    let unlock = w.d.t("TbNpcUnlockItemInfo");
    let mut out = Vec::new();
    for g in &w.d.t("TbNpcGiftInfo").rows {
        for f in unlock.by("ClassId", g.get("ClassId")) {
            out.push(arr![f.get("ClassId"), g.get("Friendship").mul(&Val::Int(2))]);
        }
    }
    Val::Arr(out)
}

pub fn guild_shop(w: &World) -> Val {
    let goods_t = w.d.t("TbShopGoodsInfo");
    // every goods line with the Shop building level that puts it on sale (BuyCondition); its stock is a week's
    let mut lines: Vec<(i64, i64, i64, i64, i64)> = Vec::new();
    for f in w.d.t("TbShopInfo").one("Id", crate::table_rules::guild_shop_id(w)).get("FixedGoodsList").arr() {
        for g in goods_t.by("Id", f) {
            let price = g.get("OriginalPrice").i();
            if g.get("Currency").i() != 5 || price <= 0 { continue; }
            let cond = g.get("BuyCondition");
            let level = if cond.get("BuildingType").key() == "Shop" { cond.get("Level").i() } else { 0 };
            let stock = g.get("Inventory").i();
            lines.push((level, g.get("ItemId").i(), g.get("Count").i(), price, if stock < 0 { 999 } else { stock }));
        }
    }
    // per Shop level: everything on sale there, equal lines added up
    let top = lines.iter().map(|x| x.0).max().unwrap_or(0);
    let goods = Val::Arr((0..=top).map(|lv| {
        let mut open: std::collections::BTreeMap<(i64, i64, i64), i64> = Default::default();
        for x in lines.iter().filter(|x| x.0 <= lv) { *open.entry((x.1, x.2, x.3)).or_insert(0) += x.4; }
        Val::Arr(open.into_iter().map(|((item, count, price), stock)| arr![item, count, price, stock.min(999)]).collect())
    }).collect());
    let t = w.d.t("TbLegionDonateInfo");
    let free = t.one("Times", 1i64).get("MemberReward");
    let tokens = if free.has("5") { free.get("5").clone() } else { Val::Int(0) };
    // guild work: each settle period on any job pays the member tokens (T: MemberHangUpReward, HangUpSettlePeriodic);
    // A: a member is on a job all day. Tool, skill and boost bonuses are not counted.
    let period = w.d.t("TbGameSettings").rows[0].get("LegionMapSetting").get("HangUpSettlePeriodic").f();
    let per = w.d.t("TbLegionMapHangUpInfo").rows.iter().find(|r| r.get("HangUpType").key() == "Idle").map_or(0.0, |r| r.get("MemberHangUpReward").get("5").f());
    // guild war: a week's matches, each paid at least the lowest rank's losing award. A: the guild signs up.
    let matches = w.d.t("TbLegionFightPeriodInfo").rows.iter().filter(|r| r.get("PhaseStatus").key() == "Start").count() as f64;
    let ladder = w.d.t("TbLegionFightRankScoreInfo");
    let lose = ladder.rows[0].get("LoseAward");
    let war: Vec<Val> = lose.obj().iter().map(|(k, v)| arr![k.parse::<i64>().unwrap(), Val::Float(v.f() * matches)]).collect();
    // what Dawnium buys tokens with in a day, cheapest first: [Dawnium, tokens]: each paid donation step, and renting a
    // better gathering tool (the extra it pays over a day's work; the next level costs the difference)
    let mut paid: Vec<(i64, i64)> = t.rows.iter().filter(|r| r.get("CostItemId").i() == 2)
        .map(|r| (r.get("CostItemCount").i(), r.get("MemberReward").get("5").i())).collect();
    let (mut spent, mut had) = (0i64, 0.0);
    for r in &w.d.t("TbLegionMapHangUpToolInfo").rows {
        if !r.get("HangUpType").arr().iter().any(|h| h.key() == "MineGather") || r.get("RentCost").get("2").i() <= 0 { continue; }
        let (cost, bonus) = (r.get("RentCost").get("2").i(), r.get("Prop").get("HangUpMoneyAddPercent").f() / 10000.0);
        paid.push((cost - spent, (per * 86400.0 / period * (bonus - had)) as i64));
        (spent, had) = (cost, bonus);
    }
    paid.sort_by(|a, b| (a.0 as f64 / a.1 as f64).total_cmp(&(b.0 as f64 / b.1 as f64)));
    let paid: Vec<Val> = paid.into_iter().map(|(d, n)| arr![d, n]).collect();
    obj! {"goods" => goods, "tokens_a_day" => tokens, "work_a_day" => Val::Float(per * 86400.0 / period), "war_a_week" => Val::Arr(war), "donations" => Val::Arr(paid)}
}

/// [threshold, [[item, count]]] for one achievement type, sorted.
fn achievements(w: &World, kind: &str, field: &str) -> Val {
    let mut out: Vec<Val> = Vec::new();
    for r in &w.d.t("TbAchievementRawInfo").rows {
        if r.get("AchievementType").s() != kind || r.get("CompleteParams").is_null() {
            continue;
        }
        // a nested cell was stored as compact JSON text, which is what the Python regex ran over
        let params = match r.get("CompleteParams") {
            Val::Str(s) => s.clone(),
            v => {
                let mut s = String::new();
                crate::val::write(v, &mut s);
                s
            }
        };
        let at = params.find(field).unwrap_or_else(|| panic!("no {field} in {params}")) + field.len();
        let n: i64 = params[at..].chars().take_while(|c| c.is_ascii_digit()).collect::<String>().parse().unwrap();
        out.push(arr![Val::Int(n), pairs(r.get("Reward"))]);
    }
    out.sort_by(pycmp);
    Val::Arr(out)
}
pub fn sand_achievements(w: &World) -> Val {
    achievements(w, "TreasureTimeSandCostItem", "Count:")
}
pub fn power_achievements(w: &World) -> Val {
    // the second: the Power of the server's best player, who is never behind this account
    let mut all = achievements(w, "MaxCombatRating", "CombatRating:").arr().to_vec();
    all.extend(achievements(w, "CombatRatingTop", "CombatRating:").arr().iter().cloned());
    all.sort_by(|a, b| a.at(0).f().total_cmp(&b.at(0).f()));
    Val::Arr(all)
}

/// price x the mean of the discount list (the discount odds are not in the tables: assumed equal)
fn discounted(w: &World, goods: &Val, price: &Val) -> f64 {
    let off = w.d.t("TbShopGoodsPriceOffInfo");
    let one = [Val::Int(1)];
    let f: &[Val] = off.first("Id", goods).map(|o| o.get("PriceOffList").arr()).unwrap_or(&one);
    price.mul(&pysum(f)).f() / f.len() as f64
}

fn flat_goods(list: &Val) -> impl Iterator<Item = &Val> {
    list.arr().iter().map(|x| if matches!(x, Val::Arr(_)) { x.at(0) } else { x })
}

pub fn vault_offers(w: &World) -> Val {
    let shop_t = w.d.t("TbShopInfo");
    let shop = shop_t.one("Id", 2i64);
    let (group_t, goods_t) = (w.d.t("TbShopGoodsGroupInfo"), w.d.t("TbShopGoodsInfo"));
    // item -> [(group, chance, count, price)]
    let mut found: OMap<i64, Vec<(i64, f64, Val, f64)>> = OMap::new();
    for (gid, n) in shop.get("GroupIdList").arr().iter().zip(shop.get("GroupRandomCounts").arr()) {
        let ids: Vec<&Val> = group_t.by("GroupId", gid).iter().flat_map(|r| flat_goods(r.get("ShopGoodsList"))).collect();
        for goods in &ids {
            for g in goods_t.by("Id", goods) {
                if g.get("Currency").i() != 2 {
                    continue;
                }
                let price = discounted(w, goods, g.get("OriginalPrice"));
                found.entry(g.get("ItemId").i(), Vec::new).push((gid.i(), n.f() / ids.len() as f64, g.get("Count").clone(), price));
            }
        }
    }
    let gifts = gift_map(w);
    let comp: Vec<i64> = found.keys.iter().copied().filter(|i| gifts.has(i)).collect();
    let keys: [(&str, Vec<i64>); 6] = [("vault_stell", vec![110]), ("vault_rare_badges", vec![301]),
        ("vault_epic_badges", vec![302]), ("vault_bond_trinket", vec![107]), ("vault_refined_ore", vec![41301]),
        ("vault_comp_gifts", comp)];
    let mut out: Vec<(String, Val)> = Vec::new();
    for (key, items) in keys {
        let rows: Vec<&(i64, f64, Val, f64)> = items.iter().filter_map(|i| found.get(i)).flatten().collect();
        if rows.is_empty() {
            continue;
        }
        let mut chance: OMap<i64, f64> = OMap::new();
        for r in &rows {
            let same = rows.iter().filter(|x| x.0 == r.0).count() as f64;
            *chance.entry(r.0, || 0.0) += r.1 / same;
        }
        let count = if key == "vault_comp_gifts" {
            let v: Vec<Val> = items.iter().map(|i| gifts.get(i).unwrap().mul(&found.get(i).unwrap()[0].2)).collect();
            pysum(&v).f() / items.len() as f64
        } else {
            pysum(rows.iter().map(|r| &r.2)).f() / rows.len() as f64
        };
        let sum = crate::val::fsum(chance.vals.iter().copied());
        let price = crate::val::fsum(rows.iter().map(|r| r.3)) / rows.len() as f64;
        out.push((key.into(), arr![if sum < 1.0 { sum } else { 1.0 }, count, price]));
    }
    Val::Obj(out)
}

/// Trading Post: [item, name, type, price per unit std/min/max, days after its rank opens, rank locked, fixed price, days after
/// which it is taken off (0 = never), its rank, the most one listing holds]; listings at a time: (free, with the privilege)
pub fn market(w: &World) -> Val {
    let mut items = Vec::new();
    for t in &w.d.t("TbTradingPostItemInfo").rows {
        let obsolete = t.get("IsObsolete");
        if obsolete.is_null() || obsolete.i() != 0 {
            continue;
        }
        let id = t.get("ClassId").i();
        let Some(item) = w.items.get(&id) else { continue };
        let n = t.get("TradeFixedCount");
        let n = if n.truthy() { n.f() } else { 1.0 };
        let lock = t.get("RankLimitOp");
        items.push(arr![id, &item.name, t.get("Type"), t.get("StandardPrice").f() / n, t.get("MinPrice").f() / n,
            t.get("MaxPrice").f() / n, t.get("DaysLimit"), (lock.s() == "=") as i64, t.get("IsFixedPrice"), t.get("RemoveDays"), w.d.t("TbItemInfo").one("ClassId", Val::Int(id)).get("LimitRank").clone(), t.get("SellCountMaxLimit").f() * n]);
    }
    let rates = w.d.t("TbTradeTaxRateInfo");
    let mut tax: Vec<&Val> = rates
        .rows
        .iter()
        .filter(|r| r.get("TradeSource").s() == "TradingPost" && !r.get("MoneyId").is_null() && r.get("MoneyId").i() == 2)
        .collect();
    tax.sort_by_key(|r| r.get("IncomeStart").i());
    let tax: Vec<Val> = tax
        .iter()
        .map(|r| arr![r.get("IncomeStart"), r.get("IncomeEnd"), r.get("NormalTaxRate"), r.get("PrivilegeTaxRate")])
        .collect();
    let shelf = w.d.t("TbGameSettings").rows[0].get("TradingPostSetting").clone();
    let free = shelf.get("DefaultOpenShelfCount").i();
    obj! {"items" => items, "tax" => tax, "shelves" => arr![free, free + shelf.get("AdditionalUnlockShelfCount").i()]}
}

/// Daily award at rank 51-100, the weekly Arena shop's fixed lines, and its groups that show a few goods of many:
/// how many a week, and each good with its weight and the island it asks for.
pub fn arena(w: &World) -> Val {
    let awards = w.d.t("TbArenaDailyAwardInfo");
    let award = awards
        .rows
        .iter()
        .find(|r| r.get("PlanesCount").i() == 1 && r.get("LastRank").i() == 100)
        .expect("no arena award for rank 100")
        .get("Award");
    let (group_t, goods_t) = (w.d.t("TbShopGoodsGroupInfo"), w.d.t("TbShopGoodsInfo"));
    let shop_t = w.d.t("TbShopInfo");
    let (mut goods, mut drawn) = (Vec::new(), Vec::new());
    let shop = shop_t.one("Id", 30i64);
    for (g, shown) in shop.get("GroupIdList").arr().iter().zip(shop.get("GroupRandomCounts").arr()) {
        let lines = group_t.one("GroupId", g).get("ShopGoodsList").arr();
        if lines.len() == 1 {
            for x in goods_t.by("Id", &lines[0]) {
                if x.get("Currency").i() == 7 {
                    let stock = x.get("Inventory");
                    goods.push(arr![x.get("ItemId"), x.get("Count"), x.get("OriginalPrice"), or_999(stock, stock.f() < 0.0)]);
                }
            }
        } else {
            let of: Vec<Val> = lines.iter().flat_map(|l| goods_t.by("Id", l)).filter(|x| x.get("Currency").i() == 7)
                .map(|x| arr![x.get("ItemId"), x.get("Count"), x.get("OriginalPrice"), x.get("Weight"), x.get("Condition").get("MapClassId").i()])
                .collect();
            if !of.is_empty() { drawn.push(obj! {"shown" => shown.clone(), "goods" => of}); }
        }
    }
    if w.parity { return obj! {"daily" => pairs(award), "goods" => goods}; }
    let set = w.d.t("TbGameSettings").rows[0].get("ArenaSetting").clone();
    obj! {"daily" => pairs(award), "goods" => goods, "drawn" => drawn,
        // the ticket a challenge takes (more of them: TbQuickBuyInfo), the free ones a day, what a lost and a won one pay
        "ticket" => set.get("ChallengeCountId").clone(),
        "free" => set.get("InitChallengeCount").clone(), "lose" => set.get("AttackLoseCoinReward").clone(), "win" => set.get("AttackWinCoinReward").clone(),
        "coin" => set.get("CoinId").clone()}
}

struct Goods {
    item: Val,
    n: Val,
    price: Val,
    weight: f64,
    cond: Val,
}

/// goods group -> (sub-group weights, goods ids)
fn groups(w: &World) -> HashMap<i64, (Val, Val)> {
    w.d.t("TbShopGoodsGroupInfo")
        .rows
        .iter()
        .map(|r| (r.get("GroupId").i(), (r.get("ComplexGroupWeight").clone(), r.get("ShopGoodsList").clone())))
        .collect()
}

/// The general shop: what one stock holds on average at each sub-rank, at the mean of each line's discounts, and the refresh prices.
pub fn general_shop(w: &World) -> Val {
    let shop_t = w.d.t("TbShopInfo");
    let shop = shop_t.one("Id", crate::table_rules::general_shop_id(w));
    let mut goods: HashMap<i64, Goods> = HashMap::new();
    for r in &w.d.t("TbShopGoodsInfo").rows {
        if r.get("Currency").i() == 1 {
            goods.insert(r.get("Id").i(), Goods {
                item: r.get("ItemId").clone(),
                n: r.get("Count").clone(),
                price: if w.parity { r.get("OriginalPrice").clone() } else { Val::from(discounted(w, r.get("Id"), r.get("OriginalPrice"))) },
                weight: r.get("Weight").f(),
                cond: r.get("Condition").clone(),
            });
        }
    }
    let groups = groups(w);
    let order = subranks();
    let index = |v: &Val| order.iter().position(|s| s == v.s()).unwrap_or_else(|| panic!("unknown sub-rank {v:?}"));

    struct Cx<'a> {
        goods: &'a HashMap<i64, Goods>,
        groups: &'a HashMap<i64, (Val, Val)>,
        index: &'a dyn Fn(&Val) -> usize,
    }
    fn expect(cx: &Cx, gid: i64, at: usize, share: f64, out: &mut OMap<i64, [f64; 2]>, lots: &mut OMap<i64, f64>) {
        let (weights, list) = &cx.groups[&gid];
        if !weights.obj().is_empty() {
            let total = pysum(weights.values()).f();
            for (sub, w) in weights.obj() {
                expect(cx, sub.parse().unwrap(), at, share * w.f() / total, out, lots);
            }
            return;
        }
        let here: Vec<(i64, &Goods)> = flat_goods(list)
            .filter_map(|x| cx.goods.get(&x.i()).map(|g| (x.i(), g)))
            .filter(|(_, g)| {
                let (lo, hi) = (g.cond.get("From"), g.cond.get("To"));
                (lo.is_null() || (cx.index)(lo) <= at) && (hi.is_null() || at <= (cx.index)(hi))
            })
            .collect();
        let total: f64 = here.iter().map(|(_, g)| g.weight).sum();
        for (id, g) in here {
            *lots.entry(id, || 0.0) += share * g.weight / total;
            let o = out.entry(g.item.i(), || [0.0, 0.0]);
            o[0] += share * g.weight / total * g.n.f();
            o[1] += share * g.weight / total * g.price.f();
        }
    }
    let cx = Cx { goods: &goods, groups: &groups, index: &index };
    // lots: each single lot a shelf can show at a rank, [item, count, price before the discount, how many a shelf shows on average, discounts]
    let (table, off_t) = (w.d.t("TbShopGoodsInfo"), w.d.t("TbShopGoodsPriceOffInfo"));
    let mut offers = Vec::new();
    let mut lots = Vec::new();
    for at in 0..order.len() {
        let (mut out, mut shelf) = (OMap::new(), OMap::new());
        for (gid, n) in shop.get("GroupIdList").arr().iter().zip(shop.get("GroupRandomCounts").arr()) {
            expect(&cx, gid.i(), at, n.f(), &mut out, &mut shelf);
        }
        offers.push(Val::Arr(out.sorted().iter().map(|(i, v)| arr![**i, v[0], v[1]]).collect()));
        lots.push(Val::Arr(shelf.sorted().iter().map(|(id, chance)| {
            let g = table.one("Id", **id);
            let off = off_t.first("Id", g.get("Id")).map(|o| o.get("PriceOffList").clone()).unwrap_or_else(|| Val::Arr(vec![Val::Int(1)]));
            arr![g.get("ItemId"), g.get("Count"), g.get("OriginalPrice"), **chance, off]
        }).collect()));
    }
    if w.parity {
        return obj! {"offers" => offers, "refresh" => shop.get("RefreshPriceBase")};
    }
    obj! {"offers" => offers, "refresh" => shop.get("RefreshPriceBase"), "lots" => lots}
}

/// Every Dawnium offer of the daily shop (2), the travelling merchant (51) and quick buy.
pub fn dawnium_offers(w: &World) -> Val {
    let mut goods: HashMap<i64, (Val, Val, f64, i64, f64)> = HashMap::new();
    for r in &w.d.t("TbShopGoodsInfo").rows {
        let id = r.get("Id");
        let price = discounted(w, id, r.get("OriginalPrice"));
        goods.insert(id.i(), (r.get("ItemId").clone(), r.get("Count").clone(), price, r.get("Currency").i(), r.get("Weight").f()));
    }
    let groups = groups(w);

    fn odds(goods: &HashMap<i64, (Val, Val, f64, i64, f64)>, groups: &HashMap<i64, (Val, Val)>, gid: i64, share: f64,
            out: &mut OMap<i64, f64>) {
        let (weights, list) = &groups[&gid];
        if !weights.obj().is_empty() {
            let total = pysum(weights.values()).f();
            for (g, w) in weights.obj() {
                odds(goods, groups, g.parse().unwrap(), share * w.f() / total, out);
            }
            return;
        }
        let here: Vec<i64> = flat_goods(list).map(|x| x.i()).filter(|x| goods.contains_key(x)).collect();
        let total: f64 = here.iter().map(|x| goods[x].4).sum();
        for x in &here {
            *out.entry(*x, || 0.0) += if total != 0.0 { share * goods[x].4 / total } else { share / here.len() as f64 };
        }
    }

    let shop_t = w.d.t("TbShopInfo");
    let mut out = Vec::new();
    for (shop, kind) in [(2i64, "daily"), (51, "merchant")] {
        let s = shop_t.one("Id", shop);
        let mut found = OMap::new();
        for (gid, n) in s.get("GroupIdList").arr().iter().zip(s.get("GroupRandomCounts").arr()) {
            odds(&goods, &groups, gid.i(), n.f(), &mut found);
        }
        for (g, &chance) in found.sorted() {
            let (item, n, price, cur, _) = &goods[g];
            if *cur == 2 && chance > 0.0 && *price > 0.0 {
                // the free stamina is claimed by the walk itself
                out.push(obj! {"kind" => kind, "item" => item, "count" => n, "price" => *price,
                    "chance" => if chance < 1.0 { chance } else { 1.0 }});
            }
        }
    }
    for r in &w.d.t("TbQuickBuyInfo").rows {
        if r.get("CurrencyId").i() != 2 {
            continue;
        }
        let c = or_json(r.get("Condition"), "{}");
        let ladder: Vec<Val> =
            r.get("PriceList").arr().iter().zip(r.get("PriceBuyCount").arr()).map(|(p, t)| arr![p, t]).collect();
        let or0 = |k: &str| if c.has(k) { c.get(k).clone() } else { Val::Int(0) };
        out.push(obj! {"kind" => "quick", "item" => r.get("ItemId"), "count" => r.get("BaseCount"), "ladder" => ladder,
            "daily" => r.get("RefreshType").s() == "Daily", "ranked" => r.get("SubRankScaleId").f() == 6.0,
            "level" => or0("Level"), "map" => or0("MapClassId")});
    }
    if !w.parity {
        home_visit_offers(w, &mut out);
    }
    Val::Arr(out)
}

/// Home visit shops: one row per good and discount, `chance` that one visited home offers it (the share of homes
/// with a shop, times the good's weight, times the discount's weight) and the visitor's buys a week.
fn home_visit_offers(w: &World, out: &mut Vec<Val>) {
    let setting = w.d.t("TbGameSettings").rows[0].get("HomeVisitSetting").clone();
    let (active, weekly) = (setting.get("VisitShopActivePercent").f() / 100.0, setting.get("WeeklyVisitShopBuyLimit"));
    let shops = w.d.t("TbHomeVisitShopInfo");
    let shop = shops.one("Id", setting.get("DefaultVisitShopId"));
    assert_eq!(shop.get("GoodsCount").i(), 1, "a home shop sells one good");
    let (ids, weights) = (shop.get("GoodsIdList").arr(), shop.get("WeightList").arr());
    let total = pysum(weights).f();
    let goods = w.d.t("TbHomeVisitShopGoodsInfo");
    for (id, weight) in ids.iter().zip(weights) {
        let good = goods.one("Id", id);
        if good.get("Currency").i() != 2 {
            continue;
        }
        // keys are the fraction of the price paid, with a comma for the point
        let offs = good.get("PriceOffWeights").obj();
        let all: f64 = offs.iter().map(|x| x.1.f()).sum();
        for (off, share) in offs.iter() {
            let paid: f64 = off.replace(',', ".").parse().expect("price off");
            out.push(obj! {"kind" => "visit", "item" => good.get("ItemId"), "count" => good.get("Count"),
                "price" => good.get("OriginalPrice").f() * paid,
                "chance" => active * weight.f() / total * share.f() / all, "weekly" => weekly});
        }
    }
}

// ---------------------------------------------------------------- gear sources
/// A random equipment pool: [slot index, piece, share of one drop] for a class that wears these types (`account::gear_slots`).
fn gear_pool(w: &World, pool: &Val, slots: &[String]) -> Vec<(usize, Val, f64)> {
    let t = w.d.t("TbRandomRewardInfo");
    let row = t.one("Id", pool);
    let ids = row.get("IdList").arr();
    let mut weights: Vec<Val> = row.get("WeightOfIdList").arr().to_vec();
    if weights.is_empty() {
        weights = vec![Val::Int(1); ids.len()]; // no weights listed: equal chances
    }
    let total = pysum(&weights).f();
    let equips = w.d.t("TbEquipInfo");
    let mut out = Vec::new();
    for (cid, wt) in ids.iter().zip(&weights) {
        if !wt.truthy() || equips.first("ClassId", cid).is_none() {
            continue;
        }
        let (piece, itype) = gear_piece(w, cid.i());
        if let Some(slot) = slots.iter().position(|s| *s == itype) {
            out.push((slot, piece, wt.f() / total));
        }
    }
    out
}

/// Expected melt-down yield of one drop from a pool.
fn melt_pool(w: &World, pool: &Val) -> OMap<String, f64> {
    let t = w.d.t("TbRandomRewardInfo");
    let row = t.one("Id", pool);
    let ids = row.get("IdList").arr();
    let mut weights: Vec<Val> = row.get("WeightOfIdList").arr().to_vec();
    if weights.is_empty() {
        weights = vec![Val::Int(1); ids.len()];
    }
    let total = pysum(&weights).f();
    let items = w.d.t("TbItemInfo");
    let mut out: OMap<String, f64> = OMap::new();
    for (cid, wt) in ids.iter().zip(&weights) {
        let Some(item) = items.first("ClassId", cid) else { continue };
        let reward = item.get("RecycleReward");
        if !wt.truthy() || reward.is_null() || reward.s() == "" && matches!(reward, Val::Str(_)) {
            continue;
        }
        let group = item.get("RecycleGroupCount");
        let group = if group.truthy() { group.f() } else { 1.0 }.max(1.0);
        for (k, n) in reward.obj() {
            *out.entry(k.clone(), || 0.0) += n.f() / group * wt.f() / total;
        }
    }
    out
}

/// item -> expected count of one draw of a reward rule.
fn rule_expected(w: &World, rule: &Val) -> OMap<i64, f64> {
    let mut out: OMap<i64, f64> = OMap::new();
    for r in w.d.t("TbRewardRuleInfo").by("Id", rule) {
        let pct = r.get("Percent");
        let weights = r.get("WeightList").arr();
        let total = pysum(weights).f();
        for ((i, wt), n) in r.get("IdList").arr().iter().zip(weights).zip(r.get("CountList").arr()) {
            *out.entry(i.i(), || 0.0) += pct.mul(wt).f() / total * n.f();
        }
    }
    out
}

/// Raw and Refined Ore of one dungeon run from `room` on, each branch taken equally often.
fn run_materials(w: &World, room: &Val, seen: &mut HashMap<i64, Vec<(i64, f64)>>) -> Vec<(i64, f64)> {
    if let Some(v) = seen.get(&room.i()) {
        return v.clone();
    }
    let t = w.d.t("TbDailyDungeonRoomInfo");
    let mut out: OMap<i64, f64> = OMap::new();
    if let Some(row) = t.first("RoomId", room) {
        let next = row.get("NextRoomIdList").arr();
        for rules in row.get("DifficultySurpriseAwardRulesDict").get("Normal").values() {
            for rule in rules.arr() {
                for (&item, &n) in rule_expected(w, rule).iter() {
                    if item == 41300 || item == 41301 {
                        *out.entry(item, || 0.0) += n;
                    }
                }
            }
        }
        for r in next {
            for (item, n) in run_materials(w, r, seen) {
                *out.entry(item, || 0.0) += n / next.len() as f64;
            }
        }
    }
    let v: Vec<(i64, f64)> = out.iter().map(|(a, b)| (*a, *b)).collect();
    seen.insert(room.i(), v.clone());
    v
}

/// What the rooms of one dungeon run pay on average, each branch taken equally often: ore and the melt-down of the piece every
/// monster room drops; what changes when each of those pieces ascends to the next quality (C: PlayerDailyDungeonSupriseRewardResponse,
/// the rule a room names and the one that takes its place), and how many of them ascend to a Mythic.
fn run_rooms(w: &World, room: &Val, difficulty: &str, seen: &mut HashMap<i64, (OMap<String, f64>, OMap<String, f64>, f64)>) -> (OMap<String, f64>, OMap<String, f64>, f64) {
    if let Some(v) = seen.get(&room.i()) {
        return v.clone();
    }
    let (mut got, mut up, mut mythic): (OMap<String, f64>, OMap<String, f64>, f64) = (OMap::new(), OMap::new(), 0.0);
    if let Some(row) = w.d.t("TbDailyDungeonRoomInfo").first("RoomId", room) {
        // every class has a row of its own; they pay pools of the same quality and level
        let of = |rule: &Val| w.d.t("TbRewardRuleInfo").first("Id", rule).map(|r| (r.get("IdList").at(0).clone(), r.get("CountList").at(0).f()));
        for rules in row.get("DifficultySurpriseAwardRulesDict").get(difficulty).values() {
            let rules = rules.arr();
            let Some((item, n)) = rules.first().and_then(&of) else { continue };
            let pool = w.d.t("TbRandomRewardInfo").first("Id", &item).is_some();
            let base = if pool { melt_pool(w, &item) } else { let mut one = OMap::new(); *one.entry(item.key(), || 0.0) += 1.0; one };
            for (i, x) in base.iter() {
                *got.entry(i.clone(), || 0.0) += x * n;
            }
            let Some((better, k)) = rules.get(1).and_then(&of) else { continue };
            for (i, x) in base.iter() {
                *up.entry(i.clone(), || 0.0) -= x * n;
            }
            if w.d.t("TbItemInfo").first("ClassId", &better).is_some_and(|x| x.get("Quality").s() == "Gold") {
                mythic += k;
            } else {
                for (i, x) in melt_pool(w, &better).iter() {
                    *up.entry(i.clone(), || 0.0) += x * k;
                }
            }
        }
        let next = row.get("NextRoomIdList").arr();
        for r in next {
            let (a, b, c) = run_rooms(w, r, difficulty, seen);
            let share = 1.0 / next.len() as f64;
            for (i, x) in a.iter() { *got.entry(i.clone(), || 0.0) += x * share; }
            for (i, x) in b.iter() { *up.entry(i.clone(), || 0.0) += x * share; }
            mythic += c * share;
        }
    }
    let v = (got, up, mythic);
    seen.insert(room.i(), v.clone());
    v
}

pub fn gear_sources(w: &World) -> Val {
    let hang_t = w.d.t("TbHangUpRewardInfo");
    let hang = hang_t.one("Id", 2i64);
    let (mut afk, mut melt): (OMap<String, Val>, OMap<String, Val>) = (OMap::new(), OMap::new());
    let rule_t = w.d.t("TbRewardRuleInfo");
    // rank and class a row asks, itself or through condition ids. The client takes the first row in Order that holds
    // (RewardRuleInfoParser.Get): the rows of a class come first, so the ones without a class are never reached
    let conds = w.d.t("TbConditionInfo");
    for r in rule_t.by("Id", hang.get("RewardRuleId")) {
        let cond = or_json(r.get("Condition"), "{}");
        let parts: Vec<Val> = match cond.get("Ids").arr() {
            [] => vec![cond],
            ids => ids.iter().map(|i| or_json(conds.one("ClassId", i.clone()).get("Condition"), "{}")).collect(),
        };
        let (mut sub, mut class) = (Val::Null, Val::Null);
        for c in &parts {
            if c.get("SubRank").truthy() { sub = c.get("SubRank").clone(); }
            else if c.get("Profession").truthy() { class = c.get("Profession").clone(); }
            else { panic!("Bed gear: a condition that is neither a rank nor a class: {}", r.get("Condition").key()); }
        }
        assert!(sub.truthy(), "Bed gear: a row without a rank");
        if !class.truthy() { continue; }
        let key = format!("{}|{}", class.key(), sub.key());
        let weights = r.get("WeightList").arr();
        let total = pysum(weights).f();
        let slots = gear_slots(w, class.s());
        let mut drops: Vec<Val> = Vec::new();
        let mut ore: OMap<String, f64> = OMap::new();
        for (pool, wt) in r.get("IdList").arr().iter().zip(weights) {
            if !wt.truthy() {
                continue;
            }
            for (item, &n) in melt_pool(w, pool).iter() {
                *ore.entry(item.clone(), || 0.0) += n * wt.f() / total;
            }
            drops.extend(gear_pool(w, pool, &slots).into_iter().map(|(s, p, share)| arr![s, p, share * wt.f() / total]));
        }
        afk.set(key.clone(), Val::Arr(drops));
        melt.set(key, omap_obj(&ore));
    }

    let settings = w.d.t("TbGameSettings");
    let runs = settings.rows[0].get("DailyDungeonSetting").get("DailyDungeonDailyFreeCount").clone();
    let (battles, merges) = (w.d.t("TbDailyDungeonBattleInfo"), w.d.t("TbEquipPieceMergeInfo"));
    let group_t = w.d.t("TbDailyDungeonMapGroupInfo");
    let mut dungeons = Vec::new();
    for g in &group_t.rows {
        let gid = g.get("GroupId");
        for b in battles.by("DungeonBattleId", gid) {
            let entry = b.get("EntryMapClassId");
            let top = g.get("DifficultyGradeAndRewardRulesDict").get("Normal").get("S");
            if !top.truthy() {
                continue;
            }
            let Some(row) = rule_t.first("Id", top.at(0)) else { continue };
            let (ids, weights, counts) = (row.get("IdList").arr(), row.get("WeightList").arr(), row.get("CountList").arr());
            if ids.len() != 2 {
                continue;
            }
            let Some(need) = merges.first("Id", &ids[1]) else { continue };
            let set_of = |slots: &[String]| -> Vec<Option<Val>> {
                let mut pieces: Vec<Option<Val>> = vec![None; slots.len()];
                for cid in need.get("EquipIdList").arr() {
                    let (piece, itype) = gear_piece(w, cid.i());
                    if let Some(slot) = slots.iter().position(|s| *s == itype) {
                        pieces[slot] = Some(piece);
                    }
                }
                pieces
            };
            let pieces = set_of(&gear_slots(w, "Shushi"));
            let p = weights[0].f() / pysum(weights).f();
            let each = p * counts[0].f() + (1.0 - p) * counts[1].f() / need.get("PieceMergeCount").f();
            if pieces.iter().all(|x| x.is_some()) {
                let start = group_t.one("GroupId", gid).get("StartRoomId");
                let ore = run_materials(w, start, &mut HashMap::new());
                let ore = Val::Obj(ore.iter().map(|(i, n)| (i.to_string(), Val::Float(runs.f() * n))).collect());
                let pieces: Vec<Val> = pieces.into_iter().flatten().collect();
                // a piece more than is worn is melted: into set shards, fewer than it takes to merge one, and those into stones (TbItemInfo).
                // `loose`: what shards enough for a piece give more than the piece does; whole pieces are worn first
                let recycled = |id: &Val| { let x = w.d.t("TbItemInfo").one("ClassId", id.clone()).clone(); (x.get("RecycleReward").obj().to_vec(), x.get("RecycleGroupCount").f().max(1.0)) };
                let stones = |shard: &Val, n: f64| -> Vec<(String, f64)> { let (got, lot) = recycled(shard); got.iter().map(|(k, v)| (k.clone(), v.f() * n / lot)).collect() };
                let whole_of = |piece: &Val| -> Vec<(String, f64)> { let (got, lot) = recycled(piece); got.iter().flat_map(|(k, v)| stones(&Val::Int(k.parse().expect("an item id")), v.f() / lot)).collect() };
                let all: Vec<_> = need.get("EquipIdList").arr().iter().map(&whole_of).collect();
                assert!(all.windows(2).all(|x| x[0] == x[1]), "the pieces of one dungeon set melt into different amounts");
                let (whole, shards) = (all[0].clone(), stones(&ids[1], need.get("PieceMergeCount").f()));
                let melt = Val::Obj(whole.iter().map(|(k, v)| (k.clone(), Val::Float(*v))).collect());
                // `share`: how much of a run's rating reward comes as shards
                let loose = |share: f64| Val::Obj(shards.iter().map(|(k, v)| (k.clone(), Val::Float(share * (v - whole.iter().find(|x| x.0 == *k).map_or(0.0, |x| x.1))))).collect());
                // the same in shards: what one of this set gives, and into how many a whole piece breaks
                let (broken, lot) = recycled(&need.get("EquipIdList").arr()[0]); assert!(broken.len() == 1 && broken[0].0 == ids[1].i().to_string(), "a piece breaks into other shards than its own");
                let broken = broken[0].1.f() / lot; let extra = need.get("PieceMergeCount").f() - broken;
                let as_shards = (1.0 - p) * counts[1].f() / need.get("PieceMergeCount").f() / each;
                // what opens the Normal run, where the table asks for more than the island (T: entry condition)
                let gate = b.get("EntryConditionIdDict").get("Normal");
                let gate = if gate.truthy() { or_json(w.d.t("TbConditionInfo").one("ClassId", gate.clone()).get("Condition"), "{}") } else { or_json(&Val::Str("{}".into()), "{}") };
                let rating = if gate.get("CombatRating").truthy() { gate.get("CombatRating").f() } else { 0.0 };
                let rank = if gate.get("Rank").truthy() { gate.get("Rank").key() } else { String::new() };
                // and what shows it: the player level and the days since the season's rank opened (T: unlock condition)
                let (mut level, mut days) = (Val::Int(0), Val::Int(0));
                let unlock = b.get("UnlockConditionIdDict").get("Normal");
                if unlock.truthy() {
                    let all = or_json(w.d.t("TbConditionInfo").one("ClassId", unlock.clone()).get("Condition"), "{}");
                    for id in all.get("Ids").arr() {
                        let c = or_json(w.d.t("TbConditionInfo").one("ClassId", id.clone()).get("Condition"), "{}");
                        if c.get("Level").truthy() { level = c.get("Level").clone(); }
                        if c.get("Days").truthy() { days = c.get("Days").clone(); }
                    }
                }
                // the Hard run of the same dungeon: the same set, more of it, behind a Power of its own (a Divine piece counts as a Mythic one)
                let hard = g.get("DifficultyGradeAndRewardRulesDict").get("Hard").get("S");
                let hard = if hard.truthy() { rule_t.first("Id", hard.at(0)) } else { None };
                let hard_shards = hard.map_or(0.0, |row| {
                    let (ids, weights, counts) = (row.get("IdList").arr(), row.get("WeightList").arr(), row.get("CountList").arr());
                    let of = |i: usize, shard: bool| { let n = weights[i].f() * counts[i].f(); let s = merges.first("Id", &ids[i]).is_some(); if s != shard { 0.0 } else if s { n / need.get("PieceMergeCount").f() } else { n } };
                    let (a, b): (f64, f64) = ((0..ids.len()).map(|i| of(i, true)).sum(), (0..ids.len()).map(|i| of(i, false)).sum()); a / (a + b)
                });
                let hard = hard.map_or(Val::Arr(vec![]), |row| {
                    let (ids, weights, counts) = (row.get("IdList").arr(), row.get("WeightList").arr(), row.get("CountList").arr());
                    let total = pysum(weights).f();
                    let each: f64 = (0..ids.len()).map(|i| {
                        let n = weights[i].f() / total * counts[i].f();
                        if merges.first("Id", &ids[i]).is_some() { n / need.get("PieceMergeCount").f() } else { n }
                    }).sum();
                    let gate = b.get("EntryConditionIdDict").get("Hard");
                    if !gate.truthy() { return Val::Arr(vec![]); }
                    let gate = or_json(w.d.t("TbConditionInfo").one("ClassId", gate.clone()).get("Condition"), "{}");
                    if gate.get("CombatRating").truthy() { arr![gate.get("CombatRating").f(), runs.f() * each] } else { Val::Arr(vec![]) }
                });
                let score = |difficulty: &str| w.d.t("TbDailyDungeonDestinyInfo").rows.iter()
                    .find(|x| x.get("DungeonBattleId").i() == b.get("DungeonBattleId").i() && x.get("Difficulty").s() == difficulty)
                    .map_or(0, |x| x.get("DestinyScore").get("S").i());
                let score = arr![score("Normal"), score("Hard")];
                // a run's rooms, Normal and Hard: [items, what they change by if every piece ascends, Mythics if every piece ascends]
                let rooms = Val::Arr(["Normal", "Hard"].iter().map(|difficulty| {
                    let (got, up, mythic) = run_rooms(w, start, difficulty, &mut HashMap::new());
                    arr![omap_obj(&got), omap_obj(&up), mythic]
                }).collect());
                let lines: Vec<(String, Val)> = other_lines(w).into_iter().map(|line| {
                    let set: Vec<Val> = set_of(&gear_slots(w, &line)).into_iter().map(|p| p.unwrap_or_else(|| panic!("a dungeon set without a piece for {line}"))).collect();
                    (line, Val::Arr(set))
                }).collect();
                let mut row = obj! {"rooms" => rooms, "score" => score, "hard" => hard, "level" => level, "days" => days, "map" => entry, "pieces" => pieces, "per_day" => runs.f() * each, "ore" => ore, "melt" => melt, "loose" => arr![loose(as_shards), loose(hard_shards)],
                    "shard" => ids[1].i(), "broken" => broken, "extra" => arr![as_shards * extra, hard_shards * extra], "shard_pays" => Val::Obj(stones(&ids[1], 1.0).into_iter().map(|(k, v)| (k, Val::Float(v))).collect()),
                    "rating" => rating, "rank" => rank, "runs" => runs.f(), "hold" => settings.rows[0].get("DailyDungeonSetting").get("DailyDungeonMaxLimitCount").f()};
                if let (Val::Obj(o), false) = (&mut row, w.parity) { o.push(("lines".into(), Val::Obj(lines))); }
                dungeons.push(row);
            }
        }
    }
    obj! {"per_hour" => hang.get("HourlyOutput"), "afk" => omap_obj(&afk), "melt" => omap_obj(&melt), "dungeons" => dungeons,
        "buy" => settings.rows[0].get("DailyDungeonSetting").get("DailyDungeonBuyCostCountList").clone(),
        "buy_item" => settings.rows[0].get("DailyDungeonSetting").get("DailyDungeonBuyCostItemId").clone()}
}

// ---------------------------------------------------------------- Demon Battlefield
/// The tracks' gates [map, region that must be cleared or -1, rank] and every layer in order with the Power the game
/// recommends (its third rating, C: StagePartInfoDemonBattlefield.GetCombatRating) and its first-clear rewards.
pub fn demon_battlefield(w: &World) -> Val {
    let conditions = w.d.t("TbConditionInfo");
    let limits = w.d.t("TbFunctionLimitInfo");
    let mut gates = Vec::new();
    for track in 1..=4i64 {
        let row = limits.rows.iter().find(|r| r.get("Type").s() == "DemonBattlefield" && r.get("Key0").i() == track).expect("track without a gate");
        let (mut map, mut region, mut rank) = (0i64, -1i64, String::from("Blackiron"));
        let mut open = vec![or_json(row.get("Condition"), "{}")];
        while let Some(c) = open.pop() {
            if c.get("MapClassId").truthy() {
                map = c.get("MapClassId").i();
                if c.get("Region").truthy() { region = c.get("Region").i(); }
            }
            if c.get("SubRank").truthy() { rank = c.get("SubRank").key(); }
            if c.get("Ids").truthy() {
                for id in c.get("Ids").arr() {
                    open.push(or_json(conditions.one("ClassId", id.clone()).get("Condition"), "{}"));
                }
            }
        }
        gates.push(arr![map, region, rank]);
    }
    let parts = w.d.t("TbStagePartInfoDemonBattlefield");
    let mut rows: Vec<&Val> = parts.rows.iter().collect();
    rows.sort_by_key(|r| (r.get("EntryIndex").i(), r.get("Layer").i(), r.get("Id").i()));
    let stages = w.d.t("TbStageInfo");
    let mut layers = Vec::new();
    for r in rows {
        let stage = stages.one("Id", r.get("Id").clone());
        let mut got: OMap<i64, f64> = OMap::new();
        for rule in stage.get("Awards").arr() {
            for (&item, &n) in rule_expected(w, rule).iter() {
                *got.entry(item, || 0.0) += n;
            }
        }
        let got = Val::Obj(got.iter().map(|(i, n)| (i.to_string(), Val::Float(*n))).collect());
        layers.push(arr![r.get("EntryIndex").i(), r.get("CombatRating").at(2).f(), got]);
    }
    obj! {"gates" => gates, "layers" => layers}
}

// ---------------------------------------------------------------- Crucible of Hieromon (SecretArea) and Split Mirage (JointStrike)
/// Per event: [[[map, region] any one of which opens it], [[rank, [[days open, [[item, count]]]]]]] with each phase's whole daily step
/// track (TbStepAwardInfo), phases in their Index order.
pub fn daily_events(w: &World) -> Val {
    let limits = w.d.t("TbFunctionLimitInfo");
    let mut out = Vec::new();
    for (function, table) in [("SecretArea", "TbSecretAreaPhaseInfo"), ("JointStrike", "TbJointStrikePhaseInfo")] {
        // the function's own lock is Key0 = 0: either a region, or stage conditions (beat a Hieromon on any island)
        // whose stages TbStageMapLocationInfo places on the maps
        let row = limits.rows.iter().find(|r| r.get("Type").s() == function && r.get("Key0").i() == 0).expect("event without a gate");
        let gate = or_json(row.get("Condition"), "{}");
        let mut open: Vec<(i64, i64)> = Vec::new();
        let places = w.d.t("TbStageMapLocationInfo");
        let conditions = w.d.t("TbConditionInfo");
        if gate.get("Region").i() > 0 { open.push((gate.get("MapClassId").i(), gate.get("Region").i())); }
        for id in gate.get("Ids").arr().iter() {
            let Some(c) = conditions.rows.iter().find(|r| r.get("ClassId").i() == id.i()) else { continue };
            let stage = or_json(c.get("Condition"), "{}").get("StageId").i();
            for place in places.rows.iter().filter(|r| r.get("StageId").i() == stage) {
                let params = crate::val::parse(&place.get("Params").s().replace('\'', "\""));
                for (map, regions) in params.get("RegionInfos").obj().iter() {
                    for region in regions.arr().iter() { open.push((map.parse().unwrap_or(0), region.i())); }
                }
            }
        }
        assert!(!open.is_empty(), "no place opens {function}");
        let open = Val::Arr(open.iter().map(|(map, region)| arr![*map, *region]).collect());
        let phases = w.d.t(table);
        let tiers = reached_tiers(w, table);
        let mut ranks: OMap<String, Vec<(i64, Val)>> = OMap::new();
        for r in &phases.rows {
            let group = r.get("DailyStepAwardId").i();
            let mut got: OMap<i64, f64> = OMap::new();
            for step in ladder_of(w, group).into_iter().take(tiers) {
                for (&item, &n) in rule_expected(w, step.get("RewardId")).iter() {
                    *got.entry(item, || 0.0) += n;
                }
            }
            let got = Val::Obj(got.iter().map(|(i, n)| (i.to_string(), Val::Float(*n))).collect());
            ranks.entry(r.get("Rank").key(), Vec::new).push((r.get("Index").i(), arr![r.get("OpenDays").i(), got]));
        }
        let ranks: Vec<Val> = ranks.iter().map(|(rank, list)| {
            let mut list = list.clone();
            list.sort_by_key(|x| x.0);
            arr![rank.clone(), Val::Arr(list.into_iter().map(|x| x.1).collect())]
        }).collect();
        out.push(arr![open, Val::Arr(ranks)]);
    }
    Val::Arr(out)
}

/// A step ladder's tiers, lowest score first.
fn ladder_of(w: &World, group: i64) -> Vec<Val> {
    let mut out: Vec<Val> = w.d.t("TbStepAwardInfo").rows.iter().filter(|s| s.get("Index").i() == group).cloned().collect();
    out.sort_by_key(|s| s.get("Score").i());
    out
}

/// How many tiers of an event's daily ladder a free team is taken to reach (A, user 2026-12-28): up to the last one with
/// Stellatie (110), past which there are only gifts and Rolla. A ladder that pays no Stellatie (Split Mirage) stops
/// before the tiers that pay Rolla alone.
pub(crate) fn reached_tiers(w: &World, table: &str) -> usize {
    let groups: std::collections::BTreeSet<i64> = w.d.t(table).rows.iter().map(|r| r.get("DailyStepAwardId").i()).collect();
    let last = |want: &dyn Fn(&OMap<i64, f64>) -> bool| groups.iter().filter_map(|&g| {
        ladder_of(w, g).iter().rposition(|s| want(&rule_expected(w, s.get("RewardId")))).map(|i| i + 1)
    }).max();
    last(&|got| got.iter().any(|(&i, _)| i == 110))
        .or_else(|| last(&|got| got.iter().any(|(&i, _)| i != 1)))
        .expect("empty ladder")
}

/// What the Gameplay season score counts (TbAstrologicalSeasonConfig.GamePlayRecordTypes; C: PlayerSeasonRecord*DataWrap.GetScore).
pub fn destiny_sources(w: &World) -> Val {
    // Demon Battlefield: a score range for every range of passed layers, per entry
    let demon: Vec<Val> = w.d.t("TbDemonBattlefieldDestinyInfo").rows.iter()
        .map(|r| arr![r.get("EntryIndex").clone(), r.get("LayerMin").clone(), r.get("LayerMax").clone(), r.get("DestinyScoreMin").clone(), r.get("DestinyScoreMax").clone()])
        .collect();
    // the season's island, fully explored: its top score
    let mut map: OMap<i64, i64> = OMap::new();
    for t in ["TbMapProgressDestinyInfo", "TbMapGroupRegionProgressDestinyInfo", "TbMapGroupProgressDestinyInfo"] {
        for r in &w.d.t(t).rows {
            let e = map.entry(r.get("Season").i(), || 0);
            *e = (*e).max(r.get("DestinyScoreMax").i());
        }
    }
    // Arena and Team Challenges rank players against each other: only the lowest ranked score is counted
    let mut arena: OMap<i64, i64> = OMap::new();
    for r in &w.d.t("TbArenaDestinyInfo").rows {
        let (s, v) = (r.get("Season").i(), r.get("DestinyScoreBtm").i());
        let e = arena.entry(s, || v);
        *e = (*e).min(v);
    }
    let mut team: OMap<i64, i64> = OMap::new();
    for r in w.d.t("TbTeamChallengeDestinyInfo").rows.iter().filter(|r| r.get("ServerRangeType").s() == "Planes") {
        let (s, v) = (r.get("Season").i(), r.get("DestinyScore").i());
        let e = team.entry(s, || v);
        *e = (*e).min(v);
    }
    // Crucible: every phase scores its value times the best share of the boss's health taken off; the share is the
    // Stellatie tier's (its ladder score is in hundredths of a percent). Per rank: [score a phase, days a phase]
    let tiers = reached_tiers(w, "TbSecretAreaPhaseInfo");
    let mut sum: OMap<String, (f64, f64, f64)> = OMap::new();
    let scores = w.d.t("TbSecretAreaDestinyInfo");
    for r in &w.d.t("TbSecretAreaPhaseInfo").rows {
        let rank = r.get("Rank").key();
        let Some(score) = scores.rows.iter()
            .find(|x| x.get("Rank").key() == rank && x.get("Index").i() == r.get("Index").i()) else { continue };
        let ladder = ladder_of(w, r.get("DailyStepAwardId").i());
        let share = ladder[tiers.min(ladder.len()) - 1].get("Score").f() / 10_000.0;
        let e = sum.entry(rank, || (0.0, 0.0, 0.0));
        e.0 += score.get("DestinyScore").f() * share;
        e.1 += r.get("OpenDays").f();
        e.2 += 1.0;
    }
    let mut crucible: OMap<String, Val> = OMap::new();
    for (rank, &(score, days, n)) in sum.iter() {
        crucible.set(rank.clone(), arr![score / n, days / n]);
    }
    let int_map = |m: &OMap<i64, i64>| Val::Obj(m.iter().map(|(k, v)| (k.to_string(), Val::Int(*v))).collect());
    let types: Vec<Val> = w.d.t("TbAstrologicalSeasonConfig").rows.iter()
        .map(|r| arr![r.get("Season").clone(), r.get("GamePlayRecordTypes").clone()]).collect();
    obj! {"demon" => demon, "map" => int_map(&map), "arena" => int_map(&arena), "team" => int_map(&team),
        "crucible" => omap_obj(&crucible), "types" => types}
}

// ---------------------------------------------------------------- mop-up tools
/// user-measured (facts S010): what one tool paid on the usual mine at Elite I, divided by that rank's x3.35.
fn measured_hit(tool: i64) -> (i64, f64) {
    match tool {
        100 => (41300, 515.2 / 5.75),
        101 => (1, 2680.0 / 3.35),
        102 => (42200, 536.0 / 3.35),
        103 => (41400, 257.0 / 3.35),
        _ => panic!("no measured hit for mop-up tool {tool}"),
    }
}

/// Average damage of one tool hit (facts MU001): the realm's attack prop x (1 + crit rate x crit power), from level curve
/// MOP_UP_CURVE (the same at every level). The +/- DamageFloat averages out.
const MOP_UP_CURVE: i64 = 100;

fn mop_up_damage(w: &World, dungeon: &Val) -> f64 {
    let prop = |col: &str| {
        let name = dungeon.get(col).s();
        let raw = w.curves.row(MOP_UP_CURVE, 1).iter().find(|p| &*p.0 == name).unwrap_or_else(|| panic!("no {name} on curve {MOP_UP_CURVE}")).1;
        if w.floats.contains(name) { raw as f64 / 10000.0 } else { raw as f64 }
    };
    prop("AttackProp") * (1.0 + prop("CritRateProp") * prop("CritPowerProp"))
}

/// {tool: paid ore broken by one hit of it}: its damage over the Durability of what spawns (MU001; overkill ignored).
pub fn ore_broken(w: &World) -> Val {
    let (rules, mines) = (w.d.t("TbRewardRuleInfo"), w.d.t("TbMopUpMaterialInfo"));
    Val::Obj(w.d.t("TbMopUpDungeonInfo").rows.iter().map(|d| {
        let spawn = rules.one("Id", d.get("GenerateMaterialRuleId").i());
        let (mut n, mut durability) = (0.0, 0.0);
        for (m, wt) in spawn.get("IdList").arr().iter().zip(spawn.get("WeightList").arr()) {
            let mine = mines.one("ClassId", m.i());
            if mine.get("NeedCost").truthy() && mine.get("CanCount").truthy() { n += wt.f(); durability += wt.f() * mine.get("Durability").f(); }
        }
        (d.get("CostDict").obj().iter().next().expect("realm without a tool").0.clone(), Val::Float(mop_up_damage(w, d) * n / durability))
    }).collect())
}

pub fn mop_up(w: &World) -> Val {
    struct Rule {
        items: Val,
        weights: Val,
        counts: Val,
        scale: Val,
        pc: f64,
    }
    let mut rules: HashMap<i64, Rule> = HashMap::new();
    for r in &w.d.t("TbRewardRuleInfo").rows {
        rules.insert(r.get("Id").i(), Rule {
            items: r.get("IdList").clone(),
            weights: r.get("WeightList").clone(),
            counts: r.get("CountList").clone(),
            scale: r.get("SubRankCountId").clone(),
            pc: r.get("Percent").f(),
        });
    }
    // mine -> (attack reward rules, durability, needs cost, break reward rules)
    let mut mines: HashMap<i64, (Val, f64, bool, Val)> = HashMap::new();
    for r in &w.d.t("TbMopUpMaterialInfo").rows {
        mines.insert(r.get("ClassId").i(), (r.get("AttackRewardIds").clone(), r.get("Durability").f(), r.get("NeedCost").truthy(), r.get("BreakRewardIds").clone()));
    }
    let mut out = Vec::new();
    for d in &w.d.t("TbMopUpDungeonInfo").rows {
        let spawn = &rules[&d.get("GenerateMaterialRuleId").i()];
        let mut share: OMap<i64, f64> = OMap::new();
        for (m, wt) in spawn.items.arr().iter().zip(spawn.weights.arr()) {
            let mine = &mines[&m.i()];
            if mine.2 {
                share.set(m.i(), wt.f() * mine.1);
            }
        }
        let total = crate::val::fsum(share.vals.iter().copied());
        // item -> [amount that rises with rank, flat amount]
        let mut pays: OMap<i64, [f64; 2]> = OMap::new();
        // Fixed: an attack rule pays per damage, a break rule once per Durability damage (MU001, MU002; overkill ignored).
        let damage = if w.parity { 1.0 } else { mop_up_damage(w, d) };
        for (&m, &s) in share.iter() {
            let attack = mines[&m].0.arr().iter().map(|rid| (rid, damage));
            let breaks = if w.parity { &[][..] } else { mines[&m].3.arr() };
            let breaks = breaks.iter().map(|rid| (rid, damage / mines[&m].1));
            for (rid, times) in attack.chain(breaks) {
                let r = &rules[&rid.i()];
                let sum = pysum(r.weights.arr()).f();
                for (k, item) in r.items.arr().iter().enumerate() {
                    let p = r.pc * r.weights.at(k).f() / sum;
                    let got = s / total * p.min(1.0) * r.counts.at(k).f() * times;
                    let flat = !(k < r.scale.arr().len() && r.scale.at(k).f() == 6.0);
                    pays.entry(item.i(), || [0.0, 0.0])[flat as usize] += got;
                }
            }
        }
        // A node that costs no tool is opened as it spawns: its break reward, once per `total` damage for each unit of
        // its spawn weight (a paid node takes weight x durability of `total`). MU003.
        for (m, wt) in spawn.items.arr().iter().zip(spawn.weights.arr()) {
            let mine = &mines[&m.i()];
            if w.parity || mine.2 {
                continue;
            }
            for rid in mine.3.arr() {
                let r = &rules[&rid.i()];
                let sum = pysum(r.weights.arr()).f();
                for (k, item) in r.items.arr().iter().enumerate() {
                    let got = wt.f() / total * damage * (r.pc * r.weights.at(k).f() / sum).min(1.0) * r.counts.at(k).f();
                    let flat = !(k < r.scale.arr().len() && r.scale.at(k).f() == 6.0);
                    pays.entry(item.i(), || [0.0, 0.0])[flat as usize] += got;
                }
            }
        }
        for (tool, n) in d.get("CostDict").obj() {
            let tool: i64 = tool.parse().unwrap();
            if w.parity {
                let (main, hit) = measured_hit(tool);
                let mut usual = (share.keys[0], share.vals[0]);
                for (&m, &s) in share.iter() {
                    if s > usual.1 {
                        usual = (m, s);
                    }
                }
                let mut parts = Vec::new();
                for rid in mines[&usual.0].0.arr() {
                    let r = &rules[&rid.i()];
                    let sum = pysum(r.weights.arr()).f();
                    for (k, item) in r.items.arr().iter().enumerate() {
                        if item.i() == main {
                            parts.push(r.counts.at(k).f() * (r.pc * r.weights.at(k).f() / sum).min(1.0));
                        }
                    }
                }
                let table = crate::val::fsum(parts);
                let o = pays.entry(main, || [0.0, 0.0]);
                *o = [o[0] * hit / table, o[1]];
            }
            let n = n.f();
            let items: Vec<Val> = pays.sorted().iter().map(|(i, v)| arr![**i, v[0] / n, v[1] / n]).collect();
            out.push(obj! {"tool" => tool, "items" => items});
        }
    }
    Val::Arr(out)
}

// ---------------------------------------------------------------- map nodes
fn map_entity_groups(w: &World) -> HashMap<i64, Val> {
    w.d.t("TbMapEntityGroupInfo").rows.iter().map(|r| (r.get("Id").i(), r.get("Entitys").clone())).collect()
}

/// expected amount of one entity_rewards.csv row
fn row_value(r: &Val) -> f64 {
    let f = |k: &str| r.get(k).s().parse::<f64>().unwrap_or_else(|_| panic!("bad {k} in entity_rewards.csv"));
    let roll = if r.get("roll_min").s().is_empty() { 1.0 } else { (f("roll_min") + f("roll_max")) / 2.0 };
    f("prob") * f("count") * roll
}

/// Map nodes with a daily cap that cost no stamina: what one touch pays on average, and which maps spawn them.
pub fn daily_nodes(w: &World) -> Val {
    let mut pays: HashMap<i64, OMap<String, f64>> = HashMap::new();
    let mut seen = HashSet::new();
    for r in w.d.csv("data/entities/entity_rewards.csv") {
        let key = (r.get("class_id").s().to_string(), r.get("rule").s().to_string(), r.get("item_id").s().to_string());
        if r.get("source").s() != "class_rule" || r.get("item_id").s().is_empty() || !r.get("condition").s().is_empty()
            || !r.get("mult").s().is_empty() || seen.contains(&key)
        {
            continue;
        }
        seen.insert(key);
        let got = row_value(&r);
        *pays.entry(r.get("class_id").i()).or_insert_with(OMap::new).entry(r.get("item_id").s().to_string(), || 0.0) += got;
    }
    let groups = map_entity_groups(w);
    let mut maps: HashMap<i64, std::collections::BTreeSet<i64>> = HashMap::new();
    for r in &w.d.t("TbMapAreaInfo").rows {
        for g in r.get("RefreshGroups").arr() {
            for c in groups.get(&g.i()).map(|x| x.arr()).unwrap_or(&[]) {
                maps.entry(c.i()).or_default().insert(r.get("ClassId").i());
            }
        }
    }
    let (mut out, mut done) = (Vec::new(), HashSet::new());
    for r in w.d.csv("data/entities/entity_caps.csv") {
        let c = r.get("class_id").i();
        let group = r.get("periodicity_group").s().to_string();
        if r.get("date_type").s() != "Day" || done.contains(&group) || !pays.contains_key(&c) || !maps.contains_key(&c) {
            continue;
        }
        done.insert(group);
        let spawn: Vec<i64> = maps[&c].iter().copied().collect();
        out.push(obj! {"node" => c, "cap" => r.get("max_count").i(), "items" => omap_obj(&pays[&c]), "maps" => spawn});
    }
    Val::Arr(out)
}

fn map_groups(w: &World) -> HashMap<i64, Val> {
    w.d.t("TbMapInfo").rows.iter().map(|r| (r.get("ClassId").i(), r.get("MapGroupId").clone())).collect()
}

/// The capped ingredient nodes: per periodicity group, what one touch pays on each map that spawns it.
pub fn ingredient_nodes(w: &World) -> Val {
    let group_of = map_groups(w);
    let entity_groups = map_entity_groups(w);
    let mut spawns: HashMap<i64, std::collections::BTreeSet<i64>> = HashMap::new();
    for r in &w.d.t("TbMapAreaInfo").rows {
        for g in r.get("RefreshGroups").arr() {
            for c in entity_groups.get(&g.i()).map(|x| x.arr()).unwrap_or(&[]) {
                spawns.entry(c.i()).or_default().insert(r.get("ClassId").i());
            }
        }
    }
    let mut pays: HashMap<(i64, String), OMap<i64, f64>> = HashMap::new();
    let mut seen = HashSet::new();
    for r in w.d.csv("data/entities/entity_rewards.csv") {
        if r.get("source").s() != "class_rule" || r.get("item_id").s().is_empty() || r.get("condition").s().is_empty() {
            continue;
        }
        let cond = crate::val::parse(r.get("condition").s());
        let mg = cond.get("MapGroupId");
        if mg.is_null() {
            continue;
        }
        let key = (r.get("class_id").s().to_string(), mg.key(), r.get("rule").s().to_string(), r.get("item_id").s().to_string());
        if !seen.insert(key) {
            continue;
        }
        let v = row_value(&r);
        *pays.entry((r.get("class_id").i(), mg.key())).or_insert_with(OMap::new).entry(r.get("item_id").i(), || 0.0) += v;
    }
    let mut groups: BTreeMap<String, (i64, BTreeMap<i64, Val>)> = BTreeMap::new();
    for r in w.d.csv("data/entities/entity_caps.csv") {
        if r.get("stage_type").s() != "TouchCook" || r.get("date_type").s() != "Day" {
            continue;
        }
        let c = r.get("class_id").i();
        let e = groups.entry(r.get("periodicity_group").s().to_string()).or_insert_with(|| (r.get("max_count").i(), BTreeMap::new()));
        for &m in spawns.get(&c).into_iter().flatten() {
            let mg = group_of.get(&m).map(|v| v.key()).unwrap_or_else(|| "None".into());
            if let Some(got) = pays.get(&(c, mg)) {
                e.1.entry(m).or_insert_with(|| omap_obj(got));
            }
        }
    }
    Val::Arr(
        groups
            .into_values()
            .map(|(cap, maps)| {
                let maps: Vec<Val> = maps.into_iter().map(|(m, i)| obj! {"map" => m, "items" => i}).collect();
                obj! {"cap" => cap, "maps" => maps}
            })
            .collect(),
    )
}

/// Dish ingredients that can be fetched on demand, as [item, map (0 = any), seconds per unit].
pub fn quick_sources(w: &World) -> Val {
    let mut wanted = HashSet::new();
    for r in &w.d.t("TbCookingInfo").rows {
        for (k, _) in r.get("Materials").obj() {
            wanted.insert(k.parse::<i64>().unwrap());
        }
    }
    let group_of = map_groups(w);
    let entity_groups = map_entity_groups(w);
    let mut spawns: HashMap<(i64, i64), f64> = HashMap::new();
    for r in &w.d.t("TbMapAreaInfo").rows {
        if r.get("RefreshGroups").is_null() {
            continue;
        }
        let m = r.get("ClassId").i();
        for (g, t) in r.get("RefreshGroups").arr().iter().zip(r.get("RefreshIntervals").arr()) {
            for c in entity_groups.get(&g.i()).map(|x| x.arr()).unwrap_or(&[]) {
                let e = spawns.entry((c.i(), m)).or_insert(t.f());
                *e = t.f().min(*e);
            }
        }
    }
    let capped: HashSet<i64> = w.d.csv("data/entities/entity_caps.csv").iter().map(|r| r.get("class_id").i()).collect();
    let mut pays: OMap<(i64, String, i64), f64> = OMap::new();
    let mut seen = HashSet::new();
    for r in w.d.csv("data/entities/entity_rewards.csv") {
        if r.get("source").s() != "class_rule" || r.get("item_id").s().is_empty() || r.get("condition").s().is_empty()
            || capped.contains(&r.get("class_id").i())
        {
            continue;
        }
        let cond = crate::val::parse(r.get("condition").s());
        let mg = cond.get("MapGroupId");
        if mg.is_null() {
            continue;
        }
        let key = (r.get("class_id").s().to_string(), mg.key(), r.get("rule").s().to_string(), r.get("item_id").s().to_string());
        if seen.contains(&key) || !wanted.contains(&r.get("item_id").i()) {
            continue;
        }
        seen.insert(key);
        let v = row_value(&r);
        *pays.entry((r.get("class_id").i(), mg.key(), r.get("item_id").i()), || 0.0) += v;
    }
    let mut best: BTreeMap<(i64, i64), f64> = BTreeMap::new();
    for ((c, mg, item), &got) in pays.iter() {
        for (&(cls, m), &t) in &spawns {
            if cls == *c && group_of.get(&m).map(|v| v.key()).as_ref() == Some(mg) && got > 0.0 {
                let e = best.entry((*item, m)).or_insert(1e12);
                *e = (t / got).min(*e);
            }
        }
    }
    let monster = spawns.iter().filter(|(k, _)| k.0 == 5011).map(|(_, t)| *t).fold(None, |a: Option<f64>, t| {
        Some(a.map_or(t, |a| a.min(t)))
    });
    for (&item, &got) in rule_expected(w, &Val::Int(1200)).iter() {
        if wanted.contains(&item) && got > 0.0 && monster.is_some_and(|m| m != 0.0) {
            best.insert((item, 0), monster.unwrap() / got);
        }
    }
    Val::Arr(best.iter().map(|(&(i, m), &s)| arr![i, m, s]).collect())
}

// ---------------------------------------------------------------- dishes and recipes
/// Permanent-stat dishes and what their seasonings cost in the General shop.
pub fn dishes(w: &World) -> Val {
    let goods = w.d.t("TbShopGoodsInfo");
    let mut rows: Vec<&Val> = goods.rows.iter().filter(|r| (10701..=10708).contains(&r.get("Id").i())).collect();
    rows.sort_by_key(|r| r.get("Id").i());
    let mut season: OMap<i64, f64> = OMap::new();
    for r in rows {
        season.set(r.get("ItemId").i(), r.get("OriginalPrice").f() / r.get("Count").f());
    }
    let full = w.d.t("TbCookingPropEffectFullInfo");
    let mut rows: Vec<&Val> = full.rows.iter().collect();
    rows.sort_by_key(|r| r.get("StartCount").i());
    let mut tiers: HashMap<i64, Vec<Val>> = HashMap::new();
    for r in rows {
        tiers.entry(r.get("CookingId").i()).or_default().push(arr![r.get("StartCount"), r.get("Efficiency").f() / 10000.0]);
    }
    let items = w.d.t("TbItemInfo");
    let mut list = Vec::new();
    for r in &w.d.t("TbCookingInfo").rows {
        let cid = r.get("Id").i();
        let mats = r.get("Materials");
        let prop = r.get("EffectInfos").get("Prop");
        if !tiers.contains_key(&cid) || mats.obj().is_empty() || !prop.truthy() {
            continue;
        }
        let rank = items.one("ClassId", cid).get("Rank").i();
        let row = w.curves.row(prop.get("PropId").i(), rank);
        let cond = r.get("Condition");
        let recipe = if cond.has("ClassId") { cond.get("ClassId").clone() } else { Val::Int(0) };
        let mats: Vec<Val> = mats.obj().iter().map(|(k, v)| arr![k.parse::<i64>().unwrap(), v]).collect();
        let props = prop
            .get("PropTypes")
            .arr()
            .iter()
            .filter_map(|p| row.iter().find(|x| &*x.0 == p.s()).map(|x| (x.0.to_string(), Val::Int(x.1))))
            .fold(OMap::new(), |mut m: OMap<String, Val>, (k, v)| {
                m.set(k, v);
                m
            });
        list.push(obj! {"id" => cid, "recipe" => recipe, "mats" => mats, "props" => omap_obj(&props), "tiers" => tiers[&cid].clone()});
    }
    let season: Vec<Val> = season.iter().map(|(k, v)| arr![*k, *v]).collect();
    obj! {"list" => list, "season" => season}
}

pub fn recipe_prices(w: &World) -> Val {
    Val::Arr(
        w.d.t("TbAuctionGoodsInfo")
            .rows
            .iter()
            .filter(|r| r.get("FirstCatalog").s() == "CatalogCookingFormula")
            .map(|r| arr![r.get("ClassId"), r.get("Price")])
            .collect(),
    )
}

/// Blessing cards (T: TbHomeVisitBlessingCardInfo): the expected items of a companion's card left at home (per day),
/// of a player's card received and of a card sent (per card), and the card's item. A card's target
/// is the home's owner, its self awards go to the sender.
pub fn home_visitors(w: &World) -> Val {
    let setting = w.d.t("TbGameSettings").rows[0].get("HomeVisitSetting").clone();
    let cards = w.d.t("TbHomeVisitBlessingCardInfo");
    let card_item = setting.get("DefaultCardItemId").i();
    let npc = w.d.t("TbHomeVisitNpcBlessingInfo").one("NpcClassId", setting.get("DefaultNpcBlessingInfoId").i()).get("CardId").i();
    let companion = cards.one("Id", npc);
    let player = cards.rows.iter().find(|r| r.get("ItemIds").arr().iter().any(|i| i.i() == card_item))
        .unwrap_or_else(|| panic!("no blessing card takes item {card_item}"));
    let pays = |rules: &Val, times: f64| -> Val {
        let mut items: std::collections::BTreeMap<i64, f64> = std::collections::BTreeMap::new();
        for rid in rules.arr() {
            for (i, n) in crate::events::rule_items(w, rid) {
                *items.entry(i).or_insert(0.0) += n * times;
            }
        }
        Val::Arr(items.iter().map(|(k, v)| arr![*k, *v]).collect())
    };
    obj! {
        // a couple of companions call each day (user): the base visit and the extra one
        "companion" => pays(companion.get("TargetAwardRuleIds"), setting.get("DailyNpcBlessingBaseNum").f() + setting.get("DailyNpcBlessingExtraNum").f()),
        "received" => pays(player.get("TargetAwardRuleIds"), 1.0),
        "sent" => pays(player.get("SelfAwardRuleIds"), 1.0),
        "received_cap" => setting.get("DailyReceiveCardAwardCountLimit").i(),
        "card" => card_item
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn general_shop_sells_at_its_discounts() {
        let w = World::load(crate::data::Data::new(std::path::PathBuf::from("../..")));
        let shop = general_shop(&w);
        let line = |rank: &str, item: i64| {
            let at = subranks().iter().position(|s| s == rank).unwrap();
            let l = shop.get("offers").at(at).arr().iter().find(|x| x.at(0).i() == item).unwrap().clone();
            (l.at(1).f(), l.at(2).f() / l.at(1).f())
        };
        let close = |a: (f64, f64), n: f64, each: f64| assert!((a.0 - n).abs() < 1e-6 && (a.1 - each).abs() < 1e-6, "{a:?}");
        // Raw Ore: 10 Rolla at a mean 0.8, in bigger lots at every rank; Stellatie at a mean 0.4
        close(line("Bronze1", 41300), 900.0, 8.0);
        close(line("Gold3", 41300), 2250.0, 8.0);
        close(line("Gold3", 42200), 2250.0, 6.4);
        close(line("Gold3", 110), 0.1, 20_000.0);
    }

    #[test]
    fn general_shop_lists_each_lot_with_its_odds_and_discounts() {
        let w = World::load(crate::data::Data::new(std::path::PathBuf::from("../..")));
        let shop = general_shop(&w);
        let at = subranks().iter().position(|s| s == "Gold3").unwrap();
        let lots = shop.get("lots").at(at).arr();
        // a shelf holds as many lots as the shop draws
        let drawn: f64 = w.d.t("TbShopInfo").one("Id", crate::table_rules::general_shop_id(&w)).get("GroupRandomCounts").arr().iter().map(|x| x.f()).sum();
        assert!((lots.iter().map(|l| l.at(3).f()).sum::<f64>() - drawn).abs() < 1e-6);
        // the lots add up to the averaged line: Raw Ore count and mean price
        let line = shop.get("offers").at(at).arr().iter().find(|x| x.at(0).i() == 41300).unwrap();
        let mean = |l: &Val| l.at(4).arr().iter().map(|x| x.f()).sum::<f64>() / l.at(4).arr().len() as f64;
        let ore: Vec<&Val> = lots.iter().filter(|l| l.at(0).i() == 41300).collect();
        assert!((ore.iter().map(|l| l.at(3).f() * l.at(1).f()).sum::<f64>() - line.at(1).f()).abs() < 1e-6);
        assert!((ore.iter().map(|l| l.at(3).f() * l.at(2).f() * mean(l)).sum::<f64>() - line.at(2).f()).abs() < 1e-6);
    }

    #[test]
    fn a_team_is_taken_to_reach_the_stellatie_tier() {
        let w = World::load(crate::data::Data::new(std::path::PathBuf::from("../..")));
        // Crucible: ten of twenty tiers, which is 18% of the boss at the lower ranks; Split Mirage: all but the Rolla-only one
        assert_eq!(reached_tiers(&w, "TbSecretAreaPhaseInfo"), 10);
        assert_eq!(reached_tiers(&w, "TbJointStrikePhaseInfo"), 11);
        let all = destiny_sources(&w);
        assert_eq!(all.get("crucible").get("Silver").at(0).f(), 180.0);
        assert_eq!(all.get("arena").get("1").i(), 1000);
    }

    #[test]
    fn hard_dungeons_pay_more_of_the_same_set() {
        let w = World::load(crate::data::Data::new(std::path::PathBuf::from("../..")));
        let all = gear_sources(&w);
        let of = |map: i64| all.get("dungeons").arr().iter().filter(|d| d.get("map").i() == map).cloned().collect::<Vec<_>>();
        let ratings: Vec<i64> = of(14).iter().map(|d| d.get("hard").at(0).f() as i64).collect();
        assert_eq!(ratings, [2_350_000, 5_000_000, 7_700_000, 12_500_000, 20_000_000]);
        // Season 1's second tier: 2.8% a piece, 1.1% a Divine one, else 10 of the 100 shards
        let d = &of(13)[1];
        let runs = d.get("runs").f();
        assert!((d.get("hard").at(1).f() / runs - (0.028 + 0.011 + 0.961 * 0.1)).abs() < 1e-9);
        assert!((d.get("per_day").f() / runs - (0.02 + 0.98 * 0.08)).abs() < 1e-9);
        // Its Hard rooms: two bosses drop a Legendary that can ascend to a Mythic, and nothing is lost but its melt-down
        let hard = d.get("rooms").at(1);
        assert!((hard.at(2).f() - 2.0).abs() < 1e-9);
        assert!((hard.at(0).get("41301").f() - 20.0).abs() < 1e-9);
        assert!((d.get("rooms").at(0).at(2).f() - 1.0).abs() < 1e-9);
    }
}

/// Affection Prayers: tokens a week at most, the rank they open at, tokens a prayer, and what one pays: [item, amount, grows with the rank].
pub fn affection(w: &World) -> Val {
    let (settings, gachas, chests) = (w.d.t("TbGameSettings"), w.d.t("TbGachaInfo"), w.d.t("TbChestInfo"));
    let set = &settings.rows[0];
    let gacha = gachas.rows.iter().find(|r| r.get("GachaType").key() == "Friend").expect("no Affection Prayer");
    let chest = chests.one("ClassId", gacha.get("ChestId").i());
    let token = set.get("FriendCoinItemId").i();
    let limits = w.d.t("TbFunctionLimitInfo");
    let gate = limits.rows.iter().find(|r| r.get("Type").key() == "Friend").expect("friends have no gate");
    let gives: Vec<Val> = chest.get("RewardRules").arr().iter().flat_map(|rule| crate::regions::rule_rewards(w, rule))
        .filter_map(|r| r.item.map(|i| arr![i, r.value, r.ranked as i64])).collect();
    obj! {"token" => token, "week" => set.get("FriendCoinWeeklyLimit").clone(), "rank" => gate.get("Condition").get("SubRank").clone(),
        "cost" => chest.get("CostItems").get(&token.to_string()).clone(), "gives" => gives}
}
