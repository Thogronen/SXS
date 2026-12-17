// Times the whole search over worker threads and checks it against the Python recording.
//   node engine/test/bench_search.mjs [workers]
import { readFileSync } from "node:fs";
import { Worker } from "node:worker_threads";
import os from "node:os";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { JobPool, searchAll } from "../searchpool.js";

const here = dirname(fileURLToPath(import.meta.url));
const read = (p) => JSON.parse(readFileSync(join(here, p), "utf8"));
const bundle = read("../data/search.json"), rules = read("../data/rules.json"), cases = read("search_cases.json");
const size = Number(process.argv[2]) || Math.max(1, os.cpus().length - 1);
const pool = new JobPool(() => { const w = new Worker(join(here, "node_worker.mjs")); const o = { postMessage: (m) => w.postMessage(m), terminate: () => w.terminate() };
  Object.defineProperty(o, "onmessage", { set(f) { w.on("message", (d) => f({ data: d })); } }); return o; }, size, { bundle, rules });
let bad = 0;
for (const c of cases.filter(c => c.runs[0].final)) {
  const t0 = performance.now();
  const res = await searchAll(pool, { region: c.region, enc: c.enc, cfg: c.cfg, have: c.have, poolIds: c.pool ?? bundle.pool.filter(p => p.owned !== false).map(p => p.id) });
  const ms = performance.now() - t0;
  const same = res.every((r, i) => r.final.every((x, j) => x[0] === c.runs[i].final[j][0] && x[1] === c.runs[i].final[j][1] && x[2].join() === c.runs[i].final[j][2].join()));
  if (!same) bad++;
  console.log(`region ${c.region} enc ${c.enc}: ${(ms / 1000).toFixed(1)} s on ${size} workers, ranking ${same ? "identical to Python" : "DIFFERENT"}`);
}
pool.stop();
process.exit(bad ? 1 : 0);
