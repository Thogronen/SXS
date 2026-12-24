// Fight means on the 5 stages: Python reference (reference.json), hand-written JS engine, rule-driven engine (baseline rows and database rows).
import fs from "node:fs";
import * as A from "../js/engine.mjs";
import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const D = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json")), R = JSON.parse(fs.readFileSync(here + "../data/reference.json"));
const RB = JSON.parse(fs.readFileSync(here + "out/rules_baseline.json")), RD = JSON.parse(fs.readFileSync(here + "out/rules_db.json"));
const MA = A.buildModel(D), MB = B.buildModel(D, RB), MD = B.buildModel(D, RD), ids = D.search.ids;
const charms = D.search.equipped.map(n => ids[n]);
const mean = (f) => { let s = 0; for (let k = 0; k < 200; k++) s += f(100 + k); return s / 200; };
let worstEq = 0, worstPy = 0; const out = [];
for (const f of R.python_fights) {
  const o = f.build.map(n => ids[n]);
  const a = mean(s => A.runFight(MA, o, charms, f.stage, s, f.turns)[0]);
  const b = mean(s => B.runFight(MB, o, charms, f.stage, s, f.turns)[0]);
  const d = mean(s => B.runFight(MD, o, charms, f.stage, s, f.turns)[0]);
  worstEq = Math.max(worstEq, Math.abs(b / a - 1)); worstPy = Math.max(worstPy, Math.abs(b / f.mean - 1));
  out.push(`${f.build.map(x => x.split(" ")[0]).join("+").padEnd(28)} ${f.stage.padEnd(16)} py ${f.mean.toFixed(0).padStart(8)}  hand-JS ${a.toFixed(0).padStart(8)}  rules(baseline) ${b.toFixed(0).padStart(8)} (${(100 * (b / f.mean - 1)).toFixed(2)}% vs py)  rules(db values) ${d.toFixed(0).padStart(8)} (${(100 * (d / b - 1)).toFixed(1)}% vs baseline rows)`);
}
console.log(out.join("\n"));
console.log(`rules(baseline) vs hand-written JS, 200-seed means: worst |diff| ${(100 * worstEq).toExponential(1)} %;  vs Python: worst ${(100 * worstPy).toFixed(2)} %`);
// speed
const o = D.search.pool.slice(1, 5).map(n => ids[n]);
for (const [nm, M, E] of [["hand-written", MA, A], ["rule-driven", MB, B]]) {
  let tot = 0, cnt = 0;
  for (const st of Object.keys(D.stages)) { E.runFight(M, o, charms, st, 1, 12); const t = process.hrtime.bigint(); for (let k = 0; k < 40; k++) E.runFight(M, o, charms, st, k, 12); tot += Number(process.hrtime.bigint() - t) / 1e6 / 40; cnt++; }
  console.log(nm, "mean ms/fight over 5 stages:", (tot / cnt).toFixed(2));
}
