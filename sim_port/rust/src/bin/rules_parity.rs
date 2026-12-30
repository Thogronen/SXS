// Parity harness for the rule-driven Rust engine: reads cases (JSON: [{build:[ids], charms:[ids], stage:name, seed, turns, pet?, arena?, suppression?}]) and prints
// "dealt early missed" per case with round-trip precision. rules/test_rust_parity.mjs compares this with the JS rules engine.
// usage: rules_parity <sxs_sim.json> <rules.json> <cases.json>
use sxs_sim::json;
use sxs_sim::rules_engine::{run_fight_with, Model, Scratch};
fn main() {
    // the recordings count the first unit's own turns; the fight round is measured (notes/facts.md RT003)
    let a: Vec<String> = std::env::args().collect();
    let rd = |p: &str| std::fs::read_to_string(p).unwrap_or_else(|e| panic!("{}: {}", p, e));
    let mut m = Model::build(&rd(&a[1]), &rd(&a[2]));
    m.displacement = false; // frozen JS rules engine does not implement dash/step_back/tp_adj
    let cases = json::parse(&rd(&a[3]));
    let mut sc = Scratch::new();
    for c in cases.arr() {
        m.arena = c.has("arena") && c.get("arena").b();          // arena rules per case
        m.ally = c.has("ally") && c.get("ally").b();             // pretend teammate per case
        let order: Vec<i32> = c.get("build").arr().iter().map(|x| x.i()).collect();
        let charms: Vec<i32> = c.get("charms").arr().iter().map(|x| x.i()).collect();
        let effects: Vec<i32> = c.get("effects").arr().iter().map(|x| x.i()).collect();
        let r = run_fight_with(&m, &mut sc, &order, &charms, m.stage_ix[c.get("stage").s()], c.get("seed").i() as u32, c.get("turns").i(), c.has("pet") && c.get("pet").b(), if c.has("suppression") { c.get("suppression").f() } else { 1.0 }, &effects, if c.has("stageType") { Some(c.get("stageType").s()) } else { None });
        if m.ally { println!("{:?} {:?} {} {:?} {} {:?} {:?} {:?}", r.0, r.1, r.2, r.3, r.4, r.5, sc.ally_hp, sc.kill); } else { println!("{:?} {:?} {} {:?} {} {:?} {:?}", r.0, r.1, r.2, r.3, r.4, r.5, sc.kill); }
    }
}
