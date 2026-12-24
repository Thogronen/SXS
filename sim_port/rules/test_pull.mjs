// Cyclone pull radius: description says 2 grids of the target grid, the Python baseline pulls within 3. Effect on fight means (db rules, only this value changed).
import fs from "node:fs";
import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const D = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json")), ids = D.search.ids, ch = D.search.equipped.map(n => ids[n]);
const mk = r => { const R = JSON.parse(fs.readFileSync(here + "out/rules_db.json")); R.skills["10006"].post.find(o => o.op === "pull").radius = r; return B.buildModel(D, R); };
const M2 = mk(+(process.env.R2 ?? 2)), M3 = mk(+(process.env.R3 ?? 3));
for (const b of [["Cyclone","Water Assault","Fireball","Light of Dawn"], ["Cyclone","Water Assault","Wind's Delight","Blazing Fire Ring"]]) for (const st of Object.keys(D.stages)) {
  const o = b.map(n => ids[n]); let a = 0, c = 0; for (let k = 0; k < 200; k++) { a += B.runFight(M2, o, ch, st, 100 + k, 12)[0]; c += B.runFight(M3, o, ch, st, 100 + k, 12)[0]; }
  console.log(b.join("+").padEnd(52), st.padEnd(16), "radius 2 vs 3:", ((a / c - 1) * 100).toFixed(3) + "%");
}
