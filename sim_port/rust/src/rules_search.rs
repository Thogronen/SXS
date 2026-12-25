// Build recommender on the rules-as-data fight engine (rules_engine.rs): additive screen over sampled skill sets, finalists, slot order, charm swaps.
// Port of sim_port/rules/search_rules.mjs (JS reference, bit-identical results: rules/test_search.mjs). Native: fights run on several threads
// (one Model + Scratch per thread, jobs handed out through an atomic counter); WASM: single thread, same code, C ABI at the bottom.
//
// Request (JSON, every field optional, defaults from data.search of sxs_sim*.json):
//   { "mode": "quick|fast|thorough|exact", "seed": 1,
//     "pool": [skill names or ids], "charms": [4 equipped charm names/ids], "charm_pool": [names/ids],
//     "groups": { "label": [stage names] }  or  "scenario"  (packs / bosses / shielded: the 24-stage scenario data),
//     "group_seeds": { "label": n }, "cost": { "stage": relative cost }, "modes": { ... override of search.modes },
//     "objective": { "kind": "damage" | "survival", "death_penalty": 0.5 },
//     "top": n (how many top sets per group to return, default 5),
//     "rank": n (every skill), "ranks": { name: n }, "charm_rank": n, "charm_ranks": { name: n }   (TbSkillRankInfo.Rank; needs at_rank tables in the rules, rank_tabs.py) }
// Objective (per fight; the score of a build is the mean over seeds, combined over a group's stages by the geometric mean):
//   damage:   dealt                                      (total damage)
//   survival: dealt * (1 - death_penalty) if the player ends the fight with 0 HP, else dealt     (needs rules_surv.json; death_penalty in [0,1])
//   both: builds with equal damage (all that clear a stage) are ranked by fewer turns to kill (rules_engine::rank_score)
// The model is NOT verified against the real game: scores are model expected values, not measurements.
use crate::json::{self, Json};
use crate::rules_engine::{beats, rank_score, RankSpec, run_fight_pet, Model, Scratch};
use std::collections::{HashMap, HashSet};
use std::sync::atomic::{AtomicUsize, Ordering};

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Objective { Damage, Survival { death_penalty: f64 } }

impl Objective {
    pub fn parse(j: &Json) -> Objective {
        match j.get("kind").s() { "survival" => Objective::Survival { death_penalty: if j.has("death_penalty") { j.get("death_penalty").f() } else { 0.5 } }, _ => Objective::Damage }
    }
    /// r = (dealt, early, missed, hpLeft, deathTurn, taken) from the engine
    #[inline] fn score(&self, r: &(f64, f64, i32, f64, i32, f64), kill: f64, turns: f64) -> f64 {
        rank_score(match *self { Objective::Damage => r.0, Objective::Survival { death_penalty } => if r.3 <= 0.0 { r.0 * (1.0 - death_penalty) } else { r.0 } }, kill, turns)
    }
}

/// A Model with the scratch memory of its thread. A Model holds Rc (not Send) but every Rc of a model stays inside its own island, so moving the island
/// as a whole between threads is sound as long as exactly one thread uses it at a time (it is handed out as &mut).
pub struct Pair { m: Model, sc: Scratch }
unsafe impl Send for Pair {}
struct SendBox<T>(T);
unsafe impl<T> Send for SendBox<T> {}

#[derive(Clone, Copy, PartialEq, Eq, Hash)]
struct Key { o: [i32; 4], c: [i32; 4], st: usize, seed: u32, turns: i32 }

pub struct Runner { pub pairs: Vec<Pair>, memo: HashMap<Key, f64>, obj: Objective, pub fights: u64, pub hits: u64, sim: String, rules: String, ranks: Option<RankSpec> }

