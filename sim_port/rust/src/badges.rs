//! Where relic badges should go: which region to pull in, with which badge, and when to move on.
//!
//! Tables: data/relic_pulls.json (scripts/export_relic_pulls.py). Rules: notes/facts.md RF005, RF006, RF009, B013, LM015.
//!   - 10 badges a pull. A pull gives a whole relic or shards of one relic of the region's pool; a duplicate relic turns
//!     into its own shards. Guarantees belong to the badge, not to the region, so moving on loses nothing.
//!   - Stars are bought with shards of that relic. Shards past 5 stars dismantle 3:1 into universal shards, which buy star 6.
//!   - Levels belong to the 20 slots (4 per element). A slotted relic uses its slot's level and counts 20% more; the others
//!     use the lowest slot level of their element. Slotting is free, so the best four are always slotted.
//!   - Sets count owned relics, slotted or not. Some sets have pieces in two regions.
//! The state of a pool after n pulls is held as chances (`Dist`), simulated; everything after that is arithmetic.
use crate::json::{parse, Json};
use std::sync::OnceLock;

pub const ELEMENTS: [&str; 5] = ["Wind", "Water", "Fire", "Light", "Dark"];
pub const QUALITIES: [&str; 4] = ["Rare", "Epic", "Legendary", "Mythic"];
const STAR3: usize = 3;

#[derive(Clone, Debug)]
pub struct Draw { pub piece: bool, pub q: usize, pub weight: f64, pub pity: u32, pub count: i32 }
pub struct Badge { pub item: i64, pub name: String, pub per: f64, pub first: Option<usize>, pub draws: Vec<Draw>, pub element: bool }
pub struct Pool { pub id: i64, pub map: i64, pub island: String, pub name: String, pub needs: Vec<i64>, pub relics: Vec<usize>, pub by_q: [Vec<usize>; 4], sets: Vec<(usize, Vec<usize>)> }
pub struct Relic { pub id: i64, pub name: String, pub q: usize, pub e: usize, curve: usize, pub main: usize, pub star: usize, pub pool: Option<usize> }
pub struct Set { pub id: i64, pub name: String, pub pieces: Vec<usize>, pub steps: Vec<Vec<(usize, f64)>>, parts: Vec<Option<usize>> }
pub struct Tables {
    pub props: Vec<String>, pub float: Vec<bool>, pub power: Vec<(f64, Vec<String>)>, pub base_power: Vec<(String, f64)>,
    curves: Vec<Vec<Vec<f64>>>, stars: Vec<Vec<f64>>, pub slot_add: f64,
    pub pools: Vec<Pool>, pub relics: Vec<Relic>, pub sets: Vec<Set>, pub cost: Vec<Vec<i32>>, pub universal: Vec<(i32, i32, i64)>,
    pub badges: Vec<Badge>, pub published: Vec<Vec<(bool, usize, f64)>>, pub levels: Vec<(i64, Vec<(i64, f64)>)>,
    /// highest slot level per sub-rank (TbSystemLevelLimitInfo)
    pub caps: Vec<(String, u32)>,
}

pub fn tables() -> &'static Tables {
    static T: OnceLock<Tables> = OnceLock::new();
    T.get_or_init(load)
}

fn load() -> Tables {
    let d = parse(include_str!("../../data/relic_pulls.json"));
    let n = |j: &Json| j.f() as usize;
    let nums = |j: &Json| j.arr().iter().map(|x| x.f()).collect::<Vec<f64>>();
    let strs = |j: &Json| j.arr().iter().map(|x| x.s().to_string()).collect::<Vec<String>>();
    let props = strs(d.get("props"));
    let pi = |p: &str| props.iter().position(|x| x == p).expect("relic stat");
    let curve_ids: Vec<&String> = d.get("curves").obj().iter().map(|x| &x.0).collect();
    let mut relics: Vec<Relic> = d.get("relics").arr().iter().map(|r| {
        let a = r.arr();
        let c = (a[4].f() as i64).to_string();
        Relic { id: a[0].f() as i64, name: a[1].s().into(), q: n(&a[2]), e: n(&a[3]), curve: curve_ids.iter().position(|x| **x == c).expect("curve"), main: pi(a[5].s()), star: pi(a[6].s()), pool: None }
    }).collect();
    let index: std::collections::HashMap<i64, usize> = relics.iter().enumerate().map(|(i, r)| (r.id, i)).collect();
    let mut pools: Vec<Pool> = d.get("pools").arr().iter().enumerate().map(|(k, p)| {
        let ids: Vec<usize> = p.get("relics").arr().iter().map(|x| index[&(x.f() as i64)]).collect();
        let mut by_q: [Vec<usize>; 4] = Default::default();
        for (l, i) in ids.iter().enumerate() { relics[*i].pool = Some(k); by_q[relics[*i].q].push(l); }
        Pool { id: p.get("id").f() as i64, map: p.get("map").f() as i64, island: p.get("island").s().into(), name: p.get("name").s().into(),
            needs: p.get("needs").arr().iter().map(|x| x.f() as i64).collect(), relics: ids, by_q, sets: vec![] }
    }).collect();
    let sets: Vec<Set> = d.get("sets").arr().iter().enumerate().map(|(si, s)| {
        let a = s.arr();
        let pieces: Vec<usize> = a[2].arr().iter().map(|x| index[&(x.f() as i64)]).collect();
        let mut parts: Vec<Option<usize>> = pieces.iter().map(|i| relics[*i].pool).collect();
        parts.sort();
        parts.dedup();
        for p in parts.iter().flatten() {
            let local = pieces.iter().filter_map(|i| pools[*p].relics.iter().position(|x| x == i)).collect();
            pools[*p].sets.push((si, local));
        }
        Set { id: a[0].f() as i64, name: a[1].s().into(), pieces, parts, steps: a[3].arr().iter().map(|z| z.arr().iter().map(|x| (n(&x.arr()[0]), x.arr()[1].f())).collect()).collect() }
    }).collect();
    let badges = d.get("badges").arr().iter().map(|b| Badge {
        item: b.get("item").f() as i64, name: b.get("name").s().into(), per: b.get("per").f(), element: b.get("element").b(),
        first: Some(b.get("first").f()).filter(|x| *x >= 0.0).map(|x| x as usize),
        draws: b.get("draws").arr().iter().map(|x| { let a = x.arr(); Draw { piece: a[0].b(), q: n(&a[1]), weight: a[2].f(), pity: a[3].f() as u32, count: a[4].f() as i32 } }).collect(),
    }).collect();
    Tables {
        float: d.get("float").arr().iter().map(|x| x.b()).collect(),
        power: d.get("power").arr().iter().map(|x| (x.arr()[0].f(), strs(&x.arr()[1]))).collect(),
        base_power: d.get("base_power").arr().iter().map(|x| (x.arr()[0].s().to_string(), x.arr()[1].f())).collect(),
        curves: d.get("curves").obj().iter().map(|c| c.1.arr().iter().map(nums).collect()).collect(),
        stars: d.get("stars").arr().iter().map(|r| r.arr().iter().map(|x| x.f() / 10000.0).collect()).collect(),
        slot_add: d.get("slot_add").f(), cost: d.get("cost").arr().iter().map(|r| r.arr().iter().map(|x| x.f() as i32).collect()).collect(),
        universal: d.get("universal").arr().iter().map(|x| (x.arr()[0].i(), x.arr()[1].i(), x.arr()[2].f() as i64)).collect(),
        published: d.get("published").arr().iter().map(|o| o.obj().iter().map(|(k, v)| (k.starts_with('1'), k[1..].parse().unwrap(), v.f())).collect()).collect(),
        levels: d.get("levels").arr().iter().map(|x| (x.arr()[0].f() as i64, x.arr()[1].obj().iter().map(|(k, v)| (k.parse().unwrap(), v.f())).collect())).collect(),
        caps: d.get("caps").obj().iter().map(|(k, v)| (k.clone(), v.f() as u32)).collect(),
        props, pools, relics, sets, badges,
    }
}

/// The pools that can be drawn from with these islands open. An island's second and third pool open 30 to 60 days after its season
/// begins (T: TbTreasureGachaInfo.Condition): `maps` names such a pool below zero (-42) from that day on.
pub fn open_pools(maps: &[i64]) -> Vec<usize> {
    let t = tables();
    (0..t.pools.len()).filter(|p| { let p = &t.pools[*p]; maps.contains(&p.map) && (p.needs.is_empty() || maps.contains(&-p.id)) }).collect()
}

/// Relics bought outright from the Mysterious Merchant, after the badges: (item number of the planner's own, Epic, Legendary, Mythic).
pub const BOUGHT: [(i64, usize); 3] = [(99902, 1), (99903, 2), (99904, 3)];

/// Where the next bought relic comes from: any relic of its colour of the open islands, each as likely (T: TbRandomRewardInfo
/// 51201 to 51203, C: RandomItemRangeTreasureGachaSelector), so the island furthest behind its share.
pub fn bought_spot(badge: usize, pulls: &[(Spot, u32)], open: &[usize]) -> Option<Spot> {
    let t = tables();
    let q = BOUGHT[badge - t.badges.len()].1;
    let size = |p: usize| t.pools[p].by_q[q].len() as f64;
    let had = |p: Option<usize>| pulls.iter().filter(|x| x.0.badge == badge && p.is_none_or(|p| x.0.pool == p)).map(|x| x.1 as f64).sum::<f64>();
    let (all, next) = (open.iter().map(|p| size(*p)).sum::<f64>(), had(None) + 1.0);
    let behind = |p: usize| next * size(p) / all - had(Some(p));
    open.iter().copied().filter(|p| size(*p) > 0.0).max_by(|a, b| behind(*a).total_cmp(&behind(*b))).map(|pool| Spot { badge, pool, element: None })
}

impl Tables {
    pub fn badge(&self, item: i64) -> Option<usize> { self.badges.iter().position(|b| b.item == item) }
    pub fn slot_cap(&self, sub: &str) -> Option<u32> { self.caps.iter().find(|c| c.0 == sub).map(|c| c.1) }
    pub fn relic(&self, id: i64) -> Option<usize> { self.relics.iter().position(|r| r.id == id) }
    fn stat(&self, r: &Relic, level: u32, p: usize) -> f64 { let c = &self.curves[r.curve]; c[(level.max(1) as usize - 1).min(c.len() - 1)][p] }
}

// ------------------------------------------------------------------ random numbers
#[derive(Clone)]
pub struct Rng(u64);
impl Rng {
    pub fn new(seed: u64) -> Rng { Rng(seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ 0xD1B5_4A32_D192_ED03) }
    fn next(&mut self) -> u64 { self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15); let mut z = self.0; z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9); z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB); z ^ (z >> 31) }
    fn unit(&mut self) -> f64 { (self.next() >> 11) as f64 / (1u64 << 53) as f64 }
    fn below(&mut self, n: usize) -> usize { ((self.next() >> 32) * n as u64 >> 32) as usize }
}

// ------------------------------------------------------------------ one badge's draws
/// Pulls since the last relic of each guaranteed quality (in the badge's own order), and whether the first pull ever is still to come.
#[derive(Clone, Debug)]
pub struct Luck { pub since: Vec<u32>, pub first: bool }
impl Luck {
    pub fn fresh(b: &Badge) -> Luck { Luck { since: vec![0; b.draws.len()], first: b.first.is_some() } }
    /// the draw the guarantees force on the next pull, if any
    fn forced(&self, b: &Badge) -> Option<usize> {
        if self.first { if let Some(f) = b.first { return Some(f); } }
        (0..b.draws.len()).filter(|k| b.draws[*k].pity > 0 && self.since[*k] + 1 >= b.draws[*k].pity).max_by_key(|k| b.draws[*k].q)
    }
    fn next(&mut self, b: &Badge, total: f64, rng: &mut Rng) -> usize {
        let k = self.forced(b).unwrap_or_else(|| { let mut u = rng.unit() * total; for (i, d) in b.draws.iter().enumerate() { u -= d.weight; if u < 0.0 { return i; } } b.draws.len() - 1 });
        self.first = false;
        for s in self.since.iter_mut() { *s += 1; }
        if !b.draws[k].piece { self.since[k] = 0; }
        k
    }
}

