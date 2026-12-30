// region_sim.win_rate / lowest_power and battle_check.fight / needed (Python recordings) on the Rust engine.
// usage: region_parity <game.json> <rules.json> <region_rec.json> [ent_rec.json]
use sxs_sim::battle::*;
use sxs_sim::game::*;
use sxs_sim::json::{self, Json};
use sxs_sim::region::*;
fn no_companions(mut p: Json) -> Json {
    if let Json::Obj(v) = &mut p { for (k, x) in v.iter_mut() { if k == "companions" {
        if let Json::Obj(c) = x { for (k2, y) in c.iter_mut() { if k2 == "party" { *y = Json::Arr(vec![]); } } } } } }
    p
}
fn mons(j: &Json) -> Vec<(Stats, Vec<Skill>)> { j.arr().iter().map(|m| (m.get("stats").bmap(), m.get("skills").arr().iter().map(Skill::from_json).collect())).collect() }
fn main() {
    sxs_sim::battle::RECORDED_RULES.store(true, std::sync::atomic::Ordering::Relaxed);
    let a: Vec<String> = std::env::args().collect();
    let rd = |p: &str| json::parse(&std::fs::read_to_string(p).unwrap());
    let data = rd(&a[1]);
    let player = no_companions(data.get("player").clone());
    let gm = Game::new(data, &rd(&a[2]), Some(player));
    let rec = rd(&a[3]);
    let (mut ok, mut n) = (0, 0);
    for r in rec.get("regions").arr() {
        let rg = r.get("region");
        let region = Region { level: rg.get("level").f(), rcmd: rg.get("rcmd").f(), player_level: rg.get("player_level").f(), upper: rg.get("upper").f(),
            bands: rg.get("bands").arr().iter().map(|b| (b.arr()[0].f(), b.arr()[1].f(), b.arr()[2].f())).collect() };
        let f = RFight { mons: mons(r.get("mons")), rounds: r.get("rounds").f() };
        for c in r.get("cases").arr() {
            let got = win_rate(&gm, c.get("cls").s(), &region, &f, c.get("power").f(), c.get("scen").s(), c.get("n").i() as usize, None);
            n += 1; if got == c.get("res").f() { ok += 1; } else { println!("  win_rate {} {}: rust {} py {}", c.get("cls").s(), c.get("scen").s(), got, c.get("res").f()); }
        }
        for c in r.get("lp").arr() {
            let got = lowest_power(&gm, c.get("cls").s(), &region, &f, c.get("scen").s(), c.get("target").f(), c.get("n").i() as usize);
            let want = if c.get("res").is_null() { None } else { Some(c.get("res").f()) };
            n += 1; if got == want { ok += 1; } else { println!("  lowest_power: rust {:?} py {:?}", got, want); }
        }
    }
    for c in rec.get("check").arr() {
        let ms: Vec<(Stats, Vec<Skill>, f64)> = c.get("mons").arr().iter().map(|m| (m.get("stats").bmap(), m.get("skills").arr().iter().map(Skill::from_json).collect(), m.get("level").f())).collect();
        let st = c.get("stats").bmap();
        let (w, s, t) = check_fight(&gm, "Fashi", &st, &ms, c.get("rounds").f(), c.get("level").f(), 30);
        let e = c.get("res").arr();
        n += 1; if w == e[0].f() && s == e[1].f() && t == e[2].f() { ok += 1; } else { println!("  check_fight: rust {} {} {} py {} {} {}", w, s, t, e[0].f(), e[1].f(), e[2].f()); }
        let k = needed(&gm, "Fashi", &st, &["Attack", "Defence", "MaxHp"], &ms, c.get("rounds").f(), c.get("level").f());
        let want = if c.get("needed").is_null() { None } else { Some(c.get("needed").f()) };
        n += 1; if k == want { ok += 1; } else { println!("  needed: rust {:?} py {:?}", k, want); }
    }
    if a.len() > 4 {
        for c in rd(&a[4]).arr() {
            let waves: Vec<Vec<(Stats, Vec<Skill>, f64)>> = c.get("waves").arr().iter().map(|w| w.arr().iter().map(|m|
                (m.get("stats").bmap(), m.get("skills").arr().iter().map(Skill::from_json).collect(), m.get("level").f())).collect()).collect();
            let sk: Vec<Skill> = c.get("loadout").arr().iter().map(Skill::from_json).collect();
            let (w, s) = entrance_fight(&gm, &c.get("stats").bmap(), &sk, c.get("level").f(), &waves, c.get("rounds").f(), c.get("n").i() as usize, c.get("mult").f(), c.get("mon_one").b());
            let e = c.get("res").arr();
            n += 1; if w == e[0].f() && s == e[1].f() { ok += 1; } else { println!("  entrance_fight lv{}: rust {} {} py {} {}", c.get("level").f(), w, s, e[0].f(), e[1].f()); }
        }
    }
    println!("region checks: {}/{} identical", ok, n);
    if ok != n { std::process::exit(1); }
}
