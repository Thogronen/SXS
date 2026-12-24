// usage: node node_bench.mjs [quick,fast,thorough] [seeds]
import fs from "node:fs";
import { buildModel } from "./engine.mjs";
import { LocalRunner, recommend, show } from "./search.mjs";
const D = JSON.parse(fs.readFileSync(new URL("../data/sxs_sim.json", import.meta.url)));
const M = buildModel(D);
const modes = (process.argv[2] || "quick,fast,thorough").split(","), nseeds = +(process.argv[3] || 3);
for (const mode of modes) for (let seed = 1; seed <= nseeds; seed++) {
  const rt = new LocalRunner(M);
  const r = await recommend(M, rt, { mode, seed });
  show(r);
}
