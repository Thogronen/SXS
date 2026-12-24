# Typed values checked against tables and code (2026-12-23)

**Update (same day): wrong rows 1-9 are fixed in the planner (facts.md, latest PL entry); the rows below describe the state before. Not fixed: idle Fantomons, aptitude, and the relic advisor page's `badges::power_weights` (no element level scale).**

Companion to [typed_values.md](typed_values.md) (stream C of rust_port_plan.md). Research only: no code changed.
Status: **AGREES** (matches a table or client code), **WRONG**, **NOT IN TABLES** (server side or a play assumption), **UNCHECKED** (I did not settle it).
"walk", "combat" and "build" are `planner/walk.rs`, `planner/combat.rs` and `export_planner_model.py`.

## Wrong: fix these

| # | What | Planner | Game data says |
|---|---|---|---|
| 1 | Object XP by level (build) | interpolates levels 17/44/66 = 11/35/50 | XP steps by **sub-rank**: 10 x `TbLevelNumber` Id 2 (10 = `TbRewardRuleInfo` 1). All three readings fit exactly. |
| 2 | Fantomon team (combat `pet_stats`) | every member at 1.0, idle pets nothing | `PetSetting.PetFormationPropChangeFactor` [1, 0.5, 0.5, 0.5], idle 0.2 (`TbGameSettings`). Supports are counted double. Aptitude and bless scale are also left out. |
| 3 | 0.301 drop chance (walk) on flowers 40500-40503 | farmed with 5 stamina at 0.301 | Flowers come from flower nodes (rules 130-135): 2 or 4 per pick, 100%, no stamina cost row. |
| 4 | 0.301 on later-rank items (rules 935 onwards) | 0.301 | Single item at 0.35. |
| 5 | Elemental Power (combat `rate`) | no level scale | Element damage add/reduce are multiplied by `TbScoreLevelGroupInfo` -> `TbLevelNumber` by sub-rank: about 0.26 at Elite, 0.62 Expert, 4.4 Champion, higher later. |
| 6 | Power: Fantomon skills (combat `rate`) | missing | `CalcPetsSupportCombatRatingToPlayer`: best Fantomon full, others x0.1 (user breakdown: assist skill 8.97K of 342K). |
| 7 | Gear resonance in the fight (combat `resonance_scaled`) | counts at most 4 pieces | `TbEquipResonanceInfo` needs 5 pieces from level 10 up, so those levels are never granted. `rate` counts correctly. |
| 8 | Chrono Sand cart unit value (walk `CARTS`) | 12.5 | `TbItemInfo.Price` = 12. |
| 9 | Season length with no next date (walk, build) | 42 days | `TbRankKeepTimeInfo.RankKeepDays` = 101. Only season 8 (from about day 619) hits the fallback. |

These come from reading the tables and code, not from a test in game.

## Section 6 formulas

| Formula | Where the game keeps it | Result |
|---|---|---|
| Bed base 50 | `TbHangUpRewardInfo` Id 1 `HourlyOutput` (`TbHangUpInfo` 1, level rule 2) | AGREES |
| Bed level = goddesses + 1 | `TbGameSettings.GoddessToBlessingLevel`, `BaseBlessingLevel`; multiplier `TbFurnitureLevelRuleInfo` Id 2 | AGREES |
| Bed +1% per lost statue | `TbMapRegionInfo.GoddessActivePropAwardDict` HangUpExpAddPercent 100 | AGREES. The same rows also give +1% to a cart resource, which walk does not model. |
| Bed pass x1.05 | `TbPeriodicCardPayInfo` 1 `AddFinallyAwardExpPercent` 500 | Size AGREES. Whether it multiplies or adds with the statue bonus is UNCHECKED (measure Bed XP/h with the pass on). Relic Bed XP bonus seems not applied. |
| Lost-statue thirds | `TbGameSettings.LostGoddnessAwardWeights`: skill rank, class level, stat = 100 each, others 0 | AGREES |
| Lost-statue stat half | `LostGoddnessPropAwardWeights`: Attack, or Speed + HP, 100 each; curve 410 level 1 = 1% | AGREES |
| Fantomon stats | curves `TbPetInfo.LevelPropId` (5080-5082) agree; team factors in `PetSetting` | WRONG (row 2). Team make-up by rank is UNCHECKED. |
| Power rating | `BattleFormulaHandler.CalcCombatRating*` | Rank 1, level 0.2, unequipped x0.1, relic slot +0.2, truncation and sort order AGREE. WRONG rows 5, 6. Class rank factors only matter for classes other than Mage/Sorcerer. |
| Piece stats | curve x (1 + enhance curve 1200) x (1 + quality) | AGREES (client floors, planner does not; trivial) |
| Dish diminishing returns | `TbCookingPropEffectFullInfo`: from dish 1/11/31/51 at 100/50/20/5% | AGREES |
| Relic expectation (combat 571-623) | no game formula: an average over `TbTreasureInfo` | Heuristic, ignores stars, shards and pity. walk uses `badges.rs` instead; only the parity binary calls it. |

