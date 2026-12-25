// WASM build of the rules engine vs the JS rules engine, bit for bit. node rules\test_rules_wasm.mjs [baseline|db|all|mech]   (run test_rust_parity.mjs <variant> first: it writes out\cases_<variant>.json)
import fs from "node:fs";
import * as B from "./engine_rules.mjs";
import { loadRulesWasm } from "./wasm_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
let bad = 0, total = 0;
for (const variant of process.argv[2] ? [process.argv[2]] : ["baseline", "db", "all", "mech", "break", "surv", "scen", "pet"]) {
  const D = JSON.parse(fs.readFileSync(here + (variant === "scen" ? "../data/sxs_sim_scen.json" : "../data/sxs_sim.json"), "utf8")), rulesText = fs.readFileSync(here + (variant === "scen" ? "out_scen/rules_surv.json" : `out/rules_${variant === "mech" || variant === "pet" ? "all" : variant}.json`), "utf8");
  const cases = JSON.parse(fs.readFileSync(here + `out/cases_${variant}.json`, "utf8"));
  const M = B.buildModel(D, JSON.parse(rulesText)), W = await loadRulesWasm(fs.readFileSync(process.env.RULES_WASM || here + "wasm/rules_engine.wasm")); W.init(D, rulesText);
  const t = performance.now(); const w = W.runJobs(cases.map(c => ({ o: c.build, c: c.charms, st: c.stage, seed: c.seed, turns: c.turns, pet: !!c.pet }))); const tw = performance.now() - t;
  // the WASM build counts the measured fight-wide round (facts RT003-RT006), so the JS side is asked for the same count
  let b = 0; cases.forEach((c, i) => { const j = B.runFight(M, c.build, c.charms, c.stage, c.seed, c.turns, { pet: !!c.pet, rounds: c.turns });if (j.kill !== w[i].kill || j[0] !== w[i].dealt || j[1] !== w[i].early || j[2] !== w[i].missed || (j.length > 3 && (j[3] !== w[i].hpLeft || j[4] !== w[i].death || j[5] !== w[i].taken))) b++; });
  console.log(`variant ${variant}: ${cases.length} fights, ${cases.length - b} bit-identical (WASM vs JS rules engine), ${b} differ; WASM ${tw.toFixed(0)} ms`); bad += b; total += cases.length;
}
process.exit(bad ? 1 : 0);
