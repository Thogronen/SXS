//! Account stats, Power (game combat rating), relic expectation and map fights.
//! Ports of scripts/rating.py, scripts/progression/relics.py and planner.py's sim_account / power.
use super::model::{interp, model, Equip, Model};
use crate::battle::{Skill, Stats};
use std::cell::RefCell;
use std::collections::HashMap;
use std::rc::Rc;

pub fn add(a: &mut Stats, b: &Stats, k: f64) { for (p, v) in b { *a.entry(p.clone()).or_insert(0.0) += v * k; } }
fn add1(a: &mut Stats, p: &str, v: f64) { *a.entry(p.to_string()).or_insert(0.0) += v; }
const FOUR: [&str; 4] = ["Attack", "Defence", "MaxHp", "Speed"];

/// Everything that decides the account's strength.
#[derive(Clone, Debug, Default)]
pub struct Build {
    pub level: u32,
    pub idx: usize,
    pub up: u32,
    /// Refinement rolls (with nothing locked) paid for, over the five pieces of the running season
    pub refine: u32,
    pub slot: u32,
    /// gear pieces one level above `up`, and skill slots one level above `slot` (bought one at a time)
    pub up_extra: u32,
    /// upgrade level of the Off-Hand when it goes its own way (Season Levels); `up` and `up_extra` are of the other four then
    pub off: Option<u32>,
    pub slot_extra: u32,
    pub pulled: u32,
    /// skill shards bought with Skill Shard Vouchers, on top of what prayers gave
    pub gifted: f64,
    /// expected skill ranks from Lost Goddess Statues, each on one equipped skill (counts for Power only)
    pub skill_up: f64,
    pub aff_lv: u32,
    /// affinity level of each companion, in their order; missing = `aff_lv`
    pub aff: Vec<u32>,
    pub pet_lv: u32,
    /// Fantomon expected to be owned by quality [Epic, Legendary, Mythic]; none = the assumed team of the rank
    pub pets: Option<[f64; 3]>,
    /// (curve, level) of the Fantomons' season levels: they multiply the level stats, not the trees (C: CalculatePetProps)
    pub pet_bless: Option<(i64, u32)>,
    /// ability trees as bought for the assumed team, by place (a real team carries its own)
    pub trees: Vec<Stats>,
    /// expected relic stats (raw, as progression/relics.py returns them)
    pub relics: Stats,
    /// per gear slot, the pieces that may be worn and how likely each is; empty = the tier's Blue/Purple average
    pub worn: Vec<Vec<Worn>>,
    /// appearance levels and dishes: raw values, 10000 = 100%
    pub bonus: Stats,
    pub companions: Vec<String>,
    /// levels held in classes beyond the planner's own line (a player's profile); every class's level stats stack
    pub classes: Vec<(String, i64)>,
    /// the class line played, by its second class; empty = Sorcerer. It decides the weapon and Off-Hand worn, and the
    /// classes held where `classes` is empty
    pub line: String,
    /// worn gear sets as (suit id, pieces); None = the best two 2-piece sets of the tier
    pub sets: Option<Vec<(i64, i64)>>,
    /// a real account's Fantomon team; none = the assumed one
    pub team: Option<Team>,
    /// reproduce planner.py (Elite I items at every tier, off-hand on the armour curves, no sets,
    /// Mage class features only): parity test only
    pub legacy: bool,
}

pub(super) fn current_class(b: &Build) -> &'static str {
    if b.legacy { return "Fashi"; }
    // the furthest class held along any line; the Mage line wins a tie
    let held = model().lines.iter().rev().flat_map(|l| l.1.iter().enumerate()).filter(|(_, s)| b.classes.iter().any(|c| c.0 == s.id)).max_by_key(|x| x.0);
    if let Some((_, class)) = held { return &class.id; }
    let (first, second, _) = line_classes(b);
    if b.idx >= 5 { second } else { first }
}

/// First and second class of the line played, and what the second asks for: levels in the first and in all together.
fn line_classes(b: &Build) -> (&'static str, &'static str, (u32, u32)) {
    let m = model();
    if b.line.is_empty() || b.line == "Shushi" { return ("Fashi", "Shushi", m.gate2); }
    let steps = &m.lines.iter().find(|l| l.0 == b.line).unwrap_or_else(|| panic!("no class line {}", b.line)).1;
    (&steps[0].id, &steps[1].id, steps[1].gate)
}

/// Levels held per class. All of them give stats (C: CalcTotalProfessionLevelProps); only the current class's
/// percentage bonus applies (CS001). The Mage-line schedule is assumed.
pub(super) fn class_levels(b: &Build) -> Vec<(String, i64)> {
    if !b.legacy && !b.classes.is_empty() { return b.classes.clone(); } // tracked from badges
    let clv = class_level(b.level);
    let mut out: Vec<(String, i64)> = if b.idx < 5 { vec![(line_classes(b).0.into(), clv)] }
        else if b.legacy { vec![("Fashi".into(), clv.min(10)), ("Shushi".into(), clv)] }
        else {
        // the Sorcerer gate: this much Mage, and this much across classes (TbProfessionBaseInfo.PromoteConditon)
        let (first, second, gate) = line_classes(b);
        let (own, total) = (gate.0 as i64, gate.1 as i64);
        vec![(first.into(), clv.max(own)), (second.into(), clv), (if first == "Zhanshi" { "Fashi" } else { "Zhanshi" }.into(), total - own)] };
    for (name, lv) in &b.classes {
        match out.iter_mut().find(|x| x.0 == *name) { Some(x) => x.1 = x.1.max(*lv), None => out.push((name.clone(), *lv)) }
    }
    out
}

/// The set stats worn, as fractions.
pub(super) fn suit_stats(m: &Model, sets: &[(i64, i64)]) -> Stats {
    let mut out = Stats::new();
    for (id, pieces) in sets {
        let Some((two, four)) = m.suit_stats.get(id) else { continue };
        if *pieces >= 2 { add(&mut out, two, 1.0); }
        if *pieces >= 4 { add(&mut out, four, 1.0); }
    }
    out
}

pub fn worn_sets(b: &Build) -> Vec<(i64, i64)> {
    match &b.sets { Some(s) => s.clone(), None if b.legacy => vec![], None => best_pair(b.idx, &b.line) }
}

/// The two 2-piece sets of this rank's tier that give the most Power (getting them is assumed).
fn best_pair(idx: usize, line: &str) -> Vec<(i64, i64)> {
    // for all threads: most of them live for a few questions only
    static KEPT: std::sync::RwLock<Vec<((usize, String), Vec<(i64, i64)>)>> = std::sync::RwLock::new(Vec::new());
    if let Some(x) = KEPT.read().unwrap().iter().find(|x| x.0.0 == idx && x.0.1 == line) { return x.1.clone(); }
    let m = model();
    let cap = tier_spec(idx).2;
    let ids = m.suits.get(&cap).cloned().unwrap_or_default();
    let mut best = (0.0, vec![]);
    for (i, a) in ids.iter().enumerate() {
        for c in &ids[i + 1..] {
            let pair = vec![(*a, 2), (*c, 2)];
            let p = power(&Build { idx, level: cap, up: cap, slot: cap, sets: Some(pair.clone()), line: line.into(), ..Default::default() });
            if p > best.0 { best = (p, pair); }
        }
    }
    KEPT.write().unwrap().push(((idx, line.to_string()), best.1.clone()));
    best.1
}

pub fn skill_bonus(level: u32) -> i64 {
    if level < 20 { 0 } else if level < 27 { 1 } else if level < 40 { 2 } else { 3 + (level as i64 - 40) / 15 }
}
/// Expected rank (fractional) of one skill of quality `kind` (0 Rare, 1 Epic, 2 Legendary) after `n` prayers, and the
/// chance of having it at all. Its own drops count as the shards of its first rank; the shard drop is spread evenly,
/// and so are the `gifted` shards (any skill may be chosen for them).
pub(super) fn skill_rank(m: &Model, kind: usize, n: f64, gifted: f64) -> (f64, f64) {
    let (rate, count, first) = m.prayer_kinds[kind];
    let pool: f64 = m.prayer_kinds.iter().map(|k| k.1).sum();
    let drops = n * rate / count;
    let owned = if kind == 0 { 1.0 } else { 1.0 - (-drops).exp() }; // the Rare skills are the starting kit
    if owned <= 0.0 { return (0.0, first as f64); }
    let shards = drops / owned * m.pieces[first] + n * (1.0 - m.prayer_kinds.iter().map(|k| k.0).sum::<f64>()) * m.shard_drop / pool + gifted / pool;
    let mut r = first;
    while r + 1 < m.pieces.len() && m.pieces[r + 1] <= shards { r += 1; }
    let part = match m.pieces.get(r + 1) { Some(next) => ((shards - m.pieces[r]) / (next - m.pieces[r])).clamp(0.0, 1.0), None => 0.0 };
    (owned, r as f64 + part)
}

/// Expected skill score multiplier of a slot: the Legendary skill if drawn, else the Epic, else the Rare one.
pub(super) fn slot_rank_num(m: &Model, n: f64, gifted: f64) -> f64 {
    (0..3).fold(0.0, |value, kind| { let (p, r) = skill_rank(m, kind, n, gifted); p * rank_num(m, r) + (1.0 - p) * value })
}

/// What one more rank adds to `slot_rank_num`.
fn slot_rank_gain(m: &Model, n: f64, gifted: f64) -> f64 {
    (0..3).fold(0.0, |value, kind| { let (p, r) = skill_rank(m, kind, n, gifted); p * (rank_num(m, r + 1.0) - rank_num(m, r)) + (1.0 - p) * value })
}

/// The score curve at a fractional rank.
fn rank_num(m: &Model, r: f64) -> f64 {
    let top = m.rating.rank_nums.len() - 1;
    let i = (r.floor() as usize).min(top);
    m.rating.rank_nums[i] + (m.rating.rank_nums[(i + 1).min(top)] - m.rating.rank_nums[i]) * r.fract()
}

pub fn class_level(level: u32) -> i64 { interp(&model().class_lv, level as f64) as i64 }

