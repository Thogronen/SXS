// Build recommender on the rules-as-data fight engine (JS reference for rust/src/rules_search.rs; results are bit-identical, see test_search.mjs).
// Same algorithm as js/search.mjs (additive screen over sampled sets, finalists, slot order, charm swaps) with three changes:
//  * synchronous, runs engine_rules.mjs (rules-driven engine); the survival variant (rules_surv.json) is supported;
//  * the stage groups (a scenario group = a list of stage names) are a parameter, so one run can rank packs, bosses and shielded targets separately;
//  * the objective is a parameter (see score()).
// Model output is NOT verified against the real game: scores are expected values of the model, not measurements.
import { runFight, Rng, buildModel, rankedRules, rankSpec, rankScore, beats } from "./engine_rules.mjs";

// Objective. Per fight, from the engine result [dealt, early, missed, hpLeft, deathTurn, taken]:
//   damage:    score = dealt                                   (total damage over the fight, as before)
//   survival:  score = dealt * (1 - death_penalty) if the player ended the fight with 0 HP, else dealt     (needs rules_surv.json; death_penalty in [0,1], default 0.5)
// A fight's score is averaged over its seeds, then the groups' stages are combined with the geometric mean (as in search.mjs).
// A dead player stops casting, so `dealt` already contains the lost damage; the penalty is on top of it and says "dying is bad even if the
// damage before death was high". death_penalty = 0 -> same ranking as damage on the survival rules; 1 -> a fight that ends dead scores 0.
export function makeScore(M, obj = { kind: "damage" }) {
  if (obj.kind === "survival") {
    if (!M.surv) throw new Error("objective survival needs the survival rules (rules_surv.json)");
    const f = 1 - (obj.death_penalty ?? 0.5);
    return (r, turns) => rankScore(r[3] <= 0 ? r[0] * f : r[0], r.kill, turns);
  }
  if (obj.kind !== "damage") throw new Error("unknown objective " + obj.kind);
  return (r, turns) => rankScore(r[0], r.kill, turns);
}

export class Runner {            // runs fights in this thread, memoises identical jobs
  constructor(M, score) { this.M = M; this.score = score; this.memo = new Map(); this.fights = 0; this.hits = 0; this.rounds = 0; }     // rounds: every fight lasts that many fight-wide rounds, whatever the job's turns say (engine_rules.mjs runFight opts.rounds)
  run(jobs) {
    return jobs.map(j => {
      const key = j.o.join(",") + "|" + j.c.join(",") + "|" + j.st + "|" + j.seed + "|" + j.turns;
      let v = this.memo.get(key);
      if (v === undefined) { v = this.score(runFight(this.M, j.o, j.c, j.st, j.seed, j.turns, this.rounds ? { rounds: this.rounds } : {}), j.turns); this.memo.set(key, v); this.fights++; } else this.hits++;
      return v;
    });
  }
}

const gmean = xs => Math.exp(xs.reduce((a, x) => a + Math.log(Math.max(x, 1e-9)), 0) / xs.length);
function* combinations(arr, k) {
  const n = arr.length, idx = Array.from({ length: k }, (_, i) => i);
  while (true) {
    yield idx.map(i => arr[i]);
    let i = k - 1; while (i >= 0 && idx[i] === n - k + i) i--;
    if (i < 0) return;
    idx[i]++; for (let j = i + 1; j < k; j++) idx[j] = idx[j - 1] + 1;
  }
}
function permutations(a) { if (a.length <= 1) return [a.slice()]; const r = []; a.forEach((x, i) => { for (const p of permutations([...a.slice(0, i), ...a.slice(i + 1)])) r.push([x, ...p]); }); return r; }

