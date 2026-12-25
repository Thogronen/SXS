// Final round for the Crucible sets: node crucible_pick.mjs <dir of crucible_fights.py>. The search tries many sets on few fights, so its winner can be a lucky one.
// Here every candidate (both searches, the general boss set, the picks for the other bosses) plays 64 fresh fights; a set replaces the general one only when it scores 3% more. Then 64 other fights check the choice.
import fs from "node:fs"; import os from "node:os"; import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads"; import { fileURLToPath } from "node:url"; import { buildModel, runFight, rankScore } from "../../sim_port/rules/engine_rules.mjs";
const rd = f => JSON.parse(fs.readFileSync(f, "utf8")), F = fileURLToPath(new URL("sets.json", import.meta.url));
if (!isMainThread) { const D = workerData, rules = rd(D + "/rules_surv.json"), sim = rd(D + "/sxs_sim_scen.json"), S = rd(F).sets, found = rd(D + "/found.json");
  parentPort.on("message", j => { const out = []; for (let b = 0; b < 7; b++) { const g = "crucible: " + (7000 + b), d = structuredClone(sim), P = d.player.stats, el = ["Wind", "Water", "Fire", "Light", "Dark"];
      for (const k of ["DamageAdd", "DamageReduce"]) { const m = el.reduce((a, e) => a + P[e + k], 0) / 5; for (const e of el) P[e + k] = m; } P.KongFuMaster = P.ElementMaster;
      for (const [k, v] of Object.entries(j.mul)) P[k] *= v; for (const [k, v] of Object.entries(j.add)) P[k] = (P[k] || 0) + v; for (const k of d.stages[g].kinds) for (const [n, v] of Object.entries(j.mon)) k.stats[n] *= v;
      const M = buildModel(d, rules), run = (n, s0) => { let t = 0; for (let i = 0; i < 64; i++) { const r = runFight(M, n[0], n[1], g, s0 + i, 12); t += rankScore(r[3] <= 0 ? r[0] * .5 : r[0], r.kill, 12); } return t / 64; };
      const gen = S[j.key + "|boss"], C = new Map([[JSON.stringify(gen), gen]]); for (const r of found) if (r.key.startsWith(j.key + "|")) { const v = [r.order.map(Number), r.charms.map(Number)]; const q = JSON.stringify(v); if (!C.has(q)) C.set(q, v); }
      const L = [...C.values()].map(v => [run(v, 5000), v]).sort((a, b) => b[0] - a[0]), base = L.find(x => x[1] === gen)[0], win = L[0][0] > base * 1.03 ? L[0][1] : gen; out.push([j.key + "|c" + b, win, win === gen ? 1 : run(win, 90000) / run(gen, 90000), C.size]); }
    parentPort.postMessage(out); });
} else { const D = process.argv[2], J = rd(D + "/jobs.json").jobs, n = Math.min(J.length, Math.max(2, os.cpus().length - 4)), R = [], t0 = Date.now();
  await Promise.all([...Array(n)].map(() => new Promise((ok, no) => { const w = new Worker(new URL(import.meta.url), { workerData: D }), next = () => { const j = J.shift(); if (!j) { w.terminate(); return ok(); } w.postMessage(j); }; w.on("message", r => { R.push(...r); next(); }); w.on("error", no); next(); })));
  const S = rd(F); for (const [k, v] of R) S.sets[k] = v; fs.writeFileSync(F, JSON.stringify(S)); const ch = R.filter(x => x[2] !== 1);
  console.log(((Date.now() - t0) / 1000).toFixed(0), "s;", ch.length, "of", R.length, "differ from the general boss set");
  for (let b = 0; b < 7; b++) { const v = ch.filter(x => x[0].endsWith("c" + b)).map(x => x[2]).sort((a, b) => a - b); if (v.length) console.log("boss", b, v.length, "changed; check on new fights: min", v[0].toFixed(2), "median", v[v.length >> 1].toFixed(2), "max", v.at(-1).toFixed(2)); }
  for (const x of ch.filter(x => /^1\|/.test(x[0]))) console.log(x[0], x[2].toFixed(2), JSON.stringify(x[1])); console.log("worse on new fights:", ch.filter(x => x[2] < 1).map(x => x[0] + " " + x[2].toFixed(3)).join(", ") || "none"); }
