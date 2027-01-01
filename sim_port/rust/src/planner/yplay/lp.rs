//! One plan: which upgrade when is worked out together with everything that pays for it, day by day.
//!
//! The plan as it was really played is a ledger: every stock on every day, and what each upgrade and use put in or took out.
//! One linear problem decides changes to it all at once: a piece of an upgrade some days earlier or later (worth: the playback's
//! own Power gain an evening) and every purchase, sale and run. The playback then says what really comes of it, and what was
//! really played is what the next step begins with (facts.md FG153). No rules of play in here. The solver is HiGHS (vendor/highs).
use super::*;
use std::collections::{BTreeMap, BTreeSet, HashSet};

/// Days a piece may move earlier or later in one step; steps repeat.
const EARLY: [usize; 7] = [1, 2, 4, 8, 14, 30, 60];
const LATE: [usize; 5] = [1, 4, 10, 25, 60];
/// Days between two Power questions about a piece; what lies between is a straight line.
const EVERY: usize = 5;
/// The purchases a step looked at, kept for the next one: (day, use).
pub type Known = HashSet<(u32, u32)>;

/// What a plan really did, and that as a plan of its own.
pub struct Ledger<'a> { m: &'a Model, nd: usize, /** the score of each evening */ pub log: Vec<f64>, power: Vec<f64>, lv: Vec<Vec<i32>>, have: Vec<Vec<f64>>, used: Vec<Vec<(u32, f64)>>, done: Vec<f64>, hold: HashMap<usize, &'a [f64]>, /** log Power of an evening with one ladder elsewhere: (day, ladder, level) */ asked: RwLock<HashMap<(usize, usize, i32), f64>>, pub canon: Plan, /** edges of the stretches worked out by themselves: no move over one. None = one whole */ pub cuts: Vec<usize> }
/// The moves a step may make, and for each piece among them the evenings on which its worth is asked.
struct Moves { all: Vec<(usize, usize, usize, usize)>, span: BTreeMap<(usize, usize), (usize, usize)>, want: Vec<((usize, usize), Vec<usize>)> }
/// A piece of a ladder: from level, to level, the day it is taken (the number of days = not taken).
type Piece = (usize, usize, usize);
/// A change of one piece's day: (column, day it is taken now, day it would be).
type Move = (usize, usize, usize);
/// The linear problem: every column a change, every row a stock, a limit or an order of upgrades.
pub struct Problem { lo: Vec<f64>, hi: Vec<f64>, obj: Vec<f64>, at: Vec<(u32, u32, f64)>, rl: Vec<f64>, ru: Vec<f64>, own: Vec<usize>, nu: usize, uses: Vec<(usize, usize, usize)>, by: HashMap<(usize, usize), Vec<Move>>, pieces: BTreeMap<usize, Vec<Piece>>, pub told: String, nr: usize, nc: usize, no: usize, nd_: usize, moves: usize, list: Vec<(usize, usize)>, carry: Vec<(usize, usize, usize)>, okey: Vec<[u32; 5]>, lkey: Vec<[i64; 3]>, mkey: Vec<[u32; 4]>, mfrom: Vec<usize> }
impl Problem {
    fn col(&mut self, lo: f64, hi: f64, obj: f64) -> usize { self.lo.push(lo); self.hi.push(hi); self.obj.push(obj); self.lo.len() - 1 }
    fn put(&mut self, row: usize, col: usize, v: f64) { self.at.push((col as u32, row as u32, v)); }
    fn row(&mut self, terms: &[(usize, f64)], lo: f64, hi: f64) { let r = self.rl.len(); self.rl.push(lo); self.ru.push(hi); for (j, v) in terms { self.put(r, *j, *v); } }
}
/// A row for every (day, item) that something touches.
struct Rows { of: Vec<u32>, n: u32, items: usize, list: Vec<(usize, usize)> }
impl Rows { fn at(&mut self, d: usize, i: usize) -> usize { let k = d * self.items + i; if self.of[k] == u32::MAX { self.of[k] = self.n; self.n += 1; self.list.push((d, i)); } self.of[k] as usize } }

/// Which season a day is in; days between two seasons have a number of their own.
fn season(m: &Model, day: i32) -> i32 { m.seasons.iter().position(|s| s.1 <= day && day <= s.2).map_or_else(|| -1 - m.seasons.iter().filter(|s| s.2 < day).count() as i32, |x| x as i32) }

/// The uses of a day in an order in which they can be done: what others of that day are paid with comes before them, so a
/// purchase nothing else waits for comes last.
fn in_order(m: &Model, day: Vec<(u32, f64)>) -> Vec<(u32, f64)> {
    let mut need: HashMap<usize, Vec<usize>> = HashMap::new();
    for (k, (u, _)) in day.iter().enumerate() { for (i, _) in &m.uses[*u as usize].cost { let v = need.entry(*i).or_default(); if v.last() != Some(&k) { v.push(k); } } }
    let after: Vec<Vec<usize>> = day.iter().enumerate().map(|(k, (u, _))| { let mut v: Vec<usize> = gives(&m.uses[*u as usize]).flat_map(|i| need.get(&i).into_iter().flatten().copied()).filter(|q| *q != k).collect(); v.sort(); v.dedup(); v }).collect();
    // how many further uses hang on each: longest chain, a few rounds are enough (chains that close on themselves stay level)
    let mut depth = vec![0usize; day.len()];
    for _ in 0..8 { let new: Vec<usize> = after.iter().map(|a| a.iter().map(|q| 1 + depth[*q]).max().unwrap_or(0).min(8)).collect(); if new == depth { break; } depth = new; }
    let mut at: Vec<usize> = (0..day.len()).collect(); at.sort_by_key(|k| std::cmp::Reverse(depth[*k])); at.into_iter().map(|k| day[k]).collect()
}
fn gives(u: &Use) -> impl Iterator<Item = usize> + '_ { u.scaled.iter().chain(&u.flat).chain(u.pact.iter().flat_map(|p| p.1.iter().chain(&p.2))).map(|x| x.0) }

