# How far is each system deciphered? (audit, 2026-12-20)

Read-only audit. Built from `overview.md`, `table_coverage.md` (dated 12-16, so I re-counted), `facts.md`, `todo_2026-12-20.md`, `flow_web_data.json`, `handoff_2026-12-19.md` section 5, `requests_2026-12-20.md`, plus the newer notes (commissions, recipes, auction_hall, gran_treasure_hunt, region_shop_strategy, item_categories, equip_attributes, gear_scaling, planner_run). Nothing was built or run except read-only `q.py` and counting queries. Child-session claims are carried as "reported", not re-run.

## 0. How the numbers were made
- **Coverage % is my estimate**, not a measurement. It blends (a) the share of the system's non-empty tables whose name appears in any note or script (name mention only: it proves a table was looked at, not understood) and (b) whether a working model exists. Treat it as +-10 points.
- **Tables:** 620 in the DB, 613 non-empty. 211 are named in some note or script (the 12-16 list said 151). **About 402 are still never mentioned**: see section 3.
- **facts.md register:** the table-format rows (A-H and the dated sections) hold 223 entries: **146 table-verified, 54 assumed/unverified, 23 user-measured**. The newer bullet entries (PT, GS, CM, GH, AH, RC, PC, FW...) add about 134: roughly 70 table-verified, 14 assumed/simulated, 12 user-measured, 38 with no clear tag. Overall about 215 table-verified, 70 assumed, 35 user-measured, 40 untagged. The untagged ones are mostly pet and strategy lines and should get a tag.
- **State words:** Solid = model matches the tables and checks exist. Good = works, small gaps. Partial = main mechanic known, key pieces missing. Thin = tables found, little understood. Not started = nothing written.
- **Status tags in section 2:** T table-verified, M user-measured, A assumed/simulated, S server-side or not in the tables (unknown).

## 1. Summary table

| # | System | Coverage | State | Blocker |
|---|---|---|---|---|
| 1 | Stamina | 85% | Good | Per-action costs on the map are not in tables; Vault refresh cadence undecoded |
| 2 | Map / regions / unlocks | 70% | Good | `unlocks.py` unchecked; 4 stages without monster stats; entity display tables unread |
| 3 | Shops and region (kingdom) shops | 85% | Solid | Discount roll (S); 8 treasures/shards have no shop source |
| 4 | Commissions | 75% | Good | Which order is dealt (S); extra-tab price/cap unread; arrest bosses (TbArrestMonsterInfo) unlinked |
| 5 | Companions and affection | 60% | Partial | Adventures (880 rows) and talent tree unread; trips per day unknown; affection to commissions linked only on paper |
| 6 | Skills and prayer / wishes | 80% | Good | Real skill ranks (placeholders = 3 until import); 66 summon skills not simulated; prayer odds and pity are table-verified |
| 7 | Charms | 70% | Partial | 95 charm rows decoded; Unstable Aura value disputed (table 0.45 vs old 0.40); no in-game check |
| 8 | Relics | 85% | Good | Star/duplicate economy known (GH006); 47 event relics unlisted; site still on old fight model |
| 9 | Gear and upgrades | 70% | Partial | Set bonuses, shard-merged rolls, map-drop item level, Bless scale, per-class priority |
| 10 | Pets | 80% | Good | Model not game-checked; Herbote rule being fixed; Potential panel locked for the user |
| 11 | Rank / promotion | 80% | Good | Promotion-item drop rates unknown (S) |
| 12 | Class promotions | 40% | Thin | Gates known as "class levels only"; promotion costs/rewards (TbFreedomProfessionAwardInfo etc.) unread |
| 13 | Cooking / recipes | 85% | Good | Dish values partly from one weapon (upper bound); no in-game dish check beyond the Curry Feast band |
| 14 | Merging | 80% | Good | Gem merge table unread (level-100 gate); Chrono Sand merge only partly valued |
| 15 | Daily Dungeon | 60% | Partial | Room / destiny / random-event tables unread; gear rule is T for one grade draw only |
| 16 | Fantasia Ascent | 15% | Not started | No dedicated table found by name search; only the daily task (+20 stamina) and strings |
| 17 | Events (99 Activity tables + ~45 other event tables) | 8% | Thin by choice | Mostly cosmetic or pay events; only the Hunt family and 7-day tasks are read |
| 18 | Auction Hall and Trading Post | 75% | Good | Luminium to Dawnium conversion (S); route profit unknown; fee brackets marginal or flat (S) |
| 19 | Grand Treasure Hunt | 80% | Good | No odds in the tables (S); rotating level-5 chest values valued by assumption |
| 20 | Autoplayer | 0% | Not started | No table; only TbAutoRecycleItemInfo (24 rows, unread) is a candidate; odds and spending rules (S) |
| 21 | Guild (Legion) | 30% | Thin | Farming and shops done; buildings, legion fights, skills, plunder unread |
| 22 | PvP / Arena / team modes | 40% | Partial | 4v4 and 2v2 are server-played (S); arena buff values partly known; party scaling unknown |
| 23 | Treasures (acquisition) | 55% | Partial | 9 treasures and about 14 of 17 shards have no table source; user says events/spending/buying (A) |
| 24 | Bed / XP | 55% | Partial | **EXP per object, per kill and the Bed rate are unread or server-side** and the planner is XP-limited |
| 25 | Fight model | 60% | Partial | Not checked against the real game at all; monster element passives, summons, status logic missing |
| 26 | Power / combat rating | 80% | Good | 81-98% of 85.8K explained; HP disagrees by 7,200 between sheet and screenshot |

