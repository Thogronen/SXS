//! Python (scripts/planner.py, progression/relics.py) against the Rust planner on the same inputs.
//!   python scripts\export_planner_model.py --ref   then   cargo run --release --bin planner_parity
use sxs_sim::json::{self, Json};
use sxs_sim::planner::combat::{account, fight, power, relics, Build};

fn build(c: &Json) -> Build {
    let m = sxs_sim::planner::model::model();
    let lv = c.get("level").f();
    Build {
        level: lv as u32, idx: c.get("idx").f() as usize, up: c.get("up").f() as u32, slot: c.get("slot").f() as u32,
        pulled: c.get("pulled").f() as u32, aff_lv: sxs_sim::planner::model::interp(&m.affinity, lv) as u32,
        pet_lv: (lv as u32).clamp(1, 120), relics: Default::default(), bonus: Default::default(),
        companions: m.day1_partners.clone(), legacy: true, // planner.py's gear and classes, for this comparison only
        ..Default::default()
    }
}

fn close(a: f64, b: f64) -> bool { (a - b).abs() <= 1e-6 * a.abs().max(b.abs()).max(1.0) }

fn main() {
    sxs_sim::battle::RECORDED_RULES.store(true, std::sync::atomic::Ordering::Relaxed);
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/../data/planner_ref.json");
    let r = json::parse(&std::fs::read_to_string(path).expect("run export_planner_model.py --ref first"));
    let (mut ok, mut n) = (0, 0);
    let mut check = |good: bool, what: String| { n += 1; if good { ok += 1 } else { println!("  {what}") } };
    let cases = r.get("cases").arr();
    for (i, c) in cases.iter().enumerate() {
        let b = build(c);
        let p = power(&b);
        check(p == c.get("power").f(), format!("case {i} power: rust {p} python {}", c.get("power").f()));
        let (stats, loadout) = account(&b);
        let want = c.get("stats").bmap();
        let mut keys: Vec<&String> = stats.keys().chain(want.keys()).collect();
        keys.sort();
        keys.dedup();
        let bad: Vec<String> = keys.iter().filter(|k| !close(stats.get(**k).copied().unwrap_or(0.0), want.get(**k).copied().unwrap_or(0.0)))
            .map(|k| format!("{k} {:?}/{:?}", stats.get(*k), want.get(*k))).collect();
        check(bad.is_empty(), format!("case {i} stats: {}", bad.join(", ")));
        let sk = c.get("loadout").arr();
        let same = sk.len() == loadout.len() && sk.iter().zip(&loadout).all(|(a, s)| {
            let hits = a.get("hits").arr();
            a.get("id").f() as i64 == s.id && hits.len() == s.hits.len() && a.get("cd").f() == s.cd
                && hits.iter().zip(&s.hits).all(|(h, x)| close(h.arr()[0].f(), x.0) && close(h.arr()[1].f(), x.1))
        });
        check(same, format!("case {i} skills differ"));
    }
    for f in r.get("fights").arr() {
        let b = build(&cases[f.get("case").f() as usize]);
        let got = fight(&b, &account(&b), f.get("sid").f() as i64, f.get("level").f(), f.get("sub").s(), 0.0, 6);
        let (w, s) = (f.get("win").f(), f.get("share").f());
        check(got.is_some_and(|g| g.0 == w && close(g.1, s)), format!("fight {}: rust {got:?} python ({w}, {s})", f.get("sid").f()));
    }
    for (i, c) in r.get("relics").arr().iter().enumerate() {
        // Python counts one draw per badge; the table (TbChestInfo) says 10 badges a draw, so Rust gets 10x the badges here.
        let pairs = |k: &str, x: f64| -> Vec<(i64, f64)> { c.get(k).obj().iter().map(|(a, v)| (a.parse().unwrap(), v.f() * x)).collect() };
        let maps: Vec<i64> = c.get("maps").arr().iter().map(|x| x.f() as i64).collect();
        let got = relics(&pairs("badges", 10.0), &maps, &pairs("sand", 1.0));
        let want = c.get("stats").bmap();
        check(close(got.1, c.get("total").f()) && close(got.2, c.get("exp").f()) && want.len() == got.0.len()
            && want.iter().all(|(k, v)| close(got.0.get(k).copied().unwrap_or(0.0), *v)), format!("relic case {i}: rust {} python {}", got.1, c.get("total").f()));
    }
    println!("planner parity: {ok}/{n} identical");
    if ok != n { std::process::exit(1); }
}
