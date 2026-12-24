//! The arena side of the link, one test per behaviour, on made-up monsters (no recorded data).
use super::*;

pub(crate) fn skill(id: i32, cd: i32, own: bool, hits: &str) -> String {
    format!(r#"{{"ec":{id},"id":{id},"name":"s{id}","cd":{cd},"limit":-1,"el":101,"form":0,"switch":false,"heal":0,"range":[[0,1],[0,-1],[1,0],[-1,0]],"self":{own},"pos":false,"move":false,"prio":[],"hits":[{hits}]}}"#)
}
pub(crate) fn area(f: f64, statuses: &str) -> String { format!(r#"{{"kind":"area","src":false,"cells":[[0,0]],"f":{f},"statuses":[{statuses}]}}"#) }
pub(crate) fn status(id: i32, rounds: i32, mods: &str) -> String { format!(r#"{{"id":{id},"rounds":{rounds},"stacks":1,"pct":1.0,"to_self":false,"mods":{{{mods}}}}}"#) }
pub(crate) fn monster(id: i32, mv: i32, skills: &[String], passives: &str) -> String {
    format!(r#""{id}":{{"name":"m{id}","body":[[0,0]],"stats":{{"MaxHp":1000,"Attack":100,"Defence":100,"Speed":100,"MoveDist":{mv},"BaseElementAdd":1,"BaseElementReduce":1}},"skills":[{}],"passives":[{passives}]}}"#, skills.join(","))
}
pub(crate) fn data(monsters: &[String]) -> Data {
    use std::sync::atomic::{AtomicU32, Ordering};
    static N: AtomicU32 = AtomicU32::new(0);
    let path = std::env::temp_dir().join(format!("sxs_guest_{}_{}.json", std::process::id(), N.fetch_add(1, Ordering::Relaxed)));
    std::fs::write(&path, format!(r#"{{"ground":[],"groups":{{}},"buffs":{{}},"prio":{{}},"unmodelled":{{}},"monsters":{{{}}}}}"#, monsters.join(","))).unwrap();
    let d = Data::load(path.to_str().unwrap());
    let _ = std::fs::remove_file(path);
    d
}
fn arena(monsters: &[String]) -> (Data, Rules) {
    let mut d = data(monsters);
    let mut ground = vec![false; GN];
    for x in 0..15 { for y in 0..15 { ground[idx(x, y)] = true; } }
    d.host(ground, vec![(0, 0)]);
    let r = Rules::new(&d, &[], false);
    (d, r)
}
fn hits(ev: &[Event]) -> Vec<&Landed> { ev.iter().filter_map(|e| if let Event::Hit(h) = e { Some(h) } else { None }).collect() }
fn casts(ev: &[Event]) -> usize { ev.iter().filter(|e| matches!(e, Event::Cast { .. })).count() }

#[test]
fn one_cast_event_per_skill_however_many_hits_it_has() {
    let two = format!("{},{}", area(0.5, ""), area(0.5, ""));
    let (d, r) = arena(&[monster(1, 3, &[skill(10, 0, false, &two)], "")]);
    let mut g = Guest::new(&d, &r, 1, (5, 5), &[(1, 5, 8, 1)]);
    let ev = g.turn(0, 3, 1);
    assert_eq!(hits(&ev).len(), 2);
    assert_eq!(casts(&ev), 1);
}

#[test]
fn a_skill_that_reaches_nobody_still_reports_its_cast() {
    let (d, r) = arena(&[monster(1, 0, &[skill(10, 0, true, &area(0.0, &status(7, 2, r#""AttackScale":0.4"#)))], "")]);
    let mut g = Guest::new(&d, &r, 1, (5, 5), &[(1, 5, 12, 1)]);
    let ev = g.turn(0, 0, 1);
    assert_eq!((hits(&ev).len(), casts(&ev)), (0, 1));
    assert_eq!(g.state(0).mods, vec![("AttackScale".to_string(), 0.4)]);
}

#[test]
fn the_move_is_reported_before_the_hit_it_leads_to() {
    let (d, r) = arena(&[monster(1, 5, &[skill(10, 0, false, &area(0.5, ""))], "")]);
    let mut g = Guest::new(&d, &r, 1, (5, 5), &[(1, 5, 10, 1)]);
    let ev = g.turn(0, 5, 1);
    let at = ev.iter().position(|e| matches!(e, Event::At { .. })).expect("moved");
    let hit = ev.iter().position(|e| matches!(e, Event::Hit(_))).expect("hit");
    assert!(at < hit, "{ev:?}");
}

#[test]
fn dealing_damage_sets_off_its_passive() {
    let extra = skill(20, 0, false, &area(0.25, ""));
    let passive = format!(r#"{{"on":"dealt","chance":1.0,"skill":{extra}}}"#);
    let (d, r) = arena(&[monster(1, 3, &[skill(10, 0, false, &area(0.5, ""))], &passive)]);
    let mut g = Guest::new(&d, &r, 1, (5, 5), &[(1, 5, 8, 1)]);
    let ev = g.turn(0, 3, 1);
    let f: Vec<f64> = hits(&ev).iter().map(|h| h.f).collect();
    assert_eq!(f, vec![0.5, 0.25]);
}

#[test]
fn being_hit_sets_off_its_passive() {
    let back = skill(20, 0, false, &area(0.25, ""));
    let passive = format!(r#"{{"on":"taken","chance":1.0,"skill":{back}}}"#);
    let (d, r) = arena(&[monster(1, 0, &[], &passive)]);
    let mut g = Guest::new(&d, &r, 1, (5, 5), &[(1, 5, 6, 1)]);
    let ev = g.struck(0, 0.9, 0.0, 2);
    assert_eq!(hits(&ev).len(), 2);
}

#[test]
fn lost_health_sets_off_its_passive() {
    let st = status(8, -1, r#""AttackScale":0.5"#);
    let passive = format!(r#"{{"on":"below","pct":0.5,"status":[{st}]}}"#);
    let (d, r) = arena(&[monster(1, 0, &[], &passive)]);
    let mut g = Guest::new(&d, &r, 1, (5, 5), &[(1, 5, 9, 1)]);
    g.struck(0, 0.8, 0.0, 1);
    assert!(g.state(0).mods.is_empty());
    g.struck(0, 0.3, 0.0, 1);
    assert_eq!(g.state(0).mods, vec![("AttackScale".to_string(), 0.5)]);
}

#[test]
fn falling_is_taken_over() {
    let (d, r) = arena(&[monster(1, 0, &[], "")]);
    let mut g = Guest::new(&d, &r, 1, (5, 5), &[(1, 5, 9, 1)]);
    g.struck(0, 0.0, 0.0, 1);
    assert!(!g.state(0).alive);
}

#[test]
fn a_lost_turn_still_runs_timers_and_cool_downs() {
    let buff = skill(10, 3, true, &area(0.0, &status(7, 2, r#""AttackScale":0.4"#)));
    let (d, r) = arena(&[monster(1, 0, &[buff], "")]);
    let mut g = Guest::new(&d, &r, 1, (5, 5), &[(1, 5, 12, 1)]);
    // cool-down 3: first ready on its 4th turn, lost turns included
    for _ in 0..3 { g.skip(0); }
    assert_eq!(casts(&g.turn(0, 0, 4)), 1);
    g.skip(0);
    g.skip(0);
    assert!(g.state(0).mods.is_empty(), "a 2 round status ran out over lost turns");
}

#[test]
fn ground_items_act_when_the_player_starts_its_turn_on_them() {
    let burn = skill(20, 0, false, &area(0.3, ""));
    let trap = format!(r#"{{"kind":"trap","src":false,"cells":[],"f":0,"statuses":[],"spots":[[0,0]],"rounds":5,"skills":[{burn}]}}"#);
    let (d, r) = arena(&[monster(1, 4, &[skill(10, 9, false, &trap)], "")]);
    let mut g = Guest::new(&d, &r, 1, (5, 5), &[(1, 5, 8, 1)]);
    for _ in 0..9 { g.skip(0); }
    let laid = g.turn(0, 4, 1);
    assert_eq!(hits(&laid).len(), 1, "it lands on the player at once");
    assert_eq!(hits(&g.host_turn()).len(), 1, "and again at the start of the player's turn");
    assert!(hits(&g.host_moved((8, 8))).is_empty());
    assert_eq!(hits(&g.host_moved((5, 5))).len(), 1, "and on walking back onto it");
}

#[test]
fn summoned_monsters_are_announced_and_take_turns() {
    let summon = format!(r#"{{"kind":"summon","src":true,"cells":[],"f":0,"statuses":[],"spots":[[1,0]],"mid":2,"rounds":5}}"#);
    let (d, r) = arena(&[
        monster(1, 0, &[skill(10, 0, true, &summon)], ""),
        monster(2, 4, &[skill(30, 0, false, &area(0.5, ""))], ""),
    ]);
    let mut g = Guest::new(&d, &r, 1, (5, 5), &[(1, 5, 8, 1)]);
    let ev = g.turn(0, 0, 1);
    assert!(ev.iter().any(|e| matches!(e, Event::Spawn { k: 1, mid: 2, .. })), "{ev:?}");
    assert!(g.state(1).alive);
    assert_eq!(hits(&g.turn(1, 4, 1)).len(), 1);
}

#[test]
fn an_earlier_round_number_does_not_run_the_new_round_again() {
    let burn = skill(20, 0, false, &area(0.3, ""));
    let trap = format!(r#"{{"kind":"trap","src":false,"cells":[],"f":0,"statuses":[],"spots":[[0,0]],"rounds":2,"skills":[{burn}]}}"#);
    let (d, r) = arena(&[monster(1, 4, &[skill(10, 9, false, &trap)], "")]);
    let mut g = Guest::new(&d, &r, 1, (5, 5), &[(1, 5, 8, 1)]);
    for _ in 0..9 { g.skip(0); }
    g.turn(0, 4, 2);                                     // laid in round 2, lasts 2 rounds
    g.turn(0, 0, 3);
    assert_eq!(hits(&g.host_turn()).len(), 1);
    g.turn(0, 0, 1);
    g.turn(0, 0, 4);
    assert!(hits(&g.host_turn()).is_empty(), "gone in round 4");
}

/// Every monster variant exported from the tables loads and plays turns: move, use skills, be hit and fall.
/// Needs sim_port/data/royale_pve (python sim_port/export_royale_pve.py). Run with `-- --ignored`.
#[test]
#[ignore]
fn every_exported_monster_plays() {
    let dir = concat!(env!("CARGO_MANIFEST_DIR"), "/../data/royale_pve");
    let (mut played, mut with_hits, mut silent, mut broken) = (0, 0, vec![], vec![]);
    let mut files: Vec<_> = std::fs::read_dir(dir).expect("run the export first").map(|e| e.unwrap().path())
        .filter(|p| p.file_name().unwrap().to_str().unwrap().starts_with('g') && p.extension().map_or(false, |x| x == "json")).collect();
    files.sort();
    for path in files {
        let mut d = Data::load(path.to_str().unwrap());
        let mut ground = vec![false; GN];
        for x in -5..25 { for y in -5..25 { ground[idx(x, y)] = true; } }
        d.host(ground, vec![(0, 0)]);
        let r = Rules::new(&d, &[], false);
        let mut ids: Vec<i32> = d.monsters.keys().copied().filter(|&i| i != HOST).collect();
        ids.sort();
        for id in ids {
            let name = format!("{}:{}", id, path.file_stem().unwrap().to_str().unwrap());
            let run = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                let mut g = Guest::new(&d, &r, 3, (10, 8), &[(id, 10, 14, 1)]);
                let mut n = 0;
                let mut units = 1;
                for round in 1..=12 {
                    let mut ev = g.host_turn();
                    let mut k = 0;
                    while k < units {
                        let e = g.turn(k, d.monsters[&id].mv, round);
                        units += e.iter().filter(|x| matches!(x, Event::Spawn { .. })).count();
                        ev.extend(e);
                        k += 1;
                    }
                    let share = 1.0 - round as f64 / 12.0;
                    ev.extend(g.struck(0, share, 0.0, 1));
                    n += hits(&ev).len();
                }
                n
            }));
            played += 1;
            match run { Ok(n) if n > 0 => with_hits += 1, Ok(_) => silent.push(name), Err(_) => broken.push(name) }
        }
    }
    println!("played {played}, reached the player {with_hits}, never reached {} {:?}", silent.len(), &silent[..silent.len().min(8)]);
    assert!(broken.is_empty(), "{} crashed: {:?}", broken.len(), &broken[..broken.len().min(12)]);
}

#[test]
fn a_summon_onto_random_squares_appears_with_nobody_standing_there() {
    let call = r#"{"kind":"random","src":true,"cells":[[0,1],[1,0],[-1,0]],"f":0,"statuses":[],"subs":[{"kind":"summon","src":false,"cells":[],"f":0,"statuses":[],"spots":[[0,0]],"mid":2,"rounds":5},{"kind":"summon","src":false,"cells":[],"f":0,"statuses":[],"spots":[[0,0]],"mid":2,"rounds":5}]}"#;
    let (d, r) = arena(&[monster(1, 0, &[skill(10, 0, true, call)], ""), monster(2, 3, &[], "")]);
    let mut g = Guest::new(&d, &r, 1, (2, 2), &[(1, 8, 8, 1)]);
    let ev = g.turn(0, 0, 1);
    assert_eq!(ev.iter().filter(|e| matches!(e, Event::Spawn { mid: 2, .. })).count(), 2, "{ev:?}");
    let (a, b) = (g.state(1), g.state(2));
    assert!(a.alive && b.alive && a.pos != b.pos);
}

#[test]
fn a_summon_onto_a_taken_square_goes_next_to_it() {
    let call = r#"{"kind":"summon","src":true,"cells":[],"f":0,"statuses":[],"spots":[[0,-1]],"mid":2,"rounds":5}"#;
    let (d, r) = arena(&[monster(1, 0, &[skill(10, 0, true, call)], ""), monster(2, 3, &[], "")]);
    // facing up, the listed square is one below: the player stands on it
    let mut g = Guest::new(&d, &r, 1, (8, 7), &[(1, 8, 8, 0)]);
    g.turn(0, 0, 1);
    let p = g.state(1).pos;
    assert!(g.state(1).alive && p != (8, 7) && (p.0 - 8).abs() + (p.1 - 7).abs() == 1, "{p:?}");
}
