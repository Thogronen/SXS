// Reads out\tier_list.json (tier_list.mjs), adds each top build's score at every rank level, writes out\tier_list.md (report) and updates out\tier_list.json (site data).
//   node tier_report.mjs [out]
import fs from "node:fs";
import { buildModel, rankedRules, runFight, rankScore } from "./engine_rules.mjs"; import { scenarioGroups } from "./search_rules.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"), OUT = here + (process.argv[2] || "out") + "/";
const arg = (k, d) => { const i = process.argv.indexOf(k); return i < 0 ? d : (process.argv[i + 1] ?? true); };
const T = JSON.parse(fs.readFileSync(OUT + "tier_list.json", "utf8"));
const SIMDATA = arg("--simdata", "sxs_sim_scen.json");
const SUPPRESSION = +arg("--suppression", 1.0);
const PLAYER_CR = +arg("--cr", 85800);
const PLAYER_LEVEL = +arg("--level", 45);

// ---- load suppression + region data for per-stage power-gap multiplier
const SUPP_TABLE = JSON.parse(fs.readFileSync(here + "../data/suppression.json", "utf8"));
const SUPP_UPPER = JSON.parse(fs.readFileSync(here + "../data/suppression_upper.json", "utf8")).upper;
const REGION_LIST = JSON.parse(fs.readFileSync(here + "../data/region_list.json", "utf8"));
const STAGE_REGIONS = JSON.parse(fs.readFileSync(here + "../data/stage_region_map.json", "utf8"));

function suppressionMult(stageName) {
  if (SUPPRESSION !== 1.0) return SUPPRESSION;
  const info = STAGE_REGIONS[stageName];
  if (!info) return 1.0;
  let bestMap = null, bestReg = null, bestCount = -1;
  for (const [m, regs] of Object.entries(info)) {
    for (const [r, c] of Object.entries(regs)) {
      if (c > bestCount) { bestCount = c; bestMap = m; bestReg = r; }
    }
  }
  const key = bestMap + ":" + bestReg;
  const region = REGION_LIST[key];
  if (!region || !region.recommended_cr) return 1.0;
  const rcmd = region.recommended_cr;
  const x = (PLAYER_CR - rcmd) / rcmd;
  const bands = SUPP_TABLE[PLAYER_LEVEL];
  if (!bands) return 1.0;
  let a = bands[0][1], b = bands[0][2];
  for (const [lim, pa, pb] of bands) {
    if (x >= lim) { a = pa; b = pb; } else break;
  }
  let s = Math.min(a * x + b, SUPP_UPPER);
  return s > 0 ? 1 + s : 1 / (1 - s);
}
const simD = JSON.parse(fs.readFileSync(here + "../data/" + SIMDATA, "utf8")), rulesD = JSON.parse(fs.readFileSync(here + "out_scen/rules_surv.json", "utf8"));
Object.assign(simD.search.ids, { "Healing Touch": 10020, "Void Blessing": 10060 }); const ids = simD.search.ids;
const Ms = {}, M = r => Ms[r] ??= buildModel(simD, rankedRules(rulesD, ids, { rank: r, charm_rank: r }));
const allGroups = scenarioGroups(M(6));
// Keep only groups referenced in the tier_list data
const GROUPS = {};
for (const [cls, C] of Object.entries(T.classes)) for (const L of Object.values(C.levels)) for (const g of Object.keys(L.groups)) if (allGroups[g]) GROUPS[g] = allGroups[g];
const gmean = xs => Math.exp(xs.reduce((a, x) => a + Math.log(Math.max(x, 1e-9)), 0) / xs.length);
const score = (rank, b, g, p, seeds = T.meta.metric_seeds) => gmean(GROUPS[g].map(st => { let s = 0; for (let k = 0; k < seeds; k++) { const r = runFight(M(rank), b.order.map(n => ids[n]), b.charms.map(n => ids[n]), st, 100 + k, 12, { suppressionMult: suppressionMult(st) }); s += rankScore(r[3] <= 0 ? r[0] * (1 - p) : r[0], r.kill, 12); } return s / seeds; }));
const f0 = x => Math.round(x).toLocaleString("en-US"), pc = (x, d = 1) => (x >= 0 ? "+" : "") + x.toFixed(d) + "%";
// provenance of a skill row: table-verified if every parameter is db / db-entity / derived; description-stated if one comes from the item text; assumed if one is hand / assumed
function basis(name) {
  const row = rulesD.skills[ids[name]] || rulesD.charms[ids[name]]; const s = new Set();
  (function walk(o, k) { if (!o || typeof o !== "object") return; if (k === "at_rank" || k === "rank") return; if (typeof o.src === "string") s.add(o.src); for (const [kk, v] of Object.entries(o)) walk(v, kk); })(row, "");
  return [...s].some(x => x === "hand" || x === "assumed") ? "assumed (part)" : s.has("desc") ? "description-stated (part)" : "table-verified";
}
const RK = T.meta.ranks, rl = r => RK.find(x => x.rank === r).label, short = { 6: "L0", 7: "L1", 9: "L3" };
for (const [cls, C] of Object.entries(T.classes)) for (const L of Object.values(C.levels)) if (L.rank === 6) for (const g of Object.keys(L.groups)) for (const b of L.groups[g].builds.slice(0, 5)) b.score_by_rank = Object.fromEntries(RK.map(r => [r.rank, score(r.rank, b, g, L.penalty)]));
fs.writeFileSync(OUT + "tier_list.json", JSON.stringify(T));

