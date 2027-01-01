//! The progression planner.
//!
//! `walk` plays an account hour by hour from server day 1 (map route, fights, promotion, upgrades, Bed,
//! stamina, dailies, commissions, events); `combat` gives Power and fight results; `model` holds the table
//! values (sim_port/data/planner_model.json). This file searches spending policies over the whole run and serves the
//! hub. Numbers that are not table values are listed in `walk::ASSUMPTIONS`.
//! The Home Cart optimizer at the end reads sim_port/data/planner_tables.json.

pub mod combat;
pub mod decide;
pub mod fast;
pub mod grid_gate;
pub mod guide;
pub mod classes;
pub mod guild;
pub mod hunt;
pub mod market;
pub mod model;
pub mod refine;
pub mod strength;
pub mod walk;
pub mod yplay;

pub use walk::{DayRecord, State, ASSUMPTIONS};
use decide::{item_name, Worth};
use std::collections::HashMap;
use walk::DAWN;

/// Widest beam the planner will run: each state is a full walk of the map.
pub const MAX_BEAM: usize = 16;

/// Days a spending policy is judged over.
pub const HORIZON: u32 = 100;

/// What can be done differently over a stretch of days. 0 is always the planner's own choice (decide.rs, walk.rs);
/// the others are only there for search.rs to try.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Choice {
    /// stamina left over from the rank's own materials: 1 Rolla, 2 Raw Ore, 3 Battle Essence
    pub farm: u8,
    /// for the next rank: 1 hold its whole cost, 2 hold nothing
    pub keep: u8,
    /// mop-up tools: 1 use all, 2 use none
    pub tools: u8,
}

impl Choice {
    pub fn name(&self) -> String {
        let farm = ["", "farm Rolla", "farm Raw Ore", "farm Battle Essence"][self.farm as usize];
        let keep = ["", "hold the rank's whole cost", "hold nothing"][self.keep as usize];
        let tools = ["", "use all tools", "keep tools"][self.tools as usize];
        let all: Vec<&str> = [farm, keep, tools].into_iter().filter(|x| !x.is_empty()).collect();
        if all.is_empty() { "as planned".into() } else { all.join(", ") }
    }
}

/// Every shop is bought from by how much Power a purchase adds and for how long (decide.rs). What can be chosen over
/// time is listed by stretch: (first day, choice).
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Policy {
    pub stretches: Vec<(u32, Choice)>,
}

impl Policy {
    pub fn names(&self) -> Vec<&'static str> { vec!["every purchase by the Power it adds at the goal"] }
    pub fn stored() -> Policy { Policy::default() }
    pub fn at(&self, day: u32) -> Choice { self.stretches.iter().rev().find(|x| x.0 <= day).map_or_else(Choice::default, |x| x.1) }
    pub fn to_json(&self) -> String { "{}\n".into() }
}

/// Travelling-merchant visits per Destiny Fruit thrown (T, client draw weights; PL024): the visit is group 4
/// (505 of 10,000), Molly is 150 of 505 in it, shop 51 is 1 of her 3 shops.
pub(crate) const MERCH_VISIT: f64 = 0.0505 * (150.0 / 505.0) / 3.0;

/// Homes visited a day (A: the tables say how often a home has a shop, not how often a player visits one).
const HOMES_A_DAY: f64 = 1.0;

/// Players' blessing cards received a day (A: not in the tables; the tables only cap the rewarded ones).
pub(crate) const CARDS_IN_A_DAY: f64 = 1.0;

/// Whether today's visits meet this home visit offer. Each home rolls one good and discount or nothing
/// (T: TbHomeVisitShopInfo weights, VisitShopActivePercent); the rolls are spread evenly instead of drawn at
/// random, so every offer turns up as often as its chance says.
fn visit_met(day: u32, o: &model::DawnOffer) -> bool {
    let seen = |d: u32| (d as f64 * HOMES_A_DAY).floor() as u64;
    (seen(day.saturating_sub(1))..seen(day)).any(|k| {
        let roll = ((k + 1) as f64 * 0.618_033_988_749_895).fract();
        roll >= o.from && roll < o.from + o.chance
    })
}

