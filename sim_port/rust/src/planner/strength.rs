//! Power & real grid combat evaluation for the year calculator (scripts/year_calc).
//! One question a line, one answer a line; `.` hands the answers over:
//!   B                                            the relic badges: item:badges a pull, ...
//!   G <members> <last day>                       the guild at each day's end: hall:shop:library:glyph levels, ...
//!   R                                            forget every relic pull
//!   P2B as P2, both answers: <power> <real stats, sqrt(toughness * damage)>
//!   O <cp|combat>                                set objective used by H's relic weight()
//!   K <Huwei|Doushi|Shushi|Xianzhe>              set class line (all 9 tiers) used by P2/P2S/C
//!   H <rank> <level> <maps 11,12> <pulls ...>    relics after so many pulls of each badge in all (keeps earlier picks) -> its number
//!   P <relics> <prayers> <rank> <level> <gear> <skill slots> <relic level>   -> Power
//!   P2  <h> <prayers> <rank> <level> <gear> <skill> <relic> <pet_lv> <comp_aff> <classes> <astral_lv> <lib_lv> <gem_tier> <dish_pts> <pet_gacha> [<day> <tree0> <tree1> <tree2> <runs>] -> Power
//!   PP  <as P2>                                  -> what each part of the account adds to that Power: part:Power, ...
//!   P2S <h> <prayers> <rank> <level> <gear> <skill> <relic> <pet_lv> <comp_aff> <classes> <astral_lv> <lib_lv> <gem_tier> <dish_pts> <pet_gacha> [<day> <tree0> <tree1> <tree2> <runs>] -> CombatScore
//!   C   <h> <prayers> <rank> <level> <gear> <skill> <relic> <pet_lv> <comp_aff> <classes> <astral_lv> <lib_lv> <gem_tier> <dish_pts> <sid> <mlevel> <msub> <rcmd> <server_day> <pet_gacha> [<tree0> <tree1> <tree2> <runs>]
//!       <classes> = <levels of each class of the line, 29,14, or ->@<prayers made by then>;<prayers made when the tutor of the
//!       2nd, 3rd, ... class came in reach, or ->[;<prayers of these paid with Covenite>]: 0,310,-;40 (classes.rs works out the levels from there)
//!       <runs> = Daily Dungeon runs made on each island, 12:14,13:60 (left out: the free ones every day)
//!       -> <power> <ehp> <dps> <win_rate> <req_mult> <pvp_win>
//!   W   <as C>                                   -> <power> <win_rate>: the fight alone, without what a lost one would need
use super::{combat::{self, Build}, grid_gate, model::model};
use crate::{badges, battle::Stats};
use std::collections::HashMap;
use std::io::{BufRead, Write};
use std::sync::OnceLock;

const STEP: f64 = 10_000.0;

pub(super) fn astral_prefix() -> &'static [Stats] {
    static P: OnceLock<Vec<Stats>> = OnceLock::new();
    P.get_or_init(|| {
        let m = model();
        let mut rows: Vec<_> = m.astral_ladder.iter().collect();
        rows.sort_by_key(|r| r.0);
        let mut out = Vec::with_capacity(rows.len() + 1);
        let mut acc = Stats::new();
        out.push(acc.clone());
        let mut cur_lv = 0usize;
        for (lv, _, props) in rows {
            while cur_lv + 1 < *lv as usize {
                out.push(acc.clone());
                cur_lv += 1;
            }
            for (p, v) in props {
                *acc.entry(p.clone()).or_insert(0.0) += *v;
            }
            out.push(acc.clone());
            cur_lv = *lv as usize;
        }
        out
    })
}

pub(super) fn dish_stat_shares() -> &'static Vec<(String, f64)> {
    static D: OnceLock<Vec<(String, f64)>> = OnceLock::new();
    D.get_or_init(|| {
        let m = model();
        let mut sums: HashMap<String, f64> = HashMap::new();
        let mut total = 0.0;
        for d in &m.dishes {
            for (p, v) in &d.props {
                *sums.entry(p.clone()).or_insert(0.0) += *v;
                total += *v;
            }
        }
        if total <= 0.0 {
            return vec![
                ("BaseAttackPercent".into(), 0.25),
                ("BaseDefencePercent".into(), 0.25),
                ("BaseMaxHpPercent".into(), 0.25),
                ("BaseSpeedPercent".into(), 0.25),
            ];
        }
        let mut out: Vec<(String, f64)> = sums.into_iter().map(|(k, v)| (k, v / total)).collect();
        out.sort_by(|a, b| a.0.cmp(&b.0));
        out
    })
}

pub(super) fn tree_prefixes() -> &'static [Vec<Stats>; 3] {
    static TP: OnceLock<[Vec<Stats>; 3]> = OnceLock::new();
    TP.get_or_init(|| {
        let m = model();
        std::array::from_fn(|ti| {
            let mut out = Vec::new();
            let mut acc = Stats::new();
            out.push(acc.clone());
            if let Some(steps) = m.standard_trees.get(ti) {
                for st in steps {
                    combat::add(&mut acc, &st.add, 1.0);
                    out.push(acc.clone());
                }
            }
            out
        })
    })
}

pub(super) fn bare(idx: usize, level: u32) -> Build {
    Build { idx, level, slot: 1, sets: Some(vec![]), pets: Some([0.0; 3]), ..Default::default() }
}

/// Real combat-stat strength score: geometric mean sqrt(EHP * DPS) from actual assembled stats
/// using the exact already-scaled keys produced by `combat::account(b).0` (matching `rules_engine.rs`),
/// multiplied by skill-rank & slot scaling and `sqrt(Speed)` turn-frequency factor.
fn combat_stat_score(b: &Build) -> f64 {
    let m = model();
    let stats = combat::account(b).0;
    let g = |k: &str| stats.get(k).copied().unwrap_or(0.0);
    score_of(g, combat::slot_rank_num(m, b.pulled as f64, b.gifted), b.slot, b.slot_extra, ref_attack(b.idx, b.level, &b.line))
}
/// Reference enemy attack from bare player baseline so raising Attack doesn't shrink Defence value in EHP
pub(super) fn ref_attack(idx: usize, level: u32, line: &str) -> f64 {
    thread_local!(static REF: std::cell::RefCell<HashMap<(usize, u32, String), f64>> = Default::default());
    REF.with(|r| *r.borrow_mut().entry((idx, level, line.to_string())).or_insert_with(||
        combat::account(&Build { line: line.into(), ..bare(idx, level) }).0.get("Attack").copied().unwrap_or(1.0).max(1.0)))
}
/// `combat_stat_score` of a fight sheet: `g` a stat of it, `rank` the skills' score by rank.
pub(super) fn score_of(g: impl Fn(&str) -> f64, rank: f64, slot: u32, slot_extra: u32, ref_atk: f64) -> f64 {
    let atk = g("Attack").max(1.0);
    let crit_base = g("BaseCritRatePercentValue").max(1.0);
    let crit = (0.05 + g("CritRatePercent") + g("CritRatePercentValue") / crit_base).clamp(0.0, 1.0);
    let crit_dmg = g("CritPowerPercent").max(0.3);
    let elem_res = g("BaseElementResistance").max(1.0);
    let elem = (g("ElementMaster") / elem_res).max(0.0);
    let dmg_add = (g("DmgAddPercent") + g("MonsterDmgAddScale")).max(0.0);
    let spd_mult = g("Speed").max(1.0).sqrt();
    // Skill-multiplier scaling from exact table curve combat::slot_rank_num (prayers) + slot level
    let rank_q = rank.max(1.0);
    let slot_mult = 1.0 + (slot.saturating_sub(1) as f64 + slot_extra as f64 / SKILLS as f64) * 0.015;
    let skill_mult = rank_q * slot_mult;
    let dps = atk * (1.0 + crit * crit_dmg) * (1.0 + elem) * (1.0 + dmg_add) * skill_mult * spd_mult;
    let ehp = grid_gate::ehp_of(&g, ref_atk);
    (ehp.max(1.0) * dps.max(1.0)).sqrt()
}