// ------------------------------------------------------------------ the collection
/// Shards ever put into each relic, counting the relic itself (0 = nothing, cost[0] = owned at 0 stars), and star 6.
#[derive(Clone, Debug)]
pub struct Collection { pub shards: Vec<i32>, pub six: Vec<bool>, pub universal: [i32; 4] }
impl Collection {
    pub fn empty() -> Collection { let n = tables().relics.len(); Collection { shards: vec![0; n], six: vec![false; n], universal: [0; 4] } }
    pub fn set(&mut self, i: usize, star: i64, extra: i32) {
        let c = &tables().cost[tables().relics[i].q];
        self.six[i] = star >= 6;
        self.shards[i] = if star < 0 { extra } else { c[(star as usize).min(5)] + extra };
    }
    pub fn star(&self, i: usize) -> Option<usize> { star_of(&tables().cost[tables().relics[i].q], self.shards[i], self.six[i]) }
    pub fn owned(&self) -> usize { (0..self.shards.len()).filter(|i| self.star(*i).is_some()).count() }
}
fn star_of(cost: &[i32], shards: i32, six: bool) -> Option<usize> { if six { return Some(6); } cost.iter().take_while(|c| shards >= **c).count().checked_sub(1) }

/// Chances for one pool: per relic [0..6 stars] (the rest = not owned), per set [its pieces here all owned, all 3 stars, all 6 stars].
#[derive(Clone)]
pub struct Dist { pub star: Vec<[f64; 7]>, pub sets: Vec<[f64; 3]>, pub owned: f64 }
impl Dist {
    fn zero(p: &Pool) -> Dist { Dist { star: vec![[0.0; 7]; p.relics.len()], sets: vec![[0.0; 3]; p.sets.len()], owned: 0.0 } }
    fn add(&mut self, p: &Pool, star: impl Fn(usize) -> Option<usize>, w: f64) {
        for l in 0..p.relics.len() { if let Some(k) = star(l) { self.star[l][k] += w; self.owned += w; } }
        for (j, (_, local)) in p.sets.iter().enumerate() {
            let low = local.iter().map(|l| star(*l).map_or(-1, |k| k as i32)).min().unwrap_or(-1);
            for (s, need) in [0, STAR3 as i32, 6].into_iter().enumerate() { if low >= need { self.sets[j][s] += w; } }
        }
    }
    pub fn now(pool: usize, c: &Collection) -> Dist {
        let p = &tables().pools[pool];
        let mut d = Dist::zero(p);
        d.add(p, |l| c.star(p.relics[l]), 1.0);
        d
    }
}

/// One simulated player in one pool.
struct Run<'a> { p: &'a Pool, sh: Vec<i32>, six: Vec<bool>, spare: [i32; 4] }
impl<'a> Run<'a> {
    fn new(p: &'a Pool, c: &Collection, universal: bool) -> Run<'a> {
        let mut r = Run { p, sh: p.relics.iter().map(|i| c.shards[*i]).collect(), six: p.relics.iter().map(|i| c.six[*i]).collect(), spare: [0; 4] };
        for q in 0..4 { if universal { r.spare[q] = c.universal[q] * tables().universal[q].1; } }
        for l in 0..r.sh.len() { r.gain(l, 0); }
        r
    }
    /// Shards go to this relic up to 5 stars; the rest is kept to be dismantled for star 6 of a relic that has 5.
    fn gain(&mut self, l: usize, n: i32) {
        let t = tables();
        let q = t.relics[self.p.relics[l]].q;
        let top = t.cost[q][5];
        self.sh[l] += n;
        if self.sh[l] > top { self.spare[q] += self.sh[l] - top; self.sh[l] = top; }
        let need = t.universal[q].0 * t.universal[q].1;
        while self.sh[l] >= top && self.spare[q] >= need {
            let Some(x) = self.p.by_q[q].iter().copied().find(|x| self.sh[*x] >= top && !self.six[*x]) else { break };
            self.six[x] = true;
            self.spare[q] -= need;
        }
    }
    fn draw(&mut self, d: &Draw, element: Option<usize>, rng: &mut Rng) {
        let t = tables();
        let l = match element {
            None => { let v = &self.p.by_q[d.q]; v[rng.below(v.len())] }
            Some(e) => { let v = &self.p.by_q[d.q]; let n = v.iter().filter(|l| t.relics[self.p.relics[**l]].e == e).count(); let k = rng.below(n);
                *v.iter().filter(|l| t.relics[self.p.relics[**l]].e == e).nth(k).unwrap() }
        };
        self.gain(l, if d.piece { d.count } else { t.cost[d.q][0] * d.count });
    }
    fn star(&self, l: usize) -> Option<usize> { star_of(&tables().cost[tables().relics[self.p.relics[l]].q], self.sh[l], self.six[l]) }
}

/// Which badge goes where: badge index, pool, and the element for the Elemental Badge.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Spot { pub badge: usize, pub pool: usize, pub element: Option<usize> }

/// Draw kinds per run for one badge. `mixed` shuffles them, so that any part of the pulls holds its fair share of the guarantees
/// (used when pulls are split over regions); otherwise they are in the order they will come.
fn streams(badge: usize, luck: &Luck, pulls: usize, runs: usize, mixed: bool, seed: u64) -> Vec<Vec<u8>> {
    let b = &tables().badges[badge];
    let total: f64 = b.draws.iter().map(|d| d.weight).sum();
    (0..runs).map(|r| {
        let mut rng = Rng::new(seed ^ (r as u64) << 20 ^ badge as u64);
        let mut l = luck.clone();
        let mut v: Vec<u8> = (0..pulls).map(|_| l.next(b, total, &mut rng) as u8).collect();
        if mixed { for i in (1..v.len()).rev() { v.swap(i, rng.below(i + 1)); } }
        v
    }).collect()
}

/// The pool after the `before` pulls and then n pulls of `spot`, for every n in `grid` (rising).
fn simulate(spot: Spot, c: &Collection, universal: bool, kinds: &[Vec<u8>], before: &[(Spot, usize, &[Vec<u8>])], grid: &[usize], seed: u64) -> Vec<Dist> {
    let t = tables();
    let p = &t.pools[spot.pool];
    let mut out = vec![Dist::zero(p); grid.len()];
    let w = 1.0 / kinds.len() as f64;
    let start = Run::new(p, c, universal);
    for (r, line) in kinds.iter().enumerate() {
        let mut run = Run { p, sh: start.sh.clone(), six: start.six.clone(), spare: start.spare };
        for (s, n, k) in before { let mut rng = Rng::new(seed ^ (r as u64) << 24 ^ (s.badge as u64 + 1) << 8 ^ s.element.map_or(0, |e| e as u64 + 1)); for x in &k[r][..*n] { run.draw(&t.badges[s.badge].draws[*x as usize], s.element, &mut rng); } }
        let mut rng = Rng::new(seed ^ (r as u64) << 24 ^ (spot.badge as u64 + 1) << 8 ^ spot.element.map_or(0, |e| e as u64 + 1));
        let mut done = 0;
        for (g, n) in grid.iter().enumerate() {
            while done < *n { run.draw(&t.badges[spot.badge].draws[line[done] as usize], spot.element, &mut rng); done += 1; }
            out[g].add(p, |l| run.star(l), w);
        }
    }
    out
}

/// The very next pull, exactly. Returns the pool afterwards and the chance of a relic you do not have.
fn next_pull(spot: Spot, c: &Collection, luck: &Luck) -> (Dist, f64) {
    let t = tables();
    let (p, b) = (&t.pools[spot.pool], &t.badges[spot.badge]);
    let total: f64 = b.draws.iter().map(|d| d.weight).sum();
    let forced = luck.forced(b);
    let start = Run::new(p, c, true);
    let (mut out, mut new) = (Dist::zero(p), 0.0);
    for (k, d) in b.draws.iter().enumerate() {
        let chance = match forced { Some(f) => (f == k) as i32 as f64, None => d.weight / total };
        if chance == 0.0 { continue; }
        let hit: Vec<usize> = p.by_q[d.q].iter().copied().filter(|l| spot.element.is_none_or(|e| t.relics[p.relics[*l]].e == e)).collect();
        for l in &hit {
            let mut run = Run { p, sh: start.sh.clone(), six: start.six.clone(), spare: start.spare };
            run.gain(*l, if d.piece { d.count } else { t.cost[d.q][0] * d.count });
            let w = chance / hit.len() as f64;
            if start.star(*l).is_none() && run.star(*l).is_some() { new += w; }
            out.add(p, |x| run.star(x), w);
        }
    }
    (out, new)
}

// ------------------------------------------------------------------ what a collection is worth
/// Gain in fight strength by raw amount of one stat, straight lines between measured points.
#[derive(Clone, Debug, Default)]
pub struct Curve { pub x: Vec<f64>, pub y: Vec<f64> }
impl Curve {
    fn at(&self, v: f64) -> f64 {
        let n = self.x.len();
        if n < 2 { return 0.0; }
        let i = self.x.iter().position(|x| *x >= v).unwrap_or(n - 1).clamp(1, n - 1);
        self.y[i - 1] + (v - self.x[i - 1]) * (self.y[i] - self.y[i - 1]) / (self.x[i] - self.x[i - 1])
    }
    fn slope(&self) -> f64 { if self.x.len() < 2 { 0.0 } else { (self.y[1] - self.y[0]) / (self.x[1] - self.x[0]) } }
}

#[derive(Clone)]
pub struct Rules {
    /// levels of the four slots of each element
    pub slots: [[u32; 4]; 5],
    pub sets: bool,
    /// false: no slotting at all, every relic at its element's lowest slot level (the Python prototype's view)
    pub slotting: bool,
    /// value of one raw point of each stat, used to choose what goes into the slots
    pub weight: Vec<f64>,
}

pub struct World<'a> { pub c: &'a Collection, pub dists: Vec<Dist>, loose: Vec<usize> }
impl<'a> World<'a> {
    pub fn new(c: &'a Collection) -> World<'a> {
        let t = tables();
        World { c, dists: (0..t.pools.len()).map(|p| Dist::now(p, c)).collect(), loose: (0..t.relics.len()).filter(|i| t.relics[*i].pool.is_none() && c.star(*i).is_some()).collect() }
    }
    /// Expected raw stats: (from relics, from sets).
    pub fn stats(&self, r: &Rules) -> (Vec<f64>, Vec<f64>) { self.stats_with(r, None) }
    fn stats_with(&self, r: &Rules, swap: Option<(usize, &Dist)>) -> (Vec<f64>, Vec<f64>) {
        let t = tables();
        let dist = |p: usize| match swap { Some((q, d)) if q == p => d, _ => &self.dists[p] };
        let mut x = vec![0.0; t.props.len()];
        let mut lists: [Vec<(f64, f64, f64, f64, usize)>; 5] = Default::default();
        let mut put = |i: usize, star: &[f64; 7]| {
            let own: f64 = star.iter().sum();
            if own <= 0.0 { return; }
            let rel = &t.relics[i];
            let (mut a, mut b) = (0.0, 0.0);
            for k in 0..7 { if star[k] > 0.0 { a += star[k] * t.stars[k][rel.main]; b += star[k] * t.stars[k][rel.star]; } }
            let low = *r.slots[rel.e].iter().min().unwrap();
            let (m, s) = (t.stat(rel, low, rel.main), t.stat(rel, low, rel.star));
            x[rel.main] += a * m;
            x[rel.star] += b * s;
            if r.slotting {
                let top = *r.slots[rel.e].iter().max().unwrap();
                let up = 1.0 + t.slot_add;
                let gain = (r.weight[rel.main] * a * (up * t.stat(rel, top, rel.main) - m) + r.weight[rel.star] * b * (up * t.stat(rel, top, rel.star) - s)) / own;
                if gain > 0.0 { lists[rel.e].push((gain, own, a / own, b / own, i)); }
            }
        };
        for (p, pool) in t.pools.iter().enumerate() { let d = dist(p); for (l, i) in pool.relics.iter().enumerate() { put(*i, &d.star[l]); } }
        for i in &self.loose { let mut s = [0.0; 7]; s[self.c.star(*i).unwrap()] = 1.0; put(*i, &s); }
        // the best four per element take the slots, best slot first; relics you only may have take one when no better one came
        for (e, list) in lists.iter_mut().enumerate() {
            list.sort_by(|a, b| b.0.total_cmp(&a.0));
            let mut slots = r.slots[e];
            slots.sort_by(|a, b| b.cmp(a));
            let mut full = [1.0, 0.0, 0.0, 0.0];
            for (_, own, a, b, i) in list.iter() {
                let rel = &t.relics[*i];
                let (m, s) = (t.stat(rel, slots[3], rel.main), t.stat(rel, slots[3], rel.star));
                for k in 0..4 {
                    let pr = full[k] * own;
                    if pr <= 0.0 { continue; }
                    x[rel.main] += pr * a * ((1.0 + t.slot_add) * t.stat(rel, slots[k], rel.main) - m);
                    x[rel.star] += pr * b * ((1.0 + t.slot_add) * t.stat(rel, slots[k], rel.star) - s);
                }
                for k in (0..4).rev() { full[k] = full[k] * (1.0 - own) + if k > 0 { full[k - 1] * own } else { 0.0 }; }
                if full.iter().sum::<f64>() < 1e-9 { break; }
            }
        }
        let mut z = vec![0.0; t.props.len()];
        if r.sets { for si in 0..t.sets.len() { let ch = self.set_chance(si, swap); for (s, step) in t.sets[si].steps.iter().enumerate() { for (p, v) in step { z[*p] += ch[s] * v; } } } }
        (x, z)
    }
    /// Chance that a set is owned / at 3 stars / at 6 stars (pieces from different pools are independent).
    fn set_chance(&self, si: usize, swap: Option<(usize, &Dist)>) -> [f64; 3] {
        let t = tables();
        let mut ch = [1.0; 3];
        for part in &t.sets[si].parts {
            match part {
                Some(p) => {
                    let d = match swap { Some((q, d)) if q == *p => d, _ => &self.dists[*p] };
                    let j = t.pools[*p].sets.iter().position(|x| x.0 == si).unwrap();
                    for s in 0..3 { ch[s] *= d.sets[j][s]; }
                }
                None => for i in t.sets[si].pieces.iter().filter(|i| t.relics[**i].pool.is_none()) {
                    let k = self.c.star(*i).map_or(-1, |k| k as i32);
                    for (s, need) in [0, 3, 6].into_iter().enumerate() { if k < need { ch[s] = 0.0; } }
                },
            }
        }
        ch
    }
}

/// The two ways a stat list is scored. Strength is in the relic page's points: 100 = 1%.
#[derive(Clone)]
pub struct Values { pub power: Vec<f64>, pub strength: Vec<Curve>, pub zero: Vec<f64>, pub by_power: bool }
impl Values {
    pub fn power_of(&self, x: &[f64]) -> f64 { x.iter().zip(&self.power).map(|(a, b)| a * b).sum() }
    pub fn strength_of(&self, x: &[f64]) -> f64 { self.strength.iter().enumerate().map(|(i, c)| c.at(x[i] - self.zero[i])).sum() }
    pub fn of(&self, x: &[f64]) -> f64 { if self.by_power { self.power_of(x) } else { self.strength_of(x) } }
    pub fn weights(&self) -> Vec<f64> { if self.by_power { self.power.clone() } else { self.strength.iter().zip(&self.power).map(|(c, p)| c.slope().max(0.0) + p * 1e-9).collect() } }
}

/// Power per raw point of each stat, for base ATK, DEF, HP and SPD after the class bonus (scripts/rating.py, common_rating).
pub fn power_weights(base: impl Fn(&str) -> f64) -> Vec<f64> {
    let t = tables();
    (0..t.props.len()).map(|i| {
        let (score, refs) = &t.power[i];
        let one = if t.float[i] { 1e-4 } else { 1.0 };
        if refs.is_empty() { score * one } else { score * one * refs.iter().map(|r| base(r) * t.base_power.iter().find(|b| b.0 == *r).map_or(0.0, |b| b.1)).sum::<f64>() }
    }).collect()
}

fn sum(a: &(Vec<f64>, Vec<f64>)) -> Vec<f64> { a.0.iter().zip(&a.1).map(|(x, y)| x + y).collect() }

// ------------------------------------------------------------------ the advice
#[derive(Clone)]
pub struct Ask { pub pools: Vec<usize>, pub held: Vec<f64>, pub luck: Vec<Luck>, pub horizon: usize, pub far: usize, pub runs: usize, pub seed: u64,
    /// highest slot level the player's rank allows
    pub slot_cap: u32 }

#[derive(Clone, Debug, Default)]
pub struct Gain { pub power: f64, pub strength: f64, pub stats: Vec<f64> }
pub struct Row {
    pub spot: Spot, pub next: Gain, pub next_new: f64,
    /// averages per pull over the next `horizon` pulls; `sets` is the part that comes from set bonuses
    pub mean: Gain, pub sets: Gain, pub mean_new: f64,
    /// (pulls already done here, gain per pull over the `horizon` after that): power, strength
    pub curve: Vec<(usize, f64, f64)>,
    /// pulls after which another open region is worth more with this badge; None = not within `far`
    pub move_after: Option<usize>, pub move_to: Option<Spot>,
    /// sets more likely finished by these pulls: (set, step, chance now, chance after)
    pub chances: Vec<(usize, usize, f64, f64)>,
}
pub struct Stay { pub spot: Spot, pub pulls: usize, pub gain: f64 }
pub struct Plan { pub badge: usize, pub pulls: usize, pub stays: Vec<Stay>, pub gain: f64, pub one_region: f64, pub even: f64 }

/// Every place a badge can go.
pub fn spots(badge: usize, pools: &[usize]) -> Vec<Spot> {
    pools.iter().flat_map(|p| if tables().badges.get(badge).is_some_and(|b| b.element) { (0..5).map(|e| Spot { badge, pool: *p, element: Some(e) }).collect::<Vec<_>>() } else { vec![Spot { badge, pool: *p, element: None }] }).collect()
}

pub struct Advisor<'a> { pub world: World<'a>, pub rules: Rules, pub values: Values, pub ask: Ask }
impl<'a> Advisor<'a> {
    fn diff(&self, a: &[f64], b: &[f64], k: f64) -> Gain {
        Gain { power: (self.values.power_of(b) - self.values.power_of(a)) / k, strength: (self.values.strength_of(b) - self.values.strength_of(a)) / k, stats: a.iter().zip(b).map(|(x, y)| (y - x) / k).collect() }
    }
    fn best(&self, g: &Gain) -> f64 { if self.values.by_power { g.power } else { g.strength } }

