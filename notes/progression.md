# Progression tables: ranks, eras, class tiers, class change route

Everything is from the decoded client tables (V), the decompiled code (C), or marked as inference (I) / unknown (U). Rank names are the in-game English names (`Rank.*` text keys) with the table name in brackets. Forum cross-check lives in `forum_crosscheck.md`.

## 1. Rank ladder (`TbPlayerSubRankInfo`, `TbSystemLevelLimitInfo`, `TbLevelNumber` row 6)
"Cost" is what the promotion INTO that rank costs. "Mult" = Material Realm / kill income multiplier. Caps are the maximum at that rank. Rel = relic (treasure) level cap.

| In-game rank (table) | Player lvl | Equip | Pet | Rel | Mult | Cost into this rank |
|---|---|---|---|---|---|---|
| No Rank (Norank) | 10 | 10 | 10 | 1 | 1.0 | |
| Apprentice I (Blackiron1) | 20 | 40 | 20 | 2 | 1.6 | 600 Rolla, 2 Chalk Stone Shard |
| Apprentice II (Blackiron2) | 30 | 40 | 30 | 3 | 2.1 | 5,500, 5 Chalk Stone Shard, 20 Bellflower |
| Apprentice III (Blackiron3) | 40 | 40 | 40 | 4 | 2.65 | 10,500, 5 Rotting Petal, 30 Bellflower |
| **Elite I (Bronze1)** | 50 | 70 | 50 | 5 | 3.35 | 20,000, 5 Mantis Scythe, 40 Bellflower |
| Elite II (Bronze2) | 60 | 70 | 60 | 6 | 4.15 | 36,200, 5 Depleted Core, 30 Copper Rose |
| Elite III (Bronze3) | 70 | 70 | 70 | 7 | 4.95 | 51,700, 5 Crab Claw, 40 Copper Rose |
| Expert I (Silver1) | 80 | 100 | 80 | 8 | 5.75 | 64,800, 5 Spiky Ball, 50 Copper Rose |
| Expert II (Silver2) | 90 | 100 | 90 | 9 | 6.65 | 110,900, 5 Shattered Magatama, 30 Ocean's Tear |
| Expert III (Silver3) | 100 | 100 | 100 | 10 | 7.7 | 115,500, 5 Straw Rope, 40 Ocean's Tear |
| Champion I (Gold1) | 110 | 130 | 110 | 11 | 10 | 179,800, 5 Shell Shard, 50 Ocean's Tear |
| Champion II (Gold2) | 120 | 130 | 120 | 12 | 10.8 | 215,800, 5 Inner Core, 30 Misty Dream |
| Champion III (Gold3) | 130 | 130 | 130 | 13 | 11.8 | 259,300, 5 Dusty Puppet Mask, 40 Misty Dream |
| Master I (Saint1) | 140 | 160 | 140 | 14 | 19 | 297,000, 5 Tattered Talisman, 50 Misty Dream |
| Master II (Saint2) | 150 | 160 | 150 | 15 | 19.5 | 433,200, 5 Brittle Twig, 5 Sharp Horn |
| Master III (Saint3) | 160 | 160 | 160 | 16 | 20 | 452,800, 5 Runic Fragment, 5 Micro Mass |
| Paragon I (Legend1) | 170 | 190 | 170 | 17 | 40 | 589,800, 5 Fallen Crest, 5 Micro Mass |
| Paragon II (Legend2) | 180 | 190 | 180 | 18 | 42.5 | 912,600, 5 Plush Filling, 5 Volt Battery |
| Paragon III (Legend3) | 190 | 190 | 190 | 19 | 45 | 1,016,100, 5 Arcane Winder, 5 Metal Screw |
| Saint I (Angel1) | 200 | 220 | 200 | 20 | 70 | 1,580,000, 20 Plush Filling, 20 Metal Screw |
| Saint II (Angel2) | 210 | 220 | 210 | 21 | 75 | 1,690,000, 10 Magma Stalagmites, 10 Frost Crystals |
| Saint III (Angel3) | 220 | 220 | 220 | 22 | 80 | 1,800,000, 10 Molten Drops, 10 Frostborn Snowball |
| Ethereal (Godtouched1_1 to 1_3) | 230 / 240 / 250 | 250 | = lvl | 23 / 24 / 25 | 100 / 110 / 120 | 2,000,000 / 2,150,000 / 2,400,000 + 10-20 of items 43081-43084, Magma Stalagmites, Frost Crystals |
| Ethereal II-III, Ascendant (Godtouched2_1 to Demigod3_3) | 260 to 400 (+10 per step) | not in table | = lvl | not in table | not in table | 2,000,000 to 2,400,000 + the same item families |
Gem cap is 12 up to Paragon III, 13 from Saint I. Names for items 43081-43084 are not in the text pack. Naming collision: the table's "Saint" era is the game's "Master", and the table's "Angel" era is the game's "Saint".