/// What a real account's Fantomons are beyond their level curves. Levels belong to the team slot (T: the formation).
#[derive(Clone, Debug, Default)]
pub struct Team {
    /// levels of the three slots after the first (the first is `pet_lv`)
    pub slot_lv: [u32; 3],
    /// the Fantomons held, each with its ability tree as far as it is bought
    pub pets: Vec<Held>,
    /// support and map skill factors of the Fantomons held, at their own ranks
    pub skills: [Vec<f64>; 2],
}

#[derive(Clone, Debug, Default)]
pub struct Held {
    pub quality: usize,
    /// team slot 0..3, or -1 for one that stands idle
    pub slot: i64,
    /// share its potential level adds to the slot's
    pub potential: f64,
    /// stats of the activated ability nodes, raw
    pub tree: Stats,
}

/// One Fantomon's own stats at a level, before the slot share: (level curve + tree), then HandleSystemPercentProps.
pub fn held_stats(m: &Model, quality: usize, lv: u32, tree: &Stats) -> Stats {
    let mut out = m.row([5080, 5081, 5082][quality.min(2)], lv.clamp(1, m.max_lv() as u32) as i64).cloned().unwrap_or_default();
    add(&mut out, tree, 1.0);
    for stat in FOUR {
        if let Some(rate) = out.remove(&format!("System{stat}Percent")) { *out.entry(stat.to_string()).or_insert(0.0) *= 1.0 + rate / 10000.0; }
        if let Some(v) = out.remove(&format!("Base{stat}")) { add1(&mut out, stat, v); }
    }
    out
}

/// Power weights of flat stats, for comparing what two things give one Fantomon.
pub fn flat_worth(m: &Model, x: &Stats) -> f64 {
    let none = Stats::new();
    common_rating(m, x, &none, &none, 1.0)
}

/// Each held Fantomon with its slot: (place in `pets`, how many, slot). One gained later has no tree; it takes a
/// slot from a held one only where its level curve alone gives more.
fn real_places(m: &Model, b: &Build, t: &Team) -> Vec<(Held, f64, i64)> {
    let mut out: Vec<(Held, f64, i64)> = t.pets.iter().map(|h| (h.clone(), 1.0, h.slot)).collect();
    let Some(own) = b.pets else { return out };
    for q in (0..3).rev() {
        let mut more = own[q] - t.pets.iter().filter(|h| h.quality == q).count() as f64;
        while more > 1e-9 {
            let n = more.min(1.0);
            more -= n;
            let new = Held { quality: q, slot: -1, ..Default::default() };
            let worth = |h: &Held| flat_worth(m, &held_stats(m, h.quality, b.pet_lv, &h.tree));
            let weakest = out.iter().enumerate().filter(|(_, x)| x.2 >= 0 && x.1 >= 1.0).map(|(i, x)| (i, worth(&x.0))).min_by(|a, b| a.1.total_cmp(&b.1));
            match weakest {
                Some((i, was)) if worth(&new) > was => {
                    let slot = out[i].2;
                    out[i].1 = 1.0 - n;
                    if out[i].1 <= 1e-9 { out[i].1 = 0.0; }
                    out.push((out[i].0.clone(), n, -1));
                    out.push((new, n, slot));
                }
                _ => out.push((new, n, -1)),
            }
        }
    }
    out
}

#[derive(Clone, Debug)]
pub struct Worn { pub e: Equip, pub quality: String, pub ilv: i64, pub w: f64,
    /// season level of the piece, 0 outside its season
    pub bless: i64 }

const ERA_NAMES: [&str; 12] = [
    "None", "Norank", "Blackiron", "Bronze", "Silver", "Gold",
    "Saint", "Legend", "Angel", "Godtouched1", "Godtouched2", "Godtouched3",
];

/// The season has moved on and the player's rank has not (the server's rank follows the day, `era_start`): a piece keeps its
/// set stats and season level only while its rank is the server's (C: Player.MyPlanesRank = PlanesInfo.PlanesRank;
/// BattleFormulaHandler.CalcAllEquipProps, CalcEquipMainProps). Day 0 = not known.
pub fn past_season(m: &Model, idx: usize, server_day: u32) -> bool {
    server_day > 0 && server_era(m, server_day) > m.ranks[idx.min(m.ranks.len() - 1)].era.max(2) as usize
}

/// The server's rank on a day, as an era.
pub fn server_era(m: &Model, day: u32) -> usize {
    (2..ERA_NAMES.len()).rev().find(|e| m.era_start.get(ERA_NAMES[*e]).is_some_and(|d| *d <= day)).unwrap_or(2)
}

/// Expected worn gear slot distribution derived strictly from `TbHangUpRewardInfo` AFK equipment rolls
/// (`m.gear_afk`, `m.gear_per_hour`) and `TbDailyDungeonMapGroupInfo` free daily Mythic (`Gold`) runs
/// (`m.gear_dungeons`) accumulated across eras up to `(idx, level, server_day)`.
/// `runs`: Daily Dungeon runs made on each island (`map`, or `map + 100 x tier` for the tiers behind a Power gate); empty = the free ones every day on the furthest island.
/// `season`: the player's Season Level; the pieces the Bed drops that day carry their own (T: TbEquipDropBlessLevelInfo).
/// Matches `walk.rs::gear_day` + `walk.rs::dungeon_day` -> `walk.rs::worn()`.
pub fn expected_worn(m: &Model, idx: usize, level: u32, server_day: u32, open_maps: &[i64], runs: &[(i64, u32)], season: u32, class: &str) -> Vec<Vec<Worn>> {
    if level < 10 || m.ranks.is_empty() {
        return vec![];
    }
    let idx = idx.min(m.ranks.len() - 1);
    let n_slots = if idx >= 5 { 5 } else { 4 };
    let cur_era = (m.ranks[idx].era.max(2) as usize).min(ERA_NAMES.len() - 1);
    let era_open = |e: usize| -> u32 {
        ERA_NAMES.get(e).and_then(|nm| m.era_start.get(*nm)).copied().unwrap_or(u32::MAX)
    };
    let eff_day = if server_day > 0 {
        server_day
    } else {
        let base_d = era_open(cur_era);
        let base_d = if base_d == u32::MAX { 1 } else { base_d };
        let next_d = era_open(cur_era + 1);
        let first_in_era = m.ranks.iter().position(|r| r.era as usize == cur_era).unwrap_or(idx);
        let sub_off = idx.saturating_sub(first_in_era) as u32;
        if next_d < u32::MAX && next_d > base_d {
            base_d + ((next_d - base_d) * sub_off / 3)
        } else {
            base_d + sub_off * 10
        }
    };
    let maps_mask: u64 = open_maps
        .iter()
        .fold(0u64, |acc, &mp| if (0..63).contains(&mp) { acc | (1u64 << mp) } else { acc });

    type WornKey = (usize, u32, u32, usize, u64, Vec<(i64, u32)>, u32, String);
    thread_local! {
        static WORN_CACHE: RefCell<HashMap<WornKey, Vec<Vec<Worn>>>> = RefCell::new(HashMap::new());
    }
    let cache_key: WornKey = (idx, level, eff_day, n_slots, maps_mask, runs.to_vec(), season, class.to_string());
    if let Some(cached) = WORN_CACHE.with(|c| c.borrow().get(&cache_key).cloned()) {
        return cached;
    }

    // Accumulate AFK drops by (slot, main_curve, quality) and Mythic dungeon drops across reached eras
    let mut afk_acc: HashMap<(usize, i64, String), (f64, super::model::GearDrop)> = HashMap::new();
    let mut mythics = vec![0.0f64; m.gear_dungeons.len()];

    for e in 2..=cur_era {
        let st = era_open(e);
        if st == u32::MAX || st > eff_day {
            continue;
        }
        let nxt = if e < cur_era { era_open(e + 1) } else { u32::MAX };
        let en = if nxt < u32::MAX { (nxt.saturating_sub(1)).min(eff_day) } else { eff_day };
        if en < st {
            continue;
        }
        let days = (en - st + 1) as f64;
        let afk_days = if e == 2 { (days - 0.3).max(0.2) } else { days };

        // Highest sub-rank in era `e` up to `idx`; fallback to the highest rank that has one (TbRewardRuleInfo Op ">=")
        let era_rank_idx = m.ranks
            .iter()
            .enumerate()
            .filter(|&(ri, r)| r.era as usize == e && ri <= idx)
            .map(|(ri, _)| ri)
            .last()
            .unwrap_or(idx);
        let afk_rows = (0..=era_rank_idx)
            .rev()
            .find_map(|ri| m.bed_gear(class, &m.ranks[ri].sub));
        if let Some(rows) = afk_rows {
            let rolls = 24.0 * m.gear_per_hour * afk_days;
            for (slot, d, chance) in rows {
                if *slot >= n_slots {
                    continue;
                }
                let entry = afk_acc
                    .entry((*slot, d.e.mc, d.quality.clone()))
                    .or_insert_with(|| (0.0, d.clone()));
                entry.0 += rolls * *chance;
            }
        }

        // Highest Daily Dungeon open during era `e` (entry dungeons have rating == 0.0 on each island 12..25)
        let max_map_for_era: i64 = match e {
            0..=2 => 11,
            3 => 12,
            4 => 13,
            5 => 14,
            6 => 17,
            7 => 19,
            8 => 21,
            9 => 23,
            _ => 25,
        };
        let best_dg = (0..m.gear_dungeons.len())
            .filter(|&di| {
                let dg = &m.gear_dungeons[di];
                let map_ok = if !open_maps.is_empty() && e == cur_era {
                    open_maps.contains(&dg.map) && dg.map <= max_map_for_era
                } else {
                    dg.map <= max_map_for_era
                };
                let rank_ok = dg.rank.is_empty()
                    || m.ranks
                        .iter()
                        .position(|r| r.sub.starts_with(&dg.rank))
                        .is_some_and(|req| era_rank_idx >= req);
                map_ok && rank_ok && dg.rating == 0.0
            })
            .max_by_key(|&di| (m.gear_dungeons[di].map, di));
        if let (Some(di), true) = (best_dg, runs.is_empty()) {
            mythics[di] += m.gear_dungeons[di].per_day * afk_days;
        }
    }

    // the runs really made on each island, where the plan counts them
    for (map, n) in runs {
        if let Some((di, _)) = m.gear_dungeons.iter().enumerate().filter(|(_, d)| d.map == map % 100).nth((map / 100) as usize) {
            mythics[di] = *n as f64 * m.gear_dungeons[di].per_day / m.gear_dungeons[di].runs;
        }
    }

    let lv_i = level as i64;
    let ilv_of = |d: &super::model::GearDrop| if d.level > 0 { d.level } else { lv_i.min(d.cap) };
    let past = past_season(m, idx, server_day);
    let era = ERA_NAMES[cur_era];
    let own = m.ranks.iter().filter(|r| r.era as usize == cur_era).map(|r| r.level_limit as i64).max().unwrap_or(0);
    let dropped = match season { 0 => 0, _ if past => 0, s => m.drop_bless.get(era).and_then(|x| x.get(s as usize - 1)).map_or(0, |x| ((x.0 + x.1) / 2.0) as i64) };
    let score_of = |d: &super::model::GearDrop, bless: i64| {
        let bonus = m.rating.quality.get(&d.quality).map_or(0.0, |c| m.raw(*c, 1, &d.e.main));
        m.raw(d.e.mc, ilv_of(d), &d.e.main) * (1.0 + bonus / 10000.0) * (1.0 + if bless > 0 { m.raw(d.e.bm, bless, &d.e.main) / 10000.0 } else { 0.0 })
    };

    let out: Vec<Vec<Worn>> = (0..n_slots)
        .map(|slot| {
            let mut found: Vec<(&super::model::GearDrop, f64, i64)> = afk_acc
                .iter()
                .filter(|(k, _)| k.0 == slot)
                .map(|(_, (n, d))| (d, 1.0 - (-*n).exp(), 0))
                .collect();
            if dropped > 0 {
                // one day's pieces: older ones have a lower season level. A piece counts in the season of its own rank only
                let mut today: HashMap<(i64, &str), (f64, &super::model::GearDrop)> = HashMap::new();
                for (s, d, chance) in (0..=idx).rev().find_map(|ri| m.bed_gear(class, &m.ranks[ri].sub)).into_iter().flatten() {
                    if *s == slot && d.cap == own { today.entry((d.e.mc, d.quality.as_str())).or_insert((0.0, d)).0 += 24.0 * m.gear_per_hour * chance; }
                }
                found.extend(today.values().map(|(n, d)| (*d, 1.0 - (-*n).exp(), dropped)));
            }
            for (di, dg) in m.gear_dungeons.iter().enumerate() {
                let set = dg.pieces_of(class);
                if slot < set.len() && mythics[di] > slot as f64 {
                    // its own season level, in the season of its rank
                    let d = &set[slot];
                    found.push((d, (mythics[di] - slot as f64).min(1.0), if d.level == own && !past { d.bless } else { 0 }));
                }
            }
            found.sort_by(|a, b| score_of(b.0, b.2).total_cmp(&score_of(a.0, a.2)));
            let mut left = 1.0;
            let mut slot_out = Vec::new();
            for (d, p, bless) in found {
                let w = left * p;
                if w > 0.001 {
                    slot_out.push(Worn {
                        e: d.e.clone(),
                        quality: d.quality.clone(),
                        ilv: ilv_of(d),
                        w,
                        bless,
                    });
                    left -= w;
                }
            }
            if left > 0.001 {
                if let Some(e) = m.starter_of(class).get(slot) {
                    slot_out.push(Worn {
                        e: e.clone(),
                        quality: "White".into(),
                        ilv: 3,
                        w: left,
                        bless: 0,
                    });
                }
            }
            slot_out
        })
        .collect();

    WORN_CACHE.with(|c| {
        let mut map = c.borrow_mut();
        if map.len() > 20_000 {
            map.clear();
        }
        map.insert(cache_key, out.clone());
    });
    out
}

