//! Gear piece scaling, enhancement ("+"), Resonance, and upgrade cost model (from `gear_curves.json`).
use crate::battle::Stats;
use crate::json::{parse, Json};
use std::sync::OnceLock;

static GEAR_DATA: OnceLock<Json> = OnceLock::new();

fn data() -> &'static Json {
    GEAR_DATA.get_or_init(|| parse(include_str!("../../data/gear_curves.json")))
}

/// Compute a single gear piece's main or secondary stat:
/// `floor( curve[curve_id][item_level][prop] * (1 + curve1200[slot_plus][prop] / 10000) * (1 + quality_mult[quality] / 10000) )`
pub fn calc_piece_stat(curve_id: i64, item_level: i64, slot_plus: i64, quality: &str, prop: &str) -> f64 {
    let d = data();
    let base = d.get("curves").get(&curve_id.to_string()).get(&item_level.to_string()).get(prop).f();
    if base == 0.0 {
        return 0.0;
    }
    let u = if slot_plus > 0 {
        let row = d.get("curves").get("1200").get(&slot_plus.to_string());
        let v = row.get(prop).f();
        if v != 0.0 { v } else { row.get("Attack").f() }
    } else {
        0.0
    };
    let q = d.get("quality_mult").get(quality).f();
    (base * (1.0 + u / 10000.0) * (1.0 + q / 10000.0)).floor()
}

/// Compute cumulative Resonance bonuses (`BaseMaxHpPercent`, `BaseAttackPercent`, `BaseDefencePercent`, `BaseSpeedPercent`)
/// across all 240 levels of `TbEquipResonanceInfo`, where `slot_plus` holds the 5 slot "+" levels.
pub fn calc_resonance(slot_plus: &[i64; 5]) -> (i64, Stats) {
    let d = data();
    let mut active_lv = 0;
    let mut stats = Stats::new();
    for row in d.get("resonance").arr() {
        let lv = row.get("level").f() as i64;
        let ec = row.get("equip_count").f() as usize;
        let el = row.get("equip_level").f() as i64;
        let count = slot_plus.iter().filter(|&&p| p >= el).count();
        if count >= ec {
            active_lv = lv;
            let prop = row.get("prop").s().to_string();
            let val = row.get("value").f() / 10000.0;
            *stats.entry(prop).or_insert(0.0) += val;
        } else {
            break;
        }
    }
    (active_lv, stats)
}

/// Single-level enhancement cost `(raw_ore, refined_ore, rolla)` for upgrading a slot to `target_level`.
pub fn upgrade_cost(target_level: i64) -> (f64, f64, f64) {
    let row = data().get("upgrade_costs").get(&target_level.to_string());
    (row.get("41300").f(), row.get("41301").f(), row.get("1").f())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn matches_gear_scaling_verified_examples() {
        // Orange (+42%), item level 40, +43 (x2.74), Elite B weapon (curve 1004, Attack 447 base) -> 1739
        let atk = calc_piece_stat(1004, 40, 43, "Orange", "Attack");
        assert_eq!(atk, 1739.0);

        // Elite B secondary Attack at level 70, +0, White -> 322
        let sec = calc_piece_stat(1054, 70, 0, "White", "Attack");
        assert_eq!(sec, 322.0);
    }

    #[test]
    fn resonance_thresholds_match_table() {
        let (lv8, s8) = calc_resonance(&[40, 40, 40, 40, 40]);
        assert_eq!(lv8, 8);
        assert!((s8["BaseMaxHpPercent"] - 0.04).abs() < 1e-9);
        assert!((s8["BaseAttackPercent"] - 0.04).abs() < 1e-9);
        assert!((s8["BaseDefencePercent"] - 0.04).abs() < 1e-9);
        assert!((s8["BaseSpeedPercent"] - 0.04).abs() < 1e-9);

        let (lv10, _) = calc_resonance(&[50, 50, 50, 50, 50]);
        assert_eq!(lv10, 10);
    }

    #[test]
    fn upgrade_costs_match_table() {
        assert_eq!(upgrade_cost(1), (35.0, 0.0, 70.0));
        assert_eq!(upgrade_cost(5), (55.0, 10.0, 110.0));
        assert_eq!(upgrade_cost(43), (2380.0, 0.0, 4760.0));
    }
}