## 2. Eras: names, length, server-day window, season, score grades
`TbRankKeepTimeInfo` (OpenTest, the only release type the US rows use), `TbAstrologicalSeasonConfig`, `TbEquipCabinetEvaluateInfo`. Day windows assume day 1 = first server day; the user's server day 1 is about 2026-12-12 (U, confirm in game).

| Era (table) | Days | Server days | Season | Score weight (lvl / equip / relic / skill / pet) | Equip score C / SSS | Bless caps at the era's step 3 (equip / relic / skill / player) |
|---|---|---|---|---|---|---|
| Apprentice (Blackiron) | 3 | 1-3 | none | none | 430 / 670 | none |
| Elite (Bronze) | 8 | 4-11 | none | none | 1,160 / 1,740 | none |
| Expert (Silver) | 35 | 12-46 | **S1** | 100 / 38 / 57 / 13 / 14 | 4,000 / 15,000 | +140 / +7 / +70 / +70 |
| Champion (Gold) | 67 | 47-113 | **S2** | 100 / 18 / 33 / 7 / 8 | 4,670 / 17,770 | +300 / +15 / +150 / +150 |
| Master (Saint) | 101 | 114-214 | S3 | 100 / 14 / 26 / 5 / 6 | 5,600 / 21,200 | +300 / +18 / +180 / +150 |
| Paragon (Legend) | 101 | 215-315 | S4 | 100 / 17 / 28 / 5 / 11 | 5,600 / 21,200 | +300 / +18 / +180 / +160 |
| Saint (Angel) | 101 | 316-416 | S5 | 100 / 18 / 30 / 6 / 12 | 5,600 / 21,200 | +300 / +18 / +180 / +160 |
| Ethereal (Godtouched1...) | 101 each | 417+ | S6, S7 | 100 / 20 / 35 / 6 / 12 | 5,600 / 21,200 | +300 / +18 / +180 / +160 |
Gold keep time is 67 in OpenTest and 83 in AdvanceTest. `BaseBlessAwardCount` (season currency base): S1 10, S2 45, S3 65, S4 120, S5 150, S6/S7 200.

**Does the day window gate promotion? Yes (C).** `PlayerRankUtils.IsRankLimited(subRank)` returns true when the rank is above the server's `MaxAvaiableRank` (built from the keep-time table by server day, `ServerDataManager`) or above the server's `PlanesRank`. So you can promote into Elite I from day 4 of the server, Expert I from day 12, Champion I from day 47 (all assuming you also have the Rolla and items). Region/map rows (`TbMapRegionInfo`, maps 11 to 14) carry no server-day gate (`LimitServerRank` None, release time 0); maps are gated by player level, the previous stage and rank, so Dragon Country (map 14) opens through Champion I and level 98-100 plus story clears, which only the day clock lets you reach.