    /// Every region for one badge, best first: by the average gain per pull over the next `horizon` pulls.
    pub fn rank(&self, badge: usize) -> Vec<Row> {
        let a = &self.ask;
        // an Elemental Badge pull is rare and always a whole relic, so its average looks 5 pulls ahead at most
        let h = if tables().badges[badge].element { a.horizon.clamp(1, 5) } else { a.horizon.max(1) };
        let step = 10usize;
        let mut grid: Vec<usize> = (0..=a.far / step).map(|k| k * step).flat_map(|n| [n, n + h]).collect();
        grid.sort();
        grid.dedup();
        let kinds = streams(badge, &a.luck[badge], *grid.last().unwrap(), a.runs, false, a.seed);
        let now = self.world.stats(&self.rules);
        let base = sum(&now);
        let owned0: Vec<f64> = self.world.dists.iter().map(|d| d.owned).collect();
        let mut rows: Vec<Row> = spots(badge, &a.pools).into_iter().map(|spot| {
            let p = spot.pool;
            let d = simulate(spot, self.world.c, true, &kinds, &[], &grid, a.seed);
            let xs: Vec<Vec<f64>> = d.iter().map(|d| sum(&self.world.stats_with(&self.rules, Some((p, d))))).collect();
            let at = |n: usize| grid.binary_search(&n).unwrap();
            let (nd, next_new) = next_pull(spot, self.world.c, &a.luck[badge]);
            let after = self.world.stats_with(&self.rules, Some((p, &d[at(h)])));
            let only_sets: Vec<f64> = base.iter().zip(after.1.iter().zip(&now.1)).map(|(x, (b, c))| x + b - c).collect();
            let mut chances: Vec<(usize, usize, f64, f64)> = vec![];
            for (si, _) in &tables().pools[p].sets {
                let (was, is) = (self.world.set_chance(*si, None), self.world.set_chance(*si, Some((p, &d[at(h)]))));
                for s in 0..3 { if is[s] - was[s] > 0.005 { chances.push((*si, s, was[s], is[s])); } }
            }
            chances.sort_by(|x, y| (y.3 - y.2).total_cmp(&(x.3 - x.2)));
            chances.truncate(3);
            let curve = (0..=a.far / step).map(|k| { let n = k * step; let g = self.diff(&xs[at(n)], &xs[at(n + h)], h as f64); (n, g.power, g.strength) }).collect();
            Row { spot, next: self.diff(&base, &sum(&self.world.stats_with(&self.rules, Some((p, &nd)))), 1.0), next_new, mean: self.diff(&base, &sum(&after), h as f64),
                sets: self.diff(&base, &only_sets, h as f64), mean_new: (d[at(h)].owned - owned0[p]) / h as f64, curve, move_after: None, move_to: None, chances }
        }).collect();
        rows.sort_by(|x, y| self.best(&y.mean).total_cmp(&self.best(&x.mean)));
        for i in 0..rows.len() {
            let Some(j) = (0..rows.len()).find(|j| *j != i) else { break };
            let other = self.best(&rows[j].mean);
            let hit = rows[i].curve.iter().find(|c| (if self.values.by_power { c.1 } else { c.2 }) < other).map(|c| c.0);
            let to = rows[j].spot;
            rows[i].move_after = hit;
            rows[i].move_to = hit.map(|_| to);
        }
        rows
    }

