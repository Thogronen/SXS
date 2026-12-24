// The fight round measured in game (notes/facts.md RT003, RT005): 30 rounds against one monster.
use sxs_sim::battle::*;
use sxs_sim::json;

fn turns(player_speed: f64, rounds: f64) -> (f64, f64) {
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/../../engine/data/rules.json");
    let r = Rules::from_json(&json::parse(&std::fs::read_to_string(path).unwrap()));
    let unit = |speed: f64, side: i64| {
        let mut s = Stats::default();
        for (k, v) in [("Speed", speed), ("MaxHp", 1e12), ("Attack", 1.0), ("Defence", 1.0)] { s.insert(k.to_string(), v); }
        Unit::new(&r, s, vec![], 70.0, side, side == 0, Procs::default(), 1.0)
    };
    // the monster's turns were 1,058 to 1,269 apart in game, about 1,110 on average
    let mut all = vec![unit(player_speed, 0), unit((100000.0f64 / 1110.0).powi(2), 1)];
    run(&r, &mut all, false, None, rounds, &[0, 1]);
    (all[0].acted, all[1].acted)
}

#[test]
fn speed_18200_takes_36_turns_to_the_monsters_24() { assert_eq!(turns(18242.0, 30.0), (36.0, 24.0)); }

#[test]
fn speed_15100_takes_35_turns_to_the_monsters_25() { assert_eq!(turns(15100.0, 30.0), (35.0, 25.0)); }
