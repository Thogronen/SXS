// One against one: smoke test and invariants of runDuel.   node test_duel.mjs
import fs from "fs";
import { execFileSync } from "child_process";
import * as B from "./engine_rules.mjs";
const here = new URL(".", import.meta.url), read = f => JSON.parse(fs.readFileSync(new URL(f, here)));
const data = read("../data/sxs_sim.json"), rules = read("out_all/rules_surv.json");
const id = n => +Object.entries(rules.skills).find(([, v]) => v.name === n)[0];
const M = () => B.buildModel(data, rules, { arena: true });
const fighter = names => ({ M: M(), order: names.split(",").map(id), charms: data.search.equipped.map(n => data.search.ids[n]) });
const X = "Frosty Nova,Ice Spike,Iron Thorn,Fireball";
function many(p, q, n = 200, opts = {}) {
  const a = fighter(p), b = fighter(q); const t = { a: 0, b: 0, draw: 0, turns: 0, dealt: [0, 0], scale: 0 };
  for (let i = 0; i < n; i++) { const r = B.runDuel(a, b, 1000 + i, opts); t[r.winner === 0 ? "a" : r.winner === 1 ? "b" : "draw"]++; t.turns += r.turns / n; t.dealt[0] += r.dealt[0] / n; t.dealt[1] += r.dealt[1] / n; t.scale = r.scale; }
  return t;
}
let bad = 0; const check = (name, ok, info) => { console.log((ok ? "ok   " : "FAIL ") + name, info ?? ""); if (!ok) bad++; };
const m = many(X, X);
check("same build against itself: both win sometimes and neither far more", m.a > 0 && m.b > 0 && Math.abs(m.a - m.b) < 0.25 * 200, JSON.stringify(m));
const w = many(X, "Ice Spike");
check("four Techniques beat one of them", w.a > w.b, JSON.stringify(w));
const s = many(X, "Ice Spike");
check("the same seeds give the same result", JSON.stringify(s) === JSON.stringify(w));
const none = many(X, X, 50, { scale: 0 });
check("with all damage scaled to 0 nobody dies", none.draw === 50, JSON.stringify(none));
// the Rust engine (bin rules_duel) must give the same duels, figure for figure
const exe = process.env.RULES_DUEL_EXE;
if (exe) {
  const names = Object.values(rules.skills).map(v => v.name);
  let seed = 7; const pick = () => { const out = []; while (out.length < 4) { seed = (seed * 48271) % 2147483647; const n = names[seed % names.length]; if (!out.includes(n)) out.push(n); } return out.join(","); };
  let cases = 0, differ = [], failed = [];
  for (let i = 0; i < +(process.env.DUEL_CASES || 40); i++) {
    const p = pick(), q = pick();
    let js; try { const a = fighter(p), b = fighter(q); js = [0, 1, 2, 3, 4].map(k => { const r = B.runDuel(a, b, 1000 + k); return [r.winner, r.turns, r.scale, ...r.dealt, ...r.hp]; }); } catch (e) { failed.push(p + " | " + q + " js " + e.message); continue; }
    let rs; try { rs = JSON.parse(execFileSync(exe, [p, q, "--fights", "5", "--json"], { cwd: new URL("..", here), stdio: ["ignore", "pipe", "pipe"] })); } catch (e) { failed.push(p + " | " + q + " rust " + String(e.stderr).slice(0, 200)); continue; }
    js.forEach((r, k) => { cases++; if (r.some((v, j) => v !== rs[k][j])) differ.push(p + " | " + q + " seed " + k + " js " + JSON.stringify(r) + " rust " + JSON.stringify(rs[k])); });
  }
  check("Rust and JS duels identical", !differ.length && !failed.length, `${cases} duels, ${differ.length} differ, ${failed.length} failed`);
  for (const d of [...failed, ...differ].slice(0, 5)) console.log("   " + d);
}
console.log(bad ? bad + " failed" : "all ok"); process.exit(bad ? 1 : 0);
