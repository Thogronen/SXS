//! The player engine's side of the link: a real dungeon stage (tables only) with made-up monster behaviour.
use super::*;
use crate::royale::guest_tests_support::*;

const ROOM: &str = "dungeon: stage 30205";

fn model(monsters: impl Fn(i32) -> String, extra: &[String]) -> Model {
    let dir = concat!(env!("CARGO_MANIFEST_DIR"), "/..");
    let rd = |p: &str| std::fs::read_to_string(format!("{dir}/{p}")).unwrap_or_else(|e| panic!("{p}: {e}"));
    let mut m = Model::build(&rd("data/sxs_sim_dungeon_1240.json"), &rd("rules/out_dungeon_1240/rules_surv.json"));
    let rooms = crate::json::parse(&rd("data/dungeon_rooms.json"));
    let spots: Vec<(i32, i32, i32)> = rooms.arr().iter().find(|r| r.get("stage").i() == 30205).unwrap().get("monsters").arr().iter().map(|x| { let v = x.arr(); (v[0].i(), v[1].i(), v[2].i()) }).collect();
    let mut ids: Vec<i32> = spots.iter().map(|s| s.0).collect();
    ids.sort();
    ids.dedup();
    let mut all: Vec<String> = ids.iter().map(|&i| monsters(i)).collect();
    all.extend_from_slice(extra);
    m.use_arena_monsters(ROOM, data(&all), &spots).unwrap();
    m
}
fn fight<'a>(m: &'a Model, sc: &mut Scratch) -> Fight<'a> {
    let mut f = Fight::new(m, sc, &[], &[], m.stage_ix[ROOM], 7);
    f.units[0].hp = 1e12;
    f.units[0].mx = 1e12;
    f
}
fn idle(id: i32) -> String { monster(id, 0, &[], "") }
fn self_skill(id: i32, st: String) -> String { skill(id, 0, true, &area(0.0, &st)) }

