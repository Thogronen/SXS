// Build recommender on the rules engine. usage:
//   rules_search <sxs_sim.json> <rules.json> <request.json> [threads]     -> result JSON on stdout, summary on stderr
//   rules_search <sxs_sim.json> <rules.json> --bench N [threads]           -> raw fights per second
use sxs_sim::json;
use sxs_sim::rules_search::{bench, recommend, Objective, Runner};
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let rd = |p: &str| std::fs::read_to_string(p).unwrap_or_else(|e| panic!("{}: {}", p, e));
    let (sim, rules) = (rd(&a[1]), rd(&a[2]));
    let avail = std::thread::available_parallelism().map(|n| n.get()).unwrap_or(1);
    if a[3] == "--bench" {
        let n: usize = a[4].parse().unwrap(); let th: usize = a.get(5).map(|s| s.parse().unwrap()).unwrap_or(avail);
        let mut rt = Runner::new(&sim, &rules, th, Objective::Damage);
        let (f, s) = bench(&mut rt, n);
        println!("{} fights, {} threads: {:.2} s, {:.0} fights/s", f, th, s, f as f64 / s); return;
    }
    let req = json::parse(&rd(&a[3])); let th: usize = a.get(4).map(|s| s.parse().unwrap()).unwrap_or(avail);
    let mut rt = Runner::new(&sim, &rules, th, Objective::Damage);
    let r = recommend(&mut rt, &req);
    eprintln!("{} threads: {} fights, {:.2} s total", th, r.fights, r.timing.iter().find(|t| t.0 == "total").unwrap().1 / 1000.0);
    println!("{}", r.to_json());
}