## 2. Per-system detail

Format: tables / models / status mix / top 3 open / in-game test list. "Test list" is only what needs the user in game; no progression numbers are requested.

### 1. Stamina
- Tables: TbItemInfo (57 Effects), TbEntityExtendParameterInfo CostItems, TbFastHangUpInfo, TbMapConsumingEventInfo, TbItemCountLimitInfo, TbShopGoodsInfo.
- Models: `stamina_budget.md`, `stamina_model.py`, `farming.md`, `flow_web.html`.
- Status: regen 5/h, cap 300 (T); hold limit 1,200 (T); 5 per action on 4 entities (T); Vault 30/day free (M); Bed 2 h speed-up +10/day (A); most map action costs (S).
- Open: (1) what each map tap really costs; (2) shop stamina refresh cadence (good 20101); (3) total stamina per day as one number for the planner.
- Test: spend one stamina at several action types and read the drop; note Vault refresh time.

### 2. Map / regions / unlocks
- Tables: TbMapInfo, TbMapRegionInfo, TbMapAreaInfo, TbMapEntityGroupInfo, TbConditionInfo, TbFunctionLimitInfo, TbStageInfo.
- Models: `region_requirements.md`, `entity_decode.md`, `entity_regions.md`, `unlock_gates.md` (`data\unlock_gates.csv`, 431 rows, 329 "unknown" gates), `unlocks.py`, `terrain.md`.
- Status: mostly T. `unlocks.py` is flagged unchecked. 329 of 431 gates resolve to "unknown" because story flags are unknown.
- Open: (1) verify `unlocks.py` against the planner run; (2) 4 stages without monster stats (Nimbus Isle); (3) the 46 unread Map tables (Section 3).
- Test: none needed beyond the screenshot list already requested (partners, attribute page).

### 3. Shops and region shops
- Tables: TbShopInfo, TbShopGoodsInfo, TbShopGroupInfo, kingdom offers (`data\kingdom_offers.csv`, 329 offers), TbHomeVisitShop*.
- Models: `shop_value.md` (sections 13-22), `shop_buy_guide.md`, `region_shop_strategy.md`, `shop_q.py`, `shop_wiki.py`.
- Status: stock and prices T; kingdom shop stock is lifetime, never resets (T); displayed discount roll (S).
- Open: (1) discount roll; (2) 8 treasures and 14 shards with no shop or event source; (3) yardstick 1 stamina = 4.8 Dawnium is assumed.
- Test: record a few displayed discounts over several days.

### 4. Commissions
- Tables: TbTaskInfo (Delegate, 2,884 rows), TbGameSettings.TaskSettings, TbRewardRuleInfo, TbNpcInfo; TbArrestMonsterInfo (148, separate system, A).
- Models: `commissions.md`, facts CM001-CM006, client code `DelegateTaskDetailDialog.cs`.
- Status: weights, rewards, affinity per order T/code-verified; 4/day and 10 held (T + M); which order is dealt (S).
- Open: (1) price and cap of extra order tabs in the daily shop; (2) arrest bosses vs commissions; (3) delivered items consumed or not (A).
- Test: whether delivery consumes the item; the order refresh times.

