// Bit-parity: Rust rules engine (rust/src/rules_engine.rs via the rules_parity binary) vs the JS rules engine (engine_rules.mjs), same rules file, same seeds.
//   node test_rust_parity.mjs baseline   -> the 540-fight matrix on rules_baseline.json
//   node test_rust_parity.mjs db         -> same matrix on rules_db.json
//   node test_rust_parity.mjs all        -> rules_all.json: every generated class skill in sliding 4-skill builds, 2 charm sets, 5 stages
//   node test_rust_parity.mjs kit        -> rules_surv.json: every Charm / Technique with a conditional mechanic (kit.py); arena: the same with arena rules on
//   node test_rust_parity.mjs stage      -> rules_surv.json: healing, shield and damage builds on every stage under every built stage-rule set (name@set)
//   node test_rust_parity.mjs fighter    -> one built character (use_fighter.py): its Techniques and Charms on every stage x 16 seeds; RULES_OUT=..\..\captures\fight SXS_SIM_DATA=..\..\captures\fight\data.json
//   node test_rust_parity.mjs mech       -> rules_all.json: builds with timed buffs, debuffs (defence, speed), damage ticks and generated passive procs, 5 stages x 3 seeds
import fs from "node:fs"; import { execFileSync } from "node:child_process";
import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const variant = process.argv[2] || "baseline", OUT = process.env.RULES_OUT ? process.env.RULES_OUT.replace(/\\/g, "/").replace(/\/?$/, "/") : here + "out/";      // RULES_OUT: rules files of another folder; RULES_PARITY_EXE: another build of the Rust binary
const simPath = process.env.SXS_SIM_DATA || here + (variant === "scen" ? "../data/sxs_sim_scen.json" : "../data/sxs_sim.json"), rulesPath = variant === "scen" ? here + "out_scen/rules_surv.json" : OUT + `rules_${{ mech: "all", pet: "all", kit: "surv", arena: "surv", stage: "surv", effects: "surv", fighter: "surv" }[variant] || variant}.json`;       // scen: survival variant on the scenario stages (export_data.py --scen, then SXS_SIM_DATA=.. RULES_OUT=out_scen extract_rules.py)
const data = JSON.parse(fs.readFileSync(simPath, "utf8")), rules = JSON.parse(fs.readFileSync(rulesPath, "utf8"));
const ids = data.search.ids, I = n => ids[n]; const stages = Object.keys(data.stages);
const cases = [];
if (variant === "effects") {          // every carry-in effect (dish, blessing, curse) once, then legal sets of them, in stage types where it works and where it does not
  const nm = n => Object.values(rules.skills).find(x => x.name === n).id;
  const build = ["Frosty Nova", "Ice Spike", "Iron Thorn", "Fireball"].map(nm), charms = data.search.equipped.map(I), all = Object.keys(rules.effects).map(Number), types = ["Main", "DailyDungeon", "Arena", "MapNormalMonster", "SecretArea", ""];
  all.forEach((e, i) => cases.push({ build, charms, stage: stages[i % stages.length], seed: 101, turns: 16, effects: [e], stageType: types[i % types.length] || undefined }));
  for (let i = 0; i < all.length; i += 3) for (const st of stages) cases.push({ build, charms, stage: st, seed: 102, turns: 16, effects: [all[i], all[(i + 41) % all.length], all[(i + 97) % all.length]], stageType: "Main", ...(i % 2 ? { suppression: 1.1 } : {}) });
} else if (variant === "fighter") {
  for (const st of stages) for (let seed = 101; seed <= 116; seed++) cases.push({ build: data.fighter.techniques, charms: data.fighter.charms, stage: st, seed, turns: 16 });
} else if (variant === "surv" || variant === "scen" || variant === "stage") {
  const nm = n => Object.values(rules.skills).find(x => x.name === n).id;      // monsters hit the player: break skills (self-cast on break), controls, plus ordinary builds, all stages
  const builds = [["Frosty Nova","Ice Spike","Iron Thorn","Fireball"],["Rime Shackle","Frostfall Assault","Frosty Nova","Wind's Delight"],["Boiling Bloodlust","Leap Attack","Mana Blast","Fireball"],["Valor Surge","Glacial Song","Wind Blade Spiral","Light of Dawn"],["Guardian Ring","Desperate Protection","Frost Protection","Frosty Nova"],["Guardian Ring","Ice Spike","Iron Thorn","Fireball"],["Healing Touch","Frosty Nova","Ice Spike","Iron Thorn"],["Radiant Restoration","Healing Radiance","Frosty Nova","Fireball"]].map(b => b.map(nm));
  const cid = n => Object.values(rules.charms).find(x => x.name === n).id;
  const sets = [data.search.equipped.map(I), [I("Raging Wildfire"), I("Elemental Harmony"), I("Wind's Shadow"), I("Curse Resonance")],
    ["Source of Vitality", "Frost Guard", "Shadow Stealth", "Holy Restoration"].map(cid),      // heal passives: turn start / idle turn / every 3rd turn / Light casts
    ["Indomitable Will", "Rejuvenating Elixir", "Elixir Mastery", "Holy Recuperation"].map(cid), ["Potential Rebirth", "Indomitable Will", data.search.ids["Raging Wildfire"], data.search.ids["Elemental Harmony"]]];      // HP floors, potions, idle heal
  if (variant === "stage") {          // builds that summon units, so the units' own stage status is exercised
    const su = Object.values(rules.skills).filter(s => s.units).map(s => s.id), fill = builds[0];
    for (let i = 0; i < su.length; i += 2) builds.push([...new Set([su[i], su[i + 1] ?? su[0], ...fill])].slice(0, 4));
  }
  const under = Object.entries(rules.stage_sets || {}).filter(([, e]) => !e.unsupported).flatMap(([k]) => stages.map(s => s + "@" + k));
  for (const b of builds) for (const c of sets) for (const st of (variant === "stage" ? under : stages)) for (const seed of (variant === "scen" ? [101, 102] : variant === "stage" ? [101] : [101, 102, 103, 104])) cases.push({ build: b, charms: c, stage: st, seed, turns: 16 });
} else if (variant === "kit" || variant === "arena") {      // every Charm with a kit op and every Technique with a kit op, counterattack, slices, precast or chain, each inside a build that sets it off (Light and Water hits, shields, taunt, Charge); arena: the same under arena rules
  const K = Object.values(rules.charms).filter(c => c.kit).map(c => c.id), T = Object.values(rules.skills).filter(s => s.kit || s.counter || s.slices || s.precast || s.zero_cd || s.shields).map(s => s.id), base = [10082, 10049, 10163, 10137].filter(i => rules.skills[i]);
  const fill = (a, pool) => { const o = [...a]; for (const x of pool) if (o.length < 4 && !o.includes(x)) o.push(x); return o; };
  K.forEach((c, i) => { for (const st of stages) cases.push({ build: i % 2 ? base : fill([10136, 10032], base), charms: [c, K[(i + 7) % K.length], K[(i + 13) % K.length], K[(i + 22) % K.length]], stage: st, seed: 101 + i % 3, turns: 14 }); });
  T.forEach((t, i) => { for (const st of stages) cases.push({ build: fill([t, T[(i + 5) % T.length]], base), charms: [K[i % K.length], K[(i + 3) % K.length], 10612, 10540], stage: st, seed: 101 + i % 3, turns: 14 }); });
  if (variant === "arena") cases.forEach((c, i) => { c.arena = true; if (i % 3 === 0) c.suppression = 1.1; });
} else if (variant === "pet") {       // pet assist (Kels): switched on for every case; rules_all.json carries the pet row
  const builds = [["Blazing Fire Ring","Fiery Star Trail","Light of Dawn","Wind's Delight"],["Light of Dawn","Flame Jet","Wind's Delight","Tempest Sphere"],["Energy Burst","Lightning Chain","Cyclone","Fireball"],["Frosty Nova","Ice Spike","Iron Thorn","Fireball"]].map(b => b.map(n => ids[n]));
  for (const b of builds) for (const c of [data.search.equipped.map(I), ["Raging Wildfire","Elemental Harmony","Wind's Shadow","Curse Resonance"].map(I)]) for (const st of stages) for (const seed of [101, 102, 103]) cases.push({ build: b, charms: c, stage: st, seed, turns: 12, pet: true });
} else if (variant === "break") {
  const nm = n => Object.values(rules.skills).find(x => x.name === n).id;      // break skills against the bar monsters (Golem, Geocrusher, Polyhedral Sun, Rider)
  const builds = [["Frosty Nova","Ice Spike","Iron Thorn","Fireball"],["Frost Thorn","Frigid Spike","Chaos Rune","Light of Dawn"],["Rime Shackle","Frostfall Assault","Frosty Nova","Wind's Delight"]].map(b => b.map(nm));
  for (const b of builds) for (const c of [data.search.equipped.map(I)]) for (const st of stages) for (const seed of [101, 102, 103, 104]) cases.push({ build: b, charms: c, stage: st, seed, turns: 12 });
} else if (variant === "mech") {
  const nm = n => Object.values(rules.skills).find(x => x.name === n).id;
  const builds = [["Boiling Bloodlust","Leap Attack","Mana Blast","Fireball"],["Valor Surge","Glacial Song","Wind Blade Spiral","Light of Dawn"],["Desperate Shadow","Air Break","Abyssal Hand","Wind's Delight"],["Gale Plume","Eclipse Burst","Darkveil Formation","Cyclone"],["Valor Surge","Boiling Bloodlust","Void Assault","Lightning Chain"]].map(b => b.map(nm));
  const gen = Object.values(rules.charms).filter(c => c.generated && c.triggers.length).map(c => c.id);
  const sets = [data.search.equipped.map(I), gen.slice(0, 4), [gen[0], gen[5], I("Raging Wildfire"), I("Elemental Harmony")]];
  for (const b of builds) for (const c of sets) for (const st of stages) for (const seed of [101, 102, 103]) cases.push({ build: b, charms: c, stage: st, seed, turns: 12 });
} else if (variant !== "all") {
  const builds = [["Blazing Fire Ring","Fiery Star Trail","Light of Dawn","Wind's Delight"],["Light of Dawn","Flame Jet","Wind's Delight","Tempest Sphere"],["Energy Burst","Lightning Chain","Cyclone","Fireball"],["Water Assault","Ice Spike","Frosty Nova","Flickering Stars"],["Iron Thorn","Water Shot","Cyclone","Flame Jet"],["Tempest Sphere","Lightning Chain","Energy Burst","Fiery Star Trail"]];
  const sets = [["Lightning Mystery","Unstable Aura","Elemental Mystery","Mana Surge"],["Raging Wildfire","Elemental Harmony","Wind's Shadow","Curse Resonance"],["Raging Wildfire","Unstable Aura","Wind's Shadow","Lightning Mystery"],["Heart of Flame","Tough Soul","Elemental Body","Insight"],["Curse Resonance","Elemental Harmony","Unstable Aura","Void Bubble"],["Gale Shield","Mana Surge","Raging Wildfire","Wind's Shadow"]];
  for (const b of builds) for (const c of sets) for (const st of stages) for (const seed of [101, 102, 103]) cases.push({ build: b.map(I), charms: c.map(I), stage: st, seed, turns: 12 });
} else {
  const sk = Object.keys(rules.skills).map(Number), n = sk.length;
  const sets = [data.search.equipped.map(I), ["Raging Wildfire","Elemental Harmony","Wind's Shadow","Curse Resonance"].map(I)];
  for (let i = 0; i < n; i++) for (const ch of sets) for (const st of stages) cases.push({ build: [0, 1, 2, 3].map(k => sk[(i + k) % n]), charms: ch, stage: st, seed: 101 + (i % 3), turns: 12 });
}
const casesPath = OUT + `cases_${variant}.json`; fs.writeFileSync(casesPath, JSON.stringify(cases));
const M = B.buildModel(data, rules, { arena: variant === "arena" });
const t0 = Date.now(); const js = cases.map(c => B.runFight(M, c.build, c.charms, c.stage, c.seed, c.turns, { ...(c.pet ? { pet: true } : {}), ...(c.suppression ? { suppressionMult: c.suppression } : {}), ...(c.effects ? { effects: c.effects, stageType: c.stageType } : {}) })); const tj = Date.now() - t0;
const exe = process.env.RULES_PARITY_EXE || here + "../rust/target/release/rules_parity.exe";
const t1 = Date.now(); const out = execFileSync(exe, [simPath, rulesPath, casesPath], { maxBuffer: 1 << 28 }).toString().trim().split("\n"); const tr = Date.now() - t1;
let bad = 0, worst = 0; const rows = [];
cases.forEach((c, i) => {
  const v = out[i].split(" ").map(Number), [a, b, m, h, dt, tk] = v, kill = v[v.length - 1], j = js[i];
  if (a !== j[0] || b !== j[1] || m !== j[2] || kill !== j.kill || (j.length > 3 && (h !== j[3] || dt !== j[4] || tk !== j[5]))) { bad++; worst = Math.max(worst, Math.abs(a - j[0]) / Math.max(1, j[0])); if (rows.length < 6) rows.push([c.build, c.charms, c.stage, c.seed, j, [a, b, m]]); }
});
console.log(`variant ${variant}: ${cases.length} fights, ${cases.length - bad} bit-identical (Rust vs JS rules engine), ${bad} differ, worst relative ${worst.toExponential(2)}; JS ${tj} ms, Rust ${tr} ms incl. start-up`);
for (const r of rows) console.log(JSON.stringify(r));
if (bad) process.exitCode = 1;
