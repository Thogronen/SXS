// Runs the Technique-set search over several workers. No page code: a worker is anything with postMessage/onmessage
// (a browser Worker, or the Node adapter in engine/test/bench_search.mjs).
//   serve(endpoint)         body of one worker: loads the model once, then answers jobs
//   JobPool                 queue of jobs over N workers
//   searchAll(pool, params) the whole search for one fight, both enemy-grouping cases: screen every set, replay the best, explain
import { SearchModel, cmp, combinations, rankCharms, charmAdvice, PROBE } from "./search.js";

/** Worker body. Messages in: {init:{bundle,rules}} then {id, job}. Out: {id, result} or {id, error}. */
export function serve(ep) {
  let model = null;
  const ctxs = new Map();
  ep.onmessage = (e) => {
    const m = e.data;
    if (m.init) { model = new SearchModel(m.init.bundle, m.init.rules); return; }
    try { ep.postMessage({ id: m.id, result: runJob(model, ctxs, m.job) }); }
    catch (err) { ep.postMessage({ id: m.id, error: String(err && err.message || err) }); }
  };
}

function runJob(model, ctxs, j) {
  const key = JSON.stringify([j.region, j.enc, j.spread, j.cfg]);
  let ctx = ctxs.get(key);
  if (!ctx) {
    const region = model.B.regions.find(r => r.region === j.region);
    ctx = model.setup(region, region.encounters[j.enc], j.cfg, j.spread);
    if (ctxs.size > 8) ctxs.clear();
    ctxs.set(key, ctx);
  }
  if (j.type === "score") return j.sets.map(s => model.score(ctx, s, j.n, j.probe ?? 0));
  if (j.type === "scoreCharms") return j.sets.map(([t, n, c]) => model.scoreCharms(ctx, t, n, c));
  if (j.type === "explain") return j.sets.map(s => model.explain(ctx, s, j.n, j.charms ?? null));
  throw new Error("unknown job " + j.type);
}

export class JobPool {
  /** make(i) -> { postMessage(msg), set onmessage(fn), terminate() }. Workers get `init` first. */
  constructor(make, size, init) {
    this.next = 1; this.waiting = new Map(); this.queue = []; this.idle = [];
    this.workers = Array.from({ length: size }, (_, i) => {
      const w = make(i);
      w.onmessage = (e) => {
        const p = this.waiting.get(e.data.id);
        this.waiting.delete(e.data.id);
        this.idle.push(w);
        if (e.data.error) p.reject(new Error(e.data.error)); else p.resolve(e.data.result);
        this.pump();
      };
      w.postMessage({ init });
      this.idle.push(w);
      return w;
    });
  }
  run(job) { return new Promise((resolve, reject) => { this.queue.push({ job, resolve, reject }); this.pump(); }); }
  pump() {
    while (this.idle.length && this.queue.length) {
      const w = this.idle.pop(), q = this.queue.shift(), id = this.next++;
      this.waiting.set(id, q);
      w.postMessage({ id, job: q.job });
    }
  }
  stop() { this.workers.forEach(w => w.terminate()); }
}

const chunks = (a, k) => { const o = []; for (let i = 0; i < a.length; i += k) o.push(a.slice(i, i + k)); return o; };
const swaps = (ids, have) => ids.filter(i => !have.includes(i)).length;

/**
 * params = { region, enc, cfg, have:[ids], poolIds:[ids], screen=40, finals=400, explainN=400, onProgress(done, total) }
 * Returns per enemy grouping (bunched, spread): { final:[[win, turns, ids]], picks:{0,1,2 swaps, best} each {win, turns, ids, explain} }.
 * The ranking is the one build_search.rank_sets makes (same screening, same best-12-per-swap-count replay).
 */
export async function searchAll(pool, params) {
  const { region, enc, cfg, have, poolIds, screen = 40, finals = 400, explainN = 400, charms = null, onProgress = () => {} } = params;
  const sets = combinations(poolIds, 4);
  const base = (spread) => ({ region, enc, cfg, spread });
  const total = 2 * (sets.length * screen + 60 * finals + (charms ? 4 * (44 * screen + 90 * screen + 13 * finals) : 0));
  let done = 0;
  const tick = (n) => { done += n; onProgress(Math.min(1, done / total)); };
  const out = [];
  for (const spread of [false, true]) {
    const first = (await Promise.all(chunks(sets, 12).map(c =>
      pool.run({ ...base(spread), type: "score", sets: c, n: screen, probe: PROBE }).then(r => { tick(c.length * screen); return r; })))).flat().sort(cmp);
    const keep = [];
    for (let k = 0; k < 5; k++) keep.push(first.filter(x => swaps(x[2], have) === k).slice(0, 12).map(x => x[2]));
    const fin = (await Promise.all(chunks(keep.flat(), 2).map(c =>
      pool.run({ ...base(spread), type: "score", sets: c, n: finals }).then(r => { tick(c.length * finals); return r; })))).flat().sort(cmp);
    const picks = {};
    const want = [];
    for (let k = 0; k < 3; k++) {
      const x = fin.find(f => swaps(f[2], have) === k);
      if (x) { picks[k] = { win: x[0], turns: x[1], ids: x[2] }; want.push(k); }
    }
    picks.best = { win: fin[0][0], turns: fin[0][1], ids: fin[0][2] };
    const ex = await Promise.all([...want.map(String), "best"].map(k =>
      pool.run({ ...base(spread), type: "explain", sets: [picks[k].ids], n: explainN }).then(r => { picks[k].explain = r[0]; })));
    let charmRows = null;
    if (charms) {                                   // second stage: Charm swaps on the Technique sets worth checking
      const techs = [...new Map([...want.map(k => picks[k].ids), picks.best.ids].map(t => [t.join(), t])).values()];
      const key = (t) => t.join();
      const run = (jobs) => Promise.all(chunks(jobs, 4).map(c =>
        pool.run({ ...base(spread), type: "scoreCharms", sets: c }).then(r => { tick(c.reduce((a, j) => a + j[1], 0)); return r; }))).then(r => r.flat());
      const ranked = await rankCharms(run, techs, charms.have, charms.owned, charms.modelled, screen, finals);
      charmRows = {};
      for (const [t, rows] of ranked) charmRows[key(t)] = charmAdvice(rows, charms.have);
      for (const k of [...want.map(String), "best"]) picks[k].charm = charmRows[key(picks[k].ids)];
      await Promise.all([...want.map(String), "best"].filter(k => picks[k].charm.pick).map(k =>   // why: the same fights with the suggested Charms
        pool.run({ ...base(spread), type: "explain", sets: [picks[k].ids], n: explainN, charms: picks[k].charm.pick[2] }).then(r => { picks[k].charm.pickExplain = r[0]; })));
    }
    out.push({ spread, tried: sets.length, final: fin, picks, charmRows });
  }
  onProgress(1);
  return out;
}
