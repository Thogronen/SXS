// Port of sim_port/js/search.mjs (itself sim_fast/search.py): additive screen, finalists, slot order, charm swaps.
use crate::{run_fight, Model, Rng, Scratch};
use std::collections::HashMap;
use std::sync::atomic::{AtomicUsize, Ordering};

#[derive(Clone)]
pub struct Job { pub o: Vec<i32>, pub c: Vec<i32>, pub st: usize, pub seed: u32, pub turns: i32 }

pub struct Runner<'a> { pub m: &'a Model, pub threads: usize, memo: HashMap<String, f64>, pub fights: u64, pub hits: u64, scratches: Vec<Scratch> }

impl<'a> Runner<'a> {
    pub fn new(m: &'a Model, threads: usize) -> Runner<'a> {
        Runner { m, threads: threads.max(1), memo: HashMap::new(), fights: 0, hits: 0, scratches: (0..threads.max(1)).map(|_| Scratch::new()).collect() }
    }
    fn key(j: &Job) -> String { format!("{:?}|{:?}|{}|{}|{}", j.o, j.c, j.st, j.seed, j.turns) }
    pub fn run(&mut self, jobs: &[Job]) -> Vec<f64> {
        let keys: Vec<String> = jobs.iter().map(Self::key).collect();
        let mut todo: Vec<usize> = vec![]; let mut seen: HashMap<&str, ()> = HashMap::new();
        for (i, k) in keys.iter().enumerate() { if self.memo.contains_key(k) { self.hits += 1; } else if seen.insert(k.as_str(), ()).is_none() { todo.push(i); } else { self.hits += 1; } }
        let m = self.m;
        let results: Vec<(usize, f64)> = if self.threads <= 1 || todo.len() < 8 {
            let sc = &mut self.scratches[0];
            todo.iter().map(|&i| { let j = &jobs[i]; (i, run_fight(m, sc, &j.o, &j.c, j.st, j.seed, j.turns).0) }).collect()
        } else {
            let next = AtomicUsize::new(0); let todo_ref = &todo;
            let mut parts: Vec<Vec<(usize, f64)>> = vec![];
            std::thread::scope(|s| {
                let hs: Vec<_> = self.scratches.iter_mut().map(|sc| { let next = &next; s.spawn(move || {
                    let mut out = vec![];
                    loop { let n = next.fetch_add(1, Ordering::Relaxed); if n >= todo_ref.len() { break; }
                        let i = todo_ref[n]; let j = &jobs[i]; out.push((i, run_fight(m, sc, &j.o, &j.c, j.st, j.seed, j.turns).0)); }
                    out }) }).collect();
                for h in hs { parts.push(h.join().unwrap()); }
            });
            parts.into_iter().flatten().collect()
        };
        self.fights += results.len() as u64;
        for (i, v) in results { self.memo.insert(keys[i].clone(), v); }
        keys.iter().map(|k| self.memo[k]).collect()
    }
}

fn gmean(xs: &[f64]) -> f64 { (xs.iter().map(|x| x.max(1e-9).ln()).sum::<f64>() / xs.len() as f64).exp() }

fn combinations(n: usize, k: usize) -> Vec<Vec<usize>> {
    let mut out = vec![]; let mut idx: Vec<usize> = (0..k).collect();
    loop {
        out.push(idx.clone());
        let mut i = k as isize - 1; while i >= 0 && idx[i as usize] == n - k + i as usize { i -= 1; }
        if i < 0 { return out; }
        let i = i as usize; idx[i] += 1; for j in i + 1..k { idx[j] = idx[j - 1] + 1; }
    }
}
fn permutations(a: &[i32]) -> Vec<Vec<i32>> {
    if a.len() <= 1 { return vec![a.to_vec()]; }
    let mut r = vec![];
    for i in 0..a.len() { let mut rest = a.to_vec(); let x = rest.remove(i); for mut p in permutations(&rest) { p.insert(0, x); r.push(p); } }
    r
}

pub struct Req { key: String, orders: Vec<Vec<i32>>, charms: Vec<i32>, stages: Vec<usize>, seeds: u32, turns: i32 }
fn req(key: &str, orders: Vec<Vec<i32>>, charms: &[i32], stages: &[usize], seeds: u32, turns: i32) -> Req { Req { key: key.to_string(), orders, charms: charms.to_vec(), stages: stages.to_vec(), seeds, turns } }

fn batch(rt: &mut Runner, cost: &HashMap<usize, f64>, reqs: &[Req]) -> HashMap<String, Vec<f64>> {
    let mut jobs = vec![]; let mut own = vec![];
    for (ri, r) in reqs.iter().enumerate() { for (oi, o) in r.orders.iter().enumerate() { for (si, &st) in r.stages.iter().enumerate() { for k in 0..r.seeds {
        jobs.push(Job { o: o.clone(), c: r.charms.clone(), st, seed: 100 + k, turns: r.turns }); own.push((ri, oi, si)); } } } }
    let mut idx: Vec<usize> = (0..jobs.len()).collect();
    idx.sort_by(|&a, &b| { let ca = cost.get(&jobs[a].st).copied().unwrap_or(20.0) * jobs[a].turns as f64; let cb = cost.get(&jobs[b].st).copied().unwrap_or(20.0) * jobs[b].turns as f64; cb.partial_cmp(&ca).unwrap() });
    let sorted: Vec<Job> = idx.iter().map(|&i| jobs[i].clone()).collect();
    let res = rt.run(&sorted);
    let mut acc: Vec<Vec<Vec<Vec<f64>>>> = reqs.iter().map(|r| r.orders.iter().map(|_| r.stages.iter().map(|_| vec![]).collect()).collect()).collect();
    for (n, &i) in idx.iter().enumerate() { let (ri, oi, si) = own[i]; acc[ri][oi][si].push(res[n]); }
    let mut out = HashMap::new();
    for (ri, r) in reqs.iter().enumerate() {
        out.insert(r.key.clone(), acc[ri].iter().map(|per| gmean(&per.iter().map(|v| v.iter().sum::<f64>() / v.len() as f64).collect::<Vec<_>>())).collect());
    }
    out
}

fn solve_ridge(x: &[Vec<f64>], y: &[f64], lam: f64) -> Vec<f64> {
    let n = x[0].len(); let mut a = vec![vec![0.0f64; n + 1]; n];
    for i in 0..x.len() { for p in 0..n { if x[i][p] == 0.0 { continue; } a[p][n] += x[i][p] * y[i]; for q in 0..n { a[p][q] += x[i][p] * x[i][q]; } } }
    for p in 0..n { a[p][p] += lam; }
    for c in 0..n {
        let mut p = c; for r in c + 1..n { if a[r][c].abs() > a[p][c].abs() { p = r; } }
        a.swap(c, p);
        for r in 0..n { if r != c { let f = a[r][c] / a[c][c]; if f != 0.0 { for k in c..=n { let v = a[c][k]; a[r][k] -= f * v; } } } }
    }
    (0..n).map(|i| a[i][n] / a[i][i]).collect()
}

pub struct GroupResult { pub best_set: Vec<String>, pub order: Vec<String>, pub charms: Vec<String>, pub charm_gain: f64, pub score: f64, pub swaps: Vec<(Vec<String>, f64)>, pub set_table: Vec<(Vec<i32>, f64)> }
pub struct Rec { pub groups: Vec<(String, GroupResult)>, pub timing: Vec<(String, f64)>, pub fights: u64, pub total_ms: f64 }

pub fn recommend(m: &Model, rt: &mut Runner, mode: &str, seed: u32) -> Rec {
    let s = m.data.get("search");
    let ids = &m.ids; let names = &m.names;
    let pool: Vec<i32> = s.get("pool").arr().iter().map(|n| ids[n.s()]).collect();
    let charms: Vec<i32> = s.get("equipped").arr().iter().map(|n| ids[n.s()]).collect();
    let charm_pool: Vec<i32> = s.get("charm_pool").arr().iter().map(|n| ids[n.s()]).collect();
    let groups: Vec<(String, Vec<usize>)> = s.get("groups").obj().iter().map(|(l, v)| (l.clone(), v.arr().iter().map(|n| m.stage_ix[n.s()]).collect())).collect();
    let cost: HashMap<usize, f64> = s.get("cost").obj().iter().map(|(k, v)| (m.stage_ix[k], v.f())).collect();
    let mp = s.get("modes").get(mode); let mp = if mp.is_null() { s.get("modes").get("fast") } else { mp };
    let exact = mode == "exact"; let mut rng = Rng::new(seed);
    let t0 = crate::now_ms(); let mut timing: Vec<(String, f64)> = vec![]; let f0 = rt.fights;
    let lap = |timing: &mut Vec<(String, f64)>, k: &str, t: f64| { let d = crate::now_ms() - t; if let Some(e) = timing.iter_mut().find(|e| e.0 == k) { e.1 += d; } else { timing.push((k.to_string(), d)); } };
    let seeds_mult = if exact { 1 } else { mp.get("seeds").i() as u32 };
    let gseed = |l: &str| (s.get("group_seeds").get(l).i().max(1) as u32) * seeds_mult;
    let n = pool.len();
    let allsets: Vec<Vec<i32>> = combinations(n, 4).iter().map(|c| c.iter().map(|&i| pool[i]).collect()).collect();
    let mut final_: Vec<Vec<(Vec<i32>, f64)>> = vec![];
    let mut t = crate::now_ms();
    if exact {
        let reqs: Vec<Req> = groups.iter().map(|(l, st)| req(l, allsets.clone(), &charms, st, gseed(l), 12)).collect();
        let res = batch(rt, &cost, &reqs);
        for (l, _) in &groups { final_.push(allsets.iter().cloned().zip(res[l].iter().copied()).collect()); }
        lap(&mut timing, "sets", t);
    } else {
        let msz = allsets.len().min(((mp.get("sample").f() * n as f64) as usize).max(n + 8));
        let mut sample = allsets.clone();
        for i in 0..msz { let j = i + rng.int(sample.len() - i); sample.swap(i, j); } sample.truncate(msz);
        let reqs: Vec<Req> = groups.iter().map(|(l, st)| req(l, sample.clone(), &charms, st, 1, mp.get("screen_turns").i())).collect();
        let res = batch(rt, &cost, &reqs);
        let feat = |set: &Vec<i32>| { let mut v = vec![0.0; n + 1]; v[0] = 1.0; for id in set { v[1 + pool.iter().position(|p| p == id).unwrap()] = 1.0; } v };
        let x: Vec<Vec<f64>> = sample.iter().map(feat).collect(); let xall: Vec<Vec<f64>> = allsets.iter().map(feat).collect();
        let mut tops: Vec<Vec<Vec<i32>>> = vec![];
        for (l, _) in &groups {
            let y: Vec<f64> = res[l].iter().map(|v| v.ln()).collect(); let w = solve_ridge(&x, &y, 1e-3);
            let mut pr: Vec<(f64, usize)> = xall.iter().enumerate().map(|(i, v)| (v.iter().zip(&w).map(|(a, b)| a * b).sum::<f64>(), i)).collect();
            pr.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap());
            tops.push(pr.iter().take(mp.get("keep").i() as usize).map(|p| allsets[p.1].clone()).collect());
        }
        lap(&mut timing, "screen", t); t = crate::now_ms();
        let reqs: Vec<Req> = groups.iter().enumerate().map(|(gi, (l, st))| req(l, tops[gi].clone(), &charms, st, gseed(l), 12)).collect();
        let res = batch(rt, &cost, &reqs);
        for (gi, (l, _)) in groups.iter().enumerate() { final_.push(tops[gi].iter().cloned().zip(res[l].iter().copied()).collect()); }
        lap(&mut timing, "finalists", t);
    }
    let ranked: Vec<Vec<(Vec<i32>, f64)>> = final_.iter().map(|f| { let mut r = f.clone(); r.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap()); r }).collect();
    // slot order
    t = crate::now_ms();
    let osd = if exact { 4 } else { mp.get("order_seeds").i() as u32 };
    let mut order: Vec<Vec<i32>> = ranked.iter().map(|r| r[0].0.clone()).collect(); let mut osc = vec![0.0f64; groups.len()];
    let argmax = |v: &[f64]| { let mut b = 0; for i in 0..v.len() { if v[i] > v[b] { b = i; } } b };
    if exact || mp.get("order").s() == "all" {
        let top = if exact { 1 } else { mp.get("order_top").i() as usize };
        let mut reqs = vec![]; let mut meta = vec![];
        for (gi, (l, st)) in groups.iter().enumerate() { for k in 0..top { reqs.push(req(&format!("{}#{}", l, k), permutations(&ranked[gi][k].0), &charms, st, osd, 12)); meta.push(gi); } }
        let res = batch(rt, &cost, &reqs); let mut set = vec![false; groups.len()];
        for (ri, r) in reqs.iter().enumerate() { let sc = &res[&r.key]; let b = argmax(sc); let gi = meta[ri];
            if !set[gi] || sc[b] > osc[gi] { order[gi] = r.orders[b].clone(); osc[gi] = sc[b]; set[gi] = true; } }
    } else {
        let mut seen: Vec<std::collections::HashSet<Vec<i32>>> = order.iter().map(|o| { let mut h = std::collections::HashSet::new(); h.insert(o.clone()); h }).collect();
        let reqs: Vec<Req> = groups.iter().enumerate().map(|(gi, (l, st))| req(l, vec![order[gi].clone()], &charms, st, osd, 12)).collect();
        let base = batch(rt, &cost, &reqs); for (gi, (l, _)) in groups.iter().enumerate() { osc[gi] = base[l][0]; }
        for _ in 0..2 {
            let mut reqs = vec![];
            for (gi, (l, st)) in groups.iter().enumerate() {
                let mut nb = vec![];
                for i in 0..4 { for j in i + 1..4 { let mut o = order[gi].clone(); o.swap(i, j); if !seen[gi].contains(&o) { seen[gi].insert(o.clone()); nb.push(o); } } }
                reqs.push(req(l, nb, &charms, st, osd, 12));
            }
            let res = batch(rt, &cost, &reqs);
            for (gi, r) in reqs.iter().enumerate() { let sc = &res[&r.key]; if sc.is_empty() { continue; } let b = argmax(sc); if sc[b] > osc[gi] * 1.01 { order[gi] = r.orders[b].clone(); osc[gi] = sc[b]; } }
        }
    }
    lap(&mut timing, "order", t);
    // charm swaps
    t = crate::now_ms();
    let cs = mp.get("charm_seeds").i() as u32;
    let mut cur: Vec<Vec<i32>> = groups.iter().map(|_| charms.clone()).collect();
    let reqs: Vec<Req> = groups.iter().enumerate().map(|(gi, (l, st))| req(l, vec![order[gi].clone()], &charms, st, cs, 12)).collect();
    let r0 = batch(rt, &cost, &reqs);
    let mut refv: Vec<f64> = groups.iter().map(|(l, _)| r0[l][0]).collect(); let base_sc = refv.clone();
    let mut swaps: Vec<Vec<(Vec<i32>, f64)>> = groups.iter().map(|_| vec![]).collect();
    let mut active: Vec<usize> = (0..groups.len()).collect();
    for rnd in 0..mp.get("rounds").i() {
        let mut reqs = vec![]; let mut alts: Vec<Vec<Vec<i32>>> = groups.iter().map(|_| vec![]).collect();
        let cscreen = mp.get("charm_screen").i() as usize;
        for &gi in &active {
            let (l, st) = &groups[gi];
            let stg: Vec<usize> = if cscreen > 0 { st[..cscreen].to_vec() } else { st.clone() };
            for i in 0..4 { for &c in &charm_pool { if !cur[gi].contains(&c) { let mut a = cur[gi].clone(); a[i] = c; alts[gi].push(a); } } }
            for a in &alts[gi] { reqs.push(req(&format!("{}#{:?}", l, a), vec![order[gi].clone()], a, &stg, cs, 12)); }
        }
        let res = batch(rt, &cost, &reqs);
        let mut short: Vec<Vec<Vec<i32>>> = groups.iter().map(|_| vec![]).collect(); let mut vreq = vec![];
        for &gi in &active {
            let (l, st) = &groups[gi];
            let mut a = alts[gi].clone();
            a.sort_by(|x, y| res[&format!("{}#{:?}", l, y)][0].partial_cmp(&res[&format!("{}#{:?}", l, x)][0]).unwrap());
            a.truncate(mp.get("verify").i() as usize);
            for x in &a { vreq.push(req(&format!("{}#{:?}", l, x), vec![order[gi].clone()], x, st, cs, 12)); }
            short[gi] = a;
        }
        let v = batch(rt, &cost, &vreq); let mut nxt = vec![];
        for &gi in &active {
            let l = &groups[gi].0;
            let mut tot: Vec<(Vec<i32>, f64)> = short[gi].iter().map(|a| (a.clone(), v[&format!("{}#{:?}", l, a)][0])).collect();
            tot.sort_by(|x, y| y.1.partial_cmp(&x.1).unwrap());
            if rnd == 0 { swaps[gi] = tot.iter().take(3).cloned().collect(); }
            if tot[0].1 > refv[gi] * 1.01 { cur[gi] = tot[0].0.clone(); refv[gi] = tot[0].1; nxt.push(gi); }
        }
        active = nxt; if active.is_empty() { break; }
    }
    lap(&mut timing, "charms", t);
    let nm = |v: &[i32]| v.iter().map(|i| names[i].clone()).collect::<Vec<_>>();
    let out = groups.iter().enumerate().map(|(gi, (l, _))| (l.clone(), GroupResult {
        best_set: nm(&ranked[gi][0].0), order: nm(&order[gi]), charms: nm(&cur[gi]), charm_gain: refv[gi] / base_sc[gi] - 1.0, score: refv[gi],
        swaps: swaps[gi].iter().map(|(a, v)| (nm(a), v / base_sc[gi] - 1.0)).collect(), set_table: final_[gi].clone() })).collect();
    Rec { groups: out, timing, fights: rt.fights - f0, total_ms: crate::now_ms() - t0 }
}

pub fn show(r: &Rec, mode: &str) {
    println!("mode {}: {:.3} s, {} fights   {}", mode, r.total_ms / 1000.0, r.fights, r.timing.iter().map(|(k, v)| format!("{} {:.3}s", k, v / 1000.0)).collect::<Vec<_>>().join("  "));
    for (l, g) in &r.groups {
        println!("== {}: set {} | order {}", l, g.best_set.join(" + "), g.order.join(" > "));
        println!("   charms {} ({:+.1}% vs equipped)  score {:.0}   swaps {}", g.charms.join(" / "), 100.0 * g.charm_gain, g.score,
            g.swaps.iter().map(|(a, v)| format!("{} {:+.1}%", a.join(","), 100.0 * v)).collect::<Vec<_>>().join(" ; "));
    }
}
