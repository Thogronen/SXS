// The recorded dungeon rooms in the player engine, with its own simple monsters and with the arena engine's behaviour.
// usage (from sim_port): rules_dungeon <floor> <build: skill names, comma separated> [--hp <max HP>] [--fights n]
// Reads data/sxs_sim_dungeon_<floor>.json, rules/out_dungeon_<floor>/rules_surv.json, data/dungeon_rooms.json, data/royale_pve/ (python export_royale_pve.py).
use sxs_sim::json;
use sxs_sim::royale::Data;
use sxs_sim::rules_engine::{run_fight_opts, Model, Scratch};

fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect();
    let opt = |k: &str| a.iter().position(|x| x == k).map(|i| a[i + 1].clone());
    let rd = |p: &str| std::fs::read_to_string(p).unwrap_or_else(|e| panic!("{p}: {e}"));
    let floor = &a[0];
    let sim_path = format!("data/sxs_sim_dungeon_{floor}.json");
    let rules = rd(&format!("rules/out_dungeon_{floor}/rules_surv.json"));
    let mut sim = rd(&sim_path);
    if let Some(hp) = opt("--hp") {
        // ASSUMED override, to see the fight play out when the default character dies before acting
        let from = sim.find("\"player\"").expect("player");
        let at = from + sim[from..].find("\"MaxHp\":").expect("MaxHp") + 8;
        let end = at + sim[at..].find([',', '}']).unwrap();
        sim.replace_range(at..end, &hp);
    }
    let fights: u32 = opt("--fights").map_or(200, |x| x.parse().unwrap());
    let parsed = json::parse(&sim);
    let rj = json::parse(&rules);
    let order: Vec<i32> = a[1].split(',').map(|n| rj.get("skills").obj().iter().find(|(_, v)| v.get("name").s() == n).unwrap_or_else(|| panic!("no skill {n}")).0.parse().unwrap()).collect();
    let charms: Vec<i32> = parsed.get("search").get("equipped").arr().iter().map(|n| parsed.get("search").get("ids").get(n.s()).i()).collect();
    let plain = Model::build(&sim, &rules);
    let mut linked = Model::build(&sim, &rules);
    let rooms = json::parse(&rd("data/dungeon_rooms.json"));
    let groups = json::parse(&rd("data/royale_pve/stage_groups.json"));
    let mut names = vec![];
    for r in rooms.arr() {
        let name = format!("dungeon: stage {}", r.get("stage").i());
        if !linked.stage_ix.contains_key(&name) { continue; }
        let spots: Vec<(i32, i32, i32)> = r.get("monsters").arr().iter().map(|m| { let v = m.arr(); (v[0].i(), v[1].i(), v[2].i()) }).collect();
        linked.use_arena_monsters(&name, Data::load(&format!("data/royale_pve/g{}.json", groups.get(&r.get("stage").i().to_string()).i())), &spots).unwrap_or_else(|e| panic!("{name}: {e}"));
        names.push(name);
    }
    let mut sc = Scratch::new();
    println!("{:<22} {:>28} {:>28}", "room", "simple monsters", "arena behaviour");
    println!("{:<22} {:>9} {:>9} {:>8} {:>9} {:>9} {:>8}", "", "dealt%", "taken", "dies%", "dealt%", "taken", "dies%");
    for name in &names {
        let st = parsed.get("stages").get(name);
        let hp: f64 = st.get("units").arr().iter().map(|u| st.get("kinds").arr()[u.get("kind").i() as usize].get("stats").get("MaxHp").f()).sum();
        print!("{name:<22}");
        for m in [&plain, &linked] {
            let (mut dealt, mut taken, mut died) = (0.0, 0.0, 0);
            for i in 0..fights {
                let r = run_fight_opts(m, &mut sc, &order, &charms, m.stage_ix[name.as_str()], 100 + i, 30, false, 1.0);
                dealt += r.0; taken += r.5; died += (r.3 <= 0.0) as u32;
            }
            let n = fights as f64;
            print!(" {:>8.0}% {:>9.0} {:>7.0}%", 100.0 * dealt / n / hp, taken / n, 100.0 * died as f64 / n);
        }
        println!();
    }
}
