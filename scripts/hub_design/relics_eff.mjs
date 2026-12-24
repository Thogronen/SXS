// Base stats per island and class line, for the Power estimate. node relics_eff.mjs <regions.json>
import fs from "node:fs"; import { Game } from "../../engine/build.js"; import { Valuer } from "../../web/compute.js";
const R = (p) => JSON.parse(fs.readFileSync(p)), G = R(new URL("../../engine/data/game.json", import.meta.url)), rules = R(new URL("../../engine/data/rules.json", import.meta.url)), I = R(process.argv[2]), o = {};
for (const [i, c] of Object.entries(I)) { const g = new Game(G, rules, Valuer.player(G, c.stats, { level: c.level, subrank: c.subrank, subrank_idx: c.subrank_idx, skill_rank: c.skill_rank, skill_level: c.skill_level }));
  o[i] = {}; for (const cls of ["Shushi", "Xianzhe", "Huwei", "Doushi", "Fashi", "Zhanshi"]) { const e = g.character(cls)[1]; o[i][cls] = Object.fromEntries(["Attack", "Defence", "MaxHp", "Speed"].map((k) => ["Base" + k, Math.round((e["Base" + k] || 0) * c.scale_from_curve)])); } }
console.log(JSON.stringify(o));
