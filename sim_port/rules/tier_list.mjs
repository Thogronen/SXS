// Solo skill-loadout tier list per scenario group (packs / bosses / shielded), per class pool, per rank level, per death penalty.
//   node tier_list.mjs [--workers N] [--classes Sorcerer,Mage] [--quick] [--out out]       -> out\tier_list.json (data for the site) ; tier_report.mjs writes out\tier_list.md from it
// Method (all on the rules-driven survival engine; model expected values, NOT verified against the real game):
//  1. screen: search mode "exact" = every 4-skill set of the class pool, default equipped charms, canonical pool order, at the rank level, objective survival with death_penalty p.
//  2. refine: the best sets (top K per group + the best set of each element style) go through the recommender again as a one-set pool (best slot order, charm swaps).
//  3. metrics: each refined build is re-run here (8 seeds x every stage of the group): survival score, death rate, damage taken (% of max HP), share of the stage HP dealt by engine turn 4 and 12.
//  4. build tiers: tier of a build = its score / best score of the group (S >= .98, A >= .94, B >= .88, C >= .78, else D; the cut-offs are a convention = assumed).
//  5. rank sensitivity: the best build of the lowest rank level, each skill / charm raised alone to the higher levels (gain in score), all at once.
//  6. charm variants per build: score with default charms, score with best charm swap set.
import fs from "node:fs"; import os from "node:os";
import { buildModel, rankedRules, runFight, newFight, rankScore } from "./engine_rules.mjs";
import { scenarioGroups } from "./search_rules.mjs"; import { createSearchPool } from "./search_pool.mjs";
const here = new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const arg = (k, d) => { const i = process.argv.indexOf(k); return i < 0 ? d : (process.argv[i + 1] ?? true); };
const WORKERS = +arg("--workers", Math.max(2, os.cpus().length)), QUICK = process.argv.includes("--quick"), OUT = here + arg("--out", "out") + "/";
const CLASSES = String(arg("--classes", "Doushi,Shushi,Fashi")).split(",");
const STATS_FILE = arg("--statsfile", null);
const SIMDATA = arg("--simdata", "sxs_sim_scen.json");
const ONLY_GROUPS = arg("--groups", null);
const SUPPRESSION = +arg("--suppression", 1.0);
const PLAYER_CR = +arg("--cr", 85800);
const PLAYER_LEVEL = +arg("--level", 45);
const PER_REGION = process.argv.includes("--per-region");

// ---- load suppression + region data for per-stage power-gap multiplier
const SUPP_TABLE = JSON.parse(fs.readFileSync(here + "../data/suppression.json", "utf8"));
const SUPP_UPPER = JSON.parse(fs.readFileSync(here + "../data/suppression_upper.json", "utf8")).upper;
const REGION_LIST = JSON.parse(fs.readFileSync(here + "../data/region_list.json", "utf8"));
const STAGE_REGIONS = JSON.parse(fs.readFileSync(here + "../data/stage_region_map.json", "utf8"));

function suppressionMult(stageName) {
  if (SUPPRESSION !== 1.0) return SUPPRESSION;  // flat override
  const info = STAGE_REGIONS[stageName];
  if (!info) return 1.0;
  // pick the region with the highest placement count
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
  let s = a * x + b;
  s = Math.min(s, SUPP_UPPER);
  const mult = s > 0 ? 1 + s : 1 / (1 - s);
  return mult;
}
const RANKS = [{ rank: 6, label: "Legendary 0 stars" }, { rank: 7, label: "Legendary 1 star" }, { rank: 9, label: "Legendary 3 stars (highest Legendary)" }];
const PENALTIES = [0.5, 0.9], TOP_K = QUICK ? 3 : 8, METRIC_SEEDS = QUICK ? 3 : 8, SCREEN_SEEDS = QUICK ? 1 : 3;

const simD = JSON.parse(fs.readFileSync(here + "../data/" + SIMDATA, "utf8"));
if (STATS_FILE) { simD.player.stats = JSON.parse(fs.readFileSync(STATS_FILE, "utf8")); }
const rulesD = JSON.parse(fs.readFileSync(here + "out_scen/rules_surv.json", "utf8"));
Object.assign(simD.search.ids, { "Healing Touch": 10020, "Void Blessing": 10060 });             // skills the old default pool did not name; ids from the rules rows
const simT = JSON.stringify(simD), rulesT = JSON.stringify(rulesD), ids = simD.search.ids, inv = Object.fromEntries(Object.entries(ids).map(([k, v]) => [v, k]));
const EL = n => rulesD.skills[ids[n]].el.v;

