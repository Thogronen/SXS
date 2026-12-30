//! Gear Refinement (TbEquipPurifyCostInfo): the four extra lines of a Mythic or better piece are rolled again, up to three
//! of them locked, each roll paid in Divinecraft Stones, and the old lines may be kept. `curve` is what the lines are
//! worth after a number of stones spent with the best choice of locks at every step.
//! Odds (C: EquipPurifyPercentRuleContent): every line type of the slot equally likely, the value between the two ends of
//! TbEquipRankInfo.RankOtherPropRange. A: the value is spread evenly over that range.
use std::collections::HashMap;
use std::rc::Rc;

const LINES: usize = 4;
/// Line values are sorted into this many equally likely classes.
const CLASSES: usize = 8;
/// Points of the value range each line type is sampled at.
const ROLLS: usize = 8;
/// Longest curve, in rolls with nothing locked, for one piece.
pub const MOST: usize = 200;

/// The lines of one piece as classes, best first.
type Set = [u8; LINES];

fn sorted(mut s: Set) -> Set { s.sort_unstable_by(|a, b| b.cmp(a)); s }

/// Every set of `n` lines with its chance, when each line's class is equally likely.
fn draws(n: usize) -> Vec<(Vec<u8>, f64)> {
    let mut all: HashMap<Vec<u8>, f64> = HashMap::from([(vec![], 1.0)]);
    for _ in 0..n {
        let mut next = HashMap::new();
        for (set, p) in &all {
            for c in 0..CLASSES as u8 {
                let mut s = set.clone();
                s.push(c);
                s.sort_unstable();
                *next.entry(s).or_insert(0.0) += p / CLASSES as f64;
            }
        }
        all = next;
    }
    let mut out: Vec<_> = all.into_iter().collect();
    out.sort_by(|a, b| a.0.cmp(&b.0));
    out
}

/// Worth of the lines of a piece after `k` units of stones, against a piece as it drops (1.0 at k = 0).
/// `weights`: Power of one average line of each type; `lo`, `hi`: the roll range; `costs`: stones by number of locked
/// lines; one unit = `costs[0]` stones.
pub fn curve(weights: &[f64], lo: f64, hi: f64, costs: &[f64]) -> Vec<f64> {
    if weights.is_empty() || costs.is_empty() || costs[0] <= 0.0 { return vec![1.0]; }
    // the classes: every type at evenly spaced rolls, sorted, cut into equal parts
    let mut atoms: Vec<f64> = weights.iter()
        .flat_map(|w| (0..ROLLS).map(move |i| w * (lo + (hi - lo) * (i as f64 + 0.5) / ROLLS as f64)))
        .collect();
    atoms.sort_by(f64::total_cmp);
    // atom j covers [j, j+1) of the line-up; a class takes its share of each atom it overlaps
    let width = atoms.len() as f64 / CLASSES as f64;
    let value: Vec<f64> = (0..CLASSES).map(|c| {
        let (a, b) = (c as f64 * width, (c as f64 + 1.0) * width);
        atoms.iter().enumerate().map(|(j, v)| v * (b.min(j as f64 + 1.0) - a.max(j as f64)).max(0.0)).sum::<f64>() / width
    }).collect();

    let sets: Vec<(Set, f64)> = draws(LINES).into_iter().map(|(s, p)| (sorted([s[0], s[1], s[2], s[3]]), p)).collect();
    let at: HashMap<Set, usize> = sets.iter().enumerate().map(|(i, s)| (s.0, i)).collect();
    // by lines locked: for every set, what it can turn into and how likely
    let moves: Vec<(usize, Vec<Vec<(usize, f64)>>)> = (0..costs.len().min(LINES)).filter_map(|locked| {
        let units = (costs[locked] / costs[0]).round() as usize;
        if units == 0 || units > MOST { return None; }
        let rolled = draws(LINES - locked);
        let to = sets.iter().map(|(set, _)| rolled.iter().map(|(new, p)| {
            let mut s = [0u8; LINES];
            s[..locked].copy_from_slice(&set[..locked]);
            s[locked..].copy_from_slice(new);
            (at[&sorted(s)], *p)
        }).collect()).collect();
        Some((units, to))
    }).collect();

    let now: Vec<f64> = sets.iter().map(|(s, _)| s.iter().map(|c| value[*c as usize]).sum()).collect();
    let start: f64 = sets.iter().zip(&now).map(|((_, p), v)| p * v).sum();
    if start <= 0.0 { return vec![1.0]; }
    let mut table: Vec<Vec<f64>> = vec![now];
    for k in 1..=MOST {
        let row: Vec<f64> = (0..sets.len()).map(|s| {
            let mut best = table[k - 1][s];
            for (units, to) in &moves {
                if *units > k { continue; }
                let after = &table[k - units];
                let keep = after[s];
                let v: f64 = to[s].iter().map(|(n, p)| p * after[*n].max(keep)).sum();
                if v > best { best = v; }
            }
            best
        }).collect();
        table.push(row);
    }
    table.iter().map(|row| sets.iter().zip(row).map(|((_, p), v)| p * v).sum::<f64>() / start).collect()
}