function* batch(rt, cost, requests) {   // requests: [{key, orders, charms, stages, seeds, turns}] -> Map key -> score per order
  const jobs = [], own = [];
  requests.forEach((r, ri) => r.orders.forEach((o, oi) => r.stages.forEach((st, si) => { for (let k = 0; k < r.seeds; k++) { jobs.push({ o, c: r.charms, st, seed: 100 + k, turns: r.turns }); own.push([ri, oi, si]); } })));
  const idx = jobs.map((_, i) => i).sort((a, b) => (cost[jobs[b].st] || 20) * jobs[b].turns - (cost[jobs[a].st] || 20) * jobs[a].turns);
  const res = yield idx.map(i => jobs[i]);      // the driver runs the jobs (sync Runner, or the worker pool) and sends the scores back in the same order
  const acc = requests.map(r => r.orders.map(() => r.stages.map(() => [])));
  idx.forEach((i, n) => { const [ri, oi, si] = own[i]; acc[ri][oi][si].push(res[n]); });
  const out = new Map();
  requests.forEach((r, ri) => out.set(r.key, acc[ri].map(per => gmean(per.map(v => v.reduce((a, b) => a + b) / v.length)))));
  return out;
}

function solveRidge(X, y, lam) {
  const n = X[0].length, A = Array.from({ length: n }, () => new Float64Array(n + 1));
  for (let i = 0; i < X.length; i++) for (let a = 0; a < n; a++) { if (!X[i][a]) continue; A[a][n] += X[i][a] * y[i]; for (let b = 0; b < n; b++) A[a][b] += X[i][a] * X[i][b]; }
  for (let a = 0; a < n; a++) A[a][a] += lam;
  for (let c = 0; c < n; c++) {
    let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
    [A[c], A[p]] = [A[p], A[c]];
    for (let r = 0; r < n; r++) if (r !== c) { const f = A[r][c] / A[c][c]; if (f) for (let k = c; k <= n; k++) A[r][k] -= f * A[c][k]; }
  }
  return Array.from({ length: n }, (_, i) => A[i][n] / A[i][i]);
}

// "scenario": packs = the original pack stages + every "pack:" stage, bosses likewise, shielded = every "shield:" stage
export function scenarioGroups(M) {
  const S = M.data.search, all = Object.keys(M.data.stages), g = { packs: [...S.groups.packs], bosses: [...S.groups.bosses] };
  g.packs.push(...all.filter(s => s.startsWith("pack:"))); g.bosses.push(...all.filter(s => s.startsWith("boss:")));
  const sh = all.filter(s => s.startsWith("shield:")); if (sh.length) g.shielded = sh;
  return g;
}

