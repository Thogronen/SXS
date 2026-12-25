// Put one island's character and monsters (stat_data/island.json, island.py) on a copy of the test scenario. Call it before the class bonuses.
import fs from "node:fs"; import { fileURLToPath } from "node:url";
const HERE = fileURLToPath(new URL(".", import.meta.url)), rd = f => JSON.parse(fs.readFileSync(f, "utf8"));
const MAIN = ["Attack", "MaxHp", "Defence", "Speed"], REF = ["Golem", "boss: Sylvanwolf Chieftain", "boss: Spider Queen", "boss: Chaos Hound", "boss: Yamata no Orochi"];
const median = a => { const s = [...a].sort((x, y) => x - y); return (s[(s.length - 1) >> 1] + s[s.length >> 1]) / 2; };
export const islands = () => rd(HERE + "stat_data/island.json");
export const islandRules = i => rd(`${HERE}stat_data/island/${i}/rules_surv.json`);
const EL = ["Wind", "Water", "Fire", "Light", "Dark"];
// The character keeps pace with the island's bosses: each secondary stat is at least the boss stat that works against it, as the measured sheet's damage
// bonus and reduction match its own island's bosses (4.0% / 3.8% against 3.9% / 4.1%). A rule, not a measurement on the later islands.
function keepPace(P, { pct, ratio }) {
  const up = (k, v) => (P[k] = Math.max(P[k] || 0, v));
  up("DmgAddPercent", pct.DmgReducePercent); up("DmgReducePercent", pct.DmgAddPercent);
  up("CritRatePercent", pct.CritAvoidPercent); up("CritAvoidPercent", pct.CritRatePercent);
  up("BlockAvoidPercent", pct.BlockPercent); up("BlockPercent", pct.BlockAvoidPercent);
  for (const [mine, theirs] of [["ElementMaster", "ElementResistance"], ["ElementResistance", "ElementMaster"], ["KongFuMaster", "KongFuResistance"], ["KongFuResistance", "KongFuMaster"], ["EffectRate", "EffectDodge"], ["EffectDodge", "EffectRate"]]) up(mine, ratio[theirs] * P["Base" + mine]);
  for (const e of EL) { up(e + "DamageAdd", ratio[e + "DamageReduce"] * P.BaseElementAdd); up(e + "DamageReduce", ratio[e + "DamageAdd"] * P.BaseElementReduce); }
}
export function onIsland(sim, isl, kept = true) {
  const d = structuredClone(sim), P = d.player.stats, ref = Object.fromEntries(MAIN.map(k => [k, median(REF.flatMap(s => sim.stages[s].kinds.map(m => m.stats[k])))]));
  d.player.level = isl.level; d.player.rank_scale = isl.rank_scale;
  for (const k of MAIN) P[k] = isl.main[k];
  if (kept) keepPace(P, isl);
  for (const S of Object.values(d.stages)) {
    S.level = isl.level;
    for (const { stats: m } of S.kinds) {
      for (const k of MAIN) m[k] *= isl.boss[k] / ref[k];
      for (const [n, v] of Object.entries(isl.pct)) m[n] = v;
      for (const [n, v] of Object.entries(isl.ratio)) { const base = n.endsWith("DamageAdd") ? "BaseElementReduce" : n.endsWith("DamageReduce") ? "BaseElementAdd" : "Base" + n; m[n] = v * m[base]; }
      m.RankScale = isl.rank_scale;
    }
  }
  return d;
}
export const GROUPS = { boss: ["Golem", "boss: Sylvanwolf Chieftain", "boss: Spider Queen", "boss: Chaos Hound", "boss: Yamata no Orochi"], packs: ["farm wolves", "farm rider pack", "slime boss pack", "pack: Rockwolf pair", "pack: Feywolf riders"], arena: ["boss: Fallen Hero", "shield: Shielded Wolf Warrior"] };
// one class on one island: the island's sheet with that class's bonuses (prof = stat_data/profiles.json). kept = stats keep pace with the bosses
export function character(sim, prof, i, c, kept = true) {
  const d = onIsland(sim, islands()[i], kept), P = d.player.stats, C = prof.classes[`${i}|${c}`], mage = prof.classes["0|Shushi"].main;
  for (const k of ["DamageAdd", "DamageReduce"]) { const m = EL.reduce((a, e) => a + P[e + k], 0) / 5; for (const e of EL) P[e + k] = m; }
  P.KongFuMaster = P.ElementMaster; P.BlockAvoidPercent = kept ? islands()[i].pct.BlockPercent : 0;      // the sheet is a Mage's: its Accuracy and main-stat bonus are replaced by this class's
  P.BlockValuePercent += 1;      // every sub-rank gives +100% block strength; the exported sheet lacks it
  for (const [k, v] of Object.entries(C.main)) P[k] *= (1 + v) / (1 + mage[k]);
  for (const [k, v] of Object.entries(C.add)) P[k] = (P[k] || 0) + v;
  return d;
}
