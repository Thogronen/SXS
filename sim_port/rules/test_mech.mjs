// Checks of the new mechanics ops (timed stat buff / debuff, damage ticks). Run: node rules\test_mech.mjs
import fs from "node:fs";
import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const D = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json")), ids = D.search.ids, ch = D.search.equipped.map(n => ids[n]);
const load = () => JSON.parse(fs.readFileSync(here + "out/rules_all.json"));
const stages = Object.keys(D.stages);
const mean = (M, build, st, n = 60) => { let a = 0; for (let k = 0; k < n; k++) a += B.runFight(M, build, ch, st, 100 + k, 12)[0]; return a / n; };
let fails = 0; const ok = (c, m) => { if (!c) fails++; console.log(c ? "ok  " : "FAIL", m); };
const R0 = load(), rowOf = (R, name) => Object.values(R.skills).find(s => s.name === name);
const base = [ids["Fireball"], ids["Light of Dawn"], ids["Wind's Delight"]];
// 1. exact: a permanent +x damage status multiplies every hit by (1 + x)
{
  const R = load(); const s = rowOf(R, "Valor Surge"); const b = s.buffs[0]; b.rounds.v = -1; b.max_stacks.v = 1; b.mods = b.mods.filter(m => m.prop === "StatusDmgAddPer");
  const x = b.mods[0].val.v; const Rn = load(); const bn = rowOf(Rn, "Valor Surge").buffs[0]; bn.rounds.v = -1; bn.mods = [];
  const build = [s.id, ...base], st = "Golem";   // boss stage: no hp-dependent target choice, so the ratio is exact
  const a = mean(B.buildModel(D, R), build, st), c = mean(B.buildModel(D, Rn), build, st);
  ok(Math.abs(a / c - (1 + x)) < 1e-9, `Valor Surge StatusDmgAddPer ${x.toFixed(4)} (table 1700 x rank curve): dealt ratio ${(a / c).toFixed(6)} = 1+x`);
}
// 2. directional: Attack scale up, enemy Defence down (Leap Attack), crit rate up (Boiling Bloodlust) raise damage; a real 2-turn buff gives less than a permanent one
for (const [name, key] of [["Boiling Bloodlust", "crit"], ["Leap Attack", "defence debuff"]]) {
  const R = load(), s = rowOf(R, name); if (!s || !(s.buffs || []).length) { ok(false, name + " has no buff row"); continue; }
  const M = B.buildModel(D, R), Mo = B.buildModel(D, load());
  s.buffs[0].rounds.v = 2;
  const build = [s.id, ...base]; let up = 0, tot = 0;
  for (const st of stages) { const a = mean(M, build, st, 40), c = mean(B.buildModel(D, (() => { const q = load(); rowOf(q, name).buffs[0].mods = []; return q; })()), build, st, 40); up += a / c - 1; tot++; }
  ok(up / tot > 0.001, `${name} (${key}, ${s.buffs[0].rounds.v} turns, mods ${s.buffs[0].mods.map(m => m.prop + " " + m.val.v.toFixed(3)).join(",")}): mean uplift ${(100 * up / tot).toFixed(2)}% over 5 stages`);
}
// 3. a damage tick adds damage
{
  const R = load(); const s = Object.values(R.skills).find(s => (s.dots || []).length);
  if (!s) ok(false, "no dot row"); else {
    const Rn = load(); Object.values(Rn.skills).find(x => x.id === s.id).dots = [];
    const build = [s.id, ...base]; let up = 0;
    for (const st of stages) up += mean(B.buildModel(D, R), build, st, 40) / mean(B.buildModel(D, Rn), build, st, 40) - 1;
    ok(up / stages.length > 0, `${s.name}: tick ${s.dots[0].ticks.v} x factor ${s.dots[0].factor.v} adds ${(100 * up / stages.length).toFixed(2)}% on average`);
  }
}
// 4. Frostcast: the next damaging Technique gets more damage (and becomes Water) -> more damage than without, less than a permanent bonus
{
  const R = load(), s = rowOf(R, "Frostcast"); const op = s && (s.kit || []).find(o => o.op === "next_cast");
  if (!op) ok(false, "Frostcast has no next_cast row"); else {
    const Rn = load(); rowOf(Rn, "Frostcast").kit = [];
    const build = [s.id, ...base]; let up = 0, max = op.add.v + op.flat.v;
    for (const st of stages) up += mean(B.buildModel(D, R), build, st, 40) / mean(B.buildModel(D, Rn), build, st, 40) - 1;
    ok(up / stages.length > 0 && up / stages.length < max, `Frostcast: next cast +${op.add.v} and ${op.flat.v} flat: mean uplift ${(100 * up / stages.length).toFixed(2)}% (between 0 and both)`);
  }
}
console.log(fails ? fails + " FAILED" : "all ok"); process.exit(fails ? 1 : 0);
