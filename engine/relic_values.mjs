// Build-time relic values: one number per relic x class x region x mode x star (0-6), from web/compute.js on the Rust engine.
//   node engine/relic_values.mjs <page.json> <out.json> [threads] [regions.json]
// regions.json (data/region_characters.json) = a character per region (stats, level, rank, skills) and monsters of that level;
// without it every region uses the one recorded sheet and level-44 monsters (old model).
// page.json = scripts/page_data.build() without art. Used by scripts/relic_values.py; not loaded by pages.
import fs from "node:fs";
import os from "node:os";
import { Worker, isMainThread, parentPort, workerData } from "node:worker_threads";
import { Valuer } from "../web/compute.js";

const R = (p) => JSON.parse(fs.readFileSync(new URL(p, import.meta.url)));

if (isMainThread) {
  const [pageFile, outFile, th, regionsFile] = process.argv.slice(2);
  const page = JSON.parse(fs.readFileSync(pageFile));
  const tasks = [];
  for (const island of Object.keys(page.islands))
    for (const mode of ["PvE", "PvP"])
      for (const cls of Object.keys(page.classes[island])) tasks.push({ island, cls, mode });
  const n = Math.max(1, +th || Math.min(8, os.cpus().length - 1));
  const out = { cells: {}, sets: {} };
  let next = 0, live = n;
  const t0 = Date.now();
  for (let i = 0; i < n; i++) {
    const w = new Worker(new URL(import.meta.url), { workerData: { pageFile, regionsFile } });
    const feed = () => {
      if (next >= tasks.length) { w.postMessage(null); return; }
      w.postMessage(tasks[next++]);
    };
    w.on("message", (m) => {
      if (m.ready) return feed();
      const { island, cls, mode } = m.task;
      (out.cells[island] ??= {})[mode + "|" + cls] = m.gains;
      ((out.sets[island] ??= {})[mode] ??= {})[cls] = m.sets;      // { setId: [[faster %, longer %] per step, value] }
      process.stderr.write(`\r${next}/${tasks.length} cells, ${Math.round((Date.now() - t0) / 1000)} s`);
      feed();
    });
    w.on("error", (e) => { console.error(e); process.exit(1); });
    w.on("exit", () => { if (--live === 0) { fs.writeFileSync(outFile, JSON.stringify(out)); process.stderr.write("\n"); } });
  }
} else {
  const page = JSON.parse(fs.readFileSync(workerData.pageFile));
  const wasm = fs.readFileSync(new URL("../sim_port/web/sxs_sim.wasm", import.meta.url));
  const game = R("./data/game.json"), rules = R("./data/rules.json");
  // the old page scaled relic stats down by monster growth (a fixed character); with a character per region that would count twice
  if (workerData.regionsFile) for (const isl of page.islands) isl.scale = [1, 1];
  const regions = workerData.regionsFile ? JSON.parse(fs.readFileSync(workerData.regionsFile)).islands : null;
  const valuers = new Map();
  const valuerFor = async (island) => {
    if (!valuers.has(island)) {
      const c = regions?.[island];
      valuers.set(island, await Valuer.create(c
        ? { game, rules, page, sheet: c.stats, wasm, opts: { effScale: process.env.RV_NO_EFF_SCALE ? 1 : c.scale_from_curve,   // the sheet is the class-curve shape x scale_from_curve, so the base that Base-% relics multiply is too
           stageLevel: c.level, player: { level: c.level, subrank: c.subrank, subrank_idx: c.subrank_idx, skill_rank: c.skill_rank, skill_level: c.skill_level } } }
        : { game, rules, page, sheet: {}, wasm }));
    }
    return valuers.get(island);
  };
  parentPort.on("message", async (task) => {
    if (!task) return process.exit(0);
    const v = await valuerFor(task.island);
    const c = v.context(task.island, task.cls, task.mode);
    const gains = {};
    for (const id of Object.keys(page.relics))
      if (page.relics[id].island <= +task.island) gains[id] = [0, 1, 2, 3, 4, 5, 6].map((s) => v.relicGain(c, id, s));
    const sets = Object.fromEntries(page.sets.filter((s) => s.island <= +task.island).map((s) => [s.id, v.setGain(c, s)]));
    parentPort.postMessage({ task, gains, sets });
  });
  parentPort.postMessage({ ready: 1 });
}