/// `curve`, worked out once for each set of line worths (to two places, against their mean).
pub fn cached(weights: &[f64], lo: f64, hi: f64, costs: &[f64]) -> Rc<Vec<f64>> {
    thread_local!(static SEEN: std::cell::RefCell<HashMap<(Vec<i64>, i64, i64), Rc<Vec<f64>>>> = Default::default());
    crate::meter::register("refine curves", || SEEN.with(|c| drop(c.take())));
    let mean = weights.iter().sum::<f64>() / weights.len().max(1) as f64;
    let mut key: Vec<i64> = weights.iter().map(|w| if mean > 0.0 { (100.0 * w / mean).round() as i64 } else { 0 }).collect();
    key.sort_unstable();
    let full = (key.clone(), (lo * 1000.0) as i64, (hi * 1000.0) as i64);
    if let Some(c) = SEEN.with(|s| s.borrow().get(&full).cloned()) { return c; }
    let made = Rc::new(curve(&key.iter().map(|k| *k as f64 / 100.0).collect::<Vec<_>>(), lo, hi, costs));
    SEEN.with(|s| { let mut s = s.borrow_mut(); if s.len() >= 6_000 { s.clear(); } s.insert(full, made.clone()); });
    made
}

/// The curve at a fractional number of units; flat past its end.
pub fn at(curve: &[f64], units: f64) -> f64 {
    let top = curve.len() - 1;
    let x = units.clamp(0.0, top as f64);
    let i = (x.floor() as usize).min(top);
    curve[i] + (curve[(i + 1).min(top)] - curve[i]) * (x - i as f64)
}

#[cfg(test)]
mod tests {
    use super::*;

    const COSTS: [f64; 4] = [100.0, 300.0, 1200.0, 3200.0];

    #[test]
    fn stones_never_make_a_piece_worse() {
        let c = curve(&[1.0, 2.0, 3.0, 4.0, 5.0], 0.8, 1.25, &COSTS);
        assert!((c[0] - 1.0).abs() < 1e-9);
        assert!(c.windows(2).all(|w| w[1] >= w[0] - 1e-12), "not rising");
        assert!(c[1] > 1.0 && c[20] > c[1]);
        // four of the best line at the top roll is the most there can be: against the average piece that is 5 x 1.25 / 3
        assert!(c[MOST] < 5.0 * 1.25 / (3.0 * 1.025));
    }

    #[test]
    fn one_roll_keeps_the_better_set() {
        // two line types worth 0 and 1, no spread: a piece holds 2 useful lines on average and keeps the better of two
        let c = curve(&[0.0, 1.0], 1.0, 1.0, &[100.0]);
        let p = [1.0, 4.0, 6.0, 4.0, 1.0].map(|n| n / 16.0);
        let better: f64 = (0..5).flat_map(|a| (0..5).map(move |b| p[a] * p[b] * a.max(b) as f64)).sum();
        assert!((c[1] - better / 2.0).abs() < 1e-9, "{} against {}", c[1], better / 2.0);
    }

    #[test]
    fn lines_of_one_worth_gain_only_from_the_roll() {
        let c = curve(&[1.0; 20], 1.0, 1.0, &COSTS);
        assert!((c[MOST] - 1.0).abs() < 1e-9);
        assert!(curve(&[1.0; 20], 0.8, 1.25, &COSTS)[10] > 1.0);
    }

    #[test]
    fn between_two_units_and_past_the_end() {
        assert_eq!(at(&[1.0, 2.0, 4.0], 1.5), 3.0);
        assert_eq!(at(&[1.0, 2.0, 4.0], 9.0), 4.0);
    }
}