const o = [];
o.push(`# Solo skill-loadout tier list (rules engine, survival-aware)`, ``,
  `Generated ${T.meta.generated.slice(0, 10)} by \`tier_list.mjs\` + \`tier_report.mjs\` (sim_port\\rules). Data for the site: \`out\\tier_list.json\`.`, ``,
  `> **The model is NOT verified against the real game.** Every number below is an expected value of the rules-as-data fight engine (one player against the monsters of a stage, ${T.meta.turns} engine turns, no party, no PvP). Rankings tell which builds the model prefers, not what you will measure in game. Values carry a basis tag: **table-verified** (read from the game tables), **description-stated** (from the game's own skill text), **user-measured** (your in-game observation), **assumed** (a modelling choice).`, ``,
  `## 1. Rank mapping (Legendary quality, stars -> engine rank)`, ``,
  `| item | value | basis |`, `|---|---|---|`,
  `| Quality names | Common < Rare < Epic < **Legendary** < Mythic < Divine < Immortal (strings "Quality - Legendary" etc.; colours White, Blue, Purple, **Orange**, Gold, Red, Rainbow) | table-verified |`,
  `| Skill rank ladder | TbSkillRankInfo: ranks 1-2 Blue, 3-5 Purple, **6-9 Orange**, 10-15 Gold, 16-23 Red, 24-34 Rainbow; column RankAddition counts 0, 1, 2, 3 inside Orange | table-verified |`,
  `| **Legendary 0 stars = rank 6**, 1 star = 7, 2 stars = 8, 3 stars = 9 | the first Orange rank is the quality's base rank (TbItemInfo.Rank of Orange skills = 6); RankAddition 0..3 = the stars | table-verified for the ladder, **assumed** that "stars" in the UI are the RankAddition steps |`,
  `| Engine rank = curve index | the rank curves (2010 for player damage, 3000/3001/3030 for buffs, 3021 charms) have an entry per TbSkillRankInfo rank 1..34 | table-verified; that the in-game "stars" use the same index is assumed |`,
  `| Highest Legendary rank | rank 9 (3 stars): "max available" in the sensitivity view. Mythic starts at rank 10 (not run here; the rank tables exist for 10, see rank_tabs.py) | table-verified |`,
  `| Charms | treated like skills: charm rank = the same level as the skills | **assumed** (the old placeholder was rank 3 for skills and the character export value for charms) |`, ``,
  `The old build used placeholder rank 3 for every skill. All lists below set every skill and charm to the level named; nothing else changed.`, ``,
  `## 2. What is scored`, ``,
  `- Scenario groups: ${Object.entries(T.classes).flatMap(([c, C]) => Object.values(C.levels).flatMap(L => Object.keys(L.groups))).filter((v, i, a) => a.indexOf(v) === i).join(", ")}. Score of a build = mean over seeds, geometric mean over the group's stages.`,
  `- **Survival score** = damage dealt, multiplied by (1 - death penalty) in fights where the player ends at 0 HP. Penalty **0.5** and **0.9** (user decision; solo death = stuck, so survival matters). Healing costs nothing (potions are free vendor items, user decision): heal skills only compete for the four loadout slots. A fight is a fixed window of ${T.meta.turns} engine turns (every actor's action counts as a turn; assumed).`,
  `- Also shown: **death rate**, **damage taken** (% of the player's max HP, mean per fight, model), **kill speed** = % of the stage's total monster HP dealt by engine turn 4 and by turn 12 (the engine does not track kills, overkill and shields are not subtracted, so more than 100% means overkill).`,
  `- Ingredient bases: skill factors, cooldowns, rank curves, monster stats, monster skills: table-verified. Chain/pull/falloff readings: table + description-stated. Break bar scale 0.375: user-measured (one observation). Burn/tick timing, buff stacking, monster skill order and monster skill rank 3, charm stat conversion: assumed. Unstable Aura value (.45 table vs .40 old): open. Pet not used. Tier cut-offs (S >= 98% of the group's best, A >= 94, B >= 88, C >= 78): assumed convention.`,
  `- Pools: Sorcerer = ${T.classes.Sorcerer?.pool.length ?? "-"} skills (Sorcerer's own + Mage skills; **assumed** that Mage skills stay usable after promotion; summons and skills without a modelled effect left out). Charms: equipped set ${T.meta.charms_default.join(", ")}, swaps from ${T.meta.charm_pool.length} charms. The engine has one player stat block (your Sorcerer line), so **Mage** is "Mage skills with the Sorcerer's stats"; Warrior, Duelist, Knight and Sage are not run (no stat block, would be meaningless).`,
  `- Search: every 4-skill set of the pool is scored (${T.meta.screen_seeds} seeds per stage, canonical slot order), then the top ${T.meta.top_k} sets and the best set of each element style are re-run with the best slot order and charm swaps, and finally re-scored here with ${T.meta.metric_seeds} seeds. Noise: differences of about 1-2% between neighbouring builds are within noise.`, ``);
