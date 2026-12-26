// One against one in the grid engine.
// usage (from sim_port): rules_duel <Techniques of A, comma separated> <Techniques of B> [--fights n] [--days <server days>] [--json]
// Both are the same character (data/sxs_sim.json). Reads rules/out_all/rules_surv.json (export_stage.py --rules).
use sxs_sim::json;
use sxs_sim::rules_engine::{duel_stage, run_duel, Duelist, Model, DUEL_GAP};

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let opt = |k: &str| a.iter().position(|x| x == k).map(|i| a[i + 1].clone());
    let rd = |p: &str| std::fs::read_to_string(p).unwrap_or_else(|e| panic!("{p}: {e}"));
    let rules = rd("rules/out_all/rules_surv.json");
    let sim = rd("data/sxs_sim.json");
    let rj = json::parse(&rules);
    let order = |s: &str| -> Vec<i32> { s.split(',').map(|n| rj.get("skills").obj().iter().find(|(_, v)| v.get("name").s() == n).unwrap_or_else(|| panic!("no skill {n}")).0.parse().unwrap()).collect() };
    let parsed = json::parse(&sim);
    let charms: Vec<i32> = parsed.get("search").get("equipped").arr().iter().map(|n| parsed.get("search").get("ids").get(n.s()).i()).collect();
    let (oa, ob) = (order(&a[0]), order(&a[1]));
    let (mut ma, mut mb) = (Model::build(&sim, &rules), Model::build(&sim, &rules));
    duel_stage(&mut ma, &mb, &ob, &charms, true, DUEL_GAP);
    duel_stage(&mut mb, &ma, &oa, &charms, false, DUEL_GAP);
    let (da, db) = (Duelist { m: &ma, order: oa, charms: charms.clone(), rank: 0 }, Duelist { m: &mb, order: ob, charms, rank: 0 });
    let n: u32 = opt("--fights").map_or(200, |x| x.parse().unwrap());
    let days: i32 = opt("--days").map_or(0, |x| x.parse().unwrap());
    let all: Vec<_> = (0..n).map(|i| run_duel(&da, &db, 1000 + i, days, 100, None)).collect();
    if a.iter().any(|x| x == "--json") {
        println!("[{}]", all.iter().map(|r| format!("[{},{},{},{},{},{},{}]", r.winner, r.turns, r.scale, r.dealt[0], r.dealt[1], r.hp[0], r.hp[1])).collect::<Vec<_>>().join(","));
        return;
    }
    let wins = |w| all.iter().filter(|r| r.winner == w).count() as f64 * 100.0 / n as f64;
    println!("A wins {:.0}%, B wins {:.0}%, undecided {:.0}%; {:.0} turns on average, all damage x{:.2}", wins(0), wins(1), wins(-1), all.iter().map(|r| r.turns as f64).sum::<f64>() / n as f64, all[0].scale);
}