impl Runner {
    pub fn new(sim: &str, rules: &str, threads: usize, obj: Objective) -> Runner {
        let pairs = Runner::make_pairs(sim, rules, threads, None);
        let mut r = Runner { pairs, memo: HashMap::new(), obj: Objective::Damage, fights: 0, hits: 0, sim: sim.to_string(), rules: rules.to_string(), ranks: None }; r.set_objective(obj); r
    }
    fn make_pairs(sim: &str, rules: &str, threads: usize, sp: Option<&RankSpec>) -> Vec<Pair> {
        let t = threads.max(1);
        if t == 1 { vec![Pair { m: Model::build_ranked(sim, rules, sp), sc: Scratch::new() }] } else {
            std::thread::scope(|s| {
                let hs: Vec<_> = (0..t).map(|_| s.spawn(|| SendBox(Pair { m: Model::build_ranked(sim, rules, sp), sc: Scratch::new() }))).collect();
                hs.into_iter().map(|h| h.join().unwrap().0).collect()
            })
        }
    }
    /// rank inputs of a request: the models are rebuilt (and the memo cleared) only when they differ from the current ones
    pub fn set_ranks(&mut self, sp: Option<RankSpec>) {
        if sp == self.ranks { return; }
        self.pairs = Runner::make_pairs(&self.sim, &self.rules, self.pairs.len(), sp.as_ref()); self.ranks = sp; self.memo.clear();
    }
    /// the memo holds scores of one objective: it is cleared when the objective changes
    pub fn set_objective(&mut self, obj: Objective) {
        if let Objective::Survival { death_penalty } = obj { assert!(self.pairs[0].m.is_surv() && (0.0..=1.0).contains(&death_penalty), "objective survival needs the survival rules (rules_surv.json) and death_penalty in [0,1]"); }
        if obj != self.obj { self.memo.clear(); self.obj = obj; }
    }
    pub fn model(&self) -> &Model { &self.pairs[0].m }
    pub fn threads(&self) -> usize { self.pairs.len() }
    fn run(&mut self, jobs: &[Key]) -> Vec<f64> {
        let mut todo: Vec<usize> = vec![]; let mut seen: HashSet<Key> = HashSet::new();
        for (i, k) in jobs.iter().enumerate() { if self.memo.contains_key(k) || !seen.insert(*k) { self.hits += 1; } else { todo.push(i); } }
        let obj = self.obj;
        let one = |p: &mut Pair, k: &Key| { let r = run_fight_pet(&p.m, &mut p.sc, &k.o, &k.c, k.st, k.seed, k.turns, false); obj.score(&r, p.sc.kill, k.turns as f64) };
        let results: Vec<(usize, f64)> = if self.pairs.len() <= 1 || todo.len() < 8 {
            let p = &mut self.pairs[0]; todo.iter().map(|&i| (i, one(p, &jobs[i]))).collect()
        } else {
            let next = AtomicUsize::new(0); let todo_ref = &todo; let one = &one;
            let mut parts: Vec<Vec<(usize, f64)>> = vec![];
            std::thread::scope(|s| {
                let hs: Vec<_> = self.pairs.iter_mut().map(|p| { let next = &next; s.spawn(move || {
                    let mut out = vec![];
                    loop { let n = next.fetch_add(1, Ordering::Relaxed); if n >= todo_ref.len() { break; } let i = todo_ref[n]; out.push((i, one(p, &jobs[i]))); }
                    out }) }).collect();
                for h in hs { parts.push(h.join().unwrap()); }
            });
            parts.into_iter().flatten().collect()
        };
        self.fights += results.len() as u64;
        for (i, v) in results { self.memo.insert(jobs[i], v); }
        jobs.iter().map(|k| self.memo[k]).collect()
    }
}