const gname = g => g.startsWith("region:") ? `Region ${g.split(":")[1]}` : g === "packs" ? "Packs" : g === "bosses" ? "Bosses" : g === "shielded" ? "Shielded" : g;
const bt = (L, g, n) => { const rows = L.groups[g].builds.slice(0, n), r = [`| # | tier | skills (cast order) | charms | score L0 | L1 | L3 | deaths | dmg taken | HP dealt t4 / t12 | charm gain |`, `|---|---|---|---|---|---|---|---|---|---|---|`];
  rows.forEach((b, i) => { const sb = b.score_by_rank; const cv = b.charm_variants; r.push(`| ${i + 1} | ${b.tier} | ${b.order.join(" > ")} | ${b.charms.join(", ")} | ${f0(sb[6])} | ${f0(sb[7])} (${pc(100 * (sb[7] / sb[6] - 1))}) | ${f0(sb[9])} (${pc(100 * (sb[9] / sb[6] - 1))}) | ${(100 * b.death_rate).toFixed(0)}% | ${b.taken_pct_maxhp.toFixed(0)}% | ${b.hp_cleared_t4_pct.toFixed(0)}% / ${b.hp_cleared_t12_pct.toFixed(0)}% | ${pc(100 * (cv.best_score / cv.default_score - 1))} |`); }); return r.join("\n"); };
