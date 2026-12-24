// pet_model.run() recordings (Python, planner patches on) replayed on the Rust engine.
// usage: pets_parity <game.json> <pets.json> <rules.json> <pets_rec.json>
use sxs_sim::game::*;
use sxs_sim::json::{self, Json};
use sxs_sim::pets::*;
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
    let mut data = rd(&a[1]); merge_pets(&mut data, &rd(&a[2]));
    let player = no_companions(data.get("player").clone());
    let mut gm = Game::new(data, &rd(&a[3]), Some(player));
    gm.planner_patches(true);
    let rec = rd(&a[4]);
    let stages = gm.pve_stages();
    let bosses: Vec<&Spec> = stages.iter().filter(|s| s.0.starts_with("boss")).map(|s| &s.1).collect();
    let (mut ok, mut n) = (0, 0);
    let t = std::time::Instant::now();
    for r in rec.arr() {
        let cls = r.get("cls").s();
        let stats = gm.character(cls).0;
        let cfg = if r.get("name").is_null() { None } else { Some(PetCfg::from_json(r)) };
        let got = gm.pet_run(cls, &stats, cfg.as_ref(), &bosses);
        n += 1;
        let want = r.get("res").arr();
        let same = got.len() == want.len() && got.iter().zip(want).all(|(g, w)| g.0 == w.arr()[0].f() && g.1 == w.arr()[1].f());
        if same { ok += 1; } else if n - ok <= 6 { println!("  {} {} {:?}: rust {:?} py {:?}", cls, r.get("name").s(), r.get("mode").s(), got, want.iter().map(|w| (w.arr()[0].f(), w.arr()[1].f())).collect::<Vec<_>>()); }
    }
    println!("pet runs: {}/{} identical ({:.2?} per run)", ok, n, t.elapsed() / n as u32);
    if ok != n { std::process::exit(1); }
}
