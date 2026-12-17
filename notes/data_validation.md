# Validation of derived datasets (checked 2026-12-15, against data/sxs.db)

Scope: the new files other sessions added: `data/entities/entities.db` (+ `entity_rewards.csv`, `region_requirements.csv`), `data/shop_value.csv`. All 616 JSON tables were already in sxs.db (none new); the four undecoded tables are still missing.

| Dataset | Check | Result |
|---|---|---|
| entity_rewards (71,206 rows) | every item_id exists in TbItemInfo, item_name matches | pass (0 misses) |
| entity_rewards | rule-linked rows (70,245) vs TbRewardRuleInfo item/count | 0 count differences. 280 rows list an item not in the rule: these are random-pool expansions (rule 741 -> pool 50000 -> item 1; 746 -> 50029 -> 41300), so correct. |
| entity_rewards | `mult` values | only `subrank:6` (2,953 rows) and `subrank:1` (32); multiplier table itself not re-derived here |
| region_requirements.csv (879 regions) | tag, subrank, level, limit_level, access_cond vs TbMapRegionInfo | pass: 0 differences, all 879 keys exist. Table has 2,039 regions (rest are activity maps, not in the CSV). |
| shop_value.csv (1,356 rows) | 1,299 TbShopGoodsInfo offers vs table (item, count, currency, list price) | pass for 1,292; the 7 flagged are only unit_price rounding (2/3 = 0.6667) |
| entities.db coverage | TbEntityExtendParameterInfo classes absent from entity_class | 43 classes (22 Building, 9 NPC, ...), all event content (Christmas, hide-and-seek, lantern); 1,696 of 51,860 placements, none economy-relevant seen |
| entities.db | all placement maps exist in TbMapInfo | pass |

Not verified: entities.db drop probabilities and the `subrank:6` multiplier values (TbLevelNumber), region `recommended_cr`, shop_value discount and valuation columns (derived/assumed, e.g. the R-per-unit prices), the `n_placements` column semantics (looks per-source, not per class).

## Bug found and fixed in the item ledger
TbRewardRuleInfo Ids are NOT unique (148 ids have several rows; 10,685 rows, 8,764 ids). The first ledger build kept only the last row per id, so alternative rows were missing. Fixed in `scripts/ledger.py` (all rows expanded, note `rowK/N`). After rebuild: drop rows 1,267 -> 8,925, reward rows 221k -> 254k. Treasure findings unchanged (9 treasures with no table source).
