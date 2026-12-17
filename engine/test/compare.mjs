// Replays the fights recorded by scripts/engine_export.py and checks the JS engine against battle_sim.py.
//   node engine/test/compare.mjs          (from C:\Github\SXS)
// Pass = every result field identical to the last bit. Also times the engine.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { makeRules, makeUnit, loadUnit, run } from "../core.js";
import { PyRandom } from "../pyrandom.js";

const here = dirname(fileURLToPath(import.meta.url));
const R = makeRules(JSON.parse(readFileSync(join(here, "../data/rules.json"), "utf8")));
const { cases, inits } = JSON.parse(readFileSync(join(here, "cases.json"), "utf8"));

function same(a, b) {
  if (typeof a === "number" && typeof b === "number") return Object.is(a, b) || a === b;
  if (a === null || b === null || typeof a !== "object" || typeof b !== "object") return a === b;
  if (Array.isArray(a) !== Array.isArray(b)) return false;
  const ka = Object.keys(a), kb = Object.keys(b);
  if (ka.length !== kb.length) return false;
  return ka.every(k => k in b && same(a[k], b[k]));
}

// 1. unit construction
let initBad = 0;
for (const { args, state } of inits) {
  const u = makeUnit(R, args.stats, args.skills, args.level, args.side, args.player, args.procs, args.heal_scale);
  if (!same(JSON.parse(JSON.stringify(u)), state)) {
    if (initBad++ < 3) {
      const diff = Object.keys(state).filter(k => !same(JSON.parse(JSON.stringify(u[k] ?? null)), state[k]));
      console.log("init mismatch, fields:", diff.join(", "));
    }
  }
}
console.log(`unit construction: ${inits.length - initBad}/${inits.length} identical`);

// 2. fights
function replay(c) {
  const units = c.units.map(loadUnit);
  run(R, units, c.pvp, c.rng ? new PyRandom(c.rng) : null, c.max_turns, c.immortal);
  return units;
}

let exact = 0, worst = 0, worstAt = null, shown = 0;
cases.forEach((c, i) => {
  const units = replay(c);
  let ok = true;
  c.result.forEach((want, j) => {
    for (const k in want) {
      const got = units[j][k], exp = want[k];
      if (!same(got, exp)) {
        ok = false;
        if (typeof got === "number" && typeof exp === "number") {
          const rel = Math.abs(got - exp) / Math.max(1e-9, Math.abs(exp));
          if (rel > worst) { worst = rel; worstAt = `case ${i} unit ${j} ${k}: js ${got} py ${exp}`; }
        } else if (shown++ < 5) console.log(`case ${i} unit ${j} ${k}: js ${got} py ${exp}`);
      }
    }
  });
  if (ok) exact++;
});
const seeded = cases.filter(c => c.rng).length;
console.log(`fights: ${exact}/${cases.length} identical (${seeded} with random rolls)`);
if (worstAt) console.log(`largest numeric difference: ${worst.toExponential(2)} at ${worstAt}`);

// 3. speed (copying the recorded units is included)
const reps = 20, t0 = performance.now();
for (let r = 0; r < reps; r++) for (const c of cases) replay(c);
const ms = performance.now() - t0;
console.log(`speed: ${(reps * cases.length / (ms / 1000)).toFixed(0)} fights/s (${(ms * 1000 / (reps * cases.length)).toFixed(1)} µs each)`);
process.exit(exact === cases.length && initBad === 0 ? 0 : 1);