### 5. Companions and affection
- Tables: TbNpcInfo, TbEntityPropGroupLevelInfo, friendship tables; **unread: TbNpcAdventureInfo (880), TbNpcTalentTreeNpcMapInfo (252), TbNpcUnlockItemInfo (101), TbNpcProfileInfo (390), TbNpcDialogueInfo (6,784, text)**.
- Models: `companions.md`, `companion_priority.md`, `companions.py`, `affinity.py`.
- Status: stat bundles and affinity values T; adventure reward per row T, trip length and trips per day not read.
- Open: (1) adventures; (2) talent tree; (3) affection token to partner level path (flow web "not connected").
- Test: one adventure: duration and result.

### 6. Skills and prayer / wishes
- Tables: TbSkillInfo, TbGachaInfo, TbGachaPityProbabilityInfo, TbStatusEffectInfo (read in the rules engine), TbAvgSkillRankInfo.
- Models: `skills_upgrades.md`, `skill_rating.md`, `goddess_prayer.md`/`.py`, `sim_port\rules`, tier list `sim_port\rules\out\tier_list.md` (Sorcerer + Mage, first run).
- Status: prayer odds and pity T (EV 8.91 shard-equivalents is A); skill damage numbers partly from entity files (62-63% raw-blob decode, not 97.9%); class coverage Warrior 89%, Sorcerer 100%, later tiers 8-33%.
- Open: (1) skill import for real ranks; (2) summons (66) and scripted statuses; (3) rows for later-class skills.
- Test: Energy Burst, Wind's Delight and Unstable Aura damage values; one summon skill; a battle test result.

### 7. Charms
- Tables: passives within TbSkillInfo and related (95 charm rows); no separate charm table named.
- Models: `sim_port\rules`, `tier_list_reference.md`, class_choice.md.
- Status: effect rows T; values partly A (Unstable Aura 0.45 vs 0.40); combined behaviour A.
- Open: (1) Unstable Aura; (2) charm slots per level/cap; (3) charm tier list per region.
- Test: Unstable Aura effect size.

### 8. Relics
- Tables: TbTreasureInfo, TbTreasure* (6 of 6 mentioned), shard items, TbItemInfo.
- Models: `relic_tier_list.md`, `relic_tiers.html`, `rating_equip_relic.md`, `handoff_relic_sim.md`, `relics_all.csv`, `relic_suits.csv`.
- Status: stats, sets T; star cost ladder T (GH006); page rebuild unchecked; still on the old fight model.
- Open: (1) acquisition (see 23); (2) 47 event relics; (3) switch to the Rust build.
- Test: none new.

### 9. Gear and upgrades
- Tables: TbEquipInfo, TbEquipUpgradeMatInfo, TbEquipResonanceInfo, TbEquipAttributeInfo (now `equip_attributes.md`, 253 rows), TbEquipSuitInfo (`equip_suits.md`), TbEquipPurifyCostInfo; **unread: TbEquipDropBlessLevelInfo (840), TbEquipCabinetGemScoreInfo**.
- Models: `gear_scaling.md` (GS001-GS008, T), `rating.py`, `mining_model.py`.
- Status: stat formula, "+" curve, caps T; no stars on gear (T); set bonuses, merged-piece rolls, map-drop item levels, Bless scale open; planner stalls on Refined Ore at +29.
- Open: (1) set bonus values; (2) Refined Ore supply and melt-down table (not located); (3) per-class gear priority.
- Test: eight in-game measurements listed at the end of `gear_scaling.md`.

### 10. Pets
- Tables: TbPet* (10 of 10 mentioned), TbEntityPropGroupLevelInfo.
- Models: `pets.md`, `pet_model.py`, `pet_page.py`, `pet_app.html`, `pet_potential_grid.md`, facts PT001-PT047.
- Status: skill numbers T (PT047d); skill level = pet level (code-verified); results simulated (A); Herbote heal rule under repair by session herbote-heal-fix (idle, not re-verified here); old numbers still in `data\pet_model.json`.
- Open: (1) Herbote every turn vs once; (2) a why-line per tier entry; (3) per-region tiers and team mode.
- Test: one pet fight with a pet skill, to check damage and heal against the model.

