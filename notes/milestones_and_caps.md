# Level blessing, system level caps and milestone rewards

Decoded 2026-12-21 by `scripts\milestones_caps.py` (read-only on `data\sxs.db`) from `TbLevelBlessInfo`, `TbSystemLevelLimitInfo`, `TbSystemLevelGapLimitInfo`, `TbPlayerSubRankInfo`, `TbAstrologicalSeasonConfig`, `TbPlayerMapLevelInfo`, `TbRankKeepTimeOverrideInfo`, `TbTaskInfo`, `TbSevenDayTask*`, `TbStepAwardInfo`, `TbRandomAwardGuaranteeInfo`, `TbItemTimeLimitInfo`, plus the decompiled parsers. Tags: **[T]** table, **[C]** client code, **[S]** server-side / unreadable, **[U]** unverified. Facts appended to `notes\facts.md` as LM001-LM012. Names are in-game names (Expert III, not Silver3). I re-checked what I use from `notes\xp_and_bed.md`: the 10-level rank steps and rank caps match `TbPlayerSubRankInfo` [T]; I did not rely on its Bed formula.

Exports: `data\system_level_caps.csv` (1,124 rows), `data\system_level_gap_rules.csv` (276), `data\level_bless.csv` (930), `data\milestones.csv` (2,998 rows).

## 1. Level blessing (`TbLevelBlessInfo`, 930 rows)

- **What it is [C]:** extra player levels *above* the base level cap. `Player.Level = BaseLevel + BlessLevel` (`UpdateShowLevel`). Bless levels are bought with a **separate EXP counter** (`PlayerBlessExp`), kept per season, and the server sends the counter (`PlayerBlessExpMsg`) so the exact EXP-to-bless conversion is **[S]**. It opens only when you are at the top sub-rank of a tier (Expert III, Champion III, Master III, Paragon III, Saint III, Ethereal I (III)) and at the base level cap (`IsMaxLevelByRankLimit`, `IsBlessLevelOpen`).
- **Rows [T]:** key (tier, bless level) with cumulative `Exp` needed and `SeasonScore` (= 100 x bless level). Tiers and rows: Expert 150, Champion 150, Master 150, Paragon 160, Saint 160, Ethereal I 160. The client reads `GetBlessLevel(rank, exp)` as a binary search on the cumulative Exp column [C]. Usable maximum is the lower of the table and `TbSystemLevelLimitInfo.PlayerBlessLevel`: **Expert 70, Champion 150, Master 150, Paragon 160, Saint 160, Ethereal I 160** [C] (`GetMaxBlessExp`). So the Expert rows 71-150 are not reachable at Expert III.
- **Cost (cumulative bless EXP) [T]:**

| Tier | Level 1 | 10 | 70 | 100 | 150 | 160 |
|---|---|---|---|---|---|---|
| Expert | 886,086 | 10.35 M | 116.5 M | (171.5 M) | (263.2 M) | - |
| Champion | 6.34 M | 87.2 M | 846.9 M | 1.25 B | 1.93 B | - |
| Master | 45.0 M | 623 M | 6.76 B | 10.16 B | 15.89 B | - |
| Paragon | 745 M | 10.19 B | 93.1 B | 138.0 B | 214.1 B | 229.3 B |
| Saint | 5.46 B | 74.4 B | 662 B | 974 B | 1.69 T | 1.87 T |
| Ethereal I | 18.9 B | 255 B | 2.24 T | 3.28 T | 5.01 T | 5.36 T |

  The per-level step is about 0.9 M at Expert level 1, rises about 4-8% a level for the first ten levels, then is almost flat (level 70's step is about 2x level 1's; same shape in every tier). Level 1 of a tier costs about 7x the tier below for Champion, Master and Saint, 17x for Paragon and 3.5x for Ethereal I (Expert 0.89 M, Champion 6.3 M, Master 45 M, Paragon 745 M, Saint 5.5 B, Ethereal I 18.9 B). For scale, base EXP to level 100 is 16.1 M (`TbLevelExp`), so Expert bless level 70 costs 7x the whole base climb [T]. Bracketed numbers are above the cap and unreachable.