impl<'a> Ledger<'a> {
    pub fn new(m: &'a Model, states: &[State], log: Vec<f64>, used: Vec<Vec<(u32, f64)>>) -> Self {
        let nd = log.len(); let lv: Vec<Vec<i32>> = states.iter().map(|s| s.lv.clone()).collect(); let mut done = vec![0.0; nd * m.uses.len()];
        for (d, us) in used.iter().enumerate() { for (u, k) in us { done[d * m.uses.len() + *u as usize] += k; } }
        // the levels held each evening and the uses made each day, without what happens by itself; the rank is wished for the evening before
        let itself: HashSet<u32> = Self::itself(m);
        let levels = (0..m.ladders.len()).map(|n| (0..nd).map(|d| lv[if n == m.rank { d } else { d + 1 }][n] as f64).collect()).collect();
        let uses = used.iter().map(|us| { let mut day: Vec<(u32, f64)> = vec![]; for (u, k) in us { if !itself.contains(u) { owe(&mut day, *u, *k); } } in_order(m, day) }).collect();
        Ledger { m, nd, log, power: states[1..].iter().map(|s| s.last_p).collect(), have: states.iter().map(|s| s.have.clone()).collect(), lv, used, done, hold: m.hold.iter().map(|(i, x)| (*i, x.as_slice())).collect(), asked: Default::default(), canon: Plan { levels, uses }, cuts: vec![] }
    }
    pub fn score(&self) -> f64 { self.log.iter().sum::<f64>() / self.nd as f64 }
    fn itself(m: &Model) -> HashSet<u32> { m.tpbands.iter().chain(m.counted.iter().flat_map(|c| &c.1)).map(|u| *u as u32).collect() }
    fn did(&self, d: usize, u: usize) -> f64 { self.done[d * self.m.uses.len() + u] }
    fn astral(&self, lv: &[i32]) -> usize { self.m.astral.map_or(0, |a| lv[a] as usize) }
    fn factor(&self, n: usize, lv: &[i32]) -> f64 { self.m.ladders[n].factor.as_ref().map_or(1.0, |x| x.0 + x.1.iter().map(|(k, t)| t[lv[*k] as usize]).sum::<f64>()) }
    fn item_factor(&self, i: usize, lv: &[i32]) -> f64 {
        let m = self.m; let a = self.astral(lv);
        if i == m.xp { let more: f64 = m.side.iter().map(|(n, x)| x[lv[*n] as usize]).sum(); return (1.0 + m.pact[a.min(m.pact.len() - 1)]) * (1.0 + more / (1.0 + 0.01 * m.lost[lv[m.region] as usize])); }
        match m.gems { Some((g, p)) if g == i => 1.0 + m.pacts[p][a], _ => 1.0 }
    }
    /// What one use puts in and takes out on day `d`.
    fn net(&self, u: usize, d: usize) -> Amt {
        let (us, lv) = (&self.m.uses[u], &self.lv[d + 1]); let x = self.m.mult[lv[self.m.rank] as usize]; let mut o: Amt = vec![];
        for (i, c) in &us.cost { add(&mut o, *i, -c); } for (i, v) in &us.scaled { add(&mut o, *i, v * x); } for (i, v) in &us.flat { add(&mut o, *i, *v); }
        for (p, sc, fl) in &us.pact { let b = self.m.pacts[*p][self.astral(lv)]; for (i, v) in sc { add(&mut o, *i, v * x * b); } for (i, v) in fl { add(&mut o, *i, v * b); } }
        o
    }
    /// What came and went each day beside what the ledger can name.
    fn rest(&self) -> Vec<Vec<f64>> {
        let m = self.m;
        (0..self.nd).map(|d| {
            let lv = &self.lv[d + 1]; let mut k = vec![0.0; m.items.len()]; let mut us: Vec<usize> = self.used[d].iter().map(|x| x.0 as usize).collect(); us.sort(); us.dedup();
            for u in us { let x = self.did(d, u); for (i, v) in self.net(u, d) { k[i] += v * x; } }
            for (i, v) in &m.base { k[*i] += v * self.item_factor(*i, lv); }
            for (n, l) in m.ladders.iter().enumerate() {
                if !l.cum.is_empty() && !(l.s1 != 0 && m.first + d as i32 > l.s1) { let f = self.factor(n, lv); for (i, v) in &l.cum[lv[n] as usize] { k[*i] += v * f * self.item_factor(*i, lv); } }
                let (a, b) = (self.lv[d][n], lv[n]); if b > a { for st in &l.steps[a as usize..b as usize] { for (i, v) in &st.cost { k[*i] -= v; } for (i, v) in &st.gives { k[*i] += v; } } }
            }
            for (i, v) in &m.once[d] { k[*i] += v; }
            (0..k.len()).map(|i| self.have[d + 1][i] - self.have[d][i] - k[i]).collect()
        }).collect()
    }
    fn pieces(&self) -> BTreeMap<usize, Vec<Piece>> {
        let (m, nd) = (self.m, self.nd); let mut out = BTreeMap::new();
        for (n, l) in m.ladders.iter().enumerate() {
            if n == m.rank || n == m.region || l.steps.is_empty() { continue; }
            let most = if l.slots > 1 { l.slots as usize } else { 20 }; let few = 5 * l.slots as usize;      // no more than one level of all slots in one piece
            let mut c: Vec<Piece> = vec![]; let mut sum = 0;
            for d in 0..nd { let (a, b) = (self.lv[d][n] as usize, self.lv[d + 1][n] as usize); if b > a { sum += b - a; let k = if l.free { 1 } else { (b - a).div_ceil(most) }; for q in 0..k { let (x, y) = (a + (b - a) * q / k, a + (b - a) * (q + 1) / k); if y > x { c.push((x, y, d)); } } } }
            let mut a = self.lv[nd][n] as usize; let top = l.steps.len().min(a + sum / 2 + few); let mut w = 1;
            while a < top && !l.free { let b = top.min(a + w); c.push((a, b, nd)); a = b; w = (w * 2).min(most); }
            if !c.is_empty() { out.insert(n, c); }
        }
        out
    }
    /// Whether nothing but its Power bar or first day can stand in the way of a use at these levels.
    fn past(&self, u: &Use, lv: &[i32]) -> bool { (u.ur > 0 && lv[self.m.region] >= u.ur) || (u.uk > 0 && lv[self.m.rank] >= u.uk) || u.needs.iter().any(|(a, b)| lv[*a] < *b) }
    fn weak(&self, u: &Use, lv: &[i32], power: f64) -> bool { u.power > 0.0 && power < u.power && !(u.outrank > 0 && lv[self.m.rank] >= u.outrank) }
    /// Of an offer that is there once a rank (the same thing at the same price), the best that is open on day `d`.
    fn best_open(&self, u: usize, d: usize, power: f64) -> Option<usize> {
        let (day, lv, all) = (self.m.first + d as i32, &self.lv[d + 1], &self.m.uses[u].versions);
        // the playback took the best one that was open: what that one gave may have opened the next
        if let Some(v) = all.iter().rev().find(|v| self.did(d, **v) > 0.0) { return Some(*v); }
        all.iter().rev().copied().find(|v| { let x = &self.m.uses[*v]; x.d0 <= day && day <= x.d1 && !self.past(x, lv) && !self.weak(x, lv, power) })
    }

