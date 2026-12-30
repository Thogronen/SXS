//! CLI runner for the Rust progression planner.
//!   cargo run --release --bin plan_opt -- [days] [beam_width] [monthly] [holdbe] [md=<file>] [log] | search
//! holdbe: keep Battle Essence past the cap for the next rank instead of buying season skill levels.

use std::collections::HashMap;
use std::env;
use sxs_sim::planner::combat::{worn_sets, Build};
use sxs_sim::planner::{plan, Policy, State, ASSUMPTIONS};

fn island(map: i64) -> &'static str {
    match map { 10 => "Originisle", 11 => "Verdantglade", 12 => "Cinder Ridge", 13 => "Aqualis", 14 => "Loong Haven", 17 => "Aethyris", 19 => "Harpadia", 21 => "Ignis", 23 => "Aeperis", _ => "?" }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let days: u32 = args.get(1).and_then(|s| s.parse().ok()).unwrap_or(60);
    let width: usize = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(4);
    let md = args.iter().find_map(|s| s.strip_prefix("md="));
    let mut start = State::new_day1();
    start.monthly_pass = args.iter().any(|s| s == "monthly" || s == "--monthly");

    // class=<sorcerer|sage|knight|duelist|any>: whose relics to collect
    if let Some(c) = args.iter().find_map(|a| a.strip_prefix("class=")) { start.class = sxs_sim::planner::walk::Class::parse(c).expect("class=sorcerer|sage|knight|duelist|any"); }
    start.season_skills = !args.iter().any(|s| s == "holdbe");
    // lumi=<n>: Luminium to spend on recipes
    if let Some(n) = args.iter().find_map(|a| a.strip_prefix("lumi=").and_then(|v| v.parse::<f64>().ok())) { start.give(sxs_sim::planner::walk::LUMINIUM, n); }

    // dawn=<n>: Dawnium given at the start, to price a purchase against it (Luminium exchanges 1:1)
    if let Some(n) = args.iter().find_map(|a| a.strip_prefix("dawn=").and_then(|v| v.parse::<f64>().ok())) { start.give(sxs_sim::planner::walk::DAWN, n); }
    // recipe=<item id>: that recipe known from the start, to see what it is worth
    for r in args.iter().filter_map(|a| a.strip_prefix("recipe=").and_then(|v| v.parse::<i64>().ok())) { start.give(r, 1.0); }

    let mut rates: Vec<f64> = vec![];
    // tools=<file>: a line a day of mop-up tools received and bought, per tool
    let tools_file = args.iter().find_map(|a| a.strip_prefix("tools="));
    let mut tools = vec!["day,tool,received,for_dawnium,rolla_shop,island_coins,weekly_tokens".to_string()];
    let (mut got_was, mut bought_was) = ([0.0f64; 4], [[0.0f64; 4]; 4]);
    let t0 = std::time::Instant::now();
    #[cfg(not(target_arch = "wasm32"))] // the search needs threads
    if args.iter().any(|s| s == "search") {
        use sxs_sim::planner::{search, HORIZON};
        let (policy, score) = search(&start, HORIZON, |line| eprintln!("{line}"));
        let path = concat!(env!("CARGO_MANIFEST_DIR"), "/../data/planner_policy.json");
        std::fs::write(path, policy.to_json()).expect("write policy");
        eprintln!("best {score:?} over {HORIZON} days in {:.0} s; saved {path}. Rebuild to use it.\n{}", t0.elapsed().as_secs_f64(), policy.to_json());
        return;
    }
    eprintln!("policy: {:?}", Policy::stored().names());
    let mut rows = vec![
        "| Day | Level (cap) | Rank | Power | Gear + / slot | Regions cleared | Goddesses | Rolla / Raw Ore / Refined Ore / Dawnium held | Blocked at (win) |".to_string(),
        "|---|---|---|---|---|---|---|---|---|".to_string(),
    ];
    // what the next rank needs on the evening before each unlock day
    let mut ready = vec!["| Unlock day | Next rank | Level / needed | Rolla held / needed | Materials held / needed (from) | Ready |".to_string(), "|---|---|---|---|---|---|".to_string()];
    let best = plan(start, days, width, |s| {
        if let Some((cost, need, day)) = s.promo_cost() {
            if day == s.day + 1 {
                let m = sxs_sim::planner::model::model();
                let mut ok = s.level() >= need;
                let (mut rolla, mut items) = (String::from("-"), vec![]);
                for (i, v) in cost {
                    ok &= s.have(*i) >= *v;
                    if *i == 1 { rolla = format!("{:.0} / {v:.0}", s.have(*i)); continue; }
                    let from = match m.promo_areas.get(i) {
                        Some(a) => format!("{}{}", island(a[0].0), if s.can_gather(*i) { "" } else { ", not reached" }),
                        None => "-".into(),
                    };
                    items.push(format!("{} {:.0} / {v:.0} ({from})", m.items.get(i).cloned().unwrap_or_default(), s.have(*i)));
                }
                ready.push(format!("| {day} | {} | {} / {need} | {rolla} | {} | {} |", m.ranks[s.idx + 1].name, s.level(), items.join(", "), if ok { "yes" } else { "no" }));
            }
        }
        let r = s.record();
        let block = s.blocked_at().map(|(n, w)| format!("{n} ({:.0}%)", w * 100.0)).unwrap_or_else(|| "-".into());
        let season = match (s.season_level(), s.skill_season) { (0, 0) => String::new(), (l, k) => format!(" +{l} season, skills +{k}") };
        let row = format!("| {} | {}{season} ({}) | {} | {:.0} | +{} / {} | {} | {} | {:.0} / {:.0} / {:.0} / {:.0} | {} |",
            r.day, r.level, r.cap, r.rank, r.power, r.up, r.slot, r.cleared, r.goddess, r.rolla, r.ore, r.refined, r.dawnium, block);
        eprintln!("{row}");
        rows.push(row);
        rates.push(s.dawn_rate);
        // offers=<d1,d2>: what each offer is worth per Dawnium at the end of those days
        if args.iter().any(|a| a.strip_prefix("offers=").is_some_and(|l| l.split(',').any(|d| d.parse().ok() == Some(s.day)))) {
            println!("offers on day {} (held {:.0} Dawnium)", s.day, s.have(2));
            for (name, price, count, v) in sxs_sim::planner::offer_values(s) { println!("  {v:10.2} | {price:6.0} | {count:6.0} | {name}"); }
        }
        for k in 0..4 {
            let got = s.flow.get(&(100 + k as i64)).map_or(0.0, |f| f.0);
            let b: Vec<String> = (0..4).map(|j| format!("{:.1}", s.tool_buys[k][j] - bought_was[k][j])).collect();
            tools.push(format!("{},{},{:.1},{}", s.day, 100 + k, got - got_was[k], b.join(",")));
            got_was[k] = got;
        }
        bought_was = s.tool_buys;
        // price=<day>: what is worth paying for each dish's ingredients and recipe
        if args.iter().any(|a| a.strip_prefix("price=").and_then(|d| d.parse().ok()) == Some(s.day)) {
            let m = sxs_sim::planner::model::model();
            // one day's best offer jumps around, so the rate is the median of the last week of days
            let mut week: Vec<f64> = rates.iter().rev().take(7).copied().collect();
            week.sort_by(f64::total_cmp);
            let rate = week[week.len() / 2];
            println!("day {} power {:.0} power per Dawnium {rate:.3} (week: {:.3} to {:.3})", s.day, s.power(), week[0], week[week.len() - 1]);
            for (k, gain, max, cost, recipe, cooks) in s.dish_prices(rate) {
                let d = &m.dishes[k];
                println!("price {} | recipe {} | dish {} | gain {gain:.0} | pay up to {max:.0} | costs {cost:.0} | recipe up to {recipe:.0} | cooks {cooks}",
                    k, d.recipe, m.items.get(&d.id).cloned().unwrap_or_default());
            }
        }
        // parts=<day>: where that day's Power comes from
        if args.iter().any(|a| a.strip_prefix("parts=").and_then(|d| d.parse().ok()) == Some(s.day)) {
            let b = s.build();
            for (name, v) in sxs_sim::planner::combat::power_parts(&b) { println!("{name}: {v:.0}"); }
            println!("held at the end of the day (item: held, of which kept for the next rank):");
            let m = sxs_sim::planner::model::model();
            let mut held: Vec<_> = s.inv.iter().filter(|(_, v)| **v >= 1.0).collect();
            held.sort_by(|a, b| b.1.total_cmp(a.1));
            for (i, v) in held { println!("  {}: {:.0}, {:.0}", m.items.get(i).cloned().unwrap_or_else(|| i.to_string()), v, s.hold(*i).min(*v)); }
            println!("appearance exp {} dishes eaten {} dawnium from sales {:.0}", s.appearance_exp, s.cooked.iter().sum::<u32>(), s.sold);
            for (k, d) in sxs_sim::planner::model::model().dishes.iter().enumerate() {
                let had = d.recipe == 0 || s.flow.get(&d.recipe).is_some_and(|f| f.0 >= 1.0);
                let had = had || s.cooked[k] > 0;
                if s.cooked[k] > 0 || had {
                    let mats: Vec<String> = d.mats.iter().map(|(i, n)| { let f = s.flow.get(i).copied().unwrap_or((0.0, 0.0));
                        format!("{} need {} got {:.0} held {:.0}", sxs_sim::planner::model::model().items.get(i).cloned().unwrap_or_default(), n, f.0, f.0 - f.1) }).collect();
                    println!("dish {} x{} | {}", format!("{} (recipe {})", k, d.recipe), s.cooked[k], mats.join("; "));
                }
            }
            for i in [1i64, 41300, 41301, 42200, 41400, 57, 100, 101, 102, 103, 112, 110, 2] { let f = s.flow.get(&i).copied().unwrap_or((0.0, 0.0)); println!("flow {i}: got {:.0} spent {:.0} held {:.0}", f.0, f.1, s.inv.get(&i).copied().unwrap_or(0.0)); }
            println!("level {} slot {} slot cost {:?} pulled {}", s.level(), s.slot, s.slot_cost(), s.pulled);
            println!("lost statues {} relic lv {} of cap {}, chrono sand {:.0}", s.lost_statues, s.relic_lv, s.relic_cap(), s.inv.get(&41400).unwrap_or(&0.0));
            for (i, slot) in s.build().worn.iter().enumerate() { println!("slot {i}: {}", slot.iter().map(|w| format!("{} curve {} level {} {:.0}%", w.quality, w.e.mc, w.ilv, w.w * 100.0)).collect::<Vec<_>>().join(", ")); }
            if let Some((c, lv, day)) = s.promo_cost() { let got = s.flow.get(&1).map_or(0.0, |f| f.0); println!("promo {c:?} needs level {lv} era day {day}; rolla received so far {got:.0}, hold {:.0}", s.hold(1)); }
            println!("mythic {:.2} up {} equip cap {} next gear {:?} ore {:.0} refined {:.0} rolla {:.0}", s.mythics[0], s.up, s.equip_cap(), s.gear_cost(), s.inv.get(&41300).unwrap_or(&0.0), s.inv.get(&41301).unwrap_or(&0.0), s.inv.get(&1).unwrap_or(&0.0));
            println!("level {} idx {} up {} slot {} pulled {} aff {} pet {} classes {:?} sets {:?}", b.level, b.idx, b.up, b.slot, b.pulled, b.aff_lv, b.pet_lv, b.classes, sxs_sim::planner::combat::worn_sets(&b));
        }
    });

    let mut counts: HashMap<&'static str, usize> = HashMap::new();
    for &(_, act) in &best.history { *counts.entry(act).or_insert(0) += 1; }
    let mut ranked: Vec<_> = counts.into_iter().collect();
    ranked.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));

    let mut out = rows.join("\n");
    out += &format!("\n\nXP from map objects / fights / Bed: {:.0} / {:.0} / {:.0} (lost at caps: {:.0}).\n", best.xp_objects, best.xp_fights, best.xp_bed, best.xp_lost);
    out += "\n### Ready on each unlock day\n\n";
    out += &ready.join("\n");
    out += "\n\n### Seasons ended\n\n| Season | Player season levels | Season skill levels per slot | Score |\n|---|---|---|---|\n";
    for (n, lv, sk, score) in &best.past_seasons { out += &format!("| {n} | {lv} | {sk} | {score:.0} |\n"); }
    out += "\n### Islands\n\n| Island | Entered (day, level) | Regions cleared / all |\n|---|---|---|\n";
    for (map, day, level, done, all) in best.islands() {
        let name = island(map);
        out += &format!("| {name} | day {day}, level {level} | {done} / {all} |\n");
    }
    out += "\n### Bought with Dawnium (times)\n\n";
    for (a, n) in &ranked { out += &format!("- {a}: {n}\n"); }
    out += "\n### Resources over the run\n\n| Item | Received | Spent | Left in the bag |\n|---|---|---|---|\n";
    let mut rows: Vec<_> = best.flow.iter().filter(|(_, f)| f.0 >= 1.0 || f.1 >= 1.0).collect();
    rows.sort_by_key(|(i, _)| **i);
    for (i, (got, spent)) in rows {
        let name = sxs_sim::planner::model::model().items.get(i).cloned().unwrap_or_else(|| format!("item {i}"));
        out += &format!("| {name} | {got:.0} | {spent:.0} | {:.0} |\n", best.have(*i));
    }
    out += &format!("\nCart levels at the end (Wood, Stone, Rolla, Raw Ore, Chrono Sand, Battle Essence, Treats): {:?}\n", best.cart_lv);
    out += &format!("Level of all 20 relic slots at the end: {}\n", best.relic_lv);
    let t = sxs_sim::badges::tables();
    let mut spots: Vec<_> = best.relic_pulls.iter().collect();
    spots.sort_by_key(|x| (std::cmp::Reverse(t.badges[x.0.badge].item == 311), x.0.badge, std::cmp::Reverse(x.1)));
    out += &format!("Relics owned (expected): {:.0}\n\n### Where the relic badges went\n\n| Badge | Region | Pulls of 10 |\n|---|---|---|\n", best.relic_info().1);
    for (s, n) in spots { out += &format!("| {} | {} ({}{}) | {n} |\n", t.badges[s.badge].name, t.pools[s.pool].island, t.pools[s.pool].name, s.element.map(|e| format!(", {}", ["Wind", "Water", "Fire", "Light", "Dark"][e])).unwrap_or_default()); }
    out += &format!("Class levels at the end, in order of the line: {:?}; Covenite held {:.0}\n", &best.class_lv[..=best.class_at], best.covenite);
    out += &format!("Dawnium earned by selling ingredients and gems: {:.0}\n", best.sold);
    let got = best.flow.get(&2).copied().unwrap_or((0.0, 0.0));
    out += &format!("\nDawnium received {:.0}, spent {:.0}, held {:.0}\n\n| Bought | Times | Dawnium | Days 1-30 | Days 31-92 | Days 93+ | Mean value per Dawnium |\n|---|---|---|---|---|---|---|\n", got.0, got.1, best.have(2));
    let mut by: std::collections::HashMap<&str, [f64; 6]> = Default::default();
    for (day, what, price, v) in &best.dawn_log {
        let x = by.entry(what.as_str()).or_default();
        x[0] += 1.0; x[1] += price; x[if *day <= 30 { 2 } else if *day <= 92 { 3 } else { 4 }] += price; x[5] += v;
    }
    let mut by: Vec<_> = by.into_iter().collect();
    by.sort_by(|a, b| b.1[1].total_cmp(&a.1[1]).then_with(|| a.0.cmp(b.0)));
    for (what, x) in by { out += &format!("| {what} | {:.0} | {:.0} | {:.0} | {:.0} | {:.0} | {:.2} |\n", x[0], x[1], x[2], x[3], x[4], x[5] / x[0]); }
    out += &format!("Demon Battlefield layers cleared: {} of {}; daily dungeon days used: {}\n", best.demon_done, sxs_sim::planner::model::model().demon_layers.len(), best.dungeon_days);
    out += "\n### Gear sets worn (two 2-piece sets, picked by Power)\n\n";
    let suits = sxs_sim::json::parse(include_str!("../../../data/equip_suits.json"));
    let name = |id: i64| suits.arr().iter().find(|r| r.get("suit_id").f() as i64 == id).map(|r| r.get("name").s().to_string()).unwrap_or_default();
    for (idx, tier) in [(8, "Expert"), (11, "Champion"), (14, "Master")] {
        let worn = worn_sets(&Build { idx, ..Default::default() });
        out += &format!("- {tier}: {}\n", worn.iter().map(|x| name(x.0)).collect::<Vec<_>>().join(" + "));
    }
    out += "\n### Assumed inputs (not table values)\n\n";
    for a in ASSUMPTIONS { out += &format!("- {a}\n"); }
    println!("{out}");
    if let Some(f) = tools_file { std::fs::write(f, tools.join("\n")).expect("write tools"); }
    println!("({days} days, beam {width}, {:.1} s)", t0.elapsed().as_secs_f64());
    if args.iter().any(|s| s == "log") { for (d, h, t) in &best.log { println!("d{d} {h:02}h {t}"); } }
    if let Some(path) = md { std::fs::write(path, out).expect("write md"); }
}
