//! Records what the current fight engines and the progression planner answer on a fixed set of builds.
//! usage (from a root that holds sim_port/, data/ and engine/data/): baseline <out dir> [section ...]
//! sections: grid dungeon first timeline pets sets planner progression arena speed   (none = all but speed)
//! It only calls public functions of the sxs_sim library; it changes nothing in any engine.
use std::fmt::Write as _;
use std::time::Instant;
use sxs_sim::json::{self, Json};

fn rd(p: &str) -> String { std::fs::read_to_string(p).unwrap_or_else(|e| panic!("{p}: {e}")) }
fn save(dir: &str, name: &str, text: String) { std::fs::write(format!("{dir}/{name}.tsv"), text).unwrap(); eprintln!("{name}.tsv"); }

/// Fixed builds for the grid engines: 4-skill windows over data.search.pool, and two sets of 4 Charms.
fn grid_builds(data: &Json, ids: &std::collections::HashMap<String, i32>) -> (Vec<Vec<i32>>, Vec<Vec<i32>>) {
    let s = data.get("search");
    let list = |k: &str| -> Vec<i32> { s.get(k).arr().iter().map(|n| ids[n.s()]).collect() };
    let pool = list("pool");
    let orders = (0..pool.len()).step_by(2).map(|i| (0..4).map(|k| pool[(i + k) % pool.len()]).collect()).collect();
    let charms = vec![list("equipped"), list("charm_pool").into_iter().take(4).collect()];
    (orders, charms)
}
fn join(v: &[i32]) -> String { v.iter().map(|x| x.to_string()).collect::<Vec<_>>().join("+") }

const SEEDS: u32 = 40;

fn grid(out: &str) {
    use sxs_sim::rules_engine::{run_fight_opts, Model, Scratch};
    let mut m = Model::build(&rd("sim_port/data/sxs_sim.json"), &rd("sim_port/rules/out/rules_surv.json"));
    let (orders, charms) = grid_builds(&m.data, &m.ids);
    let mut stages: Vec<(String, usize)> = m.stage_ix.iter().map(|(k, v)| (k.clone(), *v)).collect();
    stages.sort_by_key(|x| x.1);
    let mut t = String::from("arena\tstage\torder\tcharms\tturns\tdealt\tearly\tmissed\thp_left\tdied\ttaken\n");
    let mut sc = Scratch::new();
    for arena in [false, true] {
        m.arena = arena;
        for (name, st) in &stages {
            for o in &orders {
                for c in &charms {
                    for turns in [12, 30] {
                        let mut a = [0.0f64; 6];
                        for k in 0..SEEDS {
                            let r = run_fight_opts(&m, &mut sc, o, c, *st, 100 + k, turns, false, 1.0);
                            a[0] += r.0; a[1] += r.1; a[2] += r.2 as f64; a[3] += r.3; a[4] += (r.4 > 0) as u32 as f64; a[5] += r.5;
                        }
                        for x in &mut a { *x /= SEEDS as f64; }
                        writeln!(t, "{arena}\t{name}\t{}\t{}\t{turns}\t{:.3}\t{:.3}\t{:.3}\t{:.3}\t{:.3}\t{:.3}", join(o), join(c), a[0], a[1], a[2], a[3], a[4], a[5]).unwrap();
                    }
                }
            }
        }
    }
    save(out, "grid_rules_engine", t);
}