// ln / exp as in fdlibm (what V8's Math.log / Math.exp are), so JS and Rust agree to the last bit on every target (the platform libm differs by 1 ulp now and then).
fn fd_log(mut x: f64) -> f64 {
    const LN2_HI: f64 = 6.93147180369123816490e-01; const LN2_LO: f64 = 1.90821492927058770002e-10; const TWO54: f64 = 1.80143985094819840000e+16;
    const LG1: f64 = 6.666666666666735130e-01; const LG2: f64 = 3.999999999940941908e-01; const LG3: f64 = 2.857142874366239149e-01; const LG4: f64 = 2.222219843214978396e-01;
    const LG5: f64 = 1.818357216161805012e-01; const LG6: f64 = 1.531383769920937332e-01; const LG7: f64 = 1.479819860511658591e-01;
    let b = x.to_bits(); let mut hx = (b >> 32) as i32; let lx = b as u32; let mut k: i32 = 0;
    if hx < 0x00100000 {
        if ((hx & 0x7fffffff) as u32 | lx) == 0 { return f64::NEG_INFINITY; }
        if hx < 0 { return f64::NAN; }
        k -= 54; x *= TWO54; hx = (x.to_bits() >> 32) as i32;
    }
    if hx >= 0x7ff00000 { return x + x; }
    k += (hx >> 20) - 1023; hx &= 0x000fffff;
    let mut i = (hx + 0x95f64) & 0x100000;
    x = f64::from_bits(((hx | (i ^ 0x3ff00000)) as u32 as u64) << 32 | (x.to_bits() & 0xffff_ffff));
    k += i >> 20; let f = x - 1.0;
    if (0x000fffff & (2 + hx)) < 3 {
        if f == 0.0 { if k == 0 { return 0.0; } let dk = k as f64; return dk * LN2_HI + dk * LN2_LO; }
        let r = f * f * (0.5 - 0.33333333333333333 * f);
        if k == 0 { return f - r; } let dk = k as f64; return dk * LN2_HI - ((r - dk * LN2_LO) - f);
    }
    let s = f / (2.0 + f); let dk = k as f64; let z = s * s; i = hx - 0x6147a; let w = z * z; let j = 0x6b851 - hx;
    let t1 = w * (LG2 + w * (LG4 + w * LG6)); let t2 = z * (LG1 + w * (LG3 + w * (LG5 + w * LG7))); i |= j; let r = t2 + t1;
    if i > 0 {
        let hfsq = 0.5 * f * f;
        if k == 0 { f - (hfsq - s * (hfsq + r)) } else { dk * LN2_HI - ((hfsq - (s * (hfsq + r) + dk * LN2_LO)) - f) }
    } else if k == 0 { f - s * (f - r) } else { dk * LN2_HI - ((s * (f - r) - dk * LN2_LO) - f) }
}
fn fd_exp(mut x: f64) -> f64 {
    const LN2_HI: f64 = 6.93147180369123816490e-01; const LN2_LO: f64 = 1.90821492927058770002e-10; const INVLN2: f64 = 1.44269504088896338700e+00;
    const P1: f64 = 1.66666666666666019037e-01; const P2: f64 = -2.77777777770155933842e-03; const P3: f64 = 6.61375632143793436117e-05; const P4: f64 = -1.65339022054652515390e-06; const P5: f64 = 4.13813679705723846039e-08;
    let high = (x.to_bits() >> 32) as u32; let hx = high & 0x7fffffff; let xsb = ((high >> 31) & 1) as usize;
    if hx >= 0x40862E42 {
        if hx >= 0x7ff00000 { return if x.is_nan() { x } else if xsb == 0 { x } else { 0.0 }; }
        if x > 7.09782712893383973096e+02 { return f64::INFINITY; } if x < -7.45133219101941108420e+02 { return 0.0; }
    }
    let (hi, lo, k): (f64, f64, i32);
    if hx > 0x3fd62e42 {
        if hx < 0x3FF0A2B2 { let (a, b) = if xsb == 0 { (LN2_HI, LN2_LO) } else { (-LN2_HI, -LN2_LO) }; hi = x - a; lo = b; k = 1 - xsb as i32 - xsb as i32; }
        else { k = (INVLN2 * x + if xsb == 0 { 0.5 } else { -0.5 }) as i32; let t = k as f64; hi = x - t * LN2_HI; lo = t * LN2_LO; }
        x = hi - lo;
    } else if hx < 0x3e300000 { return 1.0 + x; } else { k = 0; hi = 0.0; lo = 0.0; }
    let t = x * x; let c = x - t * (P1 + t * (P2 + t * (P3 + t * (P4 + t * P5))));
    if k == 0 { return 1.0 - ((x * c) / (c - 2.0) - x); }
    let y = 1.0 - ((lo - (x * c) / (2.0 - c)) - hi);
    if k >= -1021 { f64::from_bits(y.to_bits().wrapping_add(((k as i64) << 52) as u64)) }
    else { f64::from_bits(y.to_bits().wrapping_add((((k + 1000) as i64) << 52) as u64)) * 9.33263618503218878990e-302 }
}
fn gmean(xs: &[f64]) -> f64 { let mut s = 0.0; for x in xs { s += fd_log(x.max(1e-9)); } fd_exp(s / xs.len() as f64) }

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
fn arr4(v: &[i32]) -> [i32; 4] { [v[0], v[1], v[2], v[3]] }

struct Req { orders: Vec<Vec<i32>>, charms: Vec<i32>, stages: Vec<usize>, seeds: u32, turns: i32 }
fn req(orders: Vec<Vec<i32>>, charms: &[i32], stages: &[usize], seeds: u32, turns: i32) -> Req { Req { orders, charms: charms.to_vec(), stages: stages.to_vec(), seeds, turns } }