    fn moves(&self, pieces: &BTreeMap<usize, Vec<Piece>>, reach: usize) -> Moves {
        let (m, nd) = (self.m, self.nd); let power = &self.power;
        // (ladder, piece, day taken, day it would be)
        let mut moves: Vec<(usize, usize, usize, usize)> = vec![];
        for (n, c) in pieces {
            let l = &m.ladders[*n];
            for (k, (a, b, t)) in c.iter().enumerate() {
                let st = &l.steps[*a..*b]; let p = st.iter().map(|x| x.power).fold(f64::MIN, f64::max); let lo = (st.iter().map(|x| x.day).max().unwrap() - m.first).max(l.s0 - m.first).max(0) as i64; let hi = if l.s1 != 0 { (l.s1 - m.first) as i64 } else { i64::MAX / 2 };
                // not bought yet: from the last day on which it can be
                let from = if *t == nd { (hi + 1).min(nd as i64) } else { *t as i64 };
                for e in EARLY { let x = from - e as i64; if e <= reach && x >= lo && x <= hi && x < nd as i64 && (p <= 0.0 || power[x as usize] >= p) { moves.push((*n, k, *t, x as usize)); } }
                if !l.free && *t < nd { for e in LATE { if e <= reach && t + e < nd && (t + e) as i64 <= hi { moves.push((*n, k, *t, t + e)); } } if nd - t <= reach { moves.push((*n, k, *t, nd)); } }
            }
        }
        if !self.cuts.is_empty() { let of = |d: usize| self.cuts.partition_point(|c| *c <= d.min(nd - 1)); moves.retain(|x| of(x.2) == of(x.3)); }
        let samp: BTreeSet<usize> = (0..nd).step_by(EVERY).chain([nd - 1]).chain(m.seasons.iter().flat_map(|s| [s.1 - m.first, s.2 - m.first]).filter(|x| *x >= 0 && (*x as usize) < nd).map(|x| x as usize)).collect();
        let mut span: BTreeMap<(usize, usize), (usize, usize)> = BTreeMap::new(); for (n, k, t, b) in &moves { let r = span.entry((*n, *k)).or_insert((nd, 0)); r.0 = r.0.min(*t).min(*b); r.1 = r.1.max(*t).max(*b); }
        let want = span.iter().map(|(key, (x, y))| (*key, samp.iter().copied().filter(|d| d + 25 >= *x && *d <= y + 25).collect())).collect(); Moves { all: moves, span, want }
    }
    /// The Power behind every worth a step of this reach asks for, worked out on so many threads; a step that reaches less far
    /// finds its answers here. `states`: the evenings of `canon`. Returns how many were new.
    pub fn answers(&self) -> Vec<(usize, usize, i32, f64)> { let mut v: Vec<_> = self.asked.read().unwrap().iter().map(|(k, x)| (k.0, k.1, k.2, *x)).collect(); v.sort_by_key(|x| (x.0, x.1, x.2)); v }
    pub fn ask(&self, reach: usize, threads: usize, states: &[State], kept: &Arc<Kept>) -> usize {
        let pieces = self.pieces(); let v = self.moves(&pieces, reach); self.ask_for(&pieces, &v, threads, states, kept)
    }
    fn ask_for(&self, pieces: &BTreeMap<usize, Vec<Piece>>, v: &Moves, threads: usize, states: &[State], kept: &Arc<Kept>) -> usize {
        let m = self.m; let qs: Vec<(usize, usize, i32)> = { let had = self.asked.read().unwrap(); v.want.iter().flat_map(|((n, k), ds)| { let p = pieces[n][*k]; ds.iter().flat_map(move |d| [(*d, *n, p.0 as i32), (*d, *n, p.1 as i32)]) }).filter(|q| !had.contains_key(q)).collect::<BTreeSet<_>>().into_iter().collect() };
        // one ladder's questions after each other, in lots: they share most of their relic draws, which each thread keeps
        let mut qs = qs; qs.sort_by_key(|q| (q.1, q.2, q.0)); const LOT: u64 = 400;
        let next = AtomicU64::new(0); let got: Vec<Vec<((usize, usize, i32), f64)>> = std::thread::scope(|sc| { let all: Vec<_> = (0..threads).map(|_| sc.spawn(|| { let mut pl = Player::with(m, kept.clone()); let mut out = vec![];
            loop { let a = next.fetch_add(LOT, Relaxed) as usize; if a >= qs.len() { break; } for q in &qs[a..qs.len().min(a + LOT as usize)] { let (d, n, x) = *q; out.push((*q, pl.with_levels(&states[d + 1], m.first + d as i32, &[(n, x)], &states[..=d]))); } } out })).collect(); all.into_iter().map(|h| h.join().unwrap()).collect() });
        self.asked.write().unwrap().extend(got.into_iter().flatten()); qs.len()
    }
    /// The linear problem around this ledger, with pieces moving up to `reach` days. `states`: the evenings of `canon`.
    pub fn build(&self, reach: usize, threads: usize, states: &[State], kept: &Arc<Kept>) -> Problem {
        let t0 = std::time::Instant::now(); let (m, nd, items) = (self.m, self.nd, self.m.items.len()); let pieces = self.pieces(); let rest = self.rest(); let power = &self.power;
        let v = self.moves(&pieces, reach); let new = self.ask_for(&pieces, &v, threads, states, kept); let Moves { all: moves, span, want } = v;
        // ---- what a piece is worth an evening
        let sea: Vec<i32> = (0..nd).map(|d| season(m, m.first + d as i32)).collect();
        let asked = self.asked.read().unwrap(); let ans = |d: usize, n: usize, x: usize| asked[&(d, n, x as i32)];
        let worth: HashMap<(usize, usize), Vec<f64>> = want.iter().map(|(key, w)| {       // [x] = sum over the days before x
            let (a, z) = (span[key].0, span[key].1.min(nd)); let pts: Vec<(usize, f64)> = w.iter().map(|d| (*d, ans(*d, key.0, pieces[&key.0][key.1].1) - ans(*d, key.0, pieces[&key.0][key.1].0))).collect(); let mut sum = Vec::with_capacity(nd + 1); sum.push(0.0); let mut s = 0.0;
            for x in 0..nd { if x >= a && x < z { let mut left = None; let mut right = None; for p in pts.iter().filter(|p| sea[p.0] == sea[x]) { if p.0 <= x { left = Some(*p); } else if right.is_none() { right = Some(*p); } }
                s += match (left, right) { (Some(l), Some(r)) => l.1 + (r.1 - l.1) / (r.0 - l.0) as f64 * (x - l.0) as f64, (Some(p), None) | (None, Some(p)) => p.1, _ => 0.0 }; } sum.push(s); }
            (*key, sum)
        }).collect();
        drop(asked); let t_ask = t0.elapsed().as_secs_f64();
        // ---- which uses matter
        let mut useful = vec![false; items]; for (n, c) in &pieces { for (a, b, _) in c { for st in &m.ladders[*n].steps[*a..*b] { for (i, _) in &st.cost { useful[*i] = true; } } } }
        for (i, _) in &m.counted { useful[*i] = true; }
        let mut keep: Vec<bool> = vec![false; m.uses.len()]; for d in &self.used { for (u, k) in d { if *k > 0.0 { keep[*u as usize] = true; } } }
        loop { let n0 = keep.iter().filter(|x| **x).count(); for (u, us) in m.uses.iter().enumerate() { if keep[u] || gives(us).any(|i| useful[i]) { keep[u] = true; for (i, _) in &us.cost { useful[*i] = true; } } } if keep.iter().filter(|x| **x).count() == n0 { break; } }
        let keep: Vec<usize> = (0..keep.len()).filter(|u| keep[*u]).collect();
        // ---- the uses of each day
        let mut p = Problem { lo: vec![], hi: vec![], obj: vec![], at: vec![], rl: vec![], ru: vec![], own: vec![], nu: 0, uses: vec![], by: HashMap::new(), pieces, told: String::new(), nr: 0, nc: 0, no: 0, nd_: 0, moves: 0, list: vec![], carry: vec![], okey: vec![], lkey: vec![], mkey: vec![], mfrom: vec![] };
        let mut rows = Rows { of: vec![u32::MAX; nd * items], n: 0, items, list: vec![] };
        // a limit: which, of what, which period -> its columns (column, weight, done now), and how many there are
        type Cap = (usize, usize, i32); let mut caps: HashMap<Cap, (Vec<(usize, f64, f64)>, f64)> = HashMap::new(); let mut cap_order: Vec<Cap> = vec![]; const GROUP: usize = 9;
        let mut limit = |key: Cap, x: (usize, f64, f64), most: f64| caps.entry(key).or_insert_with(|| { cap_order.push(key); (vec![], most) }).0.push(x);
        let bands: HashSet<usize> = m.tpbands.iter().copied().collect(); let counted: HashSet<usize> = m.counted.iter().flat_map(|c| c.1.iter().copied()).collect();
        let hold: HashMap<usize, (&[f64], bool)> = self.hold.iter().map(|(i, x)| (*i, (*x, x.iter().copied().fold(0.0, f64::max) <= 0.0))).collect();
        for d in 0..nd {
            let day = m.first + d as i32; let lv = &self.lv[d + 1];
            for &u in &keep {
                let us = &m.uses[u]; let dn = self.did(d, u); let none = dn == 0.0;
                if none {
                    if day < us.d0 || day > us.d1 || self.past(us, lv) || self.weak(us, lv, power[d]) || counted.contains(&u) { continue; }
                    if !us.versions.is_empty() && self.best_open(u, d, power[d]) != Some(u) { continue; }       // the same offer once a rank: the best one open
                }
                let most = if us.caps[0] > 0.0 { (offered(us.caps[0], us.luck, day) - dn).max(0.0) } else { f64::INFINITY };
                let j = p.col(-dn, most, 0.0); p.uses.push((j, d, u)); if bands.contains(&u) || (!us.versions.is_empty() && none) { p.own.push(j); }
                // opened only that day: what it gives cannot have paid for its own opening, so that counts from the next day
                let door = |i: usize| none && us.needs.iter().any(|(a, b)| self.lv[d][*a] < *b && m.ladders[*a].steps[..*b as usize].iter().any(|s| s.cost.iter().any(|c| c.0 == i)));
                for (i, v) in self.net(u, d) { if v != 0.0 { let at = if v > 0.0 && door(i) { d + 1 } else { d }; if at < nd { let r = rows.at(at, i); p.put(r, j, v); } } }
                for (w, key, of) in [(1, (day - 1) / 7, (day - 1) / 7), (2, (day - 1) / 30, (day - 1) / 30), (3, sea[d], us.sid), (4, 0, 0)] { if us.caps[w] > 0.0 { limit((w, u, key), (j, 1.0, dn), offered(us.caps[w], us.luck, of)); } }
                if us.group >= 0 && us.glim > 0.0 { limit((GROUP, us.group as usize, match us.gper { 0 => day, 1 => (day - 1) / 7, 2 => (day - 1) / 30, 3 => us.sid, _ => 0 }), (j, us.gw, dn * us.gw), us.glim); }
            }
            for (i, us) in &m.counted {       // turned over by itself every evening
                let open = us.iter().rev().find(|u| { let x = &m.uses[**u]; x.d0 <= day && day <= x.d1 && !(x.ur > 0 && lv[m.region] >= x.ur) && x.needs.iter().all(|(a, b)| lv[*a] >= *b) });
                if let Some(u) = open { let j = p.col(-(-rest[d][*i]).max(0.0), f64::INFINITY, 0.0); p.own.push(j); for (i, v) in self.net(*u, d) { let r = rows.at(d, i); p.put(r, j, v); } }
            }
        }
        p.nu = p.lo.len();
        // ---- the moves
        let mut flows: HashMap<(usize, usize), f64> = HashMap::new(); let mut order: Vec<(usize, usize)> = vec![];
        for (n, k, t, b) in &moves {
            let (n, k, t, b) = (*n, *k, *t, *b); let l = &m.ladders[n]; let (a0, b0, _) = p.pieces[&n][k]; let w = &worth[&(n, k)]; let j = p.col(0.0, 1.0, w[t] - w[b.min(nd)]); p.mkey.push([n as u32, a0 as u32, b0 as u32, b as u32]); p.mfrom.push(t);
            p.by.entry((n, k)).or_insert_with(|| { order.push((n, k)); vec![] }).push((j, t, b)); let (mut cost, mut flow): (Amt, Amt) = (vec![], vec![]);
            for st in &l.steps[a0..b0] { for (i, v) in &st.cost { add(&mut cost, *i, -v); } for (i, v) in &st.gives { add(&mut cost, *i, *v); } for (i, v) in &st.flow { add(&mut flow, *i, *v); } }
            for (i, v) in cost { if v != 0.0 { if b < nd { let r = rows.at(b, i); p.put(r, j, v); } if t < nd { let r = rows.at(t, i); p.put(r, j, -v); } } }
            if !flow.is_empty() { for x in t.min(b)..t.max(b).min(nd) {
                let lv = &self.lv[x + 1]; let f = *flows.entry((n, x)).or_insert_with(|| if l.s1 != 0 && x as i32 + m.first > l.s1 { 0.0 } else { self.factor(n, lv) });
                for (i, v) in &flow { let y = v * f * self.item_factor(*i, lv) * if b < t { 1.0 } else { -1.0 }; if y != 0.0 { let r = rows.at(x, *i); p.put(r, j, y); } }
            } }
        }
        // ---- stock carried overnight
        let touched: BTreeSet<usize> = rows.list.iter().map(|x| x.1).collect();
        for i in touched { let fin = hold.get(&i);
            for d in 0..nd {
                let r = rows.at(d, i); let have = self.have[d + 1][i].max(0.0);
                if !fin.is_some_and(|x| x.1) { let j = p.col(-have, fin.map_or(f64::INFINITY, |x| (x.0[self.lv[d + 1][m.rank] as usize] - have).max(0.0)), 0.0); p.carry.push((j, d, i)); p.put(r, j, -1.0); if d + 1 < nd { let r = rows.at(d + 1, i); p.put(r, j, 1.0); } }
                if fin.is_some() { let j = p.col(-(-rest[d][i]).max(0.0), f64::INFINITY, 0.0); p.put(r, j, -1.0); }
            }
        }
        p.moves = moves.len(); p.list = rows.list.clone(); let nr = rows.n as usize; p.rl = vec![0.0; nr]; p.ru = vec![0.0; nr]; drop(rows);
        // ---- limits
        let of = |a: &Amt, u: usize| a.iter().find(|x| x.0 == u).map_or(0.0, |x| x.1);
        for key in &cap_order {
            let (x, most) = &caps[key]; let (w, u, period) = *key; let past = &m.past;
            let before = if w == GROUP { past.group.iter().find(|g| g.0 as usize == u && g.1 == period).map_or(0.0, |g| g.2) } else if m.first <= 1 { 0.0 }
                else { match w { 1 if period == past.wk => of(&past.week, u), 2 if period == past.mo => of(&past.month, u), 3 if period == season(m, m.first) => of(&past.season, u), 4 => of(&past.once, u), _ => 0.0 } };
            let dn: f64 = x.iter().map(|y| y.2).sum(); p.lkey.push([w as i64, u as i64, period as i64]); p.row(&x.iter().map(|y| (y.0, y.1)).collect::<Vec<_>>(), f64::NEG_INFINITY, (most - dn - before).max(0.0));
        }
        // ---- order: what stands at evening d of a piece is no more than of what it needs
        let mut seen: HashSet<(usize, usize, usize, usize, usize)> = HashSet::new();
        let stands = |p: &Problem, n: usize, k: usize, d: usize| -> (f64, Vec<(usize, f64)>) {
            (if p.pieces[&n][k].2 <= d { 1.0 } else { 0.0 }, p.by.get(&(n, k)).map_or(vec![], |v| v.iter().filter(|(_, t, b)| *b <= d && d < *t).map(|x| (x.0, 1.0)).chain(v.iter().filter(|(_, t, b)| *t <= d && d < *b).map(|x| (x.0, -1.0))).collect())) };
        let mut behind = |p: &mut Problem, n: usize, k: usize, o: usize, q: usize, d: usize| {
            if d >= nd || !seen.insert((n, k, o, q, d)) { return; }
            let (a, mut x) = stands(p, n, k, d); let (b, y) = stands(p, o, q, d); if (x.is_empty() && a == 0.0) || (y.is_empty() && b == 1.0) { return; }
            x.extend(y.into_iter().map(|(j, v)| (j, -v))); p.okey.push([n as u32, p.pieces[&n][k].1 as u32, o as u32, p.pieces[&o][q].1 as u32, d as u32]); p.row(&x, f64::NEG_INFINITY, b - a);
        };
        let n_cap = p.rl.len(); let all: Vec<(usize, Vec<Piece>)> = p.pieces.iter().map(|(n, c)| (*n, c.clone())).collect(); let days = |v: Option<&Vec<Move>>, f: fn(&Move) -> [usize; 4]| -> Vec<usize> { v.into_iter().flatten().flat_map(f).filter(|d| *d < nd).collect() };
        for (n, c) in &all { for (k, (a0, b0, _)) in c.iter().enumerate() {
            let n = *n; let mine: Vec<Move> = p.by.get(&(n, k)).cloned().unwrap_or_default();
            for (_, t, b) in &mine { let ds: BTreeSet<usize> = [*b, b.wrapping_sub(1), *t, t.wrapping_sub(1)].into(); for d in ds { if k > 0 { behind(&mut p, n, k, n, k - 1, d); } if k + 1 < c.len() { behind(&mut p, n, k + 1, n, k, d); } } }
            let mut need: Vec<(usize, i32)> = vec![]; let mut ask = |o: usize, v: i32| match need.iter_mut().find(|x| x.0 == o) { Some(x) => x.1 = x.1.max(v), None => need.push((o, v)) };
            for st in &m.ladders[n].steps[*a0..*b0] { for (o, v) in &st.needs { ask(*o, *v); } } if m.ladders[n].within >= 0 { ask(m.ladders[n].within as usize, *b0 as i32); }
            for (o, v) in need {
                if o == n || v <= self.lv[0][o] { continue; } let mut ds: BTreeSet<usize> = days(Some(&mine), |x| [x.2; 4]).into_iter().collect();
                match p.pieces.get(&o).and_then(|c| c.iter().position(|x| x.1 as i32 >= v)) {
                    Some(q) => { ds.extend(days(p.by.get(&(o, q)), |x| [x.1, x.1.wrapping_sub(1), x.2, x.2.wrapping_sub(1)])); for d in ds { behind(&mut p, n, k, o, q, d); } }
                    None => for d in ds { if self.lv[d + 1][o] < v { for (j, t, b) in &mine { if *b == d && b < t { p.hi[*j] = 0.0; } } } },
                }
            }
        } }
        // ---- a tier opens with what is spent in the tiers below it: as much of its offer can be had as the lower ones have paid for
        let n_ord = p.rl.len(); let mut at_day: BTreeMap<usize, Vec<(usize, usize)>> = BTreeMap::new(); for (j, d, u) in &p.uses { at_day.entry(*u).or_default().push((*d, *j)); }
        let pays = |u: usize, i: usize| m.uses[u].flat.iter().filter(|x| x.0 == i).map(|x| x.1).sum::<f64>();
        for (u, days) in &at_day { let us = &m.uses[*u]; if us.caps[4] <= 0.0 { continue; } for (a, k) in &us.needs {
            let steps = &m.ladders[*a].steps[..*k as usize]; let own: BTreeSet<usize> = steps.iter().flat_map(|s| s.cost.iter().map(|c| c.0)).filter(|i| pays(*u, *i) != 0.0).collect();
            for i in own {
                let price = steps[(self.lv[0][*a] as usize).min(steps.len())..].iter().flat_map(|s| &s.cost).filter(|c| c.0 == i).map(|c| c.1).sum::<f64>() - self.have[0][i]; if price <= 0.0 { continue; }
                let lower: Vec<(usize, f64)> = at_day.keys().copied().filter(|v| m.uses[*v].needs.iter().all(|(a_, k_)| a_ != a || k_ < k)).map(|v| (v, pays(v, i) / price)).filter(|x| x.1 != 0.0).collect();
                let on = |v: usize, d: usize| { let x = &at_day[&v]; x.binary_search_by_key(&d, |y| y.0).ok().map(|q| x[q].1) };
                // a running balance from one day of the offer to the next: the same as the whole history in every row, with far fewer numbers
                let (mut run, mut had): (Vec<(usize, f64)>, f64) = (vec![], 0.0);
                for d in lower.iter().map(|v| at_day[&v.0][0].0).chain([days[0].0]).min().unwrap()..=days.last().unwrap().0 {
                    for (v, x) in &lower { had += self.did(d, *v) * x; if let Some(j) = on(*v, d) { run.push((j, *x)); } }
                    had -= self.did(d, *u) / us.caps[4]; if let Some(j) = on(*u, d) { run.push((j, -1.0 / us.caps[4])); let left = p.col(-had.max(0.0), f64::INFINITY, 0.0); run.push((left, -1.0)); p.row(&run, 0.0, 0.0); run = vec![(left, 1.0)]; }
                }
            }
        } }
        let n_door = p.rl.len(); for key in &order { let one: Vec<(usize, f64)> = p.by[key].iter().map(|x| (x.0, 1.0)).collect(); p.row(&one, f64::NEG_INFINITY, 1.0); }
        (p.nr, p.nc, p.no, p.nd_) = (nr, n_cap, n_ord, n_door);
        p.told = format!("{} moves, {new} more questions ({t_ask:.0} s), {} columns, {} rows ({nr} stock, {} limits, {} order, {} tiers), {} entries, {:.0} s", moves.len(), p.lo.len(), p.rl.len(), n_cap - nr, n_ord - n_cap, n_door - n_ord, p.at.len(), t0.elapsed().as_secs_f64()); p
    }