/// Marginal strength a raw unit of each relic stat adds at this level and rank (used to place pulls).
/// Uses `combat_stat_score` when `use_combat` is set (`--objective combat`), else `combat::power`.
pub(crate) fn weights(idx: usize, level: u32, use_combat: bool, line: &str) -> Vec<f64> {
    type Key = (usize, u32, bool, String);
    static KEPT: OnceLock<std::sync::Mutex<HashMap<Key, Vec<f64>>>> = OnceLock::new();
    let (kept, key): (_, Key) = (KEPT.get_or_init(Default::default), (idx, level, use_combat, line.to_string()));
    if let Some(v) = kept.lock().unwrap().get(&key) { return v.clone(); }
    let score = |b: &Build| if use_combat { combat_stat_score(b) } else { combat::power(b) };
    let bare = |idx, level| Build { line: line.into(), ..bare(idx, level) };
    let zero = score(&bare(idx, level));
    let out: Vec<f64> = badges::tables().props.iter().map(|p| (score(&Build { relics: [(p.clone(), STEP)].into_iter().collect(), ..bare(idx, level) }) - zero) / STEP).collect();
    kept.lock().unwrap().insert(key, out.clone());
    out
}

fn appearance_prefix() -> &'static [Stats] {
    static AP: OnceLock<Vec<Stats>> = OnceLock::new();
    AP.get_or_init(|| {
        let m = model();
        let mut out = Vec::with_capacity(m.appearance_attr.len() + 1);
        let mut acc = Stats::new();
        out.push(acc.clone());
        for row in &m.appearance_attr {
            combat::add(&mut acc, row, 1.0);
            out.push(acc.clone());
        }
        out
    })
}

/// A level of slots bought one by one: `12.2` is level 12 with two of the slots at 13 -> (12, 2).
pub(super) fn part_level(w: &str) -> (u32, u32) {
    let (lv, more) = w.split_once('.').unwrap_or((w, "0"));
    (lv.parse().unwrap_or(0), more.parse().unwrap_or(0))
}
/// Two levels one on top of the other, over `slots` slots.
fn on_top(a: (u32, u32), b: (u32, u32), slots: u32) -> (u32, u32) {
    let all = (a.0 + b.0) * slots + a.1 + b.1;
    (all / slots, all % slots)
}
const SKILLS: u32 = 8;
const FOUR: u32 = 4;       // the gear pieces beside the Off-Hand, which comes last when they are raised in turn
const RELICS: u32 = 20;

/// Season Levels of one line: `S:player,gear,skill,relic,Fantomon`, anywhere after the fixed words; none = all 0.
/// Then the Season Level the player ended each past season on, from season 1.
#[derive(Clone, Copy, Default, PartialEq, Eq, Hash)]
pub struct Season { pub player: u32, pub gear: (u32, u32), pub skill: (u32, u32), pub relic: (u32, u32), pub pet: u32, pub past: [u32; 7], pub refine: u32, pub vouchers: u32, pub copies: u32, pub mythic: u32,
    /// affection paid by commissions so far: (island, times 500 points), filled from the front
    pub comm: [(u32, u32); 16],
    /// gems: of the first socket of every piece how many tiers are in, of the second, ... (`J:`; the pieces take turns)
    pub gems: [u32; 8],
    /// Season Levels of the Off-Hand (`O:`), which is bought apart from the other four
    pub off: u32,
    /// picked event prizes held (`N:`): one bit for each of the model's `prizes`
    pub prizes: u64 }

/// The line's words without the season word, and the season.
pub(super) fn split_season(line: &str) -> (Vec<&str>, Season) {
    let mut s = Season::default();
    let mut refine = 0;
    let mut vouchers = 0;
    let (mut copies, mut mythic) = (0, 0);
    let mut comm = [(0, 0); 16];
    let mut gems = [0; 8];
    let (mut off, mut prizes) = (0, 0);
    let words: Vec<&str> = line.split_whitespace().filter(|w| {
        if let Some(n) = w.strip_prefix("F:") { refine = n.parse().unwrap_or(0); return false; }
        if let Some(n) = w.strip_prefix("V:") { vouchers = n.parse().unwrap_or(0); return false; }
        if let Some(n) = w.strip_prefix("O:") { off = n.parse().unwrap_or(0); return false; }
        if let Some(n) = w.strip_prefix("J:") { for (k, x) in n.split(',').enumerate() { gems[k] = x.parse().unwrap_or(0); } return false; }
        if let Some(n) = w.strip_prefix("Y:") { mythic = n.parse().unwrap_or(0); return false; }
        if let Some(n) = w.strip_prefix("N:") { prizes = n.parse().unwrap_or(0); return false; }
        if let Some(n) = w.strip_prefix("L:") { copies = n.parse().unwrap_or(0); return false; }
        if let Some(n) = w.strip_prefix("A:") {
            for (k, x) in n.split(',').enumerate() { let (map, times) = x.split_once('=').expect("A:island=times"); comm[k] = (map.parse().unwrap(), times.parse().unwrap()); }
            return false;
        }
        let Some(x) = w.strip_prefix("S:") else { return true };
        let v: Vec<(u32, u32)> = x.split(',').map(part_level).collect();
        let of = |i: usize| v.get(i).copied().unwrap_or((0, 0));
        let at = |i: usize| of(i).0;
        s = Season { player: at(0), gear: of(1), skill: of(2), relic: of(3), pet: at(4), past: std::array::from_fn(|i| at(5 + i)), refine: 0, vouchers: 0, copies: 0, mythic: 0, comm, gems, off, prizes };
        false
    }).collect();
    s.refine = refine;
    s.vouchers = vouchers;
    s.copies = copies;
    s.mythic = mythic;
    s.comm = comm;
    s.gems = gems;
    s.off = off;
    s.prizes = prizes;
    (words, s)
}

/// The season a rank belongs to, from 0 (T: TbPlayerSubRankInfo, TreasurePropBless 1301.. and PetPropBless 1351..).
pub(super) fn season_of(idx: usize) -> Option<i64> { (idx >= 8).then(|| ((idx as i64 - 8) / 3).min(6)) }

/// The picked event prizes of an `N:` word, with their places in the model's list.
fn held_prizes(bits: u64) -> impl Iterator<Item = (usize, &'static (i64, Option<usize>, Option<String>))> {
    let list: &'static [_] = if bits == 0 { &[] } else { &model().prizes };
    list.iter().enumerate().filter(move |x| bits >> x.0 & 1 == 1)
}

