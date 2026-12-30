//! Plan from a real account: the server day comes from the server's start date, what the player entered replaces the
//! model's numbers, and the days ahead are played from there. What the player cannot enter yet (map progress, relics,
//! pets, partners, class levels) stays as the model's standard account has it on that day.
use super::{combat::{Held, Team}, model::model, play, walk::{stamp, Real, State, TreeStep}, Policy};
use crate::battle::Stats;
use crate::json::Json;

const CARTS: usize = 7;

fn text(s: &str) -> String { s.replace('\\', "\\\\").replace('"', "\\\"") }

fn parts_json(s: &State) -> String {
    let mut out: Vec<String> = super::combat::power_parts(&s.build()).iter().map(|(n, v)| format!("\"{}\":{v:.0}", text(n))).collect();
    let mut team_state = String::new();
    // a real account: where its Fantomon team stands, and what the trees have had
    if let Some(team) = s.build().team {
        let nodes: Vec<usize> = s.pet_trees.iter().map(|x| x.0).collect();
        let got: Vec<f64> = [1530, 1540, 1550].iter().map(|i| (0..3).map(|t| s.flow.get(&(i + t)).map_or(0.0, |f| f.0) * 4f64.powi(t as i32)).sum()).collect();
        team_state = format!(",\"team\":{{\"main level\":{},\"other slots\":{:?},\"tree steps bought\":{nodes:?},\"materials in (essence, wool, egg)\":{got:?},\"guild tokens held\":{:.0}}}", s.build().pet_lv, team.slot_lv, s.have(5));
    }
    format!("{{{}}}{team_state}", out.join(","))
}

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

/// The real account's holdings in place of the standard account's: {"companions": {name: affinity points},
/// "relic_level", "team": [{quality 0 Epic 1 Legendary 2 Mythic, level, slot (-1 idle), props, support, entity}], "dishes": {item id: times eaten}, "fixed": {prop: raw},
/// "no_sets"?}. Relics come in through "relics" once the standard account's pulls are cleared here.
fn real(s: &mut State, r: &Json) {
    let m = model();
    let mut own = Real { id: stamp(), ..Default::default() };
    if r.has("companions") {
        let held: std::collections::HashMap<String, f64> = r.get("companions").obj().iter().map(|(k, v)| (k.clone(), v.f())).collect();
        own.not_held = s.partners().iter().map(|x| x.0.clone()).filter(|n| !held.contains_key(n)).collect();
        own.companion_fp = Some(held);
        (s.affinity_fp, s.gift_fp) = (0.0, [0.0; 4]);
    }
    own.fixed = r.get("fixed").obj().iter().map(|(k, v)| (k.clone(), v.f())).collect();
    if r.get("no_sets").b() { own.sets = Some(vec![]); }
    if r.has("guild_shop_level") { own.shop_level = Some(r.get("guild_shop_level").f().max(0.0) as usize); }
    own.token_bonus = r.get("guild_token_bonus").f();
    own.monthly_gross = r.get("monthly_gross").f().max(0.0);
    own.trade_privilege = r.get("trade_privilege").b();
    let held = r.get("team").arr();
    if !held.is_empty() {
        let mut team = Team { slot_lv: [1; 3], ..Default::default() };
        let mut trees = Vec::new();
        let mut counts = [0.0; 3];
        for p in held {
            let (q, slot, lv) = ((p.get("quality").f() as usize).min(2), p.get("slot").f() as i64, p.get("level").f().max(1.0) as u32);
            counts[q] += 1.0;
            if (1..=3).contains(&slot) { team.slot_lv[slot as usize - 1] = lv; }
            let raw = |v: &Json| -> Stats { v.obj().iter().map(|(k, v)| (k.clone(), v.f())).collect() };
            team.pets.push(Held { quality: q, slot, potential: p.get("potential").f(), tree: raw(p.get("tree")) });
            // every node level still to buy: [rank it needs, [item, n, ...], stats it adds]
            trees.push(p.get("steps").arr().iter().map(|x| {
                let x = x.arr();
                let need = x[0].s();
                TreeStep {
                    rank: if need.is_empty() { 0 } else { m.ranks.iter().position(|r| r.sub == need).unwrap_or(usize::MAX) },
                    cost: x[1].arr().chunks(2).map(|c| (c[0].f() as i64, c[1].f())).collect(),
                    add: raw(&x[2]),
                }
            }).collect::<Vec<_>>());
            if slot == 0 { s.pet_xp = s.pet_xp.max(m.pet_exp.get(lv as usize).copied().unwrap_or(0.0)); }
            team.skills[0].push(p.get("support").f());
            team.skills[1].push(p.get("entity").f());
        }
        own.pets = Some(counts);
        s.pet_trees = team.pets.iter().map(|h| (0, h.tree.clone())).collect();
        s.slot_xp = team.slot_lv.map(|lv| m.pet_exp.get(lv as usize).copied().unwrap_or(0.0));
        own.trees = std::sync::Arc::new(trees);
        own.team = Some(team);
        s.pet_rolls = 0.0;
    }
    if r.has("relic_level") {
        s.relic_pulls = Default::default();
        s.chosen = Default::default();
        s.relic_lv = r.get("relic_level").f().max(1.0) as u32;
        s.relic_part = 0;
    }
    if r.has("dishes") {
        for (k, d) in m.dishes.iter().enumerate() {
            let eaten = r.get("dishes").get(&d.id.to_string()).f();
            s.cooked[k] = eaten as u32;
            if eaten >= 1.0 && d.recipe != 0 { s.give(d.recipe, 1.0); }
        }
    }
    // Visage and statue gains already in the account are part of "fixed"
    s.appearance_exp = 0.0;
    (s.merch_rolls, s.statue_paid) = (0.0, 0.0);
    s.real = std::sync::Arc::new(own);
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
    // a whole bag (read from the account): what the player does not hold is gone, not left at the model's number
    if input.get("inventory_exact").b() { s.inv.retain(|id, _| !m.items.contains_key(id)); }
    // [first class level, second class level]; holding a second level means that class is the one in use
    for (i, lv) in input.get("classes").arr().iter().take(s.class_lv.len()).enumerate() {
        if lv.f() >= 1.0 { s.class_lv[i] = lv.f() as u32; if i > 0 { s.class_at = i; } }
    }
    // pieces actually worn: owned for certain, so a later drop replaces one only when it is stronger
    for g in input.get("gear_pieces").arr() {
        s.wear(g.get("slot").f() as usize, super::model::gear_piece(g));
    }
    if input.has("pet_xp") { s.pet_xp = input.get("pet_xp").f().max(0.0); }
    if input.has("affinity") { s.affinity_fp = input.get("affinity").f().max(0.0); }
    if input.has("real") { real(s, input.get("real")); }
    for (id, n) in input.get("relics").obj() {
        if let Ok(id) = id.parse::<i64>() { if n.f() >= 1.0 { s.give(id, n.f()); } }
    }
    for (id, n) in input.get("inventory").obj() {
        if let Ok(id) = id.parse::<i64>() { s.inv.insert(id, n.f().max(0.0)); }
    }
    s.monthly_gross = s.real.monthly_gross;
    if s.have(330) >= 1.0 && !s.real.trade_privilege {
        std::sync::Arc::make_mut(&mut s.real).trade_privilege = true;
    }
    s.people_rev = stamp();
    s.relic_stats();
}

