// usage: node node_pool_bench.mjs <workers> [mode,...] [nseeds]
import fs from "node:fs";
import { buildModel } from "./engine.mjs";
import { recommend, show } from "./search.mjs";
import { createNodePool } from "./pool.mjs";
const D = JSON.parse(fs.readFileSync(new URL("../data/sxs_sim.json", import.meta.url)));
const M = buildModel(D);
const n = +(process.argv[2] || 8), modes = (process.argv[3] || "quick,fast").split(","), ns = +(process.argv[4] || 3);
let t = performance.now(); const pool = await createNodePool(n, D); console.log(`${n} workers started in ${(performance.now() - t).toFixed(0)} ms`);
for (const mode of modes) for (let s = 1; s <= ns; s++) { pool.memo.clear(); const r = await recommend(M, pool, { mode, seed: s }); console.log(mode, "seed", s, (r.timing.total / 1000).toFixed(3), "s", r.fights, "fights"); }
t = performance.now(); pool.memo.clear(); const r = await recommend(M, pool, { mode: "exact", seed: 1 }); console.log("exact", ((performance.now() - t) / 1000).toFixed(2), "s", r.fights, "fights");
pool.close();
