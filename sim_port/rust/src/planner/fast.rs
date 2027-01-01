//! The `P2B` question (Power and real stats of an account) answered from kept parts. A plan asks the same evening again and again with
//! one ladder elsewhere: only the part that ladder belongs to is worked out anew, by the same functions as the long way
//! (`combat::power`, `strength::combat_stat_score`), and the parts are added up in the same order, so the answers are equal to the last bit.
use super::{combat::{self, Build, Ground, GroundKey, Worn}, model::{model, Model}, strength::{self, Season}};
use crate::battle::Stats;
use std::{cell::RefCell, collections::HashMap, hash::{BuildHasherDefault, Hash, Hasher}, rc::Rc, sync::{OnceLock, RwLock}};

/// Names of stats a question can hold.
const N: usize = 256;
type Dense = [f64; N];
type Sparse = Vec<(u16, f64)>;

/// What is known of a stat: whether its table values are ten-thousandths, and where it goes in the fight sheet.
#[derive(Clone, Copy)]
struct Info { float: bool, to: To }
#[derive(Clone, Copy)]
enum To { Sheet, Percent(u16), Nowhere }
struct Names { ids: RwLock<HashMap<String, u16>>, info: [OnceLock<Info>; N] }
fn names() -> &'static Names { static S: OnceLock<Names> = OnceLock::new(); S.get_or_init(|| Names { ids: Default::default(), info: [const { OnceLock::new() }; N] }) }
fn id(p: &str) -> u16 {
    thread_local!(static MINE: RefCell<HashMap<String, u16, Quick>> = Default::default());
    if let Some(i) = MINE.with(|c| c.borrow().get(p).copied()) { return i; }
    let s = names(); let had = s.ids.read().unwrap().get(p).copied();
    let i = had.unwrap_or_else(|| { let mut w = s.ids.write().unwrap(); let n = w.len() as u16; assert!((n as usize) < N, "more than {N} stats"); *w.entry(p.to_string()).or_insert(n) });
    if s.info[i as usize].get().is_none() {
        let to = match p.strip_prefix("Base").and_then(|x| x.strip_suffix("Percent")) { Some(stat) => To::Percent(id(stat)), None if !p.starts_with("Base") => To::Sheet, None => To::Nowhere };
        let _ = s.info[i as usize].set(Info { float: model().floats.contains(p), to });
    }
    MINE.with(|c| c.borrow_mut().insert(p.to_string(), i)); i
}
fn info(i: u16) -> Info { *names().info[i as usize].get().unwrap() }
fn sparse(s: &Stats) -> Sparse { s.iter().map(|(p, v)| (id(p), *v)).collect() }
fn plus(a: &mut Dense, b: &Sparse) { for (i, v) in b { a[*i as usize] += v; } }

/// A quick hash for small keys (FxHash).
#[derive(Default)]
pub struct Fx(u64);
impl Fx { fn add(&mut self, x: u64) { self.0 = (self.0.rotate_left(5) ^ x).wrapping_mul(0x517c_c1b7_2722_0a95); } }
impl Hasher for Fx {
    fn finish(&self) -> u64 { self.0.rotate_left(26) }
    fn write(&mut self, b: &[u8]) { for c in b.chunks(8) { let mut x = [0; 8]; x[..c.len()].copy_from_slice(c); self.add(u64::from_le_bytes(x)); } }
    fn write_u8(&mut self, x: u8) { self.add(x as u64) } fn write_u16(&mut self, x: u16) { self.add(x as u64) } fn write_u32(&mut self, x: u32) { self.add(x as u64) } fn write_u64(&mut self, x: u64) { self.add(x) } fn write_usize(&mut self, x: usize) { self.add(x as u64) }
}
pub type Quick = BuildHasherDefault<Fx>;