/// (main curve, secondary curve, item level cap) of the rank's gear tier.
pub(super) fn tier_spec(idx: usize) -> (i64, i64, u32) {
    let tier = if idx <= 4 { 0 } else { 1 + (idx as i64 - 5) / 3 };
    (1002 + 2 * tier, 1052 + 2 * tier, (40 + 30 * tier) as u32)
}

/// A piece of the running season (its main curve is the season tier's, the Off-Hand's 500 above), from the season
/// Refinement opens in.
fn refinable(m: &Model, idx: usize, main_curve: i64) -> bool {
    m.refine.first_season > 0 && idx >= 8 && ((idx - 8) / 3 + 1) as u32 >= m.refine.first_season
        && (main_curve - tier_spec(idx).0).rem_euclid(500) == 0
}

/// The team's stat curves by rank, best first (assumed make-up).
fn pet_team(b: &Build) -> &'static [i64] {
    if b.level < 10 { return &[]; }
    match b.idx {
        0..=1 => &[5080],
        2..=3 => &[5080, 5080],
        4 => &[5080, 5080, 5080],
        5..=7 => &[5081, 5080, 5080, 5080],
        8..=10 => &[5081, 5081, 5080, 5080],
        _ => &[5082, 5081, 5081, 5081],
    }
}

/// (stat curve, how many stand there, share of its stats) for every Fantomon that gives stats: the four team
/// slots filled best quality first (PetFormationPropChangeFactor), every other one idle (PetIdlePropChangeFactor).
fn pet_places(m: &Model, b: &Build) -> Vec<(i64, f64, f64)> {
    let Some(own) = b.pets else {
        return pet_team(b).iter().enumerate().map(|(i, c)| (*c, 1.0, if b.legacy { 1.0 } else { m.tr.pet_slots.get(i).copied().unwrap_or(0.0) })).collect();
    };
    if b.level < 10 { return vec![]; }
    let (mut out, mut slot, mut used) = (vec![], 0usize, 0.0f64);
    for (cid, n) in [(5082, own[2]), (5081, own[1]), (5080, own[0])] {
        let mut left = n;
        while left > 1e-9 && slot < m.tr.pet_slots.len() {
            let take = left.min(1.0 - used);
            out.push((cid, take, m.tr.pet_slots[slot]));
            left -= take;
            used += take;
            if used >= 1.0 - 1e-9 { slot += 1; used = 0.0; }
        }
        if left > 1e-9 { out.push((cid, left, 0.0)); } // share 0 marks an idle one
    }
    out
}

/// Pet passive stats: the curves are the tables', each at its place's share.
pub(super) fn pet_stats(m: &Model, b: &Build) -> Stats {
    let mut out = Stats::new();
    if let Some(t) = &b.team {
        if b.level < 10 { return out; }
        // idle Fantomons stand at the lowest slot level (T: PetSharedLevel)
        let shared = t.slot_lv.iter().copied().fold(b.pet_lv, u32::min);
        for (h, n, slot) in real_places(m, b, t) {
            let (lv, share) = match slot {
                0 => (b.pet_lv, m.tr.pet_slots.first().copied().unwrap_or(1.0)),
                1..=3 => (t.slot_lv[slot as usize - 1], m.tr.pet_slots.get(slot as usize).copied().unwrap_or(m.tr.pet_idle)),
                _ => (shared, m.tr.pet_idle),
            };
            add(&mut out, &held_stats(m, h.quality, lv, &h.tree), n * (share + h.potential));
        }
        return out;
    }
    for (cid, n, share) in pet_places(m, b) {
        let share = if share == 0.0 { m.tr.pet_idle } else { share };
        if let Some(r) = m.row(cid, b.pet_lv.clamp(1, m.max_lv() as u32) as i64) { add(&mut out, r, n * share); }
    }
    if let Some(by) = b.pet_bless.and_then(|(c, l)| m.row(c, l as i64)) {
        for (p, v) in out.iter_mut() { *v *= 1.0 + by.get(p).copied().unwrap_or(0.0) / 10000.0; }
    }
    let held: f64 = b.pets.map_or(0.0, |x| x.iter().sum());
    if b.level >= 10 {
        for (place, tree) in b.trees.iter().enumerate().filter(|x| !x.1.is_empty()) {
            let share = m.tr.pet_slots.get(place).copied().unwrap_or(m.tr.pet_idle) * (held - place as f64).clamp(0.0, 1.0);
            add(&mut out, &held_stats(m, 0, b.pet_lv, tree), share);
            add(&mut out, &held_stats(m, 0, b.pet_lv, &Stats::new()), -share);
        }
    }
    out
}

/// Power from the team's skills (CalcPetsSupportCombatRatingToPlayer): the best assist and map skill in full, the
/// others a tenth; `x` is the skill score base. A: skills at the rank they start with.
pub(super) fn pet_skill_rating(m: &Model, b: &Build, x: f64) -> f64 {
    let team: Vec<(i64, f64)> = pet_places(m, b).into_iter().filter(|p| p.2 > 0.0).map(|p| (p.0, p.1)).collect();
    let value = |map: bool| {
        let mut v: Vec<(f64, f64)> = team.iter().filter_map(|(c, n)| m.tr.pet_skills.get(c).map(|s| (s, *n)))
            .map(|(s, n)| (if map { if b.pet_lv >= s.2 { s.1 } else { 0.0 } } else { s.0 }, n)).map(|(f, n)| ((f * x).trunc(), n)).collect();
        v.sort_by(|a, b| b.0.total_cmp(&a.0));
        // one whole skill counts in full, the rest a tenth
        let mut full = 1.0f64;
        v.iter().map(|(y, n)| { let t = n.min(full); full -= t; y * t + (y * (n - t) * 0.1).trunc() }).sum::<f64>()
    };
    if let Some(own) = &b.team {
        // the held skills at their own ranks: the best of each kind in full, the others a tenth
        return own.skills.iter().map(|list| {
            let best = list.iter().copied().fold(0.0, f64::max);
            let rest: f64 = list.iter().map(|f| (f * x * 0.1).trunc()).sum::<f64>() - (best * x * 0.1).trunc();
            (best * x).trunc() + rest
        }).sum();
    }
    value(false) + value(true)
}

