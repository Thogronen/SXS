// Build search (port of sim_fast/search.py): additive screen over sampled sets, finalists, slot order, charm swaps.
// The runner executes fight jobs: rt.run(jobs) -> Promise<number[]> (damage per job). It is where parallelism plugs in
// (single thread here, worker_threads in Node, Web Workers in a browser) and where results are memoised.
import { runFight, Rng } from "./engine.mjs";

export class LocalRunner {                     // runs fights in this thread, memoises identical jobs
  constructor(M) { this.M = M; this.memo = new Map(); this.fights = 0; this.hits = 0; }
  async run(jobs) {
    const out = new Array(jobs.length);
    for (let i = 0; i < jobs.length; i++) {
      const j = jobs[i], key = j.o.join(",") + "|" + j.c.join(",") + "|" + j.st + "|" + j.seed + "|" + j.turns;
      let v = this.memo.get(key);
      if (v === undefined) { v = runFight(this.M, j.o, j.c, j.st, j.seed, j.turns)[0]; this.memo.set(key, v); this.fights++; } else this.hits++;
      out[i] = v;
    }
    return out;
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

// requests: [{key, orders, charms, stages, seeds, turns}] -> Map key -> number[] (score per order)
async function batch(rt, cost, requests) {
  const jobs = [], own = [];
  requests.forEach((r, ri) => r.orders.forEach((o, oi) => r.stages.forEach((st, si) => { for (let k = 0; k < r.seeds; k++) { jobs.push({ o, c: r.charms, st, seed: 100 + k, turns: r.turns }); own.push([ri, oi, si]); } })));
  const idx = jobs.map((_, i) => i).sort((a, b) => (cost[jobs[b].st] || 20) * jobs[b].turns - (cost[jobs[a].st] || 20) * jobs[a].turns);
  const res = await rt.run(idx.map(i => jobs[i]));
  const acc = requests.map(r => r.orders.map(() => r.stages.map(() => [])));
  idx.forEach((i, n) => { const [ri, oi, si] = own[i]; acc[ri][oi][si].push(res[n]); });
  const out = new Map();
  requests.forEach((r, ri) => out.set(r.key, acc[ri].map(per => gmean(per.map(v => v.reduce((a, b) => a + b) / v.length)))));
  return out;
}

function solveRidge(X, y, lam) {               // (X'X + lam I) w = X'y by Gauss-Jordan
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

export async function recommend(M, rt, { mode = "fast", seed = 1, pool, charms, charmPool, groups } = {}) {
  const S = M.data.search, ids = S.ids, names = Object.fromEntries(Object.entries(ids).map(([k, v]) => [v, k]));
  pool = (pool || S.pool); charms = (charms || S.equipped).map(n => ids[n]); charmPool = (charmPool || S.charm_pool).map(n => ids[n]);
  groups = groups || S.groups;
  const P = S.modes[mode] || S.modes.fast, exact = mode === "exact", rng = new Rng(seed);
  const T = {}; const t0 = performance.now(); const lap = (k, t) => { T[k] = (T[k] || 0) + performance.now() - t; };
  const labs = Object.keys(groups), cost = S.cost, f0 = rt.fights;
  const gs = Object.fromEntries(labs.map(l => [l, (S.group_seeds[l] || 1) * (exact ? 1 : P.seeds)]));
  const poolIds = pool.map(n => ids[n]), n = poolIds.length;
  const allsets = [...combinations(poolIds, 4)];
  let final = {}, t = performance.now();
  if (exact) {
    const res = await batch(rt, cost, labs.map(l => ({ key: l, orders: allsets, charms, stages: groups[l], seeds: gs[l], turns: 12 })));
    for (const l of labs) final[l] = new Map(allsets.map((s, i) => [s.join(","), { s, v: res.get(l)[i] }]));
    lap("sets", t);
  } else {
    const m = Math.min(allsets.length, Math.max(Math.floor(P.sample * n), n + 8));
    const sample = [...allsets]; for (let i = 0; i < m; i++) { const j = i + rng.int(sample.length - i); [sample[i], sample[j]] = [sample[j], sample[i]]; } sample.length = m;
    let res = await batch(rt, cost, labs.map(l => ({ key: l, orders: sample, charms, stages: groups[l], seeds: 1, turns: P.screen_turns })));
    const ix = new Map(poolIds.map((id, i) => [id, i]));
    const feat = s => { const v = new Float64Array(n + 1); v[0] = 1; for (const i of s) v[1 + ix.get(i)] = 1; return v; };
    const X = sample.map(feat), Xall = allsets.map(feat), tops = {};
    for (const l of labs) {
      const y = res.get(l).map(Math.log), w = solveRidge(X, y, 1e-3);
      const pr = Xall.map(v => v.reduce((a, x, i) => a + x * w[i], 0));
      tops[l] = allsets.map((s, i) => [pr[i], s]).sort((a, b) => b[0] - a[0]).slice(0, P.keep).map(x => x[1]);
    }
    lap("screen", t); t = performance.now();
    res = await batch(rt, cost, labs.map(l => ({ key: l, orders: tops[l], charms, stages: groups[l], seeds: gs[l], turns: 12 })));
    for (const l of labs) final[l] = new Map(tops[l].map((s, i) => [s.join(","), { s, v: res.get(l)[i] }]));
    lap("finalists", t);
  }
  const ranked = Object.fromEntries(labs.map(l => [l, [...final[l].values()].sort((a, b) => b.v - a.v)]));
  // slot order
  t = performance.now();
  const osd = exact ? 4 : P.order_seeds, order = {}, osc = {};
  if (exact || P.order === "all") {
    const reqs = []; for (const l of labs) for (let k = 0; k < (exact ? 1 : P.order_top); k++) reqs.push({ key: l + "#" + k, lab: l, orders: permutations(ranked[l][k].s), charms, stages: groups[l], seeds: osd, turns: 12 });
    const res = await batch(rt, cost, reqs);
    for (const r of reqs) { const sc = res.get(r.key); let b = 0; sc.forEach((v, i) => { if (v > sc[b]) b = i; }); if (!(r.lab in order) || sc[b] > osc[r.lab]) { order[r.lab] = r.orders[b]; osc[r.lab] = sc[b]; } }
  } else {
    const cur = Object.fromEntries(labs.map(l => [l, ranked[l][0].s]));
    const base = await batch(rt, cost, labs.map(l => ({ key: l, orders: [cur[l]], charms, stages: groups[l], seeds: osd, turns: 12 })));
    for (const l of labs) osc[l] = base.get(l)[0];
    const seen = Object.fromEntries(labs.map(l => [l, new Set([cur[l].join(",")])]));
    for (let rnd = 0; rnd < 2; rnd++) {
      const reqs = labs.map(l => {
        const nb = [];
        for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++) { const o = cur[l].slice(); [o[i], o[j]] = [o[j], o[i]]; if (!seen[l].has(o.join(","))) { nb.push(o); seen[l].add(o.join(",")); } }
        return { key: l, orders: nb, charms, stages: groups[l], seeds: osd, turns: 12 };
      });
      const res = await batch(rt, cost, reqs);
      for (const r of reqs) { const sc = res.get(r.key); let b = 0; sc.forEach((v, i) => { if (v > sc[b]) b = i; }); if (sc[b] > osc[r.key] * 1.01) { cur[r.key] = r.orders[b]; osc[r.key] = sc[b]; } }
    }
    for (const l of labs) order[l] = cur[l];
  }
  lap("order", t);
  // charm swaps
  t = performance.now();
  const cs = P.charm_seeds, cur = Object.fromEntries(labs.map(l => [l, charms.slice()]));
  let ref0 = await batch(rt, cost, labs.map(l => ({ key: l, orders: [order[l]], charms, stages: groups[l], seeds: cs, turns: 12 })));
  const ref = Object.fromEntries(labs.map(l => [l, ref0.get(l)[0]])), baseSc = { ...ref }, swaps = {};
  let active = new Set(labs);
  for (let rnd = 0; rnd < P.rounds; rnd++) {
    const reqs = [], alts = {};
    for (const l of active) {
      const stg = P.charm_screen ? groups[l].slice(0, P.charm_screen) : groups[l];
      alts[l] = []; for (let i = 0; i < 4; i++) for (const c of charmPool) if (!cur[l].includes(c)) alts[l].push(cur[l].map((x, j) => j === i ? c : x));
      for (const a of alts[l]) reqs.push({ key: l + "#" + a.join(","), orders: [order[l]], charms: a, stages: stg, seeds: cs, turns: 12 });
    }
    const res = await batch(rt, cost, reqs);
    const short = {}, vreq = [];
    for (const l of active) { short[l] = alts[l].slice().sort((a, b) => res.get(l + "#" + b.join(","))[0] - res.get(l + "#" + a.join(","))[0]).slice(0, P.verify);
      for (const a of short[l]) vreq.push({ key: l + "#" + a.join(","), orders: [order[l]], charms: a, stages: groups[l], seeds: cs, turns: 12 }); }
    const v = await batch(rt, cost, vreq), nxt = new Set();
    for (const l of active) {
      const tot = short[l].map(a => [a, v.get(l + "#" + a.join(","))[0]]).sort((x, y) => y[1] - x[1]);
      if (rnd === 0) swaps[l] = tot.slice(0, 3);
      if (tot[0][1] > ref[l] * 1.01) { cur[l] = tot[0][0].slice(); ref[l] = tot[0][1]; nxt.add(l); }
    }
    active = nxt; if (!active.size) break;
  }
  lap("charms", t);
  const out = {};
  for (const l of labs) out[l] = { best_set: ranked[l][0].s.map(i => names[i]), top_sets: ranked[l].slice(0, 5).map(r => [r.s.map(i => names[i]), r.v]),
    order: order[l].map(i => names[i]), order_score: osc[l], charms: cur[l].map(i => names[i]), charm_gain: ref[l] / baseSc[l] - 1,
    first_swaps: (swaps[l] || []).map(([a, v]) => [a.map(i => names[i]), v / baseSc[l] - 1]), score: ref[l] };
  T.total = performance.now() - t0;
  return { groups: out, timing: T, fights: rt.fights - f0, mode, final };
}

export function show(r) {
  console.log(`mode ${r.mode}: ${(r.timing.total / 1000).toFixed(2)} s, ${r.fights} fights   ` + Object.entries(r.timing).filter(([k]) => k !== "total").map(([k, v]) => `${k} ${(v / 1000).toFixed(2)}s`).join("  "));
  for (const [l, g] of Object.entries(r.groups)) {
    console.log(`== ${l}: set ${g.best_set.join(" + ")} | order ${g.order.join(" > ")}`);
    console.log(`   charms ${g.charms.join(" / ")} (${(100 * g.charm_gain).toFixed(1)}% vs equipped)  score ${g.score.toFixed(0)}   swaps ${g.first_swaps.map(([a, v]) => a.join(",") + " " + (100 * v).toFixed(1) + "%").join(" ; ")}`);
  }
}
