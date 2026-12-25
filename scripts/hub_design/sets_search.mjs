// Best Techniques and Charms per class, island and fight, searched on the fight engine (sim_port/rules, survival rules) -> sets.json
// 1. (rules) SXS_RANK=6 SXS_SIM_DATA=../data/sxs_sim_scen.json RULES_OUT=<dir> python extract_rules.py     2. node sets_search.mjs <dir>
// Everyone is judged alike: every Technique and Charm at Legendary, the five elements and Physical equal, your class's own stat bonuses, monsters as strong as an average class.
// Each fight lasts 10 rounds and dying halves the score. The engine has not been checked against the real game. Skills it cannot play are never picked: they are listed under "left".
import fs from "node:fs"; import os from "node:os"; import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads"; import { fileURLToPath } from "node:url";
import { buildModel } from "../../sim_port/rules/engine_rules.mjs"; import { islands, islandRules, onIsland } from "./island.mjs"; import { recommend } from "../../sim_port/rules/search_rules.mjs";
const ROUNDS = 10;      // the usual fight length (facts SW008), counted as the game does (RT003-RT006)
const HERE = fileURLToPath(new URL(".", import.meta.url)), rd = f => JSON.parse(fs.readFileSync(f, "utf8"));
const GROUPS = { boss: ["Golem", "boss: Sylvanwolf Chieftain", "boss: Spider Queen", "boss: Chaos Hound", "boss: Yamata no Orochi"], packs: ["farm wolves", "farm rider pack", "slime boss pack", "pack: Rockwolf pair", "pack: Feywolf riders"], arena: ["boss: Fallen Hero", "shield: Shielded Wolf Warrior"] };
if (!isMainThread) {
  const { sim, rules, groups } = workerData;
  parentPort.on("message", j => {
    const i = +j.key.split("|")[0], own = workerData.own, d = own ? structuredClone(sim) : onIsland(sim, islands()[i]), R = own ? rules : islandRules(i), P = d.player.stats, el = ["Wind", "Water", "Fire", "Light", "Dark"];
    for (const k of ["DamageAdd", "DamageReduce"]) { const m = el.reduce((a, e) => a + P[e + k], 0) / 5; for (const e of el) P[e + k] = m; }
    P.KongFuMaster = P.ElementMaster;
    // the sheet carries the Mage's own bonus: take it off, put this class's on
    for (const [k, v] of Object.entries(j.mul)) P[k] *= v; for (const [k, v] of Object.entries(j.add)) P[k] = (P[k] || 0) + v;
    for (const s of new Set(Object.values(groups).flat())) for (const k of d.stages[s].kinds) for (const [n, v] of Object.entries(j.mon)) k.stats[n] *= v;
    const M = buildModel(d, R, { arena: j.g === "arena" });
    const r = recommend(M, { rounds: ROUNDS, mode: "thorough", seed: j.seed, pool: j.pool, charms: j.start, charm_pool: j.charms, groups: { x: groups[j.g] }, group_seeds: { x: 1 }, objective: { kind: "survival", death_penalty: .5 }, top: 3 });
    const x = r.groups.x; parentPort.postMessage({ key: j.key, seed: j.seed, order: x.order, charms: x.charms, score: x.score, top: x.top_sets.map(t => t[0]), fights: r.fights });
  });
} else {
  const dir = process.argv[2], rules = rd(dir + "/rules_surv.json"), J = rd(process.argv[3]), groups = J.groups || GROUPS, sim = rd(J.sim || HERE + "../../sim_port/data/sxs_sim_scen.json");      // J.groups, J.sim: other fights (crucible_fights.py)
  // names: the search speaks in names, so every skill id is its own name here
  sim.search.ids = Object.fromEntries([...Object.keys(rules.skills), ...Object.keys(rules.charms)].map(i => [i, +i]));
  const jobs = J.jobs.flatMap(j => Object.keys(groups).flatMap(g => J.seeds.map(seed => ({ ...j, g, seed, key: j.key + "|" + g })))), n = Math.min(jobs.length, Math.max(2, os.cpus().length - 4)), t0 = Date.now(), out = [];
  await Promise.all([...Array(n)].map(() => new Promise((ok, no) => { const w = new Worker(new URL(import.meta.url), { workerData: { sim, rules, groups, own: !!J.sim } }); const next = () => { const j = jobs.shift(); if (!j) { w.terminate(); return ok(); } w.postMessage(j); }; w.on("message", r => { out.push(r); next(); }); w.on("error", no); next(); })));
  fs.writeFileSync(process.argv[4], JSON.stringify(out)); console.log(out.length, "searches,", out.reduce((a, r) => a + r.fights, 0), "fights,", ((Date.now() - t0) / 1000).toFixed(0), "s");
}
