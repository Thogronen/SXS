# Skill combat rating (decoded), and power by part

Script: `python scripts\rating.py` (prints everything below). Labels: **T** table-verified, **C** code-verified (decompiled C#), **A** assumed.

## 1. How it works
Code: `SkillPropChunck.CalcombatRatingSkill`, `CombatRatingCalculateIntent.CalcSkillPartsCombatRating`, `BattleFormulaHandler.GetSkillBaseScore / CalcCombatRatingSkillQuality / CalcCombatRatingSkillLevel / CalcSkillLevelCombatRating / CalcPlayerRefBaseProp`.

- **Base score of a skill** = factor(class tier of the skill) x `TbLevelNumber[102][rank]`. C; T: factor 1 for tiers 0-5, 1.2 / 1.44 / 1.73 for 6-8; rank curve 0, 0.67, 0.73, 0.845, 0.89, 0.935, 1.15 (rank 6), 1.33, 1.715 (10), 2.735 (16).
- **Weight** = 1/8 for the 4 best active and 4 best passive skills (by base score), 0.1/8 for **every other owned skill the class can use**. C; T: `SkillTypes` 4+4.
- **Skill quality** = `SkillRankScore`(1) x sum(base score x weight) x X. X = rating of the four current base stats: (level curve + sub-rank curve) x (1 + class feature rate), weights ATK/DEF 2.5, HP 0.5, SPD 3.125. C+T. No level factor (`SkillScoreLevelFactor` 0).
- **Skill slot level** = sum over skills of `SkillLevelScore`(0.2) x base score x X_slot(L) x weight. L = slot level; the best skill gets the highest slot, spares get the lowest. X_slot(L) is X computed as if the player were level L (current sub-rank), **with the class rates applied twice** (`HandlePropRate` runs in `CalcPlayerRefBaseProp` and again in `CalcSkillLevelCombatRating`; the rate props stay in the dictionary). C.
- Skill passive stat props do not add rating through this chunk; only the two terms above. C.
- **Profession level** is separate: the sum of every unlocked class's level curve. Class features (Mage HP +5%, ATK +14%, DEF +5%, SPD +6%) are the "Profession" category. C+T.
- Base crit damage 50% and base block value 100% are **deducted** from rating (`CombatRatingDeductProps`). C+T.
- **Goddess statues give 0 rating**: every `TbMapRegionInfo.GoddessActivePropAwardDict` entry is an idle-rate prop with score 0. T. The "Statue" line on the rating screen is the map-exploration extra props (`ExtraPropChunck`), not the Goddess statues. C.

## 2. Tables (all 4 active + 4 passive the same rank; no spares) (C+T)
**Skill slot level**, Elite I, level 44, Mage class 20 (X = 17,721). Use `rating.py` for other accounts.
| rank \ slot | 10 | 15 | 20 | 25 | 27 | 30 | 37 | 40 |
|---|---|---|---|---|---|---|---|---|
| 1 | 1223 | 1392 | 1567 | 1763 | 1845 | 1994 | 2234 | 2345 |
| 3 | 1543 | 1756 | 1976 | 2224 | 2327 | 2514 | 2817 | 2958 |
| 6 | 2100 | 2389 | 2690 | 3027 | 3167 | 3422 | 3835 | 4025 |
| 10 | 3132 | 3564 | 4012 | 4515 | 4723 | 5104 | 5719 | 6003 |

Same, Apprentice II, level 27, class 1 (X = 8,179):
| rank \ slot | 10 | 15 | 20 | 25 | 27 | 30 | 37 | 40 |
|---|---|---|---|---|---|---|---|---|
| 1 | 557 | 725 | 900 | 1098 | 1179 | 1327 | 1567 | 1679 |
| 3 | 703 | 915 | 1136 | 1385 | 1487 | 1673 | 1977 | 2118 |
| 6 | 957 | 1245 | 1546 | 1885 | 2023 | 2277 | 2691 | 2883 |

**Skill quality / rank** (does not depend on slot level):
| Rank (quality) | 8 equipped, Lv27 | 8 equipped, Lv44 | one equipped, Lv44 | one spare, Lv44 |
|---|---|---|---|---|
| 1 (Blue) | 5479 | 11873 | 1484 | 148 |
| 3 (Purple) | 6911 | 14974 | 1872 | 187 |
| 6 (Orange) | 9405 | 20379 | 2547 | 255 |
| 8 (Orange +2) | 10878 | 23568 | 2946 | 295 |
| 10 (Gold) | 14026 | 30391 | 3799 | 380 |
| 16 (Red) | 22369 | 48466 | 6058 | 606 |

Planner reading (C arithmetic): **skill rank is worth far more rating than slot level.** At Lv44, rank 1 to 3 on all 8 = +3,100; slot 30 to 37 at rank 3 = +300. Every new skill owned adds rating even unequipped.

## 3. Calibration against the 85.8K screenshot (level 44, Mage 20, Elite I, skills Lv 37)
- Model level + rank + class = 19,390; the panel's Character + Class flat stats rate 19,285 (0.5% apart). This also confirms Elite I = sub-rank 5 and X = 17.7k (the 17.8k solved from gear affixes).
- **Correction to `rating_equip_relic.md` section 9:** it counted the base Crit DMG and the base 100% Block Efficiency, which the game deducts. Advanced stats are about 6.0k, not 17.2k (C). So flat 49,713 + advanced 6,049 = 55,762, leaving **30.0k** before skills, not 18.9k.

| Skill ranks on the 8 (A) | quality + level | explained of 85.8K | left |
|---|---|---|---|
| 1 | 14,107 | 69.9k (81%) | 15.9k |
| 3 | 17,791 | 73.6k (86%) | 12.2k |
| 6 | 24,214 | 80.0k (93%) | 5.8k |
| 8 | 28,003 | 83.8k (98%) | 2.0k |

The real ranks are not known, so the screenshot does not test the skill formula; it only shows the size is consistent. Spare skills add on top (20 spares at rank 3 = about 3.7k).

## 4. Day-1 account (level 27, Apprentice II, 12 Goddess statues)
Assumptions (A): Mage class level 1 (no badges spent) and no other class; five Blackiron (curve 1002) **Blue** pieces, item level 25, +16, one secondary each, no affix lines; 4+4 skills at rank 1, tier 1, slot level 15, no spares; no relics.

| Part | Rating |
|---|---|
| Player level | 6,510 |
| Sub-rank | 1,102 |
| Class level 1 + Mage features | 75 + 570 |
| Gear items + upgrade +16 + resonance | 3,607 + 2,928 + 122 |
| Skill slot level + skill quality | 725 + 5,479 |
| Statues, relics | 0 |
| **Total** | **21,118** |

Against recommended power: VII 23,600 (89%), VIII 27,000 (78%), IX 30,000, X 34,000, XI 37,000 (57%).
Sensitivity: skills rank 2 -> 21,674; rank 3 -> 22,740; class 10 -> 21,744; gear Purple -> 22,008; White -> 20,520; item level 20 -> 19,924; 8 spare rank-1 skills -> 21,739.
**This is a floor:** companions (6.1k of flat stats in the Lv44 screenshot), pets, map-exploration props, gear affix lines and the day-1 cheap extras are left out.

## 5. Unknown
1. The user's actual skill ranks, spare-skill count and the class tier of each skill: one rating-detail screenshot (Skill level, Skill quality lines) would test the formula directly.
2. Pet support/entity skill rating (same X times `TbPetInfo` level curves, not tabled here), pet props, companion talent percents, suits, cabinet, costume, legion, cooking.
3. The 4.1k "crit/block/RES/mastery" part of the advanced estimate may include base flat values that score 0 (`BaseElementMaster` etc.); if so the unexplained remainder is larger.
4. Companion stats available on day 1.
5. Slot level used is `EffectiveLevel` = the slot's level (C); any server-side bonus to it is not visible.
