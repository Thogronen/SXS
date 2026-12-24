// Bit-for-bit parity: rule-driven engine (rules_baseline.json) vs the hand-written engine (js/engine.mjs), same data, same seeds.
import fs from "fs";
import * as A from "../js/engine.mjs";
import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const data = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json", "utf8"));
const variant = process.argv[2] || "baseline";
const rules = JSON.parse(fs.readFileSync(here + `out/rules_${variant}.json`, "utf8"));
const MA = A.buildModel(data), MB = B.buildModel(data, rules);
const ids = data.search.ids, I = n => ids[n];
const builds = [
  ["Blazing Fire Ring", "Fiery Star Trail", "Light of Dawn", "Wind's Delight"],
  ["Light of Dawn", "Flame Jet", "Wind's Delight", "Tempest Sphere"],
  ["Energy Burst", "Lightning Chain", "Cyclone", "Fireball"],
  ["Water Assault", "Ice Spike", "Frosty Nova", "Flickering Stars"],
  ["Iron Thorn", "Water Shot", "Cyclone", "Flame Jet"],
  ["Tempest Sphere", "Lightning Chain", "Energy Burst", "Fiery Star Trail"],
];
const charmSets = [
  ["Lightning Mystery", "Unstable Aura", "Elemental Mystery", "Mana Surge"],
  ["Raging Wildfire", "Elemental Harmony", "Wind's Shadow", "Curse Resonance"],
  ["Raging Wildfire", "Unstable Aura", "Wind's Shadow", "Lightning Mystery"],
  ["Heart of Flame", "Tough Soul", "Elemental Body", "Insight"],
  ["Curse Resonance", "Elemental Harmony", "Unstable Aura", "Void Bubble"],
  ["Gale Shield", "Mana Surge", "Raging Wildfire", "Wind's Shadow"],
];
let n = 0, bad = 0, worst = 0; const rows = [];
const t0 = Date.now();
for (const b of builds) for (const c of charmSets) for (const st of Object.keys(data.stages)) for (const seed of [101, 102, 103]) {
  const o = b.map(I), ch = c.map(I);
  const ra = A.runFight(MA, o, ch, st, seed, 12), rb = B.runFight(MB, o, ch, st, seed, 12);
  n++;
  const dv = Math.max(Math.abs(ra[0] - rb[0]) / Math.max(1, ra[0]), Math.abs(ra[1] - rb[1]) / Math.max(1, ra[1]));
  if (ra[0] !== rb[0] || ra[1] !== rb[1] || ra[2] !== rb[2]) { bad++; worst = Math.max(worst, dv); if (rows.length < 8) rows.push([b.join("+"), c.join("+"), st, seed, ra, rb]); }
}
console.log(`variant ${variant}: ${n} fights, ${n - bad} bit-identical, ${bad} differ, worst relative difference ${worst.toExponential(2)}  (${Date.now() - t0} ms)`);
for (const r of rows) console.log(JSON.stringify(r));
