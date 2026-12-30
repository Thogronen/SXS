//! Class levels from the prayers made. A skill shard pays badges to its skill's class (TbSkillRankInfo.Badge), badges buy
//! levels (TbProfessionLevelCostInfo), and the next class opens once its levels are there (TbProfessionBaseInfo) and its
//! tutor's area is reached. Same rules as walk.rs `pulls` and `level_classes`. A Covenite prayer pays the furthest class only.
use super::model::ClassStep;
use super::walk::BADGES_PER_PULL;

/// What is known of the classes at some number of pulls.
#[derive(Clone, Debug, PartialEq)]
pub struct Held { pub pulls: u32, pub lv: Vec<u32> }

/// Levels of each class of `line` after `pulls`. `open[i]`: pulls made when the tutor of class `i` came in reach.
/// `premium`: share of the pulls paid with Covenite (A: spread evenly over them).
pub fn levels(line: &[ClassStep], start: Option<&Held>, pulls: u32, premium: f64, open: &[Option<u32>]) -> Vec<u32> {
    let mut lv = start.map_or_else(|| vec![1], |s| s.lv.clone());
    if lv.is_empty() { lv.push(1); }
    lv.truncate(line.len());
    let mut badges = vec![0.0; line.len()];
    let mut done = start.map_or(0, |s| s.pulls);
    loop {
        let at = lv.len() - 1;
        for c in 0..=at {
            while let Some((_, cost)) = line[c].cost.iter().find(|x| x.0 == lv[c] + 1) {
                if badges[c] < *cost { break; }
                badges[c] -= cost;
                lv[c] += 1;
            }
        }
        if let Some(next) = line.get(at + 1) {
            if lv[at] >= next.gate.0 && lv.iter().sum::<u32>() >= next.gate.1 && open.get(at + 1).copied().flatten().is_some_and(|x| x <= done) {
                lv.push(1);
                continue;
            }
        }
        if done >= pulls { return lv; }
        let n = (pulls - done).min(10);
        done += n;
        let got = BADGES_PER_PULL * n as f64;
        let lower: f64 = line[..at].iter().map(|c| c.pool).sum();
        let own = premium + (1.0 - premium) * highest_share(line, at);
        for c in 0..at { badges[c] += got * (1.0 - own) * line[c].pool / lower; }
        badges[at] += got * own;
    }
}

/// Share of the badges that goes to the furthest class held.
pub fn highest_share(line: &[ClassStep], at: usize) -> f64 {
    if at == 0 { return 1.0; }
    let lower: f64 = line[..at].iter().map(|c| c.pool).sum();
    let own = line[at].pool / (lower + line[at].pool);
    1.0 - (1.0 - own) * 8.0 / 9.0 // T: every 8th lower-class drop guarantees one of the highest class (trigger assumed)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::planner::model::model;

    fn line() -> &'static [ClassStep] { &model().lines.iter().find(|l| l.0 == "Shushi").unwrap().1 }

    #[test]
    fn next_class_needs_its_levels_and_its_tutor() {
        let open = [None, Some(0), Some(0), Some(0)];
        assert_eq!(levels(line(), None, 5000, 0.0, &[]).len(), 1);
        let lv = levels(line(), None, 5000, 0.0, &open);
        assert_eq!(lv.len(), 4);
        for (i, c) in line().iter().enumerate().take(4).skip(1) { assert!(lv[i - 1] >= c.gate.0); }
        assert_eq!(levels(line(), None, 0, 0.0, &open), vec![1]);
    }

    #[test]
    fn a_late_tutor_leaves_the_new_class_low() {
        let all = [None, Some(0), Some(0), Some(0), Some(0)];
        let late = [None, Some(0), Some(0), Some(0), Some(6000)];
        let (a, b) = (levels(line(), None, 6000, 0.0, &all), levels(line(), None, 6000, 0.0, &late));
        assert_eq!((a.len(), b.len(), b[4]), (5, 5, 1));
        assert!(a[4] > b[4] && a[0] <= b[0]);
    }

    #[test]
    fn levels_never_cost_more_badges_than_the_prayers_paid() {
        let open = vec![Some(0); 9];
        let mut before = 0;
        for pulls in [10, 500, 1500, 6000, 20000] {
            let lv = levels(line(), None, pulls, 0.0, &open);
            let cost: f64 = lv.iter().zip(line()).map(|(l, c)| c.cost.iter().filter(|x| x.0 <= *l).map(|x| x.1).sum::<f64>()).sum();
            assert!(cost <= BADGES_PER_PULL * pulls as f64 + 1e-6);
            let total: u32 = lv.iter().sum();
            assert!(total >= before);
            before = total;
        }
    }

    #[test]
    fn a_known_account_goes_on_from_its_own_levels() {
        let s = Held { pulls: 900, lv: vec![29, 14] };
        assert_eq!(levels(line(), Some(&s), 900, 0.0, &[None, Some(0)]), vec![29, 14]);
        let more = levels(line(), Some(&s), 1200, 0.0, &[None, Some(0)]);
        assert!(more[0] >= 29 && more[1] > 14);
    }

    #[test]
    fn covenite_brings_the_next_class_sooner() {
        let open = vec![Some(0); 9];
        let first = |premium: f64| (0..2000).map(|n| n * 10).find(|&n| levels(line(), None, n, premium, &open).len() == 5).unwrap();
        assert!(first(0.25) < first(0.0));
        // the same badges in all, only to another class
        let badges = |premium: f64| -> f64 { levels(line(), None, 3000, premium, &open).iter().zip(line())
            .map(|(l, c)| c.cost.iter().filter(|x| x.0 <= *l).map(|x| x.1).sum::<f64>()).sum() };
        assert!(badges(1.0) <= BADGES_PER_PULL * 3000.0);
    }
}