- **Effects:** the level counts as player level (stat curves, stage level, rank gates use `Level`) and it raises the caps of skills, equipment, pets and relics (section 2) [C/T]. **Season score:** `SeasonScore` feeds the Astrological Destiny season ranking; `TbAstrologicalSeasonConfig` gives per-system score rates (player 100; equipment 38/18/14/17/18/20; relics 57/33/26/28/30/35; skills 13/7/5/5/6/6; pets 14/8/6/11/12/12 for Expert...Ethereal I) [T]; ranking rewards are outside this note. `BaseBlessAwardCount` 10/45/65/120/150/200 and `InlayGemCount` 1/2/3/4/4/5 per season are in the same table; their use is [U].
- **Long-term XP sink:** yes, by size: the cumulative EXP above is orders of magnitude over the base climb and each tier multiplies it. Whether you can reach a given bless level depends on EXP income (Bed rate and kill EXP are in `notes\xp_and_bed.md`, Bed EXP per hour is unverified in parts). The engine needs bless EXP income per hour as an input; the conversion of overflow EXP to bless EXP is [S] (test below).
- Do not confuse with the **Bed "blessing level"** (goddess statues) in `xp_and_bed.md`: a different mechanism.

## 2. Caps per system (`TbSystemLevelLimitInfo`, 1,124 rows) [T/C]

One row per (sub-rank, player base level, player bless level) gives the cap of each system at that moment: the client computes skill cap from `GetMaxSkillSlotLevel(subRank, rank, baseLevel, blessLevel)` and reads the table the same way for the rest [C]. Total cap = base + bless column. Full per-level rows are in `data\system_level_caps.csv` (columns `<system>_base_cap`, `<system>_bless_cap`, `<system>_total_cap`, `player_total_level`, `promotion_cost`).

**Per rank, at the top of the rank, bless 0 (and the maximum bless row of each tier):**

| Rank | Player lvl range | Skill cap | Equip cap | Pet cap | Relic cap | Gem | Max bless: player / skill / equip / pet / relic |
|---|---|---|---|---|---|---|---|
| No Rank | 1-10 | 10 | 10 | 10 | 1 | 12 | - |
| Apprentice I | 10-20 | 20 | 40 | 20 | 2 | 12 | - |
| Apprentice II | 20-30 | 30 | 40 | 30 | 3 | 12 | - |
| Apprentice III | 30-40 | 40 | 40 | 40 | 4 | 12 | - |
| Elite I | 40-50 | 50 | 70 | 50 | 5 | 12 | - |
| Elite II | 50-60 | 60 | 70 | 60 | 6 | 12 | - |
| Elite III | 60-70 | 70 | 70 | 70 | 7 | 12 | - |
| Expert I | 70-80 | 80 | 100 | 80 | 8 | 12 | - |
| Expert II | 80-90 | 90 | 100 | 90 | 9 | 12 | - |
| Expert III | 90-100 | 100 | 100 | 100 | 10 | 12 | 70 / 70 / 140 / 70 / 7 |
| Champion I | 100-110 | 110 | 130 | 110 | 11 | 12 | - |
| Champion II | 110-120 | 120 | 130 | 120 | 12 | 12 | - |
| Champion III | 120-130 | 130 | 130 | 130 | 13 | 12 | 150 / 150 / 300 / 150 / 15 |
| Master I | 130-140 | 140 | 160 | 140 | 14 | 12 | - |
| Master II | 140-150 | 150 | 160 | 150 | 15 | 12 | - |
| Master III | 150-160 | 160 | 160 | 160 | 16 | 12 | 150 / 180 / 300 / 180 / 18 |
| Paragon I | 160-170 | 170 | 190 | 170 | 17 | 12 | - |
| Paragon II | 170-180 | 180 | 190 | 180 | 18 | 12 | - |
| Paragon III | 180-190 | 190 | 190 | 190 | 19 | 12 | 160 / 180 / 300 / 180 / 18 |
| Saint I | 190-200 | 200 | 220 | 200 | 20 | 13 | - |
| Saint II | 200-210 | 210 | 220 | 210 | 21 | 13 | - |
| Saint III | 210-220 | 220 | 220 | 220 | 22 | 13 | 160 / 180 / 300 / 180 / 18 |
| Ethereal I (I) | 220-230 | 230 | 250 | 230 | 23 | 13 | - |
| Ethereal I (II) | 230-240 | 240 | 250 | 240 | 24 | 13 | - |
| Ethereal I (III) | 240-250 | 250 | 250 | 250 | 25 | 13 | 160 / 180 / 300 / 180 / 18 |