### 11. Rank / promotion
- Tables: TbPlayerSubRankInfo (40 ranks), TbFixedRewardInfo, TbItemMergeInfo, TbHandInItemInfo.
- Models: `rank_promotion_sources.md`, `progression.md`, `rank_sources.py`.
- Status: ranks and level caps T (cap +10 per rank); promotion item sources T; drop rates S (F101/F102 unverified).
- Open: (1) drop rates; (2) stamina per promotion (F105 is arithmetic on an unverified rate); (3) TbRankKeepTimeOverrideInfo unread.
- Test: kill count versus promotion item drops.

### 12. Class promotions
- Tables: TbFunctionLimitInfo gates, TbFreedomProfessionAwardInfo (24, unread), TbDailyDungeonProfessionScoreFactorInfo.
- Models: `unlock_gates.md`; rule noted: "class levels only, e.g. Archmage = Sorcerer 16 + 48 total".
- Status: gates T for the ones resolved; cost, reset and what a promotion changes are not written.
- Open: (1) promotion cost and class-change item (Class Shifter 121); (2) class base stats and breakpoints (request 1); (3) per-class skill pools.
- Test: one class change cost on the user's account.

### 13. Cooking / recipes
- Tables: TbCookingInfo (110), TbCookingPropEffectFullInfo (284), TbKitchenIngredientInfo (5, unread), dish bundles in TbEntityProp.
- Models: `recipes.md`, `ingredient_sources.md`, `data\dish_values.csv`, facts RC001-RC010.
- Status: dish effects and diminishing returns T; recipes buyable with Dawnium (RC008, T); dish value share is an upper bound (RC009); Curry Feast price band M.
- Open: (1) dish worth in the real fight model; (2) where each ingredient is gathered (gather rules file exists, session ingredient-gather-nodes idle); (3) event dishes.
- Test: eat one dish and compare the stat gain with the table.

### 14. Merging
- Tables: TbItemMergeInfo (38), TbEquipPieceMergeInfo (73), TbItemPieceMergeInfo (unread), TbGemMergeInfo and TbGemPartInfo (unread; gate: level 100).
- Models: `data\merge_values.csv`, RC004 (value-neutral except Universal Relic Shards 6:1 = one third), `rank_promotion_sources.md`.
- Status: T for item merges; gems not read.
- Open: (1) gems; (2) pieces merge success (is it certain? A); (3) Chrono Sand 5:1 value.
- Test: none until gems open.

### 15. Daily Dungeon
- Tables: TbDailyDungeonMapGroupInfo, TbDailyDungeonBattleInfo; **unread: TbDailyDungeonRoomInfo, DestinyInfo (132), RandomEventGroupInfo (15)**; TbDailyDungeonEventInfo is empty.
- Models: facts S014 (2 free entries, then 100 and 150 D, max 4; grade draw: set 5% or 8 shards on Normal S, 7.5% or 12 on Hard S), party_design.md, `shop_wiki.py`.
- Status: rewards T; the room and event logic, team size 4 T; not tied to the planner.
- Open: (1) rooms and random events; (2) Hard gate: S on Normal plus rating 580,000 at Silver (T per handoff); (3) enemy scaling by party.
- Test: one run, to compare room awards with the table.

### 16. Fantasia Ascent
- Tables: none found by name (a `q.py find` returns only strings and a cosmetic). Likely under TbStageInfo / TbGamePlayModeInfo, not confirmed.
- Models: none. Known: daily task 7005 gives +20 stamina, solo, season points (strings).
- Open: (1) which tables hold floors, rewards and points; (2) season reset and award list; (3) value per run.
- Test: one run, floors cleared and rewards.

### 17. Events
- Tables: 99 TbActivity* (18,182 rows), Bingo, Scratch, Match3, Lucky, Special/Stair/Dig gacha, Wheel, Blind box, Weekly/Limited pay gifts, TbBattlePass* (read), TbSevenDayTask* (partly: 7-day tasks counted in Dawnium income).
- Models: `dawnium_income.md`; Hunt in `gran_treasure_hunt.md`.
- Status: pay and cosmetic events are intentionally ignored; value events not enumerated.
- Open: (1) list the events that give relics/treasures; (2) event dishes and event pets (some ended); (3) the "47 event relics".
- Test: none.

