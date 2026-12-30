// Relic tier list core: port of battle_sim.best_loadouts / score deltas (scripts\battle_sim.py, scripts\tier_list.py reason()).
// Parity: src\bin\tier_parity.rs against a Python recording (scripts\engine_export-style, see sim_port\README.md "Battle core").
use crate::battle::Stats;
use crate::game::*;

pub const ELEMENTS: [&str; 5] = ["Wind", "Water", "Fire", "Light", "Dark"];
pub const CLASSES: [&str; 6] = ["Fashi", "Shushi", "Xianzhe", "Zhanshi", "Huwei", "Doushi"];

pub struct Best { pub stats: Stats, pub eff: Stats, pub pick4: Vec<Vec<usize>>, pub singles: Vec<Vec<(f64, usize)>> }

/// The scenarios the relic page scores: PvE stages (model.pve) or the six classes as PvP opponents.
pub fn pvp_scenarios(gm: &Game) -> Vec<Spec> {
    CLASSES.iter().map(|c| Spec::Pvp { cls: c.to_string(), stats: gm.character(c).0, skills: None }).collect()
}

pub fn best_loadouts(gm: &Game, cls: &str, relics: &[Relic], scen: &[&Spec], pvp: bool) -> Best {
    let (stats, eff) = gm.character(cls);
    let zero = gm.score(cls, &stats, scen, pvp, None);
    let mut singles: Vec<Vec<(f64, usize)>> = vec![];
    let mut pick4: Vec<Vec<usize>> = vec![];
    for e in ELEMENTS {
        let mut v: Vec<(f64, usize)> = relics.iter().enumerate().filter(|(_, r)| r.el == e)
            .map(|(i, r)| (gm.score(cls, &gm.with_relics(&stats, &eff, &[r]), scen, pvp, None) - zero, i)).collect();
        v.sort_by(|a, b| (-a.0).partial_cmp(&(-b.0)).unwrap().then(relics[a.1].id.cmp(&relics[b.1].id)));
        pick4.push(v.iter().take(4).map(|x| x.1).collect());
        singles.push(v);
    }
    for ei in 0..5 {                       // refine each element with the other four fixed
        let rest: Vec<usize> = (0..5).filter(|&o| o != ei).flat_map(|o| pick4[o].clone()).collect();
        let cands: Vec<usize> = singles[ei].iter().take(7).map(|x| x.1).collect();
        if cands.len() > 4 {
            let mut best: Option<(f64, Vec<usize>)> = None;
            let n = cands.len();
            for a in 0..n { for b in a + 1..n { for c in b + 1..n { for d in c + 1..n {
                let combo = vec![cands[a], cands[b], cands[c], cands[d]];
                let rs: Vec<&Relic> = rest.iter().chain(combo.iter()).map(|&i| &relics[i]).collect();
                let sc = gm.score(cls, &gm.with_relics(&stats, &eff, &rs), scen, pvp, None);
                if best.as_ref().map_or(true, |b| sc > b.0) { best = Some((sc, combo)); }   // first maximum, like Python max()
            }}}}
            pick4[ei] = best.unwrap().1;
        }
    }
    Best { stats, eff, pick4, singles }
}

/// tier_list.reason(): each stat's share of a relic's score gain, in the relic's own stat order.
pub fn reason_parts(gm: &Game, cls: &str, stats: &Stats, eff: &Stats, r: &Relic, scen: &[&Spec], pvp: bool) -> Vec<(String, f64)> {
    let zero = gm.score(cls, stats, scen, pvp, None);
    r.stats.iter().map(|(p, v)| {
        let one = Relic { stats: vec![(p.clone(), *v)], ..r.clone() };
        (p.clone(), (gm.score(cls, &gm.with_relics(stats, eff, &[&one]), scen, pvp, None) - zero).max(0.0))
    }).collect()
}
