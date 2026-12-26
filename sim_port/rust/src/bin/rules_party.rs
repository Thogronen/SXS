// Up to four players against the monsters of a stage, in the grid engine.
// usage (from sim_port): rules_party <stage id> <build of player 1> [build 2] [build 3] [build 4] [--fights n] [--hp <max HP of each>]
//                        rules_party --check <folder of stage files> <build>      a team of one must equal the solo fight
// A build is Technique names, comma separated. Every player is the same character (data/stages/<id>.json) with the
// Charms of that file. Reads rules/out_all/rules_surv.json (export_stage.py --rules) and data/royale_pve/.
use sxs_sim::json;
use sxs_sim::royale::Data;
use sxs_sim::rules_engine::{run_fight_with, run_party, Model, Scratch};

fn load(sim: &str, rules: &str) -> Result<(Model, String), String> {
    let parsed = json::parse(sim);
    let (name, st) = parsed.get("stages").obj().iter().next().map(|(k, v)| (k.clone(), v)).ok_or("no stage in the file")?;
    let mut m = Model::build(sim, rules);
    let spots: Vec<(i32, i32, i32)> = st.get("spots").arr().iter().map(|s| { let v = s.arr(); (v[0].i(), v[1].i(), v[2].i()) }).collect();
    m.use_arena_monsters(&name, Data::load(&format!("data/royale_pve/g{}.json", st.get("group").i())), &spots)?;
    Ok((m, name))
}

fn main() {
    let mut a: Vec<String> = std::env::args().skip(1).collect();
    let mut fights = 200u32;
    if let Some(i) = a.iter().position(|x| x == "--fights") { fights = a[i + 1].parse().expect("--fights n"); a.drain(i..i + 2); }
    let rd = |p: &str| std::fs::read_to_string(p).unwrap_or_else(|e| panic!("{p}: {e}"));
    let rules = rd("rules/out_all/rules_surv.json");
    let rj = json::parse(&rules);
    let order = |b: &str| -> Vec<i32> { b.split(',').map(|n| rj.get("skills").obj().iter().find(|(_, v)| v.get("name").s() == n).unwrap_or_else(|| panic!("no skill {n}")).0.parse().unwrap()).collect() };
    let charms = |sim: &str| -> Vec<i32> { let p = json::parse(sim); p.get("search").get("equipped").arr().iter().map(|n| p.get("search").get("ids").get(n.s()).i()).collect() };
    let offsets: Vec<(i32, i32)> = rj.get("team_pos").arr().iter().map(|v| (v.arr()[0].i(), v.arr()[1].i())).collect();
    let limit = |m: &Model, name: &str| { let n = m.data.get("stages").get(name).get("limit").i(); if n > 0 { n } else { 30 } };          // 30: assumed cut-off

    if a[0] == "--check" {
        let mut files: Vec<_> = std::fs::read_dir(&a[1]).expect("folder").map(|e| e.unwrap().path()).filter(|p| p.file_stem().unwrap().to_string_lossy().chars().all(|c| c.is_ascii_digit())).collect();
        files.sort();
        let build = order(&a[2]);
        let ch = charms(&rd(files[0].to_str().unwrap()));
        let (mut same, mut skipped, mut differ) = (0, 0, vec![]);
        for p in files {
            let sim = std::fs::read_to_string(&p).unwrap();
            let id = p.file_stem().unwrap().to_string_lossy().to_string();
            let run = (|| -> Result<Option<String>, String> {
                let (m, name) = load(&sim, &rules)?;
                let mut sc = Scratch::new();
                let si = m.stage_ix[name.as_str()];
                for seed in 100..100 + fights {
                    let s = run_fight_with(&m, &mut sc, &build, &ch, si, seed, limit(&m, &name), false, 1.0, &[], None);
                    let t = run_party(&m, &mut sc, &[(build.clone(), ch.clone())], &offsets, si, seed, limit(&m, &name))?;
                    let x = t.members[0];
                    if [s.0, s.3, s.5].map(f64::to_bits) != [x.dealt, x.hp, x.taken].map(f64::to_bits) { return Ok(Some(format!("seed {seed}: solo dealt {} hp {} took {}, team of one {} {} {}", s.0, s.3, s.5, x.dealt, x.hp, x.taken))); }
                }
                Ok(None)
            })();
            match run { Ok(None) => same += 1, Ok(Some(d)) => differ.push(format!("{id}: {d}")), Err(e) => { println!("  {id}: {e}"); skipped += 1 } }
        }
        println!("{same} stages the same, {} differ, {skipped} not runnable", differ.len());
        for d in differ.iter().take(10) { println!("  {d}"); }
        std::process::exit(if differ.is_empty() { 0 } else { 1 });
    }

    let mut hp = None;
    if let Some(i) = a.iter().position(|x| x == "--hp") { hp = Some(a[i + 1].clone()); a.drain(i..i + 2); }
    let mut sim = rd(&format!("data/stages/{}.json", a[0]));
    if let Some(hp) = hp {          // ASSUMED override, to see a fight play out when the default character dies before acting
        let from = sim.find("\"player\"").expect("player");
        let at = from + sim[from..].find("\"MaxHp\":").expect("MaxHp") + 8;
        let end = at + sim[at..].find([',', '}']).unwrap();
        sim.replace_range(at..end, &hp);
    }
    let ch = charms(&sim);
    let team: Vec<(Vec<i32>, Vec<i32>)> = a[1..].iter().map(|b| (order(b), ch.clone())).collect();
    assert!(!team.is_empty() && team.len() <= 4, "one to four builds");
    let (m, name) = load(&sim, &rules).unwrap_or_else(|e| panic!("{e}"));
    let mut sc = Scratch::new();
    let (mut cleared, mut turns) = (0, 0.0);
    let mut sum = vec![(0.0, 0.0, 0u32); team.len()];
    for i in 0..fights {
        let r = run_party(&m, &mut sc, &team, &offsets, m.stage_ix[name.as_str()], 100 + i, limit(&m, &name)).unwrap_or_else(|e| panic!("{e}"));
        cleared += r.cleared as u32; turns += r.turns as f64;
        for (s, x) in sum.iter_mut().zip(&r.members) { s.0 += x.dealt; s.1 += x.taken; s.2 += (x.hp <= 0.0) as u32; }
    }
    let n = fights as f64;
    println!("{name}: {} player(s), {fights} fights: cleared {:.0}%, {:.0} turns", team.len(), 100.0 * cleared as f64 / n, turns / n);
    for (i, s) in sum.iter().enumerate() { println!("  player {}: died {:.0}%, dealt {:.0}, took {:.0}", i + 1, 100.0 * s.2 as f64 / n, s.0 / n, s.1 / n); }
}
