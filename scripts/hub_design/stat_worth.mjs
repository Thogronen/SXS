// What each stat is worth to each class line on every island, on the fight engine. Inputs: python stat_data.py (run it first).
//   node stat_worth.mjs            -> stat_worth.json (10 rounds, kept-up gear; read by people_data.py) and stat_data\detail.json (all cases)
//   node stat_worth.mjs styles     -> stat_data\styles.json (other play styles, islands 2, 4, 7)
//   node stat_worth.mjs turns      -> stat_data\turns.json (what each turn count is worth: the speed steps)
// One entry = how much better a fight goes (%) with 10% more ATK/HP/DEF/SPD, or +5 points of a rate. A rating (mastery, effect hit / resist) gets +5% of its base value.
// "Better" = damage done in the round limit, halved if you die. Averaged over many slightly different characters and foe strengths.
// A round is the measured fight-wide round (facts RT003-RT006), counted by the engine. Assumed: the gear states below. Stages that count your own turns (RT001) are not this case.
import fs from "node:fs"; import os from "node:os"; import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads"; import { fileURLToPath } from "node:url";
import { buildModel, runFight } from "../../sim_port/rules/engine_rules.mjs"; import { makeScore, recommend } from "../../sim_port/rules/search_rules.mjs";
const HERE = fileURLToPath(new URL(".", import.meta.url)), rd = f => JSON.parse(fs.readFileSync(f, "utf8"));
const LINES = ["Shushi", "Xianzhe", "Huwei", "Doushi"], EL = ["Wind", "Water", "Fire", "Light", "Dark"];
const GROUPS = { boss: ["Golem", "boss: Sylvanwolf Chieftain", "boss: Spider Queen", "boss: Chaos Hound", "boss: Yamata no Orochi"], packs: ["farm wolves", "farm rider pack", "slime boss pack", "pack: Rockwolf pair", "pack: Feywolf riders"], arena: ["boss: Fallen Hero", "shield: Shielded Wolf Warrior"] };
const PT = k => [k, 0.05], RT = (k, b) => [k, 0.05, b];
const T = { ATK: ["Attack", 1.1, "x"], HP: ["MaxHp", 1.1, "x"], DEF: ["Defence", 1.1, "x"], SPD: ["Speed", 1.1, "x"], dmgAdd: PT("DmgAddPercent"), dmgRed: PT("DmgReducePercent"), crit: PT("CritRatePercent"), critPow: PT("CritPowerPercent"),
  critRes: PT("CritAvoidPercent"), block: PT("BlockPercent"), pierce: PT("BlockAvoidPercent"), blockPow: PT("BlockValuePercent"), cure: PT("CureAddPercent"),
  EM: RT("ElementMaster", "BaseElementMaster"), KM: RT("KongFuMaster", "BaseKongFuMaster"), ER: RT("ElementResistance", "BaseElementResistance"), KR: RT("KongFuResistance", "BaseKongFuResistance"),
  effRate: RT("EffectRate", "BaseEffectRate"), effRes: RT("EffectDodge", "BaseEffectDodge") };
const median = a => { const s = [...a].sort((x, y) => x - y); return (s[(s.length - 1) >> 1] + s[s.length >> 1]) / 2; };
const rnd = seed => { let x = (seed * 7919 + 13) % 2147483647; return () => (x = (x * 48271) % 2147483647) / 2147483647; };