// class pools = the class's own skills with a modelled effect (rows exist, not a no-op, not a summon). Each class line keeps its earlier class's skills (promotion chain).
const rowsOf = cls => { const c = rulesD.classes[cls]; return [...c.skills.v, ...c.fight_used.v].filter(i => rulesD.skills[i] && !rulesD.skills[i].noop && rulesD.skills[i].mode.v !== "summon" && inv[i]).map(i => inv[i]); };
const POOLS = {
  Doushi: [...new Set([...rowsOf("Doushi"), ...rowsOf("Fashi")])],    // Sorcerer = own + Mage skills
  Shushi: [...new Set([...rowsOf("Shushi"), ...rowsOf("Fashi")])],    // Sage = own + Mage skills
  Fashi: rowsOf("Fashi"),                                              // Mage
};
const charmsDefault = simD.search.equipped, charmPool = simD.search.charm_pool;

const mcache = new Map(), spec = (rank, ranks = {}, charm_ranks = {}) => ({ rank, charm_rank: rank, ranks, charm_ranks });
const modelFor = sp => { const k = JSON.stringify(sp); if (!mcache.has(k)) mcache.set(k, buildModel(simD, rankedRules(rulesD, ids, sp))); return mcache.get(k); };
const GROUPS = scenarioGroups(modelFor(spec(6)));
if (ONLY_GROUPS) {
  const wanted = ONLY_GROUPS.split(",");
  for (const k of Object.keys(GROUPS)) {
    if (!wanted.includes(k)) delete GROUPS[k];
  }
}
const stageHp = Object.fromEntries(Object.entries(simD.stages).map(([n, s]) => [n, s.units.reduce((a, u) => a + s.kinds[u.kind].stats.MaxHp, 0)]));
const gmean = xs => Math.exp(xs.reduce((a, x) => a + Math.log(Math.max(x, 1e-9)), 0) / xs.length);

// one build (set in slot order, charms) on one group at one rank spec: survival score and the extra numbers
function evalBuild(sp, order, charms, group, p, seeds = METRIC_SEEDS) {
  const M = modelFor(sp), oid = order.map(n => ids[n]), cid = charms.map(n => ids[n]), per = [];
  let dead = 0, taken = 0, c4 = 0, c12 = 0, n = 0, maxhp = 0;
  for (const st of GROUPS[group]) {
    let sum = 0; if (!maxhp) maxhp = newFight(M, oid, cid, st).ctx.A.MaxHp;
    for (let k = 0; k < seeds; k++) {
      const r = runFight(M, oid, cid, st, 100 + k, 12, { suppressionMult: suppressionMult(st) }), d = r[3] <= 0;
      sum += rankScore(d ? r[0] * (1 - p) : r[0], r.kill, 12); dead += d; taken += r[5]; c4 += r[1] / stageHp[st]; c12 += r[0] / stageHp[st]; n++;
    }
    per.push(sum / seeds);
  }
  return { score: gmean(per), death_rate: dead / n, taken_pct_maxhp: 100 * taken / n / maxhp, hp_cleared_t4_pct: 100 * c4 / n, hp_cleared_t12_pct: 100 * c12 / n };
}
const styleOf = set => { const c = {}; for (const s of set) { const e = EL(s); if (e === "None") continue; c[e] = (c[e] || 0) + 1; } const t = Object.entries(c).sort((a, b) => b[1] - a[1]); return t.length && t[0][1] >= 2 && (!t[1] || t[1][1] < t[0][1]) ? t[0][0] : "mixed"; };
const tierOf = r => r >= .98 ? "S" : r >= .94 ? "A" : r >= .88 ? "B" : r >= .78 ? "C" : "D";

const wasm = fs.readFileSync(here + "wasm/rules_engine.wasm"), pool = await createSearchPool({ wasm, sim: simT, rules: rulesT, workers: WORKERS });
const result = { meta: { generated: new Date().toISOString(), ranks: RANKS, penalties: PENALTIES, groups: Object.fromEntries(Object.entries(GROUPS).map(([k, v]) => [k, v])), pools: POOLS, charms_default: charmsDefault, charm_pool: charmPool,
  metric_seeds: METRIC_SEEDS, screen_seeds: SCREEN_SEEDS, top_k: TOP_K, quick: QUICK, turns: 12 }, classes: {} };
const t0 = performance.now(), log = s => console.error(`[${((performance.now() - t0) / 1000).toFixed(0)} s] ${s}`);