/// What a line says of the relic slots: their level, their Season Level, and the season of the rank.
#[derive(Clone, PartialEq, Eq, Hash, Debug)]
pub struct RelicKey { level: (u32, u32), bless: (u32, u32), season: Option<i64>, prizes: u64 }
pub(crate) fn relic_key(line: &str) -> RelicKey {
    let (w, season) = split_season(line);
    relic_key_of(w.get(3).and_then(|x| x.parse::<f64>().ok()).unwrap_or(0.0) as usize, w.get(7).map_or((0, 0), |x| part_level(x)), &season)
}
pub(crate) fn relic_key_of(idx: usize, level: (u32, u32), season: &Season) -> RelicKey {
    let bless = season_of(idx).map_or((0, 0), |_| season.relic);
    RelicKey { level, bless, season: season_of(idx).filter(|_| bless != (0, 0)),
        prizes: held_prizes(season.prizes).filter(|x| x.1.1.is_some()).map(|x| 1 << x.0).sum() }
}
/// Relic Season Levels multiply what the relics themselves give, each slot by its own, and no set
/// (C: CalcTreasureLevelPartProps, CalcTreasureStarPartProps, GetBlessScaleFactor; CalcTreasureSuitProps has none).
fn bless_factors(season: Option<i64>, level: u32) -> Vec<f64> {
    let by = season.filter(|_| level > 0).and_then(|k| model().row(1301 + k, level as i64));
    badges::tables().props.iter().map(|p| 1.0 + by.and_then(|b| b.get(p)).copied().unwrap_or(0.0) / 10_000.0).collect()
}
/// Expected raw stats of these relics, slot by slot.
pub(crate) fn relic_stats(pulls: &badges::Pulls, k: &RelicKey, weight: &[f64]) -> Stats {
    let at = |more: bool| (k.level.0 + (more && k.level.1 > 0) as u32, bless_factors(k.season, k.bless.0 + (more && k.bless.1 > 0) as u32));
    let named: Vec<usize> = held_prizes(k.prizes).filter_map(|x| x.1.1).collect();
    badges::plan_slots(pulls, &named, &at(false), &at(true), k.level.1.max(k.bless.1).min(RELICS) as usize, weight)
}


/// Equipment Cabinet (BattleFormulaHandler.GetEquipCabinetProp): every season keeps the grades its gear scored. The gear
/// is what expected_worn gives, for past seasons at their last day, top rank and Season Level. A piece scores by its
/// level and season level together (`over`: the season of the player's rank has ended); its gems score nothing yet (T: TbEquipCabinetGemScoreInfo is all 0).
pub(super) fn cabinet_bonus(idx: usize, over: bool, worn: &[Vec<combat::Worn>], open_maps: &[i64], runs: &[(i64, u32)], past: &[u32; 7], class: &str) -> Stats {
    let m = model();
    let mut out = Stats::new();
    let now = m.ranks[idx].era;
    for (rank, cab) in &m.cabinet {
        let of = |r: &super::model::Rank| r.sub.starts_with(rank.as_str());
        let Some(top) = m.ranks.iter().rposition(of) else { continue };
        let era = m.ranks[top].era;
        if era > now { continue; }
        let score = if era == now && !over { cabinet_score(cab, worn) } else {
            let last = m.ranks.get(top + 1).and_then(|r| m.era_start.iter().find(|(k, _)| r.sub.starts_with(k.as_str()))).map_or(0, |(_, d)| d - 1);
            let cap = m.ranks[top].level_limit as i64;
            let then: Vec<(i64, u32)> = runs.iter().copied().filter(|(map, _)| early_dungeons(cap).contains(&(map % 100))).collect();
            // a season that is over keeps its score as long as nothing it is made of changes
            type Key = (usize, Vec<i64>, Vec<(i64, u32)>, u32, String);
            thread_local! { static SCORED: std::cell::RefCell<HashMap<Key, f64>> = Default::default(); }
            let key: Key = (top, open_maps.to_vec(), then, season_of(top).map_or(0, |k| past[k as usize]), class.to_string());
            let had = SCORED.with(|c| c.borrow().get(&key).copied());
            had.unwrap_or_else(|| {
                let x = cabinet_score(cab, &combat::expected_worn(m, top, cap as u32, last, open_maps, &key.2, key.3, class));
                SCORED.with(|c| { let mut c = c.borrow_mut(); if c.len() > 6_000 { c.clear(); } c.insert(key, x); });
                x
            })
        };
        for (need, stat, v) in &cab.grades {
            if score >= *need { *out.entry(stat.clone()).or_insert(0.0) += *v; }
        }
    }
    out
}

/// Islands with a gear dungeon whose pieces are all of level `cap` or lower.
fn early_dungeons(cap: i64) -> std::sync::Arc<Vec<i64>> {
    thread_local! { static KEPT: std::cell::RefCell<HashMap<i64, std::sync::Arc<Vec<i64>>>> = Default::default(); }
    KEPT.with(|c| c.borrow_mut().entry(cap).or_insert_with(|| std::sync::Arc::new(model().gear_dungeons.iter().filter(|d| d.pieces.iter().all(|p| p.level <= cap)).map(|d| d.map).collect())).clone())
}

fn cabinet_score(cab: &super::model::Cabinet, worn: &[Vec<combat::Worn>]) -> f64 {
    worn.iter().flatten().map(|w| cab.piece(&w.quality, w.ilv + w.bless) * w.w).sum()
}

/// Levels of each class held, from the `<classes>` part of a question.
pub(super) fn class_levels(line: &str, state: &str, prayers: u32) -> Vec<(String, i64)> {
    use super::classes::{levels, Held};
    type Key = (String, String, u32);
    thread_local! { static SEEN: std::cell::RefCell<HashMap<Key, Vec<(String, i64)>>> = Default::default(); }
    let key: Key = (line.into(), state.into(), prayers);
    if let Some(v) = SEEN.with(|c| c.borrow().get(&key).cloned()) { return v; }
    let m = model();
    let steps = &m.lines.iter().find(|l| l.0 == line).unwrap_or_else(|| panic!("no class line {line} in the model")).1;
    let (held, open) = state.split_once(';').unwrap_or(("-@0", ""));
    let start = held.split_once('@').filter(|x| x.0 != "-").map(|(lv, at)| Held {
        pulls: at.parse().unwrap_or(0), lv: lv.split(',').filter_map(|x| x.parse().ok()).collect() });
    let (open, premium) = open.split_once(';').unwrap_or((open, "0"));
    let premium = premium.parse::<f64>().unwrap_or(0.0) / prayers.saturating_sub(start.as_ref().map_or(0, |s| s.pulls)).max(1) as f64;
    let open: Vec<Option<u32>> = std::iter::once(None).chain(open.split(',').map(|x| x.parse().ok())).collect();
    let out: Vec<(String, i64)> = steps.iter().zip(levels(steps, start.as_ref(), prayers, premium.clamp(0.0, 1.0), &open)).map(|(s, l)| (s.id.clone(), l as i64)).collect();
    SEEN.with(|c| { let mut c = c.borrow_mut(); if c.len() > 20_000 { c.clear(); } c.insert(key, out.clone()); });
    out
}

