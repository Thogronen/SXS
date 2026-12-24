// Badge advice (op "badges") from the WASM build against the native engine: same numbers, and how long it takes.
//   node sim_port\js\node_badges_wasm_test.mjs   (from C:\Github\SXS; build both first: see sim_port\README.md)
import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
const cli = process.env.BATTLE_CLI ?? "sim_port/rust/target/release/battle_cli.exe";
const { instance } = await WebAssembly.instantiate(readFileSync("sim_port/rust/target/wasm32-unknown-unknown/release/sxs_sim.wasm"), {});
const x = instance.exports, enc = new TextEncoder(), dec = new TextDecoder();
const put = (s) => { const b = enc.encode(s); const p = x.sxs_alloc(b.length); new Uint8Array(x.memory.buffer, p, b.length).set(b); return [p, b.length]; };
x.sxsb_init(...put(readFileSync("engine/data/game.json", "utf8")), ...put(readFileSync("engine/data/rules.json", "utf8")));
const call = (req) => { const len = x.sxsb_call(...put(JSON.stringify(req))); return dec.decode(new Uint8Array(x.memory.buffer, x.sxsb_result_ptr(), len)); };
const pools = JSON.parse(readFileSync("sim_port/data/relic_pulls.json", "utf8")).pools;
const own = (n) => pools.slice(0, 3).flatMap((p) => p.relics.filter((_, i) => i % n === 0)).map((id, i) => ({ id, star: i % 3 }));
const slots = Object.fromEntries(["Wind", "Water", "Fire", "Light", "Dark"].map((e) => [e, [9, 9, 9, 9]]));
const base = { op: "badges", cls: "Shushi", slots, held: { 301: 300, 302: 200, 303: 60, 304: 20, 311: 30 }, fights: [{ boss: 1293, level: 64 }] };
const cases = [{ ...base, relics: [], regions: [11] }, { ...base, relics: own(3), regions: [11, 21, 31] }, { ...base, relics: own(2), regions: pools.map((p) => p.id), target: { id: pools[1].relics[40], star: 3 } },
  { ...base, relics: own(2), regions: [11, 21, 31, 41, 42], by: "power" }, { ...base, relics: [], regions: [999] }, { ...base, relics: [1], regions: [11] }];
const near = (a, b) => typeof a === "number" && typeof b === "number" ? Math.abs(a - b) <= 1e-3 * Math.max(1, Math.abs(a)) : a && b && typeof a === "object" ? Object.keys(a).length === Object.keys(b).length && Object.keys(a).every((k) => near(a[k], b[k])) : a === b;
const native = spawnSync(cli, ["engine/data/game.json", "engine/data/rules.json"], { input: cases.map((c) => JSON.stringify(c)).join("\n") + "\n", encoding: "utf8", maxBuffer: 1 << 28 }).stdout.trim().split("\n");
let ok = 0;
cases.forEach((c, i) => {
  const t = performance.now(), got = JSON.parse(call(c)), ms = performance.now() - t, want = JSON.parse(native[i]), same = near(got, want) && ("error" in got) === (i >= 4);
  ok += same; console.log(`  ${c.regions.length} regions, ${c.relics.length} relics: ${ms.toFixed(0)} ms, ${same ? "same as native" : "DIFFERS"}${got.error ? ` (${got.error})` : ""}`);
});
console.log(`WASM badge advice: ${ok}/${cases.length} same as native`);
process.exit(ok === cases.length ? 0 : 1);