/// What an offer costs right now and how many it gives, or None when it is not on offer to this account today.
/// `bought` is how often it was bought today.
fn on_offer(s: &State, o: &model::DawnOffer, bought: i64) -> Option<(f64, f64)> {
    match o.kind.as_str() {
        "daily" => {
            // on offer every 1/chance days, once
            let d = s.day as f64;
            (bought == 0 && (d * o.chance).floor() > ((d - 1.0) * o.chance).floor()).then_some((o.price, o.count))
        }
        "visit" => {
            // A: visits open with the daily tasks (the tables' own unlock level is not found)
            if bought > 0 || s.level() < model::model().tr.consts.daily_level || !visit_met(s.day, o) { return None; }
            let week = |d: u32| (d.max(1) - 1) / 7;
            let made = s.history.iter().filter(|h| week(h.0) == week(s.day) && h.1.ends_with("(home visit)")).count();
            (made < o.weekly).then_some((o.price, o.count))
        }
        "merchant" => {
            let met = (s.merch_rolls * MERCH_VISIT * o.chance).floor() as usize;
            (s.history.iter().filter(|h| h.1 == o.label).count() < met).then_some((o.price, o.count))
        }
        _ => {
            if s.level() < o.level || (o.map > 0 && !s.has_entered(o.map)) { return None; }
            let made = if o.daily { bought } else { s.history.iter().filter(|h| h.1 == o.label).count() as i64 };
            let mut seen = 0;
            let price = o.ladder.iter().find(|(_, times)| { seen += if *times < 0 { i64::MAX / 4 } else { *times }; made < seen })?.0;
            Some((price, o.count * if o.ranked { s.mult() } else { 1.0 }))
        }
    }
}

/// Every offer's Power at the goal per Dawnium as the account stands, at its first price: (offer, price, count, value).
pub fn offer_values(s: &State) -> Vec<(String, f64, f64, f64)> {
    let mut out: Vec<_> = model::model().offers.iter().filter_map(|o| {
        let price = o.ladder.first().map_or(o.price, |x| x.0);
        (price > 0.0).then(|| (o.label.to_string(), price, o.count, s.worth(o.item).power * o.count / price))
    }).collect();
    out.sort_by(|a, b| b.3.total_cmp(&a.3));
    out
}

/// Spend the day's Dawnium: the offer adding the most Power at the goal per Dawnium, while what stays covers the reserve
/// that offer has to respect (decide.rs).
fn spend_day(mut s: State, _policy: &Policy) -> State {
    let offers = &model::model().offers;
    let mut bought = vec![0i64; offers.len()];
    loop {
        let spare = s.have(DAWN) - s.hold(DAWN);
        if spare <= 0.0 { break; }
        // (value per Dawnium, offer, price, count)
        let mut best: Option<(f64, usize, f64, f64)> = None;
        for (k, o) in offers.iter().enumerate() {
            let Some((mut price, mut count)) = on_offer(&s, o, bought[k]) else { continue };
            // an unlimited offer is taken in lots of about a tenth of the value block
            if o.ladder.last().is_some_and(|x| x.1 < 0 && x.0 == price) {
                let lots = (spare.min(100.0) / price).floor().max(1.0);
                (price, count) = (price * lots, count * lots);
            }
            let score = s.worth(o.item).power * count / price;
            // an offer that is always there is worth waiting for; one that leaves today is skipped if unaffordable
            if score <= 1e-9 || (price > spare && o.kind != "quick") { continue; }
            if best.is_none_or(|b| score > b.0) { best = Some((score, k, price, count)); }
        }
        // a dish whose missing ingredients are bought competes on the same terms; its stats are permanent
        let scale = s.goal_scale();
        if let Some((rate, dish, price)) = s.dish_offer().filter(|d| best.is_none_or(|b| d.0 * scale > b.0)) {
            let (keep, why) = s.dawn_reserve(rate * scale, |s, i| s.worth(i));
            if price > spare || s.have(DAWN) - price < keep {
                if !why.is_empty() { s.explain("hold Dawnium".into(), why); }
                break;
            }
            s.dawn_rate = rate * scale;
            let name = item_name(model::model().dishes[dish].id);
            s.explain(format!("dish {dish}"), format!("ingredients for {name} ({price:.0} Dawnium): permanent stats, {rate:.2} Power per Dawnium"));
            s.dawn_log.push((s.day, format!("dish ingredients: {name}"), price, rate * scale));
            s.buy_dish(dish, price);
            continue;
        }
        let Some((score, k, price, count)) = best else { break };
        if price > spare { break; }
        let (keep, why) = s.dawn_reserve(score, |s, i| s.worth(i));
        if s.have(DAWN) - price < keep {
            if !why.is_empty() { s.explain("hold Dawnium".into(), why); }
            break;
        }
        let o = &offers[k];
        let w = s.worth(o.item);
        if w.power > 0.0 { s.dawn_rate = score; }
        s.explain(format!("Dawnium {}", o.label), format!("{} {} for {price:.0} Dawnium: +{:.0} Power at the goal", count, o.label, w.power * count));
        s.give(DAWN, -price);
        s.count_buy(o.item, count, 0);
        s.dawn_log.push((s.day, o.label.to_string(), price, score));
        s.use_item(o.item, count);
        s.history.push((s.day, o.label));
        bought[k] += 1;
    }
    s
}