## 3. What each rank or level unlocks (`TbFunctionLimitInfo` and others)
| Gate | Unlocks |
|---|---|
| Apprentice I | Chat, Private Chat, Friends, Add Relationship, Message Push, Demon Battlefield, Material Realms, Team, Legion shop 20 |
| Apprentice II | Player Top |
| Apprentice III | Battle fast-forward; Daily Quests, Weekly Quests, Commissions |
| Elite I | Chat actions (emotes), friends obelisk, "Accessible to Elite I+" (area untraced), rank conditions 50 / 204 / 422 in `TbConditionInfo` (features untraced); tasks "Reach Elite I" pay 10 Stellatie (main) and 10 Growth Certificate + T4 Raw Ore Casket + 20 Refined Ore + 1 Stellatie (seven-day) |
| Expert I | Pet ability page 2; Legion Fight needs Expert |
| Champion I | Pet ability page 4 |
| Master I | Pet ability page 6; shop good 4006 (item 53104, 14,400 Dawnium) |
| Paragon I | Pet ability page 8; shop good 4007 (item 53105, 14,400 Dawnium) |
| Saint I | Pet ability page 9; shop good 4008 (item 53106); Sanctified Essence shop good 5100 |
| Ethereal I step 1 / Ascendant I step 1 | Item merges 41403 / 41404; pet ability page 10 (Ethereal) |
| Level 5 / 10 / 11 / 12 | battle accelerate / Player Top entry and batch use / item merge / equip decompose and skill fast level-up |
| Level 14 / 15 / 20 / 25 / 30 | Tasks / Legion (guild) / knowledge quiz / map auto-interaction / hang-up quick receive |
| Level 38 / 40 / 41 | Home visit / bed speed confirm and pet group 2 / six item merges |
| Level 70 / 100 / 120 | pet group 3 / Freedom Profession (class change feature) and pet group 4 / pet group 5 |
Cart items unlock by level (`TbHangUpInfo`): equipment 15, sand 24, pet food 45. Pet ability pages 3, 5 and 7 are not rank gated in the table (I: they follow the previous page).

## 4. Class tiers (`TbProfessionBaseInfo.PromoteConditon`, code `ClientProfessionPromotePrerequisitesCondition`)
Promotion needs only two numbers: class level of the previous class, and total class level across all classes. No rank or player level is checked.

| Tier | Mage line | Warrior line | Previous class level | Total class level | NPC id | Class max level |
|---|---|---|---|---|---|---|
| 1 | Mage (Fashi) | Warrior (Zhanshi) | none | none | none | 182 |
| 2 | **Sorcerer (Shushi), Sage (Xianzhe)** | Knight-type (Huwei), Fighter-type (Doushi) | 18 | 20 | 8423 | 114 |
| 3 | Archmage (Modaoshi), Arcanist (Mishushi) | Dunjiashi, Kuangzhanshi | 16 | 48 | 8441 mage / 8442 warrior | 108 |
| 4 | Destroyer (Huimiezhe), Dominator (Zhangkongzhe) | Shouhuzhe, Zhengfuzhe | 19 | 89 | 8452 | 120 |
| 5 | Legend tier of those four | | 40 | 180 | 10502 | 120 |
| 6 | | | 50 | 280 | 10611 | 120 |
| 7 | | | 55 | 380 | 10705 | 120 |
| 8 | | | 55 | 480 | 10801 | 120 |
Class levels are bought with the class badge of that class (Mage Badge 351, Sorcerer 354, Sage 355). Mage class badges: 405 to reach class level 18, 480 to level 20, 520 to level 21 (`TbProfessionLevelCostInfo`, cumulative). Badges come from ranking up skills of that class (0.2 badge per shard; 1 Stellatie is about 8.9 shards, about 1.78 badges; see `goddess_prayer.md`).

