//! spend <out.jsonl> key=value ... : one account played from day 1 under one strategy (see spend.rs).
//!   strat=planner|relics|gems|list  shards=0|1  sellall=0|1  level=low|std|high  seed=<n> (random draws; absent = even)
//!   know=0|1  list=<file: id price-per-unit>  days=120  worth=1 (dump worths at checkpoints)
use std::collections::HashMap;
use std::io::Write;
use sxs_sim::planner::combat::{self, Build};
use sxs_sim::planner::model::model;
use sxs_sim::planner::spend::{self, Cfg, Strat};
use sxs_sim::planner::State;

/// Highest monster level (same monsters, stats rising with level) beaten at least half the time, averaged over five
/// region entrance fights spread over the islands.
fn strength(s: &State) -> f64 {
    let b: Build = s.build();
    let acc = combat::account(&b);
    let m = model();
    let mut picks = vec![];
    for map in [11i64, 12, 13, 14, 17] {
        let rs: Vec<_> = m.regions.iter().filter(|r| r.map == map && r.ent > 0).collect();
        if let Some(r) = rs.get(rs.len() / 2) { picks.push((r.ent, r.sub.clone())); }
    }
    let mut total = 0.0;
    for (sid, sub) in &picks {
        let (mut lo, mut hi) = (0u32, 320u32);
        while hi - lo > 2 {
            let mid = (lo + hi) / 2;
            match combat::fight(&b, &acc, *sid, mid.max(1) as f64, sub, 0.0, 6) {
                Some((w, _)) if w >= 0.5 => lo = mid,
                _ => hi = mid,
            }
        }
        total += lo as f64;
    }
    total / picks.len().max(1) as f64
}

fn esc(s: &str) -> String { s.replace('\\', "\\\\").replace('"', "\\\"") }

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let out = args[0].clone();
    let kv: HashMap<&str, &str> = args[1..].iter().filter_map(|a| a.split_once('=')).collect();
    let flag = |k: &str| kv.get(k).is_some_and(|v| *v == "1");
    let days: u32 = kv.get("days").and_then(|v| v.parse().ok()).unwrap_or(120);
    let list = kv.get("list").map(|p| std::fs::read_to_string(p).expect("list file").lines()
        .filter_map(|l| { let mut w = l.split('\t'); Some(((w.next()?.to_string(), w.next()?.parse().ok()?), w.next()?.parse().ok()?)) }).collect()).unwrap_or_default();
    spend::set(Cfg {
        strat: match kv.get("strat").copied().unwrap_or("planner") { "relics" => Strat::Relics, "gems" => Strat::Gems, "list" => Strat::List, _ => Strat::Planner },
        shards: flag("shards"), sell_all: flag("sellall"),
        level: match kv.get("level").copied().unwrap_or("std") { "low" => "low", "high" => "high", _ => "std" },
        seed: kv.get("seed").and_then(|v| v.parse().ok()), know: flag("know"), list,
    });
    let mut s = State::new_day1();
    // jitter=<n>: n extra Dawnium at the start, a change too small to matter, to see how far runs drift apart
    if let Some(j) = kv.get("jitter").and_then(|v| v.parse::<f64>().ok()) { s.give(2, j); }
    let mut rows = std::io::BufWriter::new(std::fs::File::create(&out).expect("out"));
    let t0 = std::time::Instant::now();
    let mut rates: Vec<f64> = vec![];
    let mut spent = 0.0;
    for _ in 0..days {
        s = spend::day(s);
        rates.push(s.dawn_rate);
        spent = s.flow.get(&2).map_or(spent, |f| f.1);
        let d = s.day;
        if d % 30 != 0 && d != days && !(flag("worth") && d % 5 == 0) { continue; }
        let r = s.record();
        let got = s.flow.get(&2).map_or(0.0, |f| f.0);
        let st = if d % 30 == 0 || d == days { strength(&s) } else { 0.0 };
        let mut counts: HashMap<&str, u32> = HashMap::new();
        for &(_, a) in &s.history { *counts.entry(a).or_insert(0) += 1; }
        let bought = counts.iter().map(|(a, n)| format!("\"{}\":{n}", esc(a))).collect::<Vec<_>>().join(",");
        let mut extra = String::new();
        if flag("worth") {
            // the last Dawnium spent: median of the recent days
            let mut recent: Vec<f64> = rates.iter().rev().take(14).copied().filter(|x| *x > 0.0).collect();
            recent.sort_by(f64::total_cmp);
            let rate = recent.get(recent.len() / 2).copied().unwrap_or(0.0);
            let w = spend::worths(&s).into_iter().map(|(i, n, p)| format!("[{i},\"{}\",{p}]", esc(&n))).collect::<Vec<_>>().join(",");
            let dl = spend::dish_limits(&s, rate).into_iter().map(|(i, x)| format!("[{i},{x}]")).collect::<Vec<_>>().join(",");
            let income = (got - 0.0) / d as f64;
            let shops = spend::shop_rows(&s).into_iter().map(|(sh, i, n, c, pr, cur, p)| format!("[\"{sh}\",{i},\"{}\",{c},{pr},{cur},{p}]", esc(&n))).collect::<Vec<_>>().join(",");
            let rolla = spend::rolla_worth(&s);
            extra = format!(",\"rolla\":{rolla},\"shops\":[{shops}],\"rate\":{rate},\"income\":{income},\"worth\":[{w}],\"dish\":[{dl}]");
        }
        let by = *spend::SOLD.lock().unwrap();
        extra.push_str(&format!(",\"sales\":[{:.0},{:.0},{:.0},{:.0}]", by[0], by[1], by[2], by[3]));
        writeln!(rows, "{{\"day\":{d},\"power\":{:.0},\"strength\":{st:.1},\"regions\":{},\"level\":{},\"rank\":\"{}\",\"relics\":{:.1},\"got\":{got:.0},\"spent\":{spent:.0},\"sold\":{:.0},\"dawnium\":{:.0},\"bought\":{{{bought}}}{extra}}}",
            r.power, r.cleared, r.level, esc(&r.rank), s.relic_info().1, s.sold, r.dawnium).unwrap();
        rows.flush().unwrap();
        eprintln!("day {d} power {:.0} strength {st:.1} regions {} {:.0}s", r.power, r.cleared, t0.elapsed().as_secs_f64());
    }
}
