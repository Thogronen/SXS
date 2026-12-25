// Does any single swap beat a set in sets.json? node sets_review.mjs -> stat_data/sets_review.json. Same fights and yardstick as sets_search.mjs; 8 fights per monster group, winners checked again with 40 fresh ones.
import fs from "node:fs"; import os from "node:os"; import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads"; import { fileURLToPath } from "node:url";
import { buildModel, runFight } from "../../sim_port/rules/engine_rules.mjs"; import { makeScore } from "../../sim_port/rules/search_rules.mjs";
const HERE = fileURLToPath(new URL(".", import.meta.url)), rd = f => JSON.parse(fs.readFileSync(HERE + f, "utf8"));
const G = { boss: ["Golem", "boss: Sylvanwolf Chieftain", "boss: Spider Queen", "boss: Chaos Hound", "boss: Yamata no Orochi"], packs: ["farm wolves", "farm rider pack", "slime boss pack", "pack: Rockwolf pair", "pack: Feywolf riders"], arena: ["boss: Fallen Hero", "shield: Shielded Wolf Warrior"] };
if (!isMainThread) {
  const { sim, rules } = workerData;
  parentPort.on("message", ({ j, g, set, old }) => {
    const d = structuredClone(sim), P = d.player.stats, el = ["Wind", "Water", "Fire", "Light", "Dark"];
    for (const k of ["DamageAdd", "DamageReduce"]) { const m = el.reduce((a, e) => a + P[e + k], 0) / 5; for (const e of el) P[e + k] = m; } P.KongFuMaster = P.ElementMaster;
    for (const [k, v] of Object.entries(j.mul)) P[k] *= v; for (const [k, v] of Object.entries(j.add)) P[k] = (P[k] || 0) + v; for (const s of new Set(Object.values(G).flat())) for (const k of d.stages[s].kinds) for (const [n, v] of Object.entries(j.mon)) k.stats[n] *= v;
    const M = buildModel(d, rules, { arena: g === "arena" }), sc = makeScore(M, { kind: "survival", death_penalty: .5 });
    const ev = (s, n, from) => { let t = 0; for (const st of G[g]) { let a = 0; for (let k = 0; k < n; k++) a += sc(runFight(M, s[0], s[1], st, from + k, 10)); t += Math.log(Math.max(a / n, 1e-9)); } return t / G[g].length; };
    let s = [set[0].map(String), set[1].map(String)]; const start = s, b0 = ev(s, 40, 5000), steps = [];
    for (let r = 0; r < 4; r++) {      // climb: best swap, checked with fresh fights, until none helps by 1%
      const c = [], base = ev(s, 8, 100); for (const side of [0, 1]) for (const x of side ? j.charms : j.pool) if (!s[side].includes(String(x))) for (let k = 0; k < 4; k++) { const n = s.map(a => [...a]); n[side][k] = String(x); c.push([ev(n, 8, 100) - base, n, s[side][k], String(x)]); }
      c.sort((a, b) => b[0] - a[0]); const b = ev(s, 40, 9000), w = c.slice(0, 5).map(x => [ev(x[1], 40, 9000) - b, ...x.slice(1)]).sort((a, b) => b[0] - a[0])[0]; if (!w || !(w[0] >= .01 || (w[0] > 0 && w[0] <= 2e-6))) break; s = w[1]; steps.push([w[2], w[3], +(Math.exp(w[0]) - 1).toFixed(3)]);
    }
    parentPort.postMessage({ key: j.key + "|" + g, gain: +(Math.exp(ev(s, 40, 5000) - b0) - 1).toFixed(3), old: old ? +(Math.exp(ev(old.map(a => a.map(String)), 40, 5000) - b0) - 1).toFixed(3) : null, steps, set: s.map(a => a.map(Number)) });
  });
} else {
  const rules = rd("stat_data/rules_surv.json"), sim = rd("../../sim_port/data/sxs_sim_scen.json"), J = rd("stat_data/jobs.json").jobs, A = rd("sets.json").sets, B = rd("stat_data/sets_before.json").sets, t0 = Date.now(); sim.search.ids = Object.fromEntries([...Object.keys(rules.skills), ...Object.keys(rules.charms)].map(i => [i, +i]));
  const q = J.flatMap(j => Object.keys(G).map(g => ({ j, g, set: A[j.key + "|" + g], old: B[j.key + "|" + g] }))).filter(x => x.set).sort((a, b) => b.j.pool.length - a.j.pool.length), out = [], n = Math.max(2, os.cpus().length - 4);
  await Promise.all([...Array(n)].map(() => new Promise((ok, no) => { const w = new Worker(new URL(import.meta.url), { workerData: { sim, rules } }), next = () => { const x = q.shift(); if (!x) { w.terminate(); return ok(); } w.postMessage(x); }; w.on("message", r => { out.push(r); next(); }); w.on("error", no); next(); })));
  out.sort((a, b) => a.key < b.key ? -1 : 1); fs.writeFileSync(HERE + "stat_data/sets_review.json", JSON.stringify(out)); console.log(out.length, "sets,", n, "workers,", ((Date.now() - t0) / 1000).toFixed(0), "s");
}
