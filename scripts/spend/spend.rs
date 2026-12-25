//! Spending strategies played on a private copy of the planner (scripts/spend/setup.py copies this file into
//! work/rust/src/planner/spend.rs and patches the copy to call it). sim_port is not changed.
use super::model::{model, DawnOffer, Trade};
use super::walk::{State, DAWN};
use std::collections::HashMap;
use std::sync::OnceLock;

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Strat { Planner, Relics, Gems, List }

#[derive(Clone, Debug)]
pub struct Cfg {
    pub strat: Strat,
    /// sell spare gear shards instead of melting them
    pub shards: bool,
    /// sell every tier 5 gem and every sellable dish (ingredients are sold by the planner already)
    pub sell_all: bool,
    /// what a sale fetches: "low" (table lowest price), "std", "high" (table highest)
    pub level: &'static str,
    /// Some(seed): the shops' offers are drawn at random; None: the planner's even spread of the odds
    pub seed: Option<u64>,
    /// the planner sees the real draws of the coming days
    pub know: bool,
    /// (rank name, item id) -> most to pay per unit, for Strat::List
    pub list: HashMap<(String, i64), f64>,
}

static CFG: OnceLock<Cfg> = OnceLock::new();
pub fn set(c: Cfg) { CFG.set(c).expect("set once"); }
pub fn cfg() -> &'static Cfg {
    CFG.get_or_init(|| Cfg { strat: Strat::Planner, shards: false, sell_all: false, level: "std", seed: None, know: false, list: HashMap::new() })
}

pub fn sell_price(t: &Trade) -> f64 { match cfg().level { "low" => t.min, "high" => t.max, _ => t.std } }
pub fn sell_all() -> bool { cfg().sell_all }
pub fn keeps_gems() -> bool { cfg().strat == Strat::Gems }
pub fn sells_shards() -> bool { cfg().shards }

/// Spare gear pieces sold as their 100 shards (T: TbEquipPieceMergeInfo) instead of melted. Mythic shards sell at 25
/// standard, Divine at 40 (T: TbItem market rows); dungeons that melt into Divinecraft Stone drop the latter.
pub fn shard_sale(melt_item: i64, pieces: f64) -> f64 {
    let (std, min, max) = if melt_item == 41302 { (40.0, 1.0, 50.0) } else { (25.0, 1.0, 30.0) };
    let each = match cfg().level { "low" => min, "high" => max, _ => std };
    let gross = pieces * 100.0 * each;
    gross * 0.9
}

/// Dawnium received per kind of sale: ingredients, dishes, gems, shards.
pub static SOLD: std::sync::Mutex<[f64; 4]> = std::sync::Mutex::new([0.0; 4]);
pub fn count(kind: usize, net: f64) { SOLD.lock().unwrap()[kind] += net; }

