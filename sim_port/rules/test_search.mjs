// Build recommender parity: JS reference (search_rules.mjs) vs Rust native (bin rules_search, threads) vs WASM (sxs_search_*): same build, same scores, bit for bit.
// build first: cd sim_port\rust; cargo build --release --offline --bin rules_search ; cargo build --release --offline --lib --target wasm32-unknown-unknown; copy target\wasm32-unknown-unknown\release\sxs_sim.wasm ..\rules\wasm\rules_engine.wasm
// usage: node test_search.mjs [quick|fast] [--bench]      Expected values of the model, NOT verified against the game.
import fs from "node:fs"; import { execFileSync } from "node:child_process"; import os from "node:os";
import * as E from "./engine_rules.mjs"; import { recommend } from "./search_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const mode = process.argv.find(a => a === "quick" || a === "fast" || a === "thorough") || "quick";
let bad = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) bad++; };
const cases = [
  { name: "scenario groups, damage", sim: "../data/sxs_sim_scen.json", rules: "out_scen/rules_surv.json", req: { mode, seed: 1, groups: "scenario" } },
  { name: "scenario groups, survival (death penalty 0.5)", sim: "../data/sxs_sim_scen.json", rules: "out_scen/rules_surv.json", req: { mode, seed: 2, groups: "scenario", objective: { kind: "survival", death_penalty: 0.5 } } },
  { name: "original 5 stages, baseline rules, damage", sim: "../data/sxs_sim.json", rules: "out/rules_baseline.json", req: { mode, seed: 3 } },
  { name: "smaller pool + custom group, survival", sim: "../data/sxs_sim_scen.json", rules: "out_scen/rules_surv.json", req: { mode, seed: 4, pool: ["Energy Burst", "Fireball", "Frosty Nova", "Ice Spike", "Iron Thorn", "Cyclone", "Lightning Chain", "Water Shot", "Flame Jet", "Tempest Sphere"], groups: { mixed: ["Golem", "pack: Feywolf pair", "shield: Wolf Shaman"] }, objective: { kind: "survival", death_penalty: 1 } } },
  { name: "ranks: Legendary 0 star (rank 6) for every skill and charm, survival 0.9", sim: "../data/sxs_sim_scen.json", rules: "out_scen/rules_surv.json", req: { mode, seed: 5, groups: "scenario", rank: 6, charm_rank: 6, objective: { kind: "survival", death_penalty: 0.9 } } },
  { name: "ranks: mixed (rank 7 default, Fireball 9, Cyclone 6, charm rank 8, one charm 10), survival", sim: "../data/sxs_sim_scen.json", rules: "out_scen/rules_surv.json", req: { mode, seed: 6, groups: "scenario", rank: 7, ranks: { "Fireball": 9, "Cyclone": 6 }, charm_rank: 8, charm_ranks: { "Mana Surge": 10 }, objective: { kind: "survival", death_penalty: 0.5 } } },
];
const strip = r => JSON.stringify(Object.fromEntries(Object.entries(r.groups).map(([l, g]) => [l, g])));
const wasmBytes = fs.readFileSync(process.env.RULES_WASM || here + "wasm/rules_engine.wasm");
import { loadRulesWasm } from "./wasm_rules.mjs"; import { createSearchPool } from "./search_pool.mjs";
const PW = 4, pools = new Map();
const getPool = async c => { const k = c.sim + c.rules; if (!pools.has(k)) pools.set(k, await createSearchPool({ wasm: wasmBytes, sim: fs.readFileSync(here + c.sim, "utf8"), rules: fs.readFileSync(here + c.rules, "utf8"), workers: PW })); return pools.get(k); };
const th = String(Math.max(2, Math.min(os.cpus().length, 8)));
for (const c of cases) {
  const simT = fs.readFileSync(here + c.sim, "utf8"), rulesT = fs.readFileSync(here + c.rules, "utf8");
  const M = E.buildModel(JSON.parse(simT), JSON.parse(rulesT));
  let t = performance.now(); const js = recommend(M, c.req); const tjs = performance.now() - t;
  const reqPath = here + "out/_search_req.json"; fs.writeFileSync(reqPath, JSON.stringify(c.req));
  const run = n => { const t0 = performance.now(); const o = execFileSync(process.env.RULES_SEARCH_EXE || here + "../rust/target/release/rules_search.exe", [here + c.sim, here + c.rules, reqPath, n], { maxBuffer: 1 << 28, stdio: ["ignore", "pipe", "ignore"] }).toString(); return [JSON.parse(o), performance.now() - t0]; };
  const [r1, t1] = run("1"), [rn, tn] = run(th);
  const Wm = await loadRulesWasm(wasmBytes); Wm.searchInit(simT, rulesT);
  t = performance.now(); const rw = Wm.search(c.req); const tw = performance.now() - t;
  const pool = await getPool(c); t = performance.now(); const rp = await pool.search(c.req); const tp = performance.now() - t;
  const A = strip(js);
  ok(A === strip(r1) && A === strip(rn) && A === strip(rw) && A === strip(rp), `${c.name}: JS = Rust 1 thread = Rust ${th} threads = WASM = WASM pool of ${PW} workers (all groups: sets, scores, order, charms; ${Object.keys(js.groups).join("/")})`);
  ok(js.fights === r1.fights && js.fights === rn.fights && js.fights === rw.fights && js.fights === rp.fights, `   fights ${js.fights} (JS ${(tjs / 1000).toFixed(1)} s, Rust 1 ${(t1 / 1000).toFixed(2)} s, Rust ${th} ${(tn / 1000).toFixed(2)} s, WASM ${(tw / 1000).toFixed(1)} s, pool ${(tp / 1000).toFixed(2)} s)`);
  for (const [l, g] of Object.entries(js.groups)) console.log(`     ${l}: ${g.best_set.join(" + ")} | ${g.order.join(" > ")} | charms ${g.charms.join(", ")} | score ${g.score.toFixed(0)}`);
  if (A !== strip(r1)) { for (const l of Object.keys(js.groups)) if (JSON.stringify(js.groups[l]) !== JSON.stringify(r1.groups[l])) console.log("   first difference in", l, "\n JS  ", JSON.stringify(js.groups[l]).slice(0, 400), "\n Rust", JSON.stringify(r1.groups[l]).slice(0, 400)); }
}
{ const D = JSON.parse(fs.readFileSync(here + "../data/sxs_sim.json", "utf8")), M = E.buildModel(D, JSON.parse(fs.readFileSync(here + "out/rules_baseline.json", "utf8")));
  let thrown = false; try { recommend(M, { objective: { kind: "survival" } }); } catch { thrown = true; } ok(thrown, "survival objective on non-survival rules is refused"); }
{ const D = JSON.parse(fs.readFileSync(here + "../data/sxs_sim_scen.json", "utf8")), M = E.buildModel(D, JSON.parse(fs.readFileSync(here + "out_scen/rules_surv.json", "utf8")));
  const q = { mode: "quick", seed: 9, groups: { x: ["Golem"] }, pool: ["Energy Burst", "Fireball", "Frosty Nova", "Ice Spike", "Iron Thorn", "Cyclone"] };
  const r = x => recommend(M, { ...q, ...x }).groups.x.score, lo = r({ rank: 6, charm_rank: 6 }), hi = r({ rank: 9, charm_rank: 9 });
  ok(hi > lo, `a higher rank scores higher on Golem (rank 6: ${lo.toFixed(0)}, rank 9: ${hi.toFixed(0)})`);
  let thrown2 = false; try { recommend(M, { ...q, rank: 20 }); } catch { thrown2 = true; } ok(thrown2, "a rank without a rank table is refused"); }
for (const p of pools.values()) p.close();
console.log(bad ? bad + " failed" : "all ok"); process.exit(bad ? 1 : 0);
