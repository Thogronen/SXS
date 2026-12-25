// scenario stages (sxs_sim_scen.json, rules_surv built with SXS_SIM_DATA / RULES_OUT=out_scen): every stage runs, numbers are finite, monster statuses on the player change the damage taken. Expected values, NOT verified against the game.
import { execFileSync } from "node:child_process";
import fs from "fs"; import * as E from "./engine_rules.mjs";
const data = JSON.parse(fs.readFileSync("../data/sxs_sim_scen.json", "utf8")), rules = JSON.parse(fs.readFileSync("out_scen/rules_surv.json", "utf8"));
const M = E.buildModel(data, rules);
let bad = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) bad++; };
const nm = n => Object.values(rules.skills).find(x => x.name === n).id;
const order = ["Frosty Nova", "Ice Spike", "Iron Thorn", "Fireball"].map(nm), charms = data.search.equipped.map(n => data.search.ids[n]);
const stages = Object.keys(data.stages);
ok(stages.length >= 24, stages.length + " stages: " + stages.filter(s => /^(pack|boss|shield):/.test(s)).length + " scenario stages on top of the 5 original");
for (const st of stages) {
  const r = E.runFight(M, order, charms, st, 101, 16);
  ok(r.length === 6 && r.every(Number.isFinite) && r[0] > 0 && r[5] > 0, st + ": finite (dealt " + Math.round(r[0]) + ", taken " + Math.round(r[5]) + ", death turn " + r[4] + ")");
}
{       // a monster skill that puts a status on the player (Hornbreaker, Defence debuff) raises the damage taken
  const R2 = JSON.parse(JSON.stringify(rules)); delete R2.monster_skills["14139"].buffs;
  const M2 = E.buildModel(data, R2), st = "pack: Scorpion + Fire Gem Bull";
  const a = [101, 102, 103, 104].map(s => E.runFight(M, order, charms, st, s, 6)[5]), b = [101, 102, 103, 104].map(s => E.runFight(M2, order, charms, st, s, 6)[5]);
  const ma = a.reduce((x, y) => x + y) / 4, mb = b.reduce((x, y) => x + y) / 4;
  ok(rules.monster_skills["14139"].buffs.some(x => x.target !== "self") && ma > mb, "Hornbreaker's Defence debuff on the player: mean damage taken " + Math.round(ma) + " > " + Math.round(mb) + " without it");
}
{       // Blight Armor: less damage while the player carries a debuff (Hornbreaker's); nothing changes where no enemy puts one on the player; Rust plays the same fights
  const id = 10657, row = { ...rules.charms[id] }; delete row.kit; const M0 = E.buildModel(data, { ...rules, charms: { ...rules.charms, [id]: row } });
  const cases = [], run = (X, st) => [101, 102, 103, 104].map(s => { const r = E.runFight(X, order, [id], st, s, 4); if (X === M) cases.push({ c: { build: order, charms: [id], stage: st, seed: s, turns: 4 }, r }); return r[5]; }).reduce((x, y) => x + y) / 4;
  const st = "pack: Scorpion + Fire Gem Bull", a = run(M, st), b = run(M0, st), g = run(M, "Golem"), h = run(M0, "Golem");
  ok(a < b, "Blight Armor: mean damage taken " + Math.round(a) + " < " + Math.round(b) + " without it");
  ok(g === h, "Blight Armor: changes nothing against enemies that put no debuff on the player");
  const exe = process.env.RULES_PARITY_EXE || "../rust/target/release/rules_parity.exe", dir = fs.mkdtempSync((process.env.TEMP || "/tmp") + "/scen-");
  fs.writeFileSync(dir + "/cases.json", JSON.stringify(cases.map(x => x.c)));
  const out = execFileSync(exe, ["../data/sxs_sim_scen.json", "out_scen/rules_surv.json", dir + "/cases.json"], { maxBuffer: 1 << 26 }).toString().trim().split("\n").map(l => l.split(" ").map(Number)); fs.rmSync(dir, { recursive: true });
  ok(out.length === cases.length && cases.every((x, i) => x.r.kill === out[i].at(-1) && x.r.every((v, j) => v === out[i][j])), "Rust: the " + cases.length + " Blight Armor fights are identical");
}
{       // Soul Protection (a won fight gives the shield's health back) and Potential Rebirth (removes what can be removed); Rust plays the same fights
  const runRust = (sim, list) => { const dir = fs.mkdtempSync((process.env.TEMP || "/tmp") + "/scen-"); fs.writeFileSync(dir + "/sim.json", JSON.stringify(sim)); fs.writeFileSync(dir + "/cases.json", JSON.stringify(list.map(x => x.c)));
    const out = execFileSync(process.env.RULES_PARITY_EXE || "../rust/target/release/rules_parity.exe", [dir + "/sim.json", "out_scen/rules_surv.json", dir + "/cases.json"], { maxBuffer: 1 << 26 }).toString().trim().split("\n").map(l => l.split(" ").map(Number)); fs.rmSync(dir, { recursive: true });
    return out.length === list.length && list.every((x, i) => x.r.kill === out[i].at(-1) && x.r.every((v, j) => v === out[i][j])); };
  const weak = structuredClone(data); for (const k of weak.stages.Golem.kinds) k.stats.MaxHp /= 1000;          // a fight that is surely won
  const R2 = JSON.parse(JSON.stringify(rules)); for (const o of R2.charms[10575].kit) delete o.back;
  const A = E.buildModel(weak, rules), B = E.buildModel(weak, R2), cases = [];
  const c = { build: order, charms: [10575], stage: "Golem", seed: 101, turns: 6 }, a = E.runFight(A, c.build, c.charms, c.stage, c.seed, c.turns), b = E.runFight(B, c.build, c.charms, c.stage, c.seed, c.turns); cases.push({ c, r: a });
  ok(a[3] > b[3] && a[0] === b[0], "Soul Protection: HP left after a won fight " + Math.round(a[3]) + " > " + Math.round(b[3]) + " without the give-back");
  ok(runRust(weak, cases), "Rust: the Soul Protection fight is identical");
  const R3 = JSON.parse(JSON.stringify(rules)); for (const h of R3.charms[10581].heals) delete h.purge;
  const C = E.buildModel(data, R3), pk = [], st = "pack: Scorpion + Fire Gem Bull"; let diff = 0;
  for (let s = 101; s <= 140; s++) { const k = { build: order, charms: [10581], stage: st, seed: s, turns: 16 }, x = E.runFight(M, k.build, k.charms, st, s, 16), y = E.runFight(C, k.build, k.charms, st, s, 16); pk.push({ c: k, r: x }); if (x.some((v, i) => v !== y[i])) diff++; }
  ok(diff > 0, "Potential Rebirth: removing effects changes " + diff + " of 40 fights");
  ok(runRust(data, pk), "Rust: the 40 Potential Rebirth fights are identical");
}
{       // pretend teammate (off by default), First Light without a shield, Decoy Clone drawing the caster's hits; Rust plays the same fights
  const P = E.buildModel(data, rules, { ally: true }), st = "pack: Scorpion + Fire Gem Bull", cases = [];
  const run = (X, b, c, stage, s, ally) => { const r = E.runFight(X, b, c, stage, s, 16); cases.push({ c: { build: b, charms: c, stage, seed: s, turns: 16, ...(ally ? { ally: true } : {}) }, r }); return r; };
  const seeds = [101, 102, 103, 104, 105, 106, 107, 108], mean = (l, i) => l.reduce((x, y) => x + y[i], 0) / l.length;
  const none = seeds.map(s => run(P, order, [], st, s, true)), solo = seeds.map(s => E.runFight(M, order, [10580, 10661, 10531], st, s, 16)), bare = seeds.map(s => E.runFight(M, order, [], st, s, 16));
  ok(solo.every((r, i) => r.length === 6 && r[0] === bare[i][0] && r[5] === bare[i][5]), "teammate switch off: the three ally Charms change nothing");
  for (const [id, label, better] of [[10580, "Oath of Vigil", (r) => mean(r, 6) > mean(none, 6) && r.some((x, i) => x[4] !== none[i][4] || x[3] < none[i][3])], [10661, "Covenant Aegis", (r) => mean(r, 6) >= mean(none, 6) && mean(r, 5) > mean(none, 5)], [10531, "Resurrection", (r) => mean(r, 6) > mean(none, 6)]]) {
    const r = seeds.map(s => run(P, order, [id], st, s, true));
    ok(better(r), label + " with the teammate: teammate HP " + Math.round(mean(none, 6)) + " -> " + Math.round(mean(r, 6)) + ", own damage taken " + Math.round(mean(none, 5)) + " -> " + Math.round(mean(r, 5)) + ", mean death turn " + mean(none, 4) + " -> " + mean(r, 4) + " (0 = alive)");
  }
  for (const nameIt of ["First Light", "Decoy Clone"]) { const b = [nm(nameIt), ...order.slice(0, 3)]; const r = run(M, b, [], st, 101, false); ok(r.every(Number.isFinite), nameIt + " in the first slot: dealt " + Math.round(r[0])); seeds.forEach(s => run(M, b, [], st, s, false)); }
  const dir = fs.mkdtempSync((process.env.TEMP || "/tmp") + "/scen-"); fs.writeFileSync(dir + "/cases.json", JSON.stringify(cases.map(x => x.c)));
  const out = execFileSync(process.env.RULES_PARITY_EXE || "../rust/target/release/rules_parity.exe", ["../data/sxs_sim_scen.json", "out_scen/rules_surv.json", dir + "/cases.json"], { maxBuffer: 1 << 26 }).toString().trim().split("\n").map(l => l.split(" ").map(Number)); fs.rmSync(dir, { recursive: true });
  const off = cases.filter((x, i) => x.r.length + 1 !== out[i].length || x.r.kill !== out[i].at(-1) || x.r.some((v, j) => v !== out[i][j]));
  ok(!off.length, "Rust: " + (cases.length - off.length) + " of " + cases.length + " of these fights identical" + (off.length ? " (first differing: " + JSON.stringify(off[0].c) + ")" : ""));
}
console.log(bad ? bad + " failed" : "all ok"); process.exit(bad ? 1 : 0);