(Rank column = the rank you are in; "Player lvl range" is base level during that rank; gem limit from `TbPlayerSubRankInfo.GemLevelLimit`.)

**What the pattern says (answers "can skill and gear levels keep up with player level?" for caps; costs are a separate question):**
- **Skills:** the cap equals the player's base level at every level (Elite I at level 45 caps skills at 45), so skills can never be *ahead* of level, only equal. In the bless range the skill cap is 1:1 with player bless level at Expert III (70/70) and Champion III (150/150) but gets ahead afterwards: Master III 180 vs 150, Paragon III onward 180 vs 160. From Champion III on the table also lets a skill sit at bless 30 with player bless 1 (and +10 per 10 player levels).
- **Equipment:** cap is a plateau for the whole 3-step tier and **ahead of the player level** until the tier's last step (Elite I-III cap 70 while the player is 50-70; Expert I-III 100; Champion 130; Master 160; Paragon 190; Saint 220; Ethereal I 250). Bless range: +20 per 10 player bless levels, to 140 at Expert III and 300 at Champion III and later.
- **Pets:** the cap is the rank's top level for the whole sub-rank (Elite I at level 40 already caps pets at 50), so up to 10 levels ahead of the player; bless range half of equipment (+10 per 10 player bless levels; max 70 / 150 / 180).
- **Relics:** cap is the rank index: 1 at No Rank to 25 at Ethereal I (III) (one level per sub-rank); bless range +1 per 10 player bless levels (7 / 15 / 18). `TreasurePropBless`/`PetPropBless` ids (1301-1306, 1351-1356) point to the prop bonuses of the bless range; their content is not decoded here.
- **Gems:** limit 12 until Paragon III, 13 from Saint I; not bless-scaled.
- **Caps are not the binding limit for skills and pets**: they equal level, so the question becomes cost per level (skill/pet upgrade costs are in other tables, not decoded here) and, in the bless range, the gap rule below.

**Gap rule (`TbSystemLevelGapLimitInfo`, 276 rows, seasons 2-6 = Champion...Saint [T/C]):** applies only in the bless range to **Skills (130-280 at Champion, up to 250-430 later), Pets, Relics**. To raise a slot to a level L+1 in the band (Level_i, Level_i+10], the *lowest* slot of that system must already be at least Level_i. In plain terms: past each multiple of 10 (Champion: from 130 on; Master 160; Paragon 190; Saint 220; Ethereal I 250) all skill slots must be levelled together; you cannot pull one slot ahead by more than a 10-level band. Equipment is not in this table; it has its own rule in code (other equipment slots must reach the base cap first) [C]. Expert (season 1) and Ethereal II have no rows. All rows have `IsOpen` = 1 and `LimitLevel` = `Level`.

## 3. Map level mapping (`TbPlayerMapLevelInfo`, 826 rows) [T/C]

Only for levels above the base cap (bless levels). `GetMapLevel(level, subRank)` maps a player/stage level to a "map level" used for **monster/stage level scaling** in the season/bless range (`FormulaHandler.CalcActivityFestivalMonsterLevelAndSubRank` checks `PlayerRankUtils.IsSeasonLevel` and calls `GetMapLevel`, [C]; also used in `EntityExtendParameterInfoParser`). Expert III 100-170 maps to 100-310 (about 3 map levels per bless level), Champion III 130-240 to 130-350, Master III 160-300 to 156-439, Paragon III 190-330 to 190-465, Saint III 220-400 to 220-580, Ethereal I (III) 250-430 to 250-610. The engine should apply it when a stage/monster level is derived above the base cap.

## 4. Milestone rewards (`data\milestones.csv`)

Value column `value_D` uses the yardstick of `notes\shop_value.md`: 1 Dawnium = 1, 1 Rolla = 1/207.5 (Elite I parity, assumed), 1 Stamina = 4.8, other items at `TbItemInfo.Price` when priced in Dawnium or Rolla; chests, EXP and score tokens are unvalued (listed in `unvalued`). **Stellatie is valued at its sticker 100 D, but `shop_value.md` says it is always buyable for 100 D and never scarce, so rows rich in Stellatie overstate real value.** Rank-scaled rules are evaluated at Elite I.

