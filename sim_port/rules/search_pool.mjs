// Build recommender over several WASM workers (Web Workers in the browser, worker_threads in Node). No shared memory, no special server headers: each worker has its own WASM instance.
//   const pool = await createSearchPool({ wasm: bytesOrUrl, sim, rules, workers: 8 });   // sim, rules: JSON text or objects
//   const result = await pool.search({ mode: "fast", seed: 1, groups: "scenario" });     // same result as search_rules.mjs recommend() / Rust / WASM single thread
//   pool.close();
// How: the search algorithm (search_rules.mjs recommendGen) runs on the calling thread and hands every batch of fights to the pool. A fight is a pure function of
// (build, charms, stage, seed, turns), so the batch is cut into chunks and the scores are written back by job index: arrival order never matters, results are bit-identical
// to the single-thread run (sets, order, charms, scores, fight count). The memo (identical jobs run once) lives on the calling thread, like in the single-thread Runner.
// Model expected values, NOT verified against the real game.
import { recommendGen, makeScore } from "./search_rules.mjs";
import { rankedRules, rankSpec } from "./engine_rules.mjs";

const isNode = typeof process !== "undefined" && !!process.versions?.node && typeof window === "undefined";
export async function createSearchPool({ wasm, sim, rules, workers = (typeof navigator !== "undefined" && navigator.hardwareConcurrency) || 4, chunk = 0 }) {
  const simText = typeof sim === "string" ? sim : JSON.stringify(sim), rulesText = typeof rules === "string" ? rules : JSON.stringify(rules);
  const D = typeof sim === "string" ? JSON.parse(sim) : sim, R = typeof rules === "string" ? JSON.parse(rules) : rules;
  const M = { data: D, rules: R, surv: !!R.monster_skills };             // only what the search algorithm reads (data.search, data.stages, surv, rules' class ranks)
  const stageIdx = new Map(Object.keys(D.stages).map((n, i) => [n, i]));
  let bytes = wasm; if (typeof wasm === "string" || wasm instanceof URL) bytes = await (await fetch(wasm)).arrayBuffer();
  const module = bytes instanceof WebAssembly.Module ? bytes : await WebAssembly.compile(bytes);
  const mk = isNode ? async () => { const { Worker } = await import("node:worker_threads"); return new Worker(new URL("./search_worker.mjs", import.meta.url)); }
                    : async () => new Worker(new URL("./search_worker.mjs", import.meta.url), { type: "module" });
  const ws = [];
  for (let i = 0; i < Math.max(1, workers); i++) {
    const w = await mk(), on = (f) => isNode ? w.on("message", f) : (w.onmessage = e => f(e.data));
    const slot = { w, idle: true, job: null, ready: null };
    slot.arm = () => { slot.ready = new Promise((res, rej) => { slot.onReady = res; slot.onFail = rej; }); }; slot.arm();
    on(m => { if (m.t === "ready") slot.onReady(); else if (m.t === "error") (slot.job ? slot.job.rej : slot.onFail)(new Error(m.message)); else if (m.t === "done") { const j = slot.job; slot.job = null; m.out.kill = m.kill; j.res(m.out); } });
    if (isNode) w.on("error", e => (slot.job ? slot.job.rej : slot.onFail)(e)); else w.onerror = e => (slot.job ? slot.job.rej : slot.onFail)(new Error(e.message));
    w.postMessage({ t: "init", module, sim: simText, rules: rulesText }); ws.push(slot);
  }
  await Promise.all(ws.map(s => s.ready));
  let curRanks = "";          // rank inputs of the rules the workers hold now; a request with other ranks re-initialises them with the overlaid rules (same overlay as search_rules.mjs recommend)
  async function setRanks(req) {
    const key = JSON.stringify(rankSpec(req) || null); if (key === curRanks) return; curRanks = key;
    const text = rankSpec(req) ? JSON.stringify(rankedRules(R, D.search.ids, req)) : rulesText;
    for (const s of ws) { s.arm(); s.w.postMessage({ t: "init", module, sim: simText, rules: text }); }
    await Promise.all(ws.map(s => s.ready));
  }

  // run unique jobs (Int32Array, 11 ints each) over the workers; returns Float64Array (6 per job) in job order
  async function runRaw(a) {
    const n = a.length / 11, out = new Float64Array(n * 6), kill = new Float64Array(n); let next = 0, id = 0; const size = chunk || Math.max(4, Math.min(256, Math.ceil(n / (ws.length * 8))));      // many small chunks, handed out as workers become free (jobs are sorted heavy first)
    await Promise.all(ws.map(async s => {
      while (next < n) {
        const from = next, to = Math.min(n, from + size); next = to;
        const jobs = a.slice(from * 11, to * 11);
        const o = await new Promise((res, rej) => { s.job = { res, rej }; s.w.postMessage({ t: "run", id: id++, jobs }, [jobs.buffer]); });
        out.set(o, from * 6); kill.set(o.kill, from);
      }
    }));
    out.kill = kill;
    return out;
  }
  async function search(req = {}) {
    await setRanks(req);
    const score = makeScore(M, req.objective), memo = new Map(); let fights = 0;
    const rt = { get fights() { return fights; } };
    const g = recommendGen(M, req, rt); let r = g.next();
    while (!r.done) {
      const jobs = r.value, keys = jobs.map(j => j.o.join(",") + "|" + j.c.join(",") + "|" + j.st + "|" + j.seed + "|" + j.turns);
      const fresh = []; const seen = new Set();
      jobs.forEach((j, i) => { if (!memo.has(keys[i]) && !seen.has(keys[i])) { seen.add(keys[i]); fresh.push(i); } });
      if (fresh.length) {
        const a = new Int32Array(fresh.length * 11);
        fresh.forEach((ji, k) => { const j = jobs[ji]; a.set(j.o, k * 11); a.set(j.c, k * 11 + 4); a[k * 11 + 8] = stageIdx.get(j.st); a[k * 11 + 9] = j.seed; a[k * 11 + 10] = j.turns; });
        const f = await runRaw(a);
        fresh.forEach((ji, k) => { memo.set(keys[ji], score(Object.assign([f[k * 6], f[k * 6 + 1], f[k * 6 + 2], f[k * 6 + 3], f[k * 6 + 4], f[k * 6 + 5]], { kill: f.kill[k] }), jobs[ji].turns)); });
        fights += fresh.length;
      }
      r = g.next(keys.map(k => memo.get(k)));
    }
    return r.value;
  }
  return { workers: ws.length, search, close() { for (const s of ws) s.w.terminate(); } };
}
