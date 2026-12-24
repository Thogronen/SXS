// "Game update" demo: same engine, rules re-extracted from a changed database copy (Blazing Fire Ring +6.8% factor, Flame Jet cooldown 2,
// Lightning Mystery factor .7, Elemental Harmony .35, Iron Thorn removed). No code change.
import fs from "node:fs";
import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const D = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json"));
const R1 = JSON.parse(fs.readFileSync(here + "out/rules_db.json")), R2 = JSON.parse(fs.readFileSync(here + "out_v2/rules_db.json"));
const M1 = B.buildModel(D, R1), M2 = B.buildModel(D, R2), ids = D.search.ids;
const charms = ["Lightning Mystery", "Elemental Harmony", "Wind's Shadow", "Curse Resonance"].map(n => ids[n]);
const o = ["Blazing Fire Ring", "Flame Jet", "Light of Dawn", "Wind's Delight"].map(n => ids[n]);
for (const st of Object.keys(D.stages)) {
  let a = 0, b = 0; for (let k = 0; k < 100; k++) { a += B.runFight(M1, o, charms, st, 100 + k, 12)[0]; b += B.runFight(M2, o, charms, st, 100 + k, 12)[0]; }
  console.log(st.padEnd(16), "before", (a / 100).toFixed(0).padStart(8), " after update", (b / 100).toFixed(0).padStart(8), ((b / a - 1) * 100).toFixed(1) + "%");
}
console.log("dropped rows:", JSON.stringify(R2.meta.dropped), " Iron Thorn row present:", !!R2.skills["10005"]);