/// Play `days` days from `start` under one spending policy. `each` sees the account at the end of every day.
pub fn play(mut s: State, days: u32, policy: &Policy, mut each: impl FnMut(&State)) -> State {
    for _ in 0..days {
        s.choice = policy.at(s.day + 1);
        s.advance_day();
        s = spend_day(s, policy);
        each(&s);
    }
    s
}

/// How good a policy is: rank, level and regions cleared at the end, then the average of log Power over every day,
/// so an early gain counts as well as a late one.
pub type Score = (usize, u32, usize, i64);

pub fn evaluate(start: &State, days: u32, policy: &Policy) -> Score {
    let mut sum = 0.0;
    let end = play(start.clone(), days, policy, |s| sum += s.power().max(1.0).ln());
    (end.idx, end.level(), end.cleared_count(), (sum / days.max(1) as f64 * 1e5) as i64)
}

/// One rule only: score it.
#[cfg(not(target_arch = "wasm32"))]
pub fn search(start: &State, days: u32, mut log: impl FnMut(&str)) -> (Policy, Score) {
    let policy = Policy::stored();
    let score = evaluate(start, days, &policy);
    log(&format!("{:?}: {score:?}", policy.names()));
    (policy, score)
}

/// Play `days` days under the stored policy (the beam width of the old day-by-day search is no longer used).
pub fn plan(start: State, days: u32, _beam_width: usize, each: impl FnMut(&State)) -> State {
    play(start, days, &Policy::stored(), each)
}

pub fn beam_search_from(start: State, days: u32, beam_width: usize) -> State {
    plan(start, days, beam_width, |_| {})
}
pub fn beam_search(days: u32, beam_width: usize) -> State {
    beam_search_from(State::new_day1(), days, beam_width)
}

/// JSON result for the browser / WASM C ABI (`sxs_plan_opt`).
pub fn plan_opt_json(days: u32, beam_width: usize) -> String {
    plan_opt_json_ex(days, beam_width, false)
}

/// JSON result with optional Monthly Pass (+200 D/day, +5% XP).
pub fn plan_opt_json_ex(days: u32, beam_width: usize, monthly_pass: bool) -> String {
    let mut start = State::new_day1();
    start.monthly_pass = monthly_pass;
    let best = beam_search_from(start, days, beam_width);
    let mut counts: HashMap<&'static str, usize> = HashMap::new();
    for &(_, act) in &best.history { *counts.entry(act).or_insert(0) += 1; }
    let mut ranked: Vec<_> = counts.into_iter().collect();
    ranked.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    let mix = ranked.iter().map(|(a, n)| format!("\"{}\":{}", a, n)).collect::<Vec<_>>().join(",");
    let relics = best.relic_info().1;
    format!(
        "{{\"day\":{},\"level\":{},\"cap\":{},\"rank_idx\":{},\"rank\":\"{}\",\"power\":{:.0},\"regions_cleared\":{},\"gear_up\":{},\"slot_lv\":{},\"stell_pulled\":{},\"relics\":{:.2},\"pet_lv\":{},\"comp_aff\":{},\"goddess\":{},\"monthly_pass\":{},\"actions\":{{{}}}}}",
        best.day, best.level(), best.level_cap(), best.idx, best.rank_name(), best.power(), best.cleared_count(),
        best.up, best.slot, best.pulled, relics, best.pet_lv(), best.affinity_level(), best.goddess, monthly_pass, mix
    )
}

// ------------------------------------------------------------------ exact table-driven Home Cart optimizer
const CART_TABLE_JSON: &str = include_str!("../../data/planner_tables.json");
const CART_NAMES: [&str; 7] = ["Wood", "Stone", "Rolla", "Raw Ore", "Chrono Sand", "Enlightenment", "Basic Treats"];
/// Rolla value of one unit of a Cart income (TbItemInfo.Price).
fn cart_val(c: usize) -> f64 { model::model().tr.consts.carts[c].2 }

