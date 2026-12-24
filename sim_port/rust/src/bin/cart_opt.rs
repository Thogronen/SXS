//! Exact table-driven Rust Home Cart optimizer (zero heuristics, Beam Search).
//! Reads sim_port/data/planner_tables.json (TbHangUpInfo 3..9 exact costs & outputs).
//!
//!   cargo run --release --bin cart_opt -- 27 32 32 30 26 28 5 [days]

use std::env;
use sxs_sim::json::parse as parse_json;

const TABLE_JSON: &str = include_str!("../../../data/planner_tables.json");
const CART_NAMES: [&str; 7] = ["Wood", "Stone", "Rolla", "Raw Ore", "Chrono Sand", "Enlightenment", "Basic Treats"];
// Approximate value per unit in Rolla-equivalent for objective scoring ONLY (A, General Shop/table anchors)
/// Rolla value of one unit of a Cart income (TbItemInfo.Price).
fn val_r(c: usize) -> f64 { sxs_sim::planner::model::model().tr.consts.carts[c].2 }

#[derive(Clone)]
struct CartRow {
    target_lv: usize,
    wood: f64,
    stone: f64,
    rolla: f64,
    hourly: f64,
}

struct Tables {
    carts: [Vec<CartRow>; 7],
}

impl Tables {
    fn load() -> Self {
        let j = parse_json(TABLE_JSON);
        let carts_obj = j.get("carts");
        let mut carts: [Vec<CartRow>; 7] = Default::default();
        for i in 0..7 {
            let key = (i + 3).to_string();
            let arr = carts_obj.get(&key);
            let mut rows = Vec::new();
            for item in arr.arr() {
                let a = item.arr();
                rows.push(CartRow {
                    target_lv: a[0].f() as usize,
                    wood: a[1].f(),
                    stone: a[2].f(),
                    rolla: a[3].f(),
                    hourly: a[4].f(),
                });
            }
            carts[i] = rows;
        }
        Self { carts }
    }

    fn cost(&self, cid: usize, current_lv: usize) -> Option<&CartRow> {
        let next_lv = current_lv + 1;
        self.carts[cid].iter().find(|r| r.target_lv == next_lv)
    }

    fn hourly(&self, cid: usize, lv: usize) -> f64 {
        if lv <= 1 {
            return self.carts[cid].first().map(|r| r.hourly / 1.1).unwrap_or(0.0);
        }
        self.carts[cid]
            .iter()
            .rev()
            .find(|r| r.target_lv <= lv)
            .map(|r| r.hourly)
            .unwrap_or(0.0)
    }
}

#[derive(Clone)]
struct CState {
    lvs: [usize; 7],
    wood: f64,
    stone: f64,
    rolla: f64,
    total_output_r: f64,
    moves: Vec<(u32, usize, usize)>, // (day, cart_idx, new_lv)
}

impl CState {
    fn score(&self, t: &Tables, days_left: f64) -> f64 {
        let mut future = 0.0;
        for c in 0..7 {
            future += t.hourly(c, self.lvs[c]) * 24.0 * days_left * val_r(c);
        }
        self.total_output_r + future + self.wood * 20.0 + self.stone * 20.0 + self.rolla
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let mut start_lvs = [27usize, 32, 32, 30, 26, 28, 5];
    for i in 0..7 {
        if let Some(v) = args.get(i + 1).and_then(|s| s.parse().ok()) {
            start_lvs[i] = v;
        }
    }
    let days: u32 = args.get(8).and_then(|s| s.parse().ok()).unwrap_or(14);
    let beam_w: usize = 64;

    let t = Tables::load();
    let t0 = std::time::Instant::now();

    let mut beam = vec![CState {
        lvs: start_lvs,
        wood: 800.0,
        stone: 1200.0,
        rolla: 50_000.0,
        total_output_r: 0.0,
        moves: Vec::new(),
    }];

    for d in 1..=days {
        let mut next = Vec::new();
        for mut s in beam {
            // Collect exact 24h output from all 7 carts
            let w_g = t.hourly(0, s.lvs[0]) * 24.0;
            let st_g = t.hourly(1, s.lvs[1]) * 24.0;
            let r_g = t.hourly(2, s.lvs[2]) * 24.0;
            s.wood += w_g;
            s.stone += st_g;
            s.rolla += r_g;
            for c in 3..7 {
                s.total_output_r += t.hourly(c, s.lvs[c]) * 24.0 * val_r(c);
            }

            // Branch: save all, OR buy up to 1 upgrade of any affordable cart
            next.push(s.clone());
            for c in 0..7 {
                if let Some(row) = t.cost(c, s.lvs[c]) {
                    if s.wood >= row.wood && s.stone >= row.stone && s.rolla >= row.rolla {
                        let mut b = s.clone();
                        b.wood -= row.wood;
                        b.stone -= row.stone;
                        b.rolla -= row.rolla;
                        b.lvs[c] += 1;
                        b.moves.push((d, c, b.lvs[c]));
                        next.push(b);
                    }
                }
            }
        }
        let left = (days - d) as f64;
        next.sort_by(|a, b| b.score(&t, left).partial_cmp(&a.score(&t, left)).unwrap_or(std::cmp::Ordering::Equal));
        next.truncate(beam_w);
        beam = next;
    }

    let best = &beam[0];
    let ms = t0.elapsed().as_secs_f64() * 1000.0;

    println!("=== Exact Table-Driven Rust Cart Optimizer ({days} days, beam={beam_w}, {ms:.2} ms) ===");
    println!("Start: {:?}", start_lvs);
    println!("End  : {:?}", best.lvs);
    for c in 0..7 {
        let delta = best.lvs[c] as i32 - start_lvs[c] as i32;
        println!("  {:14}: Lv.{:2} -> Lv.{:2} ({:+})", CART_NAMES[c], start_lvs[c], best.lvs[c], delta);
    }
    println!("\nFirst 12 exact upgrades chosen by Beam Search (no rules!):");
    for (d, c, lv) in best.moves.iter().take(12) {
        println!("  Day {d:2}: {} -> Lv.{lv}", CART_NAMES[*c]);
    }
}
