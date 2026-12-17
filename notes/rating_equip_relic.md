# Rating price list: gear, gear upgrade, relic level, relic star (Mage, Elite I = Bronze1)

**READ SECTION 9 FIRST: it calibrates everything below against the user's own screenshots (power 85.8K, player level 44, gear +43/+40/+40/+40). Sections 1-8 were written before the screenshots; where they disagree, section 9 wins (it corrects the base-rating X from 10.4k to about 17.8k).**

Labels: V = table, C = code read, I = inference, U = unknown. Formula and weights are in `rating_model.md`. Numbers produced from `data\level_props.csv` curves (queried with a script, never opened whole) and `TbEquipUpgradeMatInfo`, `TbTreasureLevelInfo`, `TbTreasureUpgradeInfo`. "Rating" here is the game's combat rating (the number compared with region bands).

## 0. What the user must supply (U)
The tables cannot tell us: each gear slot's upgrade level, item level and quality, the secondary stat rolled, the relic levels/stars/slots, and how many relic hits are banked (section 3). So prices are given as a curve at a representative piece; plug your own level in.

## 1. Gear (C: `CalcEquipMainProps`, `CalcEquipSecProps`, `CalcCombatRatingEquip`)
Per piece: `stat = curve[MainPropId](itemLevel) x (1 + upgradeCurve1200(upgradeLevel)/10000) x (1 + rankCurve(quality)/10000)`, truncated to integer, for the main stat and the one rolled secondary stat; then rating = stat x Score (Attack/Defence 2.5, MaxHp 0.5, Speed 3.125). Affix lines (`OtherProps`) do not scale with upgrade level (C). Upgrade level is **per slot (5 slots: Weapon, Helmet, Clothes, Boot, SecondWeapon)**, not per item (C: `equipUpgradeLevelDict[EquipPos]`, V: `TbEquipUpgradeMatInfo.EquipPoses`).
- Quality bonus (V, curves 1211-1216 as `MainRankPropId`): 10%, 25%, 42% (Orange, confirmed on id 20019), 62%, 80%, 90%; I that the first two are Blue and Purple, U the names of the top three.
- Tier by limit rank (V, `TbEquipInfo` joined to `TbItemInfo.LimitRank`): Blackiron gear base curve 1002, **Bronze (your tier) curve 1003**, Silver 100 etc. The standard drops have Level -1 (instance level; U whether it equals your player level, 42 is assumed below).
- Upgrade curve 1200 is lumpy (V): +5% per level for levels 1-4, +10% at level 5, +5% for 6-9, +10% at level 10, then +3% per level with +6% on every 5th level (15, 20, 25, 30...). Above 10 each level is worth only 64 rating (130 on a 5th level) for the weapon example.

**Worked example (hand-checked):** Bronze Orange "Gear Codex" (id 20019), Attack main, Speed secondary, item level 42, upgrade 10. Attack base 431 x 1.60 x 1.42 = 979; Speed base about 137 x 1.60 x 1.42 = 311. Rating = 979 x 2.5 + 311 x 3.125 = 2447 + 971 = **3419** (script agrees). Five such slots at upgrade 10 would be about 17k, roughly a fifth of 84k (I; not a verified share).

