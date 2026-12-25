// Stats by threshold, not by average gain. Per island, class and fight: how much stronger the monsters could be before the character fails (spare room),
// how much of each stat wins a fight being lost (need), gets through one just past the edge (through), and how much of each stat kills one round sooner. -> stat_breaks.json
// Survive first, then kill speed; anything past a threshold counts as nothing. node stat_breaks.mjs
// Same characters, sets and test fights as stat_worth.mjs (island.mjs); model results, not checked in game. Seeds are fixed, so a change is the stat's.
import fs from "node:fs"; import os from "node:os"; import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads"; import { fileURLToPath } from "node:url";
import { buildModel, runFight } from "../../sim_port/rules/engine_rules.mjs"; import { islandRules, character, GROUPS } from "./island.mjs";
const HERE = fileURLToPath(new URL(".", import.meta.url)), rd = f => JSON.parse(fs.readFileSync(f, "utf8"));
const ROUNDS = 10, SEEDS = 8, WIN = 0.8, LINES = ["Shushi", "Xianzhe", "Huwei", "Doushi"];
// steps tried, smallest first: main stats in % more, percent stats in points, the rating-like ones in points of their base
const MAIN = { ATK: "Attack", HP: "MaxHp", DEF: "Defence", SPD: "Speed" }, PCT = { dmgAdd: "DmgAddPercent", dmgRed: "DmgReducePercent", crit: "CritRatePercent", critPow: "CritPowerPercent",
  critRes: "CritAvoidPercent", block: "BlockPercent", pierce: "BlockAvoidPercent", blockPow: "BlockValuePercent", cure: "CureAddPercent" };
const RATIO = { EM: "ElementMaster", KM: "KongFuMaster", ER: "ElementResistance", KR: "KongFuResistance", effRate: "EffectRate", effRes: "EffectDodge" };
const STEPS = [2, 5, 10, 15, 20, 30, 50, 75, 100];
function raise(P, stat, n) {
  if (MAIN[stat]) P[MAIN[stat]] *= 1 + n / 100; else if (PCT[stat]) P[PCT[stat]] = (P[PCT[stat]] || 0) + n / 100;
  else P[RATIO[stat]] = (P[RATIO[stat]] || 0) + n / 100 * P["Base" + RATIO[stat]];
}
// fights of one group for the character with `stat` raised by n and the monsters `hard` times stronger
function fights(c, hard, stat, n) {
  const d = { ...c.d, player: structuredClone(c.d.player), stages: {} };
  if (stat) raise(d.player.stats, stat, n);
  for (const s of c.stages) { const S = structuredClone(c.d.stages[s]); for (const { stats: m } of S.kinds) { m.Attack *= hard; m.MaxHp *= hard; } d.stages[s] = S; }
  const M = buildModel(d, c.rules, { arena: c.g === "arena" }); let won = 0, all = 0, rounds = 0;
  for (const s of c.stages) for (let k = 0; k < SEEDS; k++) { const f = runFight(M, c.set[0], c.set[1], s, 200 + k, 0, { rounds: ROUNDS }); all++; if (f.kill > 0 && f[3] > 0) { won++; rounds += f.kill; } }
  return { win: won / all, rounds: won ? rounds / won : null };
}
function solve(c) {
  const now = fights(c, 1);
  // the edge: the strongest monsters still beaten 8 times in 10 (bisection on their Attack and HP)
  let lo = 0.1, hi = 8;
  for (let k = 0; k < 9; k++) { const mid = Math.sqrt(lo * hi); if (fights(c, mid).win >= WIN) lo = mid; else hi = mid; }
  const past = lo * 1.1, out = { win: +now.win.toFixed(2), rounds: now.rounds && +now.rounds.toFixed(1), spare: +lo.toFixed(2), need: {}, through: {}, faster: {} };
  for (const stat of [...Object.keys(MAIN), ...Object.keys(PCT), ...Object.keys(RATIO)]) {
    for (const n of STEPS) if (fights(c, past, stat, n).win >= WIN) { out.through[stat] = n; break; }
    if (now.win < WIN) for (const n of STEPS) if (fights(c, 1, stat, n).win >= WIN) { out.need[stat] = n; break; }      // losing as it is: what wins it
    if (now.win >= WIN) for (const n of STEPS) { const x = fights(c, 1, stat, n); if (x.win >= WIN && x.rounds <= now.rounds - 1) { out.faster[stat] = n; break; } }
  }
  return out;
}
if (!isMainThread) {
  const { sim, prof, sets } = workerData;
  parentPort.on("message", j => {
    const d = character(sim, prof, j.i, j.c), set = sets[`${prof.classes[`${j.i}|${j.c}`].job}|${j.g}`].map(a => a.map(String));
    parentPort.postMessage({ j, out: solve({ d, rules: islandRules(j.i), stages: GROUPS[j.g], g: j.g, set }) });
  });
} else {
  const sim = rd(HERE + "../../sim_port/data/sxs_sim_scen.json"), prof = rd(HERE + "stat_data/profiles.json"), sets = rd(HERE + "sets.json").sets, t0 = Date.now(), res = {};
  const jobs = []; for (let i = 0; i < 8; i++) for (const c of LINES) for (const g in GROUPS) jobs.push({ i, c, g });
  await Promise.all([...Array(Math.max(2, os.cpus().length - 4))].map(() => new Promise((ok, no) => {
    const w = new Worker(new URL(import.meta.url), { workerData: { sim, prof, sets } }), feed = () => { const j = jobs.shift(); if (j) w.postMessage(j); else { w.terminate(); ok(); } };
    w.on("message", m => { res[`${m.j.i}|${m.j.c}|${m.j.g}`] = m.out; feed(); }); w.on("error", no); feed();
  })));
  fs.writeFileSync(HERE + "stat_breaks.json", JSON.stringify(Object.fromEntries(Object.keys(res).sort().map(k => [k, res[k]]))));
  console.log("breaks", ((Date.now() - t0) / 1000).toFixed(0), "s");
}
