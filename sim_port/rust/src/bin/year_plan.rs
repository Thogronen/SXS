//! The year plan's search and playback (year_calc/search.py writes the model and calls this).
//! year_plan play <model.json> <plan.json> <out.json>
//! year_plan run <model.json> <plan.json> <out.json> <last day> <day,day..|-> <check 0|1>
//! year_plan search <model.json> <plan.json> <out.json> <seconds> <threads> <seed> <seconds to undo> [item,item..]
//! year_plan parts <model.json> <plan.json> <out.json> <threads> <days> <other plan.json>..
//! year_plan whole <model.json> <plan.json> <out.json> <threads> <seconds> <steps> <known.json> [a step that gains less is the last]
//! Whole: the plan worked out as one linear problem, again and again from what was really played (planner/yplay/lp.rs).
//! Search: edits to the plan, judged only by the exact playback (planner/yplay.rs). Undo: every edit that gains nothing is
//! taken back, so a plan only moves where it gets better. With items named, only what they pay for, or what comes of it,
//! is edited: an inventory update moves nothing it has nothing to do with.
use sxs_sim::{json, planner::yplay::*};
use std::{sync::Mutex, time::Instant, collections::HashMap};
#[global_allocator]
static POOL: sxs_sim::pool::Pool = sxs_sim::pool::Pool;
/// `play`, and what was really done each day.
#[allow(clippy::type_complexity)]
fn play_used(pl: &mut Player, p: &Plan, from: usize, s: State, nd: usize) -> (Vec<State>, Vec<f64>, Vec<Vec<(u32, f64)>>, Vec<[Vec<(usize, f64)>; 2]>) {
    let (mut s, mut st, mut lg, mut us, mut lost) = (s, vec![], vec![], vec![], vec![]); let f = pl.m.first;
    for d in from..nd { st.push(s.clone()); let mut u = Some(vec![]); pl.day(&mut s, p, f + d as i32, &mut u); lg.push(s.last_w); us.push(u.unwrap()); lost.push([pl.lost.clone(), pl.low.clone()]); } st.push(s); (st, lg, us, lost)
}
fn read_plan(j: &json::Json, idx: &HashMap<&str, u32>, nd: usize) -> Plan {
    let mut p = Plan { levels: j.get("levels").arr().iter().map(|l| l.arr().iter().map(|x| x.f()).collect()).collect(), uses: vec![vec![]; nd] };
    for u in j.get("uses").arr() { let u = u.arr(); if let Some(k) = idx.get(u[0].s()) { bump(&mut p.uses[u[1].f() as usize], *k, u[2].f()); } } p
}
fn write_plan(m: &Model, p: &Plan, path: &str) {
    let lv: Vec<String> = p.levels.iter().map(|l| format!("[{}]", l.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(","))).collect();
    let us: Vec<String> = p.uses.iter().enumerate().flat_map(|(d, v)| v.iter().filter(|x| x.1 > 1e-9).map(move |x| (d, *x))).map(|(d, x)| format!("[\"{}\",{d},{}]", m.uses[x.0 as usize].name, x.1)).collect();
    std::fs::write(path, format!("{{\"levels\":[{}],\"uses\":[{}]}}", lv.join(","), us.join(","))).unwrap();
}
struct Rng(u64);
impl Rng { fn next(&mut self) -> u64 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; self.0 } fn below(&mut self, n: usize) -> usize { (self.next() >> 11) as usize % n.max(1) } fn unit(&mut self) -> f64 { (self.next() >> 11) as f64 / (1u64 << 53) as f64 } fn of<T: Copy>(&mut self, x: &[T]) -> T { x[self.below(x.len())] } }
struct Run { states: Vec<State>, logs: Vec<f64> }        // states[d] = morning of day d
fn play(pl: &mut Player, p: &Plan, from: usize, s: State, nd: usize) -> (Vec<State>, Vec<f64>) {
    let (mut s, mut st, mut lg) = (s, Vec::with_capacity(nd - from), Vec::with_capacity(nd - from)); let f = pl.m.first;
    for d in from..nd { st.push(s.clone()); pl.day(&mut s, p, f + d as i32, &mut None); lg.push(s.last_w); } st.push(s); (st, lg)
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
/// What an edit takes from and adds to the stocks, beside what the last playback left in them.
#[derive(Default)]
struct Ledger(Vec<(usize, f64)>);
impl Ledger {
    fn of(&self, i: usize) -> f64 { self.0.iter().find(|x| x.0 == i).map_or(0.0, |x| x.1) }
    fn add(&mut self, i: usize, x: f64) { match self.0.iter_mut().find(|y| y.0 == i) { Some(y) => y.1 += x, None => self.0.push((i, x)) } }
}
/// What the search needs to know to work back from an upgrade to the income that pays for it.
struct Ways { givers: Vec<Vec<u32>>, spenders: Vec<Vec<u32>>, most: Vec<f64>, daily: Vec<f64>, wanted: Vec<bool> }
impl Ways {
    fn new(m: &Model) -> Ways {
        let n = m.items.len(); let (mut givers, mut spenders, mut wanted) = (vec![vec![]; n], vec![vec![]; n], vec![false; n]);
        for (k, u) in m.uses.iter().enumerate() {
            for (i, v) in u.flat.iter().chain(&u.scaled) { if *v > 0.0 && !givers[*i].contains(&(k as u32)) { givers[*i].push(k as u32); } }
            for (i, v) in &u.cost { if *v > 0.0 { spenders[*i].push(k as u32); wanted[*i] = true; } }
        }
        for s in m.ladders.iter().flat_map(|l| &l.steps) { for (i, _) in &s.cost { wanted[*i] = true; } }
        Ways { givers, spenders, most: m.kept_most(), daily: m.daily(), wanted }
    }
    /// How much of item `i` can be spent on day `d` without taking it from anything the plan does later.
    fn spare(&self, m: &Model, st: &[State], q: &Plan, i: usize, d: usize) -> f64 {
        if self.most[i] <= 0.0 {        // gone with the day: today's supply less what is planned today
            let sum = |us: &[(u32, f64)]| us.iter().map(|(u, x)| x * (m.brings(*u as usize, i, &st[d + 1].lv) - m.uses[*u as usize].cost.iter().filter(|c| c.0 == i).map(|c| c.1).sum::<f64>())).sum::<f64>();
            return (self.daily[i] + sum(&q.uses[d])).max(0.0);
        }
        if self.most[i].is_finite() { st[d + 1].have[i].max(0.0) } else { st[d + 1..].iter().map(|s| s.have[i]).fold(f64::INFINITY, f64::min).max(0.0) }
    }
    /// `spare`, with what this edit has already taken and added. Stocks gone with the day read the edited plan itself.
    fn left(&self, m: &Model, st: &[State], q: &Plan, led: &Ledger, i: usize, d: usize) -> f64 {
        let x = self.spare(m, st, q, i, d); if self.most[i] <= 0.0 { x } else { (x + led.of(i)).max(0.0) }
    }
    /// `k` more (or fewer) of use `u` on day `t`, written in the ledger.
    fn put(&self, m: &Model, st: &[State], q: &mut Plan, led: &mut Ledger, u: u32, k: f64, t: usize) {
        bump(&mut q.uses[t], u, k); let us = &m.uses[u as usize];
        for (i, c) in &us.cost { led.add(*i, -c * k); }
        for (i, _) in us.flat.iter().chain(&us.scaled) { led.add(*i, m.brings(u as usize, *i, &st[t + 1].lv) * k); }
    }
    /// What one of item `i` costs through use `u`, in what it is paid with first.
    fn price(&self, m: &Model, st: &[State], u: u32, i: usize, t: usize) -> f64 {
        let per = m.brings(u as usize, i, &st[t + 1].lv); if per <= 0.0 { return f64::INFINITY; } m.uses[u as usize].cost.first().map_or(0.0, |c| c.1 / per)
    }
    /// The same goods bought where they cost less, that day or up to `back` days before, for what use `v` brings on day `t`. How much was moved.
    #[allow(clippy::too_many_arguments)]
    fn cheaper(&self, m: &Model, st: &[State], q: &mut Plan, lo: &mut usize, led: &mut Ledger, v: u32, t: usize, back: usize) -> f64 {
        let Some(paid) = m.uses[v as usize].cost.first().map(|c| c.0) else { return 0.0 }; let mut all = 0.0;
        if m.uses[v as usize].cost.len() != 1 || m.uses[v as usize].flat.iter().chain(&m.uses[v as usize].scaled).filter(|o| o.1 > 0.0).count() != 1 { return 0.0; }       // several things for one price: the rest would be lost
        for i in m.uses[v as usize].flat.iter().chain(&m.uses[v as usize].scaled).filter(|o| o.1 > 0.0 && self.most[o.0] > 0.0).map(|o| o.0) {
            let dear = self.price(m, st, v, i, t); let per_v = m.brings(v as usize, i, &st[t + 1].lv); if per_v <= 0.0 { continue; }
            let mut us: Vec<(f64, u32)> = self.givers[i].iter().filter(|u| **u != v && m.uses[**u as usize].cost.len() == 1 && m.uses[**u as usize].cost[0].0 == paid).map(|u| (self.price(m, st, *u, i, t), *u)).filter(|x| x.0 < dear * (1.0 - 1e-9)).collect();
            us.sort_by(|a, b| a.0.total_cmp(&b.0));
            for (_, u) in us { for s in (t.saturating_sub(back)..=t).rev() {
                let left = q.uses[t].iter().find(|y| y.0 == v).map_or(0.0, |y| y.1); if left <= 1e-6 { return all; }
                if !m.is_open(u as usize, m.first + s as i32, &st[s + 1].lv) || self.price(m, st, u, i, s) >= dear { continue; }
                let per = m.brings(u as usize, i, &st[s + 1].lv); let now = q.uses[s].iter().find(|y| y.0 == u).map_or(0.0, |y| y.1); let mut k = left * per_v / per;
                if m.uses[u as usize].caps[0] > 0.0 { k = k.min(m.uses[u as usize].caps[0] - now); } if k <= 1e-6 { continue; }
                self.put(m, st, q, led, u, k, s); self.put(m, st, q, led, v, -(k * per / per_v).min(left), t); *lo = (*lo).min(s); all += k * per;
            } }
        }
        all
    }
    /// Get `x` more of item `i` on days `a..=z`: from what lies spare, else instead of what brings the least needed things,
    /// else by getting what it costs first. How much of it was found.
    #[allow(clippy::too_many_arguments)]
    fn get(&self, m: &Model, st: &[State], r: &mut Rng, q: &mut Plan, lo: &mut usize, led: &mut Ledger, i: usize, x: f64, a: usize, z: usize, depth: usize) -> f64 {
        let day = m.first; let mut ways: Vec<u32> = self.givers[i].iter().copied().filter(|u| m.is_open(*u as usize, day + z as i32, &st[z + 1].lv)).collect(); if ways.is_empty() { return 0.0; }
        for k in (1..ways.len()).rev() { let j = r.below(k + 1); ways.swap(k, j); }
        if self.most[i] <= 0.0 { ways.sort_by(|p, q| { let c = |u: &u32| m.uses[*u as usize].cost.first().map_or(0.0, |c| c.1); c(p).total_cmp(&c(q)) }); }
        else { // three things to pay with, picked at random; for each, whatever sells for less of it comes first
            let mut pays: Vec<usize> = vec![]; let by = |u: &u32| m.uses[*u as usize].cost.first().map_or(usize::MAX, |c| c.0);
            for u in &ways { if !pays.contains(&by(u)) { pays.push(by(u)); } } pays.truncate(3); ways.retain(|u| pays.contains(&by(u)));
            let at = |u: &u32| pays.iter().position(|p| *p == by(u)).unwrap();
            ways.sort_by(|p, q| at(p).cmp(&at(q)).then(self.price(m, st, *p, i, z).total_cmp(&self.price(m, st, *q, i, z))));
        }
        let mut got = 0.0;
        for u in ways.into_iter().take(if self.most[i] <= 0.0 { 12 } else { 24 }) {
            let us = &m.uses[u as usize];
            for t in (a..=z).rev() {
                if got >= x { return got; }
                if !m.is_open(u as usize, day + t as i32, &st[t + 1].lv) { continue; }
                let per = m.brings(u as usize, i, &st[t + 1].lv); if per <= 0.0 { continue; }
                let mut k = ((x - got) / per).min((x / per / (z - a + 1) as f64).max(1.0)); let now = q.uses[t].iter().find(|y| y.0 == u).map_or(0.0, |y| y.1);
                if us.caps[0] > 0.0 { k = k.min(us.caps[0] - now); } if k <= 1e-6 { continue; }
                for (j, c) in &us.cost {
                    if *c <= 0.0 { continue; }
                    let mut have = self.left(m, st, q, led, *j, t); let want = c * k; if have >= want { continue; }
                    // instead of other things paid with the same: those whose yield lies about longest first
                    let from = if self.most[*j].is_finite() { t } else { t.saturating_sub(20) };
                    let mut cuts: Vec<(f64, usize, u32, f64)> = vec![];
                    if self.most[*j] > 0.0 { for e in from..=t { for (v, n) in &q.uses[e] { if *v == u || *n <= 1e-6 || !self.spenders[*j].contains(v) { continue; }
                        let w = &m.uses[*v as usize]; let idle = w.flat.iter().chain(&w.scaled).map(|(o, _)| self.spare(m, st, q, *o, e) / (m.brings(*v as usize, *o, &st[e + 1].lv) * n).max(1e-9)).fold(f64::INFINITY, f64::min);
                        cuts.push((idle.min(1.0) + 0.3 * r.unit(), e, *v, *n)); } } }
                    cuts.sort_by(|p, q| q.0.total_cmp(&p.0));
                    for (_, e, v, n) in cuts { if have >= want { break; } let c = m.uses[v as usize].cost.iter().find(|y| y.0 == *j).map_or(0.0, |y| y.1); if c <= 0.0 { continue; } let y = n.min((want - have) / c); self.put(m, st, q, led, v, -y, e); *lo = (*lo).min(e); have += y * c; }
                    if have < want && depth > 0 { let b = if self.most[*j].is_finite() { t } else { t.saturating_sub(7) }; have += self.get(m, st, r, q, lo, led, *j, want - have, b, t, depth - 1); }
                    k = k.min(have / c);
                }
                if k <= 1e-6 { continue; }
                self.put(m, st, q, led, u, k, t); *lo = (*lo).min(t); got += per * k;
            }
        }
        got
    }
    /// The plan without purchases whose yield is never touched again before the plan ends. Only what is paid with things that keep.
    fn without_dead(&self, m: &Model, st: &[State], p: &Plan) -> Plan {
        let nd = p.uses.len(); let mut q = p.clone(); let mut taken = vec![0.0; m.items.len()]; let mut low = vec![f64::INFINITY; m.items.len()];
        for d in (0..nd).rev() {
            for i in 0..low.len() { low[i] = low[i].min(st[d + 1].have[i]); }
            for y in q.uses[d].iter_mut() {
                let u = &m.uses[y.0 as usize]; if y.1 <= 1e-9 || !u.cost.iter().any(|c| self.most[c.0] == f64::INFINITY) || u.cost.iter().any(|c| self.most[c.0].is_finite() && self.most[c.0] > 0.0) { continue; }
                let out: Vec<(usize, f64)> = u.flat.iter().chain(&u.scaled).filter(|o| o.1 > 0.0).map(|o| (o.0, m.brings(y.0 as usize, o.0, &st[d + 1].lv))).collect();
                if out.is_empty() || out.iter().any(|o| !self.wanted[o.0] || self.most[o.0].is_finite()) { continue; }
                let k = out.iter().map(|o| (low[o.0] - taken[o.0]) / o.1).fold(y.1, f64::min); if k <= 1e-9 { continue; }
                for o in &out { taken[o.0] += o.1 * k; } y.1 -= k;
            }
        }
        q
    }
}
impl Ways {
    /// Offers that sell one thing for one thing, both of which keep.
    fn plain(&self, m: &Model, u: u32) -> Option<(usize, usize)> {
        let x = &m.uses[u as usize]; let mut o = x.flat.iter().chain(&x.scaled).filter(|o| o.1 > 0.0); let (Some(i), None) = (o.next(), o.next()) else { return None };
        if x.cost.len() != 1 || x.versions.len() > 1 || self.most[i.0] != f64::INFINITY || self.most[x.cost[0].0] != f64::INFINITY { return None; } Some((i.0, x.cost[0].0))
    }
    /// What can be bought with the same thing in more than one place.
    fn goods(&self, m: &Model) -> Vec<(usize, usize)> { let mut n: HashMap<(usize, usize), usize> = HashMap::new(); for u in 0..m.uses.len() { if let Some(k) = self.plain(m, u as u32) { *n.entry(k).or_default() += 1; } } let mut o: Vec<_> = n.into_iter().filter(|x| x.1 > 1).map(|x| x.0).collect(); o.sort(); o }
    /// The cheapest way to buy item `i` with `j` for what the plan really used of it: worked out, not searched. What must be there
    /// by each day follows from the stock; the earliest need takes the cheapest offer open up to then (at most `back` days before),
    /// which is the least that can be paid, as every later need could have used the same offers.
    fn cheapest(&self, m: &Model, st: &[State], used: &[Vec<(u32, f64)>], p: &Plan, i: usize, j: usize, back: usize) -> Option<(Plan, usize, f64, f64)> {
        let nd = used.len(); let us: Vec<u32> = self.givers[i].iter().copied().filter(|u| self.plain(m, *u) == Some((i, j))).collect(); let done = |u: u32, d: usize| used[d].iter().filter(|x| x.0 == u).map(|x| x.1).sum::<f64>();
        let mut room: Vec<Vec<(u32, f64, f64, f64)>> = vec![];      // day: (offer, price of one, how many it brings, uses left)
        let (mut cum, mut due, mut was) = (0.0, 0.0f64, 0.0); let mut need = vec![0.0; nd];
        for d in 0..nd {
            let mut here = vec![]; for u in &us { let k = done(*u, d); let per = m.brings(*u as usize, i, &st[d + 1].lv); cum += k * per; was += k * m.uses[*u as usize].cost[0].1; let x = &m.uses[*u as usize]; let own = x.caps[1..].iter().all(|c| *c <= 0.0) && !(x.group >= 0 && x.glim > 0.0);
                if per > 0.0 && m.is_open(*u as usize, m.first + d as i32, &st[d + 1].lv) { here.push((*u, x.cost[0].1 / per, per, if !own { k } else if x.caps[0] > 0.0 { x.caps[0] } else { f64::INFINITY })); } }
            here.sort_by(|a, b| a.1.total_cmp(&b.1)); room.push(here); let must = (cum - st[d + 1].have[i].max(0.0)).max(due); need[d] = must - due; due = must;
        }
        if was <= 0.0 { return None; }
        let mut q = p.clone(); for d in q.uses.iter_mut() { d.retain(|x| !us.contains(&x.0)); } let mut now = 0.0;
        for t in 0..nd { while need[t] > 1e-6 {
            let mut best: Option<(f64, usize, usize)> = None; for s in (t.saturating_sub(back)..=t).rev() { if let Some(k) = room[s].iter().position(|x| x.3 > 1e-9) { if best.is_none_or(|b| room[s][k].1 < b.0 * (1.0 - 1e-9)) { best = Some((room[s][k].1, s, k)); } } }
            let Some((_, s, k)) = best else { return None }; let o = &mut room[s][k]; let n = (need[t] / o.2).min(o.3); o.3 -= n; need[t] -= n * o.2; now += n * m.uses[o.0 as usize].cost[0].1; bump(&mut q.uses[s], o.0, n);
        } }
        let lo = (0..nd).find(|d| { let f = |z: &Plan| { let mut v: Vec<_> = z.uses[*d].iter().filter(|x| us.contains(&x.0) && x.1 > 1e-9).map(|x| (x.0, (x.1 * 1e6) as i64)).collect(); v.sort(); v }; f(p) != f(&q) })?; Some((q, lo, was, now))
    }
}
/// Buys everything the plan uses in the cheapest way (`Ways::cheapest`). What that saves lies unspent at first, so it counts for
/// what the same money does in this plan: measured by leaving out a twentieth of all it buys. The search then spends it.
fn buy(m: &Model, w: &Ways, p: &mut Plan, nd: usize, kept: std::sync::Arc<Kept>, tell: bool) -> f64 {
    let mut pl = Player::with(m, kept); let s = pl.start(); let mut b = play_used(&mut pl, p, 0, s, nd); let mut score: f64 = b.1.iter().sum(); let mut worth: HashMap<usize, f64> = HashMap::new(); let begun = score;
    for (i, j) in w.goods(m) {
        let x = match worth.get(&j) { Some(x) => *x, None => {
            let mut q = p.clone(); for y in q.uses.iter_mut().flatten() { if m.uses[y.0 as usize].cost.iter().any(|c| c.0 == j) { y.1 *= 0.95; } } let paid: f64 = b.2.iter().flatten().map(|y| m.uses[y.0 as usize].cost.iter().filter(|c| c.0 == j).map(|c| c.1 * y.1).sum::<f64>()).sum();
            let r = play_used(&mut pl, &q, 0, b.0[0].clone(), nd); let x = ((score - r.1.iter().sum::<f64>()) / (0.05 * paid).max(1e-9)).max(0.0); if tell { eprintln!("{} is worth {:.3e} mean log each, {paid:.0} paid", m.items[j], x / nd as f64); } worth.insert(j, x); x } };
        let mut best = None; let mut top = 1e-9;
        for back in [0usize, 7, 30, 100] {
            let Some((q, lo, was, now)) = w.cheapest(m, &b.0, &b.2, p, i, j, back) else { continue }; if now >= was { continue; }
            let r = play_used(&mut pl, &q, lo, b.0[lo].clone(), nd); let sc = b.1[..lo].iter().sum::<f64>() + r.1.iter().sum::<f64>(); let gain = sc - score + (was - now) * x; if gain > top { top = gain; best = Some((q, lo, r, sc, was, now, back)); }
        }
        if let Some((q, lo, r, sc, was, now, back)) = best { if tell { eprintln!("{} for {}: {was:.0} -> {now:.0}, up to {back} days before, mean log {:+.6}", m.items[i], m.items[j], (sc - score) / nd as f64); }
            score = sc; *p = q; b.0.truncate(lo); b.0.extend(r.0); b.1.truncate(lo); b.1.extend(r.1); b.2.truncate(lo); b.2.extend(r.2); }
    }
    if tell { eprintln!("bought anew: {:.6} -> {:.6}", begun / nd as f64, score / nd as f64); } score / nd as f64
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
/// The named chests with a choice, opened the day they come: every choice tried, the best kept if the plan gains by it.
fn open_chests(m: &Model, by_cost: &[Vec<u32>], named: &str, p: &mut Plan, nd: usize, from: usize, kept: &std::sync::Arc<Kept>) {
    let mut pl = Player::with(m, kept.clone()); let score = |pl: &mut Player, q: &Plan| { let s = pl.start(); let (st, lg) = play(pl, q, 0, s, nd); (st, lg.iter().sum::<f64>()) };
    let mut best = score(&mut pl, p).1;
    for it in (0..m.items.len()).filter(|i| named.split(',').any(|x| x == m.items[*i])) {
        let ways: Vec<u32> = by_cost[it].iter().copied().filter(|u| m.uses[*u as usize].name.starts_with("open box ")).collect(); if ways.is_empty() { continue; }
        let mut shut = p.clone(); for d in from..nd { shut.uses[d].retain(|x| !ways.contains(&x.0)); }
        let st = score(&mut pl, &shut).0; let came: Vec<(usize, f64)> = (from..nd).map(|d| (d, st[d + 1].have[it].floor() - if d == from { 0.0 } else { st[d].have[it].floor() })).filter(|x| x.1 > 0.0).collect();
        for u in ways { let mut q = shut.clone(); for (d, n) in &came { bump(&mut q.uses[*d], u, *n); } let x = score(&mut pl, &q).1; if x > best + 1e-9 { best = x; *p = q; } }
    }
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
/// Tries given to "need" and "cheaper", half each, on top of what they earn: "need" measured 2026-12-31 (facts FG139), the split in FG144.
const NEED_SHARE: f64 = 0.25;
const KINDS: [&str; 13] = ["sub", "shift", "pull", "lad", "swaplad", "add", "cut", "subday", "scale", "hold", "all to one", "need", "cheaper"];
/// A step may gain in one stretch of `part` days and lose more in another. Every stretch of every other plan is played by itself,
/// and from there to the end; those that gain are put together for as long as the whole gets stronger (facts.md FG165).
fn in_parts(m: &Model, p0: &Plan, others: &[Plan], n: usize, part: usize, kept: &std::sync::Arc<Kept>) -> (Plan, f64) {
    let (t0, nd) = (Instant::now(), p0.uses.len());
    let mut pl = Player::with(m, kept.clone()); let s = pl.start(); let (st, lg) = play(&mut pl, p0, 0, s, nd); let start = lg.iter().sum::<f64>() / nd as f64;
    let mut run = Mine { version: 0, plan: p0.clone(), run: Run { states: st, logs: lg }, score: start, finds: vec![] };
    // `on`: whose choices each day follows, 0 = the plan's own
    let mixed = |on: &[usize]| { let mut p = p0.clone(); for (d, w) in on.iter().enumerate().filter(|x| *x.1 > 0) { let o = &others[*w - 1]; p.uses[d] = o.uses[d].clone(); for (l, x) in p.levels.iter_mut().zip(&o.levels) { l[d] = x[d]; } } for l in p.levels.iter_mut() { for d in 1..nd { l[d] = l[d].max(l[d - 1]); } } p };
    let tried = |run: &Mine, ons: &[Vec<usize>]| -> Vec<f64> { let out = Mutex::new(vec![0.0f64; ons.len()]); let next = std::sync::atomic::AtomicUsize::new(0);
        std::thread::scope(|sc| { for _ in 0..n { sc.spawn(|| { let mut pl = Player::with(m, kept.clone()); loop { let k = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if k >= ons.len() { break; }
            let p = mixed(&ons[k]); let lo = run.until(&p); let mut s = run.run.states[lo].clone(); let mut sum: f64 = run.run.logs[..lo].iter().sum(); for d in lo..nd { sum += pl.day(&mut s, &p, m.first + d as i32, &mut None).max(1.0).ln(); } out.lock().unwrap()[k] = sum / nd as f64; } }); } }); out.into_inner().unwrap() };
    let mut todo: Vec<(usize, usize, usize)> = vec![]; for w in 1..=others.len() { for a in (0..nd).step_by(part) { for z in [(a + part).min(nd), nd] { if !todo.contains(&(w, a, z)) { todo.push((w, a, z)); } } } }
    let with = |on: &[usize], x: &(usize, usize, usize)| { let mut on = on.to_vec(); on[x.1..x.2].fill(x.0); on };
    let mut on = vec![0usize; nd]; let got = tried(&run, &todo.iter().map(|x| with(&on, x)).collect::<Vec<_>>()); let mut good: Vec<(f64, usize)> = got.iter().copied().enumerate().filter(|x| x.1 > start + 1e-6).map(|x| (x.1, x.0)).collect(); good.sort_by(|a, b| b.0.total_cmp(&a.0));
    eprintln!("{} of {} gain, best alone {:.4}, {:.0} s", good.len(), todo.len(), good.first().map_or(start, |x| x.0), t0.elapsed().as_secs_f64());
    let mut rest: std::collections::VecDeque<usize> = good.iter().map(|x| x.1).collect(); let (mut missed, mut first) = (0, true);
    while !rest.is_empty() && missed < 6 {
        let now: Vec<usize> = (0..if first { 1 } else { n }.min(rest.len())).map(|_| rest.pop_front().unwrap()).collect(); first = false; let ons: Vec<Vec<usize>> = now.iter().map(|k| with(&on, &todo[*k])).collect(); let got = tried(&run, &ons);
        let k = (0..got.len()).max_by(|a, b| got[*a].total_cmp(&got[*b])).unwrap(); if got[k] <= run.score + 1e-6 { missed += 1; continue; }
        missed = 0; on = ons[k].clone(); let p = mixed(&on); let lo = run.until(&p); run.set(&mut pl, p, lo); for (i, x) in now.iter().enumerate().rev() { if i != k { rest.push_front(*x); } } }
    (run.plan, run.score)
}
/// Most days a piece moves in a step: the widest first (it gains most by far in a season), a narrower one only once a step of the
/// wider gains nothing, for with many days at once it may change too much (both measured 2027-01-01).
const WIDTHS: [usize; 3] = [60, 14, 3];
/// How much of a step is done: each is played, for the worths are for one change at a time and all at once may be too much.
const SHARES: [f64; 4] = [1.0, 0.8, 0.6, 0.4];
/// Days in a stretch of a step that is also played by itself.
const PART: usize = 14;
/// 0.05% average Power: a step that gains less is the last.
const SMALL: f64 = 5e-4;
/// The plan made better until it no longer gets better, the time is up or so many steps are done. Every step is worked out in
/// one width and several shares, and the best is what the next step begins with. `known` {width: purchases} goes on from step
/// to step and from call to call.
fn whole(m: &Model, start: &Plan, threads: usize, secs: f64, rounds: usize, least: f64, known: &mut HashMap<usize, lp::Known>) -> Result<(Plan, f64), String> {
    let (t0, nd) = (Instant::now(), start.uses.len()); let mean = |x: &[f64]| x.iter().sum::<f64>() / nd as f64;
    let ledger = |p: &Plan, kept: &std::sync::Arc<Kept>| { let mut pl = Player::with(m, kept.clone()); let s = pl.start(); let (st, lg, us, _) = play_used(&mut pl, p, 0, s, nd); lp::Ledger::new(m, &st, lg, us) };
    let mut kept = std::sync::Arc::new(Kept::default()); let mut led = ledger(start, &kept); let (mut keep, mut best) = (start.clone(), led.score()); eprintln!("  one plan: start {best:.4}");
    let (mut step, mut at) = (0, 0);
    while step < rounds {
        if t0.elapsed().as_secs_f64() > secs { break; }
        let widths = [WIDTHS[at]];
        let states = { let mut pl = Player::with(m, kept.clone()); let s = pl.start(); play(&mut pl, &led.canon, 0, s, nd).0 };
        let t2 = Instant::now(); let asked = led.ask(widths[0], threads, &states, &kept); eprintln!("    {asked} questions, {:.0} s", t2.elapsed().as_secs_f64());
        let todo = Mutex::new(widths.to_vec()); let done: Mutex<Vec<(usize, Vec<(f64, Plan)>, lp::Known)>> = Mutex::new(vec![]); let failed = Mutex::new(None);
        std::thread::scope(|sc| { for _ in 0..threads.clamp(1, widths.len()) { sc.spawn(|| loop {
            let w = { let mut t = todo.lock().unwrap(); if t.is_empty() { break; } t.remove(0) }; let t1 = Instant::now(); let mut mine = known.get(&w).cloned().unwrap_or_default();
            let mut p = led.build(w, (threads / widths.len()).max(1), &states, &kept); let x = match p.solve(&mut mine, 3000.0) { Ok(x) => x, Err(e) => { *failed.lock().unwrap() = Some(e); break; } };
            let mut pl = Player::with(m, kept.clone()); let tried: Vec<(f64, Plan)> = SHARES.iter().map(|s| { let q = led.plan(&p, &x, *s); let s0 = pl.start(); (mean(&play(&mut pl, &q, 0, s0, nd).1), q) }).collect();
            eprintln!("    {w} days: {}; {}; {:.0} s in all", tried.iter().zip(SHARES).map(|(x, s)| format!("{:.4} at {s}", x.0)).collect::<Vec<_>>().join(", "), p.told, t1.elapsed().as_secs_f64()); done.lock().unwrap().push((w, tried, mine));
        }); } });
        if let Some(e) = failed.into_inner().unwrap() { return Err(e); }
        let mut done = done.into_inner().unwrap(); done.sort_by_key(|x| widths.iter().position(|w| *w == x.0)); let mut full = vec![]; let (mut top, mut to) = (f64::MIN, None);
        for (w, tried, mine) in done { known.insert(w, mine); full.push(tried[0].1.clone()); for (x, q) in tried { if x > top { (top, to) = (x, Some(q)); } } }
        let (q, part) = in_parts(m, &led.canon, &full, threads, PART, &kept); if part > top { (top, to) = (part, Some(q)); }
        let before = best;
        if top > best + 1e-5 {
            kept = Default::default(); sxs_sim::pool::share(); let to = to.unwrap(); led = ledger(&to, &kept);      // what was really played, without what never came true
            let real = { let mut pl = Player::with(m, kept.clone()); let s = pl.start(); mean(&play(&mut pl, &led.canon, 0, s, nd).1) };
            best = real.max(top); keep = if real >= top { led.canon.clone() } else { to };
        }
        eprintln!("  one plan, step {}: {top:.4}, best {best:.4}, {:.0} s", step + 1, t0.elapsed().as_secs_f64());
        if top > before + 1e-5 { step += 1; if top - before < least { break; } } else if at + 1 < WIDTHS.len() { at += 1; } else { break; }
    }
    Ok((keep, best))
}
/// Plans played side by side: the score of each.
fn plays(m: &Model, kept: &std::sync::Arc<Kept>, qs: &[Plan], n: usize, nd: usize) -> Vec<f64> {
    let out = Mutex::new(vec![0.0; qs.len()]); let next = std::sync::atomic::AtomicUsize::new(0);
    std::thread::scope(|sc| { for _ in 0..n.min(qs.len()) { sc.spawn(|| { let mut pl = Player::with(m, kept.clone()); loop { let k = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if k >= qs.len() { break; } let s0 = pl.start(); let f = play(&mut pl, &qs[k], 0, s0, nd).1.iter().sum::<f64>() / nd as f64; out.lock().unwrap()[k] = f; } }); } }); out.into_inner().unwrap()
}
/// Memory of this program now, in GB.
fn gb() -> f64 { #[repr(C)] #[derive(Default)] struct C { cb: u32, f: u32, v: [usize; 8] } extern "system" { fn K32GetProcessMemoryInfo(h: isize, c: *mut C, n: u32) -> i32; } let mut c = C::default(); unsafe { K32GetProcessMemoryInfo(-1, &mut c, 72); } c.v[1] as f64 / 1e9 }
/// Step after step, each worked out in stretches of `width` days side by side; the edges lie elsewhere every step.
#[allow(clippy::too_many_arguments)]
fn many(m: &Model, start: &Plan, threads: usize, solvers: usize, steps: usize, width: usize, rounds: usize, most: usize, secs: f64, save: &str) -> (Plan, f64) {
    let (t0, nd) = (Instant::now(), start.uses.len()); let mut hint: Option<lp::Hint> = None; let mut cur = start.clone(); let mut best = (f64::MIN, start.clone()); let mut still = 0;
    for step in 0..steps {
        if t0.elapsed().as_secs_f64() > secs { break; }
        let t1 = Instant::now(); sxs_sim::pool::share(); let kept = std::sync::Arc::new(Kept::default()); let mut pl = Player::with(m, kept.clone()); let s = pl.start(); let (st, lg, us, _) = play_used(&mut pl, &cur, 0, s, nd); let mut led = lp::Ledger::new(m, &st, lg, us); let s = pl.start(); let (states, l2) = play(&mut pl, &led.canon, 0, s, nd); let canon = l2.iter().sum::<f64>() / nd as f64;
        if led.score() > best.0 { best = (led.score(), cur.clone()); } if canon > best.0 { best = (canon, led.canon.clone()); }
        let off = [0, width / 2, width / 4, width * 3 / 4][step % 4]; let mut cuts: Vec<usize> = (0..).map(|k| k * width + off).take_while(|x| *x < nd).filter(|x| *x == 0 || (*x >= width / 4 && nd - *x >= width / 4)).collect(); if cuts.first() != Some(&0) { cuts.insert(0, 0); } cuts.push(nd);
        led.cuts = cuts.clone();
        let was = best.0; let t_play = t1.elapsed().as_secs_f64(); let g0 = gb(); let asked = led.ask(60, threads, &states, &kept); let t_ask = t1.elapsed().as_secs_f64(); let g1 = gb(); let mut p = led.build(60, threads, &states, &kept); p.tidy(); let t_build = t1.elapsed().as_secs_f64(); let g2 = gb(); drop(pl); drop(kept); sxs_sim::pool::share(); let kept = std::sync::Arc::new(Kept::default()); let g3 = gb();
        // the longest first: they decide how long the step takes
        let mut parts: Vec<(usize, usize)> = cuts.windows(2).map(|x| (x[0], x[1])).collect(); parts.sort_by_key(|x| std::cmp::Reverse(x.1 * 1000 - x.0 * 1000 + x.0)); let next = std::sync::atomic::AtomicUsize::new(0); let got: Mutex<Vec<(usize, Vec<f64>, lp::Hint, f64)>> = Mutex::new(vec![]);
        std::thread::scope(|sc| { for _ in 0..solvers.min(parts.len()) { sc.spawn(|| loop { let k = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if k >= parts.len() { break; } let t = Instant::now(); let (x, y, _) = p.solve_days(parts[k].0, parts[k].1, hint.as_ref(), rounds, most); let h = p.hint_of(&x, &y); got.lock().unwrap().push((parts[k].0, x, h, t.elapsed().as_secs_f64())); }); } });
        let mut got = got.into_inner().unwrap(); got.sort_by_key(|x| x.0); let t_solve = t1.elapsed().as_secs_f64(); let g4 = gb(); let mut h = lp::Hint::default(); let took: Vec<String> = got.iter().map(|x| format!("{:.0}", x.3)).collect(); let worth: f64 = got.iter().map(|g| p.worth(&g.1)).sum();
        let len = got[0].1.len(); let mix = |w: &[f64]| { let mut x = vec![0.0; len]; for (g, s) in got.iter().zip(w) { if *s != 0.0 { for (a, b) in x.iter_mut().zip(&g.1) { *a += b * s; } } } led.plan(&p, &x, 1.0) };
        // every stretch by itself at every share; then the best first, each added for as long as the whole gets better
        let g = got.len(); let from = |w: &[f64]| w.iter().position(|x| *x != 0.0).map_or(nd - 1, |k| got[k].0.saturating_sub(1));
        let score = |ws: &[Vec<f64>]| -> Vec<(f64, Plan)> { let out: Mutex<Vec<(usize, f64, Plan)>> = Mutex::new(vec![]); let next = std::sync::atomic::AtomicUsize::new(0);
            std::thread::scope(|sc| { for _ in 0..threads.min(ws.len()) { sc.spawn(|| { let mut pl = Player::with(m, kept.clone()); loop { let k = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if k >= ws.len() { break; } let q = mix(&ws[k]); let lo = from(&ws[k]); let f = (l2[..lo].iter().sum::<f64>() + play(&mut pl, &q, lo, states[lo].clone(), nd).1.iter().sum::<f64>()) / nd as f64; out.lock().unwrap().push((k, f, q)); } }); } });
            let mut o = out.into_inner().unwrap(); o.sort_by_key(|x| x.0); o.into_iter().map(|x| (x.1, x.2)).collect() };
        let mut ws: Vec<Vec<f64>> = SHARES.iter().map(|s| vec![*s; g]).collect(); for k in 0..g { for s in SHARES { let mut w = vec![0.0; g]; w[k] = s; ws.push(w); } }
        let mut list = score(&ws); let sc: Vec<f64> = list.iter().map(|x| x.0).collect();
        let mut rest: Vec<(f64, usize, f64)> = (0..g).map(|k| (0..SHARES.len()).map(|j| (sc[SHARES.len() * (k + 1) + j] - canon, k, SHARES[j])).max_by(|a, b| a.0.total_cmp(&b.0)).unwrap()).filter(|x| x.0 > 1e-6).collect(); rest.sort_by(|a, b| b.0.total_cmp(&a.0)); let alone: f64 = rest.iter().map(|x| x.0).sum();
        let (mut top, mut x) = (vec![0.0; g], canon); let mut passes = 0;
        while !rest.is_empty() { passes += 1;
            let tries: Vec<Vec<f64>> = (1..=rest.len()).map(|n| { let mut w = top.clone(); for r in &rest[..n] { w[r.1] = r.2; } w }).collect(); let got = score(&tries); let k = (0..got.len()).max_by(|a, b| got[*a].0.total_cmp(&got[*b].0)).unwrap();
            if got[k].0 > x + 1e-7 { x = got[k].0; top = tries[k].clone(); list.push(got[k].clone()); rest.drain(..(k + 2).min(rest.len())); } else { rest.remove(0); } }
        let b = list.iter().max_by(|a, b| a.0.total_cmp(&b.0)).unwrap().clone(); for (_, _, o, _) in got { h.join(o); } hint = Some(h);
        eprintln!("step {}: {canon:.5} -> {:.5} (all at one share {:.5}, added up {x:.5} of {:.5} {top:?}, {passes} passes), worth {worth:.2}; play {t_play:.0}, {asked} questions {:.0}, build {:.0}, solve {:.0} (each {}), replays {:.0}; {:.0} s so far", step + 1, b.0, sc[..SHARES.len()].iter().copied().fold(f64::MIN, f64::max), canon + alone, t_ask - t_play, t_build - t_ask, t_solve - t_build, took.join(" "), t1.elapsed().as_secs_f64() - t_solve, t0.elapsed().as_secs_f64());
        eprintln!("  GB: play {g0:.1}, questions {g1:.1}, build {g2:.1}, let go {g3:.1}, solved {g4:.1}, replays {:.1}; solver failed {} times, unsure {}", gb(), lp::FAILED.load(std::sync::atomic::Ordering::Relaxed), lp::SHORT.load(std::sync::atomic::Ordering::Relaxed));
        if b.0 > was + 1e-5 { still = 0; best = b.clone(); cur = b.1; if save != "-" { write_plan(m, &best.1, save); } } else { still += 1; cur = best.1.clone(); if still >= 2 { break; } }
    }
    (best.1, best.0)
}
fn main() {
    let a: Vec<String> = std::env::args().skip(1).collect(); let mode = a[0].clone();
    let m = Model::load(&json::parse(&std::fs::read_to_string(&a[1]).unwrap())); let from = 0usize;
    let j = json::parse(&std::fs::read_to_string(&a[2]).unwrap()); let nd = (m.last - m.first + 1) as usize;
    let mut p0 = Plan { levels: j.get("levels").arr().iter().map(|l| l.arr().iter().map(|x| x.f()).collect()).collect(), uses: vec![vec![]; nd] };
    let idx: HashMap<&str, u32> = m.uses.iter().enumerate().map(|(k, u)| (u.name.as_str(), k as u32)).collect();
    for u in j.get("uses").arr() { let u = u.arr(); if let Some(k) = idx.get(u[0].s()) { bump(&mut p0.uses[u[1].f() as usize], *k, u[2].f()); } }
    if mode == "run" {      // everything the plan does, for year_calc/frame.py `play`
        let snaps: Vec<i32> = a[5].split(',').filter_map(|x| x.parse().ok()).collect();
        match run(&m, &p0, a[4].parse().unwrap(), &snaps, a[6] == "1") { Ok(x) => std::fs::write(&a[3], x).unwrap(), Err(e) => { eprintln!("rule broken: {e}"); std::process::exit(3); } } return;
    }
    if mode == "play" {
        let t0 = Instant::now(); let mut pl = Player::new(&m); let s = pl.start(); let (st, lg) = play(&mut pl, &p0, 0, s, nd);
        eprintln!("score {:.6}, {:.2} s; {} answers {:.2} s, {} draws {:.2} s, weights {:.2} s", lg.iter().sum::<f64>() / nd as f64, t0.elapsed().as_secs_f64(), pl.powers, pl.tp, pl.draws, pl.tr, pl.tw);
        let rows: Vec<String> = (0..nd).map(|d| format!("[{},[{}]]", st[d + 1].last_p, st[d + 1].lv.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(","))).collect();
        std::fs::write(&a[3], format!("[{}]", rows.join(","))).unwrap(); return;
    }
    if mode == "step" {    // the questions of a real step, timed; the answers written out. step model plan out days threads
        let (w, n): (usize, usize) = (a[4].parse().unwrap(), a[5].parse().unwrap());
        let kept = std::sync::Arc::new(Kept::default()); let mut pl = Player::with(&m, kept.clone()); let s = pl.start(); let t0 = Instant::now(); let (_, lg, us, _) = { let s2 = s.clone(); play_used(&mut pl, &p0, 0, s2, nd) };
        eprintln!("play {:.2} s, score {:.12}", t0.elapsed().as_secs_f64(), lg.iter().sum::<f64>() / nd as f64); let (st, _) = play(&mut pl, &p0, 0, s, nd);
        let led = lp::Ledger::new(&m, &st, lg, us); let states = { let s = pl.start(); play(&mut pl, &led.canon, 0, s, nd).0 }; let t0 = Instant::now(); for x in &SPENT { x.store(0, std::sync::atomic::Ordering::Relaxed); }
        let asked = led.ask(w, n, &states, &kept); let sec = t0.elapsed().as_secs_f64(); eprintln!("{asked} questions, {sec:.2} s on {n} threads, {:.1} microseconds of a thread each; state, relic stats, strength, draw: {:?}", sec * n as f64 * 1e6 / asked as f64, SPENT.iter().map(|x| (x.load(std::sync::atomic::Ordering::Relaxed) as f64 / asked as f64 / 100.0).round() / 10.0).collect::<Vec<_>>());
        std::fs::write(&a[3], led.answers().iter().map(|x| format!("{} {} {} {:?}", x.0, x.1, x.2, x.3)).collect::<Vec<_>>().join("\n")).unwrap(); return;
    }
    if mode == "many" {    // many model plan out threads solvers steps width rounds most seconds
        let u = |k: usize| a[k].parse::<usize>().unwrap(); let (q, x) = many(&m, &p0, u(4), u(5), u(6), u(7), u(8), u(9), a[10].parse().unwrap(), &a[3]); write_plan(&m, &q, &a[3]); eprintln!("score {x:.6}"); return;
    }
    if mode == "small" {    // small model plan out days threads hint_in|- hint_out|- full|small tol rounds
        let (w, n): (usize, usize) = (a[4].parse().unwrap(), a[5].parse().unwrap());
        let kept = std::sync::Arc::new(Kept::default()); let mut pl = Player::with(&m, kept.clone()); let s = pl.start(); let (_, lg, us, _) = { let s2 = s.clone(); play_used(&mut pl, &p0, 0, s2, nd) }; let (st, _) = play(&mut pl, &p0, 0, s, nd);
        let led = lp::Ledger::new(&m, &st, lg, us); let states = { let s = pl.start(); play(&mut pl, &led.canon, 0, s, nd).0 }; let mut p = led.build(w, n, &states, &kept); eprintln!("start {:.5}; {}", led.score(), p.told); p.tidy();
        let hint = if a[6] == "-" { None } else { Some(lp::Hint::read(&a[6])) };
        for how in a[8].split(',') {
            if let Some(z) = how.strip_prefix('d') {    // d rounds : most : cut.cut.cut (days); stretches side by side, each put in at the share that plays best
                let v: Vec<&str> = z.split(':').collect(); let cuts: Vec<usize> = v[2].split('.').map(|x| x.parse().unwrap()).collect(); let t = Instant::now(); let parts: Vec<(usize, usize)> = cuts.windows(2).map(|x| (x[0], x[1].min(nd))).collect();
                let next = std::sync::atomic::AtomicUsize::new(0); let got: Mutex<Vec<(usize, Vec<f64>, f64)>> = Mutex::new(vec![]);
                std::thread::scope(|sc| { for _ in 0..n.min(parts.len()) { sc.spawn(|| loop { let k = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if k >= parts.len() { break; } let (x, _, told) = p.solve_days(parts[k].0, parts[k].1, hint.as_ref(), v[0].parse().unwrap(), v[1].parse().unwrap()); eprintln!("  days {:?}: {told}", parts[k]); let w = p.worth(&x); got.lock().unwrap().push((k, x, w)); }); } });
                let mut got = got.into_inner().unwrap(); got.sort_by_key(|x| x.0); let sec = t.elapsed().as_secs_f64(); let sum: f64 = got.iter().map(|x| x.2).sum();
                let score = |xs: Vec<Vec<f64>>| -> Vec<(f64, Plan)> { let out: Mutex<Vec<(usize, f64, Plan)>> = Mutex::new(vec![]); let next = std::sync::atomic::AtomicUsize::new(0); std::thread::scope(|sc| { for _ in 0..n.min(xs.len()) { sc.spawn(|| { let mut pl = Player::with(&m, kept.clone()); loop { let k = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if k >= xs.len() { break; } let q = led.plan(&p, &xs[k], 1.0); let s0 = pl.start(); let f = play(&mut pl, &q, 0, s0, nd).1.iter().sum::<f64>() / nd as f64; out.lock().unwrap().push((k, f, q)); } }); } }); let mut o = out.into_inner().unwrap(); o.sort_by_key(|x| x.0); o.into_iter().map(|x| (x.1, x.2)).collect() };
                let all = score(SHARES.iter().map(|s| { let mut x = vec![0.0; got[0].1.len()]; for g in &got { for (a, b) in x.iter_mut().zip(&g.1) { *a += b * s; } } x }).collect());
                let (mut base, mut best) = (vec![0.0; got[0].1.len()], (led.score(), led.canon.clone())); let mut took = vec![];
                for g in &got { let xs: Vec<Vec<f64>> = SHARES.iter().map(|s| base.iter().zip(&g.1).map(|(a, b)| a + b * s).collect()).collect(); let r = score(xs.clone()); let k = (0..r.len()).max_by(|a, b| r[*a].0.total_cmp(&r[*b].0)).unwrap(); if r[k].0 > best.0 { best = r[k].clone(); base = xs[k].clone(); took.push(SHARES[k]); } else { took.push(0.0); } }
                eprintln!("{how}: {sec:.1} s ({:.1} with replays), worth {sum:.4}; all at once {}; one by one {:.5} {took:?}", t.elapsed().as_secs_f64(), all.iter().zip(SHARES).map(|(x, s)| format!("{:.5} at {s}", x.0)).collect::<Vec<_>>().join(", "), best.0);
                if a[3] != "-" { let b = all.into_iter().chain([best]).max_by(|a, b| a.0.total_cmp(&b.0)).unwrap(); write_plan(&m, &b.1, &a[3]); } continue;
            }
            let t = Instant::now(); let (x, h) = if how == "full" { p.solve_full(hint.as_ref()) } else if let Some(z) = how.strip_prefix('f') { let v: Vec<&str> = z.split(':').collect();   // f tol : uses 0/1 : rounds : days
                p.solve_fewer(hint.as_ref(), v[0].parse().unwrap(), v[1] == "1", &v[3].split('.').filter_map(|x| x.parse().ok()).collect::<Vec<i64>>(), v[2].parse().unwrap()) } else { let o: Vec<f64> = how.split(':').map(|x| x.parse().unwrap()).collect(); p.solve_small(hint.as_ref(), o[0], o[1] as usize) }; let sec = t.elapsed().as_secs_f64();
            let tried: Vec<(f64, Plan)> = SHARES.iter().map(|s| { let q = led.plan(&p, &x, *s); let s0 = pl.start(); (play(&mut pl, &q, 0, s0, nd).1.iter().sum::<f64>() / nd as f64, q) }).collect();
            eprintln!("{how}: {sec:.1} s, worth {:.4}; {}", p.worth(&x), tried.iter().zip(SHARES).map(|(x, s)| format!("{:.5} at {s}", x.0)).collect::<Vec<_>>().join(", "));
            if a[7] != "-" { h.write(&a[7]); } if a[3] != "-" { let b = tried.iter().max_by(|a, b| a.0.total_cmp(&b.0)).unwrap(); write_plan(&m, &b.1, &a[3]); }
        } return;
    }
    if mode == "facts" {    // what the plan really does, day by day: score, levels, stocks in the evening, uses done
        let mut pl = Player::new(&m); let s = pl.start(); let b = play_used(&mut pl, &p0, 0, s, nd); let list = |x: &[f64]| x.iter().map(|v| v.to_string()).collect::<Vec<_>>().join(",");
        let lv: Vec<String> = b.0.iter().map(|s| format!("[{}]", s.lv.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(","))).collect(); let have: Vec<String> = b.0.iter().map(|s| format!("[{}]", list(&s.have))).collect();
        let used: Vec<String> = b.2.iter().map(|d| format!("[{}]", d.iter().map(|x| format!("[{},{}]", x.0, x.1)).collect::<Vec<_>>().join(","))).collect();
        let of = |k: usize| b.3.iter().map(|d| format!("[{}]", d[k].iter().map(|x| format!("[{},{}]", x.0, x.1)).collect::<Vec<_>>().join(","))).collect::<Vec<_>>().join(","); let (lost, low) = (of(0), of(1));
        std::fs::write(&a[3], format!("{{\"log\":[{}],\"lv\":[{}],\"have\":[{}],\"used\":[{}],\"lost\":[{}],\"low\":[{}]}}", list(&b.1), lv.join(","), have.join(","), used.join(","), lost, low)).unwrap(); return;
    }
    if mode == "ask" {      // score of evenings of the plan with other levels. ask model plan out questions threads; a question: [day index, [[ladder, level], ...]]
        let qs = json::parse(&std::fs::read_to_string(&a[4]).unwrap()); let qs: Vec<(usize, Vec<(usize, i32)>)> = qs.arr().iter().map(|q| { let q = q.arr(); (q[0].f() as usize, q[1].arr().iter().map(|x| { let x = x.arr(); (x[0].f() as usize, x[1].f() as i32) }).collect()) }).collect();
        let kept = std::sync::Arc::new(Kept::default()); let mut pl = Player::with(&m, kept.clone()); let s = pl.start(); let (st, _) = play(&mut pl, &p0, 0, s, nd); let n: usize = a[5].parse().unwrap(); let out = Mutex::new(vec![0.0f64; qs.len()]); let next = std::sync::atomic::AtomicUsize::new(0);
        std::thread::scope(|sc| { for _ in 0..n { sc.spawn(|| { let mut pl = Player::with(&m, kept.clone()); loop { let k = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if k >= qs.len() { break; } let x = pl.with_levels(&st[qs[k].0 + 1], m.first + qs[k].0 as i32, &qs[k].1, &st[..=qs[k].0]); out.lock().unwrap()[k] = x; } }); } });
        std::fs::write(&a[3], format!("[{}]", out.into_inner().unwrap().iter().map(|x| x.to_string()).collect::<Vec<_>>().join(","))).unwrap(); return;
    }
    if mode == "mix" {      // another plan's choices taken over wherever the plan is no weaker for them: all at once, then by halves. mix model plan out seconds other
        let o = json::parse(&std::fs::read_to_string(&a[5]).unwrap()); let mut q = Plan { levels: o.get("levels").arr().iter().map(|l| l.arr().iter().map(|x| x.f()).collect()).collect(), uses: vec![vec![]; nd] };
        for u in o.get("uses").arr() { let u = u.arr(); if let Some(k) = idx.get(u[0].s()) { bump(&mut q.uses[u[1].f() as usize], *k, u[2].f()); } }
        let mut p = p0.clone(); let (n0, n1, x) = take_back(&m, &q, &mut p, nd, a[4].parse().unwrap()); eprintln!("{n0} differences, {n1} left, score {x:.6}"); write_plan(&m, &p, &a[3]); return;
    }
    if mode == "parts" {    // which stretches of days of other plans make this one stronger. parts model plan out threads days other [other..]
        let (n, part) = (a[4].parse::<usize>().unwrap(), a[5].parse::<usize>().unwrap()); let t0 = Instant::now();
        let others: Vec<Plan> = a[6..].iter().map(|f| read_plan(&json::parse(&std::fs::read_to_string(f).unwrap()), &idx, nd)).collect();
        let (p, x) = in_parts(&m, &p0, &others, n, part, &Default::default()); write_plan(&m, &p, &a[3]); eprintln!("score {x:.6}, {:.0} s", t0.elapsed().as_secs_f64()); return;
    }
    if mode == "whole" {    // the plan worked out as one whole. whole model plan out threads seconds steps known(a file, read if it is there and written)
        let mut known: HashMap<usize, lp::Known> = std::fs::read_to_string(&a[7]).map_or_else(|_| HashMap::new(), |t| json::parse(&t).arr().iter().map(|w| { let w = w.arr(); (w[0].f() as usize, w[1].arr().iter().map(|x| { let x = x.pair(); (x.0 as u32, x.1 as u32) }).collect()) }).collect());
        match whole(&m, &p0, a[4].parse().unwrap(), a[5].parse().unwrap(), a[6].parse().unwrap(), a.get(8).map_or(SMALL, |x| x.parse().unwrap()), &mut known) { Ok((p, x)) => { write_plan(&m, &p, &a[3]); eprintln!("score {x:.6}"); } Err(e) => { eprintln!("{e}"); std::process::exit(4); } }
        let all: Vec<String> = known.iter().map(|(w, k)| format!("[{w},[{}]]", k.iter().map(|x| format!("[{},{}]", x.0, x.1)).collect::<Vec<_>>().join(","))).collect(); std::fs::write(&a[7], format!("[{}]", all.join(","))).unwrap(); return;
    }
    if mode == "buy" { let mut p = p0.clone(); let t0 = Instant::now(); buy(&m, &Ways::new(&m), &mut p, nd, Default::default(), true); eprintln!("{:.0}s", t0.elapsed().as_secs_f64()); write_plan(&m, &p, &a[3]); return; }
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
    if let Some(x) = a.get(8).filter(|x| !x.is_empty()) { open_chests(&m, &by_cost, x, &mut p0, nd, from, &kept); }
    // purchases nothing ever comes of are dropped first, as far as the plan is no weaker for it
    let ways = Ways::new(&m);
    if reach.is_none() {
        let mut pl = Player::with(&m, kept.clone()); let s = pl.start(); let (st, _) = play(&mut pl, &p0, 0, s, nd); let bare = ways.without_dead(&m, &st, &p0); drop(pl);
        let (n0, n1, _) = take_back(&m, &bare, &mut p0, nd, secs * 0.1); eprintln!("purchases never used: {n0}, {} dropped", n0 - n1);
    }
    // how to pay for what the plan uses is worked out, not searched; the search spends what that saves (facts FG146)
    if reach.is_none() { let x = buy(&m, &ways, &mut p0, nd, kept.clone(), true); eprintln!("bought anew, score {x:.6}"); }
    let best = Mutex::new(Shared { version: 0, score: f64::MIN, plan: p0.clone() }); let stats = Mutex::new((0u64, [(0u64, 0u64, 0.0f64); 13])); let t0 = Instant::now(); let trace = Mutex::new(vec![]); let powers = std::sync::atomic::AtomicU64::new(0);
    std::thread::scope(|sc| { for th in 0..threads { let kept = kept.clone(); let (m, p0, best, stats, trace, by_cost, takers, powers, reach, ways) = (&m, &p0, &best, &stats, &trace, &by_cost, &takers, &powers, &reach, &ways); sc.spawn(move || {
        let mut r = Rng(0x9E3779B97F4A7C15u64.wrapping_mul(seed * 1000 + th as u64 + 1)); for _ in 0..9 { r.next(); }
        let mut pl = Player::with(m, kept.clone()); let s = pl.start(); let (st, lg) = play(&mut pl, p0, 0, s, nd);
        let mut me = Mine { version: 0, plan: p0.clone(), score: lg.iter().sum::<f64>() / nd as f64, run: Run { states: st, logs: lg }, finds: vec![] };
        if th == 0 { eprintln!("start {:.6} after {:.1}s", me.score, t0.elapsed().as_secs_f64()); }
        { let mut b = best.lock().unwrap(); if b.version == 0 { b.score = me.score; } }
        let (mut n, mut k_s) = (0u64, [(0u64, 0u64, 0.0f64); 13]); let mut sync = Instant::now(); let mut paid = vec![(0.0f64, 0.0f64); m.ladders.len()];
        while t0.elapsed().as_secs_f64() < secs {
            if sync.elapsed().as_secs_f64() > 1.0 { if me.share(m, &mut pl, best) { trace.lock().unwrap().push((t0.elapsed().as_secs_f64(), me.score)); } sync = Instant::now(); }
            let (p, cur) = (&me.plan, &me.run);
            let d = from + r.below(nd - from); let w = r.of(&[1usize, 1, 2, 3, 5, 8, 14, 30]); let e = (d + w).min(nd); 
            // the kinds of edit that have paid most per try are tried most; none is ever dropped
            let kind = { let pay: Vec<f64> = k_s.iter().map(|x| (x.2 + 1e-6) / (x.0 + 10) as f64).collect(); let all: f64 = pay.iter().sum(); let mut x = r.unit(); let mut k = 0; while k < 12 { let w = 0.5 / 13.0 + 0.5 * pay[k] / all; if x < w { break; } x -= w; k += 1; } { let x = r.unit(); if x < NEED_SHARE * 0.5 { 12 } else if x < NEED_SHARE { 11 } else { k } } };
             let mut q = p.clone(); let mut lo = d; let mut aim = None; let mut led = Ledger::default();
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
                11 | 12 => { // the next upgrades of one kind, and whatever they are short of; 12: paid with what buying the same goods for less saves
                    if kind == 12 {
                        let live: Vec<u32> = p.uses[d].iter().filter(|x| x.1 > 1e-6).map(|x| x.0).collect(); if live.is_empty() { continue; } let v = live[r.below(live.len())]; let back = r.of(&[0usize, 3, 7, 14, 30]); let mut any = 0.0;
                        for t in d..e { any += ways.cheaper(m, &cur.states, &mut q, &mut lo, &mut led, v, t, back); } if any <= 0.0 { continue; }
                    }
                    let mut n = if r.unit() < 0.5 { m.deciding[r.below(m.deciding.len())] } else { let w = |k: &usize| (paid[*k].1 + 1e-6) / (paid[*k].0 + 5.0); let mut x = r.unit() * m.deciding.iter().map(w).sum::<f64>(); *m.deciding.iter().find(|k| { x -= w(k); x <= 0.0 }).unwrap_or(&m.deciding[0]) };
                    aim = Some(n); let eve = &cur.states[d + 1]; let day = m.first + d as i32; let mut ok = false;
                    for _ in 0..4 { let l = &m.ladders[n]; let at = eve.lv[n] as usize; if at >= l.steps.len() || (l.s0 != 0 && day < l.s0) || (l.s1 != 0 && day > l.s1) || day < l.steps[at].day { break; }
                        match l.steps[at].needs.iter().find(|(a, b)| eve.lv[*a] < *b) { Some((a, _)) => n = *a, None => { ok = true; break; } } }
                    if !ok { paid[aim.unwrap()].0 += 0.2; if kind == 11 { continue; } }
                    if ok {
                    let l = &m.ladders[n]; let at = eve.lv[n] as usize; let up = r.of(&[1usize, 1, 2, 3, 5, 10, 20]); let to = (at + up).min(l.steps.len());
                    let mut need: Vec<(usize, f64)> = vec![]; for s in &l.steps[at..to] { for (i, v) in &s.cost { match need.iter_mut().find(|y| y.0 == *i) { Some(y) => y.1 += v, None => need.push((*i, *v)) } } }
                    if need.is_empty() && kind == 11 { continue; } let back = r.of(&[1usize, 3, 7, 14, 30]);
                    for (i, v) in need { let have = ways.left(m, &cur.states, &q, &led, i, d); if have < v { ways.get(m, &cur.states, &mut r, &mut q, &mut lo, &mut led, i, (v - have) * 1.0001, d.saturating_sub(back - 1), d, 2); } led.add(i, -v); }
                    if !l.free { let more = r.unit() < 0.5; for t in d..nd { let x = &mut q.levels[n][t]; *x = if more { *x + (to - at) as f64 } else { x.max(to as f64) }.min(l.steps.len() as f64); } }
                    }
                }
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
            let s = cur.states[lo].clone(); let (st, lg) = play(&mut pl, &q, lo, s, nd); n += 1; k_s[kind].0 += 1; if let Some(a) = aim { paid[a].0 += 1.0; }
            let sc2 = (cur.logs[..lo].iter().sum::<f64>() + lg.iter().sum::<f64>()) / nd as f64;
            if sc2 > me.score + 1e-9 { k_s[kind].1 += 1; k_s[kind].2 += sc2 - me.score; if let Some(a) = aim { paid[a].1 += sc2 - me.score; } me.finds.push(change(&me.plan, &q, 0)); me.score = sc2; me.plan = q; me.run.states.truncate(lo); me.run.states.extend(st); me.run.logs.truncate(lo); me.run.logs.extend(lg); }
        }
        if me.share(m, &mut pl, best) { trace.lock().unwrap().push((t0.elapsed().as_secs_f64(), me.score)); }
        powers.fetch_add(pl.powers, std::sync::atomic::Ordering::Relaxed); let mut g = stats.lock().unwrap(); g.0 += n; for k in 0..13 { g.1[k].0 += k_s[k].0; g.1[k].1 += k_s[k].1; g.1[k].2 += k_s[k].2; }
    }); } });
    let b = best.into_inner().unwrap(); let mut b = (b.score, b.plan); let g = stats.into_inner().unwrap(); let mut tr = trace.into_inner().unwrap(); tr.sort_by(|a, b| a.0.total_cmp(&b.0));
    eprintln!("best {:.6}, {} plays in {:.0}s ({:.0}/s)", b.0, g.0, t0.elapsed().as_secs_f64(), g.0 as f64 / t0.elapsed().as_secs_f64());
    eprintln!("answers worked out per play {:.0}", powers.load(std::sync::atomic::Ordering::Relaxed) as f64 / g.0.max(1) as f64); eprintln!("moves tried/taken/gain: {}", KINDS.iter().zip(&g.1).map(|(k, x)| format!("{k} {}/{}/{:.4}", x.0, x.1, x.2)).collect::<Vec<_>>().join(", "));
    let k = (tr.len() / 8).max(1); eprintln!("trace: {}", tr.iter().step_by(k).map(|x| format!("{:.0}s {:.4}", x.0, x.1)).collect::<Vec<_>>().join("  "));
    if undo > 0.0 && b.1.levels.len() == p0.levels.len() { let (n0, n1, s1) = take_back(&m, &p0, &mut b.1, nd, undo); eprintln!("undo: {n0} edits, {n1} stay, score {s1:.6}"); }
    write_plan(&m, &b.1, &a[3]);
}
