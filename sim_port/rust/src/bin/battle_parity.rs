// Replays engine\test\cases.json (fights recorded from scripts\battle_sim.py) on the Rust battle core.
// Pass = every recorded result field is bit-identical. usage: battle_parity <rules.json> <cases.json>
use sxs_sim::battle::*;
use sxs_sim::json;
fn main() {
    // the recordings count the first unit's own turns; the fight round is measured (notes/facts.md RT003)
    sxs_sim::battle::RECORDED_RULES.store(true, std::sync::atomic::Ordering::Relaxed);
    let a: Vec<String> = std::env::args().collect();
    let rd = |p: &str| std::fs::read_to_string(p).unwrap_or_else(|e| panic!("{}: {}", p, e));
    let r = Rules::from_json(&json::parse(&rd(&a[1])));
    let all = json::parse(&rd(&a[2]));
    let (mut ok, mut seeded, mut n) = (0, 0, 0);
    for (ci, c) in all.get("cases").arr().iter().enumerate() {
        n += 1;
        let mut units: Vec<Unit> = c.get("units").arr().iter().map(|u| Unit::from_state(&r, u)).collect();
        let imm: Vec<i64> = c.get("immortal").arr().iter().map(|x| x.f() as i64).collect();
        let mut rng = if c.get("rng").is_null() { None } else {
            let st: Vec<f64> = c.get("rng").arr().iter().map(|x| x.f()).collect(); seeded += 1; Some(PyRandom::from_state(&st)) };
        run(&r, &mut units, c.get("pvp").b(), rng.as_mut(), c.get("max_turns").f(), &imm);
        let mut good = true;
        for (j, want) in c.get("result").arr().iter().enumerate() {
            let u = &units[j];
            let chk = |k: &str, v: f64| { let w = want.get(k); if w.is_null() { return true; } let w = w.f(); let same = v.to_bits() == w.to_bits() || v == w; if !same && good_print(ci, j, k, v, w) {}; same };
            let ok1 = chk("hp", u.hp) & chk("shield", u.shield) & chk("dealt", u.dealt) & chk("taken", u.taken) & chk("t", u.t)
                & chk("turns", u.turns as f64) & chk("casts", u.casts as f64) & chk("stacks", u.stacks) & chk("pet_shields", u.pet_shields)
                & chk("ctrl_acc", u.ctrl_acc) & (want.get("skip").b() == u.skip);
            good &= ok1;
        }
        if good { ok += 1; }
    }
    println!("fights: {}/{} identical ({} with random rolls)", ok, n, seeded);
    if ok != n { std::process::exit(1); }
}
fn good_print(ci: usize, j: usize, k: &str, v: f64, w: f64) -> bool { if ci < 400 { eprintln!("case {} unit {} {}: rust {} py {}", ci, j, k, v, w); } true }