### 18. Auction Hall and Trading Post
- Tables: TbAuctionGoodsInfo (657 gear + 63 recipes), TbTradingPostItemInfo (313), TbTradeTaxRateInfo, TbAuctionPermissionInfo (5, unread), TbTradeLedgerInfo (unread).
- Models: `auction_hall.md`, facts AH001-AH009; dish selling RC005/RC006.
- Status: currencies, bands, fees T; 10% daily band movement T; dishes list anywhere in their band (M).
- Open: (1) buyers pay Luminium, sellers get Dawnium: conversion S; (2) are tax brackets marginal; (3) steer effect of GM NPCs.
- Test: list one dish and one shard; read fee and payout.

### 19. Grand Treasure Hunt
- Tables: TbActivePayInfo (84 activities), TbActivityInfo (start day 7n, 167 h, n = 1-33), shop levels.
- Models: `gran_treasure_hunt.md`, `scripts\gran_hunt.py`, `data\gran_hunt_*.csv`, GH001-GH007.
- Status: energy sources and shop levels T; no odds exist (the 5-level shop is fixed goods, not a gacha); rotating chest valuation A.
- Open: (1) the rest of the 84 rows beyond activity 33; (2) value yardstick; (3) whether Class III-VIII shard chests have any other source (GH005).
- Test: one weekly run to compare energy income.

