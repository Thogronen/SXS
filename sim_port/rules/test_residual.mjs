// Residual: rules from the tables, with ONLY Unstable Aura forced back to the baseline's typed value -> what else differs from the baseline?
import fs from "node:fs";
import * as A from "../js/engine.mjs"; import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const D = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json")); const R = JSON.parse(fs.readFileSync(here + "out/rules_db.json"));
const op = R.charms["10512"].triggers[0].do[0]; op.factor.v = 0.40; op.scaled = false;
const MA = A.buildModel(D), MB = B.buildModel(D, R), ids = D.search.ids, ch = D.search.equipped.map(n => ids[n]);
const builds = [["Blazing Fire Ring","Fiery Star Trail","Light of Dawn","Wind's Delight"],["Light of Dawn","Flame Jet","Wind's Delight","Tempest Sphere"],["Energy Burst","Lightning Chain","Cyclone","Fireball"]];
for (const b of builds) for (const st of Object.keys(D.stages)) {
  const o = b.map(n => ids[n]); let a = 0, c = 0; for (let k = 0; k < 100; k++) { a += A.runFight(MA, o, ch, st, 100 + k, 12)[0]; c += B.runFight(MB, o, ch, st, 100 + k, 12)[0]; }
  console.log(b[0].padEnd(18), st.padEnd(16), ((c / a - 1) * 100).toFixed(3) + "%");
}