fn aff_of(b: &Build, i: usize) -> u32 { b.aff.get(i).copied().unwrap_or(b.aff_lv) }

/// Power one partner gives at each affinity level (index = level), for choosing who gets the gifts.
pub fn partner_worths(idx: usize, level: u32, name: &str, top: u32, line: &str) -> Vec<f64> {
    // the "companions" line of `power_parts`, without the rest
    let m = model();
    let b = Build { idx, level: level.max(10), line: line.into(), ..Default::default() };
    let base = ground(m, (b.level, b.idx, class_levels(&b), current_class(&b), b.legacy));
    (0..=top).map(|lv| if lv == 0 { 0.0 } else {
        let mut friend = Stats::new();
        match m.companion_curve.get(name) {
            Some(cid) => if let Some(r) = m.row(*cid, lv as i64) { add(&mut friend, r, 1.0); },
            None => if let Some(s) = partner(m, name, lv) { add(&mut friend, s, 1.0); },
        }
        common_rating(m, &friend, &base.pure, &base.formate, base.es)
    }).collect()
}

pub(super) fn partner<'a>(m: &'a Model, name: &str, lv: u32) -> Option<&'a Stats> {
    m.partner_stats.get(name).map(|v| &v[(lv as usize).min(v.len() - 1)])
}

/// entrance_sim.piece: main and secondary stat plus the expected value of the extra lines.
/// `bless`: its Season Level (0 = none); `rolled`: what Refinement makes of its extra lines (1 = as dropped).
#[allow(clippy::too_many_arguments)]
fn piece(m: &Model, e: &Equip, quality: &[&str], ilv: i64, up: i64, bless: i64, rolled: f64, out: &mut Stats) {
    let season = |curve: i64, p: &str| 1.0 + if bless > 0 { m.raw(curve, bless, p) / 10000.0 } else { 0.0 };
    let n = quality.len() as f64;
    let (mut bonus, mut lines, mut roll) = (0.0, 0.0, 0.0);
    for q in quality { let v = m.quality[*q]; bonus += v.0; lines += v.1; roll += v.2; }
    let (bonus, lines, roll) = (bonus / n, lines / n, roll / n);
    let total: f64 = e.weights.iter().sum();
    let mut parts: Vec<(i64, i64, &str, f64)> = vec![(e.mc, e.bm, e.main.as_str(), 1.0)];
    for (t, w) in e.secs.iter().zip(&e.weights) { parts.push((e.sc, e.bs, t.as_str(), w / total)); }
    for (cur, by, p, share) in parts {
        add1(out, p, m.scaled(p, m.raw(cur, ilv, p) * season(by, p) * (1.0 + m.raw(1200, up, p) / 10000.0) * (1.0 + bonus) * share));
    }
    if lines > 0.0 {
        for p in &e.pool { add1(out, p, m.scaled(p, m.raw(e.oc, ilv, p) * season(e.bo, p)) * lines * roll * rolled / e.pool.len() as f64); }
    }
}

/// What the paid Refinement makes of a worn piece's extra lines: only the running season's pieces of the qualities it
/// takes; the stones are shared over five. `worth`: what one line of a type is worth, to choose what is kept.
fn rolled(m: &Model, b: &Build, x: &Worn, worth: &dyn Fn(&str) -> f64) -> f64 {
    match m.refine.ranges.get(&x.quality).filter(|_| b.refine > 0 && refinable(m, b.idx, x.e.mc)) {
        Some(&(lo, hi)) => {
            let w: Vec<f64> = x.e.pool.iter().map(|p| worth(p).max(0.0)).collect();
            { let units = b.refine as f64 / 5.0; super::refine::at(&super::refine::cached(&w, lo, hi, &m.refine.costs, units), units) }
        }
        None => 1.0,
    }
}

/// Its place among the worn pieces (Weapon, Helmet, Armor, Boots, Off-Hand).
const OFF_HAND: usize = 4;

/// Which gear pieces hold the extra levels: those whose next level adds the most Power score.
fn raised(m: &Model, b: &Build) -> [bool; 5] {
    let mut out = [false; 5];
    if b.up_extra == 0 { return out; }
    let n = if b.idx >= 5 && b.off.is_none() { 5 } else { 4 };
    let gain = |i: usize| -> f64 {
        b.worn.get(i).into_iter().flatten().map(|x| {
            let (mut now, mut next) = (Stats::new(), Stats::new());
            piece(m, &x.e, &[x.quality.as_str()], x.ilv, b.up as i64, x.bless, 1.0, &mut now);
            piece(m, &x.e, &[x.quality.as_str()], x.ilv, b.up as i64 + 1, x.bless, 1.0, &mut next);
            next.iter().map(|(p, v)| m.rating.cfg.get(p).map_or(0.0, |c| c.score * (v - now.get(p).copied().unwrap_or(0.0)))).sum::<f64>() * x.w
        }).sum()
    };
    let mut order: Vec<(f64, usize)> = (0..n).map(|i| (gain(i), i)).collect();
    order.sort_by(|a, b| b.0.total_cmp(&a.0));
    for x in order.iter().take(b.up_extra as usize) { out[x.1] = true; }
    out
}

pub(super) fn gear_stats(m: &Model, b: &Build) -> Stats {
    let q: &[&str] = if m.s_rank { &["Orange"] } else { &["Blue", "Purple"] };
    let mut out = Stats::new();
    let lv = b.level as i64;
    if !b.worn.is_empty() {
        let extra = raised(m, b);
        for (i, slot) in b.worn.iter().enumerate() {
            let up = match b.off { Some(off) if i == OFF_HAND => off, _ => b.up + extra.get(i).copied().unwrap_or(false) as u32 };
            for x in slot {
                let mut one = Stats::new();
                let worth = |p: &str| m.rating.cfg.get(p).map_or(0.0, |c| c.score) * m.raw(x.e.oc, x.ilv, p);
                piece(m, &x.e, &[x.quality.as_str()], x.ilv, up as i64, x.bless, rolled(m, b, x, &worth), &mut one);
                add(&mut out, &one, x.w);
            }
        }
    } else if b.idx <= 4 {
        let level = lv.min(40);
        let blue = if level < 12 { 0 } else if level < 15 { 2 } else { 4 };
        for i in 0..4 {
            if i < blue { piece(m, &m.route_of(&b.line)[i], q, level.min(40), b.up as i64, 0, 1.0, &mut out); }
            else { piece(m, &m.starter_of(&b.line)[i], &["White"], 3, b.up as i64, 0, 1.0, &mut out); }
        }
    } else {
        let (mc, _, cap) = tier_spec(b.idx);
        let set = if b.legacy { &m.legacy[..] } else { m.tier_of(&b.line, mc) };
        for (i, e) in set.iter().enumerate() { piece(m, e, q, lv.min(cap as i64), b.off.filter(|_| i == OFF_HAND).unwrap_or(b.up) as i64, 0, 1.0, &mut out); }
    }
    out
}

pub(super) fn resonance_scaled(m: &Model, b: &Build, pieces: usize) -> Stats {
    let mut out = Stats::new();
    for (count, lv, effect) in &m.resonance {
        let own = b.off.is_some() as usize; let like = pieces - own.min(pieces);
        let held = if b.up >= *lv { like } else if b.up + 1 >= *lv { like.min(b.up_extra as usize) } else { 0 };
        if held + b.off.is_some_and(|x| x >= *lv) as usize >= *count { for (p, v) in effect { add1(&mut out, p, m.scaled(p, *v)); } }
    }
    out
}

/// Class stats in a fight: the current class's rate on the base stats and every held class's level stats. The class
/// levels' percentages are returned apart (by stat name): they are summed with every other source's percentages.
fn class_part(m: &Model, base: &Stats, b: &Build) -> (Stats, Stats) {
    let (_, feat) = &m.prof[current_class(b)];
    let mut part = Stats::new();
    let mut pct: HashMap<String, f64> = HashMap::new();
    for (k, v) in feat {
        if k.ends_with("Rate") && k.starts_with("Base") { pct.insert(k[..k.len() - 4].to_string(), v / 10000.0); }
        else { add1(&mut part, k, m.scaled(k, *v)); }
    }
    let levels = class_levels(b);
    // planner.py counted only the Mage curve here and dropped its percentages
    let counted = if b.legacy { &levels[..0] } else { &levels[..] };
    let mut flat = Stats::new();
    let mut levels_pct = Stats::new();
    for (name, lv) in counted {
        let Some((lp, _)) = m.prof.get(name) else { continue };
        for (k, v) in m.curve(*lp, *lv) {
            match k.strip_suffix("Percent").filter(|x| x.starts_with("Base")) {
                Some(stat) => add1(&mut levels_pct, &stat[4..], m.scaled(&k, v)),
                None if !k.starts_with("Base") => add1(&mut flat, &k, v),
                None => {}
            }
        }
    }
    if b.legacy { for (k, v) in m.curve(m.prof["Fashi"].0, class_level(b.level)) { if !k.starts_with("Base") { add1(&mut flat, &k, v); } } }
    for k in FOUR {
        let key = format!("Base{k}");
        part.insert(k.to_string(), base.get(&key).copied().unwrap_or(0.0) * (1.0 + pct.get(&key).copied().unwrap_or(0.0)));
    }
    add(&mut part, &flat, 1.0);
    (part, levels_pct)
}

/// One source's stat into the fight sheet: Base percentages are set aside by stat name, other Base values are not used.
fn put(s: &mut Stats, percents: &mut Stats, p: &str, v: f64) {
    match p.strip_prefix("Base").and_then(|x| x.strip_suffix("Percent")) {
        Some(stat) => add1(percents, stat, v),
        None if !p.starts_with("Base") => add1(s, p, v),
        None => {}
    }
}

