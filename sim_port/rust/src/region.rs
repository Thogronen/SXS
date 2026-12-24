// Region checks on the battle engine: how far under a region's recommended Power can you be and still win its fights.
// Port of scripts\region_sim.py (suppression, player_stats, win_rate, lowest_power) and of scripts\battle_check.py (fight, needed).
// Region data (placements, monsters at the region's rank) is read from the game files by Python and passed in as plain numbers;
// the fights run here. Parity: src\bin\region_parity.rs vs Python recordings.
use crate::battle::*;
use crate::game::*;

pub const POWER_NOW: f64 = 93500.0;     // assumed: today's Power for battle_sim.SHEET (facts B018)
pub const SCALED: [&str; 4] = ["Attack", "Defence", "MaxHp", "Speed"];

pub struct Region { pub level: f64, pub rcmd: f64, pub bands: Vec<(f64, f64, f64)>, pub player_level: f64, pub upper: f64 }
pub struct RFight { pub mons: Vec<(Stats, Vec<Skill>)>, pub rounds: f64 }

/// scenario name -> (monsters also gain from your shortfall, share of Power that sits in ATK/DEF/HP/SPD)
pub fn scenario(name: &str) -> (bool, f64) {
    match name { "base" => (false, 1.0), "monsters hit harder" => (true, 1.0), "stats drop faster" => (false, 0.7), _ => panic!("scenario {}", name) }
}

/// region_sim.suppression: s for x = (your Power - Rcmd) / Rcmd. RangeLimit is the lower edge of its band (assumed).
pub fn suppression(bands: &[(f64, f64, f64)], x: f64, upper: f64) -> f64 {
    let mut rows = bands.to_vec();
    rows.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let (mut a, mut b) = (rows[0].1, rows[0].2);
    for &(lim, pa, pb) in &rows { if x >= lim { a = pa; b = pb; } }
    (a * x + b).min(upper)
}

pub fn player_stats(gm: &Game, cls: &str, level: f64, power: f64, share: f64) -> Stats {
    let mut stats = gm.character(cls).0;
    for (k, v) in gm.curve(3, level as i64) { stats.insert(k, v); }      // level base constants
    let k = (0.05f64).max(1.0 + (power / POWER_NOW - 1.0) / share);
    for p in SCALED { if let Some(v) = stats.get_mut(p) { *v *= k; } }
    stats
}

/// region_sim.win_rate
pub fn win_rate(gm: &Game, cls: &str, region: &Region, f: &RFight, power: f64, scen: &str, n: usize, level: Option<f64>) -> f64 {
    let (mirrored, share) = scenario(scen);
    let level = level.unwrap_or(region.player_level);
    let s = suppression(&region.bands, (power - region.rcmd) / region.rcmd, region.upper);
    let you = if s > 0.0 { 1.0 + s } else { 1.0 / (1.0 - s) };
    let mut r = gm.r.clone();
    r.gap = Some([you, if mirrored && s < 0.0 { 1.0 / you } else { 1.0 }]);
    let stats = player_stats(gm, cls, level, power, share);
    let (skills, procs) = gm.base_loadout(cls);
    let mut wins = 0.0;
    for i in 0..n {
        let mut rng = PyRandom::seeded(1000 + i as u32);
        let mut all = vec![Unit::new(&r, stats.clone(), skills.clone(), level, 0, true, procs.clone(), 1.0)];
        for (st, sk) in &f.mons { all.push(Unit::new(&r, st.clone(), sk.clone(), region.level, 1, false, Procs::default(), 1.0)); }
        run(&r, &mut all, false, Some(&mut rng), f.rounds, &[]);
        if all[0].hp > 0.0 && all[1..].iter().all(|u| u.hp <= 0.0) { wins += 1.0; }
    }
    wins / n as f64
}

/// region_sim.lowest_power: smallest Power / Rcmd that still wins `target` of the fights (bisection); None = even 3x does not
pub fn lowest_power(gm: &Game, cls: &str, region: &Region, f: &RFight, scen: &str, target: f64, n: usize) -> Option<f64> {
    let rec = region.rcmd;
    let (mut lo, mut hi) = (0.1f64, 3.0f64);
    if win_rate(gm, cls, region, f, rec * hi, scen, n, None) < target { return None; }
    for _ in 0..9 {
        let mid = (lo + hi) / 2.0;
        if win_rate(gm, cls, region, f, rec * mid, scen, n, None) >= target { hi = mid; } else { lo = mid; }
    }
    Some(hi)
}