/// score per order of every request (mean over seeds per stage, geometric mean over stages)
fn batch(rt: &mut Runner, cost: &HashMap<usize, f64>, reqs: &[Req]) -> Vec<Vec<f64>> {
    let mut jobs: Vec<Key> = vec![]; let mut own = vec![];
    for (ri, r) in reqs.iter().enumerate() { for (oi, o) in r.orders.iter().enumerate() { for (si, &st) in r.stages.iter().enumerate() { for k in 0..r.seeds {
        jobs.push(Key { o: arr4(o), c: arr4(&r.charms), st, seed: 100 + k, turns: r.turns }); own.push((ri, oi, si)); } } } }
    let w = |j: &Key| cost.get(&j.st).copied().unwrap_or(20.0) * j.turns as f64;
    let mut idx: Vec<usize> = (0..jobs.len()).collect();
    idx.sort_by(|&a, &b| w(&jobs[b]).partial_cmp(&w(&jobs[a])).unwrap_or(std::cmp::Ordering::Equal));
    let sorted: Vec<Key> = idx.iter().map(|&i| jobs[i]).collect();
    let res = rt.run(&sorted);
    let mut acc: Vec<Vec<Vec<Vec<f64>>>> = reqs.iter().map(|r| r.orders.iter().map(|_| r.stages.iter().map(|_| vec![]).collect()).collect()).collect();
    for (n, &i) in idx.iter().enumerate() { let (ri, oi, si) = own[i]; acc[ri][oi][si].push(res[n]); }
    acc.iter().map(|per_req| per_req.iter().map(|per| {
        let means: Vec<f64> = per.iter().map(|v| { let mut s = v[0]; for x in &v[1..] { s += x; } s / v.len() as f64 }).collect();
        gmean(&means) }).collect()).collect()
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

struct ModeP { sample: f64, keep: usize, seeds: u32, screen_turns: i32, order_all: bool, order_seeds: u32, order_top: usize, charm_seeds: u32, charm_screen: usize, verify: usize, rounds: usize }
fn mode_p(j: &Json) -> ModeP {
    ModeP { sample: j.get("sample").f(), keep: j.get("keep").i() as usize, seeds: j.get("seeds").i() as u32, screen_turns: j.get("screen_turns").i(), order_all: j.get("order").s() == "all",
        order_seeds: j.get("order_seeds").i() as u32, order_top: j.get("order_top").i() as usize, charm_seeds: j.get("charm_seeds").i() as u32,
        charm_screen: j.get("charm_screen").i() as usize, verify: j.get("verify").i() as usize, rounds: j.get("rounds").i() as usize }
}

pub struct GroupResult { pub label: String, pub best_set: Vec<String>, pub top_sets: Vec<(Vec<String>, f64)>, pub order: Vec<String>, pub order_score: f64, pub charms: Vec<String>, pub charm_gain: f64, pub first_swaps: Vec<(Vec<String>, f64)>, pub score: f64 }
pub struct Rec { pub groups: Vec<GroupResult>, pub timing: Vec<(String, f64)>, pub fights: u64, pub hits: u64, pub mode: String, pub threads: usize }

/// scenario groups: the original pack / boss stages plus every "pack:" / "boss:" stage, and the "shield:" stages
pub fn scenario_groups(m: &Model) -> Vec<(String, Vec<String>)> {
    let s = m.data.get("search").get("groups");
    let all: Vec<&str> = m.data.get("stages").obj().iter().map(|(k, _)| k.as_str()).collect();
    let mut packs: Vec<String> = s.get("packs").arr().iter().map(|x| x.s().to_string()).collect(); let mut bosses: Vec<String> = s.get("bosses").arr().iter().map(|x| x.s().to_string()).collect();
    packs.extend(all.iter().filter(|n| n.starts_with("pack:")).map(|n| n.to_string())); bosses.extend(all.iter().filter(|n| n.starts_with("boss:")).map(|n| n.to_string()));
    let sh: Vec<String> = all.iter().filter(|n| n.starts_with("shield:")).map(|n| n.to_string()).collect();
    let mut g = vec![("packs".to_string(), packs), ("bosses".to_string(), bosses)]; if !sh.is_empty() { g.push(("shielded".to_string(), sh)); } g
}

pub fn recommend(rt: &mut Runner, rq: &Json) -> Rec {
    rt.set_ranks(RankSpec::parse(rq));
    rt.set_objective(Objective::parse(rq.get("objective")));
    let f0 = rt.fights; let h0 = rt.hits;
    let (names, ids, search, stage_ix);
    let (mut pool, mut charms, mut charm_pool, groups, cost, mp, mode, exact, seed, gseed);
    {
        let m = rt.model();
        search = m.data.get("search"); ids = &m.ids; names = m.names.clone(); stage_ix = &m.stage_ix;
        let to_id = |j: &Json| -> i32 { match j { Json::Num(n) => *n as i32, _ => *ids.get(j.s()).unwrap_or_else(|| panic!("unknown name {}", j.s())) } };
        let list = |k: &str| -> Vec<i32> { let v = if rq.has(k) { rq.get(k) } else { search.get(k) }; v.arr().iter().map(to_id).collect() };
        pool = list("pool"); charms = (if rq.has("charms") { rq.get("charms") } else { search.get("equipped") }).arr().iter().map(to_id).collect::<Vec<i32>>(); charm_pool = list("charm_pool");
        // only what the character can own (rules.char_rank)
        pool.retain(|i| !m.locked.contains(i)); charms.retain(|i| !m.locked.contains(i)); charm_pool.retain(|i| !m.locked.contains(i));
        assert!(pool.len() >= 4, "fewer than 4 Techniques the character can own at its rank");
        let gj: Vec<(String, Vec<String>)> = if rq.get("groups").s() == "scenario" { scenario_groups(m) } else {
            let g = if rq.has("groups") { rq.get("groups") } else { search.get("groups") };
            g.obj().iter().map(|(l, v)| (l.clone(), v.arr().iter().map(|n| n.s().to_string()).collect())).collect() };
        groups = gj.into_iter().map(|(l, v)| (l, v.iter().map(|n| *stage_ix.get(n).unwrap_or_else(|| panic!("unknown stage {}", n))).collect::<Vec<usize>>())).collect::<Vec<(String, Vec<usize>)>>();
        let cj = if rq.has("cost") { rq.get("cost") } else { search.get("cost") };
        cost = cj.obj().iter().filter_map(|(k, v)| stage_ix.get(k).map(|&i| (i, v.f()))).collect::<HashMap<usize, f64>>();
        mode = if rq.has("mode") { rq.get("mode").s().to_string() } else { "fast".to_string() };
        let modes = if rq.has("modes") { rq.get("modes") } else { search.get("modes") };
        let mj = modes.get(&mode); mp = mode_p(if mj.is_null() { modes.get("fast") } else { mj });
        exact = mode == "exact"; seed = if rq.has("seed") { rq.get("seed").i() as u32 } else { 1 };
        gseed = (if rq.has("group_seeds") { rq.get("group_seeds") } else { search.get("group_seeds") }).obj().iter().map(|(k, v)| (k.clone(), v.i())).collect::<HashMap<String, i32>>();
    }
    let mut rng = crate::rules_engine::Rng::new(seed);
    let t0 = crate::now_ms(); let mut timing: Vec<(String, f64)> = vec![];
    let lap = |timing: &mut Vec<(String, f64)>, k: &str, t: f64| { let d = crate::now_ms() - t; if let Some(e) = timing.iter_mut().find(|e| e.0 == k) { e.1 += d; } else { timing.push((k.to_string(), d)); } };
    let gs = |l: &str| -> u32 { let g = gseed.get(l).copied().unwrap_or(0); (if g > 0 { g as u32 } else { 1 }) * if exact { 1 } else { mp.seeds } };
    let n = pool.len();
    let allsets: Vec<Vec<i32>> = combinations(n, 4).iter().map(|c| c.iter().map(|&i| pool[i]).collect()).collect();
    let mut final_: Vec<Vec<(Vec<i32>, f64)>> = vec![];
    let mut t = crate::now_ms();
    if exact {
        let reqs: Vec<Req> = groups.iter().map(|(l, st)| req(allsets.clone(), &charms, st, gs(l), 12)).collect();
        let res = batch(rt, &cost, &reqs);
        for gi in 0..groups.len() { final_.push(allsets.iter().cloned().zip(res[gi].iter().copied()).collect()); }
        lap(&mut timing, "sets", t);
    } else {
        let msz = allsets.len().min(((mp.sample * n as f64) as usize).max(n + 8));
        let mut sample = allsets.clone();
        for i in 0..msz { let j = i + rng.int(sample.len() - i); sample.swap(i, j); } sample.truncate(msz);
        let reqs: Vec<Req> = groups.iter().map(|(_, st)| req(sample.clone(), &charms, st, 1, mp.screen_turns)).collect();
        let res = batch(rt, &cost, &reqs);
        let feat = |set: &Vec<i32>| { let mut v = vec![0.0; n + 1]; v[0] = 1.0; for id in set { v[1 + pool.iter().position(|p| p == id).unwrap()] = 1.0; } v };
        let x: Vec<Vec<f64>> = sample.iter().map(feat).collect(); let xall: Vec<Vec<f64>> = allsets.iter().map(feat).collect();
        let mut tops: Vec<Vec<Vec<i32>>> = vec![];
        for gi in 0..groups.len() {
            let y: Vec<f64> = res[gi].iter().map(|v| fd_log(v.max(1e-9))).collect(); let w = solve_ridge(&x, &y, 1e-3);
            let mut pr: Vec<(f64, usize)> = xall.iter().enumerate().map(|(i, v)| { let mut s = 0.0; for (a, b) in v.iter().zip(&w) { s += a * b; } (s, i) }).collect();
            pr.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap_or(std::cmp::Ordering::Equal));
            tops.push(pr.iter().take(mp.keep).map(|p| allsets[p.1].clone()).collect());
        }
        lap(&mut timing, "screen", t); t = crate::now_ms();
        let reqs: Vec<Req> = groups.iter().enumerate().map(|(gi, (l, st))| req(tops[gi].clone(), &charms, st, gs(l), 12)).collect();
        let res = batch(rt, &cost, &reqs);
        for gi in 0..groups.len() { final_.push(tops[gi].iter().cloned().zip(res[gi].iter().copied()).collect()); }
        lap(&mut timing, "finalists", t);
    }
    let ranked: Vec<Vec<(Vec<i32>, f64)>> = final_.iter().map(|f| { let mut r = f.clone(); r.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal)); r }).collect();
    t = crate::now_ms();       // slot order
    let osd = if exact { 4 } else { mp.order_seeds };
    let mut order: Vec<Vec<i32>> = ranked.iter().map(|r| r[0].0.clone()).collect(); let mut osc = vec![0.0f64; groups.len()];
    let argmax = |v: &[f64]| { let mut b = 0; for i in 0..v.len() { if v[i] > v[b] { b = i; } } b };
    if exact || mp.order_all {
        let top = if exact { 1 } else { mp.order_top };
        let mut reqs = vec![]; let mut meta = vec![];
        for (gi, (_, st)) in groups.iter().enumerate() { for k in 0..top { reqs.push(req(permutations(&ranked[gi][k].0), &charms, st, osd, 12)); meta.push(gi); } }
        let res = batch(rt, &cost, &reqs); let mut set = vec![false; groups.len()];
        for (ri, r) in reqs.iter().enumerate() { let sc = &res[ri]; let b = argmax(sc); let gi = meta[ri];
            if !set[gi] || sc[b] > osc[gi] { order[gi] = r.orders[b].clone(); osc[gi] = sc[b]; set[gi] = true; } }
    } else {
        let mut seen: Vec<HashSet<Vec<i32>>> = order.iter().map(|o| { let mut h = HashSet::new(); h.insert(o.clone()); h }).collect();
        let reqs: Vec<Req> = groups.iter().enumerate().map(|(gi, (_, st))| req(vec![order[gi].clone()], &charms, st, osd, 12)).collect();
        let base = batch(rt, &cost, &reqs); for gi in 0..groups.len() { osc[gi] = base[gi][0]; }
        for _ in 0..2 {
            let mut reqs = vec![];
            for (gi, (_, st)) in groups.iter().enumerate() {
                let mut nb = vec![];
                for i in 0..4 { for j in i + 1..4 { let mut o = order[gi].clone(); o.swap(i, j); if !seen[gi].contains(&o) { seen[gi].insert(o.clone()); nb.push(o); } } }
                reqs.push(req(nb, &charms, st, osd, 12));
            }
            let res = batch(rt, &cost, &reqs);
            for (gi, r) in reqs.iter().enumerate() { let sc = &res[gi]; if sc.is_empty() { continue; } let b = argmax(sc); if beats(sc[b], osc[gi], 0.01) { order[gi] = r.orders[b].clone(); osc[gi] = sc[b]; } }
        }
    }
    lap(&mut timing, "order", t); t = crate::now_ms();       // charm swaps
    let cs = mp.charm_seeds;
    let mut cur: Vec<Vec<i32>> = groups.iter().map(|_| charms.clone()).collect();
    let reqs: Vec<Req> = groups.iter().enumerate().map(|(gi, (_, st))| req(vec![order[gi].clone()], &charms, st, cs, 12)).collect();
    let r0 = batch(rt, &cost, &reqs);
    let mut refv: Vec<f64> = (0..groups.len()).map(|gi| r0[gi][0]).collect(); let base_sc = refv.clone();
    let mut swaps: Vec<Vec<(Vec<i32>, f64)>> = groups.iter().map(|_| vec![]).collect();
    let mut active: Vec<usize> = (0..groups.len()).collect();
    for rnd in 0..mp.rounds {
        let mut reqs = vec![]; let mut at = vec![]; let mut alts: Vec<Vec<Vec<i32>>> = groups.iter().map(|_| vec![]).collect();
        for &gi in &active {
            let st = &groups[gi].1;
            let stg: Vec<usize> = if mp.charm_screen > 0 { st[..mp.charm_screen.min(st.len())].to_vec() } else { st.clone() };
            for i in 0..4 { for &c in &charm_pool { if !cur[gi].contains(&c) { let mut a = cur[gi].clone(); a[i] = c; alts[gi].push(a); } } }
            for a in &alts[gi] { reqs.push(req(vec![order[gi].clone()], a, &stg, cs, 12)); at.push((gi, a.clone())); }
        }
        let res = batch(rt, &cost, &reqs);
        let mut score_of: HashMap<(usize, Vec<i32>), f64> = HashMap::new();
        for (ri, (gi, a)) in at.iter().enumerate() { score_of.insert((*gi, a.clone()), res[ri][0]); }
        let mut short: Vec<Vec<Vec<i32>>> = groups.iter().map(|_| vec![]).collect(); let mut vreq = vec![]; let mut vat = vec![];
        for &gi in &active {
            let st = &groups[gi].1;
            let mut a = alts[gi].clone();
            a.sort_by(|x, y| score_of[&(gi, y.clone())].partial_cmp(&score_of[&(gi, x.clone())]).unwrap_or(std::cmp::Ordering::Equal));
            a.truncate(mp.verify);
            for x in &a { vreq.push(req(vec![order[gi].clone()], x, st, cs, 12)); vat.push((gi, x.clone())); }
            short[gi] = a;
        }
        let v = batch(rt, &cost, &vreq);
        let mut vs: HashMap<(usize, Vec<i32>), f64> = HashMap::new();
        for (ri, (gi, a)) in vat.iter().enumerate() { vs.insert((*gi, a.clone()), v[ri][0]); }
        let mut nxt = vec![];
        for &gi in &active {
            let mut tot: Vec<(Vec<i32>, f64)> = short[gi].iter().map(|a| (a.clone(), vs[&(gi, a.clone())])).collect();
            tot.sort_by(|x, y| y.1.partial_cmp(&x.1).unwrap_or(std::cmp::Ordering::Equal));
            if rnd == 0 { swaps[gi] = tot.iter().take(3).cloned().collect(); }
            if beats(tot[0].1, refv[gi], 0.01) { cur[gi] = tot[0].0.clone(); refv[gi] = tot[0].1; nxt.push(gi); }
        }
        active = nxt; if active.is_empty() { break; }
    }
    lap(&mut timing, "charms", t);
    let nm = |v: &[i32]| v.iter().map(|i| names[i].clone()).collect::<Vec<_>>();
    let out = groups.iter().enumerate().map(|(gi, (l, _))| GroupResult { label: l.clone(), best_set: nm(&ranked[gi][0].0),
        top_sets: ranked[gi].iter().take(if rq.has("top") { rq.get("top").i().max(1) as usize } else { 5 }).map(|(s, v)| (nm(s), *v)).collect(), order: nm(&order[gi]), order_score: osc[gi], charms: nm(&cur[gi]),
        charm_gain: refv[gi] / base_sc[gi] - 1.0, first_swaps: swaps[gi].iter().map(|(a, v)| (nm(a), v / base_sc[gi] - 1.0)).collect(), score: refv[gi] }).collect();
    timing.push(("total".to_string(), crate::now_ms() - t0));
    Rec { groups: out, timing, fights: rt.fights - f0, hits: rt.hits - h0, mode, threads: rt.threads() }
}