/// `combat::partner_worths` of each companion, kept for every thread; what is missing is worked out side by side.
fn worths(idx: usize, level: u32, companions: &[String], top: u32, line: &str) -> Vec<std::sync::Arc<Vec<f64>>> {
    use std::sync::{Arc, RwLock};
    type Kept = HashMap<(usize, u32, String, String), Arc<Vec<f64>>>;
    static WORTH: OnceLock<RwLock<Kept>> = OnceLock::new();
    let kept = WORTH.get_or_init(Default::default);
    let key = |n: &String| (idx, level, n.clone(), line.to_string());
    let missing: Vec<&String> = { let k = kept.read().unwrap(); companions.iter().filter(|n| !k.contains_key(&key(n))).collect() };
    if !missing.is_empty() {
        let one = |n: &String| Arc::new(combat::partner_worths(idx, level, n, top, line));
        let made: Vec<Arc<Vec<f64>>> = if cfg!(target_arch = "wasm32") { missing.iter().map(|n| one(n)).collect() } else {
            std::thread::scope(|s| { let jobs: Vec<_> = missing.iter().map(|n| s.spawn(|| one(n))).collect(); jobs.into_iter().map(|j| j.join().unwrap()).collect() })
        };
        let mut k = kept.write().unwrap();
        for (n, w) in missing.into_iter().zip(made) { k.insert(key(n), w); }
    }
    let k = kept.read().unwrap();
    companions.iter().map(|n| k[&key(n)].clone()).collect()
}

/// The affinity level of each companion when `points` go where one point adds the most Power. Every companion has its
/// own bar (TbNpcFriendshipLevelInfo), and the rank caps its level (SubRankLimit). Liked gifts count as plain ones.
/// `own`: what each has already of its own commissions.
pub(super) fn share_points(idx: usize, level: u32, companions: &[String], own: &[f64], points: f64, line: &str) -> Vec<u32> {
    type Key = (usize, u32, Vec<String>, u64, Vec<u64>, String);
    thread_local! {
        static SHARED: std::cell::RefCell<HashMap<Key, Vec<u32>>> = Default::default();
    }
    let m = model();
    let level = (level / 5 * 5).max(10); // the order hardly moves within five levels
    let key: Key = (idx, level, companions.to_vec(), points.to_bits(), own.iter().map(|x| x.to_bits()).collect(), line.to_string());
    if let Some(v) = SHARED.with(|c| c.borrow().get(&key).cloned()) { return v; }
    let top = m.friend.iter().enumerate()
        .filter(|(_, (_, sub))| m.ranks.iter().position(|r| &r.sub == sub).is_some_and(|x| x <= idx))
        .map(|(i, _)| i + 1).max().unwrap_or(1);
    let exp = |lv: usize| m.friend[lv - 1].0;
    let worth = worths(idx, level, companions, top as u32, line);
    let mut have = own.to_vec();
    let mut lv: Vec<usize> = have.iter().map(|p| (1..=top).rev().find(|l| exp(*l) <= *p).unwrap_or(1)).collect();
    let mut left = points;
    loop {
        let mut best: Option<(f64, usize, usize, f64)> = None;
        for i in 0..lv.len() {
            for to in lv[i] + 1..=top.min(lv[i] + 10) {
                let cost = exp(to) - have[i].max(exp(lv[i]));
                let rate = (worth[i][to] - worth[i][lv[i]]) / cost.max(1.0);
                if cost <= left && rate > best.map_or(0.0, |b| b.0) { best = Some((rate, i, to, cost)); }
            }
        }
        let Some((_, i, to, cost)) = best else { break };
        lv[i] = to;
        have[i] = exp(to);
        left -= cost;
    }
    let out: Vec<u32> = lv.iter().map(|x| *x as u32).collect();
    SHARED.with(|c| { let mut c = c.borrow_mut(); if c.len() > 20_000 { c.clear(); } c.insert(key, out.clone()); });
    out
}

/// Affection each Companion has from the commissions done for it: an island's points are spread as its commissions are dealt
/// (T: TbTaskInfo NpcFriendshipReward, DelegateTaskRefreshWeights).
pub(super) fn commission_points(companions: &[String], comm: &[(u32, u32)]) -> Vec<f64> {
    let mut out = vec![0.0; companions.len()];
    for &(map, times) in comm.iter().filter(|x| x.1 > 0) {
        let groups: Vec<_> = model().commissions.iter().filter(|c| c.map == map as i64).collect();
        let all: f64 = groups.iter().map(|c| c.weight * c.affinity).sum();
        for (name, n) in groups.iter().flat_map(|c| c.partners.iter().map(|(name, n)| (name, n * c.weight))) {
            if let Some(i) = companions.iter().position(|x| x == name) { out[i] += times as f64 * 500.0 * n / all; }
        }
    }
    out
}

/// What the gems in the sockets give. `gems[k]`: tiers put into the (k+1)th socket of the pieces, one piece after the other. A socket
/// counts from the gear level that opens it. Gems come in of every kind alike and merge only with their own, so the kinds share
/// the sockets evenly: each takes the kind that fits it and is worn least so far (`InlayEquipPos`).
pub(super) fn gem_stats(up: u32, up_extra: u32, off: Option<u32>, gems: &[u32; 8], out: &mut Stats) {
    let g = &model().gems;
    static KINDS: OnceLock<Vec<Vec<(u32, usize, bool)>>> = OnceLock::new();  // [socket of a piece][piece]: the level that opens it, the kind in it, is it the Off-Hand
    let kinds = KINDS.get_or_init(|| {
        let mut pieces: Vec<&str> = vec![]; for (s, _) in &g.sockets { if !pieces.contains(&s.as_str()) { pieces.push(s); } }
        let open = |p: &str| { let mut v: Vec<u32> = g.sockets.iter().filter(|x| x.0 == p).map(|x| x.1).collect(); v.sort(); v };
        let (mut worn, sites) = (vec![0u32; g.lines.len()], pieces.iter().map(|p| open(p)).collect::<Vec<_>>());
        (0..sites[0].len()).map(|k| pieces.iter().zip(&sites).map(|(p, at)| {
            let kind = (0..g.lines.len()).filter(|l| g.lines[*l].slots.iter().any(|s| s == p)).min_by_key(|l| worn[*l]).expect("a kind for every piece"); worn[kind] += 1; (at[k], kind, *p == "SecondWeapon") }).collect()).collect()
    });
    for (row, held) in kinds.iter().zip(gems) { if *held == 0 { continue; }
        for (p, (opens, kind, second)) in row.iter().enumerate() {
            let tier = held / row.len() as u32 + (held % row.len() as u32 > p as u32) as u32;
            let at = off.filter(|_| *second).unwrap_or(up + (up_extra > p as u32) as u32);
            if tier == 0 || at < *opens { continue; }
            let tiers = &g.lines[*kind].tiers; for (s, v) in &tiers[(tier as usize).min(tiers.len()) - 1].1 { *out.entry(s.clone()).or_insert(0.0) += *v; }
        }
    }
}

