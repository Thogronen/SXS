import fs from "node:fs";
import { buildModel, chooserCase } from "./engine.mjs";
const D = JSON.parse(fs.readFileSync(new URL("../data/sxs_sim.json", import.meta.url)));
const R = JSON.parse(fs.readFileSync(new URL("../data/reference.json", import.meta.url)));
const M = buildModel(D);
let bad = 0, n = 0, nn = 0;
const key = t => t.map(a => a.join(",")).sort().join("|");
for (const c of R.chooser_cases) {
  n++;
  let got; try { got = chooserCase(M, c); } catch (e) { console.log("ERR", e.stack); process.exit(1); }
  const want = c.tie;
  const a = got ? key(got) : null, b = want ? key(want) : null;
  if (a !== b) { bad++; if (bad < 6) console.log("MISMATCH", c.stage, c.g, c.skill, c.prio, "got", got && got.length, "want", want && want.length); }
  if (want) nn++;
}
console.log(`chooser cases ${n} (with a move: ${nn}), mismatches ${bad}`);
