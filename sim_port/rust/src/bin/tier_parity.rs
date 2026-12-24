// best_loadouts (relic tier list core) on the Rust engine vs a Python recording (pool 11, slot level 5, no companions).
// usage: tier_parity <game.json> <rules.json> <tier_rec.json>
use sxs_sim::game::*;
use sxs_sim::json::{self, Json};
use sxs_sim::tier::*;
fn no_companions(mut p: Json) -> Json {
    if let Json::Obj(v) = &mut p { for (k, x) in v.iter_mut() { if k == "companions" {
        if let Json::Obj(c) = x { for (k2, y) in c.iter_mut() { if k2 == "party" { *y = Json::Arr(vec![]); } } } } } }
    p
}
fn main() {
    // the recordings count the first unit's own turns; the fight round is measured (notes/facts.md RT003)
    sxs_sim::battle::RECORDED_RULES.store(true, std::sync::atomic::Ordering::Relaxed);
    let a: Vec<String> = std::env::args().collect();
    let rd = |p: &str| json::parse(&std::fs::read_to_string(p).unwrap());
    let data = rd(&a[1]);
    let player = no_companions(data.get("player").clone());
    let gm = Game::new(data, &rd(&a[2]), Some(player));
    let want = rd(&a[3]);
    let relics: Vec<Relic> = gm.relics(Some(5), None, false).into_iter().filter(|r| r.pools.replace(';', " ").replace(',', " ").split_whitespace().any(|x| x == "11")).collect();
    println!("relics {}", relics.len());
    let stages = gm.pve_stages();
    let pvp_specs = pvp_scenarios(&gm);
    let (mut ok, mut n) = (0, 0);
    for (key, exp) in want.obj() {
        let (cls, mode) = key.split_once('|').unwrap();
        let pvp = mode == "PvP";
        let scen: Vec<&Spec> = if pvp { pvp_specs.iter().collect() } else { stages.iter().map(|s| &s.1).collect() };
        let t = std::time::Instant::now();
        let b = best_loadouts(&gm, cls, &relics, &scen, pvp);
        let mut good = true;
        for (ei, e) in ELEMENTS.iter().enumerate() {
            let ids: Vec<i64> = b.pick4[ei].iter().map(|&i| relics[i].id).collect();
            let want_ids: Vec<i64> = exp.get("pick4").get(e).arr().iter().map(|x| x.f() as i64).collect();
            if ids != want_ids { good = false; println!("  {} {} pick4 differs: {:?} vs py {:?}", key, e, ids, want_ids); }
            let sing = exp.get("singles").get(e).arr();
            if sing.len() != b.singles[ei].len() { good = false; }
            for (x, (g, i)) in sing.iter().zip(&b.singles[ei]) {
                let (pg, pid) = (x.arr()[0].f(), x.arr()[1].f() as i64);
                if relics[*i].id != pid || (g - pg).abs() > 1e-12 { good = false; println!("  {} {} single {} {} vs py {} {}", key, e, relics[*i].id, g, pid, pg); break; }
            }
        }
        n += 1; if good { ok += 1; }
        println!("{} {:?} {}", key, t.elapsed(), if good { "identical" } else { "DIFFERS" });
    }
    println!("tier lists: {}/{}", ok, n);
    if ok != n { std::process::exit(1); }
}
