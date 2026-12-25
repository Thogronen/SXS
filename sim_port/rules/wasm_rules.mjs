// Loader for the WASM build of the rules engine (rust/src/rules_engine.rs, module wasm_rules). Node and browser.
//   const W = await loadRulesWasm(bytesOrUrl); W.init(simJson, rulesJson); W.runJobs([{o:[4 skill ids], c:[4 charm ids], st:"Golem", seed, turns}]) -> [{dealt, early, missed, hpLeft, death, taken}] (the last three are 0 unless the rules have monster_skills, variant rules_surv.json)
// Search: W.searchInit(simJson, rulesJson); W.search({mode:"fast", seed:1, groups:"scenario"}) (single thread); search_pool.mjs spreads one search over workers.
// Build: cd sim_port\rust; cargo build --release --offline --lib --target wasm32-unknown-unknown; copy target\wasm32-unknown-unknown\release\sxs_sim.wasm ..\rules\wasm\rules_engine.wasm
export async function loadRulesWasm(wasmBytesOrUrl) {
  let bytes = wasmBytesOrUrl;
  if (typeof wasmBytesOrUrl === "string" || wasmBytesOrUrl instanceof URL) bytes = await (await fetch(wasmBytesOrUrl)).arrayBuffer();
  const inst = await WebAssembly.instantiate(bytes, {});      // bytes -> {instance, module}; a compiled WebAssembly.Module -> the instance
  const instance = inst.instance || inst;
  const x = instance.exports; let stageNames = [];
  const put = (arr, Type) => { const p = x.sxr_alloc(arr.length * Type.BYTES_PER_ELEMENT); new Type(x.memory.buffer, p, arr.length).set(arr); return p; };
  const text = s => { const b = new TextEncoder().encode(typeof s === "string" ? s : JSON.stringify(s)); const p = x.sxr_alloc(b.length); new Uint8Array(x.memory.buffer, p, b.length).set(b); return [p, b.length]; };
  // turns to kill of the last batch (a build older than the tie-breaker has none: 0)
  const kills = n => (x.sxr_kills ? Float64Array.from(new Float64Array(x.memory.buffer, x.sxr_kills(), n)) : new Float64Array(n));
  return {
    init(sim, rules) {
      const D = typeof sim === "string" ? JSON.parse(sim) : sim; stageNames = Object.keys(D.stages);
      const [a, al] = text(sim), [b, bl] = text(rules); x.sxr_init(a, al, b, bl); x.sxr_free(a, al); x.sxr_free(b, bl);
    },
    // Build recommender (rust/src/rules_search.rs, own model, single thread). searchInit(sim, rules); search(req) -> result object (same as search_rules.mjs recommend()). For several cores see search_pool.mjs.
    searchInit(sim, rules) {
      const [a, al] = text(sim), [b, bl] = text(rules), rc = x.sxs_search_init(a, al, b, bl); x.sxr_free(a, al); x.sxr_free(b, bl);
      if (rc !== 0) throw new Error("sxs_search_init failed");
    },
    search(req = {}) {
      const [q, ql] = text(req), n = x.sxs_search_run(q, ql); x.sxr_free(q, ql);
      return JSON.parse(new TextDecoder().decode(new Uint8Array(x.memory.buffer, x.sxs_search_result(), n)));
    },
    stageIndex: name => stageNames.indexOf(name),
    // raw jobs as one Int32Array (11 ints per job, see runJobs) -> Float64Array (6 per job) with .kill (turns to kill per job); used by the worker pool
    runRaw(a) {
      const n = a.length / 11, pj = put(a, Int32Array), po = x.sxr_alloc(n * 48);
      x.sxr_run_jobs_ex(pj, n, po); const f = Float64Array.from(new Float64Array(x.memory.buffer, po, n * 6)); x.sxr_free(pj, a.byteLength); x.sxr_free(po, n * 48); f.kill = kills(n); return f;
    },
    runJobs(jobs) {
      const n = jobs.length, a = new Int32Array(n * 11);
      jobs.forEach((j, i) => { a.set(j.o, i * 11); a.set(j.c, i * 11 + 4); a[i * 11 + 8] = stageNames.indexOf(j.st); a[i * 11 + 9] = j.seed; a[i * 11 + 10] = j.turns | (j.pet ? 0x10000 : 0); });
      const pj = put(a, Int32Array), po = x.sxr_alloc(n * 48);
      x.sxr_run_jobs_ex(pj, n, po);
      const f = Float64Array.from(new Float64Array(x.memory.buffer, po, n * 6));
      x.sxr_free(pj, a.byteLength); x.sxr_free(po, n * 48);
      const k = kills(n);
      return jobs.map((_, i) => ({ kill: k[i], dealt: f[i * 6], early: f[i * 6 + 1], missed: f[i * 6 + 2], hpLeft: f[i * 6 + 3], death: f[i * 6 + 4], taken: f[i * 6 + 5] }));
    },
  };
}