/// The Companions an account has: from the islands reached (from the rank only without any), and their own level gates.
pub(super) fn companions_of(m: &super::model::Model, idx: usize, level: u32, open_maps: &[i64], prizes: u64) -> Vec<String> {
    if level == 0 { return vec![]; }
    let mut names = m.day1_partners.clone();
    // Unlock strictly from reached maps passed by `H` (fallback to rank-derived only if empty)
    let mut maps: Vec<i64> = if !open_maps.is_empty() {
        m.companions.keys().copied().filter(|mid| open_maps.contains(mid)).collect()
    } else {
        let max_map: i64 = match idx {
            0..=1 => 11, 2..=4 => 12, 5..=7 => 13, 8..=10 => 14,
            11..=13 => 17, 14..=16 => 19, 17..=19 => 21, 20..=22 => 23, _ => 25,
        };
        m.companions.keys().copied().filter(|&mid| mid <= max_map).collect()
    };
    maps.sort();
    for mid in maps {
        for (cname, _) in &m.companions[&mid] {
            if !names.contains(cname) {
                names.push(cname.clone());
            }
        }
    }
    // Respect level gate in m.unlock for story/level-locked partners (e.g. Qin Lv 38)
    names.retain(|nm| {
        m.unlock
            .iter()
            .find(|u| u.name == *nm)
            .map_or(true, |u| level >= u.level && (u.map == 0 || open_maps.is_empty() || open_maps.contains(&u.map)))
    });
    names.extend(held_prizes(prizes).filter_map(|x| x.1.2.clone()));
    names
}
/// How many different Fantomons of each quality are expected.
pub(super) fn pets_of(m: &super::model::Model, pet_lv: u32, pet_gacha: u32, season: &Season) -> Option<[f64; 3]> {
    if pet_lv > 0 {
        let (g, [e, l]) = (pet_gacha as f64, m.pet_roll.worth);
        let epic = (1.0 + 2.0 * (1.0 - (-e * g / 3.0).exp())).min(3.0);
        // L: Legendary Fantomons bought as such (the Mysterious Merchant, Summon Crystals) count beside the pulled ones; Y: Mythic ones
        let leg = (5.0 * (1.0 - (-(l * g + season.copies as f64) / 5.0).exp())).min(5.0);
        Some([epic, leg, season.mythic as f64])
    } else {
        Some([0.0; 3])
    }
}
/// Levels of the Off-Hand, the other gear and the skill slots, Season Levels on top.
#[allow(clippy::type_complexity)]
pub(super) fn slots(up: (u32, u32), slot: (u32, u32), season: &Season) -> (Option<u32>, (u32, u32), (u32, u32)) {
    let off = (season.gear != (0, 0) || season.off > 0).then(|| up.0 + season.off);
    let ((up, up_extra), (slot, slot_extra)) = (if off.is_some() { on_top(up, season.gear, FOUR) } else { up }, on_top(slot, season.skill, SKILLS));
    (off, (up, up_extra), (slot, slot_extra))
}

fn full_build(
    relics: Stats,
    prayers: u32,
    idx: usize,
    level: u32,
    up: (u32, u32),
    slot: (u32, u32),
    pet_lv: u32,
    comp_aff: u32,
    class_state: &str,
    astral_lv: u32,
    lib_lv: u32,
    gem_tier: u32,
    dish_count: u32,
    pet_gacha: u32,
    server_day: u32,
    tree_nodes: [u32; 3],
    dungeon_runs: &str,
    open_maps: &[i64],
    class_line: &str,
    season: Season,
) -> Build {
    let m = model();
    // slot and skill season levels go on along the ordinary curves
    // Season Levels open once all five pieces are at the cap of the rank (C: CanUpgradeBlessLevel); then no piece waits for another
    let (off, (up, up_extra), (slot, slot_extra)) = slots(up, slot, &season);
    let mut bonus = Stats::new();
    // Astral Pact permanent bonuses up to `astral_lv` (O(1) prefix lookup)
    if astral_lv > 0 {
        let ap = astral_prefix();
        let row = &ap[(astral_lv as usize).min(ap.len() - 1)];
        for (p, v) in row { *bonus.entry(p.clone()).or_insert(0.0) += *v; }
    }
    // Guild Library: the first `lib_lv` glyph levels in the order guild.rs studies them
    if lib_lv > 0 {
        combat::add(&mut bonus, super::guild::glyph_stats(lib_lv as usize), 1.0);
    }
    if level >= m.gems.level { gem_stats(up, up_extra, off, &season.gems, &mut bonus); }
    // Permanent dish bonuses (`dish_count` = DISH_PTS, 1 unit = +100 raw Base*Percent points = +1% base stat)
    if dish_count > 0 {
        let raw_total = dish_count as f64 * 100.0;
        for (p, share) in dish_stat_shares() {
            *bonus.entry(p.clone()).or_insert(0.0) += raw_total * *share;
        }
    }
    let classes = class_levels(class_line, class_state, prayers);
    let companions = if level > 0 {
        companions_of(m, idx, level, open_maps, season.prizes)
    } else {
        vec![]
    };
    // How many different Fantomons the pulls gave: each is one of its pool (3 Epic, the first one given; 5 Legendary)
    let pets = pets_of(m, pet_lv, pet_gacha, &season);
    // `comp_aff` counts gift points in units of a companion's first affinity level (TbNpcFriendshipLevelInfo).
    let aff = if companions.is_empty() { vec![] } else { share_points(idx, level, &companions, &commission_points(&companions, &season.comm), comp_aff as f64 * m.friend[1].0, class_line) };
    let idx_clamped = idx.min(m.ranks.len().saturating_sub(1));
    let lv_clamped = level.max(1);
    let tp = tree_prefixes();
    let trees: Vec<Stats> = (0..3)
        .map(|ti| {
            let k = (tree_nodes[ti] as usize).min(tp[ti].len().saturating_sub(1));
            tp[ti][k].clone()
        })
        .collect();
    let runs = runs_of(dungeon_runs);
    let over = combat::past_season(m, idx_clamped, server_day);
    let worn = combat::expected_worn(m, idx_clamped, lv_clamped, server_day, open_maps, &runs, season.player, class_line);
    combat::add(&mut bonus, &cabinet_bonus(idx_clamped, over, &worn, open_maps, &runs, &season.past, class_line), 1.0);
    Build {
        idx: idx_clamped,
        level: lv_clamped + season.player,
        refine: season.refine,
        pet_bless: season_of(idx_clamped).filter(|_| season.pet > 0).map(|k| (1351 + k, season.pet)),
        up,
        up_extra,
        off,
        slot: slot.max(1),
        slot_extra: if slot == 0 { 0 } else { slot_extra },
        pulled: prayers,
        gifted: season.vouchers as f64 * m.voucher_shards,
        relics,
        pet_lv,
        pets,
        trees,
        worn,
        aff_lv: 1,
        aff,
        companions,
        classes,
        line: class_line.into(),
        bonus,
        sets: if idx >= 5 && !over { None } else { Some(vec![]) },
        ..Default::default()
    }
}