/// One kind of part: what was worked out, each with a number of its own. Numbers are never used twice on a thread.
struct Shelf<K, V> { had: HashMap<K, (u32, Rc<V>), Quick>, next: u32 }
impl<K, V> Default for Shelf<K, V> { fn default() -> Self { Shelf { had: Default::default(), next: 0 } } }
impl<K: Hash + Eq, V> Shelf<K, V> {
    fn get(&mut self, k: K, most: usize, make: impl FnOnce() -> V) -> (u32, Rc<V>) {
        if let Some(x) = self.had.get(&k) { return x.clone(); }
        if self.had.len() >= most { self.had.clear(); }
        self.next += 1; let x = (self.next, Rc::new(make())); self.had.insert(k, x.clone()); x
    }
}

/// How a stat counts in the combat rating with one level, rank and classes: its score, what its base stats are rated at, is it scaled by level.
struct Rated { i: u16, score: f64, float: bool, by: Option<f64>, scaled: bool }
/// What level, rank and classes alone decide.
struct Base { key: GroundKey, ground: Rc<Ground>, rated: Vec<Rated>, sheet: Box<Dense>, percent: Box<Dense>, raised: [(u16, f64); 4], ref_atk: f64, charms: f64 }
impl Base {
    fn rate(&self, x: &Dense) -> f64 {
        let (mut total, es) = (0.0, self.ground.es);
        for r in &self.rated {
            let v = x[r.i as usize]; if v == 0.0 { continue; } let v = if r.float { v / 10000.0 } else { v };
            let one = match r.by { Some(b) => r.score * v * b, None => r.score * v }.trunc();
            total += if es != 1.0 && r.scaled { (one * es).trunc() } else { one };
        }
        total
    }
}
struct Gear { up: f64, res: f64, affix: f64, sheet: Sparse, sheet_res: Sparse }
struct Friends { rate: Vec<Sparse>, sum: Sparse, curves: Vec<Sparse> }
struct Skills { q: f64, l: f64, rank: f64, el: f64 }
type WornKey = (usize, u32, u32, u32, u32, u32, u32);

/// A question taken apart: the words of a `P2B` line.
#[derive(Clone, Default, PartialEq, Eq, Hash)]
pub struct Question { pub prayers: u32, pub idx: usize, pub level: u32, pub gear: (u32, u32), pub skill: (u32, u32), pub relic: (u32, u32), pub pet_lv: u32, pub aff: u32, pub class: String, pub astral: u32, pub library: u32, pub dish: u32, pub gacha: u32, pub day: u32, pub trees: [u32; 3], pub runs: Vec<(i64, u32)>, pub season: Season }