    /// The plan with a share of the changes made: whole levels, and only uses that do not happen by themselves.
    pub fn plan(&self, p: &Problem, x: &[f64], share: f64) -> Plan {
        let (m, nd) = (self.m, self.nd); let itself = Self::itself(m); let mut uses = self.canon.uses.clone(); let mut levels = self.canon.levels.clone();
        for (c, d, u) in &p.uses { if x[*c].abs() > 1e-7 && !itself.contains(&(*u as u32)) { owe(&mut uses[*d], *u as u32, x[*c] * share); } }
        for (n, c) in &p.pieces { if m.ladders[*n].free { continue; }
            let mut got = vec![self.lv[0][*n] as f64; nd];
            for (k, (a, b, t)) in c.iter().enumerate() {
                let mut z = vec![0.0f64; nd]; for v in &mut z[(*t).min(nd)..] { *v = 1.0; }
                for (j, t, b) in p.by.get(&(*n, k)).into_iter().flatten() { let v = x[*j] * share; if b < t { for y in &mut z[*b..(*t).min(nd)] { *y += v; } } else { for y in &mut z[*t..(*b).min(nd)] { *y -= v; } } }
                for (g, z) in got.iter_mut().zip(z) { *g += z.clamp(0.0, 1.0) * (b - a) as f64; }
            }
            let mut top = f64::MIN; levels[*n] = got.iter().map(|g| { top = top.max(*g); (top + 0.5).floor() }).collect();       // whole levels of the sum: a piece at a time loses one each
        }
        Plan { levels, uses: uses.into_iter().map(|d| in_order(m, d.into_iter().filter(|x| x.1 > 1e-7).collect())).collect() }
    }
}