#[derive(Clone)]
struct CartRow {
    target_lv: usize,
    wood: f64,
    stone: f64,
    rolla: f64,
    hourly: f64,
}

#[derive(Clone)]
struct CState {
    lvs: [usize; 7],
    wood: f64,
    stone: f64,
    rolla: f64,
    total_output_r: f64,
    moves: Vec<(u32, usize, usize)>,
}

/// Exact table-driven Cart Beam Search accepting live backpack resources (`wood, stone, rolla`).
pub fn cart_opt_json(start_lvs: [usize; 7], wood: f64, stone: f64, rolla: f64, days: u32, beam_width: usize) -> String {
    let j = crate::json::parse(CART_TABLE_JSON);
    let carts_obj = j.get("carts");
    let mut carts: [Vec<CartRow>; 7] = Default::default();
    for i in 0..7 {
        let key = (i + 3).to_string();
        for item in carts_obj.get(&key).arr() {
            let a = item.arr();
            carts[i].push(CartRow {
                target_lv: a[0].f() as usize,
                wood: a[1].f(),
                stone: a[2].f(),
                rolla: a[3].f(),
                hourly: a[4].f(),
            });
        }
    }
    let cost_of = |cid: usize, cur: usize| carts[cid].iter().find(|r| r.target_lv == cur + 1);
    let hourly_of = |cid: usize, lv: usize| -> f64 {
        if lv <= 1 {
            return carts[cid].first().map(|r| r.hourly / 1.1).unwrap_or(0.0);
        }
        carts[cid].iter().rev().find(|r| r.target_lv <= lv).map(|r| r.hourly).unwrap_or(0.0)
    };
    let score_of = |s: &CState, left: f64| -> f64 {
        let mut fut = 0.0;
        for c in 0..7 {
            fut += hourly_of(c, s.lvs[c]) * 24.0 * left * cart_val(c);
        }
        s.total_output_r + fut + s.wood * 20.0 + s.stone * 20.0 + s.rolla
    };

    let mut beam = vec![CState {
        lvs: start_lvs,
        wood,
        stone,
        rolla,
        total_output_r: 0.0,
        moves: Vec::new(),
    }];
    let bw = beam_width.max(1);
    for d in 1..=days {
        let mut next = Vec::new();
        for mut s in beam {
            s.wood += hourly_of(0, s.lvs[0]) * 24.0;
            s.stone += hourly_of(1, s.lvs[1]) * 24.0;
            s.rolla += hourly_of(2, s.lvs[2]) * 24.0;
            for c in 3..7 {
                s.total_output_r += hourly_of(c, s.lvs[c]) * 24.0 * cart_val(c);
            }
            next.push(s.clone());
            for c in 0..7 {
                if let Some(row) = cost_of(c, s.lvs[c]) {
                    if s.wood >= row.wood && s.stone >= row.stone && s.rolla >= row.rolla {
                        let mut b = s.clone();
                        b.wood -= row.wood;
                        b.stone -= row.stone;
                        b.rolla -= row.rolla;
                        b.lvs[c] += 1;
                        b.moves.push((d, c, b.lvs[c]));
                        next.push(b);
                    }
                }
            }
        }
        let left = (days - d) as f64;
        next.sort_by(|a, b| score_of(b, left).partial_cmp(&score_of(a, left)).unwrap_or(std::cmp::Ordering::Equal));
        next.truncate(bw);
        beam = next;
    }

    let best = &beam[0];
    let end_json = best.lvs.iter().map(|v| v.to_string()).collect::<Vec<_>>().join(",");
    let start_json = start_lvs.iter().map(|v| v.to_string()).collect::<Vec<_>>().join(",");
    let moves_json = best
        .moves
        .iter()
        .map(|(d, c, lv)| format!("{{\"day\":{},\"cart\":\"{}\",\"level\":{}}}", d, CART_NAMES[*c], lv))
        .collect::<Vec<_>>()
        .join(",");
    format!(
        "{{\"start\":[{}],\"end\":[{}],\"wood_left\":{:.0},\"stone_left\":{:.0},\"rolla_left\":{:.0},\"moves\":[{}]}}",
        start_json, end_json, best.wood, best.stone, best.rolla, moves_json
    )
}
