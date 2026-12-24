// Resilience bar: control skills (BreakResilience) drain the bar, control lands once it is broken, the break hurts the monster. Run: node rules\test_break.mjs
import fs from "node:fs";
import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const D = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json")), ids = D.search.ids, ch = D.search.equipped.map(n => ids[n]);
const load = () => JSON.parse(fs.readFileSync(here + "out/rules_break.json"));       // the break model is off in rules_all.json by default
let fails = 0; const ok = (c, m) => { if (!c) fails++; console.log(c ? "ok  " : "FAIL", m); };
const R = load(), Rn = load(); Rn.monster_resil = {};
const M = B.buildModel(D, R), Mn = B.buildModel(D, Rn);
const mean = (M, b, st, rounds, n = 60) => { let a = 0; for (let k = 0; k < n; k++) a += B.runFight(M, b, ch, st, 100 + k, rounds)[0]; return a / n; };
const sk = n => Object.values(R.skills).find(s => s.name === n);
ok(["Ice Spike", "Frosty Nova", "Frost Thorn", "Iron Thorn"].every(n => sk(n) && sk(n).break), "break values on Ice Spike, Frosty Nova, Frost Thorn, Iron Thorn: " + ["Ice Spike", "Frosty Nova", "Frost Thorn", "Iron Thorn"].map(n => sk(n).break.v).join("/"));
ok(R.monster_resil["Golem"].reset_round.v === 2 && Math.abs(R.monster_resil["Golem"].hp_pct.v - .05) < 1e-12, "Golem bar: break hurts 5% of its max HP (cap 100% of ATK), refills after 2 of its turns");
for (const bn of [["Ice Spike", "Fireball", "Wind's Delight"], ["Frosty Nova", "Fireball", "Wind's Delight"]]) {
  const b = bn.map(x => ids[x]);
  for (const st of ["Golem", "Geocrusher", "farm rider pack"]) {
    const a = mean(M, b, st, 12), c = mean(Mn, b, st, 12);
    ok(a >= c * 0.999, `${bn[0]} on ${st}: with the bar ${a.toFixed(0)} vs bar never breaks ${c.toFixed(0)} (${(100 * (a / c - 1)).toFixed(2)}%)`);
  }
}
// calibration against the in-game observation (Frosty Nova, bar 120: 3 hits ~45-50%, the 7th hit breaks)
{ const d = Math.trunc(Math.max(1, sk("Frosty Nova").break.v)); const hits = Math.ceil(120 / d);
  ok(hits === 7 && 3 * d / 120 > .4 && 3 * d / 120 < .5, `Frosty Nova drain ${d}/hit: 3 hits = ${(300 * d / 120).toFixed(1)}% of a 120 bar, breaks on hit ${hits} (observed: ~45-50%, 7)`); }
// a build without break skills must not change on a stage whose monsters have no bar
const nb = ["Fireball", "Wind's Delight", "Lightning Chain"].map(x => ids[x]);
ok(Math.abs(mean(M, nb, "farm wolves", 12) / mean(Mn, nb, "farm wolves", 12) - 1) < 1e-12, "no break skill, no bar on the stage: unchanged");
ok(Math.abs(mean(M, nb, "Golem", 12) / mean(Mn, nb, "Golem", 12) - 1) < 1e-12, "no break skill on a bar boss: unchanged");
console.log(fails ? fails + " FAILED" : "all ok"); process.exit(fails ? 1 : 0);