pub(crate) fn eval_p2_line(
    line: &str,
    held: &[(badges::Pulls, Vec<f64>, Vec<i64>)],
    stats: &HashMap<(usize, RelicKey), Stats>,
    class_line: &str,
    appear_lv: u32,
) -> String {
    let (w, season) = split_season(line);
    let n = |i: usize| w.get(i).and_then(|x| x.parse::<f64>().ok()).unwrap_or(0.0);
    let h = n(1) as usize;
    let l = |i: usize| w.get(i).map_or((0, 0), |x| part_level(x));
    let relics = stats.get(&(h, relic_key(line))).cloned().unwrap_or_default();
    match w.first().copied() {
        Some("P2" | "PP" | "P2S" | "P2B" | "P2X") => {
            let mut b = full_build(
                Stats::new(), n(2) as u32, n(3) as usize, n(4) as u32, l(5), l(6),
                n(8) as u32, n(9) as u32, w.get(10).copied().unwrap_or(""), n(11) as u32, n(12) as u32, n(13) as u32, n(14) as u32,
                n(15) as u32, n(16) as u32, [n(17) as u32, n(18) as u32, n(19) as u32], w.get(20).copied().unwrap_or(""), &held[h].2, class_line, season,
            );
            if appear_lv > 0 {
                let ap = appearance_prefix();
                let row = &ap[(appear_lv as usize).min(ap.len().saturating_sub(1))];
                combat::add(&mut b.bonus, row, 1.0);
            }
            b.relics = relics;
            match w[0] {
                "PP" => combat::power_parts(&b).iter().map(|(k, v)| format!("{}:{v:.0}", k.replace(' ', "_"))).collect::<Vec<_>>().join(" "),
                "P2S" => format!("{:.0}", combat_stat_score(&b)),
                "P2X" => format!("{} {}", combat::power(&b).to_bits(), combat_stat_score(&b).to_bits()),
                "P2B" => format!("{:.0} {:.0}", combat::power(&b), combat_stat_score(&b)),
                _ => format!("{:.0}", combat::power(&b)),
            }
        }
        _ => String::new(),
    }
}

/// Daily Dungeon runs by island, `12:14,13:60`.
fn runs_of(w: &str) -> Vec<(i64, u32)> { w.split(',').filter_map(|x| { let (map, n) = x.split_once(':')?; Some((map.parse().ok()?, n.parse().ok()?)) }).collect() }
/// A `P2B` line taken apart, for `fast::answer`.
pub fn question(line: &str) -> super::fast::Question {
    let (w, season) = split_season(line);
    let n = |i: usize| w.get(i).and_then(|x| x.parse::<f64>().ok()).unwrap_or(0.0) as u32;
    let l = |i: usize| w.get(i).map_or((0, 0), |x| part_level(x));
    super::fast::Question { prayers: n(2), idx: n(3) as usize, level: n(4), gear: l(5), skill: l(6), relic: l(7), pet_lv: n(8), aff: n(9), class: w.get(10).copied().unwrap_or("").into(), astral: n(11), library: n(12), dish: n(14),
        gacha: n(15), day: n(16), trees: [n(17), n(18), n(19)], runs: runs_of(w.get(20).copied().unwrap_or("")), season }
}

fn flush_p2(
    pending: &mut Vec<String>,
    held: &[(badges::Pulls, Vec<f64>, Vec<i64>)],
    stats: &mut HashMap<(usize, RelicKey), Stats>,
    class_line: &str,
    appear_lv: u32,
    out: &mut impl Write,
) -> std::io::Result<()> {
    if pending.is_empty() {
        return Ok(());
    }
    for line in pending.iter() {
        let (w, _) = split_season(line);
        let n = |i: usize| w.get(i).and_then(|x| x.parse::<f64>().ok()).unwrap_or(0.0);
        let (h, relic) = (n(1) as usize, relic_key(line));
        if h < held.len() {
            stats.entry((h, relic.clone())).or_insert_with(|| relic_stats(&held[h].0, &relic, &held[h].1));
        }
    }
    if pending.len() < 16 {
        for line in pending.iter() {
            let s = eval_p2_line(line, held, stats, class_line, appear_lv);
            writeln!(out, "{s}")?;
        }
    } else {
        let n_threads = std::thread::available_parallelism()
            .map(|n| n.get())
            .unwrap_or(4)
            .min(16)
            .min(pending.len());
        let chunk_size = (pending.len() + n_threads - 1) / n_threads;
        let held_ref: &[(badges::Pulls, Vec<f64>, Vec<i64>)] = held;
        let stats_ref: &HashMap<(usize, RelicKey), Stats> = stats;
        let results: Vec<Vec<String>> = std::thread::scope(|sc| {
            let handles: Vec<_> = pending
                .chunks(chunk_size)
                .map(|chunk| {
                    sc.spawn(move || {
                        chunk
                            .iter()
                            .map(|line| eval_p2_line(line, held_ref, stats_ref, class_line, appear_lv))
                            .collect::<Vec<String>>()
                    })
                })
                .collect();
            handles.into_iter().map(|jh| jh.join().expect("p2 worker thread panicked")).collect()
        });
        for chunk in results {
            for s in chunk {
                writeln!(out, "{s}")?;
            }
        }
    }
    pending.clear();
    Ok(())
}