fn jstr(s: &str) -> String { format!("\"{}\"", s.replace('\\', "\\\\").replace('"', "\\\"")) }
fn jnum(x: f64) -> String { if x.is_finite() { format!("{:?}", x) } else { "null".to_string() } }
fn jlist(v: &[String]) -> String { format!("[{}]", v.iter().map(|s| jstr(s)).collect::<Vec<_>>().join(",")) }

impl Rec {
    pub fn to_json(&self) -> String {
        let gs: Vec<String> = self.groups.iter().map(|g| format!("{}:{{\"best_set\":{},\"top_sets\":[{}],\"order\":{},\"order_score\":{},\"charms\":{},\"charm_gain\":{},\"first_swaps\":[{}],\"score\":{}}}",
            jstr(&g.label), jlist(&g.best_set), g.top_sets.iter().map(|(s, v)| format!("[{},{}]", jlist(s), jnum(*v))).collect::<Vec<_>>().join(","), jlist(&g.order), jnum(g.order_score), jlist(&g.charms),
            jnum(g.charm_gain), g.first_swaps.iter().map(|(s, v)| format!("[{},{}]", jlist(s), jnum(*v))).collect::<Vec<_>>().join(","), jnum(g.score))).collect();
        let tm: Vec<String> = self.timing.iter().map(|(k, v)| format!("{}:{}", jstr(k), jnum(*v))).collect();
        format!("{{\"mode\":{},\"threads\":{},\"fights\":{},\"memo_hits\":{},\"timing_ms\":{{{}}},\"groups\":{{{}}}}}", jstr(&self.mode), self.threads, self.fights, self.hits, tm.join(","), gs.join(","))
    }
}

