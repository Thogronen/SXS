// Any stage in the player engine (files from export_stage.py, monsters played by the arena behaviour).
// usage (from sim_port): rules_stage <stage id> <build: skill names, comma separated> [--hp <max HP>] [--fights n]
//                        rules_stage --check <folder of stage files> <build>      one fight in every stage
// Reads data/stages/<id>.json, rules/out_all/rules_surv.json (export_stage.py --rules), data/royale_pve/.
use std::panic::{catch_unwind, AssertUnwindSafe};
use sxs_sim::json;
use sxs_sim::royale::Data;
use sxs_sim::rules_engine::{run_fight_opts, Model, Scratch};

/// The stage's own turn limit. Some stages have none in the tables: they are run for 30, a cut-off chosen here (assumed).
fn limit(m: &Model, name: &str) -> i32 {
    let n = m.data.get("stages").get(name).get("limit").i();
    if n > 0 { n } else { 30 }
}

fn load(sim: &str, rules: &str) -> Result<(Model, String), String> {
    let parsed = json::parse(sim);
    let (name, st) = parsed.get("stages").obj().iter().next().map(|(k, v)| (k.clone(), v)).ok_or("no stage in the file")?;
    let mut m = Model::build(sim, rules);
    let spots: Vec<(i32, i32, i32)> = st.get("spots").arr().iter().map(|s| { let v = s.arr(); (v[0].i(), v[1].i(), v[2].i()) }).collect();
    m.use_arena_monsters(&name, Data::load(&format!("data/royale_pve/g{}.json", st.get("group").i())), &spots)?;
    Ok((m, name))
}

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let opt = |k: &str| a.iter().position(|x| x == k).map(|i| a[i + 1].clone());
    let rd = |p: &str| std::fs::read_to_string(p).unwrap_or_else(|e| panic!("{p}: {e}"));
    let rules = rd("rules/out_all/rules_surv.json");
    let rj = json::parse(&rules);
    let check = a[0] == "--check";
    let order: Vec<i32> = a[if check { 2 } else { 1 }].split(',').map(|n| rj.get("skills").obj().iter().find(|(_, v)| v.get("name").s() == n).unwrap_or_else(|| panic!("no skill {n}")).0.parse().unwrap()).collect();
    let charms = |sim: &str| -> Vec<i32> { let p = json::parse(sim); p.get("search").get("equipped").arr().iter().map(|n| p.get("search").get("ids").get(n.s()).i()).collect() };

    if check {
        let (mut ok, mut unsupported, mut failed) = (0, 0, vec![]);
        std::panic::set_hook(Box::new(|_| {}));
        let mut files: Vec<_> = std::fs::read_dir(&a[1]).expect("folder").map(|e| e.unwrap().path()).filter(|p| p.file_name().unwrap() != "failed.json").collect();
        files.sort();
        let ch = charms(&std::fs::read_to_string(&files[0]).unwrap());
        for p in files {
            let sim = std::fs::read_to_string(&p).unwrap();
            let id = p.file_stem().unwrap().to_string_lossy().to_string();
            let run = catch_unwind(AssertUnwindSafe(|| -> Result<bool, String> {
                let (m, name) = load(&sim, &rules)?;
                let mut sc = Scratch::new();
                let r = run_fight_opts(&m, &mut sc, &order, &ch, m.stage_ix[name.as_str()], 100, limit(&m, &name), false, 1e6);
                if !(r.0.is_finite() && r.5.is_finite()) { panic!("impossible damage figure: dealt {} taken {}", r.0, r.5); }
                Ok(true)
            }));
            match run {
                Ok(Ok(_)) => ok += 1,
                Ok(Err(e)) => { unsupported += 1; failed.push(format!("{id}: {e}")); }
                Err(e) => failed.push(format!("{id}: crashed: {}", e.downcast_ref::<String>().cloned().or_else(|| e.downcast_ref::<&str>().map(|s| s.to_string())).unwrap_or_default())),
            }
        }
        println!("ran {ok}, refused {unsupported}, crashed {}", failed.len() - unsupported);
        std::fs::write(format!("{}/../check_failed.txt", a[1]), failed.join("\n")).unwrap();
        for f in failed.iter().take(12) { println!("  {f}"); }
        return;
    }

    let mut sim = rd(&format!("data/stages/{}.json", a[0]));
    if let Some(hp) = opt("--hp") {
        let from = sim.find("\"player\"").expect("player");
        let at = from + sim[from..].find("\"MaxHp\":").expect("MaxHp") + 8;
        let end = at + sim[at..].find([',', '}']).unwrap();
        sim.replace_range(at..end, &hp);
    }
    let fights: u32 = opt("--fights").map_or(200, |x| x.parse().unwrap());
    let parsed = json::parse(&sim);
    let st = &parsed.get("stages").obj().iter().next().unwrap().1;
    let hp: f64 = st.get("units").arr().iter().map(|u| st.get("kinds").arr()[u.get("kind").i() as usize].get("stats").get("MaxHp").f()).sum();
    let ch = charms(&sim);
    let (m, name) = load(&sim, &rules).unwrap_or_else(|e| panic!("{e}"));
    let mut sc = Scratch::new();
    let (mut dealt, mut taken, mut died, mut cleared) = (0.0, 0.0, 0, 0);
    for i in 0..fights {
        let r = run_fight_opts(&m, &mut sc, &order, &ch, m.stage_ix[name.as_str()], 100 + i, limit(&m, &name), false, 1.0);
        dealt += r.0; taken += r.5; died += (r.3 <= 0.0) as u32; cleared += (r.3 > 0.0 && sc.standing == 0) as u32;
    }
    let n = fights as f64;
    println!("{name}: {} monsters, {hp:.0} HP in all", st.get("units").arr().len());
    println!("over {fights} fights of up to {} {}: cleared {:.0}%, died {:.0}%, dealt {:.0} (health actually removed), took {:.0}", limit(&m, &name), if st.get("own_turns").b() { "of your own turns" } else { "rounds" }, 100.0 * cleared as f64 / n, 100.0 * died as f64 / n, dealt / n, taken / n);
    if st.has("left_out") { println!("note: {} summoned monster(s) have no stats in the tables and are left out", st.get("left_out").arr().len()); }
    if st.get("waves").i() > 1 { println!("note: {} waves, all on the map and acting from the first turn (assumed)", st.get("waves").i()); }
}
