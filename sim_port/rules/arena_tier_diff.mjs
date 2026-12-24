// Compare top skill builds from out/tier_list.json under standard vs Arena rules (26004 Beauty of Balance I + 26005/26025 Swift Resolution).
// Usage: node sim_port/rules/arena_tier_diff.mjs
import fs from "node:fs";
import { buildModel, rankedRules, runFight } from "./engine_rules.mjs";
import { scenarioGroups } from "./search_rules.mjs";

const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const simData = JSON.parse(fs.readFileSync(here + "../data/sxs_sim_scen.json", "utf8"));
const rulesData = JSON.parse(fs.readFileSync(here + "out/rules_surv.json", "utf8"));
const tierData = JSON.parse(fs.readFileSync(here + "out/tier_list.json", "utf8"));

const ids = simData.search.ids;
const GROUPS = scenarioGroups(buildModel(simData, rulesData));
const SEEDS = [1, 2, 3, 4];

function evalSet(M, order, charms, stages, turns = 20) {
  let dealt = 0, alive = 0, total = 0;
  for (const st of stages) {
    for (const seed of SEEDS) {
      const r = runFight(M, order, charms, st, seed, turns);
      dealt += r[0];
      if (r[4] === 0) alive++;
      total++;
    }
  }
  return { meanDealt: dealt / total, survRate: alive / total };
}

const outLines = [
  "# Arena Preset Skill Tier Shift (`26004` + `26005`/`26025`)",
  "",
  "Evaluated on `sim_port/rules/engine_rules.mjs` (`arena: true`: `-80%` Char DMG, `-66.66%` Ailment rate, Turn 12+ `+10%` DMG / `-20%` Heal & Shield per turn).",
  "**Note:** Summon skills (`mode === \"summon\"`) are not yet simulated on the grid in `engine_rules.mjs`; in the real game, summons only take `-40%` DMG vs `-80%` for player skills.",
  ""
];

for (const [cls, cdata] of Object.entries(tierData.classes)) {
  const levelKey = Object.keys(cdata.levels)[0]; // e.g. "6|0"
  const L = cdata.levels[levelKey];
  const rankNum = Number(levelKey.split("|")[0]);
  const rSpec = { rank: rankNum, charm_rank: rankNum, ranks: {}, charm_ranks: {} };

  outLines.push(`## ${cls} (Rank ${rankNum})`);
  for (const [grp, gdata] of Object.entries(L.groups)) {
    const stages = GROUPS[grp];
    const builds = gdata.builds.slice(0, 8);
    const Mstd = buildModel(simData, rulesData, { arena: false });
    const Mare = buildModel(simData, rulesData, { arena: true });

    const scored = builds.map(b => {
      const ord = b.order.map(n => ids[n]);
      const chm = b.charms.map(n => ids[n]);
      const s0 = evalSet(Mstd, ord, chm, stages);
      const s1 = evalSet(Mare, ord, chm, stages);
      return {
        set: b.order.join(" + "),
        style: b.style,
        stdDealt: s0.meanDealt,
        areDealt: s1.meanDealt,
        ratio: s1.meanDealt / Math.max(1, s0.meanDealt),
        stdSurv: s0.survRate,
        areSurv: s1.survRate,
      };
    });
    scored.sort((a, b) => b.areDealt - a.areDealt);

    outLines.push(`### ${grp}`);
    outLines.push("| Arena Rank | Build | Style | Std DMG | Arena DMG | Ratio | Arena Surv |");
    outLines.push("|---|---|---|---|---|---|---|");
    scored.forEach((x, idx) => {
      outLines.push(`| #${idx + 1} | ${x.set} | ${x.style} | ${Math.round(x.stdDealt).toLocaleString()} | ${Math.round(x.areDealt).toLocaleString()} | ${(x.ratio * 100).toFixed(1)}% | ${(x.areSurv * 100).toFixed(0)}% |`);
    });
    outLines.push("");
  }
}

const outPath = here + "../../notes/arena_skill_tiers.md";
fs.writeFileSync(outPath, outLines.join("\n"));
console.log("Wrote", outPath);