    /// The best way to spread the held badges over the regions. The badge types are planned one after another, best badge first, and
    /// a second time knowing the others' plans. A region is only added when it gains more than `TOLERANCE` of the total.
    pub fn plan(&self) -> Vec<Plan> {
        const TOLERANCE: f64 = 0.003; // simulation noise, so that near-equal regions do not split the plan
        let t = tables();
        let a = &self.ask;
        let pulls: Vec<usize> = t.badges.iter().zip(&a.held).map(|(b, h)| (h / b.per) as usize).collect();
        let order: Vec<usize> = [3usize, 2, 4, 1, 0].into_iter().filter(|b| pulls[*b] > 0).collect();
        let kinds: Vec<Vec<Vec<u8>>> = (0..t.badges.len()).map(|b| streams(b, &a.luck[b], pulls[b], a.runs, true, a.seed)).collect();
        let mut chosen: Vec<Vec<(Spot, usize)>> = vec![vec![]; t.badges.len()];
        let mut world = World { c: self.world.c, dists: self.world.dists.clone(), loose: self.world.loose.clone() };
        let mut out: Vec<Option<Plan>> = t.badges.iter().map(|_| None).collect();
        // the pool with every planned pull, except those of badge `skip`
        let fixed = |chosen: &[Vec<(Spot, usize)>], pool: usize, skip: Option<(usize, Option<usize>)>| -> Vec<(Spot, usize)> {
            chosen.iter().flatten().filter(|(s, _)| s.pool == pool && skip != Some((s.badge, None)) && skip != Some((s.badge, s.element))).copied().collect()
        };
        let settle = |list: &[(Spot, usize)], pool: usize, extra: Option<Spot>, grid: &[usize]| -> Vec<Dist> {
            let before: Vec<(Spot, usize, &[Vec<u8>])> = list.iter().map(|(s, n)| (*s, *n, kinds[s.badge].as_slice())).collect();
            match extra {
                Some(s) => simulate(s, self.world.c, false, &kinds[s.badge], &before, grid, a.seed),
                None => match before.split_last() {
                    Some((l, rest)) => simulate(l.0, self.world.c, false, l.2, rest, &[l.1], a.seed),
                    None => vec![Dist::now(pool, self.world.c)],
                },
            }
        };
        for _pass in 0..if order.len() > 1 { 2 } else { 1 } {
            for &b in &order {
                let n = pulls[b];
                let size = n.div_ceil(40).max(1);
                let blocks = n.div_ceil(size);
                let grid: Vec<usize> = (0..=blocks).map(|k| (k * size).min(n)).collect();
                chosen[b].clear();
                for &p in &a.pools { let l = fixed(&chosen, p, None); world.dists[p] = settle(&l, p, None, &[]).pop().unwrap(); }
                let base = self.values.of(&sum(&world.stats(&self.rules)));
                let all = spots(b, &a.pools);
                let gains: Vec<Vec<f64>> = all.iter().map(|s| {
                    let l = fixed(&chosen, s.pool, Some((b, None)));
                    settle(&l, s.pool, Some(*s), &grid).iter().map(|d| self.values.of(&sum(&world.stats_with(&self.rules, Some((s.pool, d))))) - base).collect()
                }).collect();
                let single = gains.iter().map(|g| g[blocks]).fold(f64::MIN, f64::max);
                let fee = TOLERANCE * single.abs();
                // spread the blocks: best[k] = most gain from k blocks over the regions seen so far
                let mut best = vec![f64::MIN; blocks + 1];
                best[0] = 0.0;
                let mut pick = vec![vec![0usize; blocks + 1]; all.len()];
                for (i, g) in gains.iter().enumerate() {
                    let mut now = best.clone();
                    for k in 1..=blocks { for m in 1..=k { if best[k - m] > f64::MIN { let v = best[k - m] + g[m] - fee; if v > now[k] { now[k] = v; pick[i][k] = m; } } } }
                    best = now;
                }
                let mut left = blocks;
                let mut stays = vec![];
                for i in (0..all.len()).rev() { let m = pick[i][left]; if m > 0 { stays.push(Stay { spot: all[i], pulls: m * size, gain: gains[i][m] }); left -= m; } }
                // the last block may be shorter
                if let Some(l) = stays.iter_mut().max_by_key(|s| s.pulls) { l.pulls -= blocks * size - n; }
                stays.sort_by(|x, y| (y.gain / y.pulls.max(1) as f64).total_cmp(&(x.gain / x.pulls.max(1) as f64)));
                chosen[b] = stays.iter().map(|s| (s.spot, s.pulls)).collect();
                let share = grid[blocks] as f64 / all.len() as f64;
                let even = gains.iter().map(|g| { let k = share / size as f64; let i = (k as usize).min(blocks - 1); g[i] + (g[i + 1] - g[i]) * (k - i as f64).min(1.0) }).sum();
                out[b] = Some(Plan { badge: b, pulls: n, gain: stays.iter().map(|s| s.gain).sum(), stays, one_region: single, even });
            }
        }
        let mut plans: Vec<Plan> = out.into_iter().flatten().collect();
        plans.sort_by_key(|p| order.iter().position(|b| *b == p.badge));
        plans
    }

    /// Raising one slot by a level: element, slot index, new level, materials, gain. One line per element, its best slot.
    pub fn slot_steps(&self) -> Vec<(usize, usize, u32, &'static [(i64, f64)], Gain)> {
        let t = tables();
        let base = sum(&self.world.stats(&self.rules));
        (0..5).filter_map(|e| (0..4).filter_map(|s| {
            let lv = self.rules.slots[e][s] + 1;
            if lv > self.ask.slot_cap { return None; }
            let mats = t.levels.iter().find(|l| l.0 == lv as i64)?;
            let mut r = self.rules.clone();
            r.slots[e][s] = lv;
            Some((e, s, lv, mats.1.as_slice(), self.diff(&base, &sum(&self.world.stats(&r)), 1.0)))
        }).max_by(|a, b| {
            let sand = |m: &[(i64, f64)]| m.iter().filter(|x| x.0 >= 41400).map(|x| x.1 * 5f64.powi((x.0 - 41400) as i32)).sum::<f64>().max(1.0);
            (self.best(&a.4) / sand(a.3)).total_cmp(&(self.best(&b.4) / sand(b.3)))
        })).collect()
    }
}

/// Pulls until one relic reaches `star` (0 = you own it): mean, half of players, 90% of players. None = this badge cannot give it.
pub fn pulls_for(relic: usize, star: usize, badge: usize, c: &Collection, luck: &Luck, runs: usize, seed: u64) -> Option<(f64, usize, usize)> {
    const LIMIT: usize = 20_000;
    let t = tables();
    let (r, b) = (&t.relics[relic], &t.badges[badge]);
    let pool = &t.pools[r.pool?];
    if !b.draws.iter().any(|d| d.q == r.q) || star > 5 { return None; }
    let size = pool.by_q[r.q].iter().filter(|l| !b.element || t.relics[pool.relics[**l]].e == r.e).count();
    let total: f64 = b.draws.iter().map(|d| d.weight).sum();
    let mut n: Vec<usize> = (0..runs).map(|k| {
        let mut rng = Rng::new(seed ^ (k as u64) << 16 ^ badge as u64);
        let (mut l, mut have, mut i) = (luck.clone(), c.shards[relic], 0);
        while have < t.cost[r.q][star] && i < LIMIT {
            let d = &b.draws[l.next(b, total, &mut rng)];
            i += 1;
            if d.q == r.q && rng.below(size) == 0 { have += if d.piece { d.count } else { t.cost[r.q][0] * d.count }; }
        }
        i
    }).collect();
    n.sort();
    Some((n.iter().sum::<usize>() as f64 / runs as f64, n[runs / 2], n[runs * 9 / 10]))
}

// ------------------------------------------------------------------ for the progression planner
/// Pulls made so far: per spot, how many.
pub type Pulls = Vec<(Spot, u32)>;
/// Relics held by name (picked from a selection chest): (relic index, shards, the relic itself counting cost[0]).
pub type Chosen = Vec<(usize, i32)>;
/// Chance of holding exactly 0, 1, .. `top - 1` shards when parcels of `size` shards arrive `rate` times on average
/// (compound Poisson, Panjer's recursion).
fn shard_odds(parcels: &[(usize, f64)], top: usize) -> Vec<f64> { let mut g = vec![]; shard_odds_in(parcels, top, &mut g); g }
fn shard_odds_in(parcels: &[(usize, f64)], top: usize, g: &mut Vec<f64>) {
    g.clear(); g.resize(top, 0.0);
    g[0] = (-parcels.iter().map(|x| x.1).sum::<f64>()).exp();
    let by: Vec<(usize, f64)> = parcels.iter().map(|(a, r)| (*a, *a as f64 * r)).collect();
    let most = by.iter().map(|x| x.0).max().unwrap_or(0);
    for s in 1..top {
        let sum: f64 = if s < most { by.iter().filter(|x| x.0 <= s).map(|(a, r)| r * g[s - a]).sum() } else { by.iter().map(|(a, r)| r * g[s - a]).sum() };
        g[s] = sum / s as f64;
    }
}

/// How many answers each of the stores below holds, per thread, before it starts anew. A search over a year of days asks
/// for millions of them: without an end they took 10 GB in a minute.
const HELD: usize = 6_000;

/// The chance of fewer shards than each of the six star steps takes, and how many shards short of `top` one is on average.
#[derive(Clone, Copy)]
struct Odds { under: [f64; 6], short: f64 }
type Quick = crate::planner::fast::Quick;
/// The chance of fewer than 0, 1, .. `top` shards.
fn odds_all(parcels: &[(usize, f64)], top: usize) -> Vec<f64> {
    let mut up_to = Vec::with_capacity(top + 1); let mut sum = 0.0; up_to.push(sum);
    for x in &shard_odds(parcels, top) { sum += x; up_to.push(sum); }
    up_to
}
/// The odds for quality `q`, kept: plans that differ in one badge share the rest.
fn odds_kept(q: usize, parcels: &[(usize, f64)], top: usize) -> Odds {
    use std::{cell::RefCell, collections::HashMap};
    /// the answers, a key and a row of numbers used again and again
    #[derive(Default)]
    struct Kept { had: HashMap<Vec<u64>, Odds, Quick>, key: Vec<u64>, g: Vec<f64> }
    thread_local!(static KEPT: RefCell<Kept> = Default::default());
    KEPT.with(|c| {
        let c = &mut *c.borrow_mut();
        c.key.clear(); c.key.push(q as u64); for x in parcels { c.key.push(x.0 as u64); c.key.push(x.1.to_bits()); }
        if let Some(o) = c.had.get(&c.key) { return *o; }
        shard_odds_in(parcels, top, &mut c.g);
        let cost = &tables().cost[q]; let (mut under, mut sum, mut k) = ([0.0; 6], 0.0, 0);
        for n in 0..=top { while k < 6 && cost[k] as usize == n { under[k] = sum; k += 1; } if n < top { sum += c.g[n]; } }
        let o = Odds { under, short: c.g.iter().enumerate().map(|(s, x)| (top - s) as f64 * x).sum() };
        if c.had.len() >= 8 * HELD { c.had.clear(); } c.had.insert(c.key.clone(), o); o
    })
}