/// Charms worn at a rank.
pub(super) fn charms_of(idx: usize) -> f64 { match idx { 0..=1 => 1.0, 2 => 2.0, 3..=4 => 3.0, _ => 4.0 } }
/// Elemental Mastery of one Charm, as `account_of` adds it.
pub(super) fn charm_element(m: &Model, b: &Build) -> f64 {
    let kind = m.prayer_kinds.iter().rposition(|k| k.2 as i64 <= 1).unwrap_or(0);
    let rank = (skill_rank(m, kind, b.pulled as f64, b.gifted).1.floor() as i64).max(1);
    m.raw(1801, b.slot as i64, "ElementMaster") * m.raw(2051, rank, "ElementMaster") / 10000.0
}
/// What level, rank and classes alone put on the fight sheet, as `account_of` begins: (sheet, percentages by stat, what those of the four main stats multiply).
pub(super) fn sheet_start(m: &Model, b: &Build) -> (Stats, Stats, Vec<(String, f64)>) {
    let lv = b.level as i64;
    let mut base = m.curve(1, lv);
    let rank_curve = m.curve(50, b.idx as i64);
    add(&mut base, &rank_curve, 1.0);
    let (part, mut percents) = class_part(m, &base, b);
    let rank = match m.ranks[b.idx].sub.as_str() { "None" => "Norank", x => x };
    let mut s = m.curve(*m.role.get(&(1, rank.to_string())).unwrap_or_else(|| panic!("no player constants for {rank}")), lv);
    let rates = &m.prof[current_class(b)].1;
    let raised = FOUR.iter().map(|k| {
        let rate = rates.get(&format!("Base{k}Rate")).copied().unwrap_or(0.0) / 10000.0;
        (k.to_string(), base.get(&format!("Base{k}")).copied().unwrap_or(0.0) * (1.0 + rate))
    }).collect();
    for (k, v) in &rank_curve { if !k.starts_with("Base") { s.insert(k.clone(), *v); } }
    for (p, v) in &part { put(&mut s, &mut percents, p, *v); }
    (s, percents, raised)
}

/// planner.sim_account: (sheet stats, skill loadout) for the fight model.
pub fn account(b: &Build) -> (Stats, Vec<Skill>) { account_of(b, true) }

/// `charm_points`: add the Elemental Mastery assumed for the equipped Charms; false when the fight brings the Charms itself.
pub fn account_of(b: &Build, charm_points: bool) -> (Stats, Vec<Skill>) {
    let m = model();
    let lv = b.level as i64;
    let bonus = skill_bonus(b.level) + (b.pulled / 20) as i64; // planner.py's rank rule, for the comparison only
    // a skill's rank in a fight: what its shards pay for, never below its first rank
    let rank_of = |start: i64| if b.legacy { start + bonus } else {
        let kind = m.prayer_kinds.iter().rposition(|k| k.2 as i64 <= start).unwrap_or(0);
        (skill_rank(m, kind, b.pulled as f64, b.gifted).1.floor() as i64).max(start)
    };
    let mut base = m.curve(1, lv);
    let rank_curve = m.curve(50, b.idx as i64);
    add(&mut base, &rank_curve, 1.0);
    let (part, mut percents) = class_part(m, &base, b);
    let gear = gear_stats(m, b);
    // five pieces once the Off-Hand is worn
    let res = resonance_scaled(m, b, if !b.legacy && b.idx >= 5 { 5 } else { 4 });
    let mut friends = Stats::new();
    if lv >= 10 {
        for (i, n) in b.companions.iter().enumerate() {
            if !m.companion_curve.contains_key(n) { if let Some(s) = partner(m, n, aff_of(b, i)) { add(&mut friends, s, 1.0); } }
        }
    }
    // the player's own combat constants are the sub rank's curve (T: TbRolePropGroupInfo 1; planner.py: Bronze's)
    let mut s = if b.legacy { m.curve(3, lv.min(70)) } else {
        // the unranked start is "None" in the rank list and "Norank" in the table
        let rank = match m.ranks[b.idx].sub.as_str() { "None" => "Norank", x => x };
        m.curve(*m.role.get(&(1, rank.to_string())).unwrap_or_else(|| panic!("no player constants for {rank}")), lv)
    };
    // what a Base percentage multiplies: the level and rank base, raised by the class rate (planner.py: not raised)
    let rates = &m.prof[current_class(b)].1;
    let raised: Stats = FOUR.iter().map(|k| {
        let rate = if b.legacy { 0.0 } else { rates.get(&format!("Base{k}Rate")).copied().unwrap_or(0.0) / 10000.0 };
        (k.to_string(), base.get(&format!("Base{k}")).copied().unwrap_or(0.0) * (1.0 + rate))
    }).collect();
    for (k, v) in &rank_curve { if !k.starts_with("Base") { s.insert(k.clone(), *v); } }
    let extra: Stats = b.bonus.iter().map(|(p, v)| (p.clone(), m.scaled(p, *v))).collect();
    let worn = worn_sets(b);
    let sets = suit_stats(m, &worn);
    for src in [&part, &gear, &res, &friends, &extra, &sets] {
        for (p, v) in src { put(&mut s, &mut percents, p, *v); }
    }
    // planner.py scales only the names ending in Percent, which reads a relic's +0.08% MonsterDmgAddScale as +800% damage; kept for the parity test only
    let pct = |p: &str, v: f64| if b.legacy { if p.ends_with("Percent") { v / 10000.0 } else { v } } else { m.scaled(p, v) };
    if lv >= 10 {
        for (i, n) in b.companions.iter().enumerate() {
            if let Some(cid) = m.companion_curve.get(n) {
                if aff_of(b, i) > 0 { if let Some(r) = m.row(*cid, aff_of(b, i) as i64) { for (p, v) in r { if b.legacy { add1(&mut s, p, pct(p, *v)); } else { put(&mut s, &mut percents, p, pct(p, *v)); } } } }
            }
        }
    }
    for (p, v) in &pet_stats(m, b) { if b.legacy { add1(&mut s, p, *v); } else { put(&mut s, &mut percents, p, pct(p, *v)); } }
    for (p, v) in &b.relics { if b.legacy { add1(&mut s, p, pct(p, *v)); } else { put(&mut s, &mut percents, p, pct(p, *v)); } }
    let charms = charms_of(b.idx);
    let el = m.raw(1801, b.slot as i64, "ElementMaster") * m.raw(2051, rank_of(1), "ElementMaster") / 10000.0;
    if charm_points { add1(&mut s, "ElementMaster", el * charms); }
    // the summed Base percentages: the four main stats take them on the raised base, the rest on their flat total
    for (stat, v) in &percents {
        match raised.get(stat) {
            Some(base) => add1(&mut s, stat, base * v),
            None => if !b.legacy { if let Some(x) = s.get_mut(stat) { *x *= 1.0 + v; } },
        }
    }
    for (id, pieces) in &worn { if *pieces >= 4 { crate::game::Game::apply_suit4_prebattle(&mut s, *id); } }
    let n = if b.idx >= 2 { m.kit.len() } else { m.kit.len() - 1 };
    let loadout = m.kit[..n].iter().enumerate().map(|(i, k)| {
        let (mut c, cd) = coef(m, &k.fac, k.rp, rank_of(k.start_rank), (b.slot + ((i as u32) < b.slot_extra) as u32) as i64);
        if c.is_empty() { c = vec![(0.0, 0.0)]; }
        let hits = (0..k.n_hits).map(|i| c[(c.len() - 1).min(if c.len() > 1 && i == k.n_hits - 1 { 1 } else { 0 })]).collect();
        Skill { id: k.id, el: k.el.clone(), hits, area: k.area, cd, each: k.each, ..Default::default() }
    }).collect();
    (s, loadout)
}

/// battle_sim.coef
fn coef(m: &Model, fac: &Stats, rp: i64, rank: i64, level: i64) -> (Vec<(f64, f64)>, f64) {
    let player = rp == 2010;
    let rc = m.row(rp, if player { rank } else { 1 });
    let r = |k: &str| rc.and_then(|r| r.get(k)).map(|v| v / 10000.0).unwrap_or(1.0);
    let mut out = vec![];
    for i in 1..=2 {
        let a = format!("SkillAttack{i}");
        if let Some(x) = fac.get(&a) {
            let f = format!("SkillFixedAttack{i}");
            let fixed = if player { m.raw(1801, level, &f) * r(&f) * fac.get(&f).copied().unwrap_or(0.0) / 10000.0 } else { 0.0 };
            out.push((x / 10000.0 * r(&a), fixed));
        }
    }
    (out, (fac.get("CD").copied().unwrap_or(0.0) / 10000.0).floor())
}

// ------------------------------------------------------------------ Power (scripts/rating.py)
fn value(m: &Model, props: &Stats, p: &str) -> f64 {
    let v = props.get(p).copied().unwrap_or(0.0);
    if m.rating.cfg[p].float { v / 10000.0 } else { v }
}
/// `es`: the level scale of the props that have one (elements); 1.0 for none.
pub(super) fn rate_by_props(m: &Model, props: &Stats, base: &Stats, only: Option<&[&str]>, es: f64) -> f64 {
    let mut total = 0.0;
    for p in props.keys() {
        let Some(c) = m.rating.cfg.get(p) else { continue };
        if only.is_some_and(|o| !o.contains(&p.as_str())) { continue; }
        let one = match &c.base {
            Some(sb) => { let sb: Vec<&str> = sb.iter().map(|x| x.as_str()).collect(); (c.score * value(m, props, p) * rate_by_props(m, base, &Stats::new(), Some(&sb), es)).trunc() }
            None => (c.score * value(m, props, p)).trunc(),
        };
        total += if es != 1.0 && m.tr.scaled_prop(p) { (one * es).trunc() } else { one };
    }
    total
}
const BASE4: [&str; 4] = ["BaseAttack", "BaseSpeed", "BaseMaxHp", "BaseDefence"];
fn apply_base_rates(m: &Model, props: &Stats) -> Stats {
    let mut out = props.clone();
    for b in BASE4 {
        let rate = format!("{b}Rate");
        if out.get(&rate).copied().unwrap_or(0.0) != 0.0 {
            let v = out.get(b).copied().unwrap_or(0.0);
            let add_v = (v.trunc() * value(m, &out, &rate)).trunc();
            out.insert(b.to_string(), v + add_v);
        }
    }
    out
}
pub(super) fn common_rating(m: &Model, props: &Stats, pure: &Stats, formate: &Stats, es: f64) -> f64 {
    let empty = Stats::new();
    let mut total = 0.0;
    for (sort, base) in [("Base", &empty), ("NonBase", &empty), ("BaseRate", pure), ("BasePercent", formate), ("Advanced", formate)] {
        let sub: Stats = props.iter().filter(|(p, _)| m.rating.cfg.get(*p).is_some_and(|c| c.sort == sort)).map(|(p, v)| (p.clone(), *v)).collect();
        total += rate_by_props(m, &sub, base, None, es);
    }
    total
}

