// survival checks (rules_surv.json): monsters hit the player, HP drops, deaths are recorded; every other variant is unchanged. Expected values, NOT verified against the game.
import fs from "fs"; import * as E from "./engine_rules.mjs";
const data = JSON.parse(fs.readFileSync("../data/sxs_sim.json", "utf8")), rules = JSON.parse(fs.readFileSync("out/rules_surv.json", "utf8")), brk = JSON.parse(fs.readFileSync("out/rules_break.json", "utf8"));
const M = E.buildModel(data, rules), B = E.buildModel(data, brk);
let bad = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) bad++; };
const nm = n => Object.values(rules.skills).find(x => x.name === n).id;
const order = ["Frosty Nova", "Ice Spike", "Iron Thorn", "Fireball"].map(nm), charms = data.search.equipped.map(n => data.search.ids[n]);
ok(M.surv && !B.surv && Object.keys(M.mskills).length >= 20, "survival model on in rules_surv.json (" + Object.keys(M.mskills).length + " monster skills), off in rules_break.json");
const maxHp = E.runFight(M, order, charms, "Golem", 1, 0)[3];      // no turns: HP = max HP with the equipped charms
for (const st of Object.keys(data.stages)) {
  const a = E.runFight(M, order, charms, st, 101, 16), b = E.runFight(B, order, charms, st, 101, 16);
  ok(a.length === 6 && b.length === 3, st + ": survival adds 3 numbers (HP left, death turn, damage taken); other variants keep 3");
  ok(a[5] > 0, st + ": the player takes damage (" + Math.round(a[5]) + ")");
  ok(Math.abs(a[3] - Math.max(0, maxHp - a[5])) < 1e-6 && (a[4] === 0) === (a[3] > 0), st + ": HP left " + Math.round(a[3]) + " = max HP " + Math.round(maxHp) + " - taken, death turn " + a[4] + " only when HP is 0");
  ok(a[0] <= b[0] + 1e-6, st + ": dealt " + Math.round(a[0]) + " <= " + Math.round(b[0]) + " (a dead player stops casting; monster attacks add no damage to the monsters)");
}
for (const st of ["Golem", "Geocrusher"]) {       // a shield skill in the build lowers the damage the player takes
  const withS = E.runFight(M, ["Frosty Nova", "Ice Spike", "Iron Thorn", "Guardian Ring"].map(nm), charms, st, 101, 6), without = E.runFight(M, ["Frosty Nova", "Ice Spike", "Iron Thorn", "Fireball"].map(nm), charms, st, 101, 6);
  ok(withS[5] < without[5], st + ": Guardian Ring in the build: damage taken " + Math.round(withS[5]) + " < " + Math.round(without[5]) + " with Fireball instead");
}
{       // a heal skill: casts only below full HP, amount = (MaxHp x SkillCureByHp + SkillFixedCure) x (1 + CureAdd) from the tables
  const hs = rules.skills[nm("Healing Touch")].heal, cv = rules.curves[String(rules.skills[nm("Healing Touch")].rank_curve.v)], rk = String(rules.skills[nm("Healing Touch")].rank.v);
  const A = M.data.player.stats, amt = Math.trunc((maxHp * hs.by_hp.v * cv[rk].SkillCureByHp / 10000 + hs.fixed.v * cv[rk].SkillFixedCure / 10000 * rules.curves["1801"]["38"].SkillFixedCure) * (1 + 0.234));
  ok(amt > 0 && A.CureAddPercent === 0.234, "Healing Touch: one heal = " + amt + " HP (" + (100 * amt / maxHp).toFixed(1) + "% of max HP)");
  for (const st of ["Golem", "farm wolves"]) {
    const h = E.runFight(M, ["Healing Touch", "Frosty Nova", "Ice Spike", "Iron Thorn"].map(nm), charms, st, 101, 16), healed = h[3] - (maxHp - h[5]);
    ok(h[5] > 0 && (h[4] > 0 ? healed >= 0 : (healed > 0 && healed <= 16 * amt + 1e-6)), st + ": heal build: HP left " + Math.round(h[3]) + ", taken " + Math.round(h[5]) + ", healed about " + Math.round(healed) + " (<= 16 casts x " + amt + ")");
  }
  const full = E.runFight(M, ["Healing Touch", "Frosty Nova"].map(nm), charms, "Golem", 101, 0);
  ok(full[3] === maxHp, "no turns: a heal skill never casts at full HP");
}
{       // heal passives (when = item text, how much = table): they change the survival result in the stated direction
  const cid = n => Object.values(rules.charms).find(x => x.name === n).id, run = (extra, st, t = 16) => E.runFight(M, order, charms.concat(extra.map(cid)), st, 101, t);   // 6 turns where the check needs the player still alive
  const base = run([], "Golem", 6), sov = run(["Source of Vitality"], "Golem", 6), iw = run(["Indomitable Will"], "farm wolves"), w0 = run([], "farm wolves");
  ok(sov[3] > base[3] || sov[4] === 0 && base[4] > 0, "Source of Vitality: heals every turn start: HP left " + Math.round(sov[3]) + " (death turn " + sov[4] + ") vs " + Math.round(base[3]) + " (death turn " + base[4] + ")");
  ok(w0[4] > 0 && (iw[4] === 0 || iw[4] > w0[4] || iw[5] > w0[5]), "Indomitable Will: survives the first lethal hit at 1 HP: death turn " + iw[4] + " vs " + w0[4] + " without; taken " + Math.round(iw[5]) + " vs " + Math.round(w0[5]));
  const two = run(["Potential Rebirth", "Indomitable Will"], "farm wolves");
  ok(two[5] >= iw[5] - 1e-6, "two HP floors take at least as much damage before dying as one (" + Math.round(two[5]) + " >= " + Math.round(iw[5]) + ")");
  const el = run(["Rejuvenating Elixir"], "Golem", 6), el2 = run(["Rejuvenating Elixir", "Elixir Mastery"], "Golem", 6);
  ok(el[3] > base[3] && el2[3] >= el[3] - 1e-6, "potions heal below 50% HP; Elixir Mastery brews faster and heals +50%: HP left " + Math.round(base[3]) + " -> " + Math.round(el[3]) + " -> " + Math.round(el2[3]));
}
const x = E.runFight(M, order, charms, "farm wolves", 101, 16), y = E.runFight(M, order, charms, "farm wolves", 101, 16);
ok(JSON.stringify(x) === JSON.stringify(y), "deterministic for a seed");
console.log(bad ? bad + " failed" : "all ok"); process.exit(bad ? 1 : 0);