## 5. The class change to Sorcerer / Sage: where and what
- **NPC:** 8423 "Nina" (妮娜), `NpcType ProfessionTutor`, in **map 12 = Cinder Ridge** (`TbNpcNavigateInfo` 8423: map 12, logic entity 1802, navigable from level 1; `TbMapLogicEntityTag` tag "妮娜_日常"). Her tier-2 dialogue is `ProfessionTutor2_public`.
- **Gate to talk to her (CORRECTED):** the condition id 4108 in her dialogue row and on region 18 is `TbConditionInfo` 4108 = story flag **"FirstMeetNina" seen at least once**, not stage 4108 (Conquest F8; that was an id collision and my earlier reading was wrong). So: Cinder Ridge region 18 only opens after you have had Nina's first-meet conversation (`TbMapTalkInfo` `FirstMeetNina`, tag "妮娜_日常", no condition, touch her), and her tier-2 class dialogue `ProfessionTutor2_public` also needs that first meeting. Nothing in the tables ties the class change to the guild or to a rating. Region 18 is the main region right after her; `AccessibleConditionId` on a region always points to `TbConditionInfo` (e.g. 1211 = Cinder Ridge region 1 progress 100%, 1212 = region 3 100%, 1213 = region 4 100%, 1218 = region 18 100%).
- **Where she stands (I):** the region tables do not list NPC positions. Main-line regions in map 12 run 0, 3, 5, 9, 12, 17, 18; regions 0, 17 and 27 have no rating bands (hub/town style), 17 is the only main region between 12 and 18 and is adjacent to 12, so region 17 is the likely spot. Confirm in game.
- **Class requirements:** Mage class level 18 and total class level 20 (the in-game promote prompt shows both). Cost to get there from nothing: 405 badges to level 18. The earlier note assumed you are already class level 20, so check the prompt; if so nothing more is needed.
- **Power benchmark:** no rating is required to talk to her. The only gate to reach her is progress: region 18 needs the Nina first-meet, regions 3/4/5 need the previous region at 100% (conditions 1211-1213). Rating only matters for surviving the fights on the way (section 7).
- **Time:** not table-gated; it is the time to finish the regions on the path and have the class level (18 / total 20) ready.

### What to put into the class change (I, not simulated)
- Stats: the tables only support a stat-neutral view. At class level 50 Sorcerer gives ATK 6% and SPD 6%, Sage HP 6% and DEF 6%; flat class stats are identical (`level_props.csv`, `mage_sorcerer_vs_sage.md`). Rating-wise, equipment is the largest rating block at your rank (cap 70 now, gear is 5 pieces), then skills, pets, relics.
- Skills: the game recommends for Sorcerer "Burning Flame" (Blazing Fire Ring, Fireball, Fiery Star Trail, Flame Jet + Heart of Flame, Flaming Path, Raging Wildfire, Void Bubble), Frozen Torrent, Windstorm, Thunderstorm; for Sage "Summon Squad", "Dark Sorcery", "Radiant Restoration" (`TbSkillRecommendInfo`). A class promotion keeps all Mage skills (nothing is lost) and adds 11 skills of the new class. The forum (TW, F) says Sorcerer is the safer pick over Sage for the 4th class and the forum plan is to keep skill tickets for the 3rd class.
- Free to reverse: class change is free once per 168 hours (`goddess_prayer.md`), so picking wrong costs one week at most.

## 6. To confirm in game (cheap)
1. Server day number (settles the day windows in section 2).
2. Class level and total class level on the promote prompt (section 5).
3. Whether region 18 is locked until you have met Nina, and which region she stands in.
4. Which Cinder Ridge region Nina stands in (region id vs the "V" label).

## 7. Region power bands (`TbMapRegionInfo`, maps 11 to 14 main line)
How the game uses the four numbers (C, `Formula.GetCombatRatingLevel`, `MapRegionStrengthDisplayUI`): they are ascending combat-rating thresholds t0 < t1 < t2 < t3. Your danger colour is the count of thresholds you have **not** reached: below t0 = 4 (worst colour), t0 to t1 = 3, t1 to t2 = 2, t2 to t3 = 1, at or above t3 = 0 (safest). t3 equals `FastStageCombatRating`, the rating at which the region can be fast-cleared (`GameFastType FastVictory`). `TbGameSettings.RecommendCombatRatingIndex` = 2, so **t2 is the recommended rating** (I: index 2 is the third value). If your rank is below the region's rank the UI shows a rank-suppressed state instead of a colour (`CalcRankSuppression`). In battle the server-side suppression curve (`TbFightCombatRatingSuppressionInfo`, `BattleFormulaHandler.CalcCombatRatingSuppression`) uses x = (your rating - recommended) / recommended and a piecewise line A*x + B: x at or below -0.5 gives -1.0 (full penalty), -0.5 to -0.2 gives 1.6x - 0.2, -0.2 to -0.09 gives 2.54x + 0.108, -0.09 to 0 gives 2.22x + 0.2, above 0 gives x + 0.3 (capped by a game setting). Coefficients shown for target level 11; they differ by target level. What the number multiplies is U (damage/defence effect, the call is server side). So being 20% under the recommended rating is a penalty of about -0.4, and 20% over is about +0.5 (I).

