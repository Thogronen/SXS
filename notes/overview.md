# SXS overview: what we have, what we don't, how it connects (updated 2026-12-16)

**Newest state and next steps: `notes\HANDOFF.md`.** This page is the map. Per-table detail: `notes\table_coverage.md`.

## 1. The four layers

```
LAYER 1  GAME FILES          apk_pull\  ->  decompiled\ (code)   data\json (620 tables)   entity files (maps, fights)
              |                                  |                      |                        |
LAYER 2  DATABASE            data\sxs.db  (620 tables + item_flows ledger + strings)   data\entities\entities.db
              |               query: python scripts\q.py            facts register: notes\facts.md
              v
LAYER 3  SYSTEM NOTES        one note per game system (section 3), each built from the database
              |
              v
LAYER 4  MODELS              income:  stamina_model.py, xp_model.py, shop_q.py, dawnium_income.md
                             power:   rating.py (skill_rating.md, rating_model.md)
                             fights:  battle_sim.py, grid_sim.py, entrance_sim.py, battle_check.py
                             unlocks: unlocks.py, region_requirements.md
              |
              v
NOT BUILT  STATE FILE (your numbers) + DAILY PLANNER: unlocks -> income -> power -> fight -> push / upgrade / wait
```

Everything above the last line exists. The last line is what joins it into "what to do today".

## 2. How the game systems feed each other

```
STAMINA ──> monster kills ──> Battle Essence + rank items ─┐
        └─> map taps ───────> ore, Rolla, Chrono Sand      │
TOOLS ────> material realms ─> ore, Rolla, Essence, Sand   │
DAWNIUM ──> shops ──> tools, Stellatie, stamina            │
                                                           v
Rolla + rank items + flowers ──> RANK ──> level cap, bigger yields (sub-rank multiplier)
Rolla + ore ───────────────────> GEAR ─────┐
Rolla + Chrono Sand ───────────> RELICS ───┤
Stellatie + Battle Essence ────> SKILLS ───┼─> POWER ──> fights ──> map regions ──> statues ──> BED
Gifts ─────────────────────────> PARTNERS ─┘                                          (XP, idle) ──> LEVEL
LEVEL ──> skill and gear caps, region gates
```

## 3. Which note covers which system

| System | Notes (read first) | Scripts | Feeds | State |
|---|---|---|---|---|
| Items, sources, sinks | `schema.md`, `ledger_report.md` | `q.py item`, `ledger.py` | everything | solid |
| Stamina, taps, XP, Bed | `stamina_budget.md` (top + update 3), `farming.md` | `stamina_model.py`, `xp_model.py` | income | good |
| Dawnium and shops | `dawnium_income.md`, `shop_value.md` (sections 13-22), `shop_buy_guide.md` | `shop_q.py`, `shop_value.py` | income | solid; discount roll unconfirmed |
| Rank | `progression.md`, `rank_promotion_sources.md` | `rank_sources.py` | caps, multipliers | good; drop rates unknown |
| Map, regions, unlocks | `region_requirements.md`, `entity_decode.md`, `entity_regions.md` | `unlocks.py`, `entity_*.py` | fights to beat | good; `unlocks.py` unchecked |
| Gear | `rating_equip_relic.md` | `rating.py` | power | partial: affix lines averaged |
| Skills, class, prayer | `skills_upgrades.md`, `mage_sorcerer_vs_sage.md`, `goddess_prayer.md`, `skill_rating.md` | `skill_costs.py`, `goddess_prayer.py` | power, fights | partial |
| Relics | `relic_tier_list.md`, `relic_tiers.html`, `handoff_relic_sim.md` | `tier_page.py`, `tier_stars.py` | power, fights | good, page rebuild unchecked |
| Companions | `companions.md`, `companion_priority.md` | `companions.py`, `affinity.py` | power, team fights | good |
| Power total | `rating_model.md`, `skill_rating.md` | `rating.py` | fights | 81-98% of your 85.8K explained |
| Fights | `battle_sim.md`, `grid_sim.md`, `damage_simple.md`, `entrance_fights.md` | `battle_sim.py`, `grid_sim.py`, `entrance_sim.py`, `battle_check.py` | push or wait | uncalibrated except the damage formula |
| Day plan | `day1_plan.md`, `progression_bot_plan.md` | | planner | plan only |
| Cross-checks | `forum_crosscheck.md`, `data_validation.md`, `facts.md` | | | |
| Outdated | `systems_map.md` (first draft) | many `a1`-`v9` throwaways | | tidy-up owed |

## 4. Tables: all there, a quarter used

- **All 620 tables the game lists are in the database.** None missing. 7 are empty in the game files themselves.
- **151 are used by some analysis; 462 with data have never been looked at.** Most of those are events (99 Activity tables), cosmetics, chat, payment and social. Full list: `table_coverage.md`.
- **Unused tables that matter for the plan** (found by this check, not yet studied):

| Table | What it holds | Why it matters |
|---|---|---|
| `TbFightRankOffsetDamageInfo` | damage and speed scale by rank (Bronze DamageScale 7000) | likely a rank-gap damage factor the fight sims ignore |
| `TbDamageTestDifficultyLevel` | Battle Test difficulty levels per rank | needed to read your Battle Test result correctly |
| `TbEquipAttributeInfo` (+ Bless, Replace) | gear affix lines with roll weights | replaces the "every affix equally likely" assumption |
| `TbGemPartInfo`, `TbGemMergeInfo` | gems and their sockets | possible missing power |
| `TbPet*` (6 tables) | pet battle stats, food, abilities | for when you get a pet |
| `TbLevelBlessInfo` | level blessing from Silver up | long-term XP sink |
| `TbSystemLevelGapLimitInfo` | level caps per system per season | caps for the planner |
| `TbStatusEffectInfo` | buffs and debuffs | the fight sims model none |
| `TbAuctionGoodsInfo`, `TbTradingPost*` | auction base prices and limits | the auction hall you asked about |
| `TbSevenDayTask*`, `TbStepAwardInfo` | new-account tasks and rewards | day-one income |
| `TbDailyDungeon*` | gear dungeon rooms and scoring | the S-grade gear rule |
| `TbNpcAdventure*` | partner adventures | possible income |

## 5. Not in the tables at all

- **Entity files:** skill hit numbers and monster fight files (`Fight*`) are only partly decoded; some skills use a flat fallback hit.
- **Server side:** shop discounts actually shown, drop chances, 8-9 idle treasures with no source, the 3,190 Battle Essence kill, where interaction XP is applied.
- **Your account:** levels, gear, relics, skills, currencies. Only screenshots give these (list in `HANDOFF.md` section 5).
