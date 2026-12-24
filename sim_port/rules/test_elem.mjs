// Monster element passives (Golem: Light taken x0.8, Dark x1.2; Light Slime: Light x0, Dark x1.3). Run: node rules\test_elem.mjs
import fs from "node:fs";
import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const D = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json")), ids = D.search.ids;
const load = () => JSON.parse(fs.readFileSync(here + "out/rules_all.json"));
let fails = 0; const ok = (c, m) => { if (!c) fails++; console.log(c ? "ok  " : "FAIL", m); };
const mean = (M, build, st, n = 40) => { let a = 0; for (let k = 0; k < n; k++) a += B.runFight(M, build, [], st, 100 + k, 12)[0]; return a / n; };
const R = load(), Rn = load(); Rn.monster_elem = {};
const M = B.buildModel(D, R), Mn = B.buildModel(D, Rn);
const light = [ids["Light of Dawn"]];
ok(Object.keys(R.monster_elem).length > 10, `monster_elem has ${Object.keys(R.monster_elem).length} monsters`);
const a = mean(M, light, "Golem"), b = mean(Mn, light, "Golem");
ok(Math.abs(a / b - 0.8) < 1e-9, `Golem takes 0.8 x Light damage: dealt ratio ${(a / b).toFixed(6)} (Light of Dawn alone, no charms)`);
const fire = [ids["Fireball"]]; const c = mean(M, fire, "Golem"), d = mean(Mn, fire, "Golem");
ok(Math.abs(c / d - 1) < 1e-12, `Fire damage on Golem unchanged: ratio ${(c / d).toFixed(9)}`);
const e = mean(M, light, "slime boss pack"), f = mean(Mn, light, "slime boss pack");
ok(e < f, `slime pack (Light Slime immune to Light x2, Polyhedral Sun none): Light dealt ${e.toFixed(0)} vs ${f.toFixed(0)} without the passive`);
console.log(fails ? fails + " FAILED" : "all ok"); process.exit(fails ? 1 : 0);
