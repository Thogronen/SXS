// Exhaustive 1,820-set table with the port vs Python's slow (ref_full) and fast (fast_full_3) tables.
import fs from "node:fs";
import { buildModel } from "./engine.mjs";
import { LocalRunner, recommend } from "./search.mjs";
const D = JSON.parse(fs.readFileSync(new URL("../data/sxs_sim.json", import.meta.url)));
const R = JSON.parse(fs.readFileSync(new URL("../data/reference.json", import.meta.url)));
const M = buildModel(D), rt = new LocalRunner(M);
const t = performance.now();
const r = await recommend(M, rt, { mode: "exact", seed: 1 });
console.log("exact: %s s, %d fights", ((performance.now() - t) / 1000).toFixed(1), r.fights);
const names = Object.fromEntries(Object.entries(D.search.ids).map(([k, v]) => [v, k]));
const corr = (a, b) => { const n = a.length, ma = a.reduce((x, y) => x + y) / n, mb = b.reduce((x, y) => x + y) / n; let s = 0, va = 0, vb = 0; for (let i = 0; i < n; i++) { s += (a[i] - ma) * (b[i] - mb); va += (a[i] - ma) ** 2; vb += (b[i] - mb) ** 2; } return s / Math.sqrt(va * vb); };
for (const [lab, key] of [["packs", "PACKS"], ["bosses", "BOSSES"]]) {
  const mine = r.final[lab], myScore = k => mine.get(k).v;
  const myRank = [...mine.keys()].sort((a, b) => myScore(b) - myScore(a));
  console.log(`== ${lab}: port best ${mine.get(myRank[0]).s.map(i => names[i]).join(" + ")}  ${myScore(myRank[0]).toFixed(0)}`);
  for (const src of ["ref_full", "fast_full_3"]) {
    const tab = new Map(R.tables[src][key].map(([k, v]) => [k.join(","), v]));
    const keys = [...mine.keys()];
    const a = keys.map(k => Math.log(myScore(k))), b = keys.map(k => Math.log(tab.get(k)));
    const rr = keys.slice().sort((x, y) => tab.get(y) - tab.get(x));
    const ratio = Math.exp(a.reduce((s, x, i) => s + x - b[i], 0) / a.length);
    const sd = Math.sqrt(a.reduce((s, x, i) => s + (x - b[i] - Math.log(ratio)) ** 2, 0) / a.length);
    const top = n => rr.slice(0, n).filter(k => myRank.slice(0, n).includes(k)).length;
    console.log(`  vs ${src}: corr(log) ${corr(a, b).toFixed(4)}  mean ratio port/py ${ratio.toFixed(4)}  sd of log ratio ${sd.toFixed(4)}  same best: ${rr[0] === myRank[0]}  `
      + `port best = ${(100 * tab.get(myRank[0]) / tab.get(rr[0])).toFixed(1)}% of py best; py best at port rank ${myRank.indexOf(rr[0]) + 1}; top5 overlap ${top(5)}, top20 ${top(20)}`);
  }
}