/// The recorded dungeon rooms, with the grid engine's own monsters ("plain") and with the arena engine's ("linked").
fn dungeon(out: &str) {
    use sxs_sim::royale::Data;
    use sxs_sim::rules_engine::{run_fight_opts, Model, Scratch};
    let rooms = json::parse(&rd("sim_port/data/dungeon_rooms.json"));
    let mut t = String::from("floor\tstage\tmonsters\torder\tdealt\ttaken\tdied\n");
    for floor in [1240, 1241] {
        // a Scratch caches per-build tables of one Model: never share it between data files
        let mut sc = Scratch::new();
        let sim = rd(&format!("sim_port/data/sxs_sim_dungeon_{floor}.json"));
        let rules = rd(&format!("sim_port/rules/out_dungeon_{floor}/rules_surv.json"));
        let plain = Model::build(&sim, &rules);
        let mut linked = Model::build(&sim, &rules);
        let mut names = vec![];
        for r in rooms.arr() {
            let name = format!("dungeon: stage {}", r.get("stage").i());
            if !linked.stage_ix.contains_key(&name) { continue; }
            let spots: Vec<(i32, i32, i32)> = r.get("monsters").arr().iter().map(|m| { let v = m.arr(); (v[0].i(), v[1].i(), v[2].i()) }).collect();
            match linked.use_arena_monsters(&name, Data::load("sim_port/data/royale_pve.json"), &spots) {
                Ok(()) => names.push(name),
                Err(e) => writeln!(t, "{floor}\t{name}\tnot linked: {e}").unwrap(),
            }
        }
        let (orders, charms) = grid_builds(&plain.data, &plain.ids);
        for name in &names {
            for o in orders.iter().take(3) {
                for (label, m) in [("plain", &plain), ("linked", &linked)] {
                    let mut a = [0.0f64; 3];
                    for k in 0..SEEDS {
                        let r = run_fight_opts(m, &mut sc, o, &charms[0], m.stage_ix[name.as_str()], 100 + k, 30, false, 1.0);
                        a[0] += r.0; a[1] += r.5; a[2] += (r.3 <= 0.0) as u32 as f64;
                    }
                    writeln!(t, "{floor}\t{name}\t{label}\t{}\t{:.3}\t{:.3}\t{:.3}", join(o), a[0] / SEEDS as f64, a[1] / SEEDS as f64, a[2] / SEEDS as f64).unwrap();
                }
            }
        }
    }
    save(out, "grid_dungeon", t);
}

fn first(out: &str) {
    use sxs_sim::{run_fight, Model, Scratch};
    let m = Model::build(&rd("sim_port/data/sxs_sim.json"));
    let (orders, charms) = grid_builds(&m.data, &m.ids);
    let mut stages: Vec<(String, usize)> = m.stage_ix.iter().map(|(k, v)| (k.clone(), *v)).collect();
    stages.sort_by_key(|x| x.1);
    let mut t = String::from("stage\torder\tcharms\tturns\tdealt\tearly\tmissed\n");
    let mut sc = Scratch::new();
    for (name, st) in &stages {
        for o in &orders {
            for c in &charms {
                let mut a = [0.0f64; 3];
                for k in 0..SEEDS { let r = run_fight(&m, &mut sc, o, c, *st, 100 + k, 12); a[0] += r.0; a[1] += r.1; a[2] += r.2 as f64; }
                writeln!(t, "{name}\t{}\t{}\t12\t{:.3}\t{:.3}\t{:.3}", join(o), join(c), a[0] / SEEDS as f64, a[1] / SEEDS as f64, a[2] / SEEDS as f64).unwrap();
            }
        }
    }
    save(out, "grid_first_engine", t);
}

const CLASSES: [&str; 6] = sxs_sim::tier::CLASSES;

