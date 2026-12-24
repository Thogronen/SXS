# Gear scaling: item level, quality, enhancement ("+"), resonance, bless (2026-12-18)

Labels: **T** = table-verified, **C** = code-read (`decompiled\`), **U** = user-measured, **A** = assumed/unverified. In-game names: Apprentice (Blackiron), Elite (Bronze), Expert (Silver), Champion (Gold), Master (Saint), Paragon (Legend), Saint (Angel), Ethereal I-III (Godtouched1_1..3). Qualities: White, Blue, Purple, Orange, Mythic (file Gold), Divine (file Red). Slots: Main (Weapon), Off-Hand, Helmet, Armor (Clothes), Boots. Curves are rows of `data\level_props.csv` (class_id = curve id), queried by script, never opened whole. Earlier price lists are in `rating_equip_relic.md`; this note extends them to every rank and corrects one thing (section 2).

## 0. TL;DR formula (C: `BattleFormulaHandler.CalcEquipMainProps / CalcEquipSecProps`, confirmed U)
Per piece, main stat and the one rolled secondary stat:

`stat = floor( curve[PropId](item level) x (1 + curve1200(slot "+") / 10000) x (1 + curve[RankPropId](item level) / 10000) )`

- **item level** = a property of the dropped item (1 to the rank cap), picks the base curve row. **Quality** picks `RankPropId` (a flat percent, same at every level): White 0, Blue +10%, Purple +25%, Orange +42%, Mythic +62%, Divine +80% (and +90% for 54 later Divine items, curve 1216) (T: `TbEquipInfo.MainRankPropId` 1210..1216 vs `TbItemInfo.Quality`; curves 1211-1216 are constant at 1000/2500/4200/6200/8000/9000). The curve-1213 = Orange = 42% reading is confirmed U (Mech Staff 447 x 2.74 x 1.42 = 1,739, game 1.73K).
- **"+" (enhancement)** is per **slot** (5 slots), not per item; it carries over when you swap items (C: `equipUpgradeLevelDict[EquipPos]`).
- Affix lines ("other props") do not use the "+" (C), only item level and a roll (section 5).
- Bless levels (section 4) are an extra layer that only exists from Expert rank.

## 1. Item level, rank and drops (Q1)
**Each rank has two base-curve families, A and B (T).** Within a rank both families have White..Orange items; B is exactly +8% on A (ratio 1.078-1.081 at every rank, T) and also contains the Mythic items. Elite example: A = Stone Blade/Scepter/Rockshell Helm/Crystal Stone Armor/Grindstone Greaves (curve 1003), B = Mech Saber/Staff/Helm/Armor/Boots (curve 1004, ids 20020+). Off-Hand items use their own curves (1503/1504 for Elite) at **40% of the Main-slot curve** for the same stat (T: Elite B ATK 805 vs Off-Hand 322; same ratio at all ranks). Secondary stat = 40% of the main curve value of the same stat (T: Elite B level 70 sec Attack 322, Speed 257, Max HP 1,610; curve 1054).

**Rank cap = highest item level** (`TbEquipInfo.LevelLimit`, T) and equals the highest "+" you may have at that rank (`TbSystemLevelLimitInfo.EquipLevel` by sub-rank, T):

| Rank | player levels | item level cap = "+" cap | Daily Dungeon drop item level, Normal / Hard (T `TbDailyDungeonMapGroupInfo`, group x1) |
|---|---|---|---|
| Apprentice | 10-40 | 40 | 18-30 / 25-40 (group 11) |
| Elite | 40-70 | 70 | 40-55 / 50-70 (21) |
| Expert | 70-100 | 100 | 70-85 / 80-100 (31) |
| Champion | 100-130 | 130 | 100-115 / 110-130 (41) |
| Master | 130-160 | 160 | 130-140 / 140-160 (51) |
| Paragon | 160-190 | 190 | 160-170 / 170-190 (61) |
| Saint | 190-220 | 220 | 190-200 / 200-220 (71) |
| Ethereal I-III | 220-250 | 250 | 220-230 / 230-250 (81) |

Drop item level (C: `EquipInfo.CalcEquipFinalLevelByDropLevel`): `drop level + {0 or 1}`, clamped to the dungeon's range, to 250 and to the item's own LevelLimit; fixed-level items (Level > 0, e.g. Mythic set pieces at exactly the cap) ignore it. Groups x2..x7 (the sub-dungeons of each later rank) drop at the cap with extra **bless levels** 5 to 280 (T, section 4). **Where a normal map drop gets its drop level is server side: unknown.** The user's pieces at player level 44: item levels 40, 41, 41, 43 (U, `rating_equip_relic.md` section 9), consistent with "about the player level, under the cap" (A).

### T2: base stat of a White item at item level = rank cap, +0 (T, curves 1001-1016; A | B family)
| Rank | cap | Main ATK A / B | Helmet DEF A / B | Armor Max HP A / B | Boots SPD A / B |
|---|---|---|---|---|---|
| Apprentice | 40 | 268 / 289 | 268 / 289 | 1,342 / 1,449 | 214 / 231 |
| Elite | 70 | 745 / 805 | 745 / 805 | 3,728 / 4,026 | 596 / 644 |
| Expert | 100 | 1,859 / 2,008 | same | 9,298 / 10,041 | 1,487 / 1,606 |
| Champion | 130 | 4,128 / 4,458 | same | 20,640 / 22,291 | 3,302 / 3,566 |
| Master | 160 | 8,737 / 9,436 | same | 43,689 / 47,184 | 6,990 / 7,549 |
| Paragon | 190 | 17,729 / 19,147 | same | 88,648 / 95,739 | 14,183 / 15,318 |
| Saint | 220 | 37,438 / 40,433 | same | 187,190 / 202,165 | 29,950 / 32,346 |
| Ethereal I-III | 250 | 76,424 / 82,538 | same | 382,122 / 412,691 | 61,139 / 66,030 |
Weapon ATK = Helmet DEF = 1 unit, Armor Max HP = 5 units, Boots SPD = 0.8 units (T, same at every rank). Off-Hand (B family, White +0): Elite 322 ATK or DEF / 1,610 HP / 257 SPD; Expert 803 / 4,016 / 642; Champion 1,783 / 8,916 / 1,426; Master 3,774 / 18,873 / 3,019; Paragon 7,659 / 38,295 / 6,127; Saint 16,173 / 80,866 / 12,938; Ethereal 33,015 / 165,076 / 26,412 (T). Which stat an Off-Hand gives depends on its type: Shield DEF main, Book ATK, Ball Max HP, Glove SPD (T, `TbEquipTypeInfo`, class lists per type).

### T4: Elite weapon ATK, B family, by item level and quality (T arithmetic; the +43 column reproduces the in-game 1.73K at item level 40)
| item lvl | White | Blue | Purple | Orange | Mythic | Orange at +43 (x2.74) | Orange at +70 (x3.40) |
|---|---|---|---|---|---|---|---|
| 40 | 447 | 491 | 558 | 634 | 724 | 1,739 | 2,158 |
| 50 | 542 | 596 | 677 | 769 | 878 | 2,108 | 2,616 |
| 60 | 660 | 726 | 825 | 937 | 1,069 | 2,567 | 3,186 |
| 70 | 805 | 885 | 1,006 | 1,143 | 1,304 | 3,132 | 3,886 |
Within a rank, item level 40 to 70 grows the stat x1.80 (T); one item level is +1.5% to +2.5% at Elite. Compare: +1 "+" at 41-70 is only +0.7% (section 2).

### T3: "normal" finished Orange B piece at item level = cap and "+" = cap (what a maxed piece of each rank gives; T arithmetic)
| Rank | "+" mult | Main ATK | Helmet DEF | Armor HP | Boots SPD | 4-piece flat rating (ATK, DEF 2.5; HP 0.5; SPD 3.125) |
|---|---|---|---|---|---|---|
| Apprentice | x2.68 | 1,099 | 1,099 | 5,514 | 879 | 11.0k |
| Elite | x3.40 | 3,886 | 3,886 | 19,437 | 3,109 | 38.9k |
| Expert | x4.12 | 11,747 | 11,747 | 58,743 | 9,395 | 117k |
| Champion | x4.84 | 30,638 | 30,638 | 153,201 | 24,508 | 306k |
| Master | x5.56 | 74,499 | 74,499 | 372,527 | 59,600 | 745k |
| Paragon | x6.28 | 170,745 | 170,745 | 853,762 | 136,599 | 1.71M |
| Saint | x7.00 | 401,904 | 401,904 | 2,009,520 | 321,519 | 4.02M |
| Ethereal I-III | x7.72 | 904,814 | 904,814 | 4,524,083 | 723,847 | 9.05M |
Each rank step multiplies a maxed piece by about x3 (Elite to Expert x3.0, Champion to Master x2.4, Saint to Ethereal x2.3): **moving to the next rank's gear is worth far more than anything within the rank** (T). Mixed-slot totals add the secondary stat (40% of the same-curve main stat of its type) and the Off-Hand.

## 2. Enhancement "+" (Q2)
- **Multiplier curve 1200 (T)**, applied to main and secondary stat: +1..+4 = +5% each, +5 = +10%, +6..+9 = +5%, +10 = +10%, **+11..+40 = +3% per level with +6% on every 5th (15, 20, ...)**, **+41 and above = +2% per level with +4% on every 5th** (45, 50, ...). This is the same shape as `rating_equip_relic.md` section 1 but corrects "+3% per level above 10 forever": from +41 it is +2%. Multiplier (T): +5 x1.30, +10 x1.60, +20 x1.96, +30 x2.32, +40 x2.68, +43 x2.74, +50 x2.92, +60 x3.16, +70 x3.40, +100 x4.12, +130 x4.84, +160 x5.56, +190 x6.28, +220 x7.00, +250 x7.72.
- **Cap** (T `TbSystemLevelLimitInfo.EquipLevel`, C `GetMaxEquipBaseLevel`): 10 below level 10 (Norank), then 40 / 70 / 100 / 130 / 160 / 190 / 220 / 250 by rank, independent of player level inside the rank. The game-wide ceiling `PlayerEquipMaxUpgradeLevel` = 550 (T) = 250 base + up to 300 bless. At Elite the cap is 70 even at player level 40 (T, rows for Elite I at levels 40-44 all say 70) so the user's +43 is a choice, not a limit.
- **Cost per level (T `TbEquipUpgradeMatInfo`, same for all 5 slots)**: Raw Ore (41300) = half the Rolla price; Rolla (item 1); plus Refined Ore (41301) on every 5th level (levels 5, 10, 15, 20, 25 = 10, 30, 100, 170, 300; then 310 at 30, +10 per 5 levels, 390 at 70, 450 at 100, 580 at 250). Level 1 costs 35 Ore + 70 Rolla; 10: 80 / 160; 20: 580 / 1,160; 30: 1,280 / 2,560; 40: 2,080 / 4,160; 43: 2,380 / 4,760; 50: 3,080 / 6,160; 60: 4,180 / 8,360; 70: 5,380 / 10,760; 100: 9,280 / 18,560; 160: 26,000 / 52,000; 250: 172,000 / 344,000 (Ore / Rolla for that single level).
- **Cumulative cost from +0 (one slot; multiply by 5 for all slots)**: +10 = 575 Ore, 40 Refined, 1,150 Rolla. +20 = 4,125 / 310 / 8,250. +30 = 13,775 / 920 / 27,550. +40 = 30,975 / 1,570 / 61,950. +43 = 37,815 / 1,570 / 75,630. +50 = 57,275 / 2,260 / 114,550. +60 = 94,125 / 2,990 / 188,250. **+70 = 142,525 / 3,760 / 285,050.** +100 = 362k / 6.3k / 725k; +130 = 754k / 9.2k / 1.51M; +250 = 10.7M / 22.6k / 21.3M.
- **Gain per Rolla (T arithmetic)**: % of the slot's stat per +1 and per 1,000 Rolla: +1 5.0% (71 per 1,000), +5 8.3% (76), +6 3.8% (32), +10 6.7% (42), +11 1.9% (7.2), +15 3.5% (5.3), +20 3.2% (2.7), +30 2.7% (1.0), +40 2.3% (0.55), **+41 0.75% (0.17)**, +45 1.45% (0.28), +50 1.4% (0.23), +60 1.3% (0.15), +70 1.2% (0.11), +71 0.6% (0.05). Gain is a percent of the slot's current value, so the same % is worth more on a higher-quality or higher-level item (+43 to +44 on a 1,739 weapon is +13 ATK for 4,760 Rolla).
- **Where it stops being worth it**: the step is lumpy. Cheap and big up to +10 (about 40-75% per 1,000 Rolla); a clear drop at +11 and at +41 (the rate falls to 0.2-0.5% per 1,000 Rolla and never recovers). Past about +40 a new item of higher quality or rank is the better buy (A, depends on what acquiring costs; see the open question). "+" is kept per slot, so a quality swap keeps the "+" (C), which makes early "+" never wasted.
- Resonance (below) rewards getting 4-5 slots to the same "+" thresholds (every 5 levels).

## 3. Ascension / promotion / stars on gear (Q3)
**There is no star/ascension system on gear in the tables (T: no star column in `TbEquipInfo`; the "Promote" panel in the client is the "+" upgrade, C `EquipPromotePanel`, slot order Main, Off-Hand, Helmet, Armor, Boots from `TbGameSettings.EquipPromotePosSequence`).** What exists instead:
- **Resonance (T `TbEquipResonanceInfo`, 240 levels, C `EquipResonanceInfoParser`)**: level N is active when at least `EquipCount` equipped slots have "+" >= `EquipLevel`: levels 1-9 need 4 slots at +5, +10, ... +45; levels 10-240 need all 5 slots at +50 ... +1,200 (5 per level, which is 1,200 only reachable with bless levels). Each level gives +200 of one of Base Max HP %, Base ATK %, Base DEF %, Base SPD % in rotation (HP, ATK, DEF, SPD, HP, ...) and **all levels up to the active one add up** (C `TotalEffect` is cumulative). Percent is of the character's **base** stat (C `HandleBasePercentProps`, base before gear/relics/pets); unit assumed 200 = 2% (A, like other percent props = value/10,000). Examples (T for the thresholds): four slots at +40 = resonance level 8 = +2 steps of each of the four stats = about +4% base each (A on the unit); all five at +50 = level 10, at +70 = level 14 (all T thresholds; the level cap at Elite). The user's 40-43 gear: four slots at +40 gives level 8, a fifth slot at +40 does not add more until +50 (level 10 needs 5 slots at +50). **So bringing all five slots to +50 is a threshold worth planning for; +45 gets level 9 with four slots.**
- **Quality** (section 0) is the only "grade" multiplier: x1.00 / 1.10 / 1.25 / 1.42 / 1.62 / 1.80 (/1.90).
- **Set bonuses** (`TbEquipSuitInfo`, 64 suits, 2- and 4-piece attributes via `TbEquipAttributeInfo`): exist, not decoded here (A: listed in section 7).
- **Purify** (re-roll lines) costs item 41302 per use: 100, 300, 1,200 (use count 0, 1, 2+; T `TbEquipPurifyCostInfo`); **Inherit** (A: move "+"/affixes to another piece) costs 41302 x 300 / 1,200 / 3,200 for the 1st/2nd/3rd (T `TbEquipInheritCostInfo`). Meaning of both is assumed from the names.
- **Gem inlays** (`TbEquipInlaySiteInfo`, 25 sockets, 5 per slot, unlocked by conditions) and the **Equipment Cabinet** (`TbEquipCabinet*`, collection score tiers with percent bonuses such as +2% damage add) add separate stats; not gear scaling, noted for completeness (T tables exist, not analysed).

## 4. Bless levels (above the "+" cap, Expert rank and later) (T tables, scale A)
The player gets bless levels at the last sub-rank of each rank from Expert III (`TbSystemLevelLimitInfo`, max 140 at Expert, 300 at Champion/Master/Paragon/Saint/Ethereal). A piece with bless level B adds `floor(stat after "+" and quality) x curve[BlessPropId](B)/10000` to main and secondary stat (C), **only when the item's own rank equals the player's rank** (C `equipInfo.Rank == planesRank`, otherwise 0). Curve 1153-1158 (identical shape): B=1 3,694, 5 6,365, 10 7,946, 35 19,252, 70 51,401, 140 230,995, 249 811,965. Read literally (/10,000) that is +0.37x at B=1 and +23x at B=140, which cannot be right next to rank-to-rank growth of about x2-3, so the unit is **unresolved (A)**. Bless upgrades cost Ore + Rolla by rank and level (`TbEquipUpgradeBlessMatInfo`, e.g. Expert B1 9,280 Ore + 18,560 Rolla, B140 22,180 + 44,360; Champion B1 16,630 + 33,260). Daily-Dungeon sub-groups 32-87 drop items with bless 5..280 (T). **Irrelevant until Expert rank, so not needed for the Elite player.**

## 5. Affix lines (T tables, roll assumed)
Lines per quality (T `TbEquipRankInfo`): White 0, Blue 1-2, Purple 3, Orange / Mythic / Divine 4 (roll factor range 0.7-0.8 White, 0.7-0.9 Blue, 0.8-1.0 Purple, 0.8-1.15 Orange, 0.8-1.25 Mythic and above). Line value = `curve[OtherPropId](item level) x roll factor` (A, factor seen in `GenerateOtherPropFactor`; curve 1101 at Elite level 70: ATK 310, Max HP 1,552; level 40: ATK 147). Candidate line types per item type are in `TbEquipTypeInfo.OtherPropTypes` and `TbEquipAttributeInfo` weights; they are percent stats (crit, crit DMG, block, healing, RES...) that the rating multiplies by the whole base rating (`rating_model.md`).

## 6. How gear feeds fights and Power (Q4)
- **Fights use the stat lines directly** (`damage_simple.md`): damage = (ATK x skill % + flat) x ATK/(ATK+enemy DEF); ATK counts twice. Gear gives flat ATK (Main, Off-Hand when ATK-type), DEF, Max HP, SPD plus secondary lines (Element Mastery, Element RES, crit etc. by slot type, T `TbEquipInfo.SecPropTypes`: Wand = ATK, SPD, Effect Hit, Element Mastery; Sword = ATK, SPD, Kung-fu Mastery; Book Off-Hand = ATK, SPD, Effect Hit/Dodge, Element Mastery...; Helmet/Armor = Max HP, DEF, Element/Physical RES...). A caster (Sorcerer, Mage, Sage) wants: Wand, Book/Ball Off-Hand (ATK+Element Mastery), then Armor/Helmet for survival; Boots SPD speeds turns (A for the weighting; engine can evaluate).
- **Power (combat rating) = sum of stat x Score** (C `CalcCombatRatingByProps`, `TbPropCfgInfo`; full model `rating_model.md`): ATK, DEF 2.5 each, Max HP 0.5, SPD 3.125, then percent and advanced props multiply the base rating. Gear contributes **only flat stats at weight x the above**, plus its percent lines through the base-rating multiplier. User screenshot (U, `rating_equip_relic.md` section 9): gear is 21.3k of 49.7k flat rating (ATK 3,090 / DEF 1,590 / HP 11,500 / SPD 1,230) at Power 85.8K, i.e. about 25% of Power. Gear is also the biggest variable part of the real stat sheet: B045 shows gear 3,170 ATK / 2,140 DEF / 17,800 HP / 1,400 SPD of totals 6,750 / 4,981 / 33,244 / 3,820 (U, 2026-12-16).
- Power vs real stats for gear: Power rewards a stat x weight, so HP (0.5 per point but 5x as many points per curve) and ATK/DEF (2.5) come out about even per slot (an Armor slot's HP rating equals roughly its ATK rating); real fights value ATK twice (formula) and SPD for turn order, so Power over-credits DEF and HP for a damage dealer and under-credits ATK (A, to test with the fight engine).

## 7. How to model it (engine, Rust in `sim_port\rust`) (Q5)
No engine change was made. Data to feed:
1. A gear table `(rank, family A/B, slot, stat)` -> curve id and the curve rows (levels 1..cap) for main and secondary stats; build from `level_props.csv` curves 1001-1016, 1050-1066 (secondary), 1503-1516 (Off-Hand), 1200 (upgrade), 1211-1216 (quality). Everything above is integer maths: `floor(curve(level) * (1+u/1e4) * (1+q/1e4))`, with `u = curve1200[slot "+"]`, `q = [0,1000,2500,4200,6200,8000,9000]`.
2. Per-slot state: `(item level, quality, family, secondary stat choice)` per piece, and `"+"` per **slot**, not per piece.
3. Resonance: thresholds (4 slots at +5k up to level 9, then 5 slots at +50k...) adding cumulative 2% base-stat percents (needs unit check, section 8).
4. Scaling curve "normal gear at region X, enhancement N" = T3/T4 above: choose rank by the region's player level (`TbSystemLevelLimitInfo`), item level in the dungeon drop band, quality Orange, `"+"` N; replaces the current un-modelled gear growth in the tier lists.
5. Upgrade-next ordering: per slot value of +1 = its rating delta (stat x weight) divided by the table cost; at Elite it is +5 at +0, then 1,2 at the +5/+10 steps, and below 0.6% per 1,000 Rolla after +40 (section 2). Compare with a quality or item-level swap and rank change. A Rust unit test: reproduce 1,739 (Orange item level 40, +43, ATK 447 base) and secondary 692.
When added to Rust, the Python and JS copies must match (the user wants Rust only).

## 8. Open questions for the user (what to measure in game)
1. **Where do normal map/field drops get their item level?** (server side). Please note, for 5-10 drops after a level-up, the item level shown and the player level and region.
2. **Do the +10%/+25%/+42% bonuses match Blue/Purple/Orange, and what do Mythic/Divine give?** (Orange confirmed; the other names are table order.) A Blue or Purple piece's stat vs the formula, and any Mythic piece.
3. **Resonance:** Equipment screen > Resonance: current level, and the Base stat percent it shows per step (is 200 = 2%?). Does your Character screen base ATK change when you reach +45 on a fourth slot?
4. **Which curve family are your pieces?** A (Stone Blade, Rockshell Helm, Crystal Stone Armor, Grindstone Greaves) or B (Mech ...); the Armor and Helmet picks carry the 8% difference.
5. **Cost of getting better gear:** how do you obtain Orange B pieces (Daily Dungeon S grade, shards: 100 shards = 1 piece, TbEquipPieceMergeInfo, vs drops)? Needed to compare "new piece" vs "+" per Rolla.
6. **Bless levels:** at Expert, what does a piece with bless level 1 add to the stat (the curve says +0.37x, which looks wrong).
7. Which Off-Hand and secondary stat are you wearing? (Section 6 per-class priorities need this: Book vs Ball for a Sorcerer.)
8. Sets (`TbEquipSuitInfo`): not analysed here. Do you have any 2/4-piece set bonuses showing?

## 9. Daily Dungeon gear drops (added 2026-12-18 after follow-up; T unless marked)
**Correction to section 1:** the Daily Dungeon does not drop ordinary Level -1 pieces, so the "drop level band" (Elite 40-55 / 50-70) is not what you get. Rooms give only Raw Ore (rules 25001-25005: 32, 53, 67, 99, 115 Ore per room by dungeon and difficulty). Gear comes only from the **end-of-run grade reward** (`TbDailyDungeonMapGroupInfo.DifficultyGradeAndRewardRulesDict`, rules `TbRewardRuleInfo` 23021-23035, 23041-23055 ...), a single draw: either **one random Mythic piece** (pool 50706 at Elite, 9 pieces, equal weights) or **N shards** (item 701 Lavaborn Shard; 100 shards merge into a Mythic piece of **your chosen slot**, `TbEquipPieceMergeInfo` 701, AllowSelect = 1).
- **The Mythic piece has a fixed item level**: Lavaborn Mech Saber/Staff/Helmet/Armor/Boots/Shield/Gauntlets/Gear Codex/Mech Core, all Mythic (+62%), **item level 70 (the Elite cap), family B** (curve 1004/1504). Next rank (Expert group 31): Thunderbolt Blade etc., Mythic level 100, pool 50709, shard 702.
- **Odds at Elite (T)**: grade S/A/B/C/D, Normal: item chance 5% / 4.6% / 4.2% / 3.8% / 3.4%, shards 8 / 7 / 6 / 5 / 4. Hard: 7.5% / 6.5% / 5.5% / 4.5% / 3.5%, shards 12 / 11 / 9 / 8 / 7. Expected pieces per run: Normal S 0.05 + 0.95 x 8/100 = 0.126; **Hard S 0.075 + 0.925 x 12/100 = 0.186** (about 5.4 Hard S runs per Mythic piece). With 2 free entries a day that is about one piece every 2.7 days of Hard S runs (A: assumes grade S every run; paid entries 100 then 150 Dawnium, max 4 a day, S014).
- **What a Lavaborn piece is worth (arithmetic from T curves)**: Mythic B item level 70 Main weapon ATK 805 x 1.62 = 1,304 at +0, **x2.74 at +43 = 3,573, against your Orange level-40 weapon at +43 = 1,739 (about 2.05x)**; at +70 it is 4,436. Armor Max HP 4,026 x 1.62 x 2.74 = 17,870 at +43, against 6,727 on your Blue level-41 armor at +40 (U, `rating_equip_relic.md` section 9). Your "+" stays on the slot. So **the gear step that matters at Elite is the Lavaborn (level 70, Mythic) piece for each slot, obtained through Hard S dungeon runs and shards, not "+".**
- **Stat distribution on a Lavaborn piece (T `TbEquipInfo`, `TbEquipTypeInfo`, `TbEquipRankInfo`):**
  - Main stat fixed by slot (ATK for Staff/Saber/Book, DEF for Helmet/Shield, Max HP for Armor/Core, SPD for Boots/Gauntlets).
  - **Secondary stat: one of the item's list with equal weight (100 each).** Staff: ATK, SPD, Effect Hit, Element Mastery (25% each). Saber: ATK, SPD, Kung-fu Mastery. Helmet: Max HP, DEF, Effect Dodge, Element RES, Kung-fu RES. Armor: Max HP, DEF, Element RES, Kung-fu RES. Boots: ATK, SPD, Element Mastery, Kung-fu Mastery. Gear Codex (Book): ATK, SPD, Effect Hit, Effect Dodge, Element Mastery, Element RES, Kung-fu RES at 100 each, Crit rate and Block avoid at 11 each. The secondary is rolled when the piece is created (C: `GenerateEquipSecPropType`); Purify may re-roll lines (A).
  - **Affix lines: 4 on Mythic**, each a uniformly random type of 20 (Max HP, ATK, DEF, SPD, Effect Dodge/Hit, Element Mastery/RES, Kung-fu Mastery/RES, Base HP/ATK/DEF/SPD %, Crit rate, Crit avoid, Crit DMG, Block, Block avoid, Healing; duplicates possible, C `GenerateEquipOtherProps`), value = curve 1101 at item level x a factor 0.8-1.25 (uniform, `TbEquipRankInfo`, A on uniform). At item level 70 (T curve 1101): Max HP 1,552, ATK / DEF / Effect / Mastery / RES 310, SPD 248, **Base HP/ATK/DEF/SPD % 10%**, Crit rate / Crit avoid / Block / Block avoid 4%, Crit DMG 6%, Healing 8%, Dmg add / reduce 2% (curve exists; not in the item's candidate list). So one line ranges from 8% to 12.5% base ATK (a Base ATK% roll on a Staff is worth about 10% of your base ATK) down to 248 SPD.
  - Rare extra lines (weights on 1000): Multiple-stat 2%, Special 1.4%, Passive skill 0.6% (`AttributeTypeWeights`; 960 are normal lines) (T weights, effects not decoded).
- **Expected quality of the affix roll:** affixes are the only random part, so two Lavaborn pieces of one slot differ by their 4 lines and 1 secondary. The tiers of value (A, from the rating weights): Base ATK%/DEF%/HP%/SPD% (about 45 rating per 1%) and Crit DMG (74 per 1%) are the best rolls; flat Mastery/RES/Effect lines are the weakest for a caster; Crit rate 4% x 111 per 1% is mid.

## 10. Later (user note 2026-12-18)
Mining/ore income grows with rank and level. When ranking "what to upgrade next", the Rolla/Ore cost of "+" (section 2) must be compared with income at the player's rank, not as a fixed price; at Elite the cost per level is about 5k Rolla per level near +40, which may be cheap compared with later mining. Not modelled yet. Also still open: stat distribution of the shard-merged piece (same item, same roll at merge, A) and the set bonus lists (`TbEquipSuitInfo`).
