// Checks game.rs (characters, monsters, partners, pets, teams, scoring) against engine\test\builds.json from Python.
// usage: game_parity <game.json> <rules.json> <builds.json>
use sxs_sim::battle::*;
use sxs_sim::game::*;
use sxs_sim::json;
fn main() {
    // the recordings count the first unit's own turns; the fight round is measured (notes/facts.md RT003)
    sxs_sim::battle::RECORDED_RULES.store(true, std::sync::atomic::Ordering::Relaxed);
    let a: Vec<String> = std::env::args().collect();
    let rd = |p: &str| json::parse(&std::fs::read_to_string(p).unwrap_or_else(|e| panic!("{}: {}", p, e)));
    let t0 = std::time::Instant::now();
    let gm = Game::new(rd(&a[1]), &rd(&a[2]), None);
    let want = rd(&a[3]);
    println!("game built in {:?}", t0.elapsed());
    // characters
    let (mut ok, mut n) = (0, 0);
    for (cls, exp) in want.get("characters").obj() {
        let (s, eff) = gm.character(cls);
        let e0 = exp.arr()[0].bmap(); let e1 = exp.arr()[1].bmap();
        n += 1;
        if s == e0 && eff == e1 { ok += 1; } else { for (k, v) in &e0 { if s.get(k) != Some(v) { println!("  {} {}: rust {:?} py {}", cls, k, s.get(k), v); break; } } }
    }
    println!("characters: {}/{}", ok, n);
    let pool: std::collections::HashMap<i64, Relic> = gm.relics(None, None, false).into_iter().map(|r| (r.id, r)).collect();
    let worn = |cls: &str, ids: &[i64]| { let (s, eff) = gm.character(cls); let rs: Vec<&Relic> = ids.iter().map(|i| &pool[i]).collect(); gm.with_relics(&s, &eff, &rs) };
    let (mut ok, mut n) = (0, 0);
    for x in want.get("with_relics").arr() {
        let ids: Vec<i64> = x.arr()[1].arr().iter().map(|i| i.f() as i64).collect();
        n += 1; if worn(x.arr()[0].s(), &ids) == x.arr()[2].bmap() { ok += 1; }
    }
    println!("with relics: {}/{}", ok, n);
    let stages = gm.pve_stages();
    let (mut ok, mut n, mut sok, mut sn) = (0, 0, 0, 0);
    let t1 = std::time::Instant::now();
    for x in want.get("scores").arr() {
        let cls = x.get("cls").s();
        let ids: Vec<i64> = x.get("relics").arr().iter().map(|i| i.f() as i64).collect();
        let stats = worn(cls, &ids);
        if x.has("score") {
            let specs: Vec<&Spec> = stages.iter().map(|s| &s.1).collect();
            let sc = gm.score(cls, &gm.character(cls).0, &specs, false, None);
            let w = x.get("score").f(); sn += 1;
            if (sc - w).abs() <= 1e-12 * w.abs() { sok += 1; }
            continue;
        }
        let pvp = x.get("pvp").b();
        let owned;
        let spec: &Spec = if pvp { owned = Spec::Pvp { cls: x.get("opp").s().to_string(), stats: gm.character(x.get("opp").s()).0, skills: None }; &owned }
            else if !x.get("stage").is_null() { &stages.iter().find(|s| s.0 == x.get("stage").s()).unwrap().1 }
            else { owned = gm.stage(x.get("boss").f() as i64, Some(44.0), false); &owned };
        let nn = if !x.get("stage").is_null() { 20 } else { 10 };
        let (k, d) = gm.ttk_ttd(cls, &stats, spec, pvp, None);
        let win = gm.winrate(cls, &stats, spec, pvp, nn, None);
        let e = x.get("ttk_ttd").arr();
        n += 1;
        if k == e[0].f() && d == e[1].f() && win == x.get("win").f() { ok += 1; }
        else if n - ok <= 5 { println!("  {} {:?}: rust {} {} {} py {} {} {}", cls, x.get("stage").s(), k, d, win, e[0].f(), e[1].f(), x.get("win").f()); }
    }
    println!("time to kill / die and win rate: {}/{} identical; scores {}/{}; {:?} per fight set", ok, n, sok, sn, t1.elapsed() / n.max(1) as u32);
    if ok != n || sok != sn { std::process::exit(1); }
}