/// One call with JSON in, JSON out (used by the bin and the WASM export)
pub fn recommend_json(rt: &mut Runner, req_text: &str) -> String { recommend(rt, &json::parse(req_text)).to_json() }

/// Raw throughput: n distinct fights (rotating over stages, skill sets and seeds) on all threads, no memo. Returns (fights, seconds)
pub fn bench(rt: &mut Runner, n: usize) -> (u64, f64) {
    let (ids, stages): (Vec<i32>, usize) = { let m = rt.model(); (m.data.get("search").get("pool").arr().iter().map(|x| m.ids[x.s()]).collect(), m.stages.len()) };
    let m = rt.model(); let eq: Vec<i32> = m.data.get("search").get("equipped").arr().iter().map(|x| m.ids[x.s()]).collect();
    let sets = combinations(ids.len(), 4);
    let jobs: Vec<Key> = (0..n).map(|i| { let s = &sets[(i * 7919) % sets.len()]; Key { o: [ids[s[0]], ids[s[1]], ids[s[2]], ids[s[3]]], c: arr4(&eq), st: i % stages, seed: 1000 + i as u32, turns: 12 } }).collect();
    let t = crate::now_ms(); let f0 = rt.fights; rt.run(&jobs); (rt.fights - f0, (crate::now_ms() - t) / 1000.0)
}