| Source | Rows | Trigger | Reward (examples) | Value D (sum) |
|---|---|---|---|---|
| `TbTaskInfo` Main | 759 | map progress (688), rank-up (24), item/equip levels (14), misc | Stellatie, Refined Ore, Rolla, badges | 46,332 |
| Main, rank-up tasks | 24 | promotion to each rank (Apprentice I...Ethereal I (III)) | **5 Stellatie per rank at Apprentice I-III, Elite II-III, Expert II-III; 10 Stellatie at Elite I, Expert I, Champion I-Ethereal I (II)**; Ethereal I (II)/(III) add a Prismite Crest | 500-1,900 each |
| `TbTaskInfo` Profession | 7 | class rank 2..8 | 10 Covenite each | 1,000 each |
| `TbTaskInfo` AchievementTitle | 11 | counts (150/300/500...) | titles (timed 168 h items), no value | 0 |
| `TbTaskInfo` Branch | 146 | none (flagged "Jumpable"), 1 by stage | mostly empty; 9400-series gives Stellatie x5, Chrono Sand 1,325, a relic, a pack | 78,200 (rule heavy) |
| Daily / Weekly / Map15GroupDaily | 20 | daily or weekly counts | Dawnium 30-50, Blessing Card, gifts | 3,624 |
| `TbSevenDayTask*` tasks | 1,348 | activity 1: 14 days; 100-105: season activities (explore, cultivation, gameplay) | 93 tasks of activity 1: 18,030 D (Stellatie, Bond Trinket, certificates) | 129,170 |
| `TbSevenDayTaskScoreRewardInfo` | 224 | cumulative score (100 per step); max 1,400 (act 1, 100), 2,800 (101), 4,200 (102-105) | 14 steps per 1,400 points; main reward flagged; class-specific for Warrior and Mage | 93,950 |
| `TbStepAwardInfo` | 483 | damage score in Secret Area (lists 100-117), Joint Strike (201-208), Difficulty Challenge (301-305), Funny Boss (1010), list 1000 unreferenced | Stellatie, badges, items per step | 32,254 |

Notes: (a) activity 1 is the new-player 14-day event (phase 1 days 1-7, phase 2 days 8-14; 93 tasks, 14 score steps worth about 5,600 D); activities 100-105 are season events, one per season window. (b) Step award lists are boss damage steps, not player progression; they are daily or per-phase and repeat. (c) The level-trigger rows in Main are mostly item/equip/skill level counts (e.g. weapon +15, +20) not player level, except 2001 (level 20: Stellatie x2). (d) **Commissions (Delegate, 2,884 tasks) and battle-pass tasks are not milestones and are left out** (see commission notes). (e) Tasks with a RewardRuleId are expanded as expected value (flagged in `note`); rank-scaled counts use the Elite I column of `TbLevelNumber`, assuming its list index follows sub-rank order [U].

## 5. Pity and time limits

