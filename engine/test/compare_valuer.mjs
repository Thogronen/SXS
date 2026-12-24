// Valuer (web/compute.js) on build.js vs on the Rust engine (WASM): relic gains and set gains must be identical.
import fs from "node:fs";
import { Valuer } from "../../web/compute.js";
const R = (p) => JSON.parse(fs.readFileSync(new URL(p, import.meta.url)));
const game = R("../data/game.json"), rules = R("../data/rules.json");
const pageFile = process.argv[2];
const page = JSON.parse(fs.readFileSync(pageFile));
const wasm = fs.readFileSync(new URL("../../sim_port/web/sxs_sim.wasm", import.meta.url));
const init = { game, rules, page, sheet: {} };
const A = new Valuer(game, rules, page, {}), B = await Valuer.create({ ...init, wasm });
let n = 0, bad = 0;
for (const island of Object.keys(page.islands).slice(0, 3)) for (const mode of ["PvE", "PvP"]) for (const cls of Object.keys(page.classes[island]).slice(0, 2)) {
  const ca = A.context(island, cls, mode), cb = B.context(island, cls, mode);
  const ids = Object.keys(A.relicsAt.get(island) ?? new Map([...A.G.relics({ level: page.islands[island].level })].map(r => [r.id, r]))).slice(0, 6);
  const rel = [...A.G.relics({ level: page.islands[island].level })].slice(0, 8).map(r => r.id);
  for (const id of rel) for (const s of [0, 6]) { n++; if (A.relicGain(ca, id, s) !== B.relicGain(cb, id, s)) bad++; }
  if (mode === "PvE") { const set = page.sets[0]; n++; if (JSON.stringify(A.setGain(ca, set)) !== JSON.stringify(B.setGain(cb, set))) bad++; }
}
console.log(`valuer: ${n - bad}/${n} identical`); process.exit(bad ? 1 : 0);