### Price list, one weapon piece (Attack + Speed), Orange, level 42
Per-piece rating gain and material cost (V cost: `TbEquipUpgradeMatInfo`, items 41300 Raw Ore, 41301 Refined Ore, 1 Rolla). Armour pieces (HP/Defence or Speed/Attack mains) give the same within 1% (V by script).
| Lever | Rating gained | Material cost | Rating per 1,000 Rolla |
|---|---|---|---|
| Upgrade levels 0 -> 5 (one slot) | +639 (128 per level) | 225 Raw, 10 Refined, 450 Rolla | 1,419 |
| Upgrade 5 -> 10 | +644 | 350 Raw, 30 Refined, 700 Rolla | 920 |
| Upgrade 10 -> 15 | +384 (77 per level) | 1,150 Raw, 100 Refined, 2,300 Rolla | 167 |
| Upgrade 15 -> 20 | +384 | 2,400 Raw, 170 Refined, 4,800 Rolla | 80 |
| Upgrade 20 -> 25 | +384 | 3,950 Raw, 300 Refined, 7,900 Rolla | 49 |
| Upgrade 25 -> 30 | +384 | 5,700 Raw, 310 Refined, 11,400 Rolla | 34 |
| Upgrade 30 -> 40 | +771 | 17,200 Raw, 650 Refined, 34,400 Rolla | 22 |
| Single steps (lumpy) | 9->10 +215 (cost 80 Raw/160 Rolla), 10->11 +64, 14->15 +130, 24->25 +128 | `TbEquipUpgradeMatInfo` row of the target level | |
| Item level +1 (same quality, upgrade 10) | +67 | not a purchase: comes with a new drop | n/a |
| Quality step at upgrade 10 (Purple 25% -> Orange 42% -> 62% -> 80%) | 3011 -> 3419 -> 3902 -> 4334 (+408, +483, +432) | drop/merge cost U (`TbEquipPieceMergeInfo` not priced) | n/a |
| Tier step Blackiron (curve 1002, level 40) -> Bronze/Lv70 curve at upgrade 10 | +4,099 for the weapon (2,293 -> 6,392) | gear acquisition cost U | n/a |
Reading: **one upgrade level gains 64 to 215 rating depending on where you are; cheap below level 10 (about 1,000+ rating per 1,000 Rolla), poor above 20.** The biggest gear lever by far is a better tier or quality piece, not upgrade levels (I from the table; acquisition cost U). Equipment bless levels (`BlessMainPropId` 1152/1153 curves) only count when the item's rank equals your plane rank (C: `planesRank == equip.Rank`); not priced (U whether available at Bronze).

## 2. Relic level (C: `CalcTreasureLevelPartProps`, `CalcCombatRatingTreasureLevelPart`)
Relic prop = `curve4033[prop](baseLevel) x starScale4005(star)[prop]` for the relic's level props (Attack, Defence, MaxHp or Speed, V from `TbTreasureInfo.LevelPropTypes`), +20% when the relic is in a slot (V `TbGameSettings.TreasureSlotPropAddRate` 0.2). At Bronze1 the sub-rank bless factor is 0 (V `TbPlayerSubRankInfo.TreasurePropBless`), so no extra scale.
- **All four flat relic types are equally valuable (V arithmetic):** Attack 28,092 x 2.5, MaxHp 140,461 x 0.5, Speed 22,473 x 3.125 at curve level 20 all equal about 70,230 rating. So the price list below holds for any flat relic type.
- **Levels are per slot, not per relic (C):** 4 slots (V `TreasureMaxSlotCount`) per element. A relic in a slot uses its slot's level. A relic not in a slot uses the element's share level = the lowest slot level of that element, but only once all 4 slots are filled (C: `UpdateTreasureSlotsShareLevel` returns early otherwise; otherwise level 1). So raising the lowest slot of an element raises **every unslotted relic of that element** too: multiply the numbers below by the number of that element's relics.
- Shape of curve 4033 (V): about 64 at level 1, 1,856 at 10, 8,102 at 15, 28,092 at 20 (Attack). The relic is a late-game lever; small at low levels.

### Price list, one Attack-type relic in a slot, star 0, hits full (U, section 3)
Cost: `TbTreasureLevelInfo` row of the target level (41400 Chrono Sand to level 4, 41401 Rare Chrono Sand 5-10, 41402 above; plus Rolla).
| Step | Rating gained (slotted / unslotted) | Cost | Rating per 1,000 Rolla |
|---|---|---|---|
| 4 -> 5 | +438 / +365 | 750 Rare Sand, 6,750 Rolla | 65 |
| 5 -> 6 | +435 / +362 | 1,100 Rare, 9,900 Rolla | 44 |
| 7 -> 8 | +1,185 / +988 | 2,200 Rare, 19,800 Rolla | 60 |
| 9 -> 10 | +1,455 / +1,212 | 3,200 Rare, 28,800 Rolla | 51 |
| 10 -> 11 | +2,508 / +2,090 | 900 Special sand (41402), 40,500 Rolla | 62 |
| 13 -> 14 | +5,763 / +4,802 | 1,600 (41402), 72,000 Rolla | 80 |
Reading: per Rolla a relic level returns **40 to 80 rating per 1,000 Rolla** at every level, so it is worse than gear upgrade below upgrade level 20 and better beyond it (by Rolla alone; the sand costs are extra and 41402 Chrono sand sources are not decoded here, U). Per step it gives more rating than a gear upgrade level from relic level 4 on, and multiplies if the other relics of that element are unslotted (I).

