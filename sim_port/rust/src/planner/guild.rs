//! The guild's shared economy from its tables: donations and gather stations fill the treasury, the treasury pays for
//! buildings and Library glyphs, and the glyphs raise every member's stats. It is not the player's own spending, so it
//! runs apart from the plan and only gives dates.
//!
//! Table values: rates a settle period, slots, costs, work, conditions, the hall's rank gate (planner_model `guild_map`).
//! Assumed: every member keeps a job all day; the cheapest open building or glyph is always next; no boosts, no paid
//! donations; the glyphs that only help the guild itself are left out.
use super::model::{model, GuildLevel, GuildMap, Model};
use crate::battle::Stats;
use std::collections::HashMap;
use std::sync::OnceLock;

const STEEL: i64 = 400;
const ENERGY: i64 = 401;
const MINE: i64 = 402;
const GATHER: [(&str, i64, &str); 3] = [("SteelStation", STEEL, "Steel"), ("EnergyStation", ENERGY, "Energy"), ("MineStation", MINE, "Mine")];

/// The guild at the end of one server day.
#[derive(Clone, Debug, PartialEq)]
pub struct GuildDay { pub hall: u32, pub shop: u32, pub library: u32, pub glyphs: u32 }

/// Glyph levels in the order they are studied (index into `glyphs`): by the Library level that opens them, then the
/// cheapest whose lower level and prerequisites are done.
fn order(g: &GuildMap) -> &'static [usize] {
    static O: OnceLock<Vec<usize>> = OnceLock::new();
    O.get_or_init(|| {
        let (mut out, mut held) = (vec![], HashMap::<i64, u32>::new());
        let mut left: Vec<usize> = (0..g.glyphs.len()).collect();
        while !left.is_empty() {
            let price = |i: usize| { let x = &g.glyphs[i]; (x.unlock, x.cost.values().sum::<f64>(), x.id) };
            let ready = left.iter().enumerate().filter(|(_, &i)| {
                let x = &g.glyphs[i];
                held.get(&x.id).copied().unwrap_or(0) + 1 == x.level && x.terms.iter().all(|t| held.contains_key(t))
            });
            let Some((at, _)) = ready.min_by(|a, b| price(*a.1).partial_cmp(&price(*b.1)).unwrap()) else { break };
            let i = left.remove(at);
            held.insert(g.glyphs[i].id, g.glyphs[i].level);
            out.push(i);
        }
        out
    })
}

/// Player stats after the first n glyph levels. The table's values are totals of a glyph, not steps.
pub fn glyph_stats(n: usize) -> &'static Stats {
    static P: OnceLock<Vec<Stats>> = OnceLock::new();
    let all = P.get_or_init(|| {
        let g = &model().guild_map;
        let (mut out, mut acc, mut held) = (vec![Stats::new()], Stats::new(), HashMap::<i64, Stats>::new());
        for &i in order(g) {
            let x = &g.glyphs[i];
            if let Some(was) = held.insert(x.id, x.props.clone()) { super::combat::add(&mut acc, &was, -1.0); }
            super::combat::add(&mut acc, &x.props, 1.0);
            out.push(acc.clone());
        }
        out
    });
    &all[n.min(all.len() - 1)]
}

