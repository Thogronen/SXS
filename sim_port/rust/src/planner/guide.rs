//! Plan from a real account: the server day comes from the server's start date, what the player entered replaces the
//! model's numbers, and the days ahead are played from there. What the player cannot enter yet (map progress, relics,
//! pets, partners, class levels) stays as the model's standard account has it on that day.
use super::{model::model, play, walk::State, Policy};
use crate::json::Json;

const CARTS: usize = 7;

fn text(s: &str) -> String { s.replace('\\', "\\\\").replace('"', "\\\"") }

fn list<T>(v: &[T], f: impl Fn(&T) -> String) -> String { format!("[{}]", v.iter().map(f).collect::<Vec<_>>().join(",")) }

fn snapshot(s: &State) -> String {
    let next = s.promo_cost().map(|(cost, level, first_day)| {
        let items = list(cost, |(i, need)| {
            let name = model().items.get(i).cloned().unwrap_or_else(|| format!("item {i}"));
            format!("{{\"id\":{i},\"name\":\"{}\",\"need\":{need:.0},\"have\":{:.0}}}", text(&name), s.have(*i))
        });
        let rank = &model().ranks[s.idx + 1].name;
        let day = if first_day == u32::MAX { 0 } else { first_day };
        format!("{{\"rank\":\"{}\",\"level\":{level},\"first_day\":{day},\"items\":{items}}}", text(rank))
    });
    format!(
        "{{\"day\":{},\"rank\":\"{}\",\"level\":{},\"cap\":{},\"gear\":{},\"slot\":{},\"carts\":{},\"power\":{:.0},\"cleared\":{},\"next\":{}}}",
        s.day, text(s.rank_name()), s.level(), s.level_cap(), s.up, s.slot, list(&s.cart_lv, |c| c.to_string()), s.power(), s.cleared_count(),
        next.unwrap_or_else(|| "null".into())
    )
}

/// Replace the model's numbers with every number the player entered.
fn apply(s: &mut State, input: &Json) {
    let m = model();
    let rank = input.get("rank").s();
    if let Some(i) = m.ranks.iter().position(|r| !rank.is_empty() && (r.sub == rank || r.name == rank)) { s.idx = i.max(1); }
    if input.has("level") {
        let level = (input.get("level").f().max(1.0) as usize).min(m.level_exp.len() - 2);
        s.xp = m.level_exp[level];
    }
    if input.has("gear") { s.up = input.get("gear").f().max(0.0) as u32; }
    if input.has("slot") { s.slot = input.get("slot").f().max(1.0) as u32; }
    for (i, lv) in input.get("carts").arr().iter().take(CARTS).enumerate() {
        if lv.f() >= 1.0 { s.cart_lv[i] = lv.f() as u32; }
    }
    for (id, n) in input.get("inventory").obj() {
        if let Ok(id) = id.parse::<i64>() { s.inv.insert(id, n.f().max(0.0)); }
    }
}

/// Input: {"day": today's server day, "days": how many to plan, "monthly_pass"?, and any of "rank", "level", "gear",
/// "slot", "carts" (7 levels), "inventory" (item id -> held)}.
/// Output: {"model": the standard account this morning, "start": this account this morning, "days": [end of each day]}.
pub fn guide_json(input: &str) -> String {
    let input = crate::json::parse(input);
    let day = (input.get("day").f() as u32).clamp(1, 400);
    let days = (input.get("days").f() as u32).clamp(1, 30);
    let policy = Policy::stored();
    let mut s = State::new_day1();
    s.monthly_pass = input.get("monthly_pass").b();
    let mut s = play(s, day - 1, &policy, |_| {});
    let standard = snapshot(&s);
    apply(&mut s, &input);
    let start = snapshot(&s);
    let (mut logged, mut bought) = (s.log.len(), s.history.len());
    let mut out = Vec::new();
    play(s, days, &policy, |s| {
        let events = list(&s.log[logged..], |(_, _, t)| format!("\"{}\"", text(t)));
        let buys = list(&s.history[bought..], |(_, a)| format!("\"{a}\""));
        (logged, bought) = (s.log.len(), s.history.len());
        let mut reasons: Vec<&String> = s.why.iter().map(|(_, t)| t).collect();
        reasons.dedup();
        let why = list(&reasons, |t| format!("\"{}\"", text(t)));
        let mut row = snapshot(s);
        row.pop();
        out.push(format!("{row},\"events\":{events},\"buys\":{buys},\"why\":{why}}}"));
    });
    format!("{{\"model\":{standard},\"start\":{start},\"days\":[{}]}}", out.join(","))
}