pub fn serve(input: impl BufRead, mut out: impl Write) -> std::io::Result<()> {
    let t = badges::tables();
    let (mut pulls, mut held): (badges::Pulls, Vec<(badges::Pulls, Vec<f64>, Vec<i64>)>) = (vec![], vec![]);
    let mut stats: HashMap<(usize, RelicKey), Stats> = HashMap::new();
    let mut use_combat_obj = false;
    let mut class_line = String::from("Shushi");
    let mut appear_lv: u32 = 0;
    let mut pending_p2: Vec<String> = Vec::new();
    for line in input.lines() {
        let line = line?;
        let (w, season) = split_season(&line);
        let n = |i: usize| w.get(i).and_then(|x| x.parse::<f64>().ok()).unwrap_or(0.0);
        let l = |i: usize| w.get(i).map_or((0, 0), |x| part_level(x));
        if matches!(w.first().copied(), Some("P2" | "PP" | "P2S" | "P2B")) {
            pending_p2.push(line);
            continue;
        }
        flush_p2(&mut pending_p2, &held, &mut stats, &class_line, appear_lv, &mut out)?;
        match w.first().copied() {
            Some("B") => writeln!(out, "{}", t.badges.iter().map(|b| format!("{}:{}", b.item, b.per)).chain(badges::BOUGHT.iter().map(|b| format!("{}:1", b.0))).collect::<Vec<_>>().join(" "))?,
            Some("G") => writeln!(out, "{}", super::guild::run(model(), n(1), n(2) as u32).iter()
                .map(|d| format!("{}:{}:{}:{}", d.hall, d.shop, d.library, d.glyphs)).collect::<Vec<_>>().join(" "))?,
            Some("O") => { use_combat_obj = w.get(1).copied() == Some("combat"); }
            Some("K") => { if let Some(k) = w.get(1) { class_line = (*k).to_string(); } }
            Some("AP") => { appear_lv = n(1) as u32; }
            Some("R") => { pulls.clear(); held.clear(); stats.clear(); grid_gate::clear_eval_cache(); }
            // go on from the relics of an earlier `H` answer, or from none
            Some("J") => { pulls = if w.len() > 1 { held[n(1) as usize].0.clone() } else { vec![] }; }
            Some("H") => {
                let (idx, level) = (n(1) as usize, n(2) as u32);
                let maps: Vec<i64> = w[3].split(',').filter_map(|x| x.parse().ok()).collect();
                let open = badges::open_pools(&maps);
                let weight = weights(idx, level, use_combat_obj, &class_line);
                // Mythic, Legendary, Elemental, Epic, Rare, each pile where it adds the most Power
                for b in [3usize, 2, 4, 1, 0, 7, 6, 5] {
                    loop {
                        let done: u32 = pulls.iter().filter(|x| x.0.badge == b).map(|x| x.1).sum();
                        let left = (n(4 + b) as u32).saturating_sub(done);
                        if left == 0 { break; }
                        if b >= t.badges.len() {
                            let Some(spot) = badges::bought_spot(b, &pulls, &open) else { break };
                            badges::put(&mut pulls, spot, 1);
                            continue;
                        }
                        let k = (left / 4).max(10).min(left);
                        let Some(spot) = badges::plan_choose(&pulls, &vec![], b, k, left.max(100), &open, 10, &weight) else { break };
                        badges::put(&mut pulls, spot, k);
                    }
                }
                held.push((pulls.clone(), weight, maps));
                writeln!(out, "{}", held.len() - 1)?;
            }
            Some("P") => {
                let (h, relic) = (n(1) as usize, relic_key(&line));
                let relics = stats.entry((h, relic.clone())).or_insert_with(|| relic_stats(&held[h].0, &relic, &held[h].1)).clone();
                let b = Build { up: n(5) as u32, slot: n(6) as u32, pulled: n(2) as u32, relics, ..bare(n(3) as usize, n(4) as u32) };
                writeln!(out, "{:.0}", combat::power(&b))?;
            }
            Some(what @ ("C" | "W" | "D")) => {
                let (h, relic) = (n(1) as usize, relic_key(&line));
                let relics = stats.entry((h, relic.clone())).or_insert_with(|| relic_stats(&held[h].0, &relic, &held[h].1)).clone();
                let (sid, mlevel, msub, rcmd, sday) = (n(15) as i64, n(16), w.get(17).copied().unwrap_or("Silver1"), n(18), n(19) as i32);
                // a day below zero: the same day without the duel
                let (duel, sday) = (sday > 0, sday.abs());
                let pet_gacha = n(20) as u32;
                let trees = [n(21) as u32, n(22) as u32, n(23) as u32];
                // the same state played as class line `line`
                let made = |line: &str| full_build(
                    relics.clone(), n(2) as u32, n(3) as usize, n(4) as u32, l(5), l(6),
                    n(8) as u32, n(9) as u32, w.get(10).copied().unwrap_or(""), n(11) as u32, n(12) as u32, n(13) as u32, n(14) as u32,
                    pet_gacha, sday.max(0) as u32, trees, w.get(24).copied().unwrap_or(""), &held[h].2, line, season,
                );
                let b = made(&class_line);
                if what == "D" {          // a Daily Dungeon: `sid` is the island + 100 x tier, a recommended Power of 1 means the Hard run
                    let run = format!("{sid}{}", if rcmd > 0.0 { " Hard" } else { "" });
                    let mut team = vec![b];
                    team.extend(model().lines.iter().filter(|l| l.0 != class_line).map(|l| made(&l.0)));
                    if n(19) < 0.0 { writeln!(out, "{}", grid_gate::dungeon_won(&team, &run, 6) as u8)?; }
                    else { let e = grid_gate::eval_dungeon(&team, &run, 6); writeln!(out, "{} {} {}", e.cleared, e.hp_left, e.rooms)?; }
                    continue;
                }
                if what == "W" {
                    writeln!(out, "{}", grid_gate::pve_won(&b, sid, mlevel, msub, rcmd, 6) as u8)?;
                    continue;
                }
                let power = combat::power(&b);
                let ev = if sid > 0 {
                    grid_gate::eval_pve_cached(&b, sid, mlevel, msub, rcmd, 6)
                } else {
                    grid_gate::GridEval::default()
                };
                let req_mult = if sid > 0 && ev.win_rate < 0.5 {
                    grid_gate::required_power_mult(&b, sid, mlevel, msub, rcmd)
                } else {
                    1.0
                };
                let pvp_win = if duel {
                    let peer = full_build(
                        Stats::new(), n(2) as u32, n(3) as usize, n(4) as u32, l(5), l(6),
                        n(8) as u32, n(9) as u32, w.get(10).copied().unwrap_or(""), 0, 0, n(13) as u32, 0, 0,
                        sday.max(0) as u32, [0, 0, 0], "", &held[h].2, &class_line, season,
                    );
                    grid_gate::eval_pvp_duel(&b, &peer, sday, 6)
                } else {
                    0.0
                };
                writeln!(out, "{power:.0} {:.0} {:.0} {:.4} {:.4} {:.4}", ev.ehp, ev.dps, ev.win_rate, req_mult, pvp_win)?;
            }
            Some(".") => out.flush()?,
            _ => {}
        }
    }
    flush_p2(&mut pending_p2, &held, &mut stats, &class_line, appear_lv, &mut out)?;
    out.flush()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn refinement_adds_power_only_to_the_running_seasons_gear() {
        // rank 8 is season 1 (no Refinement), 11 and 13 season 2; 40 runs a day of the island's dungeon
        let line = |idx: u32, f: &str| format!("P2 0 2000 {idx} 120 110 100 10 100 100 29,14@2000 0 0 0 0 100 100 0 0 0 11:2,12:2,13:2,14:2{f}");
        let mut lines = vec!["H 11 120 11,12,13,14 40 40 40 40 40".to_string()];
        for idx in [8, 11, 13] { for f in ["", " F:50", " F:500"] { lines.push(line(idx, f)); } }
        let mut out = vec![];
        serve(std::io::Cursor::new(lines.join("\n") + "\n.\n"), &mut out).unwrap();
        let v: Vec<f64> = String::from_utf8(out).unwrap().lines().skip(1).map(|x| x.trim().parse().unwrap()).collect();
        assert_eq!((v[0], v[0]), (v[1], v[2]), "season 1 gear cannot be refined");
        assert!(v[4] > v[3] && v[5] > v[4], "{v:?}");
        assert!(v[7] > v[6] && v[8] > v[7], "{v:?}");
        assert!(v[8] < v[6] * 1.25, "{v:?}");
    }

    #[test]
    fn a_rank_left_behind_loses_its_season() {
        let m = model();
        let at = |sub: &str| m.ranks.iter().position(|r| r.sub == sub).unwrap();
        let idx = at("Gold3");
        let last = m.era_start["Saint"] - 1;
        assert!(!combat::past_season(m, idx, last) && combat::past_season(m, idx, last + 1) && !combat::past_season(m, at("Saint1"), last + 1) && !combat::past_season(m, idx, 0));
        let bless = |day: u32| combat::expected_worn(m, idx, 130, day, &[12, 13, 14], &[(414, 60)], 0, "Shushi").iter().flatten().map(|w| w.bless).sum::<i64>();
        assert!(bless(last) > 0 && bless(last + 1) == 0);
    }

    #[test]
    fn a_season_keeps_only_the_grades_its_gear_scored() {
        let cab = &model().cabinet["Silver"];
        let top = cab.grades.iter().map(|g| g.0).fold(0.0, f64::max);
        let mythic = |ilv: i64| 5.0 * cab.piece("Gold", ilv);
        assert!(mythic(100) > 0.0 && mythic(100) < top, "{} of {top}", mythic(100));
        assert!(mythic(100) > 5.0 * cab.piece("Purple", 100));
        // nothing before the first season, and never less with more dungeon runs
        let m = model();
        let at = |sub: &str| m.ranks.iter().position(|r| r.sub == sub).unwrap();
        assert!(cabinet_bonus(at("Bronze3"), false, &[], &[], &[], &[0; 7], "Shushi").is_empty());
        let score = |n: u32| cabinet_score(cab, &combat::expected_worn(m, at("Silver3"), 100, 46, &[12, 13], &[(13, n)], 0, "Shushi"));
        assert!(score(40) > score(1));
        // season levels on the pieces count: five Mythics of the last season 2 tier (130 + 120) are 17,350, grade SS, and
        // stay after the season; without them the same five are 5,750, grade C
        let gold = &m.cabinet["Gold"];
        assert_eq!((5.0 * gold.piece("Gold", 250), 5.0 * gold.piece("Gold", 130)), (17350.0, 5750.0));
        assert_eq!(gold.piece("Gold", 9999), gold.piece("Gold", 360));
        let kept = |map: i64| cabinet_bonus(at("Saint1"), false, &[], &[12, 13, 14], &[(map, 60)], &[0; 7], "Shushi");
        let stat = |b: &Stats, k: &str| b.get(k).copied().unwrap_or(0.0);
        assert_eq!(stat(&kept(414), "BaseSpeedPercent") - stat(&kept(14), "BaseSpeedPercent"), 500.0);
        assert!(stat(&kept(414), "DmgReducePercent") > stat(&kept(14), "DmgReducePercent"));
        // so do those the Bed dropped at the Season Level the season ended on
        let bed = cabinet_bonus(at("Saint1"), false, &[], &[12, 13, 14], &[(14, 60)], &[0, 47, 0, 0, 0, 0, 0], "Shushi");
        assert!(stat(&bed, "BaseSpeedPercent") > stat(&kept(14), "BaseSpeedPercent"));
    }

    #[test]
    fn the_last_two_seasons_have_their_own_gear() {
        let m = model();
        let at = |sub: &str| m.ranks.iter().position(|r| r.sub == sub).unwrap();
        for class in ["Huwei", "Doushi", "Shushi", "Xianzhe"] {
            for r in &m.ranks[1..=at("Godtouched2_3")] { assert!(m.bed_gear(class, &r.sub).is_some_and(|x| !x.is_empty()), "{class} {}", r.sub); }
            for (sub, cap, day, map) in [("Angel3", 220, 415, 21), ("Godtouched1_3", 250, 516, 23), ("Godtouched2_3", 280, 617, 25)] {
                let worn = combat::expected_worn(m, at(sub), cap, day, &[map], &[(map, 0)], 0, class);
                let own: f64 = worn.iter().flatten().filter(|w| w.ilv == cap as i64).map(|w| w.w).sum();
                assert!(own > 4.5, "{class} {sub}: {own}");
            }
        }
        // the plain stats of the season tier: its curves are in the model
        for cid in [1018, 1518, 1068, 1568] { assert!(m.row(cid, 280).is_some_and(|r| !r.is_empty()), "curve {cid}"); }
    }

    /// One slot after the other goes from a level to the next: every step adds Power, and the last one ends on the whole level.
    #[test]
    fn slots_lead_from_one_level_to_the_next() {
        let line = |gear: &str, skill: &str, relic: &str, s: &str| format!("P2 0 2000 13 130 {gear} {skill} {relic} 100 100 29,14@2000 0 0 0 0 100 100 0 0 0 11:2,12:2,13:2,14:2 S:{s}");
        let mut lines = vec!["H 13 130 11,12,13,14 400 300 200 40 40".to_string()];
        let steps = |n: u32, lv: u32| (0..=n).map(move |k| if k == 0 { format!("{lv}") } else if k == n { format!("{}", lv + 1) } else { format!("{lv}.{k}") });
        for g in steps(5, 110) { lines.push(line(&g, "100", "10", "0")); }
        for g in steps(8, 100) { lines.push(line("110", &g, "10", "0")); }
        for g in steps(20, 10) { lines.push(line("110", "100", &g, "0")); }
        for g in steps(20, 3) { lines.push(line("110", "100", "10", &format!("10,0,0,{g}"))); }
        for g in steps(4, 7) { lines.push(line("110", "100", "10", &format!("10,{g},0,0"))); }
        let mut out = vec![];
        serve(std::io::Cursor::new(lines.join("\n") + "\n.\n"), &mut out).unwrap();
        let v: Vec<f64> = String::from_utf8(out).unwrap().lines().skip(1).map(|x| x.trim().parse().unwrap()).collect();
        let mut at = 0;
        for n in [5, 8, 20, 20, 4] {
            let part = &v[at..=at + n];
            assert!(part.windows(2).all(|x| x[1] > x[0]), "{part:?}");
            let most = part.windows(2).map(|x| x[1] - x[0]).fold(0.0, f64::max);
            assert!(part[n] - part[n - 1] <= most + 1.0, "{part:?}");
            at += n + 1;
        }
    }

    #[test]
    fn more_dungeon_runs_wear_more_mythic() {
        let m = model();
        let idx = m.ranks.iter().position(|r| r.sub == "Silver3").unwrap();
        let mythic = |n: u32| -> f64 { combat::expected_worn(m, idx, 100, 40, &[12, 13], &[(13, n)], 0, "Shushi").iter().flatten().filter(|w| w.quality == "Gold").map(|w| w.w).sum() };
        assert_eq!(mythic(0), 0.0);
        assert!(mythic(10) > 0.0 && mythic(40) > mythic(10));
    }

    #[test]
    fn season_levels_multiply_relics_fantomons_and_dropped_gear() {
        let m = model();
        let (words, s) = split_season("P2 0 1 12:3 S:47,5,6,15,70,25");
        assert_eq!((words.len(), s.player, s.gear, s.skill, s.relic, s.pet, s.past[0], s.past[1]), (4, 47, (5, 0), (6, 0), (15, 0), 70, 25, 0));
        // season 2: 15 relic levels are +2,057.15%
        let at = badges::tables().props.iter().position(|p| p == "Attack").unwrap();
        assert!((bless_factors(season_of(13), 15)[at] * 100.0 - 2157.15).abs() < 1e-6);
        // gear the Bed drops at Season Level 47 of season 2 is season level 95 to 99, and is what gets worn
        let idx = m.ranks.iter().position(|r| r.sub == "Gold3").unwrap();
        let worn = |s: u32| combat::expected_worn(m, idx, 130, 100, &[12, 13, 14], &[(14, 60)], s, "Shushi");
        assert!(worn(0).iter().flatten().all(|w| w.bless == 0));
        // a run in a tier behind a Power gate drops its fixed season level (120 in the last one of season 2)
        let tier = |n: i64| combat::expected_worn(m, idx, 130, 100, &[12, 13, 14], &[(14 + 100 * n, 60)], 47, "Shushi");
        for slot in tier(4) { assert!(slot.iter().filter(|w| w.bless == 120).map(|w| w.w).sum::<f64>() > 0.9); }
        assert!(tier(1).iter().flatten().all(|w| w.bless != 120));
        // the season over, it is a plain Mythic again
        let next = m.ranks.iter().position(|r| r.sub == "Saint1").unwrap();
        assert!(combat::expected_worn(m, next, 131, 114, &[12, 13, 14], &[(414, 60)], 0, "Shushi").iter().flatten().all(|w| w.bless == 0));
        for slot in worn(47) { assert!(slot.iter().filter(|w| w.bless == 97).map(|w| w.w).sum::<f64>() > 0.9); }
    }
}