// ---------------------------------------------------------------- WASM C ABI (own model: sxs_search_init), single thread
//   sxs_search_init(sim,len, rules,len) -> 0      sxs_search_run(req,len) -> result length; sxs_search_result() -> pointer to the UTF-8 JSON result
//   buffers come from sxr_alloc / sxr_free (rules_engine.rs)
pub mod wasm_search {
    use super::*;
    static mut RT: Option<Runner> = None;
    static mut OUT: String = String::new();
    #[allow(static_mut_refs)]
    #[no_mangle] pub extern "C" fn sxs_search_init(sim: *const u8, sim_len: usize, rules: *const u8, rules_len: usize) -> i32 {
        let a = unsafe { std::str::from_utf8_unchecked(std::slice::from_raw_parts(sim, sim_len)) };
        let b = unsafe { std::str::from_utf8_unchecked(std::slice::from_raw_parts(rules, rules_len)) };
        unsafe { RT = Some(Runner::new(a, b, 1, Objective::Damage)); } 0
    }
    #[allow(static_mut_refs)]
    #[no_mangle] pub extern "C" fn sxs_search_run(req: *const u8, req_len: usize) -> usize {
        let text = unsafe { std::str::from_utf8_unchecked(std::slice::from_raw_parts(req, req_len)) };
        let rt = unsafe { RT.as_mut().unwrap() };
        let s = recommend_json(rt, text); let n = s.len(); unsafe { OUT = s; } n
    }
    #[allow(static_mut_refs)]
    #[no_mangle] pub extern "C" fn sxs_search_result() -> *const u8 { unsafe { OUT.as_ptr() } }
}
