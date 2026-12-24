// Relic values against packs and each event, same method as engine/relic_values.mjs (which has bosses and the Arena). node relics_modes.mjs <in.json> <out.json>
import fs from "node:fs"; import os from "node:os"; import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads";
import { Valuer } from "../../web/compute.js";
const R = (p) => JSON.parse(fs.readFileSync(p));
if (isMainThread) {
  const [inF, outF] = process.argv.slice(2), I = R(inF), tasks = [], out = {}; let next = 0; const t0 = Date.now();
  for (const isl of Object.keys(I.modes)) for (const m of Object.keys(I.modes[isl])) for (const cls of Object.keys(I.page.classes[isl])) tasks.push([isl, m, cls]);
  const n = Math.min(tasks.length, Math.max(2, os.cpus().length - 2)); let live = n;
  for (let i = 0; i < n; i++) { const w = new Worker(new URL(import.meta.url), { workerData: { inF } }), feed = () => w.postMessage(next < tasks.length ? tasks[next++] : null);
    w.on("message", (x) => { if (x.t) { const [a, b, c] = x.t; ((out[a] ??= {})[b] ??= {})[c] = x.v; } feed(); }); w.on("error", (e) => { console.error(e); process.exit(1); });
    w.on("exit", () => { if (--live === 0) { fs.writeFileSync(outF, JSON.stringify(out)); console.log(tasks.length, "runs", Math.round((Date.now() - t0) / 1000), "s"); } }); }
} else {
  const I = R(workerData.inF), wasm = fs.readFileSync(process.env.SXS_WASM || new URL("../../sim_port/web/sxs_sim.wasm", import.meta.url)), rules = R(new URL("../../engine/data/rules.json", import.meta.url)), V = {};
  for (const x of Object.values(I.page.islands)) x.scale = [1, 1];
  const get = async (isl) => { const c = I.regions[isl]; return V[isl] ??= await Valuer.create({ game: I.game, rules, page: I.page, sheet: c.stats, wasm, opts: { effScale: c.scale_from_curve, stageLevel: c.level, player: { level: c.level, subrank: c.subrank, subrank_idx: c.subrank_idx, skill_rank: c.skill_rank, skill_level: c.skill_level } } }); };
  parentPort.on("message", async (t) => { if (!t) return process.exit(0);
    const [isl, m, cls] = t, v = await get(isl), spec = I.modes[isl][m], c0 = v.context(isl, cls, "PvE");
    const fights = spec.stages.map((s) => v.G.stage(s, { level: v.stageLevel, team: false })), base = v.times(cls, c0.stats, fights, false);
    const blend = (x) => spec.dps ? x.reduce((a, [k]) => a - Math.log(k), 0) / x.length : v.blend(cls, x), c = { ...c0, fights, base, zero: blend(base) };
    v.value = (cc, times) => Math.round(1e4 * (blend(times) - cc.zero));
    const r = {}; for (const id of Object.keys(I.page.relics)) if (I.page.relics[id].island <= +isl) r[id] = [0, 1, 2, 3, 4, 5, 6].map((s) => v.relicGain(c, id, s));
    const sets = Object.fromEntries(I.page.sets.filter((s) => s.island <= +isl).map((s) => [s.id, v.setGain(c, s)])); delete v.value;
    parentPort.postMessage({ t, v: { r, sets, base } }); });
  parentPort.postMessage({});
}