#[test]
fn monster_buffs_change_its_attack_and_its_defence_here() {
    let m = model(|id| monster(id, 0, &[self_skill(10, status(7, 3, r#""AttackScale":0.4,"DefenceScale":0.5"#))], ""), &[]);
    let mut sc = Scratch::new();
    let mut f = fight(&m, &mut sc);
    let (atk, def) = (f.in_tab_of(1).atk, f.tab_for(1).foe_def);
    f.guest_turn(1, 0);
    assert!((f.in_tab_of(1).atk / atk - 1.4).abs() < 1e-9);
    assert!((f.tab_for(1).foe_def / def - 1.5).abs() < 1e-9);
}

#[test]
fn a_counter_stance_is_set() {
    let dir = concat!(env!("CARGO_MANIFEST_DIR"), "/..");
    let rd = |p: &str| std::fs::read_to_string(format!("{dir}/{p}")).unwrap();
    let mut m = Model::build(&rd("data/sxs_sim_dungeon_1241.json"), &rd("rules/out_dungeon_1241/rules_surv.json"));
    assert!(m.mskills[&14462].stance.is_some());
    let room = "dungeon: stage 30207";
    let spots: Vec<(i32, i32, i32)> = {
        let rooms = crate::json::parse(&rd("data/dungeon_rooms.json"));
        rooms.arr().iter().find(|r| r.get("stage").i() == 30207).unwrap().get("monsters").arr().iter().map(|x| { let v = x.arr(); (v[0].i(), v[1].i(), v[2].i()) }).collect()
    };
    let mut ids: Vec<i32> = spots.iter().map(|s| s.0).collect();
    ids.sort();
    ids.dedup();
    let all: Vec<String> = ids.iter().map(|&i| monster(i, 0, &[self_skill(14462, status(9, 2, ""))], "")).collect();
    m.use_arena_monsters(room, data(&all), &spots).unwrap();
    let mut sc = Scratch::new();
    let mut f = Fight::new(&m, &mut sc, &[], &[], m.stage_ix[room], 7);
    assert!(f.units[1].stance.is_none());
    f.guest_turn(1, 0);
    assert!(f.units[1].stance.is_some());
}

#[test]
fn damage_done_here_reaches_the_monster_passives() {
    let back = skill(20, 0, false, &area(0.25, ""));
    let passive = format!(r#"{{"on":"taken","chance":1.0,"skill":{back}}}"#);
    let m = model(|id| monster(id, 0, &[], &passive), &[]);
    let mut sc = Scratch::new();
    let mut f = fight(&m, &mut sc);
    let before = f.taken;
    f.deal(1, 10.0);
    f.guest_flush();
    assert!(f.taken > before, "the answer to the hit lands on the player");
    let once = f.taken;
    f.guest_flush();
    assert_eq!(f.taken, once, "and only once");
}

#[test]
fn a_monster_shield_takes_the_damage_first() {
    let shield = r#"{"id":11,"rounds":3,"stacks":1,"pct":1.0,"to_self":false,"mods":{},"shield":0.5}"#.to_string();
    let m = model(|id| monster(id, 0, &[self_skill(10, shield.clone())], ""), &[]);
    let mut sc = Scratch::new();
    let mut f = fight(&m, &mut sc);
    f.guest_turn(1, 0);
    let (hp, sh) = (f.units[1].hp, f.units[1].gshield);
    assert!(sh > 0.0);
    f.deal(1, sh + 5.0);
    assert!((hp - f.units[1].hp - 5.0).abs() < 1e-6);
    f.guest_flush();
    f.guest_read(0);
    assert!(f.units[1].gshield.abs() < 1e-6, "used up stays used up");
}

#[test]
fn a_summoned_monster_joins_and_does_not_count_for_the_round() {
    let summon = r#"{"kind":"summon","src":true,"cells":[],"f":0,"statuses":[],"spots":[[1,0],[-1,0],[0,1],[0,-1]],"mid":2,"rounds":5}"#;
    let st = model(idle, &[]);
    let known = st.stages[st.stage_ix[ROOM]].units.len();
    let m = {
        let mut m = model(|id| monster(id, 0, &[skill(10, 0, true, summon)], ""), &[monster(2, 3, &[skill(30, 0, false, &area(0.5, ""))], "")]);
        let si = m.stage_ix[ROOM];
        m.guests.get_mut(&si).unwrap().summons.insert(2, 0);
        m
    };
    let mut sc = Scratch::new();
    let mut f = fight(&m, &mut sc);
    for u in &mut f.units { u.round = 3; }
    f.guest_turn(1, 0);
    assert!(f.units.len() > known + 1, "summons became units");
    let minion = f.units.len() - 1;
    assert!(f.units[minion].minion && f.guest_plays(minion) && f.units[minion].hp > 0.0);
    assert_eq!(f.fight_round(), 3);
}

#[test]
fn a_summon_with_no_stats_is_counted_not_crashed_on() {
    let summon = r#"{"kind":"summon","src":true,"cells":[],"f":0,"statuses":[],"spots":[[1,0]],"mid":2,"rounds":5}"#;
    let m = model(|id| monster(id, 0, &[skill(10, 0, true, summon)], ""), &[idle(2)]);
    let mut sc = Scratch::new();
    let mut f = fight(&m, &mut sc);
    let n = f.units.len();
    f.guest_turn(1, 0);
    f.guest_flush();
    f.guest_turn(1, 0);
    assert_eq!(f.units.len(), n);
    assert!(f.unsupported > 0);
}

#[test]
fn a_frozen_monster_keeps_its_timers_running() {
    let m = model(|id| monster(id, 0, &[skill(10, 9, true, &area(0.0, ""))], &format!(r#"{{"on":"start","status":[{}]}}"#, status(7, 2, r#""AttackScale":0.4"#))), &[]);
    let mut sc = Scratch::new();
    let mut f = fight(&m, &mut sc);
    f.guest_skip(1);
    assert!(f.units[1].buffs.iter().any(|s| s.b.id == 999_000));
    f.guest_skip(1);
    assert!(!f.units[1].buffs.iter().any(|s| s.b.id == 999_000));
}

#[test]
fn a_debuff_the_player_engine_has_no_data_for_still_reaches_the_player() {
    let reach = skill(10, 0, false, &area(0.5, &status(31, 2, r#""DefenceScale":-0.3"#))).replace("[[0,1],[0,-1],[1,0],[-1,0]]", "[[0,-2],[0,-3],[0,-4]]");
    let m = model(|id| monster(id, 3, &[reach.clone()], ""), &[]);
    let mut sc = Scratch::new();
    let mut f = fight(&m, &mut sc);
    let (x, y) = (f.units[1].x, f.units[1].y);
    f.units[0].x = x;
    f.units[0].y = y + f.units[1].body.iter().map(|c| c.1).min().unwrap() - 1;
    f.guest_turn(1, 3);
    assert!(f.units[0].buffs.iter().any(|s| s.b.mods.iter().any(|m| m.0 == "DefenceScale")));
}

#[test]
fn a_stage_not_asked_for_is_left_alone() {
    let m = model(idle, &[]);
    let other = m.stages.iter().position(|s| s.name != ROOM).unwrap();
    let mut sc = Scratch::new();
    let f = Fight::new(&m, &mut sc, &[], &[], other, 7);
    assert!(f.guest.is_none());
}

#[test]
fn a_monster_heal_shows_here() {
    let heal = skill(10, 0, true, &area(0.0, "")).replace("\"heal\":0", "\"heal\":0.5");
    let m = model(|id| monster(id, 0, &[heal.clone()], ""), &[]);
    let mut sc = Scratch::new();
    let mut f = fight(&m, &mut sc);
    let full = f.units[1].hp;
    f.deal(1, full * 0.6);
    let low = f.units[1].hp;
    f.guest_turn(1, 0);
    assert!(f.units[1].hp > low + full * 0.1 && f.units[1].hp <= full);
}

/// The real boss that calls help (Umibozu, stage 30210): its summons join with their own stats. Needs the
/// arena export (python sim_port/export_royale_pve.py). Run with `-- --ignored`.
#[test]
#[ignore]
fn real_summons_join() {
    let dir = concat!(env!("CARGO_MANIFEST_DIR"), "/..");
    let rd = |p: &str| std::fs::read_to_string(format!("{dir}/{p}")).unwrap();
    let room = "dungeon: stage 30210";
    let mut m = Model::build(&rd("data/sxs_sim_dungeon_1241.json"), &rd("rules/out_dungeon_1241/rules_surv.json"));
    let rooms = crate::json::parse(&rd("data/dungeon_rooms.json"));
    let spots: Vec<(i32, i32, i32)> = rooms.arr().iter().find(|r| r.get("stage").i() == 30210).unwrap().get("monsters").arr().iter().map(|x| { let v = x.arr(); (v[0].i(), v[1].i(), v[2].i()) }).collect();
    m.use_arena_monsters(room, crate::royale::Data::load(&format!("{dir}/data/royale_pve/g1.json")), &spots).unwrap();
    let mut sc = Scratch::new();
    let mut joined = 0;
    for seed in 0..20 {
        let mut f = Fight::new(&m, &mut sc, &[], &[], m.stage_ix[room], seed);
        f.units[0].hp = 1e12;
        f.units[0].mx = 1e12;
        let n = f.units.len();
        for _ in 0..8 { for i in 1..f.units.len() { if f.units[i].hp > 0.0 { let mv = f.units[i].mv; f.guest_turn(i, mv); f.units[i].round += 1; } } }
        assert_eq!(f.unsupported, 0);
        joined += (f.units.len() > n) as i32;
    }
    assert!(joined > 0, "no summon in 20 fights");
}

#[test]
fn a_dead_monster_leaves_the_board_and_overkill_is_not_counted() {
    let m = model(idle, &[]);
    let mut sc = Scratch::new();
    let mut f = fight(&m, &mut sc);
    let (hp, x, y, body) = (f.units[1].hp, f.units[1].x, f.units[1].y, f.units[1].body.clone());
    assert!(!f.body_free(&body, 0, x, y), "a living monster holds its square");
    f.deal(1, hp * 3.0);
    assert!((f.dealt - hp).abs() < 1e-6, "only the health it had: {} of {hp}", f.dealt);
    f.deal(1, 1000.0);
    assert!((f.dealt - hp).abs() < 1e-6, "nothing more from the body");
    assert!(corpse(&m, &f.units[1]) && f.body_free(&body, 0, x, y), "its square is free");
    for u in 1..f.units.len() { let left = f.units[u].hp; f.deal(u, left.max(0.0)); }
    assert!(f.cleared());
}
