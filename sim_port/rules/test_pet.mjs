// Pet assist (Kels, what-if extension). No baseline exists in the fast sim, so this only shows the mechanic runs and what it adds.
import fs from "node:fs";
import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const D = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json")), RB = JSON.parse(fs.readFileSync(here + "out/rules_baseline.json"));
const M = B.buildModel(D, RB), ids = D.search.ids, charms = D.search.equipped.map(n => ids[n]);
const o = ["Blazing Fire Ring", "Fiery Star Trail", "Light of Dawn", "Wind's Delight"].map(n => ids[n]);
console.log("pet:", RB.pet.name, "factor", RB.pet.factor.v, "(" + RB.pet.factor.src + ")", "limit", JSON.stringify(RB.pet.limit.v), "element", RB.pet.el.v, "(hand)");
for (const st of Object.keys(D.stages)) {
  let a = 0, b = 0; for (let k = 0; k < 100; k++) { a += B.runFight(M, o, charms, st, 100 + k, 12)[0]; b += B.runFight(M, o, charms, st, 100 + k, 12, { pet: true })[0]; }
  console.log(st.padEnd(16), "no pet", (a / 100).toFixed(0).padStart(8), " Kels", (b / 100).toFixed(0).padStart(8), (100 * (b / a - 1)).toFixed(1) + "%");
}
// summon skill (Stonechief Summon) is parsed but not run on the grid
const o2 = ["Stonechief Summon", "Blazing Fire Ring", "Flame Jet", "Fireball"].map(n => (D.search.ids[n] || 10019));
const r = B.runFight(M, o2, charms, "Golem", 101, 12); console.log("Stonechief Summon in the build: dealt", r[0].toFixed(0), "(summon not simulated; counted as unsupported cast)");