## The three "can it be derived" questions

| Value | Answer |
|---|---|
| 0.301 drop | Yes: `TbRewardRuleInfo` 912-934, `Percent` 0.35 x weight 8600/10000 (second item 0.049). Wrong for flowers and later rules (rows 3, 4). |
| Tap yields 1,200 / 120 / 150 | Yes: Rolla rule 115 (12 rolls of mean 100), Raw Ore rule 183 (12 x 10), Battle Essence rule 6 (150); x `TbLevelNumber` 6 by sub-rank; 5 stamina from `TbEntityExtendParameterInfo.CostItems`. Big nodes are x2 (24/24/20 rolls). A Chrono Sand tap (rule 194, 100) exists and walk has none. |
| Object XP | Yes, see row 1. The object's own reward rules (80-82) have count 0, so linking them to rule 1 is inferred; the numbers are table values. |

Object XP by sub-rank (game names): Novice 10; Apprentice I/II/III 11/14/18; Elite I/II/III 35/40/50; Expert I/II/III 100/120/150; Champion I 450.

## Section 4 rows

| Value | Source | Result |
|---|---|---|
| Mop-up hit per tool | `TbMopUpDungeonInfo.CostDict` -> rules 13000-13003; the amount is server side | NOT IN TABLES. Pickaxe mean of ten is 515.2 at x5.75 (89.6 base; expect 72-128 base). The other three rest on one reading each: repeat ten hits per tool and record the multiplier. |
| Cart unit values | `TbItemInfo.Price` (Rolla): Wood 20, Stone 20, Ore 10, Sand 12, Essence 8 | AGREES except sand (row 8). Treats price 100. |
| Value weights ore 10, essence 8, refined 25 (planner.py) | ore, essence = `TbItemInfo.Price` in Rolla, not Dawnium | ore/essence AGREE; refined 25 NOT IN TABLES (its price is 1 Dawnium). |
| Gear rolls per hour | `TbHangUpRewardInfo` 2 `HourlyOutput` 2.0; client multiplies it by hours | AGREES (code). |
| Dungeon grade S | `TbDailyDungeonMapGroupInfo` grade -> reward rule; better grade raises the higher-tier weight | Play assumption. Record the grade you actually get on the highest floor. |
| Branches equal | server random | NOT IN TABLES |
| Discounts equally likely | `ShopGoodsPriceOffInfoParser.GetPriceOff`: `Range(0, list.Count)` | AGREES (client code) |
| Season length 42 | `TbRankKeepTimeInfo` | WRONG (row 9) |
| Destiny Fruit 4/day (walk, item 115) | no 4/day source found. The Fruit Tree (`TbHangUpRewardInfo` 100, 0.25/h = 6/day) gives item 56, **Primal** Destiny Fruit, a different item | UNCHECKED; note where Destiny Fruit comes from in game and count one day |
| Commissions 4/day | `TbGameSettings.TaskSettings.DelegateTaskInitCompleteCount` 4 | AGREES (meaning inferred from the name; matches user) |
| Merchant odds constant | `TbExploreTokenGroupInfo` / `TbExploreEntityGroupInfo` / `TbShopGroupInfo` (PL024) | Derivable; not re-queried here |
| Badges per pull 1.78 | 8.91 expected shards x 0.2 (`TbGachaPityProbabilityInfo`, `TbSkillRankInfo` Badge = Piece/5) | AGREES, assuming every pull becomes shards |
| Every 8th drop guarantee | server side | NOT IN TABLES. Count drops between guaranteed ones over 3 cycles. |
| Season level adds an ordinary level's stats | code adds base + bless level (LM001) | Plausible; not re-verified. Compare stats before and after one season level. |
| Skill score counts 8 slots | score is per "total season skill level" (game text `destiny_score_Bless_RuleDesc`); 8 slots in `SkillTypes` | AGREES if all 8 are levelled equally |
| Starting stamina 150 | no setting found | NOT IN TABLES (range 0-300); read it on a new account |
| Bingo line chance f^4 | lines from `TbBingoActivityLineInfo`; the chance is the planner's model | Estimate (assumes squares open independently) |
| Scratch card pools | `TbScratchCardActivityInfo.CardGachaRules`; how pools combine is server side | NOT IN TABLES; log 20 cards of one colour |
| All events and tasks done, buyers for every sale | play assumption | NOT IN TABLES; keep as a user setting |