/// battle_check.fight: (win rate, average share of enemy HP removed when the fight ends, your turns used); no power gap
pub fn check_fight(gm: &Game, cls: &str, stats: &Stats, mons: &[(Stats, Vec<Skill>, f64)], rounds: f64, level: f64, n: usize) -> (f64, f64, f64) {
    let (skills, procs) = gm.base_loadout(cls);
    let (mut wins, mut share, mut turns) = (0.0, 0.0, 0.0);
    for i in 0..n {
        let mut rng = PyRandom::seeded(1000 + i as u32);
        let mut all = vec![Unit::new(&gm.r, stats.clone(), skills.clone(), level, 0, true, procs.clone(), 1.0)];
        for (st, sk, lv) in mons { all.push(Unit::new(&gm.r, st.clone(), sk.clone(), *lv, 1, false, Procs::default(), 1.0)); }
        let start = all[0].t;
        run(&gm.r, &mut all, false, Some(&mut rng), rounds, &[]);
        if all[0].hp > 0.0 && all[1..].iter().all(|u| u.hp <= 0.0) { wins += 1.0; }
        let mut rem = vec![]; let mut tot = vec![];
        for u in &all[1..] { rem.push(u.max - u.hp.max(0.0)); tot.push(u.max); }
        share += py_sum(&rem) / py_sum(&tot);
        turns += ((all[0].t - start) / all[0].interval).round_ties_even();
    }
    (wins / n as f64, share / n as f64, turns / n as f64)
}
/// battle_check.needed: smallest multiplier on those stats that wins half the fights (None if 4x is not enough)
pub fn needed(gm: &Game, cls: &str, stats: &Stats, keys: &[&str], mons: &[(Stats, Vec<Skill>, f64)], rounds: f64, level: f64) -> Option<f64> {
    let scaled = |k: f64| { let mut s = stats.clone(); for p in keys { if let Some(v) = s.get_mut(*p) { *v *= k; } } s };
    if check_fight(gm, cls, &scaled(4.0), mons, rounds, level, 100).0 < 0.5 { return None; }
    let (mut lo, mut hi) = (0.5f64, 4.0f64);
    for _ in 0..10 {
        let mid = (lo + hi) / 2.0;
        if check_fight(gm, cls, &scaled(mid), mons, rounds, level, 100).0 >= 0.5 { hi = mid; } else { lo = mid; }
    }
    Some(hi)
}

/// entrance_sim.fight: waves with HP and cooldowns carried over; (win rate, average share of enemy HP removed). stats/skills from
/// entrance_sim.account (the gear model stays in Python), `mult` scales ATK/DEF/HP, `mon_one` = monsters cast one skill a turn.
pub fn entrance_fight(gm: &Game, stats: &Stats, skills: &[Skill], level: f64, waves: &[Vec<(Stats, Vec<Skill>, f64)>], rounds: f64, n: usize, mult: f64, mon_one: bool) -> (f64, f64) {
    entrance_fight_rules(&gm.r, stats, skills, level, waves, rounds, n, mult, mon_one)
}

/// The same fight with the rules passed in (the planner has no `Game`).
pub fn entrance_fight_rules(rules: &Rules, stats: &Stats, skills: &[Skill], level: f64, waves: &[Vec<(Stats, Vec<Skill>, f64)>], rounds: f64, n: usize, mult: f64, mon_one: bool) -> (f64, f64) {
    let mut stats = stats.clone();
    if mult != 1.0 { for p in ["Attack", "Defence", "MaxHp"] { if let Some(v) = stats.get_mut(p) { *v *= mult; } } }
    let mut r = rules.clone(); r.mon_one_skill = mon_one;
    let total = py_sum(&waves.iter().flat_map(|w| w.iter().map(|m| *m.0.get("MaxHp").unwrap())).collect::<Vec<_>>());
    let (mut wins, mut share) = (0.0, 0.0);
    for i in 0..n {
        let mut rng = PyRandom::seeded(1000 + i as u32);
        let mut me = Unit::new(&r, stats.clone(), skills.to_vec(), level, 0, true, Procs::default(), 1.0);
        let (mut left, mut dealt, mut cleared) = (rounds, 0.0f64, true);
        let mut round = 0.0;
        for wave in waves {
            let mut all = vec![me];
            for (st, sk, lv) in wave { all.push(Unit::new(&r, st.clone(), sk.clone(), *lv, 1, false, Procs::default(), 1.0)); }
            let (mt, mi) = (all[0].t, all[0].interval);
            // ASSUMED: a new wave joins the average at the current round
            for u in all[1..].iter_mut() { u.t = mt - mi + u.interval; u.acted = round; }
            let before = all[0].t;
            run_from(&r, &mut all, false, Some(&mut rng), if recorded() { left } else { rounds }, &[], &mut round);
            left -= ((all[0].t - before) / all[0].interval).round_ties_even();
            let rem: Vec<f64> = all[1..].iter().map(|u| u.max - u.hp.max(0.0)).collect();
            dealt += py_sum(&rem);
            let dead_end = all[0].hp <= 0.0 || all[1..].iter().any(|u| u.hp > 0.0);
            me = all.remove(0);
            if dead_end { cleared = false; break; }
        }
        if cleared { wins += 1.0; }
        share += dealt / total;
    }
    (wins / n as f64, share / n as f64)
}