for (const cls of CLASSES) {
  const P = POOLS[cls]; log(`${cls}: pool of ${P.length}: ${P.join(", ")}`); const C = result.classes[cls] = { pool: P, levels: {} };
  for (const R of RANKS) for (const p of PENALTIES) {
    const key = `${R.rank}|${p}`, sp = spec(R.rank), obj = { kind: "survival", death_penalty: p };
    const gseed = Object.fromEntries(Object.keys(GROUPS).map(g => [g, SCREEN_SEEDS]));
    const scr = await pool.search({ mode: "exact", seed: 1, pool: P, groups: "scenario", group_seeds: gseed, objective: obj, top: 1e6, rank: R.rank, charm_rank: R.rank });
    const L = C.levels[key] = { rank: R.rank, label: R.label, penalty: p, groups: {}, screen_fights: scr.fights };
    for (const g of Object.keys(GROUPS)) {
      const all = scr.groups[g].top_sets, best = all[0][1], G = L.groups[g] = { screen_best: best, n_sets: all.length };
      // candidates: top K sets + best set of each style
      const cands = [], seen = new Set(), add = (set, why) => { const k = [...set].sort().join(","); if (!seen.has(k)) { seen.add(k); cands.push({ set, why }); } };
      all.slice(0, TOP_K).forEach(([s]) => add(s, "top"));
      const styles = {}; for (const [s, v] of all) { const st = styleOf(s); if (!styles[st]) styles[st] = [s, v]; }
      for (const [st, [s]] of Object.entries(styles)) add(s, "style:" + st);
      G.builds = [];
      for (const c of cands) {
        const r = await pool.search({ mode: "exact", seed: 1, pool: c.set, groups: { [g]: GROUPS[g] }, group_seeds: { [g]: SCREEN_SEEDS }, objective: obj, rank: R.rank, charm_rank: R.rank, charm_pool: charmPool, charms: charmsDefault }), q = r.groups[g];
        const m = evalBuild(sp, q.order, q.charms, g, p), sc = all.find(x => x[0].join() === c.set.join())[1];
        // charm variants: score with default charms vs best charm swap set
        const defaultScoreObj = evalBuild(sp, q.order, charmsDefault.map(n => ids[n]), g, p);
        G.builds.push({ set: c.set, order: q.order, charms: q.charms, charms_default: charmsDefault, charm_variants: { default: charmsDefault, best: q.charms, default_score: defaultScoreObj.score, best_score: m.score, charm_gain: q.charm_gain }, style: styleOf(c.set), why: c.why, screen_score: sc, search_score: q.score, ...m });
      }
      G.builds.sort((a, b) => b.score - a.score);
      const bestScore = G.builds[0].score;
      G.builds.forEach(b => { b.tier = tierOf(b.score / bestScore); });
      G.styles = {}; for (const b of G.builds) if (!G.styles[b.style]) G.styles[b.style] = b;
    }
    log(`${cls} ${R.label} penalty ${p}: ${scr.fights} screen fights; ` + Object.keys(GROUPS).map(g => `${g}: ${L.groups[g].builds[0].set.join("+")}`).join(" | "));
  }
  // rank sensitivity, per penalty and group: best build of the lowest level, each part raised alone, all raised
  C.sensitivity = {};
  for (const p of PENALTIES) for (const g of Object.keys(GROUPS)) {
    const base = C.levels[`6|${p}`].groups[g].builds[0], S = (C.sensitivity[`${p}|${g}`] = { penalty: p, group: g, base_build: { set: base.set, order: base.order, charms: base.charms }, steps: [] });
    const b0 = evalBuild(spec(6), base.order, base.charms, g, p).score; S.base_score = b0;
    for (const hi of [7, 9]) {
      const step = { to_rank: hi, parts: [] };
      for (const s of base.order) step.parts.push({ part: s, kind: "skill", gain_pct: 100 * (evalBuild(spec(6, { [s]: hi }), base.order, base.charms, g, p).score / b0 - 1) });
      for (const c of base.charms) step.parts.push({ part: c, kind: "charm", gain_pct: 100 * (evalBuild(spec(6, {}, { [c]: hi }), base.order, base.charms, g, p).score / b0 - 1) });
      step.skills_all_gain_pct = 100 * (evalBuild({ rank: 6, charm_rank: 6, ranks: Object.fromEntries(base.order.map(s => [s, hi])), charm_ranks: {} }, base.order, base.charms, g, p).score / b0 - 1);
      step.charms_all_gain_pct = 100 * (evalBuild({ rank: 6, charm_rank: 6, ranks: {}, charm_ranks: Object.fromEntries(base.charms.map(c => [c, hi])) }, base.order, base.charms, g, p).score / b0 - 1);
      step.everything_gain_pct = 100 * (evalBuild(spec(hi), base.order, base.charms, g, p).score / b0 - 1);
      step.best_at_level_gain_pct = 100 * (C.levels[`${hi}|${p}`].groups[g].builds[0].score / C.levels[`6|${p}`].groups[g].builds[0].score - 1);
      S.steps.push(step);
    }
    // build tiers across ranks
    S.tier_moves = RANKS.map(R => { const L2 = C.levels[`${R.rank}|${p}`], G2 = L2.groups[g], best2 = G2.builds[0].score; return G2.builds.map(b => ({ set: b.set, charms: b.charms, tier: b.tier, score: b.score, ratio: b.score / best2 })); });
  }
  log(`${cls} done`);
}
pool.close();
fs.writeFileSync(OUT + (QUICK ? "tier_list_quick.json" : "tier_list.json"), JSON.stringify(result));
log("written");
process.exit(0);
