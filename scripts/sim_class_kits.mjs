// Simulate all 7 official TbSkillRecommendInfo class kits from sim_port/data/scenarios_config.json
// across all 8 islands (Verdantglade..Aeperis) and 4 standardized scenarios.
import fs from "fs";
import path from "path";
import * as E from "../sim_port/rules/engine_rules.mjs";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")), "..");
const baseData = JSON.parse(fs.readFileSync(path.join(ROOT, "sim_port/data/sxs_sim.json"), "utf8"));
const rulesAll = JSON.parse(fs.readFileSync(path.join(ROOT, "sim_port/rules/out/rules_all.json"), "utf8"));
const regChars = JSON.parse(fs.readFileSync(path.join(ROOT, "data/region_characters.json"), "utf8")).islands;
const cfg = JSON.parse(fs.readFileSync(path.join(ROOT, "sim_port/data/scenarios_config.json"), "utf8"));
const oldTiers = JSON.parse(fs.readFileSync(path.join(ROOT, "sim_port/data/class_region_tiers.json"), "utf8"));

const FEATURE_PROPS = {
  Sorcerer: { hp: [0.10,0.165,0.27,0.37,0.48,0.59,0.70], atk: [0.19,0.295,0.39,0.54,0.68,0.82,0.96], def: [0.09,0.16,0.26,0.36,0.49,0.62,0.75], spd: [0.12,0.20,0.30,0.40,0.52,0.64,0.76], bp: [0.10,0.15,0.20,0.20,0.20,0.20,0.20] },
  Duelist:  { hp: [0.10,0.17,0.265,0.37,0.485,0.60,0.715], atk: [0.15,0.24,0.345,0.44,0.555,0.67,0.785], def: [0.10,0.17,0.27,0.37,0.49,0.61,0.73], spd: [0.15,0.24,0.34,0.49,0.64,0.79,0.94], crit: [0.10,0.15,0.20,0.20,0.20,0.20,0.20] },
  Knight:   { hp: [0.15,0.24,0.34,0.44,0.56,0.68,0.80], atk: [0.09,0.16,0.26,0.36,0.48,0.60,0.72], def: [0.15,0.24,0.34,0.49,0.64,0.79,0.94], spd: [0.11,0.18,0.28,0.38,0.49,0.60,0.71], block: [0.10,0.15,0.20,0.20,0.20,0.20,0.20] },
  Sage:     { hp: [0.125,0.205,0.305,0.455,0.605,0.755,0.905], atk: [0.125,0.205,0.305,0.405,0.53,0.655,0.78], def: [0.125,0.205,0.305,0.405,0.525,0.645,0.765], spd: [0.125,0.205,0.305,0.405,0.51,0.615,0.72], cres: [0.05,0.075,0.10,0.10,0.10,0.10,0.10], cure: [0.10,0.15,0.20,0.20,0.20,0.20,0.20] },
};