// one character (class, island, gear state, small random differences) and the test monsters wearing that island's secondary stats
function world(W, j, jit, hard) {
  const { sim, prof, stages } = W, isl = prof.islands[j.i], C = prof.classes[`${j.i}|${j.c}`], mage = prof.classes["0|Shushi"].main, d = { ...sim, player: structuredClone(sim.player), stages: {} }, P = d.player.stats;
  for (const k of ["DamageAdd", "DamageReduce"]) { const m = EL.reduce((a, e) => a + P[e + k], 0) / 5; for (const e of EL) P[e + k] = m; }
  P.KongFuMaster = P.ElementMaster; P.BlockAvoidPercent = 0;      // the sheet is a Mage's: its Accuracy and main-stat bonus are replaced by this class's
  P.BlockValuePercent += 1;      // every sub-rank gives +100% block strength; the exported sheet lacks it
  for (const [k, v] of Object.entries(C.main)) P[k] *= (1 + v) / (1 + mage[k]);
  for (const [k, v] of Object.entries(C.add)) P[k] = (P[k] || 0) + v;
  if (j.gear === "kept") {      // assumed: gear has kept up with the monsters, about half way to countering each thing they have
    const m = isl.pct, r = isl.ratio; P.CritRatePercent += m.CritAvoidPercent; P.BlockPercent += m.BlockAvoidPercent; P.BlockAvoidPercent += m.BlockPercent / 2; P.CritAvoidPercent += m.CritRatePercent / 2;
    for (const [mine, theirs] of [["ElementMaster", "ElementResistance"], ["ElementResistance", "ElementMaster"], ["KongFuMaster", "KongFuResistance"], ["KongFuResistance", "KongFuMaster"], ["EffectRate", "EffectDodge"], ["EffectDodge", "EffectRate"]]) P[mine] = (P[mine] || 0) + 0.5 * r[theirs] * P["Base" + mine];
  }
  ["Attack", "MaxHp", "Defence", "Speed"].forEach((k, i) => (P[k] *= jit[i]));
  for (const s of stages) {
    const S = structuredClone(sim.stages[s]); S.level = d.player.level;
    for (const k of S.kinds) {
      const m = k.stats; for (const [n, v] of Object.entries(isl.pct)) m[n] = v;
      for (const [n, v] of Object.entries(isl.ratio)) { const base = n.endsWith("DamageAdd") ? "BaseElementReduce" : n.endsWith("DamageReduce") ? "BaseElementAdd" : "Base" + n; m[n] = v * m[base]; }
      m.RankScale = d.player.rank_scale; m.Attack *= hard; m.MaxHp *= hard;
    }
    d.stages[s] = S;
  }
  return d;
}
if (!isMainThread) {
  const { sim, prof, rules } = workerData;
  parentPort.on("message", j => {
    const r = rnd(j.seed * 31 + j.i), stages = GROUPS[j.g], W = { sim, prof, stages };
    if (j.mode === "search") {
      const d = world(W, j, [1, 1, 1, 1], 1.4); d.search = { ...d.search, ids: Object.fromEntries([...Object.keys(rules.skills), ...Object.keys(rules.charms)].map(i => [i, +i])) };
      const M = buildModel(d, rules, { arena: j.g === "arena" });
      const x = recommend(M, { mode: "normal", seed: j.seed, pool: j.pool, charms: j.charms.slice(0, 4), charm_pool: j.charms, groups: { x: stages }, group_seeds: { x: 1 }, objective: { kind: "survival", death_penalty: 0.5 }, top: 1 }).groups.x;
      return parentPort.postMessage({ j, set: [x.order.map(String), x.charms.map(String)], score: x.score });
    }
    const res = {}; let died = 0, full = 0, n = 0;
    for (let c = 0; c < j.N; c++) {
      const jit = [r(), r(), r(), r()].map(v => 0.88 + 0.24 * v), hard = 0.8 + 1.4 * r(), set = j.sets[c % j.sets.length], shift = 2 * r() - 1;      // up to one round either way, the same before and after a stat change: gains come every second turn, so without it a worth depends on where the test character sits between two steps
      const d = world(W, j, jit, hard), P = d.player.stats, M = buildModel(d, rules, { arena: j.g === "arena" }), sc = makeScore(M, { kind: "survival", death_penalty: 0.5 }), arena = { arena: j.g === "arena" };
      const run = (model, turns, count) => {
        let s = 0;
        stages.forEach(st => {
          const hp = d.stages[st].units.reduce((a, u) => a + d.stages[st].kinds[u.kind].stats.MaxHp, 0);
          for (let k = 0; k < 3; k++) {
            const f = runFight(model, set[0], set[1], st, 200 + k, turns, turns ? {} : { rounds: j.rounds + shift });
            if (count) { n++; died += f[3] <= 0; full += f[0] >= 0.98 * hp; }
            s += Math.log(Math.max(sc(f), 1e-9));
          }
        });
        return s / stages.length / 3;
      };
      if (j.mode === "turns") { for (let t = 4; t <= 30; t++) (res[t] ??= []).push(run(M, t, false)); continue; }
      const base = run(M, 0, true);
      for (const [name, [k, v, how]] of Object.entries(T)) {
        const old = P[k]; P[k] = how === "x" ? old * v : (old || 0) + v * (how ? P[how] : 1);
        const M2 = buildModel(d, rules, arena); (res[name] ??= []).push(run(M2, 0, false) - base); P[k] = old;
      }
    }
    parentPort.postMessage({ j, res, died: n ? died / n : 0, full: n ? full / n : 0 });
  });
} else {
  const mode = process.argv[2] || "worth", D = HERE + "stat_data/", prof = rd(D + "profiles.json"), rules = rd(D + "rules_surv.json"), sim = rd(HERE + "../../sim_port/data/sxs_sim_scen.json"), sets = rd(HERE + "sets.json").sets;
  const setsFor = (i, c) => Object.keys(GROUPS).map(g => sets[`${prof.classes[`${i}|${c}`].job}|${g}`].map(a => a.map(String)));
  const pool = jobs => new Promise((ok, no) => {
    const out = [], n = Math.max(2, os.cpus().length - 4); let live = 0, next = 0;
    for (let w = 0; w < Math.min(n, jobs.length); w++) {
      const th = new Worker(new URL(import.meta.url), { workerData: { sim, prof, rules } }); live++;
      const feed = () => { if (next >= jobs.length) { th.terminate(); if (!--live) ok(out); return; } th.postMessage(jobs[next++]); };
      th.on("message", m => { out.push(m); feed(); }); th.on("error", no); feed();
    }
  });
  const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
  const summary = list => { const res = {}; for (const o of list) for (const t in o.res) (res[t] ??= []).push(...o.res[t]); const R = { died: +mean(list.map(o => o.died)).toFixed(2), won: +mean(list.map(o => o.full)).toFixed(2) };
    for (const t in res) { const q = mean(res[t]); R[t] = [+(100 * (Math.exp(q) - 1)).toFixed(1), +(100 * Math.sqrt(mean(res[t].map(v => (v - q) ** 2)) / res[t].length)).toFixed(1)]; } return R; };
  const group = (out, key) => { const A = {}; for (const o of out) (A[key(o.j)] ??= []).push(o); return Object.fromEntries(Object.keys(A).sort().map(k => [k, A[k]])); };
  const t0 = Date.now(), base = [];
  for (let i = 0; i < 8; i++) for (const c of LINES) for (const g in GROUPS) base.push({ i, c, g });
  if (mode === "worth") {
    const jobs = base.flatMap(b => ["kept", "plain"].flatMap(gear => [10, 25].flatMap(rounds => [1, 2, 3, 4, 5, 6].map(seed => ({ ...b, gear, rounds, seed, N: 18, sets: setsFor(b.i, b.c) })))));
    const out = await pool(jobs), all = Object.fromEntries(Object.entries(group(out, j => `${j.gear}|${j.rounds}|${j.i}|${j.c}|${j.g}`)).map(([k, v]) => [k, summary(v)]));
    fs.writeFileSync(D + "detail.json", JSON.stringify(all));
    fs.writeFileSync(HERE + "stat_worth.json", JSON.stringify(Object.fromEntries(Object.entries(all).filter(([k]) => k.startsWith("kept|10|")).map(([k, v]) => [k.slice(8), v]))));
  } else if (mode === "turns") {
    const jobs = base.flatMap(b => [1, 2, 3].map(seed => ({ ...b, gear: "kept", rounds: 10, seed, N: 9, mode, sets: setsFor(b.i, b.c) }))), out = await pool(jobs);
    fs.writeFileSync(D + "turns.json", JSON.stringify(Object.fromEntries(Object.entries(group(out, j => `${j.i}|${j.c}|${j.g}`)).map(([k, v]) => { const R = {}; for (let t = 4; t <= 30; t++) R[t] = +mean(v.flatMap(o => o.res[t])).toFixed(4); return [k, R]; }))));
  } else if (mode === "styles") {
    // a play style = the Charms (and Techniques) that carry one mechanic, searched on their own; then the same stat measurement on the set found
    const STYLES = { block: /"block"|counter/i, shield: /shield/i, burn_dot: /"burn|"dot|erosion|evernight|"tick/i, heal: /heal|cure/i, summon: /summon|"units"/i, crit: /crit/i };
    const tagged = (ids, table, re) => ids.filter(x => table[x] && re.test(JSON.stringify(table[x], (k, v) => (k === "ref" || k === "src" || k === "name" ? undefined : v))));
    const stats = Object.keys(rules.charms).filter(x => rules.charms[x].stat);
    const searches = [];
    for (const i of [2, 4, 7]) for (const c of LINES) {
      const rank = prof.classes[`${i}|${c}`];
      for (const [style, re] of Object.entries(STYLES)) {
        const all = classPool(rank.cls); const tch = tagged(all.skills, rules.skills, re), chm = tagged(all.charms, rules.charms, re);
        if (chm.length < 2 && tch.length < 2) continue;
        const charms = chm.length >= 5 ? chm : [...chm, ...all.charms.filter(x => stats.includes(x) && !chm.includes(x))].slice(0, Math.max(5, chm.length + 3));
        const techs = tch.length >= 8 ? tch : all.skills;      // the search ranks several sets, so a short themed list falls back to every Technique
        if (charms.length >= 5) searches.push({ mode: "search", i, c, g: "boss", gear: "kept", seed: 1, style, pool: techs, charms, forced: chm.length });
      }
    }
    const found = await pool(searches);
    const jobs = found.flatMap(f => Object.keys(GROUPS).flatMap(g => [1, 2, 3].map(seed => ({ i: f.j.i, c: f.j.c, g, gear: "kept", rounds: 10, seed, N: 9, sets: [f.set], style: f.j.style }))));
    const out = await pool(jobs), R = {};
    for (const [k, v] of Object.entries(group(out, j => `${j.i}|${j.c}|${j.style}`))) R[k] = { ...summary(v), set: found.find(f => `${f.j.i}|${f.j.c}|${f.j.style}` === k).set };
    for (const f of found) { const o = out.filter(o => o.j.i === f.j.i && o.j.c === f.j.c && o.j.style === f.j.style && o.j.g === "boss"); R[`${f.j.i}|${f.j.c}|${f.j.style}`].boss = f.score; }
    fs.writeFileSync(D + "styles.json", JSON.stringify(R));
  }
  console.log(mode, ((Date.now() - t0) / 1000).toFixed(0), "s");
}
// the Techniques and Charms a class line has up to one class, as the set search builds its pool
function classPool(cls) {
  const C = classPool.c ??= JSON.parse(fs.readFileSync(HERE + "stat_data/pools.json", "utf8"));
  return C[cls];
}