## Section 2 rows marked "look"

| Value | Source | Result |
|---|---|---|
| 8 skill slots | `TbGameSettings.SkillTypes` 4 + 4 | AGREES |
| 20 relic slots | `TreasureMaxSlotCount` 4 x 5 `TreasureSlotElementTypes` | AGREES |
| Rank names | the era enum used by `TbPlayerSubRankInfo` / `TbRankKeepTimeInfo` | AGREES (file names; never show them to players) |
| Off-Hand from Apprentice (walk `pieces`) | `TbFunctionLimitInfo` SecondWeapon Rank >= 2 | AGREES (lowest Mage Book is Elite, PL009) |
| Class 2 from Elite I (index 5) | `TbProfessionBaseInfo.PromoteConditon`: Mage 18, total 20 (AGREES) | The table row has no rank condition; the Elite I part is UNCHECKED |
| Daily tasks at level 10 | `TbTaskInfo.AcquestCondition` Level >= 10 (25 daily tasks) | AGREES |
| Idle rewards and dungeon at level 10 (walk `gear_day`) | equipment cart: `TbHangUpInfo` 2 Level >= **15**; dungeon unlock row is unconditional per `DailyDungeon` 0 (preview at region 11-5) | Equipment part WRONG if it stands for the equipment cart; dungeon level 10 not in that table |
| Bed at level 3 | `TbFurnitureInfo` 4000 | AGREES |
| Vault at level 18 + region (11,6) | `TbFunctionLimitInfo` Shop 2 = furniture 4013, needs conditions 3018 (Level >= 18) and 4003 (story key SenSenThanks) | Level AGREES; region stands in for the story key (UNCHECKED) |
| Vault free 30 stamina | `TbShopGoodsInfo` 20101 count 30, price-off list [0] | AGREES |
| Other cart unlock levels | `TbHangUpInfo`: Wood/Stone/Rolla 1, Ore/Essence 3, Sand 24, Treats 45 | AGREES |
| Arena map 12 | `TbFunctionLimitInfo` Arena 0: map 12 region 1, progress 10000 (Arena -1, region 11-54, is only the preview) | AGREES, but walk tests "entered" rather than full progress |
| Relic maps from 11 | `TbTreasureGachaInfo.MapClassId` starts at 11 | AGREES |
| Gear tier curves and level caps (combat `tier_spec`) | per item: `TbEquipInfo.MainPropId` / `SecPropId` / `LevelLimit`; caps also `TbSystemLevelLimitInfo.EquipLevel` | Derivable. Caps AGREE; curves 1002+2t are the 8%-higher family (GS002), so confirm that is the intended one. |
| Quality curves and bonuses | curves 1211-1214, `TbEquipRankInfo`; relic curves `TbTreasureInfo.LevelPropId` 4020-4024 / 4030-4033 | AGREES (derivable) |
| Relic stat lists (combat 529-537) | `TbTreasureInfo`, `TbTreasureSuitInfo.PropTypes` | Incomplete (no CureAdd, player damage, effect rate, cart stats). Legacy path only. |
| Team curves and charm count by rank | curves agree; no unlock-by-rank table found for passive slot or team size | UNCHECKED: read off the unlock screen per rank |
| Skill bonus levels 20/27/40/+15 (combat `skill_bonus`) | no table | Planner's own old rule, used only in the legacy comparison path; delete with it |

## Section 2: where each remaining value comes from (2026-12-23, read-only trace)