### 20. Autoplayer
- Tables: none. TbAutoRecycleItemInfo (24) might hold what auto-recycle sells.
- Models: none. Flow web marks it "no table; odds and drops open".
- Open: (1) is it client code (search `decompiled\` for auto/hang-up logic); (2) what it spends; (3) saving versus spending rules.
- Test: observe autoplay for a fixed window: stamina spent, drops, what it sold.

### 21. Guild (Legion)
- Tables: 21 TbLegion*; read: LegionMapHangUp*, LegionDonate, LegionProp; **unread: Fight*, Map building/level, skills, plunder**.
- Models: `farming.md` (FM001-FM004), `shop_value.md`, S017.
- Status: farming and shop T; guild fights and buildings not read.
- Open: (1) building levels; (2) guild fight rewards; (3) whether skills matter to power.
- Test: none unless the user is in a guild.

### 22. PvP / arena / team modes
- Tables: TbArena* (7 read), TbFightStageStatusInfo, TbGameMatch*, TbMultiGroupRivalry*, TbJointStrike*, TbSecretArea*, TbTeamChallenge*, TbDomainTeamChallenge*, BattleRoyale (10, unread).
- Models: `party_design.md`, `sim_port\rules\out\party_content.md`, PC001-PC006, AR001.
- Status: formats T; PvP is server-played from locked stats (S); stage buffs/scaling partly T.
- Open: (1) enemy scaling by party size; (2) PvP start-status values; (3) partner fill of empty slots.
- Test: one PvP match report, one partner-fillable stage.

### 23. Treasures (acquisition)
- Tables: TbTreasureInfo and shards; item_flows ledger.
- Models: facts F128-F130, flow web gap "Treasure acquisition".
- Status: treasures unlock by shard (T); sources for 9 treasures, 14 of 17 shards not found (heuristic ledger: absence is evidence only). The user says they come from events, spending or buying (A).
- Open: (1) event and shop offers for them (GH005 starts); (2) server-side grants; (3) arena path (F130 not seen).
- Test: list where each of the 9 was obtained.

### 24. Bed / XP
- Tables: TbHangUpInfo, TbHangUpRewardInfo, TbFurnitureLevelRuleInfo, TbLevelExp, TbHomeLevelInfo; **TbLevelBlessInfo (930) unread**; EXP per object is in a rule with CountList 0 (S/unread).
- Models: `xp_model.py`, `idle_model.py`, `stamina_budget.md`, `planner_run.md`.
- Status: Bed 3,663 EXP/h at blessing 20 (M); statue count and model T; per-kill, per-tap EXP and interaction XP unread (F078 A).
- Open: (1) EXP per object (flow web gap); (2) TbLevelBlessInfo; (3) the planner is XP-limited after day 3 so this is the largest gap in the plan.
- Test: EXP gained from one object tap and one kill, on a fresh area.

### 25. Fight model
- Tables: TbEntityProp, TbFightLevelOffsetDamageInfo, TbGamePlayModeInfo, TbAiPriorityInfo, TbMonsterInfo, TbStatusEffectInfo; **unread: TbFightRankOffsetDamageInfo (listed as likely a rank-gap factor), TbDamageTestDifficultyLevel, TbFightSceneInfo, TbMonsterHpPliesInfo**.
- Models: `battle_sim.md`, `grid_sim.md`, `damage_simple.md`, Rust build `sim_port\rust` (broken api.rs at last report), `check_battle.ps1`.
- Status: damage formula calibrated (M + sim); the rest A: Unstable Aura, monster boost under a power gap, Wind's Delight, resonance unit, PvP values, heal path only counts caster's cure bonus, monster element passives decoded but not applied.
- Open: (1) never checked end to end against the game; (2) rank-gap damage table; (3) summons and scripted statuses.
- Test: a Battle Test result; one hard fight with damage log; a Mechosaurus check (damage taken looks low).

### 26. Power / combat rating
- Tables: TbEntityProp, TbAppearancePropInfo, TbFightCombatRatingSuppressionInfo (3,610), TbLevelPropDefaultValue.
- Models: `rating.py`, `rating_model.md`, `skill_rating.md`.
- Status: 81-98% of the user's 85.8K explained; SHEET versus level-44 screenshot HP differ by 7,200; about 10% unexplained.
- Open: (1) the missing 10%; (2) gem part; (3) power vs real-stat optimizing.
- Test: the full attribute page and power detail screenshots (already on the user list).

## 3. The never-mentioned tables, grouped by system (about 402)

Matters (read first):
| Group | Tables (rows) | Why |
|---|---|---|
| Bed / XP | TbLevelBlessInfo (930), TbSystemLevelGapLimitInfo (276) is mentioned by name only in overview | long-term XP sink and caps |
| Fight | TbFightRankOffsetDamageInfo, TbDamageTestDifficultyLevel, TbFightSceneInfo (258), TbMonsterHpPliesInfo (164), TbSummonMonsterFix/Additive (104) | rank-gap damage, summons |
| Gear | TbEquipDropBlessLevelInfo (840), TbEquipCabinetGemScoreInfo, TbGemMergeInfo/PartInfo (374) | map drops, gems |
| Companions | TbNpcAdventureInfo (880), TbNpcTalentTreeNpcMapInfo (252), TbNpcUnlockItemInfo (101) | adventures, talents |
| Daily dungeon | TbDailyDungeonRoomInfo, DestinyInfo (132), RandomEventGroupInfo | rooms |
| Rewards | TbRandomAwardGuaranteeInfo (152), TbRandomRewardShareInfo, TbItemTimeLimitInfo (67), TbAutoRecycleItemInfo (24), TbItemPieceMergeInfo | pity, autoplayer candidate |
| Progression | TbSevenDayTask* (277; partly counted), TbStepAwardInfo (483), TbPlayerMapLevelInfo (826), TbRankKeepTimeOverrideInfo (163), TbFreedomProfessionAwardInfo (24) | day-one income, class promotions |
| Map | TbContainerInfo (657), TbEntityMapDisplayInfo (1,253, display), Stage part tables (Demon/Legion boss/Void Fissure/Battle Stele) | party content |
| Guild | TbLegionFight*, TbLegionMapBuilding*, TbLegionMapSkillInfo (166), TbLegionProtectPlunderSequenceInfo (100) | guild |
| Trade | TbAuctionPermissionInfo, TbTradeLedgerInfo, TbTradeBanInfo | Auction detail (small) |

Do not matter for the plan: Activity timelines and hot-value tables (ActivityHotValueInfo 5,793, DreamDance 3,682, MusicFestival 1,624), chat, mail, messages, BGM, spine/skin art, loading tips, pay and voucher tables (Douyin, Web, Google), questionnaires, GM tools, home themes and decor, photo, minigames (Match3, Hide and Seek, circuits), bingo and scratch.

## 4. Ranked: next to decipher

1. **Fight model check against the real game** (25). Blocks every tier list, compare function and pet/relic page. Needs the user's Battle Test and one fight log; start by reading TbFightRankOffsetDamageInfo and TbDamageTestDifficultyLevel.
2. **EXP per object, per kill and Bed rate** (24 + TbLevelBlessInfo). The planner is XP-limited, so this sets the day-by-day plan. Data may be in the EXP rule (CountList 0, flow web gap).
3. **Gear: set bonuses, Bless scale, melt-down and Refined Ore supply** (9). Planner stalls at +29 on Refined Ore; the decompose table was never located; unread TbEquipDropBlessLevelInfo.
4. **Treasure acquisition** (23, 8). 9 treasures and 14 shards without source; blocks relic, shop and Hunt valuation.
5. **Class stats, base stats and breakpoints; class promotion costs** (12 + request 1, 6, 7). No note exists; engine class coverage is Warrior 89%, later classes 8-33%.
6. **Fantasia Ascent** (16). A daily task already exists in the dailies; nothing modelled. Needs its own session (flow web).
7. **Companions: adventures and talent tree** (5). 880 + 252 unread rows; connects affection to income.
8. **Autoplayer** (20). No table; check client code and TbAutoRecycleItemInfo first, then measure.
9. **Daily Dungeon rooms and events** (15). Small unread set, feeds the gear rule and planner.
10. **Skill import and summons** (6). Ranks are placeholders of 3; 66 summon skills unsimulated.
11. **Guild fights and buildings** (21) and **PvP scaling** (22): low priority, mostly server-side.
12. **Events** (17): list only those that hand out relics or treasures; ignore the rest.

## 5. User requests 1-11 (`requests_2026-12-20.md`)

| # | Request | Status |
|---|---|---|
| 1 | Class stats, base stats, breakpoints | Not done. No note; class stat blocks exist in the engine (Warrior 89%, Sorcerer 100%, later 8-33%). Needs ranking 5 above. |
| 2 | Compare function and caps on every tier list | Not done. First tier list (Sorcerer + Mage) exists; no compare, no cap. Blocked on real ranks and the fight check. |
| 3 | Recipes: how good | Done as a report (`recipes.md`, RC001-RC010; session recipes-value-item-list idle). Dish value share is an upper bound. |
| 4 | Gran's Treasure Hunt value | Done as report and a spend/skip function (`gran_treasure_hunt.md`, `gran_hunt.py`); no odds exist in tables; chest valuation assumed. |
| 5 | Autoplayer odds, drops, saving vs spending | Not started; no table (see 20). |
| 6 | Progression per class at different stat levels | Not done. Only a free-to-play Mage 14-day run exists (`planner_run.md`, unverified). |
| 7 | Stat breakdown and priority per class | Not done; gear priority and "Power vs real stats" are old to-dos. |
| 8 | Auction Hall strategy | Partly done: map of the system and fees (`auction_hall.md`); a buy-merge-sell route's profit unknown (conversion S). |
| 9 | Item list sorting | Done (`item_categories.md`: not everything is an item; scheme given). |
| 10 | Herbote every turn | Reported fixed-in-progress by session herbote-heal-fix (idle); Rust build was broken; I did not re-run it. Treat as unverified. |
| 11 | Region shop + commission strategy | Done as reports (`region_shop_strategy.md`, `commissions.md`); extra order tab price unread; discount roll (S). |

## 6. In-game tests wanted (list only)
Battle Test result; one hard fight with a damage log; Unstable Aura, Wind's Delight and Energy Burst effect sizes; a Mechosaurus fight; EXP from one object and one kill in a fresh area; stamina cost per tap type; a PvP result; one pet fight; one summon skill; one dish eaten; list one dish and one shard in the Trading Post (fee and payout); one companion adventure; one Daily Dungeon run; one Fantasia Ascent run; autoplay observed over a fixed window; one class change cost; observed shop discounts; delivered-commission item consumed or not; where each of the nine source-less treasures was obtained; the eight gear measurements at the end of `gear_scaling.md`; screenshots listed in `todo_2026-12-20.md` section E.

## 7. Caveats
- Coverage % and "tables mentioned" are heuristics. A table can be named in a note and still not be understood.
- The facts register has about 40 entries with no status tag; counts above are approximate.
- Fight, pet, relic and planner outputs are simulated and not checked in game (handoff section 5).
- The Rust build and Herbote fix were not re-run here.
