// What the monster element passives change in damage dealt (default charms, two builds). Run: node rules\effect_elem.mjs
import fs from "node:fs";
import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const D = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json")), ids = D.search.ids, ch = D.search.equipped.map(n => ids[n]);
const R = JSON.parse(fs.readFileSync(here + "out/rules_all.json")), Rn = JSON.parse(fs.readFileSync(here + "out/rules_all.json")); Rn.monster_elem = {};
const M = B.buildModel(D, R), Mn = B.buildModel(D, Rn);
const builds = { "Fireball + Light of Dawn + Wind's Delight": ["Fireball", "Light of Dawn", "Wind's Delight"], "Fireball + Wind's Delight + Lightning Chain": ["Fireball", "Wind's Delight", "Lightning Chain"] };
const mean = (M, b, st) => { let a = 0; for (let k = 0; k < 100; k++) a += B.runFight(M, b, ch, st, 100 + k, 12)[0]; return a / 100; };
for (const [n, names] of Object.entries(builds)) { const b = names.map(x => ids[x]); console.log(n); for (const st of Object.keys(D.stages)) console.log("  ", st.padEnd(16), ((mean(M, b, st) / mean(Mn, b, st) - 1) * 100).toFixed(2) + "%"); }
