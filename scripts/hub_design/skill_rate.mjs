// How good each Technique and Charm is for one class on one island and fight: how much more a random set does with it than without it. -> skills_rate.json
// node skill_rate.mjs <rules dir> <key like 1|Shushi> <fight like c0 or boss>      Same rules, player and seeds as sets_search.mjs. Not checked against the real game.
import fs from "node:fs"; import { fileURLToPath } from "node:url"; import { buildModel, runFight } from "../../sim_port/rules/engine_rules.mjs"; import { makeScore } from "../../sim_port/rules/search_rules.mjs";
const HERE = fileURLToPath(new URL(".", import.meta.url)), rd = f => JSON.parse(fs.readFileSync(f, "utf8")), [dir, key, g] = process.argv.slice(2);
const J = rd(dir + "/jobs.json"), j = J.jobs.find(x => x.key === key), rules = rd(dir + "/rules_surv.json"), d = rd(J.sim || HERE + "../../sim_port/data/sxs_sim_scen.json"), set = rd(HERE + "sets.json").sets[key + "|" + g];
const GROUPS = J.groups || { boss: ["Golem", "boss: Sylvanwolf Chieftain", "boss: Spider Queen", "boss: Chaos Hound", "boss: Yamata no Orochi"] }, stages = GROUPS[g];
d.search.ids = Object.fromEntries([...Object.keys(rules.skills), ...Object.keys(rules.charms)].map(i => [i, +i]));
const P = d.player.stats, el = ["Wind", "Water", "Fire", "Light", "Dark"]; for (const k of ["DamageAdd", "DamageReduce"]) { const m = el.reduce((a, e) => a + P[e + k], 0) / 5; for (const e of el) P[e + k] = m; } P.KongFuMaster = P.ElementMaster;
for (const [k, v] of Object.entries(j.mul)) P[k] *= v; for (const [k, v] of Object.entries(j.add)) P[k] = (P[k] || 0) + v; for (const s of stages) for (const k of d.stages[s].kinds) for (const [n, v] of Object.entries(j.mon)) k.stats[n] *= v;
const M = buildModel(d, rules, {}), sc = makeScore(M, { kind: "survival", death_penalty: .5 }), N = 2;
const ev = (o, c) => Math.exp(stages.reduce((a, st) => { let t = 0; for (let k = 0; k < N; k++) t += sc(runFight(M, o, c, st, 100 + k, 12)); return a + Math.log(Math.max(t / N, 1e-9)); }, 0) / stages.length);
const [T, C] = set, pool = j.pool.map(Number), cp = j.charms.map(Number), rnd = (() => { let x = 7; return n => (x = (x * 48271) % 2147483647) % n; })(), draw = p => { const a = [...p]; for (let i = 0; i < 4; i++) { const k = i + rnd(a.length - i); [a[i], a[k]] = [a[k], a[i]]; } return a.slice(0, 4); };
// Swapping one skill in the best set is a cliff (that set only just survives), so a skill is judged over many random sets: how much more those with it do than those without it.
const sets = [...Array(3000)].map(() => [draw(pool), draw(cp)]), y = sets.map(([a, c]) => Math.log(ev(a, c)));
const solve = (ids, w) => { const n = ids.length, X = sets.map(s => ids.map(i => s[w].includes(i) ? 1 : 0)), m = y.reduce((a, b) => a + b) / y.length, A = ids.map((_, a) => [...ids.map((_, b) => X.reduce((t, r) => t + (r[a] - 4 / n) * (r[b] - 4 / n), 0) + (a === b ? 2 : 0)), X.reduce((t, r, k) => t + (r[a] - 4 / n) * (y[k] - m), 0)]);
  for (let c = 0; c < n; c++) for (let r = 0; r < n; r++) if (r !== c) { const f = A[r][c] / A[c][c]; for (let k = c; k <= n; k++) A[r][k] -= f * A[c][k]; } return Object.fromEntries(ids.map((id, i) => [id, +(Math.exp(A[i][n] / A[i][i]) - 1).toFixed(3)])); };
const o = { key, g, set, tech: solve(pool, 0), charm: solve(cp, 1) };
const f = HERE + "skills_rate.json", all = fs.existsSync(f) ? rd(f) : {}; all[key + "|" + g] = o; fs.writeFileSync(f, JSON.stringify(all)); console.log(g, Object.entries(o.tech).sort((a, b) => b[1] - a[1]).map(x => x.join(":")).join(" "), "\n   charms", Object.entries(o.charm).sort((a, b) => b[1] - a[1]).map(x => x.join(":")).join(" "));
