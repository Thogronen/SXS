# Engine-readable tables from the Hunt / Auction / ingredient work (2026-12-20)
All are plain CSV in `data\`, generated from the tables or the entity decode. Status tags as in `notes\facts.md`.

| File | One row per | Key columns | Status |
|---|---|---|---|
| gran_hunt_weekly.csv | hunt activity (84) | server_day_start, scheduled, L1 ore/sand/treats, L2 tool, L3/L4 best, L5 chest, L5 kind (pick 1 of N / direct), L5 pick list, best level at default values | table-verified; values default |
| gran_hunt_activities.csv | activity | amounts per 240 energy, stamina per energy by level | table-verified + user-measured yardstick |
| gran_hunt_chests_by_activity.csv, gran_hunt_relic_schedule.csv | chest per activity; relic first appearance | relic names, first activity, first server day, n activities | table-verified |
| trading_post_items.csv | Trading Post item (313) | lot, standard / min / max per unit, currencies, fixed band, obsolete, steering | table-verified |
| trade_tax_brackets.csv | tax bracket | source, income band, normal and privilege pct | table-verified (accumulation period unknown) |
| auction_goods.csv | Auction good (720) | start price (Luminium), catalog | table-verified; final bid server-side |
| ingredient_nodes_by_map.csv | map x tier x ingredient | chance, units, daily cap, respawn, areas, expected units and Dawnium per day | table-verified; cap scope (per map or shared) unverified |
| region_shop_ingredients.csv | region shop ingredient good | map group, shop level, level exp, price, currency, stock | table-verified; stock looks lifetime |
| ingredient_gather_rules.csv | map group x rule | gather rule picks | table-verified |
Not yet tabled (needs another session): per-relic value per class and progress stage (the relic tier ranking is computed in the page at runtime); node x,y per map (in `data\entities\entities.db` table `placement`); commission pool contents per category (in `notes\commissions.md` and TbRewardRuleInfo 3150-3157).
Code: `scripts\gran_hunt.py` (decide, table, chest_values_from_relics), `scripts\gran_hunt_relics.py`.

## Relic values file (added 2026-12-21)
`python scripts\relic_values.py build` (about 4 min, Rust engine, 8 threads) writes `site\public\data\relic_values.<hash>.json` (manifest key `relic_values`, previous build moved to `data\relic_values_history\`) and `notes\relic_values_diff.md`. Per region x mode x class line x relic: gain at stars 0..6 (score x10,000, simulated, unverified); plus set values. `relic_values.copy_values(owned, cls, region, mode)` = value of one more copy (not owned: stars 0 value; owned: next star step times one copy's share of its pieces, approximation); `hunt_chest_values(...)` feeds `gran_hunt.chest_values_from_relics`. Units are score, NOT stamina: no conversion exists. Empty collection, Sorcerer, region 2: 140 relics valued, 4 hunt chests get a value (others hold relics the page does not model).