## 3. Relic hits (U, important)
Relics whose effect type is Task (C: `TreasureEffectTask`, per-level `LevelHitCount`) scale their effect props by `hitCount / levelMaxHitCount` (C). The needed hit count per level rises (for relic 61001: 6, 18, 20, 22, 25 ... 46). Everything above assumes hits are full; if hits are not banked after a level-up the realised rating gain is smaller (U: how HitCount grows and whether level-up resets it is server-side). Check in game that the relic's displayed stat actually rose by the table amount after a level.

## 4. Relic star (C: `CalcTreasureStarPartProps`; star scale curve 4005)
Star scale on the flat stats (V): star 0 = x1.0, 1 = 1.2, 2 = 1.4, 3 = 1.6, 4 = 1.8, 5 = 2.0, **6 = 4.0**. Elemental star props (Fire/Water/Wind/Light/Dark damage add or reduce, `StarPropTypes`) scale 1.0, 1.1 ... 1.5, 2.0 but are worth little (flat value x 1.0 x 0.2675 for Bronze1 level 42, V `TbScoreLevelGroupInfo` Bronze1 -> LevelNumber 201 at index 42). So **each star 1-5 adds 0.2 x the relic's flat rating, and star 6 adds another 2.0 x**.
| Relic level (slotted, star 0 flat rating) | Per star 1-5 | Star 5 -> 6 |
|---|---|---|
| 5 (1,110) | +222 | +2,220 |
| 8 (3,210) | +642 | +6,420 |
| 10 (5,568) | +1,114 | +11,136 |
| 12 (11,064) | +2,213 | +22,128 |
Cost (V `TbTreasureUpgradeInfo`): copies of the relic's shard item (63xxx): Orange 40, 80, 160, 280, 440, 640 for stars 0->1 ... 5->6 (the star-6 row also shows 880 special and 80 of item 732; I that row is the step to max star, U exactly). Blue/Purple/Gold use the same shape at 20/30/60 base. Shard acquisition is **U** (see `facts.md`: most relic shards have no table source), so rating per cost cannot be priced in currency; per shard: relic level 10 star step = 1,114 / 40-640 shards = 1.7 to 28 rating per shard.
Comparison (I): star 1 on a level-10 relic (+1,114) is about 0.8 of one level step 9->10 (+1,455) on that relic and costs no Rolla, so if shards are plentiful stars are the cheaper lever.

## 5. Relic suits (V, `TbTreasureSuitInfo`, C `CalcTreasureSuitProps`)
Suit of 4 relics: FullCollected CritRate +1.2%, DmgAdd +0.6%, DmgReduce +0.6%, plus other percents on some suits; FullThreeStar +17%, FullMaxStar +33%. Rating = (0.625 x 0.012 + 1.25 x 0.006 x 2) x base rating X = 0.0225 X. With X at least 10.4k (I: level curve alone gives HP 5,203 x 0.5 + 1,040 x 2.5 x 2 + 832 x 3.125 = 10.4k; true reference base props include rank/class so X is larger) a completed suit is **about +235 or more**, small versus relic levels. U exact X.