Rows are the Main regions; `Min lvl` = `LimitLevel` (player level needed to enter, 0 = none), `Cond` = `AccessibleConditionId`, an id into `TbConditionInfo`: 1211-1213, 1218 etc. are "region N of this map at 100% progress", 4108 is the story flag "FirstMeetNina", 4110 "MountLiftAfterBattle", 4113 "PhoenixFinish". t0 / t1 / t2 / t3 in thousands.

| Map | Region | Rank | Rec lvl | Min lvl | Cond | t0 | t1 | t2 (rec) | t3 (fast) |
|---|---|---|---|---|---|---|---|---|---|
| 11 Verdantglade | 0 | Blackiron1 | 10 | 0 |  | - | - | - | - |
| 11 Verdantglade | 2 | Blackiron1 | 12 | 0 | 1205 | 7 | 7.7 | 8.5 | 10 |
| 11 Verdantglade | 6 | Blackiron1 | 14 | 0 | 4003 | 10 | 10.9 | 12 | 14 |
| 11 Verdantglade | 8 | Blackiron1 | 16 | 0 |  | 11 | 12.4 | 13.6 | 15.5 |
| 11 Verdantglade | 10 | Blackiron1 | 19 | 0 |  | - | - | - | - |
| 11 Verdantglade | 12 | Blackiron1 | 18 | 0 | 4065 | 12 | 13.5 | 14.8 | 17 |
| 11 Verdantglade | 15 | Blackiron2 | 20 | 0 | 4066 | - | - | - | - |
| 11 Verdantglade | 20 | Blackiron2 | 22 | 20 |  | 19.5 | 21.5 | 23.6 | 27 |
| 11 Verdantglade | 25 | Blackiron2 | 24 | 20 |  | 22.5 | 25 | 27 | 31 |
| 11 Verdantglade | 27 | Blackiron2 | 26 | 22 | 1206 | 25 | 27.5 | 30 | 34.5 |
| 11 Verdantglade | 29 | Blackiron2 | 28 | 24 |  | 28 | 31 | 34 | 39 |
| 11 Verdantglade | 32 | Blackiron2 | 30 | 26 | 1207 | 30.5 | 34 | 37 | 42.5 |
| 11 Verdantglade | 38 | Blackiron3 | 30 | 0 |  | - | - | - | - |
| 11 Verdantglade | 42 | Blackiron3 | 32 | 0 | 4445 | 36 | 39.5 | 43 | 49.5 |
| 11 Verdantglade | 44 | Blackiron3 | 34 | 30 |  | 38.5 | 42.5 | 46.5 | 53.5 |
| 11 Verdantglade | 50 | Blackiron3 | 36 | 32 | 1208 | 43 | 47.5 | 52 | 60 |
| 11 Verdantglade | 52 | Blackiron3 | 38 | 34 |  | 45.5 | 50 | 54.5 | 62.5 |
| 11 Verdantglade | 54 | Blackiron3 | 40 | 36 |  | 48.5 | 53.5 | 58.5 | 67.5 |
| 11 Verdantglade | 56 | Bronze1 | 40 | 0 |  | - | - | - | - |
| 12 Cinder | 0 | Bronze1 | 40 | 36 |  | - | - | - | - |
| 12 Cinder | 3 | Bronze1 | 42 | 38 | 1211 | 55 | 60 | 65.5 | 75.5 |
| 12 Cinder | 5 | Bronze1 | 44 | 40 | 1213 | 79 | 86 | 93.5 | 107.5 |
| 12 Cinder | 9 | Bronze1 | 46 | 42 |  | 86.5 | 94 | 102.5 | 118 |
| 12 Cinder | 12 | Bronze1 | 48 | 44 |  | 89 | 98 | 107 | 123 |
| 12 Cinder | 17 | Bronze1 | 48 | 0 |  | - | - | - | - |
| 12 Cinder | 18 | Bronze1 | 50 | 46 | 4108 | 110 | 119.5 | 130.5 | 150 |
| 12 Cinder | 27 | Bronze2 | 50 | 0 | 1218 | - | - | - | - |
| 12 Cinder | 29 | Bronze2 | 52 | 48 | 1219 | 131.5 | 143 | 156 | 179.5 |
| 12 Cinder | 33 | Bronze2 | 54 | 50 | 4110 | 144 | 156.5 | 170.5 | 196 |
| 12 Cinder | 37 | Bronze2 | 56 | 52 | 1221 | 158 | 171.5 | 187 | 215 |
| 12 Cinder | 39 | Bronze2 | 58 | 54 | 1222 | 164.5 | 179 | 195 | 224 |
| 12 Cinder | 42 | Bronze2 | 60 | 56 |  | 184.5 | 200.5 | 218.5 | 251.5 |
| 12 Cinder | 55 | Bronze3 | 60 | 0 |  | - | - | - | - |
| 12 Cinder | 57 | Bronze3 | 62 | 58 | 1223 | 204 | 222 | 242 | 278.5 |
| 12 Cinder | 59 | Bronze3 | 64 | 60 |  | 214.5 | 233 | 254 | 292 |
| 12 Cinder | 69 | Bronze3 | 66 | 62 | 4113 | 230 | 250 | 270 | 310.5 |
| 12 Cinder | 72 | Bronze3 | 68 | 64 |  | 236 | 256.5 | 279.5 | 321.5 |
| 12 Cinder | 74 | Bronze3 | 70 | 66 |  | 247 | 268.5 | 292.5 | 336.5 |
| 12 Cinder | 77 | Silver1 | 70 | 0 |  | - | - | - | - |
| 13 Aqualis | 0 | Silver1 | 70 | 68 |  | - | - | - | - |
| 13 Aqualis | 3 | Silver1 | 72 | 70 | 1224 | 290 | 318.5 | 347 | 399 |
| 13 Aqualis | 5 | Silver1 | 74 | 72 | 1225 | 334 | 367 | 400 | 460 |
| 13 Aqualis | 13 | Silver1 | 76 | 74 | 1226 | 367 | 399 | 431 | 495.5 |
| 13 Aqualis | 15 | Silver1 | 78 | 76 | 1227 | 399 | 433.5 | 468 | 538 |
| 13 Aqualis | 20 | Silver1 | 80 | 78 | 1228 | 429 | 466.5 | 504 | 579.5 |
| 13 Aqualis | 30 | Silver2 | 80 | 0 | 1229 | - | - | - | - |
| 13 Aqualis | 33 | Silver2 | 82 | 80 |  | 489 | 537.5 | 586 | 674 |
| 13 Aqualis | 36 | Silver2 | 84 | 82 |  | 517.5 | 568.5 | 619.5 | 712.5 |
| 13 Aqualis | 38 | Silver2 | 85 | 0 |  | - | - | - | - |
| 13 Aqualis | 43 | Silver2 | 86 | 84 | 4139 | 545.5 | 599.5 | 653.5 | 751.5 |
| 13 Aqualis | 46 | Silver2 | 88 | 86 |  | 573.5 | 630 | 686.5 | 789.5 |
| 13 Aqualis | 49 | Silver2 | 90 | 88 | 4153 | 627.5 | 689.5 | 751.5 | 864 |
| 13 Aqualis | 60 | Silver3 | 90 | 0 |  | - | - | - | - |
| 13 Aqualis | 63 | Silver3 | 92 | 90 | 1230 | 689 | 757 | 825 | 948.5 |
| 13 Aqualis | 66 | Silver3 | 94 | 92 | 4157 | 725.5 | 797 | 868.5 | 999 |
| 13 Aqualis | 76 | Silver3 | 96 | 94 |  | 762 | 837.5 | 913 | 1050 |
| 13 Aqualis | 78 | Silver3 | 98 | 96 |  | 799 | 878 | 957 | 1100.5 |
| 13 Aqualis | 80 | Silver3 | 100 | 98 |  | 836.5 | 919 | 1001.5 | 1151.5 |
| 13 Aqualis | 82 | Gold1 | 100 | 0 |  | - | - | - | - |
| 14 Loong | 0 | Gold1 | 100 | 98 |  | - | - | - | - |
| 14 Loong | 5 | Gold1 | 102 | 100 | 4236 | 1481.5 | 1628 | 1774.5 | 2040.5 |
| 14 Loong | 10 | Gold1 | 104 | 102 | 1255 | 1547 | 1700 | 1853 | 2131 |
| 14 Loong | 15 | Gold1 | 106 | 104 | 4229 | 1630.5 | 1791.5 | 1952.5 | 2245.5 |
| 14 Loong | 20 | Gold1 | 108 | 106 | 1256 | 1858 | 2041.5 | 2225 | 2559 |
| 14 Loong | 21 | Gold1 | 108 | 0 |  | - | - | - | - |
| 14 Loong | 25 | Gold1 | 110 | 108 | 4209 | 1974 | 2169.5 | 2365 | 2720 |
| 14 Loong | 31 | Gold2 | 110 | 0 |  | - | - | - | - |
| 14 Loong | 36 | Gold2 | 112 | 110 | 4210 | 2212 | 2431 | 2650 | 3047.5 |
| 14 Loong | 40 | Gold2 | 114 | 112 |  | 2333 | 2564 | 2795 | 3214 |
| 14 Loong | 46 | Gold2 | 116 | 114 |  | 2444.5 | 2686.5 | 2928.5 | 3368 |
| 14 Loong | 51 | Gold2 | 118 | 116 | 4213 | 2558.5 | 2811.5 | 3064.5 | 3524 |
| 14 Loong | 56 | Gold2 | 120 | 118 |  | 2700.5 | 2967.5 | 3234.5 | 3719.5 |
| 14 Loong | 62 | Gold3 | 120 | 0 | 1258 | - | - | - | - |
| 14 Loong | 67 | Gold3 | 122 | 120 | 1259 | 2878 | 3162.5 | 3447 | 3964 |
| 14 Loong | 72 | Gold3 | 124 | 122 | 1260 | 2945 | 3236.5 | 3528 | 4057 |
| 14 Loong | 78 | Gold3 | 126 | 124 | 4228 | 3037.5 | 3338 | 3638.5 | 4184.5 |
| 14 Loong | 83 | Gold3 | 128 | 126 | 1261 | 3152 | 3463.5 | 3775 | 4341.5 |
| 14 Loong | 89 | Gold3 | 130 | 128 | 1262 | 3248 | 3569 | 3890 | 4473.5 |
| 14 Loong | 96 | Gold3 | 130 | 130 |  | 3456.5 | 3798.5 | 4140.5 | 4761.5 |

### Suppression curve for target level 46 and above (`TbFightCombatRatingSuppressionInfo`, identical for levels 46, 50, 100; level 11 differs slightly)
x = (your rating - recommended) / recommended, where recommended = t2 of the region (I). Value s(x), upper limit 1 (`CombatRatingSuppressionUpperLimit`):
| x range | s(x) | s at the band edges |
|---|---|---|
| x <= -0.5 | -1 (flat) | -1 |
| -0.5 to -0.2 | 1.73x - 0.133 | -0.998 to -0.479 |
| -0.2 to -0.09 | 2.45x + 0.14 | -0.35 to -0.08 |
| -0.09 to 0 | 2.22x + 0.2 | 0 to 0.2 |
| x >= 0 | x + 0.3, capped at 1 | 0.3 at parity, 1 at +70% |
Worked example, rating 84,000: region 5 (rec 93.5k) x = -0.10, s = -0.11; region 9 (102.5k) x = -0.18, s = -0.30; region 12 (107k) x = -0.21, s = -0.51; region 18 (130.5k) x = -0.36, s = -0.75. What s multiplies (damage dealt, damage taken, or both) is server side (U); the sign and size are from the table.