impl Problem {
    /// The best changes among what is done now, what the last step found to pay (`known`) and all moves. Afterwards `known` is
    /// what was used and what would pay at these prices: the next step looks at that too.
    pub fn solve(&mut self, known: &mut Known, seconds: f64) -> Result<Vec<f64>, String> {
        let t0 = std::time::Instant::now(); let (n, r) = (self.lo.len(), self.rl.len()); const EPS: f64 = 1e-5; const MORE: usize = 40_000;
        // by column, rows in order, each (column, row) once; each row brought to size 1
        let mut at = std::mem::take(&mut self.at); at.sort_by_key(|x| (x.0, x.1)); at.dedup_by(|b, a| (a.0, a.1) == (b.0, b.1) && { a.2 += b.2; true });
        let mut big = vec![1e-9f64; r]; for x in &at { let b = &mut big[x.1 as usize]; *b = b.max(x.2.abs()); } for x in &mut at { x.2 *= 1.0 / big[x.1 as usize]; }
        let mut on: Vec<bool> = (0..n).map(|c| c >= self.nu || self.lo[c] < -1e-9).collect();       // later moves cost Power: no price would call them in
        for c in &self.own { on[*c] = true; } for (c, d, u) in &self.uses { if known.contains(&(*d as u32, *u as u32)) { on[*c] = true; } }
        let cols: Vec<usize> = (0..n).filter(|c| on[*c]).collect(); let mut start: Vec<i32> = vec![]; let mut index: Vec<i32> = vec![]; let mut value: Vec<f64> = vec![];
        { let mut k = 0; for c in &cols { start.push(index.len() as i32); while k < at.len() && (at[k].0 as usize) < *c { k += 1; } while k < at.len() && at[k].0 as usize == *c { index.push(at[k].1 as i32); value.push(at[k].2); k += 1; } } start.push(index.len() as i32); }
        // rows and columns brought to one size: without it the solver overspends by half a percent and stops early
        let (mut sr, mut sc) = (vec![1.0f64; r], vec![1.0f64; cols.len()]); let size = |x: f64| 1.0 / x.max(1e-12).sqrt();
        for _ in 0..6 {
            let mut top = vec![0.0f64; r]; for c in 0..cols.len() { for e in start[c] as usize..start[c + 1] as usize { let t = &mut top[index[e] as usize]; *t = t.max(value[e].abs() * sr[index[e] as usize] * sc[c]); } } for (s, t) in sr.iter_mut().zip(top) { *s *= size(t); }
            for c in 0..cols.len() { let t = (start[c] as usize..start[c + 1] as usize).map(|e| value[e].abs() * sr[index[e] as usize] * sc[c]).fold(0.0, f64::max); sc[c] *= size(t); }
        }
        for c in 0..cols.len() { for e in start[c] as usize..start[c + 1] as usize { value[e] *= sr[index[e] as usize] * sc[c]; } }
        let col = |v: &[f64], up: bool| -> Vec<f64> { cols.iter().zip(&sc).map(|(c, q)| if up { v[*c] * q } else { v[*c] / q }).collect() }; let row = |v: &[f64]| -> Vec<f64> { (0..r).map(|k| v[k] / big[k] * sr[k]).collect() };
        let (status, gain, cv, rd) = highs::maximise(&col(&self.obj, true), &col(&self.lo, false), &col(&self.hi, false), &row(&self.rl), &row(&self.ru), &start, &index, &value, seconds)?;
        let mut x = vec![0.0; n]; for (k, c) in cols.iter().enumerate() { x[*c] = cv[k] * sc[k]; }
        // the worth of one more of each column at the prices found
        let mut rc = self.obj.clone(); for e in &at { rc[e.0 as usize] -= e.2 * rd[e.1 as usize] * sr[e.1 as usize]; }
        if std::env::var("LOOK").is_ok() {
            let kind = |c: usize| if c < self.nu { 0 } else if c < self.nu + self.moves { 1 } else { 2 }; let mut t = [[0usize; 4]; 3];
            for c in &cols { let k = kind(*c); t[k][0] += 1; if x[*c].abs() > 1e-6 { t[k][1] += 1; } if x[*c].abs() > 1e-3 { t[k][2] += 1; } if rc[*c].abs() < 1e-6 { t[k][3] += 1; } }
            eprintln!("columns uses/moves/stock: in, moved, moved 0.001, price zero {t:?}");
            let y = |k: usize| rd[k] * sr[k] / big[k]; let mut u = [[0usize; 3]; 5]; for k in 0..r { let g = if k < self.nr { 0 } else if k < self.nc { 1 } else if k < self.no { 2 } else if k < self.nd_ { 3 } else { 4 }; u[g][0] += 1; if y(k).abs() * big[k] > 1e-5 { u[g][1] += 1; } if y(k).abs() * big[k] > 1e-3 { u[g][2] += 1; } }
            eprintln!("rows stock/limit/order/tier/once: all, price 1e-5, price 1e-3 {u:?}");
            let mut it: HashMap<usize, (usize, f64)> = HashMap::new(); for (k, (_, i)) in self.list.iter().enumerate() { let e = it.entry(*i).or_default(); e.0 += 1; e.1 = e.1.max(y(k).abs() * big[k]); } eprintln!("items {}, with a price {}, rows of those {}", it.len(), it.values().filter(|x| x.1 > 1e-5).count(), it.values().filter(|x| x.1 > 1e-5).map(|x| x.0).sum::<usize>());
        }
        let mut pay: Vec<(f64, usize)> = (0..n).filter(|c| !on[*c] && ((rc[*c] > EPS && self.hi[*c] > 1e-9) || (rc[*c] < -EPS && self.lo[*c] < -1e-9))).map(|c| (rc[c].abs(), c)).collect(); let more = pay.len();
        pay.sort_by(|a, b| b.0.total_cmp(&a.0)); pay.truncate(MORE); let pay: HashSet<usize> = pay.into_iter().map(|x| x.1).collect();
        known.clear(); known.extend(self.uses.iter().filter(|(c, _, _)| pay.contains(c) || x[*c].abs() > 1e-6).map(|(_, d, u)| (*d as u32, *u as u32)));
        self.told += &format!("; {status}, promised {gain:.4}, {} columns, {more} more pay, {:.0} s", cols.len(), t0.elapsed().as_secs_f64()); Ok(x)
    }
}