const out = [];
for (const islObj of cfg.islands) {
  const isl = islObj.id;
  const rc = regChars[String(isl)];
  const rIdx = Math.min(6, isl);
  const baseScale = rc.stats.Attack / baseData.player.stats.Attack;

  for (const sc of cfg.scenarios) {
    const simData = structuredClone(baseData);
    for (const stName of sc.stages) {
      for (const k of simData.stages[stName].kinds) {
        k.stats.Attack *= baseScale;
        k.stats.Defence *= baseScale;
        k.stats.MaxHp *= baseScale;
        k.stats.Speed *= Math.max(1, rc.stats.Speed / baseData.player.stats.Speed);
      }
    }
    const rCopy = structuredClone(rulesAll);
    if (sc.arena) rCopy.arena = { v: true };

    const results = [];
    for (const kit of cfg.class_kits) {
      const fp = FEATURE_PROPS[kit.line];
      const d = structuredClone(simData);
      d.player.level = rc.level;
      d.player.stats.Attack = rc.stats.Attack * (1 + fp.atk[rIdx]);
      d.player.stats.Defence = rc.stats.Defence * (1 + fp.def[rIdx]);
      d.player.stats.MaxHp = rc.stats.MaxHp * (1 + fp.hp[rIdx]);
      d.player.stats.Speed = rc.stats.Speed * (1 + fp.spd[rIdx]);
      if (fp.crit) d.player.stats.CritRatePercent = (d.player.stats.CritRatePercent || 0) + fp.crit[rIdx];
      if (fp.block) d.player.stats.BlockPercent = (d.player.stats.BlockPercent || 0) + fp.block[rIdx];
      if (fp.bp) d.player.stats.BlockAvoidPercent = (d.player.stats.BlockAvoidPercent || 0) + fp.bp[rIdx];
      if (fp.cres) d.player.stats.CritAvoidPercent = (d.player.stats.CritAvoidPercent || 0) + fp.cres[rIdx];
      if (fp.cure) d.player.stats.CureAddPercent = (d.player.stats.CureAddPercent || 0) + fp.cure[rIdx];

      const M = E.buildModel(d, rCopy);
      let totDps = 0, totDealt = 0, totTime = 0;
      for (const stName of sc.stages) {
        const res = E.runFight(M, kit.skills, [], stName, 101, 12);
        const dealt = res[0], timeMs = Math.max(1, res[1]);
        totDps += dealt / (timeMs / 1000);
        totDealt += dealt;
        totTime += timeMs / 1000;
      }
      results.push({ kit, dps: totDps / sc.stages.length, dealt: Math.round(totDealt / sc.stages.length), timeS: +(totTime / sc.stages.length).toFixed(2) });
    }
    const avgDps = results.reduce((s, x) => s + x.dps, 0) / results.length;
    results.sort((a, b) => b.dps - a.dps);
    const tiers = ["S", "S", "A", "A", "B", "B", "C"];
    results.forEach((r, i) => {
      const meta = oldTiers.find(c => c.region_id === isl && c.class_line === r.kit.line) || {};
      out.push({
        region_id: isl,
        island_name: islObj.name,
        map_id: islObj.map,
        subrank: rc.subrank,
        level: rc.level,
        scenario: sc.id,
        scenario_label: sc.label,
        kit_key: r.kit.key,
        class_line: r.kit.line,
        class_name: meta.class_name || r.kit.line,
        tier: tiers[i],
        dps: Math.round(r.dps),
        pct_vs_avg: +((r.dps / avgDps - 1) * 100).toFixed(1),
        dealt: r.dealt,
        time_s: r.timeS,
        skills_desc: r.kit.desc,
        suit_rec: r.kit.suit,
        skill_cap: meta.skill_cap,
        equip_cap: rc.gear ? ({Blackiron:40,Bronze:70,Silver:100,Gold:130,Saint:160,Legend:190,Angel:220,Godtouched:250}[rc.subrank.replace(/[0-9_]/g,'').replace('Godtouched1','Godtouched')] || meta.equip_cap) : meta.equip_cap,
        pet_cap: meta.pet_cap,
        relic_cap: meta.relic_cap,
        gem_limit: meta.gem_limit,
        target_crit_pct: meta.target_crit_pct,
        gear_crit_needed_pct: meta.gear_crit_needed_pct,
        target_block_pct: meta.target_block_pct,
        gear_block_needed_pct: meta.gear_block_needed_pct,
        target_block_pierce_pct: meta.target_block_pierce_pct,
        spd_12t: meta.spd_12t,
        spd_16t: meta.spd_16t,
        stat_priority: meta.stat_priority,
      });
    });
  }
}

fs.writeFileSync(path.join(ROOT, "sim_port/data/class_kit_sims.json"), JSON.stringify(out, null, 2));
console.log(`Simulated ${out.length} class-kit rows across ${cfg.islands.length} islands x ${cfg.scenarios.length} scenarios.`);
