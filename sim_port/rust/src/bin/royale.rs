//! Which side wins an arena vote fight (monster group against monster group), with movement and skill effects.
//! usage (from the repository root): royale <groupA> <groupB> [fights] [--buffs "Blazing Momentum,Electric Arc,..."]
//!        [--table-rates] [--log [--seed n]]          royale --list-buffs          Data: data/royale.json
//! --buffs takes every buff in force, by in-game name, part of its description, or id (python scripts/royale_export.py).
use sxs_sim::royale::*;

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let mut plain = vec![];
    let (mut wanted, mut table, mut log, mut list, mut seed) = (None, false, false, false, 1u32);
    let mut script = None;
    let mut it = args.iter();
    while let Some(a) = it.next() {
        match a.as_str() {
            "--buffs" => wanted = Some(it.next().cloned().unwrap_or_default()),
            "--table-rates" => table = true,
            "--replay" => script = it.next().cloned(),
            "--log" => log = true,
            "--seed" => seed = it.next().and_then(|x| x.parse().ok()).unwrap_or(1),
            "--list-buffs" => list = true,
            _ => plain.push(a.parse::<i32>().unwrap_or_else(|_| { eprintln!("not a number: {a}"); std::process::exit(2) })),
        }
    }
    if !list && plain.len() < 2 { eprintln!("usage: royale <groupA> <groupB> [fights] [--buffs names] [--table-rates] [--log] | royale --list-buffs"); std::process::exit(2); }
    let data = Data::load("data/royale.json");
    if list { for (i, b) in data.buffs() { println!("{i:5}  {}{}", b.name, if b.name.ends_with(b.desc.trim_end_matches('.')) { String::new() } else { format!(": {}", b.desc) }); } return; }
    let (a, b, fights) = (plain[0], plain[1], plain.get(2).map_or(1000, |&n| n.max(1) as u32));
    for g in [a, b] { if !data.has_group(g) { eprintln!("no arena group {g}"); std::process::exit(2); } }
    let buffs: Vec<i32> = match &wanted {
        None => DEFAULT_BUFFS.to_vec(),
        Some(w) => w.split(',').filter(|x| !x.trim().is_empty()).map(|x| data.find_buff(x).unwrap_or_else(|e| { eprintln!("{e} (royale --list-buffs)"); std::process::exit(2) })).collect(),
    };
    let rules = Rules::new(&data, &buffs, table);
    let names: Vec<&str> = data.buffs().into_iter().filter(|x| buffs.contains(&x.0)).map(|x| x.1.name.as_str()).collect();
    println!("round buffs: {}{}", names.join(", "), if wanted.is_none() { "   (the captured game's; give today's with --buffs)" } else { "" });
    if let Some(path) = script {
        let text = std::fs::read_to_string(&path).unwrap_or_else(|e| { eprintln!("{path}: {e}"); std::process::exit(2) });
        for s in seed..seed + fights { for l in replay(&data, &rules, a, b, &text, s) { println!("{l}"); } }
        return;
    }
    if log {
        let mut lines = vec![];
        let o = fight(&data, &rules, a, b, seed, Some(&mut lines));
        for l in lines { println!("{l}"); }
        println!("winner {} after {} rounds", if o.winner == 0 { a } else { b }, o.rounds);
        return;
    }
    let threads = std::thread::available_parallelism().map_or(4, |n| n.get()) as u32;
    let results: Vec<Outcome> = std::thread::scope(|s| {
        let (data, rules) = (&data, &rules);
        let hs: Vec<_> = (0..threads).map(|t| s.spawn(move || (t..fights).step_by(threads as usize).map(|i| fight(data, rules, a, b, i + 1, None)).collect::<Vec<_>>())).collect();
        hs.into_iter().flat_map(|h| h.join().unwrap()).collect()
    });
    let n = results.len() as f64;
    let rounds: f64 = results.iter().map(|o| o.rounds as f64).sum::<f64>() / n;
    for (side, g) in [a, b].into_iter().enumerate() {
        let wins: Vec<&Outcome> = results.iter().filter(|o| o.winner == side).collect();
        let left = if wins.is_empty() { 0.0 } else { wins.iter().map(|o| o.left[side] as f64).sum::<f64>() / wins.len() as f64 };
        let hp = if wins.is_empty() { 0.0 } else { wins.iter().map(|o| o.hp[side]).sum::<f64>() / wins.len() as f64 };
        println!("group {g}: wins {:5.1}%   ({})", 100.0 * wins.len() as f64 / n, data.describe(g));
        if !wins.is_empty() { println!("    when it wins: {:.1} monsters and {:.0}% of its HP left", left, 100.0 * hp); }
    }
    println!("{} fights, {:.1} combat rounds on average", results.len(), rounds);
    for (name, what) in data.gaps(&[a, b]) { println!("not simulated for {name}: {what}"); }
}