// req: { mode: quick|fast|thorough|exact, seed, pool[names], charms[names equipped], charm_pool[names], groups: {label:[stage names]} | "scenario",
//        rank, ranks {name:rank}, charm_rank, charm_ranks {name:rank} (see engine_rules.mjs rankedRules; default = the ranks in the rules file),
//        objective: {kind:"damage"|"survival", death_penalty}, group_seeds: {label: n}, cost: {stage: relative cost} }  (all optional: data.search defaults)
export function recommend(M, req = {}) {
  if (rankSpec(req)) M = buildModel(M.data, rankedRules(M.rules, M.data.search.ids, req));       // ranks are inputs: the model is rebuilt on the overlaid rows
  const rt = new Runner(M, makeScore(M, req.objective)), g = recommendGen(M, req, rt); rt.rounds = req.rounds || 0;
  let r = g.next(); while (!r.done) r = g.next(rt.run(r.value));
  return r.value;
}
// The same search as a generator: it yields job lists ({o,c,st,seed,turns}) and gets their scores back (same order), returns the result.
// search_pool.mjs drives it with a pool of WASM workers; recommend() above drives it with the synchronous Runner. rt only needs .fights here.
export function* recommendGen(M, req, rt) {
  const S = M.data.search, ids = S.ids, names = Object.fromEntries(Object.entries(ids).map(([k, v]) => [v, k]));
  const toId = x => typeof x === "number" ? x : ids[x];
  const mode = req.mode || "fast", seed = req.seed ?? 1;
  // only what the character can own: rows of a class above its rank are left out (rules.char_rank, extract_rules.py)
  const owns = id => !(((M.rules.skills[id] || M.rules.charms[id] || {}).class_rank || 0) > (M.rules.char_rank || 99));
  const poolIds = (req.pool || S.pool).map(toId).filter(owns), charms = (req.charms || S.equipped).map(toId).filter(owns), charmPool = (req.charm_pool || S.charm_pool).map(toId).filter(owns);
  if (poolIds.length < 4) throw new Error("fewer than 4 Techniques the character can own at rank " + M.rules.char_rank);
  const groups = req.groups === "scenario" ? scenarioGroups(M) : (req.groups || S.groups);
  const P = (req.modes || S.modes)[mode] || S.modes.fast, exact = mode === "exact", rng = new Rng(seed);
  const cost = req.cost || S.cost, gseed = req.group_seeds || S.group_seeds, n = poolIds.length;
  const T = {}, t0 = performance.now(), lap = (k, t) => { T[k] = (T[k] || 0) + performance.now() - t; };
  const labs = Object.keys(groups);
  const gs = Object.fromEntries(labs.map(l => [l, (gseed[l] || 1) * (exact ? 1 : P.seeds)]));
  const allsets = [...combinations(poolIds, 4)];
  let final = {}, t = performance.now();
  if (exact) {
    const res = yield* batch(rt, cost, labs.map(l => ({ key: l, orders: allsets, charms, stages: groups[l], seeds: gs[l], turns: 12 })));
    for (const l of labs) final[l] = new Map(allsets.map((s, i) => [s.join(","), { s, v: res.get(l)[i] }]));
    lap("sets", t);
  } else {
    const m = Math.min(allsets.length, Math.max(Math.floor(P.sample * n), n + 8));
    const sample = [...allsets]; for (let i = 0; i < m; i++) { const j = i + rng.int(sample.length - i); [sample[i], sample[j]] = [sample[j], sample[i]]; } sample.length = m;
    let res = yield* batch(rt, cost, labs.map(l => ({ key: l, orders: sample, charms, stages: groups[l], seeds: 1, turns: P.screen_turns })));
    const ix = new Map(poolIds.map((id, i) => [id, i]));
    const feat = s => { const v = new Float64Array(n + 1); v[0] = 1; for (const i of s) v[1 + ix.get(i)] = 1; return v; };
    const X = sample.map(feat), Xall = allsets.map(feat), tops = {};
    for (const l of labs) {
      const y = res.get(l).map(v => Math.log(Math.max(v, 1e-9))), w = solveRidge(X, y, 1e-3);
      const pr = Xall.map(v => v.reduce((a, x, i) => a + x * w[i], 0));
      tops[l] = allsets.map((s, i) => [pr[i], s]).sort((a, b) => b[0] - a[0]).slice(0, P.keep).map(x => x[1]);
    }
    lap("screen", t); t = performance.now();
    res = yield* batch(rt, cost, labs.map(l => ({ key: l, orders: tops[l], charms, stages: groups[l], seeds: gs[l], turns: 12 })));
    for (const l of labs) final[l] = new Map(tops[l].map((s, i) => [s.join(","), { s, v: res.get(l)[i] }]));
    lap("finalists", t);
  }
  const ranked = Object.fromEntries(labs.map(l => [l, [...final[l].values()].sort((a, b) => b.v - a.v)]));
  t = performance.now();       // slot order
  const osd = exact ? 4 : P.order_seeds, order = {}, osc = {};
  if (exact || P.order === "all") {
    const reqs = []; for (const l of labs) for (let k = 0; k < (exact ? 1 : P.order_top); k++) reqs.push({ key: l + "#" + k, lab: l, orders: permutations(ranked[l][k].s), charms, stages: groups[l], seeds: osd, turns: 12 });
    const res = yield* batch(rt, cost, reqs);
    for (const r of reqs) { const sc = res.get(r.key); let b = 0; sc.forEach((v, i) => { if (v > sc[b]) b = i; }); if (!(r.lab in order) || sc[b] > osc[r.lab]) { order[r.lab] = r.orders[b]; osc[r.lab] = sc[b]; } }
  } else {
    const cur = Object.fromEntries(labs.map(l => [l, ranked[l][0].s]));
    const base = yield* batch(rt, cost, labs.map(l => ({ key: l, orders: [cur[l]], charms, stages: groups[l], seeds: osd, turns: 12 })));
    for (const l of labs) osc[l] = base.get(l)[0];
    const seen = Object.fromEntries(labs.map(l => [l, new Set([cur[l].join(",")])]));
    for (let rnd = 0; rnd < 2; rnd++) {
      const reqs = labs.map(l => {
        const nb = [];
        for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++) { const o = cur[l].slice(); [o[i], o[j]] = [o[j], o[i]]; if (!seen[l].has(o.join(","))) { nb.push(o); seen[l].add(o.join(",")); } }
        return { key: l, orders: nb, charms, stages: groups[l], seeds: osd, turns: 12 };
      });
      const res = yield* batch(rt, cost, reqs);
      for (const r of reqs) { const sc = res.get(r.key); if (!sc.length) continue; let b = 0; sc.forEach((v, i) => { if (v > sc[b]) b = i; }); if (beats(sc[b], osc[r.key], 0.01)) { cur[r.key] = r.orders[b]; osc[r.key] = sc[b]; } }
    }
    for (const l of labs) order[l] = cur[l];
  }
  lap("order", t); t = performance.now();       // charm swaps
  const cs = P.charm_seeds, cur = Object.fromEntries(labs.map(l => [l, charms.slice()]));
  const ref0 = yield* batch(rt, cost, labs.map(l => ({ key: l, orders: [order[l]], charms, stages: groups[l], seeds: cs, turns: 12 })));
  const ref = Object.fromEntries(labs.map(l => [l, ref0.get(l)[0]])), baseSc = { ...ref }, swaps = {};
  let active = new Set(labs);
  for (let rnd = 0; rnd < P.rounds; rnd++) {
    const reqs = [], alts = {};
    for (const l of active) {
      const stg = P.charm_screen ? groups[l].slice(0, P.charm_screen) : groups[l];
      alts[l] = []; for (let i = 0; i < 4; i++) for (const c of charmPool) if (!cur[l].includes(c)) alts[l].push(cur[l].map((x, j) => j === i ? c : x));
      for (const a of alts[l]) reqs.push({ key: l + "#" + a.join(","), orders: [order[l]], charms: a, stages: stg, seeds: cs, turns: 12 });
    }
    const res = yield* batch(rt, cost, reqs);
    const short = {}, vreq = [];
    for (const l of active) { short[l] = alts[l].slice().sort((a, b) => res.get(l + "#" + b.join(","))[0] - res.get(l + "#" + a.join(","))[0]).slice(0, P.verify);
      for (const a of short[l]) vreq.push({ key: l + "#" + a.join(","), orders: [order[l]], charms: a, stages: groups[l], seeds: cs, turns: 12 }); }
    const v = yield* batch(rt, cost, vreq), nxt = new Set();
    for (const l of active) {
      const tot = short[l].map(a => [a, v.get(l + "#" + a.join(","))[0]]).sort((x, y) => y[1] - x[1]);
      if (rnd === 0) swaps[l] = tot.slice(0, 3);
      if (beats(tot[0][1], ref[l], 0.01)) { cur[l] = tot[0][0].slice(); ref[l] = tot[0][1]; nxt.add(l); }
    }
    active = nxt; if (!active.size) break;
  }
  lap("charms", t);
  const out = {};
  for (const l of labs) out[l] = { best_set: ranked[l][0].s.map(i => names[i]), top_sets: ranked[l].slice(0, Math.max(1, req.top ?? 5)).map(r => [r.s.map(i => names[i]), r.v]),
    order: order[l].map(i => names[i]), order_score: osc[l], charms: cur[l].map(i => names[i]), charm_gain: ref[l] / baseSc[l] - 1,
    first_swaps: (swaps[l] || []).map(([a, v]) => [a.map(i => names[i]), v / baseSc[l] - 1]), score: ref[l] };
  T.total = performance.now() - t0;
  return { groups: out, timing: T, fights: rt.fights, mode, objective: req.objective || { kind: "damage" } };
}