## 6. Which stats matter for a Mage (rating vs real damage)
Rating price per unit (V weights x C formula):
| Stat | Rating per unit | Per 1% (X = base rating about 10.4k+) |
|---|---|---|
| Attack, Defence (flat) | 2.5 | n/a |
| Speed (flat) | 3.125 | n/a |
| Max HP (flat) | 0.5 | n/a |
| Damage add % / Damage reduce % | 1.25 x X per 100% | **about 130 per 1%** |
| Crit rate %, block %, avoid | 0.625 x X per 100% | about 65 per 1% |
| ATK% / DEF% / HP% / SPD% | 1.0 x that stat's rating | about 26 per 1% (each base stat is about a quarter of X) |
| Element damage add/reduce (flat points) | 1.0 x 0.2675 | 0.27 per point |
| Class "DmgAddScale" (Fashi etc.) | 0.625 x X | about 65 per 1% |
Reading:
1. **For raising the number, percent damage add/reduce is five times a single-stat percent** (V arithmetic). It exists on relic suits (+0.6% to 0.8%) and equipment cabinet; flat stats from gear and relics are the bulk.
2. **For actual Mage damage (C, `Damage` function):** damage = skill basic prop x skill coefficient, times Attack/(Attack+target Defence), times (1 + element add / BaseElementAdd + element master ratio ...) times (1 + DmgAddPercent + ...). Attack is the stat in the Attack/(Attack+Defence) term (C). Element damage add is divided by BaseElementAdd (2,843 at level 42, V `level_props.csv` curve 2): 28 raw points = +1% damage but only 7.6 rating, the cheapest damage per rating point; DmgAddPercent is the opposite (130 rating for +1% damage) (I from the two formulas).
3. **`FashiDmgAddScale` is a bonus against Mage targets (C: selected by `TargetProfession`)**, so it is a PvP stat for the Sorcerer/Sage/Mage opponent, not a boost to your own damage.
4. Which base stat each Mage skill uses as its damage base (`SkillDmgBasicPropType`) is U (not found in the decoded skill table); the Attack in the defence ratio is C.
So for the planner: rating-wise, flat stats of every type are equal per relic level, Speed slightly better per point, HP cheapest per point; damage-wise, Attack and element damage add matter most for a Mage (I).

## 7. Priority summary (by Rolla; materials differ so check availability)
1. Gear upgrade levels 0-10 on every slot: 920-1,420 rating per 1,000 Rolla (best cost efficiency, but small total: about 640 per 5 levels per slot).
2. Better tier/quality gear: +400 to +4,100 per piece, cost U.
3. Relic levels: 40-80 per 1,000 Rolla; the best per-step totals and they multiply across the element's relics if unslotted (I).
4. Relic stars: no Rolla, but shards are U; star 6 is x4.0 of the flat stat (large, V).
5. Gear upgrade 20+ and suit completions: lowest return (34-49 per 1,000 Rolla; suit about +235).

## 8. Check against the 84k
Not possible as a full sum: the upgrade levels, quality and relic levels are U. One partial check: five Bronze Orange slots at upgrade 10 about 17k (I), consistent with a gear share well under the 84k total. The single worked example above (3,419) is recomputed from the formula and agrees with the script. Best next input: the in-game rating breakdown screen (categories Equip, Equip upgrade, Treasure level, Treasure star), which would replace the assumptions above.

## 9. Calibration with the user's screenshots (V from screenshots, I where marked)
Inputs: Power 85.8K, **player level 44** (not 42), Mage class level 20, Elite I. Stats ATK 6.3K, DEF 4.29K, HP 25.6K, SPD 3.34K. Gear: Mech Staff +43 (Orange, item lvl 40), Mech Helmet +40 (Purple, lvl 41), Mech Armor +40 (Blue, lvl 41), Grindstone Greaves +40 (Purple, lvl 43).

**The gear formula is confirmed against the game (V):** Orange Mech Staff, lvl 40, upgrade 43: Attack 447 x 2.74 x 1.42 = 1,739 (game 1.73K) and secondary Attack 178 x 2.74 x 1.42 = 692 (game 692, exact). Helmet: DEF 1,527 / HP 3,055 (game 1.52K / 3.05K). Blue Armor: HP 6,727 (game 6.72K), secondary Elemental RES 536 (exact). So "+N" on the item is the per-slot upgrade level, quality bonuses are 10% Blue / 25% Purple / 42% Orange (Legendary), and the item's own score uses the section 1 weights.
**The item score (crossed-swords number) is also reproduced:** Mech Helmet 6.29K = DEF 1,520 x 2.5 + HP 3,050 x 0.5 + Phys RES 132 x 2.5 + HP 627 x 0.5 + Element Mastery 123 x 2.5 = 6,275. Armor, staff and boots reproduce within 1% once the base rating X is set to about 17.8k (staff 17.9k, boots 17.8k, armor 17.6k; I: solved from the percent affixes Crit RES, Healing Boost, Crit DMG, Block).
So **X (sum of the four base-stat ratings that multiplies percent props) is about 17.8k, not 10.4k.** Corrected prices: +1% Damage add or reduce = 1.25% x X = **about 222 rating**; +1% Crit DMG or Block Efficiency = 0.416% x X = **about 74**; +1% Crit rate or Crit RES or Block rate = **about 111**; +1% ATK% (or DEF%, HP%, SPD%) = about 45; Healing Boost +1% = 0.3125% x X = about 56; a completed relic suit (section 5) = 0.0225 X = about **400**.