### A. A direct table link exists (mechanical work)
| Value | Source |
|---|---|
| Rolla 1, Stamina 57, Destiny Fruit ids | `TbGameSettings.MoneyId`, `AutoIncreasePropItemList`, `FruitId` (56, Primal) |
| Fantomon treats and EXP | `TbPetFoodInfo` Id / Exp |
| Stamina cap 300, regen 5 | `TbItemInfo` 57 effects |
| Cart incomes: item, opening level | `TbHangUpInfo` rows of the Cart (UnlockCondition, RewardId) -> `TbHangUpRewardInfo` -> `TbRewardRuleInfo` item |
| Cart unit values | `TbItemInfo.Price` |
| Sand 5 to 1 | `TbItemMergeInfo` |
| 8 skill slots, 20 relic slots | `TbGameSettings.SkillTypes`; `TreasureMaxSlotCount` x `TreasureSlotElementTypes` |
| Sorcerer gate 18 / 20 | `TbProfessionBaseInfo.PromoteConditon` (builder already exports `gate2`; combat.rs still types it) |
| Bed level 3, daily tasks level 10, Vault level 18 | `TbFurnitureInfo`, `TbTaskInfo.AcquestCondition`, `TbConditionInfo` 3018 |
| Gear curves and level caps | `TbEquipInfo.MainPropId` / `SecPropId` / `LevelLimit` |
| Relic chests 6201-6204 | `TbChestInfo` rows whose cost is a badge item |
| Skill shard badges per pull, Bed 36 h | `TbSkillRankInfo` + pity rates; `TbHangUpInfo` max store |

### B. Derivable, but the code must be told how to pick the row
| Value | Rule to use |
|---|---|
| Item ids for ores, sand, essence, tokens, badges, Covenite, Stellatie, Luminium | follow the table that uses each (node reward rules, shop currency, gacha cost); do not search by name |
| Shops 1, 20, 30, 51 | general = the one with Rolla refresh; guild = Type `Legion`; merchant = Type `Map` with its trader; arena = goods priced in the Arena token |
| Shop 2 (Dawnium daily shop) | the shop the Vault furniture opens (`TbFunctionLimitInfo` Shop 2 -> 4013) |
| Monster class 5011, node classes 80xx | entity classes whose `CostItems` is stamina (`TbEntityExtendParameterInfo`: 5011, 8011, 8021, 8026) |
| Reward rule 1200 (meat) | the reward rules of that monster class |
| Island list | start map plus the maps of `TbTreasureGachaInfo` |
| Island coins | the currency of each island's shop offers |
| Relic stat lists | the props present in `TbTreasureInfo` / `TbTreasureSuitInfo` (legacy path only: delete instead) |
| Fantomon team size and passive slot count by rank | not found: needs an in-game reading per rank |

**Island 25 is missing:** `planner.MAPS` / builder `MAPS` stop at island 23, but `TbTreasureGachaInfo` and `TbMapRegionInfo` (105 regions) have island 25. Check the release gate before adding it.

### Also typed, not listed in typed_values.md (builder `world.rs`)
Starter and route gear ids, the four day-1 partners and their ids, affinity and class-level schedules, monster class kinds (`PATH_CLASSES`, `EXTRA_CLASSES`). Most are section 3 choices (how you play), not table lookups.

## Moved to the tables (2026-12-23, later)
Export `table_rules.consts` (both builders) and `MAPS` / commission islands (Rust builder). Planner reads them; a 115-day run prints identical output and parity is 93/93.
Done: island list, commission island order, tap yields (all four), Cart items / opening levels / unit values, stamina cap, regen and tap cost, 36 h store, treats, skill slot count, Bed level, daily-task level, Sorcerer gate.
Still typed: item id constants at the top of walk.rs, gear tier curves and quality table, relic chest and shop ids, 1.78 badges per pull, level-10 gates for dungeon and companions, Vault level 18 and area (11,6), the Cart statue names, and the section 3 and 4 entries of typed_values.md. Island 25 (later the same day): map files and loot rows extracted, planner_model.json regenerated with it (8 of 447 fights have no loot; no region names, companions or coin offers yet).
Later: the Rust builder (table_rules.rs) also derives the gear quality table and quality curve ids, the relic chest ids, and the guild and general shop ids; 0 differences in 794,662 values. Python exporter left typed (same values). Arena (30), daily (2) and travelling merchant (51) shop ids stay typed: no clean table rule.
