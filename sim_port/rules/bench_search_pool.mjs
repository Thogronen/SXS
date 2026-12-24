// Speed of the full scenario search (24 stages): WASM single thread vs worker pool of N. node bench_search_pool.mjs [workers list, default 1,4,8]   Model expected values, not verified against the game.
import fs from "node:fs"; import { loadRulesWasm } from "./wasm_rules.mjs"; import { createSearchPool } from "./search_pool.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const simT = fs.readFileSync(here + "../data/sxs_sim_scen.json", "utf8"), rulesT = fs.readFileSync(here + "out_scen/rules_surv.json", "utf8"), bytes = fs.readFileSync(here + "wasm/rules_engine.wasm");
const list = (process.argv[2] || "1,4,8").split(",").map(Number), best = a => Math.min(...a);
const W = await loadRulesWasm(bytes); W.searchInit(simT, rulesT);
for (const mode of ["fast", "thorough"]) {
  const req = { mode, seed: 1, groups: "scenario" }, ref = JSON.stringify(W.search(req).groups), row = {};
  let ts = []; for (let i = 0; i < 3; i++) { W.searchInit(simT, rulesT); const t = performance.now(); W.search(req); ts.push(performance.now() - t); } row["WASM 1 thread (no pool)"] = best(ts);
  for (const n of list) {
    const pool = await createSearchPool({ wasm: bytes, sim: simT, rules: rulesT, workers: n }); await pool.search(req); ts = []; let same = true;
    for (let i = 0; i < 3; i++) { const t = performance.now(); const r = await pool.search(req); ts.push(performance.now() - t); same = same && JSON.stringify(r.groups) === ref; }
    row[`pool ${n} workers${same ? "" : " MISMATCH"}`] = best(ts); pool.close();
  }
  console.log(mode + " (best of 3, ms):", Object.entries(row).map(([k, v]) => `${k} ${v.toFixed(0)}`).join(" | "));
}