### Where the 85.8k comes from (flat part is exact, rest is I)
| Source | ATK / DEF / HP / SPD | Flat rating |
|---|---|---|
| Character (level) | 1,640 / 1,640 / 8,240 / 1,310 | 16,414 |
| Class (Mage lv 20) | 429 / 214 / 1,390 / 182 | 2,871 |
| Companions | 667 / 573 / 3,190 / 437 | 6,061 |
| **Gear** | 3,090 / 1,590 / 11,500 / 1,230 | **21,294** |
| **Relics** | 372 / 241 / 1,000 / 156 | **2,520** (plus about 520 for the elemental Affinity/Aegis lines) |
| Dish, map exploration, visage | small | 495 |
| Total flat | 6.3K / 4.29K / 25.6K / 3.34K (sums match exactly) | **49,713** |
Then (I, using X = 17.8k): Crit DMG 59.2% about 4.4k, Block Efficiency 106.2% about 7.9k (note: 100% of it is base), Healing Boost 14.7% about 0.8k, Crit RES, Block rate, DMG RES about 1.5k, elemental/physical Mastery and RES about 2.6k: about **17.2k** of advanced and resist stats. That leaves about **18.9k** for skills (Technique and Charm all Lv 37), pets, cabinet, statues and others, not decodable here (U).
So gear is about 25% of power, relics only about 3.5%, character level and class about 22%.

### Re-priced levers for YOUR gear
| Lever | Rating gained | Cost | Rating per 1,000 Rolla |
|---|---|---|---|
| Upgrade +1 on a slot, 41 to 44 (weapon) | +42 per level (+90 on level 45, 50, ...) | 2,180 to 2,480 Raw Ore and 4,360 to 4,960 Rolla per level | about 9 |
| Upgrade 41 to 45, one slot | +260 | about 11,900 Raw Ore, 340 Refined, 23,800 Rolla | 11 |
| **Quality step on armor, Blue to Purple to Orange** | +641, then +727 (total +1,368 on that slot) | the new item (U); the slot keeps its +40 upgrade because upgrade is per slot | n/a |
| **Quality step on helmet or boots, Purple to Orange** | about +730 each (helmet 5,345 -> 6,073) | the new item (U) | n/a |
| **Item level +1 (new drop, same quality)** | about +126 on the weapon (item lvl 40 -> 41), about +90 to +125 elsewhere | new drop (U) | n/a |
| Percent affix lines on gear | e.g. staff Crit RES 4.48% + Healing 6.83% about 880 of its 7.67k; a +1% Crit DMG line is worth 74 | reroll cost U | n/a |
| Relic suit complete | about +400 | relic shards U | n/a |
| Relic level +1 (slotted Attack-type) | +435 at levels 5 to 6, +1,455 at 9 to 10 (section 2) | 41401 Rare Chrono Sand + Rolla | 40 to 80 |
Conclusions (I from the above, V inputs): **(1)** Upgrading gear further is now nearly worthless per Rolla (about 10 rating per 1,000), because levels above 40 give only +2% each. **(2)** The best gear lever is replacing the Blue armor and the two Purple pieces with Orange ones at your level (about +2,800 total, the +40 upgrades carry over) and any higher-level drop of the same quality (+90 to +125 per item level). **(3)** Relics are worth 40 to 80 per 1,000 Rolla, 4 to 8 times better than gear upgrades, so for Rolla, spend on relic levels (or stars if shards allow) before gear upgrades. **(4)** Check that Orange Mech Armor/Helmet/Greaves (ids 22523, 22023, 23019) are obtainable (sources U).