/// The guild day by day up to `last`, with `members` active players (fewer while the hall holds fewer).
pub fn run(m: &Model, members: f64, last: u32) -> Vec<GuildDay> {
    let g = &m.guild_map;
    let row = |kind: &str, lv: u32| -> Option<&GuildLevel> { g.levels.get(&(kind.to_string(), lv)) };
    let prop = |kind: &str, lv: u32, p: &str| row(kind, lv).and_then(|r| r.props.get(p)).copied().unwrap_or(0.0);
    let mut kinds: Vec<&String> = g.levels.keys().map(|k| &k.0).collect();
    kinds.sort();
    kinds.dedup();
    let mut lv: HashMap<&str, u32> = kinds.iter().map(|k| (k.as_str(), g.built.contains(*k) as u32)).collect();
    let mut have: HashMap<i64, f64> = g.start.iter().copied().collect();
    let mut works: Vec<(&str, f64)> = vec![]; // building under way, work left
    let mut study: Option<f64> = None;
    let (mut done, mut out) = (0usize, vec![]);
    let glyphs = order(g);
    let steps = 24u32;
    let ticks = 86400.0 / g.period / steps as f64;
    for day in 1..=last {
        for step in 0..steps {
            let cap = prop("Hall", lv["Hall"], "MemberMaxCount");
            let here = members.min(cap);
            if step == 0 { for (i, n) in &g.donation { *have.entry(*i).or_insert(0.0) += n * here; } }
            // jobs with their own small crews first, everyone else gathers
            let mut idle = here;
            for w in &mut works {
                let crew = idle.min(g.build_crew);
                idle -= crew;
                w.1 -= ticks * (prop("Hall", lv["Hall"], "ConstructRateDefault") + crew * prop("Hall", lv["Hall"], "ConstructRateMember"));
            }
            works.retain(|w| { if w.1 <= 0.0 { *lv.get_mut(w.0).unwrap() += 1; } w.1 > 0.0 });
            if let Some(left) = &mut study {
                let crew = idle.min(g.study_crew);
                idle -= crew;
                *left -= ticks * (prop("Library", lv["Library"], "SkillStudyRateDefault") + crew * prop("Library", lv["Library"], "SkillStudyRateMember"));
                if *left <= 0.0 { study = None; done += 1; }
            }
            let store: f64 = kinds.iter().map(|k| prop(k, lv[k.as_str()], "ResourceMaxCount")).sum();
            for (kind, item, s) in GATHER {
                let crew = (idle / 3.0).min(prop(kind, lv[kind], &format!("GatherSlotCount{s}")));
                let rate = prop(kind, lv[kind], &format!("GatherRateDefault{s}")) + crew * prop(kind, lv[kind], &format!("GatherRateMember{s}"));
                let h = have.entry(item).or_insert(0.0);
                *h = (*h + ticks * rate).min(store.max(*h));
            }
            // the cheapest building whose conditions hold, as long as the treasury can pay
            loop {
                let next = kinds.iter().filter(|k| !works.iter().any(|w| w.0 == k.as_str())).filter_map(|k| {
                    let r = row(k, lv[k.as_str()])?;
                    row(k, lv[k.as_str()] + 1)?;
                    let open = r.asks.iter().all(|(t, n, others)| {
                        let have: u32 = if *others { lv.iter().filter(|x| x.0 != t).map(|x| *x.1).sum() } else { lv.get(t.as_str()).copied().unwrap_or(0) };
                        have >= *n
                    }) && (k.as_str() != "Hall" || g.hall_rank.get(&lv["Hall"]).and_then(|r| m.era_start.get(r)).is_none_or(|d| *d <= day));
                    let held = r.cost.values().all(|v| *v <= store);
                    (open && held).then(|| (r.cost.values().sum::<f64>(), k.as_str(), r))
                }).min_by(|a, b| a.0.total_cmp(&b.0));
                let Some((_, kind, r)) = next else { break };
                if r.cost.iter().any(|(i, v)| have.get(i).copied().unwrap_or(0.0) < *v) { break; }
                for (i, v) in &r.cost { *have.get_mut(i).unwrap() -= v; }
                works.push((kind, r.work));
            }
            if study.is_none() && prop("Library", lv["Library"], "SkillStudySlotCount") >= 1.0 {
                if let Some(x) = glyphs.get(done).map(|i| &g.glyphs[*i]) {
                    if x.unlock <= lv["Library"] && x.cost.iter().all(|(i, v)| have.get(i).copied().unwrap_or(0.0) >= *v) {
                        for (i, v) in &x.cost { *have.get_mut(i).unwrap() -= v; }
                        study = Some(x.work);
                    }
                }
            }
        }
        out.push(GuildDay { hall: lv["Hall"], shop: lv["Shop"], library: lv["Library"], glyphs: done as u32 });
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn glyphs_come_after_what_they_need() {
        let g = &model().guild_map;
        assert_eq!(order(g).len(), g.glyphs.len());
        let (mut seen, mut gate) = (HashMap::<i64, u32>::new(), 0);
        for &i in order(g) {
            let x = &g.glyphs[i];
            assert_eq!(seen.get(&x.id).copied().unwrap_or(0) + 1, x.level, "glyph {} skips a level", x.id);
            assert!(x.terms.iter().all(|t| seen.contains_key(t)), "glyph {} before its prerequisite", x.id);
            assert!(x.unlock >= gate, "glyph {} would wait behind a later Library level", x.id);
            gate = x.unlock;
            seen.insert(x.id, x.level);
        }
    }

    #[test]
    fn glyph_stats_are_totals_not_sums() {
        // three levels of the first glyph are 1%, 2%, 3%: 3% in all, not 6%
        let g = &model().guild_map;
        let n = g.glyphs.len();
        let mut want = Stats::new();
        for x in g.glyphs.iter().filter(|x| !g.glyphs.iter().any(|y| y.id == x.id && y.level > x.level)) { super::super::combat::add(&mut want, &x.props, 1.0); }
        for (p, v) in &want { assert!((glyph_stats(n)[p] - v).abs() < 1e-6, "{p}"); }
    }

    #[test]
    fn hall_waits_for_its_rank() {
        let m = model();
        let days = run(m, 50.0, 60);
        let (expert, champion) = (m.era_start["Silver"] as usize, m.era_start["Gold"] as usize);
        assert!(days[expert - 2].hall <= 7, "{:?}", days[expert - 2]);
        assert!(days[champion - 2].hall <= 13, "{:?}", days[champion - 2]);
        assert!(days.windows(2).all(|w| w[1].hall >= w[0].hall && w[1].glyphs >= w[0].glyphs));
    }
}
