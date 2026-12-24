# Database build (data\sxs.db)

`python scripts\build_db.py` (~10 s) rebuilds everything from scratch; no follow-up step. Verified repeatable (run twice, same counts) on 2026-12-21.

## Order
1. Luban tables from `data\json\*.json` (620 Tb tables, `<col>_en` columns), `_tables`, `_columns`, `strings`, views (`items`, `skills`, `tasks`, `monsters`, `shops`), `links`.
2. `item_flows` ledger (`scripts\ledger.py`) + views `item_sources`, `item_sinks`.
3. `scripts\strategy_tables.py`: commission_*, the views over the kingdom tables, `player_state` and `commission_targets` (INPUT tables, restored from `data\player_state.csv` / `data\commission_targets.csv`; persist edits with `python scripts\strategy_tables.py --save-state` BEFORE a rebuild).
4. `scripts\extra_tables.py` (auto-discovery): every `data\*.csv` that is not excluded becomes a table named after the file (kingdom_offers/shops/coins included, written by `shop_wiki.py`), plus the shop wiki tables from `data\shop_wiki.db` (copied as `wiki_<name>`, kingdom_* excluded), plus `decoded_equip_suits` (derived from `equip_suits.csv` + TbEquipAttributes*) and the JSON-sourced arena / battle royale / autoplayer tables (`add_decoded_to_db.load_json_tables`).
5. VACUUM, then `gen_schema.py` (notes\schema.md) and `ledger_report.py` (notes\ledger_report.md), then a build report that lists extra-table warnings.

## Rules
- The loaders only READ the CSV/JSON files; they never call the export scripts. To refresh a table, rerun its export script (writes the CSV), then rebuild (or `python scripts\extra_tables.py` to reload just the extra tables into the existing db).
- A missing CSV or a failing table is skipped with `extra_tables WARNING` in the output and the build report; the build never crashes on it.
- Column types are inferred per column (INTEGER / REAL / TEXT). Empty cell = NULL in numeric columns, empty string in text columns. Versus the pre-rebuild db: some numbers that were stored as text are now numbers, and a few "None" text cells are now empty (cosmetic, content otherwise identical).
- Old export scripts (`export_*.py`) still also write their decoded_* table straight into the db when run alone; the next rebuild replaces it with the CSV version, so the CSV is the source of truth.

## Add a new export
1. Have your script write `data\<name>.csv` (header row, UTF-8). That is all: the next rebuild loads it as table `<name>`.
2. `python scripts\build_db.py`; check with `python scripts\q.py sql "select count(*) from <name>"`.
3. A name that is already used (a Luban table, view, ledger or strategy table) is skipped with a warning; pick another file name. To give a table a different name than its file, add the stem to `RENAME` in `scripts\extra_tables.py`.
4. Not wanted in the db: add the stem to `EXCLUDE` (currently items, strings_en_zh, level_props, game_names, player_state, commission_targets, and every `pet_*` file; names starting with `_` are skipped too).
`python scripts\extra_tables.py` reloads only the extra tables into the existing db.

## Tables added by the build (66; source is data\<table or stem>.csv, JSON for the arena, battle royale and autoplayer ones)
| table | rows |
|---|---|
| affinity_partners | 98 |
| auction_goods | 720 |
| decoded_battle_engine_todos | 9 |
| decoded_bed_exp_curve | 162 |
| cart_priority | 3024 |
| decoded_class_change_awards | 24 |
| decoded_class_promotions | 30 |
| decoded_class_stats | 30 |
| decoded_companion_adventure_nodes | 880 |
| decoded_companion_adventure_tiers | 4 |
| decoded_companion_talent_trees | 252 |
| decoded_counter_skills | 3 |
| dish_values | 66 |
| equip_attributes | 253 |
| decoded_equip_suit_skills | 63 |
| equip_suits | 64 |
| decoded_fantasia_floors | 589 |
| decoded_fantasia_rank_scale | 14 |
| gear_gem_costs | 14 |
| gear_recycle_yields | 2009 |
| gear_resonance | 240 |
| gear_supply_sources | 498 |
| gran_hunt_activities | 84 |
| gran_hunt_chests_by_activity | 63 |
| gran_hunt_relic_schedule | 246 |
| gran_hunt_weekly | 84 |
| ingredient_gather_rules | 40 |
| ingredient_nodes_by_map | 48 |
| kingdom_coins | 32 |
| kingdom_offers | 329 |
| kingdom_shops | 32 |
| level_bless | 930 |
| merge_values | 38 |
| milestones | 2998 |
| decoded_monster_passives | 746 |
| recipe_sources | 96 |
| region_pets_companions | 200 |
| region_shop_ingredients | 59 |
| region_unlock_graph | 879 |
| relic_star_costs | 28 |
| shop_by_rank | 24 |
| shop_value | 1356 |
| decoded_stage_stat_targets | 40 |
| decoded_stat_breakpoints | 143 |
| decoded_stat_skill_thresholds | 61 |
| decoded_status_effects | 549 |
| story_triggers | 367 |
| decoded_subrank_level_caps | 40 |
| system_level_caps | 1124 |
| system_level_gap_rules | 276 |
| trade_tax_brackets | 9 |
| trading_post_items | 313 |
| decoded_treasure_source_links | 9212 |
| decoded_treasure_sources | 359 |
| unlock_gates | 431 |
| upgrade_cap_cumulative | 124 |
| upgrade_costs | 4386 |
| decoded_wish_drop_tables | 64 |
| decoded_wishes_per_promotion | 7 |
| decoded_xp_thresholds | 251 |
| decoded_equip_suits | 64 |
| decoded_arena_guard_templates | 500 |
| decoded_arena_daily_awards | 60 |
| decoded_arena_season_awards | 60 |
| decoded_battle_royale_buffs | 88 |
| decoded_autoplayer_hangup | 12 |

Shop wiki tables (from `data\shop_wiki.db`, rebuilt by `shop_wiki.py`):

| table | rows |
|---|---|
| wiki_assumptions | 9 |
| wiki_daily_plan | 13 |
| wiki_dawnium_income | 6 |
| wiki_dawnium_sinks | 29 |
| wiki_measurements | 5 |
| wiki_offers | 1376 |
| wiki_rank_names | 24 |
| wiki_rank_plan | 24 |
| wiki_rank_table | 24 |
| wiki_rules | 18 |

Not loaded: the EXCLUDE list above (`pet_*` files, `game_names`, `strings_en_zh`, `items`, `level_props`: large or already in the db).

Backup of the db before the first extended rebuild: `data\backup\sxs_2026-12-21.db` (git-ignored). The item_flows ledger matched it exactly (308025 rows, same amount total).