/// What the relics of one pool add to the raw stats at one slot level: every relic's own part in the order of the pool, and
/// per element those that gain by a slot, best first.
struct Part { adds: Vec<(usize, f64)>, slots: [Vec<Cand>; 5] }
#[derive(Clone, Copy)]
struct Cand { gain: f64, own: f64, a: f64, b: f64, main: usize, star: usize, more: f64, more_star: f64 }
/// A pool's chances, and the last two `Part`s made of them with the level and the stat weights (by number) they were made for.
struct Known { d: Dist, part: std::cell::RefCell<[Option<(u32, u64, std::rc::Rc<Part>)>; 2]> }
impl std::ops::Deref for Known { type Target = Dist; fn deref(&self) -> &Dist { &self.d } }
impl Known {
    fn part(&self, pool: usize, level: u32, weight: &[f64], number: u64) -> std::rc::Rc<Part> {
        if let Some((_, _, p)) = self.part.borrow().iter().flatten().find(|x| (x.0, x.1) == (level, number)) { return p.clone(); }
        let t = tables();
        let mut out = Part { adds: Vec::with_capacity(2 * self.d.star.len()), slots: Default::default() };
        for (star, i) in self.d.star.iter().zip(&t.pools[pool].relics) {
            let own: f64 = star.iter().sum();
            if own <= 0.0 { continue; }
            let rel = &t.relics[*i];
            let (mut a, mut b) = (0.0, 0.0);
            for k in 0..7 { if star[k] > 0.0 { a += star[k] * t.stars[k][rel.main]; b += star[k] * t.stars[k][rel.star]; } }
            let (m, s) = (t.stat(rel, level, rel.main), t.stat(rel, level, rel.star));
            out.adds.push((rel.main, a * m));
            out.adds.push((rel.star, b * s));
            let (more, more_star) = ((1.0 + t.slot_add) * m - m, (1.0 + t.slot_add) * s - s);
            let gain = (weight[rel.main] * a * more + weight[rel.star] * b * more_star) / own;
            if gain > 0.0 { out.slots[rel.e].push(Cand { gain, own, a: a / own, b: b / own, main: rel.main, star: rel.star, more, more_star }); }
        }
        for l in out.slots.iter_mut() { l.sort_by(|a, b| b.gain.total_cmp(&a.gain)); }
        let p = std::rc::Rc::new(out);
        let mut had = self.part.borrow_mut();
        had.swap(0, 1);
        had[0] = Some((level, number, p.clone()));
        p
    }
}
/// A number for these weights, the same as long as they are the same.
fn weight_number(weight: &[f64]) -> u64 {
    use std::{cell::RefCell, collections::HashMap};
    thread_local!(static SEEN: RefCell<(HashMap<Vec<u64>, u64>, u64)> = RefCell::new((HashMap::new(), 0)));
    let key: Vec<u64> = weight.iter().map(|x| x.to_bits()).collect();
    SEEN.with(|c| { let c = &mut *c.borrow_mut(); if let Some(n) = c.0.get(&key) { return *n; } if c.0.len() >= HELD { c.0.clear(); } c.1 += 1; c.0.insert(key, c.1); c.1 })
}
/// The sets whose pieces all lie in pools: (set, its (pool, place in that pool's sets)). A set with a piece no pool holds is never
/// owned here and adds nothing.
fn pool_sets() -> &'static Vec<(usize, Vec<(usize, usize)>)> {
    static S: OnceLock<Vec<(usize, Vec<(usize, usize)>)>> = OnceLock::new();
    S.get_or_init(|| { let t = tables(); t.sets.iter().enumerate().filter(|(_, s)| s.parts.iter().all(|p| p.is_some()))
        .map(|(si, s)| (si, s.parts.iter().flatten().map(|p| (*p, t.pools[*p].sets.iter().position(|x| x.0 == si).unwrap())).collect())).collect() })
}
/// The places in `pool_sets` of the sets with a piece in this pool, rising.
fn sets_of(pool: usize) -> &'static [usize] {
    static S: OnceLock<Vec<Vec<usize>>> = OnceLock::new();
    &S.get_or_init(|| (0..tables().pools.len()).map(|p| (0..pool_sets().len()).filter(|k| pool_sets()[*k].1.iter().any(|x| x.0 == p)).collect()).collect())[pool]
}
/// `World::stats` of badge pools alone with every slot at one level, for many worlds that differ in one pool: only what the
/// changed pool touches is worked out again. The sums run in the same order, so the answers are the same to the last bit.
struct Pools { level: u32, number: u64, dists: Vec<std::rc::Rc<Known>>, parts: Vec<std::rc::Rc<Part>>, before: Vec<Vec<f64>>,
    /// per element every pool's relics that gain by a slot, best first, with their pool
    slots: [Vec<(usize, Cand)>; 5],
    /// what the sets with any chance add: (place in `pool_sets`, stat, amount)
    sets: Vec<(usize, usize, f64)> }
impl Pools {
    fn new(dists: Vec<std::rc::Rc<Known>>, level: u32, weight: &[f64]) -> Pools {
        let (level, number) = (level.max(1), weight_number(weight));
        let parts: Vec<std::rc::Rc<Part>> = dists.iter().enumerate().map(|(p, d)| d.part(p, level, weight, number)).collect();
        // the relics' own parts of the pools before each pool
        let mut before = vec![vec![0.0; tables().props.len()]];
        for p in &parts { let mut x = before.last().unwrap().clone(); for (i, v) in &p.adds { x[*i] += v; } before.push(x); }
        let mut slots: [Vec<(usize, Cand)>; 5] = Default::default();
        for (e, l) in slots.iter_mut().enumerate() { for (p, x) in parts.iter().enumerate() { l.extend(x.slots[e].iter().map(|c| (p, *c))); } l.sort_by(|a, b| b.1.gain.total_cmp(&a.1.gain)); }
        let mut out = Pools { level, number, dists, parts, before, slots, sets: vec![] };
        let mut sets = vec![];
        for k in 0..pool_sets().len() { out.set(k, None, |i, v| sets.push((k, i, v))); }
        out.sets = sets;
        out
    }
    /// Pool `q` has other chances now: only what it touches is made anew, in the order `new` makes it.
    fn change(&mut self, q: usize, d: std::rc::Rc<Known>, weight: &[f64]) {
        let part = d.part(q, self.level, weight, self.number); self.dists[q] = d;
        for (e, l) in self.slots.iter_mut().enumerate() {
            if self.parts[q].slots[e].is_empty() && part.slots[e].is_empty() { continue; }
            let mut own = part.slots[e].iter().peekable(); let mut out = Vec::with_capacity(l.len() + part.slots[e].len());
            for c in l.iter().filter(|c| c.0 != q) { while let Some(o) = own.next_if(|o| o.gain > c.1.gain || (o.gain == c.1.gain && q < c.0)) { out.push((q, *o)); } out.push(*c); }
            out.extend(own.map(|o| (q, *o))); *l = out;
        }
        self.parts[q] = part;
        for p in q..self.parts.len() { let (a, b) = self.before.split_at_mut(p + 1); b[0].copy_from_slice(&a[p]); for (i, v) in &self.parts[p].adds { b[0][*i] += v; } }
        let mut old = std::mem::take(&mut self.sets).into_iter().peekable(); let mut sets = vec![];
        for k in sets_of(q) {
            while let Some(x) = old.next_if(|x| x.0 < *k) { sets.push(x); } while old.next_if(|x| x.0 == *k).is_some() {}
            self.set(*k, None, |i, v| sets.push((*k, i, v)));
        }
        sets.extend(old); self.sets = sets;
    }
    /// What set `k` adds, stat by stat; nothing when it cannot be owned.
    fn set(&self, k: usize, swap: Option<(usize, &Known)>, mut put: impl FnMut(usize, f64)) {
        let (si, at) = &pool_sets()[k];
        let ch = self.chance(at, swap);
        if ch[0] == 0.0 { return; }
        for (s, step) in tables().sets[*si].steps.iter().enumerate() { for (p, v) in step { put(*p, ch[s] * v); } }
    }
    fn chance(&self, at: &[(usize, usize)], swap: Option<(usize, &Known)>) -> [f64; 3] {
        let mut ch = [1.0; 3];
        for (p, j) in at { let d = match swap { Some((q, d)) if q == *p => &d.d, _ => &self.dists[*p].d }; for s in 0..3 { ch[s] *= d.sets[*j][s]; } }
        ch
    }
    fn sum(&self, weight: &[f64], swap: Option<(usize, &Known)>) -> Vec<f64> {
        let t = tables();
        let new = swap.map(|(q, d)| (q, d.part(q, self.level, weight, self.number)));
        let (q, new) = new.as_ref().map_or((usize::MAX, None), |x| (x.0, Some(&*x.1)));
        let mut x = self.before[q.min(self.parts.len())].clone();
        if let Some(n) = new { for (i, v) in n.adds.iter().chain(self.parts[q + 1..].iter().flat_map(|p| &p.adds)) { x[*i] += v; } }
        for e in 0..5 {
            // two sorted lists: the other pools' relics and the changed pool's; on a tie the first pool goes first
            let mut old = self.slots[e].iter().filter(|c| c.0 != q).peekable();
            let mut own = new.map_or(&[][..], |n| &n.slots[e][..]).iter().peekable();
            let mut full = [1.0, 0.0, 0.0, 0.0];
            loop {
                let c = match (old.peek(), own.peek()) {
                    (None, None) => break,
                    (Some(a), Some(b)) if a.1.gain < b.gain || (a.1.gain == b.gain && a.0 > q) => own.next().unwrap(),
                    (None, _) => own.next().unwrap(),
                    _ => &old.next().unwrap().1,
                };
                let (mut m, mut s) = (x[c.main], 0.0);
                let same = c.main == c.star;
                if !same { s = x[c.star]; }
                for k in 0..4 {
                    let pr = full[k] * c.own;
                    if pr <= 0.0 { continue; }
                    m += pr * c.a * c.more;
                    if same { m += pr * c.b * c.more_star; } else { s += pr * c.b * c.more_star; }
                }
                x[c.main] = m;
                if !same { x[c.star] = s; }
                for k in (0..4).rev() { full[k] = full[k] * (1.0 - c.own) + if k > 0 { full[k - 1] * c.own } else { 0.0 }; }
                if full.iter().sum::<f64>() < 1e-9 { break; }
            }
        }
        let mut z = vec![0.0; t.props.len()];
        if new.is_none() { for (_, i, v) in &self.sets { z[*i] += v; } } else {
            let mut old = self.sets.iter().peekable();
            for k in sets_of(q) {
                while let Some((_, i, v)) = old.next_if(|x| x.0 < *k) { z[*i] += v; }
                while old.next_if(|x| x.0 == *k).is_some() {}
                self.set(*k, swap, |i, v| z[i] += v);
            }
            for (_, i, v) in old { z[*i] += v; }
        }
        for (a, b) in x.iter_mut().zip(&z) { *a += b; }
        x
    }
}
/// How the published odds of one badge fall on one quality: (shards a time, chance), in the table's order.
fn parcels_of(badge: usize, q: usize) -> &'static [(usize, f64)] {
    static P: OnceLock<Vec<[Vec<(usize, f64)>; 4]>> = OnceLock::new();
    &P.get_or_init(|| { let t = tables(); (0..t.badges.len()).map(|b| std::array::from_fn(|q| t.published[b].iter().filter(|x| x.1 == q).map(|(piece, dq, chance)| {
        let count = t.badges[b].draws.iter().find(|x| x.piece == *piece && x.q == *dq).map_or(1, |x| x.count);
        ((if *piece { count } else { t.cost[q][0] * count }) as usize, *chance)
    }).collect())).collect() })[badge][q]
}

