// Node: WASM single instance: fight equality with JS/Rust native, search timings.
import fs from "node:fs";
import { buildModel, runFight } from "./engine.mjs";
import { loadWasm } from "./wasm_runtime.mjs";
const D = JSON.parse(fs.readFileSync(new URL("../data/sxs_sim.json", import.meta.url)));
const M = buildModel(D), ids = D.search.ids, charms = D.search.equipped.map(n => ids[n]);
const W = await loadWasm(fs.readFileSync(new URL("../web/sxs_sim.wasm", import.meta.url))); W.init(D);
const order = ["Blazing Fire Ring", "Fiery Star Trail", "Light of Dawn", "Wind's Delight"].map(n => ids[n]);
let maxdiff = 0;
for (const st of Object.keys(D.stages)) { const jobs = []; for (let s = 100; s < 120; s++) jobs.push({ o: order, c: charms, st, seed: s, turns: 12 });
  const w = W.runJobs(jobs); jobs.forEach((j, i) => { const js = runFight(M, j.o, j.c, j.st, j.seed, 12)[0]; maxdiff = Math.max(maxdiff, Math.abs(js / w[i] - 1)); }); }
console.log("WASM vs JS, 100 fights, max relative difference", maxdiff);
for (const st of Object.keys(D.stages)) { const jobs = Array.from({ length: 200 }, (_, s) => ({ o: order, c: charms, st, seed: s, turns: 12 })); W.runJobs(jobs.slice(0, 20)); const t = performance.now(); W.runJobs(jobs); console.log(st, ((performance.now() - t) / 200).toFixed(3), "ms/fight (wasm, node)"); }
for (const mode of ["quick", "fast", "thorough", "exact"]) for (let s = 1; s <= (mode === "exact" ? 1 : 3); s++) { const t = performance.now(); const r = W.recommend(mode, s); console.log("recommend", mode, s, ((performance.now() - t)).toFixed(0), "ms", r.fights, "fights", r.groups.packs.best_set.join("+"), "|", r.groups.bosses.best_set.join("+")); }
