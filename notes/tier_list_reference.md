# Solo Skill-Loadout Tier List — Data & Pipeline Reference

## Generated files (sim_port/data/)

| File | Contents |
|------|----------|
| `gear_attributes.json` | 88 rollable gear attributes with value tiers, weight, quality, rank ranges |
| `gear_prop_summary.json` | 34 prop types grouped by stat, with min/max quality & rank |
| `gear_quality_props.json` | Quality → secondary prop count + value scale range (White=0, Blue=1-2, Purple=3, Orange+=4) |
| `suppression.json` | Combat rating suppression curves per level (730 levels) |
| `suppression_upper.json` | Suppression damage multiplier upper cap (2.0) |
| `region_list.json` | 879 regions with recommended_cr, level, subrank, map |
| `stage_region_map.json` | 928 stages mapped to regions (489 region groups) |
| `stat_blocks_per_cr.json` | Per-class stat blocks at 5 CR bands (43k/58k/86k/103k/130k) for Mage/Sorcerer/Sage |
| `sxs_sim_scen_extended.json` | Extended sim data with 489 region groups + 6 CR bracket groups |
| `tier_dashboard.html` | Interactive tier list dashboard (class/CR/rank/penalty/missing skills) |
| `tier_dashboard_data.json` | Compiled tier list data for all 3 classes × 4 CR bands |

## Tier list output directories (sim_port/rules/out_*)

| Dir | Class | CR |
|-----|-------|-----|
| out_fashi_cur / out_doushi_cur / out_shushi_cur | Mage / Sorcerer / Sage | 85,800 (current) |
| out_fashi_110k / out_doushi_110k / out_shushi_110k | same | 110,000 |
| out_fashi_156k / out_doushi_156k / out_shushi_156k | same | 156,000 |
| out_fashi_250k / out_doushi_250k / out_shushi_250k | same | 250,000 |
| out_fashi_supp05 / out_fashi_supp07 / out_fashi_supp10 / out_fashi_supp20 | Mage | suppression 0.5/0.7/1.0/2.0 |
| out_fashi_region_11_59 | Mage | Map 11 Region 59 (on-par, Rcmd 86,000) |

Each dir contains `tier_list.json` (data) and `tier_list.md` (report).

## Key findings

### Flat suppression does NOT change skill tiers
Suppression 0.5, 0.7, 1.0, 2.0 all produce identical builds because it scales all damage equally. Relative ratios are preserved.

### Breakpoints (engine_rules.mjs)
| Stat | Cap/Floor | Player value | Status |
|------|-----------|--------------|--------|
| Crit rate | 100% clamped | ~5.3% vs L44 mobs | Far from cap |
| Block rate | 100% clamped | ~4.2% vs L44 mobs | Far from cap |
| Effect rate | 100% clamped | ~12.5% effective | Approaching cap |
| Crit power | Floor 1.3x | 1.55x | Above floor |
| Block value | Floor 1.5x | 1.5x | **At floor** |

### Combat rating scoring weights (TbPropCfgInfo)
- 4.167: DmgAdd, DmgReduce, CritRate%, CritAvoid%, Block%, BlockAvoid%
- 3.125: Speed
- 2.5: Attack, Defence, ElementMaster, EffectRate, etc.

### Gear stats (all weight=100, equal drop chance)
- Main stat: Attack/Defence/HP/Speed per piece (scales with item level + upgrade)
- Secondary stats: 3 value tiers each (e.g. CritRate 8%/12%/16%)
- Quality determines secondary count: White=0, Blue=1-2, Purple=3, Orange+=4
- Value scale range by quality: White 0.7-0.8x, Blue 0.7-0.9x, Purple 0.8-1.0x, Orange+ 0.8-1.25x

### Still unknown (blockers)
- **Quality odds for gear drops** — not in any table
- **Which monsters/stages drop which gear** — reward tables don't link equipment to sources
- **Per-region tier lists** — Rust WASM panics on custom stage data (`build_ranked` unreachable)
- **Elemental resistances per monster** — `monster_elem` not populated from table data

## Commands to regenerate

```bash
# Tier list for one class at current CR
node sim_port/rules/tier_list.mjs --classes Fashi --statsfile sim_port/data/tier_stats/stats_Fashi_cr85800.json --out out_fashi_cur --quick
node sim_port/rules/tier_report.mjs out_fashi_cur

# Tier list with suppression (underpowered simulation)
node sim_port/rules/tier_list.mjs --classes Fashi --suppression 0.7 --out out_fashi_supp07 --quick
node sim_port/rules/tier_report.mjs out_fashi_supp07 --suppression 0.7

# Per-region tier list (blocked by WASM panic)
node sim_port/rules/tier_list.mjs --classes Fashi --simdata sxs_sim_scen_extended.json --groups region:11:59 --out out_fashi_region_11_59 --quick
```

## Data generation scripts (temp, not in project)
- `/tmp/kilo/save_gear_analysis.py` — saves all gear data to sim_port/data/
- `/tmp/kilo/stat_block_gen_v3.py` — per-CR stat block generator
- `/tmp/kilo/export_suppression.py` — suppression + region export
- `/tmp/kilo/export_stage_regions.py` — stage→region mapping
- `/tmp/kilo/convert_to_sim_format.py` — converts region configs to sim stage format (causes WASM panic)