// ------------------------------------------------------------------ random shop draws
fn mix(mut x: u64) -> u64 {
    x = x.wrapping_add(0x9E37_79B9_7F4A_7C15);
    x = (x ^ (x >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    x ^ (x >> 31)
}
fn unit(seed: u64, a: u64, day: u32) -> f64 { (mix(mix(seed ^ (a << 32)) ^ day as u64) >> 11) as f64 / (1u64 << 53) as f64 }
fn index(o: &DawnOffer) -> u64 { model().offers.iter().position(|x| std::ptr::eq(x, o)).unwrap_or(0) as u64 }

pub(crate) fn visit_roll(day: u32, k: u64) -> Option<f64> { cfg().seed.map(|s| unit(s ^ 0x5151, k, day)) }

/// Whether the merchant shows offer `o` on `day` (random draws): the day's expected meetings as one chance.
fn merchant_today(s: &State, o: &DawnOffer, seed: u64, day: u32) -> bool {
    let throws = s.merch_rolls / s.day.max(1) as f64;
    unit(seed, index(o), day) < (throws * super::MERCH_VISIT * o.chance).min(1.0)
}

/// Some(..) when random draws decide the offer; None to leave it to the planner.
pub(crate) fn on_offer(s: &State, o: &DawnOffer, bought: i64) -> Option<Option<(f64, f64)>> {
    let seed = cfg().seed?;
    match o.kind.as_str() {
        "daily" => Some((bought == 0 && unit(seed, index(o), s.day) < o.chance).then_some((o.price, o.count))),
        "merchant" => Some((bought == 0 && merchant_today(s, o, seed, s.day)).then_some((o.price, o.count))),
        _ => None,
    }
}

/// The real draws of a coming day, for the planner that knows them.
pub(crate) fn coming(s: &State, o: &DawnOffer, k: u32) -> Option<Vec<(f64, f64, f64)>> {
    let seed = cfg().seed?;
    if !cfg().know { return None; }
    let day = s.day + k;
    let yes = match o.kind.as_str() {
        "daily" => unit(seed, index(o), day) < o.chance,
        "merchant" => merchant_today(s, o, seed, day),
        _ => return None,
    };
    Some(if yes { vec![(o.price, o.count, 1.0)] } else { vec![] })
}

// ------------------------------------------------------------------ what each strategy may buy
fn relic_badge(item: i64) -> bool { matches!(item, 301 | 302 | 303 | 304 | 311) }

pub(crate) fn allowed(o: &DawnOffer) -> bool {
    match cfg().strat {
        Strat::Planner => true,
        Strat::Relics => relic_badge(o.item),
        Strat::Gems => false,
        Strat::List => cfg().list.keys().any(|k| k.1 == o.item),
    }
}
fn limit(s: &State, item: i64) -> Option<f64> { cfg().list.get(&(s.rank_name().to_string(), item)).copied() }
pub(crate) fn price_ok(s: &State, o: &DawnOffer, unit: f64) -> bool {
    cfg().strat != Strat::List || limit(s, o.item).is_some_and(|x| unit <= x + 1e-9)
}
/// A fixed list takes the offer furthest under its limit first; None: the planner's own value decides.
pub(crate) fn score(s: &State, o: &DawnOffer, unit: f64) -> Option<f64> {
    (cfg().strat == Strat::List).then(|| limit(s, o.item).unwrap_or(0.0) / unit)
}
pub(crate) fn fixed() -> bool { cfg().strat == Strat::List }
pub(crate) fn dishes() -> bool { matches!(cfg().strat, Strat::Planner) }

// ------------------------------------------------------------------ a day
/// Play one day and spend under the configured strategy.
pub fn day(mut s: State) -> State {
    s.advance_day();
    s = super::spend_day(s, &super::Policy);
    if matches!(cfg().strat, Strat::Gems) { buy_gems(&mut s); }
    s
}

/// Tier 5 gems on the Trading Post (standard price, listings assumed): the gem adding the most Power at the goal,
/// taken four at a time because one gem alone may not raise a tier.
fn buy_gems(s: &mut State) {
    let m = model();
    loop {
        let day = s.day;
        let mut best: Option<(f64, i64, f64)> = None;
        for t in m.market.iter().filter(|t| t.kind == "Gem" && day >= t.opens) {
            let gain = s.gem_gain(t.item, 4.0);
            if gain > 1e-9 && best.is_none_or(|b| gain / t.std > b.0) { best = Some((gain / t.std, t.item, t.std)); }
        }
        let Some((rate, item, price)) = best else { return };
        if s.have(DAWN) < price { return; }
        s.dawn_rate = rate;
        s.give(DAWN, -price);
        s.give(item, 1.0);
        s.history.push((s.day, "tier 5 gem (market)"));
    }
}

// ------------------------------------------------------------------ what things are worth, for the price limits
/// (item id, name, unit Power at the goal per unit) for every Dawnium offer item and market item.
pub fn worths(s: &State) -> Vec<(i64, String, f64)> {
    let m = model();
    let mut ids: Vec<i64> = m.offers.iter().map(|o| o.item).chain(m.market.iter().map(|t| t.item)).collect();
    ids.sort_unstable();
    ids.dedup();
    ids.into_iter().map(|i| {
        let gem = m.market.iter().any(|t| t.item == i && t.kind == "Gem");
        let w = if gem { s.gem_gain(i, 4.0) } else { s.worth(i).power };
        // 701: a Mythic shard of the best dungeon, while a slot is still missing its piece
        let w = if i == 701 { s.shard_worth() } else { w };
        (i, m.items.get(&i).cloned().unwrap_or_default(), w)
    }).collect()
}

/// The other shops' lines: (shop, item id, name, count, price, currency id, Power at the goal of the whole line).
pub fn shop_rows(s: &State) -> Vec<(&'static str, i64, String, f64, f64, i64, f64)> {
    let m = model();
    let mut out = vec![];
    let mut row = |shop: &'static str, item: i64, n: f64, price: f64, cur: i64| {
        out.push((shop, item, m.items.get(&item).cloned().unwrap_or_default(), n, price, cur, s.worth(item).power * n));
    };
    for &(item, n, price) in m.shop_offers.get(s.idx).into_iter().flatten() { row("general shop", item, n, price, 1); }
    for &(item, n, price, _) in &m.guild { row("guild shop", item, n, price, 5); }
    for &(item, n, price, _) in &m.arena_goods { row("arena shop", item, n, price, 7); }
    for o in m.island.iter().filter(|o| s.has_entered(o.map)) { row("island shop", o.item, o.count, o.price, o.coin); }
    out
}
/// Power at the goal of one Rolla.
pub fn rolla_worth(s: &State) -> f64 { s.worth(super::walk::ROLLA).power }

/// Per known dish: what its ingredients may cost at `rate` Power per Dawnium, over their standard price.
pub fn dish_limits(s: &State, rate: f64) -> Vec<(i64, f64)> {
    let m = model();
    let mut best: HashMap<i64, f64> = HashMap::new();
    for (k, _, max, cost, _, _) in s.dish_prices(rate) {
        let d = &m.dishes[k];
        if !s.knows(d) || cost <= 0.0 { continue; }
        for (i, _) in d.mats.iter().filter(|(i, _)| !m.seasonings.contains_key(i)) {
            let e = best.entry(*i).or_insert(0.0);
            *e = e.max(max / cost);
        }
    }
    best.into_iter().collect()
}
