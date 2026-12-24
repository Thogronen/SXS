// Smoke test: every generated active-skill row (all classes) runs in the rules interpreter on the 5 stages (4 copies of the skill as the build). Not a correctness check.
import fs from "node:fs";
import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const D = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json")), R = JSON.parse(fs.readFileSync(here + "out/rules_all.json"));
const ids = D.search.ids, ch = D.search.equipped.map(n => ids[n]);
let M; try { M = B.buildModel(D, R); } catch (e) { console.log("buildModel failed:", e.message); process.exit(1); }
const stages = Object.keys(D.stages); let ok = 0, bad = []; const zero = [];
for (const [k, s] of Object.entries(R.skills)) {
  try {
    let tot = 0;
    for (const st of stages) for (let i = 0; i < 5; i++) { const r = B.runFight(M, [+k, +k, +k, +k], ch, st, 100 + i, 12)[0]; if (!Number.isFinite(r)) throw new Error("non-finite"); tot += r; }
    if (tot === 0) zero.push(s.name + " (" + k + ", " + s.mode.v + ")"); ok++;
  } catch (e) { bad.push(s.name + " (" + k + "): " + e.message.slice(0, 80)); }
}
console.log("rows run:", ok, "of", Object.keys(R.skills).length, "| failed:", bad.length, "| zero damage:", zero.length);
console.log(bad.slice(0, 12).join("\n")); console.log("zero:", zero.slice(0, 25).join("; "));