struct Gear<'a> { bless: (i64, i64, i64), ilv: u32, up: u32, main_curve: i64, sec_curve: i64, main: &'a str, sec: Vec<(&'a str, f64)> }
/// Secondary stats that share a piece evenly.
fn even(secs: &str) -> Vec<(&str, f64)> { let n = secs.split('|').count(); secs.split('|').map(|p| (p, 1.0 / n as f64)).collect() }
/// The secondary stats of one piece with the share each has.
fn secs_of(e: &Equip) -> Vec<(&str, f64)> { let n: f64 = e.weights.iter().sum(); e.secs.iter().zip(&e.weights).map(|(p, w)| (p.as_str(), w / n)).collect() }
fn gear_props(m: &Model, g: &Gear, quality: &[&str], with_upgrade: bool) -> Stats {
    let (bless, bm, bs) = g.bless;
    let mut parts = vec![(g.main_curve, g.main, 1.0, bm)];
    for (p, share) in &g.sec { parts.push((g.sec_curve, *p, *share, bs)); }
    let mut out = Stats::new();
    for (cid, p, share, by) in parts {
        let v = m.raw(cid, g.ilv as i64, p) * (1.0 + if bless > 0 { m.raw(by, bless, p) / 10000.0 } else { 0.0 });
        let bonus: f64 = quality.iter().map(|q| m.raw(m.rating.quality[*q], 1, p)).sum::<f64>() / quality.len() as f64;
        let up = if with_upgrade { m.raw(1200, g.up as i64, p) } else { 0.0 };
        add1(&mut out, p, (v * (1.0 + up / 10000.0) * (1.0 + bonus / 10000.0) * share).trunc());
    }
    out
}

/// planner.power: the game's combat rating for this build.
pub fn power(b: &Build) -> f64 { rate(b, None) }

/// Power split by where it comes from (the parts add up to about `power`; for comparing with the in-game screens).
pub fn power_parts(b: &Build) -> Vec<(&'static str, f64)> {
    let mut out = vec![];
    rate(b, Some(&mut out));
    out
}

/// The part of the rating that level, rank and classes alone decide, kept: most questions of a plan differ in something else.
pub(super) struct Ground { pub pure: Stats, pub formate: Stats, pub es: f64, pub x: f64, pub own: [f64; 4] }
pub(super) type GroundKey = (u32, usize, Vec<(String, i64)>, &'static str, bool);
/// Level curve, sub-rank curve, class level curves, Mage class features.
fn ground_parts(m: &Model, level: u32, key: &GroundKey) -> [Stats; 4] {
    let raw_row = |cid: i64, lv: i64| m.row(cid, lv).cloned().unwrap_or_default();
    let mut cls = Stats::new();
    for (p, l) in &key.2 { if let Some(c) = m.prof.get(p) { add(&mut cls, &raw_row(c.0, *l), 1.0); } }
    [raw_row(1, level as i64), raw_row(50, key.1 as i64), cls, m.prof[key.3].1.clone()]
}
pub(super) fn ground(m: &Model, key: GroundKey) -> Rc<Ground> {
    thread_local!(static KEPT: RefCell<HashMap<GroundKey, Rc<Ground>>> = RefCell::new(HashMap::new()));
    if let Some(g) = KEPT.with(|c| c.borrow().get(&key).cloned()) { return g; }
    let now = ground_parts(m, key.0, &key);
    let mut props = Stats::new();
    for x in &now { add(&mut props, x, 1.0); }
    let pure: Stats = props.iter().filter(|(p, _)| m.rating.cfg.get(*p).is_some_and(|c| c.sort == "Base")).map(|(p, v)| (p.clone(), *v)).collect();
    let formate = apply_base_rates(m, &props);
    let es = if key.4 { 1.0 } else { m.tr.score_scale(key.1, key.0) };
    let rank: Stats = now[1].iter().map(|(p, v)| (p.clone(), (v - m.rating.deduct.get(p).copied().unwrap_or(0.0)).max(0.0))).collect();
    let x = rate_by_props(m, &formate, &Stats::new(), Some(&BASE4), es);
    let own = [&now[0], &rank, &now[2], &now[3]].map(|s| common_rating(m, s, &pure, &formate, es));
    let g = Rc::new(Ground { pure, formate, es, x, own });
    KEPT.with(|c| { let mut c = c.borrow_mut(); if c.len() >= 2_000 { c.clear(); } c.insert(key, g.clone()); });
    g
}
/// The skill score base of slots at this level.
fn slot_base(m: &Model, slot: u32, key: &GroundKey, es: f64) -> f64 {
    thread_local!(static KEPT: RefCell<HashMap<(u32, GroundKey), f64>> = RefCell::new(HashMap::new()));
    let key = (slot, key.clone());
    if let Some(x) = KEPT.with(|c| c.borrow().get(&key).copied()) { return x; }
    let mut props = Stats::new();
    for part in ground_parts(m, slot, &key.1) { add(&mut props, &part, 1.0); }
    props.retain(|p, _| m.rating.cfg.get(p).is_some_and(|c| c.battle));
    let x = rate_by_props(m, &apply_base_rates(m, &apply_base_rates(m, &props)), &Stats::new(), Some(&BASE4), es);
    KEPT.with(|c| { let mut c = c.borrow_mut(); if c.len() >= 6_000 { c.clear(); } c.insert(key, x); });
    x
}

/// The worn gear as the rating counts it: (main and secondary stats with upgrades, extra lines, resonance, the first without upgrades if asked).
pub(super) fn gear_side(m: &Model, b: &Build, base: &Ground, want_bare: bool) -> (Stats, Stats, Stats, Stats) {
    let es = base.es;
    let cr = |x: &Stats| common_rating(m, x, &base.pure, &base.formate, es);
    let quality: &[&str] = if m.s_rank { &["Orange"] } else { &["Blue", "Purple"] };
    let (mc, sc, cap) = tier_spec(b.idx);
    let ilv = b.level.min(cap);
    let g = |main, sec| Gear { bless: (0, 0, 0), ilv, up: b.up, main_curve: mc, sec_curve: sc, main, sec: even(sec) };
    let mut gear = vec![g("Attack", "Attack|Speed|ElementMaster"), g("Defence", "MaxHp|Defence|ElementResistance|KongFuResistance"),
        g("MaxHp", "MaxHp|Defence|ElementResistance|KongFuResistance"), g("Speed", "Attack|Speed|ElementMaster|KongFuMaster")];
    // Off-Hand: the slot opens at Apprentice (AU003) but the lowest Mage book in the tables is Elite tier
    if b.idx >= 5 {
        let mut off = g("Attack", "ElementMaster|Speed|Attack");
        if !b.legacy { off.main_curve += 500; off.sec_curve += 500; }
        gear.push(off);
    }
    // a weapon or Off-Hand that is not the Sorcerer's rates with its own stats
    let other: Vec<bool> = (0..gear.len()).map(|i| {
        let (Some(own), Some(sorcerer)) = (m.line_gear.get(&b.line).and_then(|x| x.2.get(&mc)).and_then(|x| x.get(i)), m.tiers[&mc].get(i)) else { return false };
        if (&own.main, &own.secs) == (&sorcerer.main, &sorcerer.secs) { return false; }
        gear[i].main = &own.main;
        gear[i].sec = secs_of(own);
        true
    }).collect();
    for (x, more) in gear.iter_mut().zip(raised(m, b)) { x.up += more as u32; }
    if let (Some(off), Some(x)) = (b.off, gear.get_mut(OFF_HAND)) { x.up = off; }
    // random extra lines of each piece, expected over its pool; upgrades do not raise them
    let mut affix = Stats::new();
    for (i, slot) in b.worn.iter().enumerate().take(gear.len()) {
        let _ = i;
        for x in slot {
            let v = m.quality[x.quality.as_str()];
            let line = |p: &str| m.raw(x.e.oc, x.ilv, p) * (1.0 + if x.bless > 0 { m.raw(x.e.bo, x.bless, p) / 10000.0 } else { 0.0 });
            let rolled = rolled(m, b, x, &|p| { let mut one = Stats::new(); add1(&mut one, p, line(p)); cr(&one) });
            for p in &x.e.pool { add1(&mut affix, p, line(p) * v.1 * v.2 * x.w * rolled / x.e.pool.len() as f64); }
        }
    }
    if !b.legacy && b.worn.is_empty() {
        let (mut lines, mut roll) = (0.0, 0.0);
        for q in quality { lines += m.quality[*q].1 / quality.len() as f64; roll += m.quality[*q].2 / quality.len() as f64; }
        let set = m.tier_of(&b.line, mc);
        for i in 0..gear.len() {
            let Some(e) = set.get(i).or_else(|| set.first()) else { continue };
            for p in &e.pool { add1(&mut affix, p, m.raw(e.oc, ilv as i64, p) * lines * roll / e.pool.len() as f64); }
        }
    }

    let mut gear_up = Stats::new();
    // each slot: the worn pieces weighted by how likely each is, on the slot's own main and secondary stats
    let slot_props_of = |i: usize, x: &Gear, up: bool| -> Stats {
        let Some(slot) = b.worn.get(i) else { return gear_props(m, x, quality, up) };
        let mut out = Stats::new();
        for w in slot {
            let g = Gear { bless: (w.bless, w.e.bm, w.e.bs), ilv: w.ilv as u32, up: x.up, main_curve: w.e.mc, sec_curve: w.e.sc,
                main: if other[i] { &w.e.main } else { x.main }, sec: if other[i] { secs_of(&w.e) } else { x.sec.clone() } };
            add(&mut out, &gear_props(m, &g, &[w.quality.as_str()], up), w.w);
        }
        out
    };
    for (i, x) in gear.iter().enumerate() { add(&mut gear_up, &slot_props_of(i, x, true), 1.0); }
    let mut res = Stats::new();
    for (count, lv, effect) in &m.resonance {
        if gear.iter().filter(|x| x.up >= *lv).count() >= *count { add(&mut res, effect, 1.0); }
    }

    let mut bare = Stats::new();
    if want_bare { for (i, x) in gear.iter().enumerate() { add(&mut bare, &slot_props_of(i, x, false), 1.0); } }
    (gear_up, affix, res, bare)
}
/// The equipped and owned skills as the rating counts them: (by rank, by slot level).
pub(super) fn skill_side(m: &Model, b: &Build, base: &Ground, key: &GroundKey) -> (f64, f64) {
    // skills: 4 active + 4 passive of one rank in slots of one level
    let es = base.es;
    let x_slot = slot_base(m, b.slot, key, es);
    let eff_rank = 1 + skill_bonus(b.level) + (b.pulled / 20) as i64;
    let score = m.rating.rank_factor1 * if b.legacy { m.rating.rank_nums[(eff_rank.max(0) as usize).min(m.rating.rank_nums.len() - 1)] }
        else { slot_rank_num(m, b.pulled as f64, b.gifted) };
    let total_slots = (m.rating.active_slots + m.rating.passive_slots) as f64;
    // slots bought a level ahead of the others score at that level
    let x_next = if b.slot_extra == 0 { x_slot } else { slot_base(m, b.slot + 1, key, es) };
    let mut n = 0;
    let (mut q_sum, mut l_sum) = (0.0, 0.0);
    for slots in [m.rating.active_slots, m.rating.passive_slots] {
        for i in 0..4usize {
            let weight = (if i < slots { 1.0 } else { 0.1 }) / total_slots;
            q_sum += score * weight;
            l_sum += m.rating.level_score * score * if n < b.slot_extra { x_next } else { x_slot } * weight;
            n += 1;
        }
    }

    if !b.legacy && b.skill_up > 0.0 {
        // one equipped slot gains a rank (which skill the statue picks is not in the client: assumed equipped)
        let gain = m.rating.rank_factor1 * slot_rank_gain(m, b.pulled as f64, b.gifted) * b.skill_up / total_slots;
        q_sum += gain;
        l_sum += m.rating.level_score * gain * x_slot;
    }

    // every owned skill counts, the unequipped ones at a tenth (C: CombatRatingCalculateIntent, CalcSkillQualityAttack)
    if !b.legacy {
        let owned: f64 = (0..3).map(|kind| { let (p, r) = skill_rank(m, kind, b.pulled as f64, b.gifted); p * m.prayer_kinds[kind].1 as f64 * rank_num(m, r) }).sum();
        let equipped = total_slots * score / m.rating.rank_factor1;
        let rest = 0.1 * m.rating.rank_factor1 * (owned - equipped).max(0.0) / total_slots;
        q_sum += rest;
        // an unequipped skill carries the lowest slot level (U: the inventory shows every skill at it)
        l_sum += m.rating.level_score * rest * x_slot;
    }
    (q_sum, l_sum)
}
fn rate(b: &Build, mut parts_out: Option<&mut Vec<(&'static str, f64)>>) -> f64 {
    let m = model();
    let (_, _, cap) = tier_spec(b.idx);
    let ilv = b.level.min(cap);
    let class_levels = class_levels(b);

    let mut extra = pet_stats(m, b);
    let (lines, roll) = if m.s_rank { (4.0, 0.975) } else { (2.25, 0.85) };
    for p in ["ElementMaster", "KongFuMaster", "ElementResistance", "KongFuResistance", "WindDamageAdd", "WaterDamageAdd", "FireDamageAdd", "LightDamageAdd", "DarkDamageAdd"] {
        let raw = m.raw(1100, ilv as i64, p);
        if b.legacy && raw != 0.0 { add1(&mut extra, p, raw * lines * roll * 0.5); }
    }
    if b.level >= 10 {
        for (i, n) in b.companions.iter().enumerate() {
            match m.companion_curve.get(n) {
                Some(cid) => if aff_of(b, i) > 0 { if let Some(r) = m.row(*cid, aff_of(b, i) as i64) { add(&mut extra, r, 1.0); } },
                None => if let Some(s) = partner(m, n, aff_of(b, i)) { add(&mut extra, s, 1.0); },
            }
        }
    }
    add(&mut extra, &b.relics, 1.0);
    add(&mut extra, &b.bonus, 1.0);
    for (p, v) in suit_stats(m, &worn_sets(b)) { add1(&mut extra, &p, if m.floats.contains(&p) { v * 10000.0 } else { v }); }

    let key: GroundKey = (b.level, b.idx, class_levels, current_class(b), b.legacy);
    let base = ground(m, key.clone());
    let es = base.es;
    let cr = |x: &Stats| common_rating(m, x, &base.pure, &base.formate, es);

    let (gear_up, affix, res, bare) = gear_side(m, b, &base, parts_out.is_some());
    let x = base.x;
    let pet_skill = if b.legacy { 0.0 } else { pet_skill_rating(m, b, x) };
    let (q_sum, l_sum) = skill_side(m, b, &base, &key);

    if let Some(out) = parts_out.as_deref_mut() {
        let mut pets = pet_stats(m, b);
        let mut suits = Stats::new();
        for (p, v) in suit_stats(m, &worn_sets(b)) { add1(&mut suits, &p, if m.floats.contains(&p) { v * 10000.0 } else { v }); }
        let mut friends = Stats::new();
        if b.level >= 10 {
            for (i, n) in b.companions.iter().enumerate() {
                match m.companion_curve.get(n) {
                    Some(cid) => if aff_of(b, i) > 0 { if let Some(r) = m.row(*cid, aff_of(b, i) as i64) { add(&mut friends, r, 1.0); } },
                    None => if let Some(s) = partner(m, n, aff_of(b, i)) { add(&mut friends, s, 1.0); },
                }
            }
        }
        out.extend([
            ("level, rank and class", base.own.iter().sum()),
            ("gear before upgrades", cr(&bare)),
            ("gear upgrades", cr(&gear_up) - cr(&bare)),
            ("gear extra lines", cr(&affix)),
            ("gear resonance", cr(&res)),
            ("skill quality", (m.rating.rank_score * q_sum * x).trunc()),
            ("skill slot levels", l_sum.trunc()),
            ("Fantomons", cr(&std::mem::take(&mut pets)) + pet_skill),
            ("companions", cr(&friends)),
            ("relics", cr(&b.relics)),
            ("statues, dishes, visage", cr(&b.bonus)),
            ("gear set bonuses", cr(&suits)),
        ]);
    }
    base.own[0] + base.own[1] + base.own[2] + base.own[3] + cr(&gear_up) + cr(&res)
        + (m.rating.rank_score * q_sum * x).trunc() + l_sum.trunc() + cr(&extra) + cr(&affix) + pet_skill
}

// ------------------------------------------------------------------ relics (scripts/progression/relics.py)
const RELIC_STATS: [&str; 27] = ["WindDamageAdd", "WaterDamageAdd", "FireDamageAdd", "LightDamageAdd", "DarkDamageAdd",
    "WindDamageReduce", "WaterDamageReduce", "FireDamageReduce", "LightDamageReduce", "DarkDamageReduce",
    "ElementMaster", "ElementResistance", "KongFuMaster", "KongFuResistance",
    "BaseAttackPercent", "BaseDefencePercent", "BaseMaxHpPercent", "BaseSpeedPercent",
    "CritRatePercent", "CritAvoidPercent", "CritPowerPercent", "BlockPercent", "BlockAvoidPercent", "DmgAddPercent", "DmgReducePercent",
    "MonsterDmgAddScale", "MonsterDmgReduceScale"];
const SUIT_STATS: [&str; 19] = ["Attack", "Defence", "MaxHp", "Speed", "ElementMaster", "ElementResistance", "KongFuMaster", "KongFuResistance",
    "BaseAttackPercent", "BaseDefencePercent", "BaseMaxHpPercent", "BaseSpeedPercent", "CritRatePercent", "CritAvoidPercent", "CritPowerPercent",
    "BlockPercent", "BlockAvoidPercent", "DmgAddPercent", "DmgReducePercent"];
fn quality_curve(q: &str) -> (i64, i64) {
    match q { "Blue" => (4030, 4100), "Purple" => (4031, 4101), "Orange" => (4032, 4102), _ => (4033, 4104) }
}
fn badge_type(id: i64) -> &'static str {
    match id { 301 => "BlueTreasure", 302 => "PurpleTreasure", 303 => "OrangeTreasure",
        // one relic of the colour bought outright (the Mysterious Merchant), not drawn with badges
        99902 => "PurpleRelic", 99903 => "OrangeRelic", 99904 => "GoldRelic", _ => "GoldTreasure" }
}

/// (stats, distinct relics, Bed EXP bonus fraction)
pub type Relics = Rc<(Stats, f64, f64)>;
type RelicKey = (Vec<(i64, i64)>, Vec<i64>, Vec<(i64, i64)>, Option<u32>);

/// Expected relics from badges 301..304, unlocked island maps and Chrono Sand 41400..41403.
pub fn relics(badges: &[(i64, f64)], maps: &[i64], sand: &[(i64, f64)]) -> Relics { relics_cached(badges, maps, sand, None) }

/// The same with the relic level already paid for (the walk spends the sand itself).
pub fn relics_at(badges: &[(i64, f64)], maps: &[i64], level: u32) -> Relics { relics_cached(badges, maps, &[], Some(level)) }

fn relics_cached(badges: &[(i64, f64)], maps: &[i64], sand: &[(i64, f64)], fixed: Option<u32>) -> Relics {
    thread_local!(static CACHE: RefCell<HashMap<RelicKey, Relics>> = RefCell::new(HashMap::new()));
    let mut bkey: Vec<(i64, i64)> = badges.iter().filter(|(_, v)| *v > 0.0).map(|(k, v)| (*k, *v as i64)).collect();
    bkey.sort();
    let mut mkey: Vec<i64> = maps.iter().copied().filter(|m| *m >= 11).collect();
    mkey.sort();
    mkey.dedup();
    let mut skey: Vec<(i64, i64)> = sand.iter().filter(|(_, v)| *v > 0.0).map(|(k, v)| (*k, *v as i64 / 500)).collect();
    skey.sort();
    let key = (bkey, mkey, skey, fixed);
    if let Some(r) = CACHE.with(|c| c.borrow().get(&key).cloned()) { return r; }
    let out = Rc::new(relics_uncached(&key.0, &key.1, sand, fixed));
    CACHE.with(|c| { let mut c = c.borrow_mut(); if c.len() >= 6_000 { c.clear(); } c.insert(key, out.clone()); });
    out
}

fn relics_uncached(badges: &[(i64, i64)], maps: &[i64], sand: &[(i64, f64)], fixed: Option<u32>) -> (Stats, f64, f64) {
    let m = model();
    if badges.is_empty() { return (Stats::new(), 0.0, 0.0); }
    let mut active: Vec<_> = m.pools.iter().filter(|p| maps.contains(&p.map)).collect();
    if active.is_empty() { active = m.pools.iter().take(1).collect(); }
    let n = active.len() as f64;
    let mut draws: HashMap<&str, f64> = HashMap::new();
    for (bid, count) in badges {
        for (q, p) in m.odds.get(badge_type(*bid)).map(|v| v.as_slice()).unwrap_or(&[]) { *draws.entry(q.as_str()).or_insert(0.0) += *count as f64 / m.badges_per_draw.get(bid).copied().unwrap_or(10.0) * p / n; }
    }
    let distinct: Vec<Vec<f64>> = active.iter().map(|pool| pool.q_counts.iter().map(|(q, size)| {
        let d = draws.get(q.as_str()).copied().unwrap_or(0.0);
        if *size <= 0.0 || d <= 0.0 { 0.0 } else { size * (1.0 - (1.0 - 1.0 / size).powf(d)) }
    }).collect()).collect();
    let total: f64 = distinct.iter().flatten().sum();
    // average relic level the earned Chrono Sand pays for
    let mut level = fixed.unwrap_or(1) as i64;
    if total > 0.0 && fixed.is_none() {
        let mut left: HashMap<i64, f64> = sand.iter().copied().collect();
        for (lv, mats) in &m.level_costs {
            let need: Vec<(i64, f64)> = mats.iter().filter(|(k, _)| (41400..=41403).contains(k)).map(|(k, v)| (*k, v * total)).collect();
            if need.is_empty() { continue; }
            if need.iter().all(|(k, v)| left.get(k).copied().unwrap_or(0.0) >= *v) {
                for (k, v) in need { *left.entry(k).or_insert(0.0) -= v; }
                level = *lv as i64;
            } else { break; }
        }
    }
    let share = |p: &str, d: f64| m.prop_share.get(p).copied().unwrap_or(d);
    let (mut stats, mut exp) = (Stats::new(), 0.0);
    for (pool, row) in active.iter().zip(&distinct) {
        for ((q, size), d) in pool.q_counts.iter().zip(row) {
            if *d <= 0.0 { continue; }
            let (rc_id, suit_id) = quality_curve(q);
            let Some(rc) = m.row(rc_id, level).or_else(|| m.row(rc_id, 1)) else { continue };
            for p in FOUR { add1(&mut stats, p, rc.get(p).copied().unwrap_or(0.0) * (d * share(p, 0.25))); }
            for p in RELIC_STATS {
                let s = share(p, 0.0);
                if let Some(v) = rc.get(p) { if s > 0.0 { add1(&mut stats, p, v * (d * s)); } }
            }
            exp += rc.get("AddFinallyAwardExpPercent").copied().unwrap_or(0.0) / 10000.0 * (d * share("AddFinallyAwardExpPercent", 0.05));
            let sets = pool.s_counts.get(q).copied().unwrap_or(0.0);
            if sets > 0.0 {
                if let Some(sc) = m.row(suit_id, 0) {
                    let got = sets * (d / size).powi(4);
                    for p in SUIT_STATS { if let Some(v) = sc.get(p) { add1(&mut stats, p, v * got); } }
                }
            }
        }
    }
    stats.retain(|_, v| *v > 0.0);
    (stats, total, exp)
}

// ------------------------------------------------------------------ fights
type Mon = (Stats, Vec<Skill>, f64);

fn monster(m: &Model, mid: i64, group: i64, level: f64, sub: &str) -> Option<Mon> {
    let g = m.groups.get(&(mid, group))?;
    let lp = *m.role.get(&(g.pg, sub.to_string()))?;
    let row = m.row(lp, level as i64)?;
    let mut stats: Stats = row.iter().map(|(p, v)| (p.clone(), m.scaled(p, *v) * g.factors.get(p).copied().unwrap_or(0.0) / 10000.0)).collect();
    stats.insert("RankScale".into(), m.ranks.iter().find(|r| r.sub == sub).map(|r| r.rank_scale).unwrap_or(1.0));
    for (el, v) in &g.elm { stats.insert(format!("Taken:{el}"), *v); }
    if let Some(p) = m.monster_special.get(&mid) { stats.insert(format!("Weak:{p}"), 1.0); }
    let mut skills = vec![];
    for sid in &g.skills {
        let Some(sk) = m.skills.get(sid) else { continue };
        let (c, cd) = coef(m, &sk.fac, sk.rp, 1, 1);
        let known = c.first().is_some_and(|x| x.0 > 0.0);
        if known || !sk.el.is_empty() {
            skills.push(Skill { id: *sid, el: if sk.el.is_empty() { "None".into() } else { sk.el.clone() },
                hits: if known { vec![c[0]] } else { vec![(0.5, 0.0)] }, area: 1.0, cd, ..Default::default() });
        }
    }
    if skills.is_empty() { skills.push(Skill { el: "None".into(), hits: vec![(0.5, 0.0)], area: 1.0, ..Default::default() }); }
    Some((stats, skills, level))
}

fn stage(sid: i64, level: f64, sub: &str) -> Option<(Vec<Vec<Mon>>, f64)> {
    let m = model();
    let s = m.stages.get(&sid)?;
    let lv = (level + s.add).max(1.0);
    let waves = s.waves.iter().map(|w| w.iter().map(|id| monster(m, *id, s.group, lv, sub)).collect::<Option<Vec<_>>>()).collect::<Option<Vec<_>>>()?;
    Some((waves, s.rounds))
}

/// How hard a stage hits and how much it takes: ATK x HP over its monsters (only to order fights of one region).
pub fn toughness(sid: i64, level: f64, sub: &str) -> f64 {
    let Some((waves, _)) = stage(sid, level, sub) else { return f64::INFINITY };
    let sum = |k: &str| waves.iter().flatten().map(|x| x.0.get(k).copied().unwrap_or(0.0)).sum::<f64>();
    sum("Attack") * sum("MaxHp")
}

/// Order of the major rank of a sub-rank name ("Silver3" and "Silver1" are the same rank).
fn major(m: &Model, sub: &str) -> usize {
    let name = |s: &str| s.trim_end_matches(|c: char| c.is_ascii_digit()).to_string();
    m.ranks.iter().position(|r| name(&r.sub) == name(sub)).unwrap_or(0)
}

/// Damage multiplier from your Power against the stage's recommended Power (T: CalcCombatRatingSuppression). None
/// without a recommended Power, or when your rank is above the monster's. Monsters are not given the mirror of it
/// (unknown: the value comes from the server).
fn power_gap(m: &Model, b: &Build, rcmd: f64, mlevel: f64, msub: &str) -> Option<[f64; 2]> {
    if rcmd <= 0.0 || major(m, &m.ranks[b.idx].sub) > major(m, msub) { return None; }
    let bands = m.gap_bands.get(&(mlevel as i64))?;
    let s = crate::region::suppression(bands, (power(b) - rcmd) / rcmd, m.gap_upper);
    Some([if s > 0.0 { 1.0 + s } else { 1.0 / (1.0 - s) }, 1.0])
}

/// Win rate over `n` seeded fights, or None when the stage cannot be built from the tables.
/// `rcmd`: the region's recommended Power, 0 when it has none.
pub fn fight(b: &Build, acc: &(Stats, Vec<Skill>), sid: i64, mlevel: f64, msub: &str, rcmd: f64, n: usize) -> Option<(f64, f64)> {
    let m = model();
    let (waves, rounds) = stage(sid, mlevel, msub)?;
    let mut rules = crate::battle::Rules::from_json(&m.rules);
    rules.player_rank_scale = m.ranks[b.idx].rank_scale;
    let lv = m.stages.get(&sid).map_or(mlevel, |s| (mlevel + s.add).max(1.0));
    rules.gap = power_gap(m, b, rcmd, lv, msub);
    let run = |a: &(Stats, Vec<Skill>)| crate::region::entrance_fight_rules(&rules, &a.0, &a.1, b.level as f64, &waves, rounds, n, 1.0, false);
    let mut best = run(acc);
    // a hard fight: try each 4-piece set of the tier whose effect the fight model has, keep the best
    if best.0 < 1.0 && b.sets.is_none() && !b.legacy {
        for id in m.suits.get(&tier_spec(b.idx).2).filter(|_| b.idx >= 5).into_iter().flatten() {
            let mut probe = Stats::new();
            crate::game::Game::apply_suit4_prebattle(&mut probe, *id);
            if probe.is_empty() { continue; }
            let got = run(&account(&Build { sets: Some(vec![(*id, 4)]), ..b.clone() }));
            if got.0 > best.0 || (got.0 == best.0 && got.1 > best.1) { best = got; }
        }
    }
    Some(best)
}



#[cfg(test)]
mod bought_relic_tests {
    /// One relic of a colour bought from the Mysterious Merchant is one distinct relic on a single island.
    #[test]
    fn a_bought_relic_is_one_relic() {
        for badge in [99902, 99903, 99904] {
            let got = super::relics(&[(badge, 1.0)], &[11], &[]).1;
            assert!((got - 1.0).abs() < 1e-9, "{badge}: {got}");
        }
    }
}
