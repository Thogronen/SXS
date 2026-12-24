// WASM petrun (sxsb_init_pets) vs recorded Python pet runs (pets_rec.json): must be bit-identical.
import fs from "node:fs";
const R = (p) => fs.readFileSync(new URL(p, import.meta.url));
const { instance } = await WebAssembly.instantiate(R("../web/sxs_sim.wasm"), {});
const x = instance.exports, enc = new TextEncoder(), dec = new TextDecoder();
const put = (s) => { const b = enc.encode(s), p = x.sxs_alloc(b.length); new Uint8Array(x.memory.buffer, p, b.length).set(b); return [p, b.length]; };
const [g, r, pe] = [put(R("../../engine/data/game.json").toString()), put(R("../../engine/data/rules.json").toString()), put(R("../data/pets.json").toString())];
x.sxsb_init_pets(g[0], g[1], r[0], r[1], pe[0], pe[1]);
const call = (q) => { const [p, n] = put(JSON.stringify(q)); const l = x.sxsb_call(p, n); return JSON.parse(dec.decode(new Uint8Array(x.memory.buffer, x.sxsb_result_ptr(), l))); };
const rec = JSON.parse(R("../data/battle_rec/pets_rec.json"));
const fights = [{ stage: "boss Golem lv44" }, { stage: "boss Geocrusher (dungeon)" }, { stage: "boss Golem lv50" }];
let n = 0, bad = 0; const t0 = performance.now();
for (const cls of [...new Set(rec.map(r => r.cls))]) {
  const stats = call({ op: "character", cls })[0];
  const rs = rec.filter(r => r.cls === cls && r.mode === "main");
  const out = call({ op: "petrun", cls, stats, fights, pets: rs.map(r => ({ name: r.name, level: r.level, rank: r.rank, skl: r.skl, share: r.share, gs: r.gs, flat: r.flat, buff: r.buff, subs: r.subs, apt: r.apt })) });
  rs.forEach((r, i) => { n++; if (JSON.stringify(out[i]) !== JSON.stringify(r.res)) bad++; });
}
console.log(`wasm petrun: ${n - bad}/${n} identical, ${((performance.now() - t0) / n).toFixed(2)} ms per run`); process.exit(bad ? 1 : 0);