/// One pool's chances after these pulls from an empty collection, straight from the game's published odds (they
/// already hold the guarantees), cached.
fn plan_dist(pool: usize, pulls: &[(Spot, u32)], chosen: &[(usize, i32)]) -> std::rc::Rc<Known> {
   use std::{cell::RefCell, collections::HashMap, rc::Rc};
    thread_local!(static DISTS: RefCell<HashMap<(usize, Vec<(Spot, u32)>, Chosen), Rc<Known>, Quick>> = Default::default());
    // most pools are not open yet: nothing pulled, nothing held
    thread_local!(static EMPTY: RefCell<HashMap<usize, Rc<Known>>> = RefCell::new(HashMap::new()));
    let bare = chosen.is_empty() && !pulls.iter().any(|x| x.0.pool == pool && x.1 > 0);
    if bare { if let Some(d) = EMPTY.with(|c| c.borrow().get(&pool).cloned()) { return d; } }
    let mut here: Vec<(Spot, u32)> = pulls.iter().filter(|x| x.0.pool == pool && x.1 > 0).copied().collect();
    here.sort();
    let held: Chosen = chosen.iter().filter(|x| tables().relics[x.0].pool == Some(pool)).copied().collect();
    let key = (pool, here, held);
    if let Some(d) = DISTS.with(|c| c.borrow().get(&key).cloned()) { return d; }
   let t = tables();
    let p = &t.pools[pool];
    let mut d = Dist::zero(p);
    for q in 0..4 {
        let cost = &t.cost[q];
        let top = cost[5] as usize;
        // relics of one quality differ only by element (the Elemental Badge aims at one)
        let mut spare = 0.0;
        let stars = |under: [f64; 6]| {
            // at least this many shards: each star, up to 5
            let mut reach = [0.0; 6];
            for k in 0..6 { reach[k] = (1.0 - under[k]).clamp(0.0, 1.0); }
            (reach[0], std::array::from_fn::<f64, 6, _>(|k| reach[k] - if k < 5 { reach[k + 1] } else { 0.0 }))
        };
        // per element: its odds, and the stars they give a relic of which nothing is held by name
        let mut kinds: Vec<(usize, Vec<(usize, f64)>, (f64, [f64; 6]))> = Vec::with_capacity(5);
        let of = |e: usize| p.by_q[q].iter().filter(|x| t.relics[p.relics[**x]].e == e).count() as f64;
        for l in &p.by_q[q] {
            let e = t.relics[p.relics[*l]].e;
            let at = match kinds.iter().position(|k| k.0 == e) { Some(k) => k, None => {
                let mut parcels: Vec<(usize, f64)> = vec![];
                for (s, n) in &key.1 {
                    if s.element.is_some_and(|x| x != e) { continue; }
                    let among = s.element.map_or(p.by_q[q].len() as f64, of);
                    if s.badge >= t.badges.len() {          // bought: one whole relic of its colour
                        if BOUGHT[s.badge - t.badges.len()].1 == q { parcels.push((cost[0] as usize, *n as f64 / among)); }
                        continue;
                    }
                    for (size, chance) in parcels_of(s.badge, q) { parcels.push((*size, *n as f64 * chance / among)); }
                }
                let g = odds_kept(q, &parcels, top);
                let mean: f64 = parcels.iter().map(|(a, r)| *a as f64 * r).sum();
                let kept: f64 = top as f64 - g.short;
                spare += (mean - kept).max(0.0) * of(e);
                let plain = stars(g.under);
                kinds.push((e, parcels, plain));
                kinds.len() - 1
            } };
            // shards held by name count on top of whatever the pulls bring
            let held = key.2.iter().find(|x| x.0 == p.relics[*l]).map_or(0, |x| x.1);
            let (own, star) = if held == 0 { kinds[at].2 } else { let up = odds_all(&kinds[at].1, top); stars(std::array::from_fn(|k| up[(cost[k] - held).max(0) as usize])) };
            d.star[*l][..6].copy_from_slice(&star);
            d.owned += own;
        }
        // shards past 5 stars are dismantled for star 6 of a relic that has 5
        let full: f64 = p.by_q[q].iter().map(|l| d.star[*l][5]).sum();
        if full > 0.0 {
            let six = (spare / (t.universal[q].0 * t.universal[q].1) as f64 / full).min(1.0);
            for l in &p.by_q[q] { let x = d.star[*l][5]; d.star[*l][6] = x * six; d.star[*l][5] = x * (1.0 - six); }
        }
    }
    for (j, (_, local)) in p.sets.iter().enumerate() {
        for (s, need) in [0, STAR3, 6].into_iter().enumerate() { d.sets[j][s] = local.iter().map(|l| d.star[*l][need..].iter().sum::<f64>()).product(); }
    }
    let d = Rc::new(Known { d, part: Default::default() });
    if bare { EMPTY.with(|c| c.borrow_mut().insert(pool, d.clone())); }
    DISTS.with(|c| { let mut c = c.borrow_mut(); if c.len() >= HELD { c.clear(); } c.insert(key, d.clone()); });
    d
}
/// Are all these in badge pools? Then `Pools` can add them up.
fn pooled(chosen: &[(usize, i32)]) -> bool { chosen.iter().all(|x| tables().relics[x.0].pool.is_some()) }
fn plan_pools(pulls: &[(Spot, u32)], chosen: &[(usize, i32)], level: u32, weight: &[f64]) -> Pools { Pools::new((0..tables().pools.len()).map(|p| plan_dist(p, pulls, chosen)).collect(), level, weight) }
fn plan_rules(level: u32, weight: &[f64]) -> Rules { Rules { slots: [[level.max(1); 4]; 5], sets: true, slotting: true, weight: weight.to_vec() } }
fn plan_world<'a>(c: &'a Collection, pulls: &[(Spot, u32)], chosen: &[(usize, i32)]) -> World<'a> {
    let loose = (0..c.shards.len()).filter(|i| tables().relics[*i].pool.is_none() && c.star(*i).is_some()).collect();
    World { c, dists: (0..tables().pools.len()).map(|p| plan_dist(p, pulls, chosen).d.clone()).collect(), loose }
}
/// Relics held by name that no badge pool holds: they are only in the collection.
fn plan_collection(chosen: &[(usize, i32)]) -> Collection {
    let mut c = Collection::empty();
    for &(i, n) in chosen { if tables().relics[i].pool.is_none() { c.shards[i] = n; } }
    c
}
/// Expected raw stats and relics owned after these pulls, all 20 slots at `level`.
pub fn plan_stats(pulls: &[(Spot, u32)], chosen: &[(usize, i32)], level: u32, weight: &[f64]) -> (crate::battle::Stats, f64) {
    if pooled(chosen) {
        let w = plan_pools(pulls, chosen, level, weight);
        return (tables().props.iter().cloned().zip(w.sum(weight, None)).filter(|x| x.1 > 0.0).collect(), w.dists.iter().map(|d| d.owned).sum());
    }
    let c = plan_collection(chosen);
    let w = plan_world(&c, pulls, chosen);
    let x = sum(&w.stats(&plan_rules(level, weight)));
    (tables().props.iter().cloned().zip(x).filter(|x| x.1 > 0.0).collect(), w.dists.iter().map(|d| d.owned).sum())
}
/// Expected raw stats after these pulls when the 20 slots differ by a step: `more` of them are at `next`, the others at `now`
/// (slot level, and by stat what a Season Level multiplies the relics by; sets have no level). The slots that are ahead are those
/// where a step adds the most by `weight`, one after the other. `named`: relics held by name, each at 0 stars.
pub fn plan_slots(pulls: &[(Spot, u32)], named: &[usize], now: &(u32, Vec<f64>), next: &(u32, Vec<f64>), more: usize, weight: &[f64]) -> crate::battle::Stats {
    let t = tables();
    let chosen: Chosen = named.iter().map(|i| (*i, t.cost[t.relics[*i].q][0])).collect();
    let w = plan_pools(pulls, &chosen, now.0, weight);
    let sides = [now, next];
    let val = |r: &Relic, p: usize, s: usize| t.stat(r, sides[s].0.max(1), p) * sides[s].1[p];
    // (relic, chance to own it, its stars' share of the main and the star stat when owned)
    let mut held: [Vec<(&Relic, f64, f64, f64)>; 5] = Default::default();
    for (pool, d) in t.pools.iter().zip(&w.dists) {
        for (star, i) in d.star.iter().zip(&pool.relics) {
            let own: f64 = star.iter().sum();
            if own <= 0.0 { continue; }
            let rel = &t.relics[*i];
            let (mut a, mut b) = (0.0, 0.0);
            for k in 0..7 { a += star[k] * t.stars[k][rel.main]; b += star[k] * t.stars[k][rel.star]; }
            held[rel.e].push((rel, own, a / own, b / own));
        }
    }
    // a relic no badge pool holds: owned for certain
    for r in named.iter().map(|i| &t.relics[*i]).filter(|r| r.pool.is_none()) { held[r.e].push((r, 1.0, t.stars[0][r.main], t.stars[0][r.star])); }
    let up = 1.0 + t.slot_add;
    // an element's relics with `h` of its four slots ahead; what is not in a slot has the lowest one's level
    let element = |e: usize, h: usize| -> Vec<f64> {
        let low = (h == 4) as usize;
        let mut x = vec![0.0; t.props.len()];
        let mut list: Vec<(f64, &(&Relic, f64, f64, f64))> = vec![];
        for r in &held[e] {
            let (m, s) = (val(r.0, r.0.main, low), val(r.0, r.0.star, low));
            x[r.0.main] += r.1 * r.2 * m;
            x[r.0.star] += r.1 * r.3 * s;
            list.push(((weight[r.0.main] * r.2 * m + weight[r.0.star] * r.3 * s) * (up - 1.0), r));
        }
        list.retain(|x| x.0 > 0.0);
        list.sort_by(|a, b| b.0.total_cmp(&a.0));
        let mut full = [1.0, 0.0, 0.0, 0.0];
        for (_, &(r, own, a, b)) in list {
            for k in 0..4 {
                let (pr, s) = (full[k] * own, (k < h) as usize);
                x[r.main] += pr * a * (up * val(r, r.main, s) - val(r, r.main, low));
                x[r.star] += pr * b * (up * val(r, r.star, s) - val(r, r.star, low));
            }
            for k in (0..4).rev() { full[k] = full[k] * (1.0 - own) + if k > 0 { full[k - 1] * own } else { 0.0 }; }
            if full.iter().sum::<f64>() < 1e-9 { break; }
        }
        x
    };
    let worth = |x: &[f64]| x.iter().zip(weight).map(|(a, b)| a * b).sum::<f64>();
    let mut at: Vec<(usize, Vec<f64>, Option<Vec<f64>>)> = (0..5).map(|e| (0, element(e, 0), (more > 0).then(|| element(e, 1)))).collect();
    for _ in 0..more {
        let gain = |x: &(usize, Vec<f64>, Option<Vec<f64>>)| x.2.as_ref().map(|n| worth(n) - worth(&x.1));
        let Some((e, _)) = at.iter().enumerate().filter_map(|(e, x)| gain(x).map(|g| (e, g))).fold(None, |b: Option<(usize, f64)>, x| if b.is_none_or(|b| x.1 > b.1) { Some(x) } else { b }) else { break };
        let h = at[e].0 + 1;
        let now = at[e].2.take().unwrap();
        at[e] = (h, now, (h < 4).then(|| element(e, h + 1)));
    }
    let mut x = vec![0.0; t.props.len()];
    for (_, v, _) in &at { for (a, b) in x.iter_mut().zip(v) { *a += b; } }
    for (_, i, v) in &w.sets { x[*i] += v; }
    t.props.iter().cloned().zip(x).filter(|x| x.1 > 0.0).collect()
}
/// Pulls made one batch after the other, each where it gains the most, as `plan_choose` and `put` would.
pub struct Drawer<'a> { pub pulls: Pulls, w: Pools, weight: &'a [f64] }
impl<'a> Drawer<'a> {
    pub fn new(pulls: Pulls, level: u32, weight: &'a [f64]) -> Self { let w = plan_pools(&pulls, &[], level, weight); Drawer { pulls, w, weight } }
    /// Makes the next `n` pulls of a badge; false when it has nowhere to go.
    pub fn pull(&mut self, badge: usize, n: u32, look: u32, pools: &[usize]) -> bool {
        let best = spots(badge, pools).into_iter().map(|s| {
            let had = self.pulls.iter().find(|x| x.0 == s).map_or(0, |x| x.1);
            let mut then: Pulls = self.pulls.iter().filter(|x| x.0.pool == s.pool && x.0 != s).copied().collect();
            then.push((s, had + n.max(look)));
            let d = plan_dist(s.pool, &then, &[]);
            (self.w.sum(self.weight, Some((s.pool, &d))).iter().zip(self.weight).map(|(a, b)| a * b).sum::<f64>(), s)
        }).max_by(|a, b| a.0.total_cmp(&b.0));
        let Some((_, s)) = best else { return false }; put(&mut self.pulls, s, n); let d = plan_dist(s.pool, &self.pulls, &[]); self.w.change(s.pool, d, self.weight); true
    }
}
/// Where the next `n` pulls of a badge gain the most (per stat `weight`, looking `look` pulls ahead), given the pulls made.
pub fn plan_choose(pulls: &[(Spot, u32)], chosen: &[(usize, i32)], badge: usize, n: u32, look: u32, pools: &[usize], level: u32, weight: &[f64]) -> Option<Spot> {
    if pooled(chosen) {
        let w = plan_pools(pulls, chosen, level, weight);
        return spots(badge, pools).into_iter().map(|s| {
            let had = pulls.iter().find(|x| x.0 == s).map_or(0, |x| x.1);
            let mut then: Pulls = pulls.iter().filter(|x| x.0.pool == s.pool && x.0 != s).copied().collect();
            then.push((s, had + n.max(look)));
            let d = plan_dist(s.pool, &then, chosen);
            (w.sum(weight, Some((s.pool, &d))).iter().zip(weight).map(|(a, b)| a * b).sum::<f64>(), s)
        }).max_by(|a, b| a.0.total_cmp(&b.0)).map(|x| x.1);
    }
    let c = plan_collection(chosen);
    let w = plan_world(&c, pulls, chosen);
    let r = plan_rules(level, weight);
    spots(badge, pools).into_iter().map(|s| {
        let mut then: Pulls = pulls.to_vec();
        put(&mut then, s, n.max(look));
        let d = plan_dist(s.pool, &then, chosen);
        (sum(&w.stats_with(&r, Some((s.pool, &d.d)))).iter().zip(weight).map(|(a, b)| a * b).sum::<f64>(), s)
    }).max_by(|a, b| a.0.total_cmp(&b.0)).map(|x| x.1)
}
/// Chances of holding relic `i` at 0..6 stars after these pulls and picks (the rest: not held).
pub fn plan_star(pulls: &[(Spot, u32)], chosen: &[(usize, i32)], i: usize) -> [f64; 7] {
    let t = tables();
    let Some(p) = t.relics[i].pool else { return [0.0; 7] };
    plan_dist(p, pulls, chosen).star[t.pools[p].relics.iter().position(|x| *x == i).unwrap()]
}
/// Chances per relic of 0..6 stars after these pulls and picks, for every relic of every pool.
pub fn plan_all(pulls: &[(Spot, u32)], chosen: &[(usize, i32)]) -> Vec<(usize, [f64; 7])> {
    let t = tables();
    (0..t.pools.len()).flat_map(|p| { let d = plan_dist(p, pulls, chosen); t.pools[p].relics.iter().copied().zip(d.star.clone()).collect::<Vec<_>>() }).collect()
}
pub fn put(pulls: &mut Pulls, s: Spot, n: u32) { match pulls.iter_mut().find(|x| x.0 == s) { Some(x) => x.1 += n, None => pulls.push((s, n)) } }

// ------------------------------------------------------------------ JSON front (api.rs op "badges")
fn js(x: f64) -> String { if x.is_finite() { let r = (x * 1e4).round() / 1e4; format!("{}", if r == 0.0 { 0.0 } else { r }) } else { "null".into() } }
fn text(s: &str) -> String { format!("\"{}\"", s.replace('\\', "\\\\").replace('"', "\\\"")) }
fn list(v: impl IntoIterator<Item = String>) -> String { format!("[{}]", v.into_iter().collect::<Vec<_>>().join(",")) }
fn gain_json(g: &Gain, stats: bool) -> String {
    let t = tables();
    let mut o = format!("{{\"power\":{},\"strength\":{}", js(g.power), js(g.strength));
    if stats { o += &format!(",\"stats\":{{{}}}", g.stats.iter().enumerate().filter(|x| x.1.abs() > 1e-6).map(|(i, v)| format!("{}:{}", text(&t.props[i]), if t.float[i] { format!("{:.8}", v / 10000.0) } else { js(*v) })).collect::<Vec<_>>().join(",")); }
    o + "}"
}
fn spot_json(s: &Spot) -> String {
    let p = &tables().pools[s.pool];
    format!("\"region\":{},\"island\":{},\"name\":{}{}", p.id, text(&p.island), text(&p.name), s.element.map(|e| format!(",\"element\":{}", text(ELEMENTS[e]))).unwrap_or_default())
}

/// The request's collection, slots, rules and questions. Errors are plain words.
pub struct Request { pub c: Collection, pub slots: [[u32; 4]; 5], pub ask: Ask, pub sets: bool, pub slotting: bool, pub by_power: bool, pub target: Option<(usize, usize)>, pub stats: bool }
pub fn read(r: &Json) -> Result<Request, String> {
    let t = tables();
    let mut c = Collection::empty();
    for x in r.get("relics").arr() {
        let id = if let Json::Num(n) = x { *n } else { x.get("id").f() } as i64;
        let i = t.relic(id).ok_or(format!("unknown relic {id}"))?;
        let star = if x.has("star") { x.get("star").f() as i64 } else { 0 };
        if !(-1..=6).contains(&star) { return Err(format!("relic {id}: star must be 0 to 6, or -1 for shards only")); }
        c.set(i, star, x.get("shards").f().max(0.0) as i32);
    }
    for (q, u) in t.universal.iter().enumerate() { c.universal[q] = r.get("universal").get(&u.2.to_string()).f() as i32; }
    let mut slots = [[1u32; 4]; 5];
    for (e, n) in ELEMENTS.iter().enumerate() { for (s, v) in r.get("slots").get(n).arr().iter().take(4).enumerate() { slots[e][s] = v.f().max(1.0) as u32; } }
    let pools = r.get("regions").arr().iter().map(|x| { let id = x.f() as i64; t.pools.iter().position(|p| p.id == id).ok_or(format!("unknown region {id}")) }).collect::<Result<Vec<_>, _>>()?;
    if pools.is_empty() { return Err("regions: list the open relic regions".into()); }
    let or = |k: &str, d: f64| if r.has(k) { r.get(k).f() } else { d };
    let new = c.owned() == 0 && !r.has("first");
    let luck = t.badges.iter().map(|b| {
        let mut l = Luck::fresh(b);
        l.first &= new || r.get("first").arr().iter().any(|x| x.f() as i64 == b.item);
        for (k, d) in b.draws.iter().enumerate() { if d.pity > 0 { l.since[k] = r.get("since").get(&b.item.to_string()).get(QUALITIES[d.q]).f() as u32; } }
        l
    }).collect();
    let target = if r.get("target").is_null() { None } else {
        let id = r.get("target").get("id").f() as i64;
        Some((t.relic(id).filter(|i| t.relics[*i].pool.is_some()).ok_or(format!("relic {id} is in no region's pool"))?, r.get("target").get("star").f() as usize))
    };
    Ok(Request { c, slots, sets: !r.has("sets") || r.get("sets").b(), slotting: !r.has("slotting") || r.get("slotting").b(), by_power: r.get("by").s() == "power", target, stats: !r.has("stats_out") || r.get("stats_out").b(),
        ask: Ask { pools, held: t.badges.iter().map(|b| r.get("held").get(&b.item.to_string()).f()).collect(), luck, horizon: or("horizon", 20.0).clamp(1.0, 300.0) as usize, far: or("far", 300.0).clamp(0.0, 1000.0) as usize, runs: or("runs", 300.0).clamp(20.0, 5000.0) as usize, seed: or("seed", 1.0) as u64,
            slot_cap: if r.has("subrank") { t.slot_cap(r.get("subrank").s()).ok_or("subrank: unknown")? } else { u32::MAX } } })
}

/// `base`: base ATK, DEF, HP, SPD. `strength`: fight score with these raw relic stats worn (None = Power only).
pub fn answer(q: &Request, base: impl Fn(&str) -> f64, strength: Option<&dyn Fn(&[f64]) -> f64>) -> String {
    let t = tables();
    let power = power_weights(base);
    let by_power = q.by_power || strength.is_none();
    let world = World::new(&q.c);
    let mut rules = Rules { slots: q.slots, sets: q.sets, slotting: q.slotting, weight: power.clone() };
    // measure the strength of each stat around what is worn now
    let zero = sum(&world.stats(&rules));
    let mut curves = vec![Curve::default(); t.props.len()];
    if let Some(f) = strength {
        let start = f(&zero);
        for p in 0..t.props.len() {
            let mut unit = 0.0f64;
            for pool in &q.ask.pools { for i in &t.pools[*pool].relics { let r = &t.relics[*i]; let lv = *q.slots[r.e].iter().max().unwrap(); if r.main == p || r.star == p { unit = unit.max(t.stat(r, lv, p) * (1.0 + t.slot_add)); } } }
            if unit == 0.0 { unit = t.sets.iter().flat_map(|s| s.steps.iter().flatten()).filter(|x| x.0 == p).map(|x| x.1).fold(0.0, f64::max); }
            if unit == 0.0 { continue; }
            let c = &mut curves[p];
            for k in [0.0, 1.0, 4.0, 16.0, 64.0] { let mut x = zero.clone(); x[p] += k * unit; c.x.push(k * unit); c.y.push(if k == 0.0 { 0.0 } else { f(&x) - start }); }
        }
    }
    let values = Values { power, strength: curves, zero, by_power };
    rules.weight = values.weights();
    let have = sum(&world.stats(&rules));
    let owned = q.c.owned();
    let a = Advisor { world, rules, values, ask: q.ask.clone() };
    let mut badges = vec![];
    for (b, bd) in t.badges.iter().enumerate() {
        let rows = a.rank(b);
        badges.push(format!("{{\"badge\":{},\"name\":{},\"held\":{},\"pulls\":{},\"regions\":{}}}", bd.item, text(&bd.name), js(q.ask.held[b]), (q.ask.held[b] / bd.per) as i64, list(rows.iter().map(|r| {
            let mv = match (r.move_after, r.move_to) { (Some(n), Some(s)) => format!("{{\"after\":{n},{}}}", spot_json(&s)), _ => "null".into() };
            format!("{{{},\"next\":{},\"next_new\":{},\"mean\":{},\"mean_sets\":{},\"mean_new\":{},\"curve\":{},\"move\":{mv},\"sets\":{}}}", spot_json(&r.spot), gain_json(&r.next, q.stats), js(r.next_new), gain_json(&r.mean, q.stats), gain_json(&r.sets, false), js(r.mean_new),
                list(r.curve.iter().map(|c| format!("[{},{},{}]", c.0, js(c.1), js(c.2)))),
                list(r.chances.iter().map(|(s, k, was, is)| format!("{{\"id\":{},\"name\":{},\"step\":{},\"now\":{},\"after\":{}}}", t.sets[*s].id, text(&t.sets[*s].name), text(["owned", "3 stars", "6 stars"][*k]), js(*was), js(*is)))))
        }))));
    }
    let plan = list(a.plan().iter().map(|p| format!("{{\"badge\":{},\"pulls\":{},\"gain\":{},\"one_region\":{},\"even_split\":{},\"stays\":{}}}", t.badges[p.badge].item, p.pulls, js(p.gain), js(p.one_region), js(p.even),
        list(p.stays.iter().map(|s| format!("{{{},\"pulls\":{},\"gain\":{}}}", spot_json(&s.spot), s.pulls, js(s.gain)))))));
    let steps = list(a.slot_steps().iter().map(|(e, s, lv, m, g)| format!("{{\"element\":{},\"slot\":{},\"to\":{lv},\"cost\":{{{}}},\"gain\":{}}}", text(ELEMENTS[*e]), s + 1, m.iter().map(|(i, v)| format!("\"{i}\":{}", js(*v))).collect::<Vec<_>>().join(","), gain_json(g, false))));
    let target = q.target.map_or("null".into(), |(i, star)| {
        let r = &t.relics[i];
        let p = r.pool.unwrap();
        format!("{{\"id\":{},\"name\":{},\"region\":{},\"open\":{},\"star\":{star},\"pulls\":{}}}", r.id, text(&r.name), t.pools[p].id, q.ask.pools.contains(&p), list((0..t.badges.len()).filter_map(|b| pulls_for(i, star, b, &q.c, &q.ask.luck[b], 2000, q.ask.seed).map(|x| format!("{{\"badge\":{},\"mean\":{},\"half\":{},\"most\":{}}}", t.badges[b].item, js(x.0), x.1, x.2)))))
    });
    format!("{{\"by\":{},\"horizon\":{},\"now\":{{\"owned\":{owned},\"power\":{}}},\"badges\":{},\"plan\":{plan},\"slot_steps\":{steps},\"target\":{target}}}", text(if by_power { "power" } else { "strength" }), q.ask.horizon, js(a.values.power_of(&have)), list(badges))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fresh(b: usize) -> Luck { Luck::fresh(&tables().badges[b]) }

    #[test]
    fn tables_have_every_pool_and_set() {
        let t = tables();
        assert_eq!((t.pools.len(), t.badges.len()), (20, 5));
        assert_eq!(t.pools.iter().map(|p| p.relics.len()).sum::<usize>(), 1570);
        assert_eq!(t.sets.iter().filter(|s| s.parts.len() == 2).count(), 10); // Mythic sets shared by two regions
        assert_eq!(t.cost[1], vec![30, 60, 120, 210, 330, 480]);
        assert_eq!(t.universal[1].0, 60);
    }

    /// The game publishes each badge's long-run odds (TbGachaPityProbabilityInfo): the guarantees as modelled must give them.
    #[test]
    fn planned_odds_match_simulated_pulls() {
        let c = Collection::empty();
        for (badge, n) in [(0usize, 100usize), (0, 1000), (1, 60), (1, 600), (2, 40), (2, 400), (3, 60), (4, 60)] {
            for pool in [0usize, 5] {
                let spot = Spot { badge, pool, element: tables().badges[badge].element.then_some(1) };
                let mut l = Luck::fresh(&tables().badges[badge]);
                l.first = false;
                let kinds = streams(badge, &l, 4096, 400, true, 7);
                let sim = simulate(spot, &c, false, &kinds, &[], &[n], 7).pop().unwrap();
                let odds = plan_dist(pool, &[(spot, n as u32)], &[]);
                let stars = |d: &Dist| d.star.iter().map(|s| s.iter().enumerate().map(|(k, x)| k as f64 * x).sum::<f64>()).sum::<f64>();
                println!("badge {badge} pool {pool} pulls {n}: owned {:.2} / {:.2}, stars {:.2} / {:.2}", sim.owned, odds.owned, stars(&sim), stars(&odds));
                assert!((sim.owned - odds.owned).abs() < 0.03 * sim.owned + 0.4, "owned {} {}", sim.owned, odds.owned);
                assert!((stars(&sim) - stars(&odds)).abs() < 0.05 * stars(&sim) + 0.6, "stars {} {}", stars(&sim), stars(&odds));
            }
        }
    }

    #[test]
    fn bought_relics_follow_the_number_of_relics() {
        let t = tables();
        let open: Vec<usize> = (0..6).collect();
        for b in 5..8 {
            let mut pulls: Pulls = vec![];
            for _ in 0..300 { let s = bought_spot(b, &pulls, &open).unwrap(); put(&mut pulls, s, 1); }
            let q = BOUGHT[b - 5].1;
            let all: usize = open.iter().map(|p| t.pools[*p].by_q[q].len()).sum();
            for p in &open {
                let got: u32 = pulls.iter().filter(|x| x.0.pool == *p).map(|x| x.1).sum();
                assert!((got as f64 - 300.0 * t.pools[*p].by_q[q].len() as f64 / all as f64).abs() <= 1.0, "badge {b}, pool {p}: {got}");
            }
        }
        assert!(bought_spot(5, &vec![], &[]).is_none());
    }

    #[test]
    fn long_run_odds_match_the_published_ones() {
        let t = tables();
        for (b, want) in t.published.iter().enumerate() {
            let n = 400_000;
            let k = &streams(b, &fresh(b), n, 1, false, 3)[0];
            for (piece, q, p) in want {
                let got = k.iter().filter(|x| { let d = &t.badges[b].draws[**x as usize]; d.piece == *piece && d.q == *q }).count() as f64 / n as f64;
                assert!((got - p).abs() < 0.0006 + 0.03 * p, "{} {} {piece}: {got} published {p}", t.badges[b].name, QUALITIES[*q]);
            }
        }
    }

    #[test]
    fn guarantees_hold() {
        for b in 0..5 {
            let bd = &tables().badges[b];
            let k = &streams(b, &fresh(b), 5000, 1, false, 9)[0];
            for (i, d) in bd.draws.iter().enumerate().filter(|x| x.1.pity > 0) {
                let mut gap = 0;
                for x in k { gap += 1; if *x as usize == i || (bd.draws[*x as usize].q > d.q && !bd.draws[*x as usize].piece) { gap = 0; } assert!(gap <= d.pity as usize, "{} {i}", bd.name); }
            }
        }
    }

    #[test]
    fn stars_duplicates_and_universal_shards() {
        let t = tables();
        let p = &t.pools[1];
        let l = p.by_q[1][0];
        let c = Collection::empty();
        let mut r = Run::new(p, &c, false);
        r.gain(l, 29);
        assert_eq!(r.star(l), None);
        r.gain(l, 1);
        assert_eq!(r.star(l), Some(0));
        r.gain(l, 30); // a duplicate
        assert_eq!(r.star(l), Some(1));
        r.gain(l, 420);
        assert_eq!(r.star(l), Some(5));
        r.gain(l, 179); // 180 spare shards = 60 universal = star 6
        assert_eq!(r.star(l), Some(5));
        r.gain(l, 1);
        assert_eq!(r.star(l), Some(6));
    }

    #[test]
    fn slots_take_the_best_four_and_levels_stay_with_the_slots() {
        let t = tables();
        let mut c = Collection::empty();
        // five ATK relics of one element: four slotted (+20%, slot levels), one at the lowest slot level
        let atk = t.props.iter().position(|x| x == "Attack").unwrap();
        let e = 2;
        let mut ids: Vec<usize> = (0..t.relics.len()).filter(|i| t.relics[*i].main == atk && t.relics[*i].e == e && t.relics[*i].q == 1).collect();
        let curve = t.relics[*ids.last().unwrap()].curve;
        ids.retain(|i| t.relics[*i].curve == curve);
        for i in &ids[..5] { c.set(*i, 0, 0); }
        let mut weight = vec![0.0; t.props.len()];
        weight[atk] = 1.0;
        let mut r = Rules { slots: [[3, 5, 7, 9]; 5], sets: false, slotting: true, weight };
        let x = World::new(&c).stats(&r).0;
        let v = |lv| t.stat(&t.relics[ids[0]], lv, atk);
        assert!((x[atk] - (1.2 * (v(3) + v(5) + v(7) + v(9)) + v(3))).abs() < 1e-6);
        r.slotting = false;
        assert!((World::new(&c).stats(&r).0[atk] - 5.0 * v(3)).abs() < 1e-6);
    }

    #[test]
    fn set_bonus_needs_no_slot_and_adds_per_step() {
        let t = tables();
        let s = t.sets.iter().find(|s| s.parts.len() == 1 && s.parts[0].is_some()).unwrap();
        let r = Rules { slots: [[1; 4]; 5], sets: true, slotting: true, weight: vec![1.0; t.props.len()] };
        let mut c = Collection::empty();
        for i in &s.pieces[..3] { c.set(*i, 0, 0); }
        assert_eq!(World::new(&c).stats(&r).1.iter().sum::<f64>(), 0.0);
        for (star, steps) in [(0, 1), (3, 2), (5, 2), (6, 3)] {
            for i in &s.pieces { c.set(*i, star, 0); }
            let want: f64 = s.steps[..steps].iter().flatten().map(|x| x.1).sum();
            assert!((World::new(&c).stats(&r).1.iter().sum::<f64>() - want).abs() < 1e-9, "{star}");
        }
    }

    #[test]
    fn next_pull_is_exact() {
        // simulated single pulls agree with the exact next pull, also when a guarantee is due
        let c = Collection::empty();
        for due in [0, 9] {
            let mut luck = fresh(1);
            luck.first = false;
            luck.since[0] = due;
            let s = Spot { badge: 1, pool: 1, element: None };
            let (d, new) = next_pull(s, &c, &luck);
            let sim = &simulate(s, &c, true, &streams(1, &luck, 1, 200_000, false, 5), &[], &[1], 5)[0];
            assert!((d.owned - sim.owned).abs() < 0.004, "{} {}", d.owned, sim.owned);
            assert!((new - if due == 9 { 1.0 } else { 0.06 }).abs() < 1e-9, "{new}");
        }
    }
}

#[cfg(test)]
mod plan_pool_tests {
    use super::*;
    /// Slots one by one: none ahead is `plan_stats` at that level, all twenty ahead is `plan_stats` at the next.
    #[test]
    fn slots_one_by_one_end_on_whole_levels() {
        let t = tables();
        let (one, weight) = (vec![1.0; t.props.len()], vec![1.0; t.props.len()]);
        let pulls: Pulls = [0usize, 1, 2, 3].iter().flat_map(|b| spots(*b, &[0, 1]).into_iter().take(2).map(|s| (s, 120))).collect();
        let same = |a: &crate::battle::Stats, b: &crate::battle::Stats| a.len() == b.len() && a.iter().all(|(p, v)| (v / b[p] - 1.0).abs() < 1e-9);
        for lv in [1, 7, 15] {
            let at = |more| plan_slots(&pulls, &[], &(lv, one.clone()), &(lv + 1, one.clone()), more, &weight);
            assert!(same(&at(0), &plan_stats(&pulls, &[], lv, &weight).0) && same(&at(20), &plan_stats(&pulls, &[], lv + 1, &weight).0));
            let sums: Vec<f64> = (0..=20).map(|n| at(n).values().sum()).collect();
            assert!(sums.windows(2).all(|x| x[1] >= x[0]), "{sums:?}");
        }
    }