fn relic_sets(api: &mut sxs_sim::api::Api) -> Vec<String> {
    let all = json::parse(&api.handle(r#"{"op":"relics"}"#));
    let ids: Vec<i64> = all.arr().iter().map(|x| x.get("id").f() as i64).collect();
    let set = |from: usize| ids.iter().skip(from).step_by((ids.len() / 4).max(1)).take(4).map(|i| i.to_string()).collect::<Vec<_>>().join(",");
    vec![String::new(), set(0), set(1), set(2)]
}

/// The web build's front door (api.rs): class sheet + relics against named stages, dungeon boss, Fantasia and PvP.
fn timeline(out: &str) {
    let game = rd("engine/data/game.json");
    let mut api = sxs_sim::api::Api::new(&game, &rd("engine/data/rules.json"));
    let sets = relic_sets(&mut api);
    let data = json::parse(&game);
    let mut fights: Vec<String> = data.get("model").get("pve").obj().iter().map(|(k, _)| format!("\"stage\":\"{k}\"")).collect();
    fights.push("\"boss\":30105,\"level\":44".into());
    fights.push("\"boss\":30105,\"level\":60".into());
    let fan = json::parse(&rd("sim_port/data/fantasia_stages.json"));
    for f in fan.arr().iter().take(4) { fights.push(format!("\"fantasia\":{}", f.get("id").f() as i64)); }
    for c in CLASSES { fights.push(format!("\"opp\":\"{c}\"")); }
    let mut t = String::from("class\trelics\tfight\tanswer\n");
    for c in CLASSES {
        for s in &sets {
            for f in &fights {
                let a = api.handle(&format!("{{\"op\":\"fight\",\"cls\":\"{c}\",\"relics\":[{s}],{f},\"n\":200}}"));
                writeln!(t, "{c}\t[{s}]\t{f}\t{a}").unwrap();
            }
        }
    }
    save(out, "timeline_api", t);
}

fn pets(out: &str) {
    let mut api = sxs_sim::api::Api::new_with_pets(&rd("engine/data/game.json"), &rd("engine/data/rules.json"), Some(&rd("sim_port/data/pets.json")));
    let pj = json::parse(&rd("sim_port/data/pets.json"));
    let names: Vec<String> = pj.get("pets").obj().iter().map(|x| x.0.clone()).collect();
    let data = json::parse(&rd("engine/data/game.json"));
    let stages: Vec<String> = data.get("model").get("pve").obj().iter().map(|(k, _)| format!("{{\"stage\":\"{k}\"}}")).collect();
    let mut t = String::from("class\tpet\tanswer\n");
    for c in CLASSES {
        let ch = api.handle(&format!("{{\"op\":\"character\",\"cls\":\"{c}\"}}"));
        // the answer is [stats, effective]: keep the first object
        let stats = &ch[1..ch.find('}').unwrap() + 1];
        for p in std::iter::once(None).chain(names.iter().map(Some)) {
            let pet = match p { None => "null".to_string(), Some(n) => format!("{{\"name\":\"{n}\",\"level\":50,\"skl\":38,\"share\":1,\"gs\":1}}") };
            let a = api.handle(&format!("{{\"op\":\"petrun\",\"cls\":\"{c}\",\"stats\":{stats},\"fights\":[{},{{\"opp\":\"Zhanshi\"}}],\"pet\":{pet}}}", stages.join(",")));
            writeln!(t, "{c}\t{}\t{a}", p.map_or("(none)", |s| s.as_str())).unwrap();
        }
    }
    save(out, "timeline_pets", t);
}

/// The technique-set search (tsearch.rs): win rate and turns of fixed sets against each region's fights.
fn sets(out: &str) {
    use sxs_sim::tsearch::{Cfg, SearchModel};
    let m = SearchModel::new(json::parse(&rd("engine/data/search.json")), &json::parse(&rd("engine/data/rules.json")));
    let cases = json::parse(&rd("engine/test/search_cases.json"));
    let cfg = Cfg::from_json(cases.arr()[0].get("cfg"));
    let mut t = String::from("region\tfight\tset\tspread\twin\tturns\n");
    for r in &m.regions {
        for e in r.encounters.iter().take(4) {
            for spread in [false, true] {
                let ctx = m.setup(r, e, &cfg, spread);
                for set in m.owned.chunks(4).filter(|c| c.len() == 4).take(4) {
                    let a = m.score(&ctx, set, 60, 0, None);
                    writeln!(t, "{}\t{}\t{:?}\t{spread}\t{:.4}\t{:.3}", r.name, e.label, set, a.0, a.1).unwrap();
                }
            }
        }
    }
    save(out, "timeline_sets", t);
}

/// (rank index, level, gear upgrade, slot level, prayers): five points along a run
const ACCOUNTS: [(usize, u32, u32, u32, u32); 5] = [(1, 12, 5, 3, 0), (3, 28, 15, 12, 40), (5, 44, 30, 25, 120), (8, 70, 60, 50, 300), (11, 95, 90, 70, 600)];

/// The progression planner's own fight call (planner/combat.rs), every fight of every region.
fn planner(out: &str) {
    use sxs_sim::planner::combat::{account, fight, power, Build};
    let m = sxs_sim::planner::model::model();
    let mut t = String::from("account\tmap\tregion\tsid\twin\tshare\n");
    for (a, &(idx, level, up, slot, pulled)) in ACCOUNTS.iter().enumerate() {
        let b = Build { idx, level, up, slot, pulled, ..Default::default() };
        writeln!(t, "{a}\tpower\t{:?}", power(&b)).unwrap();
        let acc = account(&b);
        for d in &m.regions {
            let sids: std::collections::BTreeSet<i64> = d.fights.iter().map(|f| f.sid).chain([d.ent]).filter(|&s| s != 0).collect();
            for sid in sids {
                let got = fight(&b, &acc, sid, d.level, &d.sub, d.rcmd, 6);
                match got {
                    Some((w, s)) => writeln!(t, "{a}\t{}\t{}\t{sid}\t{w:.4}\t{s:.4}", d.map, d.r).unwrap(),
                    None => writeln!(t, "{a}\t{}\t{}\t{sid}\tnot buildable\t", d.map, d.r).unwrap(),
                }
            }
        }
    }
    save(out, "planner_fights", t);
}

/// The whole progression engine: 100 days from server day 1, one row a day.
fn progression(out: &str) {
    use sxs_sim::planner::{plan, State, HORIZON};
    let mut t = String::from("day\tlevel\tcap\trank\tpower\tup\tslot\tcleared\tgoddess\trolla\tore\trefined\tdawnium\tblocked\n");
    let t0 = Instant::now();
    plan(State::new_day1(), HORIZON, 4, |s| {
        let r = s.record();
        let block = s.blocked_at().map(|(n, w)| format!("{n} ({:.0}%)", w * 100.0)).unwrap_or_default();
        writeln!(t, "{}\t{}\t{}\t{}\t{:.0}\t{}\t{}\t{}\t{}\t{:.0}\t{:.0}\t{:.0}\t{:.0}\t{block}", r.day, r.level, r.cap, r.rank, r.power, r.up, r.slot, r.cleared, r.goddess, r.rolla, r.ore, r.refined, r.dawnium).unwrap();
    });
    eprintln!("progression run: {:.1} s", t0.elapsed().as_secs_f64());
    save(out, "progression_100_days", t);
}

fn arena(out: &str) {
    use sxs_sim::royale::{fight, Data, Rules, DEFAULT_BUFFS};
    let d = Data::load("data/royale.json");
    let rules = Rules::new(&d, &DEFAULT_BUFFS, false);
    let all: Vec<i32> = (0..2_000_000).filter(|&g| d.has_group(g)).collect();
    let pick: Vec<i32> = all.iter().step_by((all.len() / 24).max(1)).copied().collect();
    let mut t = String::from("a\tb\twins_a\trounds\thp_a\thp_b\n");
    for p in pick.chunks(2).filter(|c| c.len() == 2) {
        let (mut wins, mut rounds, mut hp) = (0u32, 0.0, [0.0f64; 2]);
        for seed in 1..=400u32 {
            let o = fight(&d, &rules, p[0], p[1], seed, None);
            wins += (o.winner == 0) as u32; rounds += o.rounds as f64; hp[0] += o.hp[0]; hp[1] += o.hp[1];
        }
        writeln!(t, "{}\t{}\t{:.4}\t{:.3}\t{:.4}\t{:.4}", p[0], p[1], wins as f64 / 400.0, rounds / 400.0, hp[0] / 400.0, hp[1] / 400.0).unwrap();
    }
    save(out, "arena_royale", t);
}

/// Microseconds for one fight, one thread.
fn timed(n: u32, mut f: impl FnMut(u32)) -> f64 {
    let mut best = f64::INFINITY;
    for _ in 0..3 {
        let t = Instant::now();
        for k in 0..n { f(k); }
        best = best.min(t.elapsed().as_secs_f64() * 1e6 / n as f64);
    }
    best
}

fn speed(out: &str) {
    let mut t = String::from("engine\tstage\tfoes\tsetting\tus_per_fight\tnote\n");
    {
        use sxs_sim::rules_engine::{run_fight_opts, Model, Scratch};
        let m = Model::build(&rd("sim_port/data/sxs_sim.json"), &rd("sim_port/rules/out/rules_surv.json"));
        let (orders, charms) = grid_builds(&m.data, &m.ids);
        let mut sc = Scratch::new();
        let mut names: Vec<(&String, &usize)> = m.stage_ix.iter().collect();
        names.sort_by_key(|x| *x.1);
        for (name, &st) in names {
            let foes = m.data.get("stages").get(name).get("units").arr().len();
            for turns in [12, 30] {
                let us = timed(2000, |k| { std::hint::black_box(run_fight_opts(&m, &mut sc, &orders[k as usize % orders.len()], &charms[0], st, 100 + k, turns, false, 1.0)); });
                writeln!(t, "grid rules_engine\t{name}\t{foes}\tturns {turns}\t{us:.1}\t").unwrap();
            }
        }
    }
    {
        use sxs_sim::{run_fight, Model, Scratch};
        let m = Model::build(&rd("sim_port/data/sxs_sim.json"));
        let (orders, charms) = grid_builds(&m.data, &m.ids);
        let mut sc = Scratch::new();
        let mut names: Vec<(&String, &usize)> = m.stage_ix.iter().collect();
        names.sort_by_key(|x| *x.1);
        for (name, &st) in names {
            let us = timed(2000, |k| { std::hint::black_box(run_fight(&m, &mut sc, &orders[k as usize % orders.len()], &charms[0], st, 100 + k, 12)); });
            writeln!(t, "grid first engine\t{name}\t\tturns 12\t{us:.1}\t").unwrap();
        }
    }
    {
        use sxs_sim::game::{Game, Spec};
        use sxs_sim::region::check_fight;
        let data = json::parse(&rd("engine/data/game.json"));
        let gm = Game::new(data, &json::parse(&rd("engine/data/rules.json")), None);
        let stats = gm.character("Shushi").0;
        for (name, spec) in gm.pve_stages() {
            let Spec::Pve { units, .. } = &spec else { continue };
            let mons: Vec<_> = units.iter().map(|(m, lv)| (m.stats.clone(), m.skills.clone(), *lv)).collect();
            for rounds in [12.0, 30.0] {
                let mut turns = 0.0;
                let us = timed(1, |_| { turns = check_fight(&gm, "Shushi", &stats, &mons, rounds, 44.0, 2000).2; }) / 2000.0;
                writeln!(t, "timeline battle\t{name}\t{}\trounds {rounds}\t{us:.1}\tturns used {turns:.1}", mons.len()).unwrap();
            }
        }
    }
    {
        use sxs_sim::planner::combat::{account, fight, Build};
        let m = sxs_sim::planner::model::model();
        let (idx, level, up, slot, pulled) = ACCOUNTS[2];
        let b = Build { idx, level, up, slot, pulled, ..Default::default() };
        let acc = account(&b);
        let fights: Vec<(i64, f64, &str, f64)> = m.regions.iter().flat_map(|d| d.fights.iter().map(move |f| (f.sid, d.level, d.sub.as_str(), d.rcmd))).collect();
        let t0 = Instant::now();
        for (sid, lv, sub, rcmd) in &fights { std::hint::black_box(fight(&b, &acc, *sid, *lv, sub, *rcmd, 6)); }
        let per = t0.elapsed().as_secs_f64() * 1e6 / fights.len() as f64;
        writeln!(t, "planner call (6 seeds, may retry gear sets)\tall {} region fights\t\taccount 2\t{per:.1}\tper call, not per fight", fights.len()).unwrap();
    }
    {
        use sxs_sim::royale::{fight, Data, Rules, DEFAULT_BUFFS};
        let d = Data::load("data/royale.json");
        let rules = Rules::new(&d, &DEFAULT_BUFFS, false);
        let all: Vec<i32> = (0..2_000_000).filter(|&g| d.has_group(g)).collect();
        let pick: Vec<i32> = all.iter().step_by((all.len() / 8).max(1)).copied().collect();
        for p in pick.chunks(2).filter(|c| c.len() == 2) {
            let mut rounds = 0.0;
            let us = timed(500, |k| { rounds += fight(&d, &rules, p[0], p[1], k + 1, None).rounds as f64; });
            writeln!(t, "arena royale\t{} v {}\t\tto the end\t{us:.1}\trounds {:.1}", p[0], p[1], rounds / 1500.0).unwrap();
        }
    }
    save(out, "speed", t);
}

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let out = a.first().expect("usage: baseline <out dir> [section ...]").clone();
    std::fs::create_dir_all(&out).unwrap();
    let all: [(&str, fn(&str)); 10] = [("grid", grid), ("dungeon", dungeon), ("first", first), ("timeline", timeline), ("pets", pets), ("sets", sets),
        ("planner", planner), ("progression", progression), ("arena", arena), ("speed", speed)];
    let mut failed = vec![];
    for (name, run) in all {
        if a.len() == 1 && name == "speed" { continue; }
        if a.len() > 1 && !a[1..].iter().any(|x| x == name) { continue; }
        let t = Instant::now();
        let o = out.clone();
        if std::panic::catch_unwind(move || run(&o)).is_err() { failed.push(name); }
        eprintln!("{name}: {:.1} s", t.elapsed().as_secs_f64());
    }
    if !failed.is_empty() { eprintln!("FAILED sections: {failed:?}"); std::process::exit(1); }
}
