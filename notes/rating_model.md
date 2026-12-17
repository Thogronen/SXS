# Combat rating model (what feeds the number compared with region bands)

Source: `TbPropCfgInfo` (Score, PetScore, ScoreBase, ScoreLevelGroupId, CombatRatingSort), `BattleFormulaHandler.CalcCombatRatingByProps / CalcCombatRatingCommon` (decompiled), `CombatRatingCalculateIntent` (category list). Labels: V = table, C = code read, I = inference, U = unknown. Region bands and the fight penalty are in `progression.md` section 7.

## 1. The formula (C)
Rating is a sum over stat props, grouped by `CombatRatingSort` and computed in this order:
1. **Base, NonBase props (flat stats):** `score * value`.
2. **BaseRate / BasePercent / NonBasePercent props (the "+x%" stats):** `score * value * (rating of the base prop(s) named in ScoreBase)`, so a percent bonus is worth that fraction of that stat's own rating. The base values come from `PureBaseProps` (the character's base stats, I: not the equipment-inflated total).
3. **Advanced props (crit, block, dmg add/reduce, cure, scales):** `score * value * (summed rating of all four base stats)`.
4. Only the 10 elemental damage add/reduce props (group 1) are multiplied again by a level scale (`TbScoreLevelGroupInfo` -> `TbLevelNumber` row 200/201/202... by sub-rank and player level). Everything else is rank-independent.
`value` for a percent prop is the stored number divided by 10,000 (I: `Float` flag; the in-game 500 = 5%, as for the Monthly Pass and equipment cabinet grades).
Pets use `PetScore` instead of `Score` (much lower for flat stats).

## 2. Weights (V, `TbPropCfgInfo`)
| Prop | Rating per unit | Note |
|---|---|---|
| Attack, Defence (flat) | 2.5 | |
| Max HP (flat) | 0.5 | |
| Speed (flat) | 3.125 | |
| Pet versions | ATK/DEF 0.45, HP 0.3, SPD 0.563 | pets are worth about 1/6 of the same flat stat |
| ATK%, DEF%, HP%, SPD% (and Base-versions) | 1.0 x (that stat's rating) | so +1% ATK = +1% of ATK's rating |
| Crit rate, crit avoid, block, block avoid | 0.625 x (all four base ratings) | per unit of the fraction |
| Crit power, crit def, block value, block penetrate | 0.416 | |
| **Damage add %, Damage reduce %** | **1.25** x (all four base ratings) | the best percent stat |
| Cure add / be-cured add | 0.3125 | |
| Crit-rate value, block value (flat points) | 4.1667 | |
| Flat Dmg add / Dmg reduce | 4.167 | |
| Effect rate, effect dodge, element/kungfu master and resist | 2.5 | |
| Elemental damage add / reduce (5 elements) | 1.0, times level scale | |
| Class dmg-add/reduce scales | 0.625 | |
**Stat balance (V arithmetic):** at class level 20 the Mage curve is HP 660, ATK 132, DEF 132, SPD 104 (`level_props.csv`); times the weights that is 330 / 330 / 330 / 325. The designers weighted the four stats so each is about a quarter of base rating. So:
- +1% to a single base stat is worth about +0.25% of base rating;
- +1% damage add (or reduce) is worth +1.25% of base rating, **five times** a single-stat percent and about the same as +5% to all four stats;
- crit rate or block +1% is worth +0.625%.
This is why the equipment cabinet grades (SS +2% damage add or reduce, SSS +2%) and treasure suits that give DmgAdd/DmgReduce percent are rating-rich (I: shares depend on your actual stat mix, check with the in-game breakdown).

## 3. Categories shown on the character rating screen (C: `SortPowerCategory`)
This screen (Character > combat rating detail) gives the number per category; it is the quickest way to see where the 84k comes from.
| Screen group | Categories | What feeds it |
|---|---|---|
| Role | Player level, Sub-rank, Profession | base stats from level, rank and class levels (class curves `TbLevelPropDefaultValue`, `level_props.csv`) |
| Equipment | Equip, Equip upgrade, Gem, Resonance | item stats by level and quality, upgrade levels (Raw Ore + Rolla), gems, resonance sets (`TbEquipResonanceInfo`: for example 4 pieces at level 5 give Base HP +2%) |
| Skills | Skill level, Skill quality, Profession level | slot levels (Battle Essence), skill rank, class level (badges) |
| Relics | Treasure level, Treasure star, Treasure suit | `TbTreasureInfo` effect props (mostly flat Attack/Defence/HP/Speed, some percent, DmgAdd/Reduce), `LevelPropId` 4033, star scale 4005, suits `TbTreasureSuitInfo` (FullCollected, FullThreeStar, FullMaxStar) |
| Companions (role_npc) | NPC friendship level, NPC talent tree | friendship levels are capped by sub-rank (`TbNpcFriendshipLevelInfo.SubRankLimit`); talent nodes give base percent props (for example BaseDefencePercent, `TbNpcTalentTreeMapPropInfo`) |
| Pets | Pet prop add, Pet support skill, Pet entity | ability graph nodes (`TbPetAbilityInfo/PropInfo`, 10 pages), level, upgrade bless |
| Legion | guild buffs | `TbLegionPropInfo` |
| Appearance | costume props | `TbAppearancePropInfo` |
| Season | Astrological contract, Equip cabinet | cabinet grades (C/B/A/S/SS/SSS) from the equipment score table (`progression.md`) |
| Other | Statue, Cooking | goddess statues, food |

## 4. What this means for the 84k gap (I)
- Flat stats are cheap rating (one point of ATK/DEF = 2.5, SPD 3.1) and percent bonuses scale with the base rating, so large +% bonuses matter more as the base grows.
- The two best percent stats per unit are damage add and damage reduce (about 5x a single-stat %). Look for them on equipment lines, treasure suits (35 treasures give DmgReduce%, 33 DmgAdd%) and cabinet grades.
- Pets give little rating per flat stat (PetScore about a sixth of Score) but the support skill and entity skill parts are separate categories and are not covered by this table (U: skill and entity rating formulas are in `CalcSkillPartsCombatRating`, not decoded).
- Companion friendship is rank-capped, so it is a free rating source only up to the current rank's limit.

## 5. Still undecoded (next layer)
1. (DONE, see `rating_equip_relic.md`) Equipment item base stats per level and quality, plus upgrade scaling (`TbEquipInfo`, `TbEquipUpgradeMatInfo`, `LevelPropId` curves) so we can price one gear level in rating.
2. (DONE, see `rating_equip_relic.md`) Treasure `LevelPropId` 4033 curves and star scale 4005 values, to price a relic level and star.
3. Pet ability node values (`TbPetAbilityPropInfo`, 29,250 rows) and `PropScaleFactorId`.
4. Skill rating (`CalcSkillPartsCombatRating`) and the Profession-level share.
5. NPC friendship level props (the stats per friendship level are in the NPC prop groups, not yet found).
6. Your actual breakdown. **Read the Character > combat rating detail screen and send the number per category**; that single screenshot replaces most of items 1 to 5 for the planner (it tells us which blocks are small and cheap to raise).
