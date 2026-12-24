// How good is each search mode against the exhaustive table (port's own, same seeds as Python's reference tables)?
import fs from "node:fs";
import { buildModel } from "./engine.mjs";
import { LocalRunner, recommend } from "./search.mjs";
const D = JSON.parse(fs.readFileSync(new URL("../data/sxs_sim.json", import.meta.url)));
const R = JSON.parse(fs.readFileSync(new URL("../data/reference.json", import.meta.url)));
const M = buildModel(D), ids = D.search.ids;
const ex = await recommend(M, new LocalRunner(M), { mode: "exact", seed: 1 });
const py = {}; for (const [src, key] of [["ref_full", 0]]) for (const g of ["PACKS", "BOSSES"]) py[g] = new Map(R.tables.ref_full[g].map(([k, v]) => [k.slice().sort().join(","), v]));
const best = { packs: Math.max(...[...ex.final.packs.values()].map(x => x.v)), bosses: Math.max(...[...ex.final.bosses.values()].map(x => x.v)) };
const N = +(process.argv[2] || 10);
for (const mode of ["quick", "fast", "thorough"]) {
  const rows = { packs: [], bosses: [] }; let t = 0;
  for (let seed = 1; seed <= N; seed++) {
    const r = await recommend(M, new LocalRunner(M), { mode, seed }); t += r.timing.total;
    for (const l of ["packs", "bosses"]) { const key = r.groups[l].best_set.map(n => ids[n]).sort().join(","); rows[l].push([ex.final[l].get(key) ? 0 : 0, key]); 
      const k2 = [...ex.final[l].keys()].find(k => k.split(",").map(Number).sort().join(",") === key); rows[l][rows[l].length - 1][0] = ex.final[l].get(k2).v / best[l]; }
  }
  const f = l => `${l}: same-best ${rows[l].filter(r => r[0] === 1).length}/${N}, worst ${(100 * Math.min(...rows[l].map(r => r[0]))).toFixed(1)}% of table best, mean ${(100 * rows[l].reduce((a, r) => a + r[0], 0) / N).toFixed(2)}%`;
  console.log(`${mode.padEnd(9)} JS 1 thread ${(t / N / 1000).toFixed(2)} s  | ${f("packs")} | ${f("bosses")}`);
}