#[derive(Default)]
struct Parts {
    words: HashMap<String, u32, Quick>, runs: HashMap<Vec<(i64, u32)>, u32, Quick>, maps: HashMap<Vec<i64>, u32, Quick>, classes: Shelf<(u32, u32, u32), (u32, Vec<(String, i64)>)>, sets_of: HashMap<Vec<(String, i64)>, u32, Quick>,
    base: Shelf<(u32, usize, u32, u32), Base>, worn: Shelf<WornKey, Vec<Vec<Worn>>>, cabinet: Shelf<(u32, [u32; 7]), Sparse>, gear: Shelf<(u32, u32, u32, u32, Option<u32>, u32), Gear>,
    gems: Shelf<(u32, u32, Option<u32>, [u32; 8]), Sparse>, astral: Shelf<u32, Sparse>, library: Shelf<u32, Sparse>, dish: Option<Sparse>,
    friends: Shelf<(usize, u32, u32, u64, [(u32, u32); 16], u32, u32), Friends>, pets: Shelf<(u32, u32, u32, u32, Option<(i64, u32)>, [u32; 3], bool), (Sparse, Build)>, pet_skill: Shelf<(u32, u64), f64>,
    skills: Shelf<(u32, u32, u32, u32, u32), Skills>, suits: Shelf<(usize, bool, u32), (Sparse, Sparse)>, ids: Option<Ids>,
}
/// The stats the score reads.
#[derive(Clone, Copy)]
struct Ids([(&'static str, u16); SCORED.len()]);
const SCORED: [&str; 16] = ["Attack", "BaseCritRatePercentValue", "CritRatePercent", "CritRatePercentValue", "CritPowerPercent", "BaseElementResistance", "ElementMaster", "DmgAddPercent", "MonsterDmgAddScale", "Speed",
    "MaxHp", "Defence", "DmgReducePercent", "MonsterDmgReduceScale", "BlockPercent", "BlockValuePercent"];

fn word(words: &mut HashMap<String, u32, Quick>, w: &str) -> u32 { if let Some(i) = words.get(w) { return *i; } let n = words.len() as u32; words.insert(w.to_string(), n); n }

/// Into the fight sheet: Base percentages apart, other Base values not at all.
fn put(s: &mut Dense, percent: &mut Dense, i: u16, v: f64) { match info(i).to { To::Sheet => s[i as usize] += v, To::Percent(stat) => percent[stat as usize] += v, To::Nowhere => {} } }
fn scaled(i: u16, v: f64) -> f64 { if info(i).float { v / 10000.0 } else { v } }

fn base(m: &'static Model, lv: u32, idx: usize, classes: &[(String, i64)], line: &str) -> Base {
    let b = Build { level: lv, idx, classes: classes.to_vec(), line: line.into(), ..strength::bare(idx, lv) };
    let key: GroundKey = (b.level, b.idx, combat::class_levels(&b), combat::current_class(&b), false);
    let ground = combat::ground(m, key.clone()); let none = Stats::new();
    let mut rated: Vec<Rated> = m.rating.cfg.iter().filter_map(|(p, c)| {
        let by = match c.sort.as_str() { "Base" | "NonBase" => &none, "BaseRate" => &ground.pure, "BasePercent" | "Advanced" => &ground.formate, _ => return None };
        Some(Rated { i: id(p), score: c.score, float: c.float, scaled: m.tr.scaled_prop(p), by: c.base.as_ref().map(|sb| { let sb: Vec<&str> = sb.iter().map(|x| x.as_str()).collect(); combat::rate_by_props(m, by, &none, Some(&sb), ground.es) }) })
    }).collect();
    rated.sort_by_key(|r| r.i);
    let (start, percents, raised) = combat::sheet_start(m, &b);
    let (mut sheet, mut percent) = (Box::new([0.0; N]), Box::new([0.0; N]));
    for (p, v) in &start { sheet[id(p) as usize] = *v; } for (p, v) in &percents { percent[id(p) as usize] = *v; }
    let mut four = [(0, 0.0); 4]; for (k, (p, v)) in raised.iter().enumerate() { four[k] = (id(p), *v); }
    Base { ref_atk: strength::ref_attack(idx, lv, line), charms: combat::charms_of(idx), key, ground, rated, sheet, percent, raised: four }
}

/// (Power, real stats) before rounding. `maps`: the islands the relics come from; `relics`: their stats; `line`: the class line.
pub fn answer(q: &Question, maps: &[i64], relics: &Sparse, line: &str) -> (f64, f64) {
    thread_local!(static PARTS: RefCell<Parts> = Default::default());
    PARTS.with(|c| {
        let mut p = c.borrow_mut();
        if p.words.len() > 60_000 || p.runs.len() > 60_000 || p.maps.len() > 20_000 { *p = Parts::default(); }
        p.answer(q, maps, relics, line)
    })
}
/// Relic stats as `answer` takes them.
pub fn relics(s: &Stats) -> Vec<(u16, f64)> { sparse(s) }

impl Parts {
    fn answer(&mut self, q: &Question, maps: &[i64], relics: &Sparse, line: &str) -> (f64, f64) {
        let m = model(); let s = &q.season; let idx = q.idx.min(m.ranks.len().saturating_sub(1)); let (own, lv) = (q.level.max(1), q.level.max(1) + s.player);
        let ln = word(&mut self.words, line); let runs = match self.runs.get(&q.runs) { Some(i) => *i, None => { let n = self.runs.len() as u32; self.runs.insert(q.runs.clone(), n); n } }; let class = word(&mut self.words, &q.class);
        let at = match self.maps.get(maps) { Some(i) => *i, None => { let n = self.maps.len() as u32; self.maps.insert(maps.to_vec(), n); n } };
        let (off, (up, up_extra), (slot, slot_extra)) = strength::slots(q.gear, q.skill, s); let (slot, slot_extra) = (slot.max(1), if slot == 0 { 0 } else { slot_extra });
        // ---- level, rank and classes
        let sets_of = &mut self.sets_of;
        let (_, cls) = self.classes.get((ln, class, q.prayers), 20_000, || { let v = strength::class_levels(line, &q.class, q.prayers); let n = sets_of.len() as u32; (*sets_of.entry(v.clone()).or_insert(n), v) });
        let (bid, base) = self.base.get((lv, idx, cls.0, ln), 400, || base(m, lv, idx, &cls.1, line)); let g = &base.ground;
        // ---- gear
        let over = combat::past_season(m, idx, q.day);
        let (wid, worn) = self.worn.get((idx, own, q.day, at, runs, s.player, ln), 2_000, || combat::expected_worn(m, idx, own, q.day, maps, &q.runs, s.player, line));
        let gear_build = || Build { idx, level: lv, up, up_extra, off, refine: s.refine, worn: worn.to_vec(), classes: cls.1.clone(), line: line.into(), ..Default::default() };
        let (_, gear) = self.gear.get((wid, bid, up, up_extra, off, s.refine), 4_000, || {
            let b = gear_build(); let (gear_up, affix, res, _) = combat::gear_side(m, &b, g, false); let rate = |x: &Stats| combat::common_rating(m, x, &g.pure, &g.formate, g.es);
            Gear { up: rate(&gear_up), res: rate(&res), affix: rate(&affix), sheet: sparse(&combat::gear_stats(m, &b)), sheet_res: sparse(&combat::resonance_scaled(m, &b, if idx >= 5 { 5 } else { 4 })) }
        });
        // ---- statues, library, gems, dishes, cabinet
        let mut bonus = [0.0; N];
        if q.astral > 0 { let a = self.astral.get(q.astral, 2_000, || { let ap = strength::astral_prefix(); sparse(&ap[(q.astral as usize).min(ap.len() - 1)]) }); plus(&mut bonus, &a.1); }
        if q.library > 0 { let a = self.library.get(q.library, 2_000, || sparse(super::guild::glyph_stats(q.library as usize))); plus(&mut bonus, &a.1); }
        if q.level >= m.gems.level {
            // the sockets one after the other, as the long way adds them: whole numbers, so their sum is the same
            let a = self.gems.get((up, up_extra, off, s.gems), 4_000, || { let mut x = Stats::new(); strength::gem_stats(up, up_extra, off, &s.gems, &mut x); sparse(&x) }); plus(&mut bonus, &a.1);
        }
        if q.dish > 0 { let total = q.dish as f64 * 100.0; for (i, share) in self.dish.get_or_insert_with(|| strength::dish_stat_shares().iter().map(|(p, v)| (id(p), *v)).collect()).iter() { bonus[*i as usize] += total * share; } }
        let (_, cab) = self.cabinet.get((wid, s.past), 2_000, || sparse(&strength::cabinet_bonus(idx, over, &worn, maps, &q.runs, &s.past, line))); plus(&mut bonus, &cab);
        // ---- Companions
        let (_, friends) = self.friends.get((q.idx, q.level, at, s.prizes, s.comm, q.aff, ln), 4_000, || {
            let who = strength::companions_of(m, q.idx, q.level, maps, s.prizes);
            let aff = if who.is_empty() { vec![] } else { strength::share_points(q.idx, q.level, &who, &strength::commission_points(&who, &s.comm), q.aff as f64 * m.friend[1].0, line) };
            let (mut rate, mut sum, mut curves) = (vec![], Stats::new(), vec![]);
            for (i, n) in who.iter().enumerate() { let a = aff.get(i).copied().unwrap_or(1); match m.companion_curve.get(n) {
                Some(cid) => if a > 0 { if let Some(r) = m.row(*cid, a as i64) { rate.push(sparse(r)); curves.push(sparse(r)); } },
                None => if let Some(x) = combat::partner(m, n, a) { rate.push(sparse(x)); combat::add(&mut sum, x, 1.0); },
            } }
            Friends { rate, sum: sparse(&sum), curves }
        });
        // ---- Fantomons
        let bless = strength::season_of(idx).filter(|_| s.pet > 0).map(|k| (1351 + k, s.pet));
        let (pid, pets) = self.pets.get((q.pet_lv, q.gacha, s.copies, s.mythic, bless, q.trees, lv >= 10), 4_000, || {
            let tp = strength::tree_prefixes(); let trees = (0..3).map(|t| tp[t][(q.trees[t] as usize).min(tp[t].len().saturating_sub(1))].clone()).collect();
            let b = Build { level: lv, idx, pet_lv: q.pet_lv, pets: strength::pets_of(m, q.pet_lv, q.gacha, s), pet_bless: bless, trees, ..Default::default() }; (sparse(&combat::pet_stats(m, &b)), b)
        });
        let pet_skill = *self.pet_skill.get((pid, g.x.to_bits()), 4_000, || combat::pet_skill_rating(m, &pets.1, g.x)).1;
        // ---- skills
        let (_, skills) = self.skills.get((q.prayers, s.vouchers, slot, slot_extra, bid), 4_000, || {
            let b = Build { level: lv, idx, pulled: q.prayers, gifted: s.vouchers as f64 * m.voucher_shards, slot, slot_extra, ..Default::default() };
            let (a, l) = combat::skill_side(m, &b, g, &base.key); Skills { q: a, l, rank: combat::slot_rank_num(m, b.pulled as f64, b.gifted), el: combat::charm_element(m, &b) }
        });
        let (_, suits) = self.suits.get((idx, q.idx >= 5 && !over, ln), 400, || {
            let b = Build { idx, line: line.into(), sets: if q.idx >= 5 && !over { None } else { Some(vec![]) }, ..Default::default() }; let x = combat::suit_stats(m, &combat::worn_sets(&b));
            (x.iter().map(|(p, v)| (id(p), if m.floats.contains(p) { v * 10000.0 } else { *v })).collect(), sparse(&x))
        });

        // ==== Power
        let mut extra = [0.0; N]; let with_friends = lv >= 10;
        plus(&mut extra, &pets.0); if with_friends { for f in &friends.rate { plus(&mut extra, f); } }
        plus(&mut extra, relics); for (a, b) in extra.iter_mut().zip(&bonus) { *a += b; } plus(&mut extra, &suits.0);
        let power = g.own[0] + g.own[1] + g.own[2] + g.own[3] + gear.up + gear.res + (m.rating.rank_score * skills.q * g.x).trunc() + skills.l.trunc() + base.rate(&extra) + gear.affix + pet_skill;

        // ==== the fight sheet
        let (mut sheet, mut percent) = (*base.sheet, *base.percent);
        for (i, v) in &gear.sheet { put(&mut sheet, &mut percent, *i, *v); }
        for (i, v) in &gear.sheet_res { put(&mut sheet, &mut percent, *i, *v); }
        if with_friends { for (i, v) in &friends.sum { put(&mut sheet, &mut percent, *i, *v); } }
        for (i, v) in bonus.iter().enumerate() { if *v != 0.0 { put(&mut sheet, &mut percent, i as u16, scaled(i as u16, *v)); } }
        for (i, v) in &suits.1 { put(&mut sheet, &mut percent, *i, *v); }
        if with_friends { for f in &friends.curves { for (i, v) in f { put(&mut sheet, &mut percent, *i, scaled(*i, *v)); } } }
        for (i, v) in &pets.0 { put(&mut sheet, &mut percent, *i, scaled(*i, *v)); }
        for (i, v) in relics { put(&mut sheet, &mut percent, *i, scaled(*i, *v)); }
        let ids = *self.ids.get_or_insert_with(|| Ids(SCORED.map(|p| (p, id(p)))));
        sheet[ids.0[6].1 as usize] += skills.el * base.charms;
        for (stat, by) in &base.raised { sheet[*stat as usize] += by * percent[*stat as usize]; percent[*stat as usize] = 0.0; }
        for (x, v) in sheet.iter_mut().zip(&percent) { if *v != 0.0 { *x *= 1.0 + v; } }
        let stat = |p: &str| sheet[ids.0.iter().find(|x| x.0 == p).expect("a stat of SCORED").1 as usize];
        (power, strength::score_of(stat, skills.rank, slot, slot_extra, base.ref_atk))
    }
}
