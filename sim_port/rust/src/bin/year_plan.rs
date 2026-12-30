//! The year plan's search and playback (year_calc/search.py writes the model and calls this).
//! year_plan play <model.json> <plan.json> <out.json>
//! year_plan search <model.json> <plan.json> <out.json> <seconds> <threads> <seed> <seconds to undo> [item,item..]
//! Search: edits to the plan, judged only by the exact playback (planner/yplay.rs). Undo: every edit that gains nothing is
//! taken back, so a plan only moves where it gets better. With items named, only what they pay for, or what comes of it,
//! is edited: an inventory update moves nothing it has nothing to do with.
use sxs_sim::{json, planner::yplay::*};
use std::{sync::Mutex, time::Instant, collections::HashMap};
#[global_allocator]
static POOL: sxs_sim::pool::Pool = sxs_sim::pool::Pool;
struct Rng(u64);
impl Rng { fn next(&mut self) -> u64 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; self.0 } fn below(&mut self, n: usize) -> usize { (self.next() >> 11) as usize % n.max(1) } fn unit(&mut self) -> f64 { (self.next() >> 11) as f64 / (1u64 << 53) as f64 } fn of<T: Copy>(&mut self, x: &[T]) -> T { x[self.below(x.len())] } }
struct Run { states: Vec<State>, logs: Vec<f64> }        // states[d] = morning of day d
fn play(pl: &mut Player, p: &Plan, from: usize, s: State, nd: usize) -> (Vec<State>, Vec<f64>) {
    let (mut s, mut st, mut lg) = (s, Vec::with_capacity(nd - from), Vec::with_capacity(nd - from)); let f = pl.m.first;
    for d in from..nd { st.push(s.clone()); lg.push(pl.day(&mut s, p, f + d as i32, &mut None).max(1.0).ln()); } st.push(s); (st, lg)
}
fn bump(day: &mut Vec<(u32, f64)>, u: u32, x: f64) { match day.iter_mut().find(|q| q.0 == u) { Some(q) => q.1 = (q.1 + x).max(0.0), None => if x > 0.0 { day.push((u, x)) } } }
/// `x` more of item `i` from day `d` on: put it to use (a use or a ladder that takes it), and what that brings too
fn chain(m: &Model, by_cost: &[Vec<u32>], takers: &[Vec<usize>], r: &mut Rng, q: &mut Plan, i: usize, x: f64, d: usize, depth: usize) {
    let (us, ls) = (&by_cost[i], &takers[i]); if us.is_empty() && ls.is_empty() { return; }
    let live: Vec<u32> = us.iter().copied().filter(|u| q.uses[d].iter().any(|y| y.0 == *u && y.1 > 1e-6)).collect();
    let pick = r.below(us.len() + ls.len() * 2);
    if !ls.is_empty() && (us.is_empty() || pick >= us.len()) {
        let n = ls[r.below(ls.len())]; let l = &m.ladders[n]; let at = (q.levels[n][d].max(0.0) as usize).min(l.steps.len() - 1); let c = l.steps[at].cost.iter().find(|y| y.0 == i).map_or(0.0, |y| y.1); if c <= 0.0 { return; }
        let up = (x / c).max(1.0).ceil(); for t in d..q.levels[n].len() { q.levels[n][t] = (q.levels[n][t] + up).min(l.steps.len() as f64); }
    } else {
        let u = if !live.is_empty() && r.unit() < 0.5 { live[r.below(live.len())] } else { us[r.below(us.len())] }; let c = m.uses[u as usize].cost[0].1; let k = x / c; bump(&mut q.uses[d], u, k);
        if depth > 0 { let o: Vec<(usize, f64)> = m.uses[u as usize].flat.iter().chain(&m.uses[u as usize].scaled).copied().collect(); if !o.is_empty() { let y = o[r.below(o.len())]; chain(m, by_cost, takers, r, q, y.0, y.1 * k, d, depth - 1); } }
    }
}
/// One edit: a use on a day, or a ladder's target over a run of days.
#[derive(Clone, Copy)]
enum Edit { Use(usize, u32, f64), Level(usize, usize, usize) }
fn edits(a: &Plan, b: &Plan, nd: usize) -> Vec<Edit> {
    let mut out = vec![];
    for d in 0..nd {
        let mut us: Vec<u32> = a.uses[d].iter().chain(&b.uses[d]).map(|x| x.0).collect(); us.sort(); us.dedup();
        for u in us { let f = |p: &Plan| p.uses[d].iter().filter(|x| x.0 == u).map(|x| x.1).sum::<f64>(); if (f(a) - f(b)).abs() > 1e-9 { out.push(Edit::Use(d, u, f(a))); } }
    }
    for n in 0..a.levels.len() { let mut d = 0; while d < nd { if (a.levels[n][d] - b.levels[n][d]).abs() < 1e-9 { d += 1; continue; } let s = d; while d < nd && (a.levels[n][d] - b.levels[n][d]).abs() >= 1e-9 { d += 1; } out.push(Edit::Level(n, s, d)); } }
    out.sort_by_key(|e| match e { Edit::Use(d, u, _) => (*u as usize, *d), Edit::Level(n, d, _) => (1_000_000 + n, *d) }); out
}
/// Take back every edit whose taking back costs nothing: first many at once, then fewer.
fn take_back(m: &Model, old: &Plan, p: &mut Plan, nd: usize, secs: f64) -> (usize, usize, f64) {
    let t0 = Instant::now(); let mut pl = Player::new(m); let s = pl.start(); let (mut st, mut lg) = play(&mut pl, p, 0, s, nd); let mut score = lg.iter().sum::<f64>();
    let all = edits(old, p, nd); let mut work = vec![(0usize, all.len())];
    while let Some((a, z)) = work.pop() {
        if a >= z { continue; } if t0.elapsed().as_secs_f64() > secs { break; }
        let mut q = p.clone(); let mut lo = nd;
        for e in &all[a..z] { match *e { Edit::Use(d, u, x) => { lo = lo.min(d); match q.uses[d].iter_mut().find(|y| y.0 == u) { Some(y) => y.1 = x, None => q.uses[d].push((u, x)) } } Edit::Level(n, s, e) => { lo = lo.min(s.saturating_sub(1)); for d in s..e { q.levels[n][d] = old.levels[n][d]; } } } }
        let (s2, l2) = play(&mut pl, &q, lo, st[lo].clone(), nd); let sc = lg[..lo].iter().sum::<f64>() + l2.iter().sum::<f64>();
        if sc >= score - 1e-9 { score = sc; *p = q; st.truncate(lo); st.extend(s2); lg.truncate(lo); lg.extend(l2); }
        else if z - a > 1 { let h = (a + z) / 2; work.push((a, h)); work.push((h, z)); }
    }
    (all.len(), edits(old, p, nd).len(), score / nd as f64)
}
/// What an edit changed, so it can be made on another plan too: (day, use, more) and (ladder, day, more).
type Change = (Vec<(usize, u32, f64)>, Vec<(usize, usize, f64)>);
fn change(a: &Plan, b: &Plan, lo: usize) -> Change {
    let (mut us, mut ls) = (vec![], vec![]);
    for d in lo..a.uses.len() {
        for x in &b.uses[d] { let was = a.uses[d].iter().find(|y| y.0 == x.0).map_or(0.0, |y| y.1); if x.1 != was { us.push((d, x.0, x.1 - was)); } }
        for x in &a.uses[d] { if x.1 != 0.0 && !b.uses[d].iter().any(|y| y.0 == x.0) { us.push((d, x.0, -x.1)); } }
    }
    for n in 0..a.levels.len() { for d in 0..a.levels[n].len() { let x = b.levels[n][d] - a.levels[n][d]; if x != 0.0 { ls.push((n, d, x)); } } }
    (us, ls)
}
/// Make the changes; the first day they touch.
fn make(m: &Model, p: &mut Plan, cs: &[Change]) -> usize {
    let mut lo = p.uses.len() - 1;
    for (us, ls) in cs {
        for (d, u, x) in us { bump(&mut p.uses[*d], *u, *x); lo = lo.min(*d); }
        for (n, d, x) in ls { let l = &m.ladders[*n]; p.levels[*n][*d] = (p.levels[*n][*d] + x).clamp(l.start as f64, l.steps.len() as f64); lo = lo.min(d.saturating_sub(1)); }
    }
    lo
}
struct Shared { version: u64, score: f64, plan: Plan }
/// What this thread works on: the shared plan it last took over, its own finds since, and their playback.
struct Mine { version: u64, plan: Plan, run: Run, score: f64, finds: Vec<Change> }
impl Mine {
    fn sum(&self) -> f64 { self.run.logs.iter().sum::<f64>() }
    fn set(&mut self, pl: &mut Player, plan: Plan, lo: usize) {
        let nd = plan.uses.len(); let (st, lg) = play(pl, &plan, lo, self.run.states[lo].clone(), nd);
        self.run.states.truncate(lo); self.run.states.extend(st); self.run.logs.truncate(lo); self.run.logs.extend(lg); self.plan = plan; self.score = self.sum() / nd as f64;
    }
    /// First day on which this plan and another differ.
    fn until(&self, o: &Plan) -> usize {
        let nd = o.uses.len(); (0..nd).find(|d| self.plan.uses[*d] != o.uses[*d] || (0..o.levels.len()).any(|n| self.plan.levels[n][(*d + 1).min(nd - 1)] != o.levels[n][(*d + 1).min(nd - 1)] || self.plan.levels[n][*d] != o.levels[n][*d])).unwrap_or(nd - 1)
    }
    /// Bring this thread's finds into the shared plan and go on from it.
    fn share(&mut self, m: &Model, pl: &mut Player, all: &Mutex<Shared>) -> bool {
        let mut gave = false; let mut lots = if self.finds.is_empty() { vec![] } else { vec![std::mem::take(&mut self.finds)] };
        loop {
            let (version, plan) = { let mut g = all.lock().unwrap();
                if g.version == self.version && self.score > g.score + 1e-12 { g.version += 1; g.score = self.score; g.plan = self.plan.clone(); self.version = g.version; gave = true; lots.pop(); (g.version, None) }
                else if g.version == self.version { (g.version, None) } else { (g.version, Some(g.plan.clone())) } };
            if let Some(p) = plan { let lo = self.until(&p); self.set(pl, p, lo); self.version = version; }
            // the others have moved on: the same finds on top of theirs, all together, else by halves
            let Some(lot) = lots.last().cloned() else { return gave };
            let was = self.plan.clone(); let score = self.score; let mut p = was.clone(); let lo = make(m, &mut p, &lot); self.set(pl, p, lo);
            if self.score <= score + 1e-12 { let lo = self.until(&was); self.set(pl, was, lo); lots.pop(); if lot.len() > 1 { let (a, b) = lot.split_at(lot.len() / 2); lots.push(a.to_vec()); lots.push(b.to_vec()); } if lots.is_empty() { return gave; } }
        }
    }
}
const KINDS: [&str; 11] = ["sub", "shift", "pull", "lad", "swaplad", "add", "cut", "subday", "scale", "hold", "all to one"];
fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect(); let mode = a[0].clone();
    let m = Model::load(&json::parse(&std::fs::read_to_string(&a[1]).unwrap())); let from = 0usize;
    let j = json::parse(&std::fs::read_to_string(&a[2]).unwrap()); let nd = (m.last - m.first + 1) as usize;
    let mut p0 = Plan { levels: j.get("levels").arr().iter().map(|l| l.arr().iter().map(|x| x.f()).collect()).collect(), uses: vec![vec![]; nd] };
    let idx: HashMap<&str, u32> = m.uses.iter().enumerate().map(|(k, u)| (u.name.as_str(), k as u32)).collect();
    for u in j.get("uses").arr() { let u = u.arr(); if let Some(k) = idx.get(u[0].s()) { bump(&mut p0.uses[u[1].f() as usize], *k, u[2].f()); } }
    if mode == "play" {
        let t0 = Instant::now(); let mut pl = Player::new(&m); let s = pl.start(); let (st, lg) = play(&mut pl, &p0, 0, s, nd);
        eprintln!("score {:.6}, {:.2} s; {} answers {:.2} s, {} draws {:.2} s, weights {:.2} s", lg.iter().sum::<f64>() / nd as f64, t0.elapsed().as_secs_f64(), pl.powers, pl.tp, pl.draws, pl.tr, pl.tw);
        let rows: Vec<String> = (0..nd).map(|d| format!("[{},[{}]]", lg[d].exp(), st[d + 1].lv.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(","))).collect();
        std::fs::write(&a[3], format!("[{}]", rows.join(","))).unwrap(); return;
    }
    let (secs, threads, seed, undo) = (a[4].parse::<f64>().unwrap(), a[5].parse::<usize>().unwrap(), a[6].parse::<u64>().unwrap(), a[7].parse::<f64>().unwrap());
    // everything the named items turn into
    let reach: Option<Vec<bool>> = a.get(8).filter(|x| !x.is_empty()).map(|x| { let mut f: Vec<bool> = m.items.iter().map(|i| x.split(',').any(|y| y == i)).collect();
        loop { let mut more = false; for u in &m.uses { if u.cost.iter().any(|c| f[c.0]) { for (i, _) in u.flat.iter().chain(&u.scaled) { if !f[*i] { f[*i] = true; more = true; } } } }
            for s in m.ladders.iter().filter(|l| !l.free).flat_map(|l| &l.steps) { if s.cost.iter().any(|c| f[c.0]) { for (i, _) in s.gives.iter().chain(&s.flow) { if !f[*i] { f[*i] = true; more = true; } } } }
            if !more { break f; } } });
    let mut by_cost: Vec<Vec<u32>> = vec![vec![]; m.items.len()]; for (k, u) in m.uses.iter().enumerate() { if let Some(c) = u.cost.first() { by_cost[c.0].push(k as u32); } }
    let mut takers: Vec<Vec<usize>> = vec![vec![]; m.items.len()]; for n in &m.deciding { let l = &m.ladders[*n]; if l.alone { continue; } let mut c: Vec<usize> = l.steps.iter().flat_map(|s| s.cost.iter().map(|x| x.0)).collect(); c.sort(); c.dedup(); for i in c { takers[i].push(*n); } }
    let kept = std::sync::Arc::new(Kept::default());
    { let mut pl = Player::with(&m, kept.clone()); let s = pl.start(); play(&mut pl, &p0, 0, s, nd); }
    let best = Mutex::new(Shared { version: 0, score: f64::MIN, plan: p0.clone() }); let stats = Mutex::new((0u64, [(0u64, 0u64, 0.0f64); 11])); let t0 = Instant::now(); let trace = Mutex::new(vec![]); let powers = std::sync::atomic::AtomicU64::new(0);
    std::thread::scope(|sc| { for th in 0..threads { let kept = kept.clone(); let (m, p0, best, stats, trace, by_cost, takers, powers, reach) = (&m, &p0, &best, &stats, &trace, &by_cost, &takers, &powers, &reach); sc.spawn(move || {
        let mut r = Rng(0x9E3779B97F4A7C15u64.wrapping_mul(seed * 1000 + th as u64 + 1)); for _ in 0..9 { r.next(); }
        let mut pl = Player::with(m, kept.clone()); let s = pl.start(); let (st, lg) = play(&mut pl, p0, 0, s, nd);
        let mut me = Mine { version: 0, plan: p0.clone(), score: lg.iter().sum::<f64>() / nd as f64, run: Run { states: st, logs: lg }, finds: vec![] };
        if th == 0 { eprintln!("start {:.6} after {:.1}s", me.score, t0.elapsed().as_secs_f64()); }
        { let mut b = best.lock().unwrap(); if b.version == 0 { b.score = me.score; } }
        let (mut n, mut k_s) = (0u64, [(0u64, 0u64, 0.0f64); 11]); let mut sync = Instant::now();
        while t0.elapsed().as_secs_f64() < secs {
            if sync.elapsed().as_secs_f64() > 1.0 { if me.share(m, &mut pl, best) { trace.lock().unwrap().push((t0.elapsed().as_secs_f64(), me.score)); } sync = Instant::now(); }
            let (p, cur) = (&me.plan, &me.run);
            let d = from + r.below(nd - from); let w = r.of(&[1usize, 1, 2, 3, 5, 8, 14, 30]); let e = (d + w).min(nd); 
            // the kinds of edit that have paid most per try are tried most; none is ever dropped
            let kind = { let pay: Vec<f64> = k_s.iter().map(|x| (x.2 + 1e-6) / (x.0 + 10) as f64).collect(); let all: f64 = pay.iter().sum(); let mut x = r.unit(); let mut k = 0; while k < 10 { let w = 0.5 / 11.0 + 0.5 * pay[k] / all; if x < w { break; } x -= w; k += 1; } k };
             let mut q = p.clone(); let mut lo = d;
            match kind {
                0 | 1 | 6 | 7 | 8 => { let day = &p.uses[r.below(e - d) + d]; let live: Vec<_> = day.iter().filter(|x| x.1 > 1e-6).collect(); if live.is_empty() { continue; } let u = live[r.below(live.len())].0; let fr = r.of(&[0.25, 0.5, 1.0, 1.0]);
                    let am: Vec<(usize, f64)> = (d..e).filter_map(|i| p.uses[i].iter().find(|x| x.0 == u && x.1 > 1e-6).map(|x| (i, x.1 * fr))).collect(); if am.is_empty() { continue; } lo = am[0].0;
                    if kind == 8 { let g = r.of(&[0.1, 0.3, 1.0]); for (i, x) in &am { bump(&mut q.uses[*i], u, x * g); } }
                    else { for (i, x) in &am { bump(&mut q.uses[*i], u, -x); }
                      if kind == 1 { let k = r.of(&[-7i64, -4, -2, -1, -1, 1, 2, 4]); for (i, x) in &am { let t = (*i as i64 + k).clamp(0, nd as i64 - 1) as usize; bump(&mut q.uses[t], u, *x); lo = lo.min(t); } }
                      if kind == 0 || kind == 7 { let c = &m.uses[u as usize].cost; if c.is_empty() { continue; } let it = c[0]; let alt = &by_cost[it.0]; let v = if kind == 7 { let o: Vec<u32> = p.uses[lo].iter().filter(|x| x.0 != u && m.uses[x.0 as usize].cost.first().is_some_and(|y| y.0 == it.0)).map(|x| x.0).collect(); if o.is_empty() { continue; } o[r.below(o.len())] } else { alt[r.below(alt.len())] }; if v == u { continue; }
                          for (i, x) in &am { bump(&mut q.uses[*i], v, x * it.1 / m.uses[v as usize].cost[0].1); } } } }
                2 => { let k = r.of(&[1usize, 2, 3]); let it = r.below(by_cost.len()); if by_cost[it].is_empty() { continue; } let mut any = false; for i in d.max(k)..e { for x in p.uses[i].clone() { if x.1 > 1e-6 && by_cost[it].contains(&x.0) { bump(&mut q.uses[i], x.0, -x.1); bump(&mut q.uses[i - k], x.0, x.1); if !any { lo = i - k; } any = true; } } } if !any { continue; } }
                9 | 10 => { // all that goes into one stock over some days: kept for the day after, or put to one use
                    let day = &p.uses[r.below(e - d) + d]; let live: Vec<u32> = day.iter().filter(|x| x.1 > 1e-6 && !m.uses[x.0 as usize].cost.is_empty()).map(|x| x.0).collect(); if live.is_empty() { continue; }
                    let it = m.uses[live[r.below(live.len())] as usize].cost[0].0; let alt = &by_cost[it]; let v = alt[r.below(alt.len())]; let per = m.uses[v as usize].cost[0].1; let fr = r.of(&[0.5, 1.0, 1.0]); if kind == 9 && e >= nd { continue; }
                    let (mut sum, mut any) = (0.0, false);
                    for t in d..e { let mut here = 0.0; for x in &p.uses[t] { if x.1 > 1e-6 && (kind == 9 || x.0 != v) && alt.contains(&x.0) { bump(&mut q.uses[t], x.0, -x.1 * fr); here += x.1 * fr * m.uses[x.0 as usize].cost[0].1; if !any { any = true; lo = t; } } } if kind == 10 && here > 0.0 { bump(&mut q.uses[t], v, here / per); } sum += here; }
                    if !any { continue; } if kind == 9 { bump(&mut q.uses[e], v, sum / per); } }
                5 => { let u = r.below(m.uses.len()); let c = &m.uses[u].cost; if c.is_empty() { continue; } let h = cur.states[d + 1].have[c[0].0] / c[0].1; if h < 0.2 { continue; } bump(&mut q.uses[d], u as u32, h * r.of(&[0.1, 0.4, 1.0])); }
                _ => { let n = m.deciding[r.below(m.deciding.len())]; let up = r.of(&[1.0, 1.0, 2.0, 3.0, 5.0, 10.0]) * if r.unit() < 0.65 { 1.0 } else { -1.0 }; let to = if r.unit() < 0.5 { nd } else { e }; let (a, z) = (m.ladders[n].start as f64, m.ladders[n].steps.len() as f64); for i in d..to { q.levels[n][i] = (q.levels[n][i] + up).clamp(a, z); }
                    if kind == 4 { let mut near: Vec<usize> = m.ladders[n].steps[(p.levels[n][d].max(0.0) as usize).min(m.ladders[n].steps.len() - 1)].cost.iter().flat_map(|c| takers[c.0].iter().copied()).filter(|x| *x != n).collect(); if near.is_empty() { continue; } near.sort(); near.dedup(); let n = near[r.below(near.len())]; let (a, z) = (m.ladders[n].start as f64, m.ladders[n].steps.len() as f64); for i in d..to { q.levels[n][i] = (q.levels[n][i] - up).clamp(a, z); } } }
            }
            if lo < from { continue; }
            if matches!(kind, 0 | 5 | 7 | 8) && r.unit() < 0.7 {        // what more came in goes on somewhere
                for t in lo..e { let more: Vec<(u32, f64)> = q.uses[t].iter().filter_map(|x| { let was = p.uses[t].iter().find(|y| y.0 == x.0).map_or(0.0, |y| y.1); if x.1 > was + 1e-9 { Some((x.0, x.1 - was)) } else { None } }).collect();
                    let mut same = Rng(r.0 | 1); if t + 1 == e { r.next(); }
                    for (u, k) in more { let o: Vec<(usize, f64)> = m.uses[u as usize].flat.iter().chain(&m.uses[u as usize].scaled).copied().collect(); if !o.is_empty() { let y = o[same.below(o.len())]; chain(m, by_cost, takers, &mut same, &mut q, y.0, y.1 * k, t, 2); } } }
            }
            if let Some(f) = reach { let (us, ls) = change(p, &q, 0); if us.iter().any(|x| !m.uses[x.1 as usize].cost.iter().any(|c| f[c.0])) || ls.iter().any(|x| !m.ladders[x.0].steps.iter().any(|s| s.cost.iter().any(|c| f[c.0]))) { continue; } }
            let s = cur.states[lo].clone(); let (st, lg) = play(&mut pl, &q, lo, s, nd); n += 1; k_s[kind].0 += 1;
            let sc2 = (cur.logs[..lo].iter().sum::<f64>() + lg.iter().sum::<f64>()) / nd as f64;
            if sc2 > me.score + 1e-9 { k_s[kind].1 += 1; k_s[kind].2 += sc2 - me.score; me.finds.push(change(&me.plan, &q, 0)); me.score = sc2; me.plan = q; me.run.states.truncate(lo); me.run.states.extend(st); me.run.logs.truncate(lo); me.run.logs.extend(lg); }
        }
        if me.share(m, &mut pl, best) { trace.lock().unwrap().push((t0.elapsed().as_secs_f64(), me.score)); }
        powers.fetch_add(pl.powers, std::sync::atomic::Ordering::Relaxed); let mut g = stats.lock().unwrap(); g.0 += n; for k in 0..11 { g.1[k].0 += k_s[k].0; g.1[k].1 += k_s[k].1; g.1[k].2 += k_s[k].2; }
    }); } });
    let b = best.into_inner().unwrap(); let mut b = (b.score, b.plan); let g = stats.into_inner().unwrap(); let mut tr = trace.into_inner().unwrap(); tr.sort_by(|a, b| a.0.total_cmp(&b.0));
    eprintln!("best {:.6}, {} plays in {:.0}s ({:.0}/s)", b.0, g.0, t0.elapsed().as_secs_f64(), g.0 as f64 / t0.elapsed().as_secs_f64());
    eprintln!("answers worked out per play {:.0}", powers.load(std::sync::atomic::Ordering::Relaxed) as f64 / g.0.max(1) as f64); eprintln!("moves tried/taken/gain: {}", KINDS.iter().zip(&g.1).map(|(k, x)| format!("{k} {}/{}/{:.4}", x.0, x.1, x.2)).collect::<Vec<_>>().join(", "));
    let k = (tr.len() / 8).max(1); eprintln!("trace: {}", tr.iter().step_by(k).map(|x| format!("{:.0}s {:.4}", x.0, x.1)).collect::<Vec<_>>().join("  "));
    if undo > 0.0 && b.1.levels.len() == p0.levels.len() { let (n0, n1, s1) = take_back(&m, &p0, &mut b.1, nd, undo); eprintln!("undo: {n0} edits, {n1} stay, score {s1:.6}"); }
    let lv: Vec<String> = b.1.levels.iter().map(|l| format!("[{}]", l.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(","))).collect();
    let us: Vec<String> = b.1.uses.iter().enumerate().flat_map(|(d, v)| v.iter().filter(|x| x.1 > 1e-9).map(move |x| (d, *x))).map(|(d, x)| format!("[\"{}\",{d},{}]", m.uses[x.0 as usize].name, x.1)).collect();
    std::fs::write(&a[3], format!("{{\"levels\":[{}],\"uses\":[{}]}}", lv.join(","), us.join(","))).unwrap();
}