let sec = 3;
for (const [cls, C] of Object.entries(T.classes)) {
  o.push(`## ${sec++}. ${cls}${cls === "Mage" ? " (Mage skills, Sorcerer stats)" : " (your class)"}`, ``);
  const L6 = Object.values(C.levels).find(L => L.rank === 6);
  for (const g of Object.keys(L6.groups)) {
    o.push(`### ${cls}: ${gname(g)}`, ``);
    for (const p of T.meta.penalties) {
      const L = C.levels[`6|${p}`]; o.push(`**Top builds at Legendary 0 stars, death penalty ${p}** (score columns = the same build ranked up: L0 = rank 6, L1 = rank 7, L3 = rank 9; "score" is the survival score at that penalty)`, ``, bt(L, g, 5), ``);
    }
    // styles
    o.push(`**Style comparison** (best build per element style, refined; "close" = within 5% of the best)`, ``, `| penalty | style | skills | score L0 | tier | gap to best | deaths | dmg taken |`, `|---|---|---|---|---|---|---|---|`);
    for (const p of T.meta.penalties) { const L = C.levels[`6|${p}`].groups[g], top = L.builds[0].score; for (const [st, b] of Object.entries(L.styles).sort((a, b) => b[1].score - a[1].score)) { const gap = 100 * (b.score / top - 1); o.push(`| ${p} | ${st === "Light" ? "Light (lightning)" : st} | ${b.order.join(" > ")} | ${f0(b.score)} | ${b.tier} | ${gap === 0 ? "best" : pc(gap)}${gap > -5 && gap < 0 ? " **close**" : ""} | ${(100 * b.death_rate).toFixed(0)}% | ${b.taken_pct_maxhp.toFixed(0)}% |`); } }
    o.push(``);
    // Build tiers table: all builds tiered
    o.push(`**All builds by tier** (tier = score ÷ best score of group; S ≥ 98%, A ≥ 94%, B ≥ 88%, C ≥ 78%, else D)`, ``, `| tier | skills (cast order) | charms | score | deaths | dmg taken | charm default→best |`, `|---|---|---|---|---|---|---|`);
    for (const p of T.meta.penalties) {
      const L = C.levels[`6|${p}`].groups[g];
      o.push(`**Death penalty ${p}**`, ``);
      for (const b of L.builds) {
        const cv = b.charm_variants;
        o.push(`| ${b.tier} | ${b.order.join(" > ")} | ${b.charms.join(", ")} | ${f0(b.score)} | ${(100 * b.death_rate).toFixed(0)}% | ${b.taken_pct_maxhp.toFixed(0)}% | ${pc(100 * (cv.best_score / cv.default_score - 1))} |`);
      }
      o.push(``);
    }
    o.push(``);
    for (const p of T.meta.penalties) {
      const S = C.sensitivity[`${p}|${g}`]; o.push(`**Rank sensitivity, penalty ${p}**: best Legendary-0 build (${S.base_build.order.join(" > ")}; ${S.base_build.charms.join(", ")}), one part raised alone, others stay at L0. Gain = change in survival score. "Worth upgrading" = gain at L3 of 2% or more (assumed threshold).`, ``, `| part | kind | to L1 | to L3 | worth upgrading |`, `|---|---|---|---|---|`);
      const a = S.steps[0].parts, b = S.steps[1].parts; a.forEach((x, i) => o.push(`| ${x.part} | ${x.kind} | ${pc(x.gain_pct)} | ${pc(b[i].gain_pct)} | ${b[i].gain_pct >= 2 ? "**yes**" : ""} |`));
      o.push(`| all four skills | | ${pc(S.steps[0].skills_all_gain_pct)} | ${pc(S.steps[1].skills_all_gain_pct)} | |`, `| all four charms | | ${pc(S.steps[0].charms_all_gain_pct)} | ${pc(S.steps[1].charms_all_gain_pct)} | |`, `| everything | | ${pc(S.steps[0].everything_gain_pct)} | ${pc(S.steps[1].everything_gain_pct)} | |`, `| the best build at that level (may be a different build) | | ${pc(S.steps[0].best_at_level_gain_pct)} | ${pc(S.steps[1].best_at_level_gain_pct)} | |`, ``);
    }
  }
}
fs.writeFileSync(OUT + "tier_list.md", o.join("\n") + "\n");
console.log("written", o.length, "lines");