include!("small.rs");
/// The few calls of the HiGHS library that are needed, loaded from beside the program or from vendor/highs.
mod highs {
    type Answer = Result<(&'static str, f64, Vec<f64>, Vec<f64>), String>;
    #[cfg(not(windows))]
    #[allow(clippy::too_many_arguments)]
    pub fn maximise(_: &[f64], _: &[f64], _: &[f64], _: &[f64], _: &[f64], _: &[i32], _: &[i32], _: &[f64], _: f64) -> Answer { Err("the solver is only here for Windows".into()) }
    /// max cost x, lo <= x <= hi, rl <= A x <= ru, A by columns. (how it ended, the sum, x, the price of each row)
    #[cfg(windows)]
    #[allow(clippy::too_many_arguments)]
    pub fn maximise(cost: &[f64], lo: &[f64], hi: &[f64], rl: &[f64], ru: &[f64], start: &[i32], index: &[i32], value: &[f64], seconds: f64) -> Answer {
        use std::{ffi::{c_char, c_void, CString}, sync::OnceLock};
        type P = *mut c_void;
        extern "system" { fn LoadLibraryW(name: *const u16) -> P; fn GetProcAddress(lib: P, name: *const c_char) -> P; }
        static LIB: OnceLock<usize> = OnceLock::new();
        let lib = *LIB.get_or_init(|| {
            use std::os::windows::ffi::OsStrExt; let beside = std::env::current_exe().ok().and_then(|x| x.parent().map(|p| p.join("highs.dll")));
            beside.into_iter().chain([concat!(env!("CARGO_MANIFEST_DIR"), "\\vendor\\highs\\highs.dll").into()]).filter(|p| p.exists()).map(|p| { let w: Vec<u16> = p.as_os_str().encode_wide().chain([0]).collect(); unsafe { LoadLibraryW(w.as_ptr()) as usize } }).find(|x| *x != 0).unwrap_or(0)
        });
        if lib == 0 { return Err("highs.dll was not found or does not load (sim_port/rust/vendor/highs)".into()); }
        macro_rules! f { ($name:literal, $t:ty) => {{ let p = unsafe { GetProcAddress(lib as P, concat!($name, "\0").as_ptr() as *const c_char) }; if p.is_null() { return Err(concat!("highs.dll has no ", $name).into()); } unsafe { std::mem::transmute::<P, $t>(p) } }}; }
        // signatures: highs_c_api.h of 1.16.1, where HighsInt is a 32-bit int
        let create = f!("Highs_create", extern "C" fn() -> P); let destroy = f!("Highs_destroy", extern "C" fn(P));
        let set_bool = f!("Highs_setBoolOptionValue", extern "C" fn(P, *const c_char, i32) -> i32); let set_int = f!("Highs_setIntOptionValue", extern "C" fn(P, *const c_char, i32) -> i32);
        let set_num = f!("Highs_setDoubleOptionValue", extern "C" fn(P, *const c_char, f64) -> i32); let set_str = f!("Highs_setStringOptionValue", extern "C" fn(P, *const c_char, *const c_char) -> i32);
        let pass = f!("Highs_passLp", extern "C" fn(P, i32, i32, i32, i32, i32, f64, *const f64, *const f64, *const f64, *const f64, *const f64, *const i32, *const i32, *const f64) -> i32);
        let run = f!("Highs_run", extern "C" fn(P) -> i32); let status = f!("Highs_getModelStatus", extern "C" fn(P) -> i32); let objective = f!("Highs_getObjectiveValue", extern "C" fn(P) -> f64);
        let solution = f!("Highs_getSolution", extern "C" fn(P, *mut f64, *mut f64, *mut f64, *mut f64) -> i32);
        let (n, r) = (cost.len(), rl.len()); let c = |s: &str| CString::new(s).unwrap(); let h = create();
        let mut bad = set_bool(h, c("output_flag").as_ptr(), std::env::var("HLOG").is_ok() as i32) | set_str(h, c("solver").as_ptr(), c("ipm").as_ptr()) | set_str(h, c("run_crossover").as_ptr(), c("off").as_ptr()) | set_num(h, c("ipm_optimality_tolerance").as_ptr(), 1e-5) | set_num(h, c("time_limit").as_ptr(), seconds) | set_int(h, c("threads").as_ptr(), 1);
        const COLUMNS: i32 = 1; const MAXIMISE: i32 = -1;
        bad |= i32::from(pass(h, n as i32, r as i32, value.len() as i32, COLUMNS, MAXIMISE, 0.0, cost.as_ptr(), lo.as_ptr(), hi.as_ptr(), rl.as_ptr(), ru.as_ptr(), start.as_ptr(), index.as_ptr(), value.as_ptr()) < 0);
        if bad != 0 { destroy(h); return Err("the solver does not accept the problem".into()); }
        let ran = run(h); let (mut x, mut dx, mut rx, mut y) = (vec![0.0; n], vec![0.0; n], vec![0.0; r], vec![0.0; r]); let got = solution(h, x.as_mut_ptr(), dx.as_mut_ptr(), rx.as_mut_ptr(), y.as_mut_ptr()); let (st, sum) = (status(h), objective(h)); destroy(h);
        if ran < 0 || got < 0 { return Err(format!("the solver failed ({ran}, status {st})")); }
        Ok((match st { 7 => "solved", 8 => "infeasible", 13 => "time is up", 15 => "stopped short of certain", _ => "ended early" }, sum, x, y))
    }
}

