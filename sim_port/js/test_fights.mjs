import fs from "node:fs";
import { buildModel, runFight } from "./engine.mjs";
const D = JSON.parse(fs.readFileSync(new URL("../data/sxs_sim.json", import.meta.url)));
const R = JSON.parse(fs.readFileSync(new URL("../data/reference.json", import.meta.url)));
const M = buildModel(D), ids = D.search.ids;
const charms = D.search.equipped.map(n => ids[n]);
let worst = 0;
for (const f of R.python_fights) {
  const order = f.build.map(n => ids[n]);
  const v = []; for (let k = 0; k < 200; k++) v.push(runFight(M, order, charms, f.stage, 100 + k, f.turns)[0]);
  const mu = v.reduce((a, b) => a + b) / v.length, sd = Math.sqrt(v.reduce((a, b) => a + (b - mu) ** 2, 0) / (v.length - 1));
  const dev = mu / f.mean - 1; worst = Math.max(worst, Math.abs(dev));
  console.log(`${f.build.join("+").padEnd(70)} ${f.stage.padEnd(16)} py ${f.mean.toFixed(0).padStart(8)} (sd ${f.sd.toFixed(0)})  js ${mu.toFixed(0).padStart(8)} (sd ${sd.toFixed(0)})  ${(100*dev).toFixed(2)}%`);
}
console.log("worst |dev| %", (100*worst).toFixed(2));
// timing
const order = D.search.pool.slice(1, 5).map(n => ids[n]);
for (const st of Object.keys(D.stages)) {
  runFight(M, order, charms, st, 1, 12);
  const t = process.hrtime.bigint(); let k = 0; for (; k < 40; k++) runFight(M, order, charms, st, k, 12);
  console.log(st, (Number(process.hrtime.bigint() - t) / 1e6 / k).toFixed(2), "ms/fight");
}