/// Input: {"day": today's server day, "days": how many to plan, "monthly_pass"?, and any of "rank", "level", "gear",
/// "slot", "carts" (7 levels), "inventory" (item id -> held; "inventory_exact" for a whole bag), "classes" (levels), "relics" (item id -> 1)}.
/// Output: {"model": the standard account this morning, "start": this account this morning, "days": [end of each day]}.
pub fn guide_json(input: &str) -> String {
    let input = crate::json::parse(input);
    let max_day = model().max_day();
    let day = (input.get("day").f() as u32).clamp(1, max_day);
    let days = (input.get("days").f() as u32).clamp(1, max_day);
    let policy = Policy::stored();
    let mut s = State::new_day1();
    s.monthly_pass = input.get("monthly_pass").b();
    let mut s = play(s, day - 1, &policy, |_| {});
    let standard = snapshot(&s);
    apply(&mut s, &input);
    let mut start = snapshot(&s);
    // where the starting Power comes from, to compare with the builder's game-exact split (sxs-builder fighter)
    start.pop();
    start += &format!(",\"parts\":{}}}", parts_json(&s));
    let (mut logged, mut bought) = (s.log.len(), s.history.len());
    let mut out = Vec::new();
    // the day each region was first entered, by its place in the model's list (0: already by the start)
    let mut seen: Vec<bool> = s.entered.to_vec();
    let mut regions: Vec<String> = seen.iter().enumerate().filter(|x| *x.1).map(|x| format!("[{},0]", x.0)).collect();
    let end = play(s, days, &policy, |s| {
        for (i, e) in s.entered.iter().enumerate() {
            if *e && !seen[i] { seen[i] = true; regions.push(format!("[{i},{}]", s.day)); }
        }
        let events = list(&s.log[logged..], |(_, _, t)| format!("\"{}\"", text(t)));
        let buys = list(&s.history[bought..], |(_, a)| format!("\"{a}\""));
        (logged, bought) = (s.log.len(), s.history.len());
        let mut reasons: Vec<&String> = s.why.iter().map(|(_, t)| t).collect();
        reasons.dedup();
        let why = list(&reasons, |t| format!("\"{}\"", text(t)));
        let mut row = snapshot(s);
        row.pop();
        // the split by source at the end, to see what a long run's Power is made of
        if out.len() + 1 == days as usize { row += &format!(",\"parts\":{}", parts_json(s)); }
        out.push(format!("{row},\"events\":{events},\"buys\":{buys},\"why\":{why}}}"));
    });
    let ledger = end.ledger.iter().map(|((i, file, line, stretch, came), v)| {
        let name = model().items.get(i).map_or_else(String::new, |n| text(n));
        format!("[{i},\"{name}\",\"{}\",{line},{stretch},{},{v:.1}]", text(file), u8::from(*came))
    }).collect::<Vec<_>>().join(",");
    let flow = end.flow.iter().map(|(i, f)| format!("[{i},{:.1},{:.1}]", f.0, f.1)).collect::<Vec<_>>().join(",");
    format!("{{\"model\":{standard},\"start\":{start},\"days\":[{}],\"ledger\":[{ledger}],\"flow\":[{flow}],\"regions\":[{}]}}", out.join(","), regions.join(","))
}