    /// `Pools` gives what `World` gives, bit for bit, for many collections, levels and weights, with and without a changed pool.
    #[test]
    fn pools_add_up_like_the_world() {
        let t = tables();
        let mut r = Rng::new(7);
        for round in 0..400 {
            let mut pulls: Pulls = vec![];
            let open: Vec<usize> = (0..1 + r.below(t.pools.len())).collect();
            for _ in 0..r.below(12) { let b = r.below(t.badges.len()); let s = spots(b, &open); let s = s[r.below(s.len())]; put(&mut pulls, s, [1, 10, 100, 2000][r.below(4)] * (1 + r.below(9) as u32)); }
            let weight: Vec<f64> = (0..t.props.len()).map(|_| if r.below(5) == 0 { 0.0 } else { r.unit() }).collect();
            let level = 1 + r.below(30) as u32;
            let c = plan_collection(&[]);
            let (w, rules, p) = (plan_world(&c, &pulls, &[]), plan_rules(level, &weight), plan_pools(&pulls, &[], level, &weight));
            let bits = |v: Vec<f64>| v.iter().map(|x| x.to_bits()).collect::<Vec<_>>();
            assert_eq!(bits(sum(&w.stats(&rules))), bits(p.sum(&weight, None)), "round {round}");
            for s in spots(r.below(t.badges.len()), &open) {
                let mut then = pulls.clone();
                put(&mut then, s, 100);
                let d = plan_dist(s.pool, &then, &[]);
                assert_eq!(bits(sum(&w.stats_with(&rules, Some((s.pool, &d.d))))), bits(p.sum(&weight, Some((s.pool, &d)))), "round {round} {s:?}");
            }
        }
    }
}