- **`TbRandomAwardGuaranteeInfo` (152 rows) [T]:** 38 random pools (51200-51203 empty pool lists; 51224-51257 each 10-20 relics, i.e. the relic chest pools). Four bands by `HoldingRate` (share of the pool's items you already own): 0-0.2 -> guarantee count 1, 0.2-0.4 -> 2, 0.4-0.6 -> 4, 0.6-1.0 -> 0 (none). `IsHasGuarantee`/`GetGuaranteeCount` return the count for the band [C]. Reading: while you own less than 60% of a pool a guaranteed new item arrives after at most 1, 2 or 4 draws (the exact trigger, per draw or per N draws, is evaluated server-side [S/U]); above 60% there is no guarantee. All 34 pools have identical bands. This is the relic acquisition pity the ledger could not see.
- **`TbItemTimeLimitInfo` (67 rows) [T]:** 44 items with fixed duration (168 h = 7 days: 7-day armor/wings and the 11 achievement title items; Primordial Whetstone - ATK 168 h; one 720 h memorial item), stacking allowed with max duration 8,670-16,800 h; 23 event currencies expire at the event end (end group ids 2000-2286, e.g. Starfrost Crest, Wonder Ticket, Floral Token, Souvenir Coin). Event currencies must be spent before the event ends.
- **`TbRankKeepTimeOverrideInfo` (163 rows) [T]:** rank keep days 102-115 by plane id range for Master (19 rows), Paragon, Saint, Ethereal I (48 rows each): the number of days a rank is held per plane (server season) window, shorter for later planes (115 days for early planes, falling 1 day per block of 100 plane ids to 102). Meaning of plane/season clock is [U].

## 6. What is server-side, and what the engine needs

- **Server-side [S]:** bless EXP income (how overflow EXP converts), EXP per kill/tap, pity trigger, rank keep clock, Season score ranking rewards.
- **Engine inputs:** (1) `system_level_caps.csv` keyed by (rank, player base level, player bless level) for skill/equip/pet/relic/gem caps; (2) `level_bless.csv` cumulative EXP per tier; (3) `system_level_gap_rules.csv` for lockstep levelling in the bless range; (4) `milestones.csv` filtered by trigger_rank / trigger_level for planned income; (5) from the player later: bless EXP income per hour and which rank they are in.
- **Open for the progression engine:** skill, pet and relic *costs per level* (to answer whether levels keep up), TbPlayerSubRankInfo promotion costs (columns `promotion_cost` in the caps CSV).

## 7. In-game tests (list only)
1. At the top level of Expert III, check that skills above level 100 appear only after the first bless level and that the bless level cap shown is 70.
2. Gain EXP at the base cap and record when and how bless EXP appears (confirms conversion).
3. At Champion III with player bless 1, check the skill bless cap is 30 (per the table) and equipment cap 20.
4. Try raising a single skill slot past 140 at Champion III while others sit at 130 (expected blocked by the gap rule).
5. Record how many relic chest draws pass between new relics at 0-20%, 20-40%, 40-60% owned (expected at most 1, 2 and 4).
6. Check a rank-up reward in the mail/task list: Stellatie x5 vs x10 at Apprentice I, Elite I, Expert I.
7. Record the stage level shown for a stage at bless level 1 of Expert III (expected 103 via the mapping).

## 8. Upgrade costs and "can levels keep up" (`scripts\upgrade_costs.py`)

Exports: `data\upgrade_costs.csv` (4,386 rows: every level step with cost and cumulative cost; columns Rolla, Battle Essence, Raw Ore, Refined Ore, Chrono Sand, Rare Chrono Sand, Epic Chrono Sand, pet EXP), `data\upgrade_cap_cumulative.csv` (124 rows: cumulative cost per slot to reach each rank's cap, and the max-bless cap at the top step of each tier), `data\relic_star_costs.csv` (relic star-ups by quality, cumulative pieces).

**Tables and convention [T/C]:** a row "Level L" is the cost to *reach* L from L-1 (`GetAllCostItem(level+1)`, `GetUpgradeAllMaterials` sum from current+1). Everything starts at level 1. Beyond the base cap the bless tables are used (cost of bless level n, tier from the rank, `lv - maxBaseLevel` = n). Costs are per slot; the cost does not depend on the rank, only the cap does.

| System | Tables | Cost items | Slots |
|---|---|---|---|
| Skills | `TbSkillSlotUpgradeMaterialInfo` (250 levels), `TbSkillSlotUpgradeBlessInfo` (300 per tier) | Battle Essence only (35 at level 2, 1,825 at 50, 6,025 at 100, 108,625 at 250) | per skill slot; number of slots is an engine input (not found in tables here) |
| Equipment | `TbEquipUpgradeMatInfo` (250), `TbEquipUpgradeBlessMatInfo` (300 per tier) | Raw Ore (+ Refined Ore at some milestone levels) and Rolla at exactly 2 Rolla per ore (level 70: 5,380 ore, 10,760 Rolla; level 100: 9,280 ore) | same cost for all 5 pieces: Weapon, Helmet, Clothes, Boot, Off-Hand |
| Pets | `LevelExp` id 2 (252 levels, cumulative), `TbPetUpgradeBlessInfo` (170 per tier) | EXP only (fed by Basic / Premium / Deluxe Treats = 50 / 400 / 2,000 EXP, `TbPetFoodInfo`); `PetSharedLevel` = minimum level across the 4 slots | **4 formation slots** (`PlayerPetSlotDataWrap`, factors `[1, 0.5, 0.5, 0.5]`), not per pet owned; bless bar runs on `BlessExp` alone once base EXP hits cap, so base and bless cumulative EXP add (`LM016`) [C] |
| Relics | `TbTreasureLevelInfo` (levels 2-25), `TbTreasureBlessInfo` (17 per tier) | Chrono Sand (levels 2-4), Rare Chrono Sand (5-10, Expert bless), Epic Chrono Sand (11-25, bless Champion on), plus Rolla | 4 relic slots per element (`TbGameSettings.TreasureMaxSlotCount`, up to **20 slots** across 5 elements: Wind, Water, Fire, Light, Dark); each slot has its own level |
| Relic stars | `TbTreasureUpgradeInfo` (28 rows) | pieces by quality and star | per relic; not rank-capped; see `relic_star_costs.csv` |

Cross-check: Rare Chrono Sand to level 10 sums to 11,400 per relic and the Elite-cap relic (level 5) needs 750; this matches the figures in `notes\shop_value.md` (750 per relic at the Elite I cap) [T].

**Cumulative cost per slot to reach each rank's base cap (`upgrade_cap_cumulative.csv`):**

| Rank (cap) | Skill: Battle Essence | Equipment piece: Rolla / Raw Ore / Refined Ore | Relic: Rolla / sand | Pet EXP |
|---|---|---|---|---|
| Apprentice III (40) | 15,070 | 61,880 / 30,940 / 1,570 | 8,100 / 4,500 Chrono | 61,870 |
| Elite III (70; equip 70) | 79,720 | 284,980 / 142,490 / 3,760 | 37,800 / 3,300 Rare | 417,380 |
| Expert III (100) | 210,970 | 724,680 / 362,340 / 6,310 | 110,700 / 11,400 Rare | 1.04 M |
| Champion III (130) | 480,720 | 1.51 M / 754 k / 9,220 | 262,575 / 3,375 Epic | 2.39 M |
| Master III (160) | 953,070 | 2.93 M / 1.47 M / 12,385 | 528,075 / 9,275 Epic | 6.77 M |
| Paragon III (190) | 1.83 M | 5.92 M / 2.96 M / 15,680 | 1.11 M / 22,175 Epic | 15.3 M |
| Saint III (220) | 3.40 M | 11.6 M / 5.81 M / 19,085 | 2.12 M / 44,675 Epic | 29.8 M |
| Ethereal I (III) (250) | 6.03 M | 21.3 M / 10.7 M / 22,565 | 3.81 M / 82,175 Epic | 51.1 M |

Cumulative to the **maximum bless cap** at the top step of each tier (per slot): Expert III skill 778 k BE (level 170), equipment 5.13 M Rolla + 2.56 M ore (level 240), pet 4.12 M EXP; Champion III skill 3.63 M BE (280), equipment 22.6 M Rolla (430), pet 23.8 M EXP; Master III skill 7.5 M BE (340); Ethereal I (III) skill 43.1 M BE (430), equipment 240 M Rolla + 120 M ore (550), pet 391 M EXP. All rows: `upgrade_cap_cumulative.csv`.

**Reading for "can levels keep up with the cap" (illustrative only — uses outdated `shop_value.md` section 8 rates: per stamina 804 Rolla, 80.4 ore, or 100 Battle Essence; regen 5/h = 120/day; ignores outside income):**
- **Skills:** to the Elite III cap one slot needs 79,720 BE = about 800 stamina (about 6.6 days of regen) per slot; the last step (level 70) alone costs 3,025 BE = 30 stamina. Skill cost is modest next to gear until the bless range.
- **Equipment is the bottleneck:** one piece to the Elite III cap (level 70) needs 142,490 ore + 284,980 Rolla, about 1,770 + 355 = 2,100 stamina; five pieces about 10,600 stamina, i.e. about 88 days of full regen. Equipment cap is *above* player level, so equipment is the system you will not be able to keep at its cap; the cap is only reached if outside ore and Rolla sources (mining, shops, Legion, Grand Mine, offline) carry most of it. Unexplained: ore tap yields (unverified in facts.md).
- **Relics:** cheap in Rolla at low ranks but need Rare/Epic Chrono Sand; the Rare Chrono Sand total of 11,400 per relic and the Moment Sand mine source (30 Rare per mine, `shop_value.md`) are the gate; Epic sand rises steeply from Champion (3,375) to Ethereal I (82,175) and there is no known table source of Epic Chrono Sand [U].
- **Pets:** EXP is only fed by treats; table source of treats not traced here.
- **So:** "level at the cap" is cost-bound for equipment from the first ranks, plausibly feasible for skills and relics at low ranks, and bound by the gap rule plus cost in the bless range. The engine needs: Raw Ore, Rolla, Battle Essence, sand and treat income per day (progression inputs, not asked of the user) to turn this into a days-to-cap number.
