// Runs the battle engine from the Rust WASM build and checks it against engine\test\builds.json (Python) in Node.
//   node sim_port\js\node_battle_wasm_test.mjs   (from C:\Github\SXS; build first: see sim_port\README.md)
import { readFileSync } from "node:fs";
const wasm = readFileSync("sim_port/rust/target/wasm32-unknown-unknown/release/sxs_sim.wasm");
const { instance } = await WebAssembly.instantiate(wasm, {});
const x = instance.exports, enc = new TextEncoder(), dec = new TextDecoder();
const put = (s) => { const b = enc.encode(s); const p = x.sxs_alloc(b.length); new Uint8Array(x.memory.buffer, p, b.length).set(b); return [p, b.length]; };
const game = readFileSync("engine/data/game.json", "utf8"), rules = readFileSync("engine/data/rules.json", "utf8");
const [gp, gl] = put(game), [rp, rl] = put(rules);
x.sxsb_init(gp, gl, rp, rl);
const call = (req) => { const [p, n] = put(JSON.stringify(req)); const len = x.sxsb_call(p, n); return JSON.parse(dec.decode(new Uint8Array(x.memory.buffer, x.sxsb_result_ptr(), len))); };
const want = JSON.parse(readFileSync("engine/test/builds.json", "utf8"));
let ok = 0, n = 0;
for (const s of want.scores) {
  if ("score" in s) continue;
  const req = { op: "fight", cls: s.cls, relics: s.relics, n: s.stage ? 20 : 10 };
  if (s.pvp) req.opp = s.opp; else if (s.stage) req.stage = s.stage; else { req.boss = s.boss; req.level = 44; }
  const r = call(req); n++;
  if (r.ttk === s.ttk_ttd[0] && r.ttd === s.ttk_ttd[1] && r.win === s.win) ok++; else if (n - ok <= 4) console.log("  differs:", s.cls, s.stage ?? s.boss ?? s.opp, r, s.ttk_ttd, s.win);
}
console.log(`WASM fights: ${ok}/${n} identical to Python`);
const t = performance.now(); const tier = call({ op: "tier", cls: "Fashi", pvp: false, pools: ["11"], level: 5 });
console.log(`WASM tier list (Fashi PvE, pool 11): ${(performance.now() - t).toFixed(0)} ms, Wind best four ${tier.Wind.pick4}`);
process.exit(ok === n ? 0 : 1);
