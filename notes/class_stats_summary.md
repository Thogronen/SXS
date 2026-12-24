# Class stats, breakpoints and stat priority: verified summary (2026-12-21)

Checks Gemini's `notes\class_stats_breakpoints.md`, `data\class_stats.csv`, `data\stat_breakpoints.csv` (db: `decoded_class_stats` 30 rows, `decoded_stat_breakpoints` 143 rows). Serves user requests 1 and 7 (`requests_2026-12-20.md`). Helper (re-runnable): `scripts\verify_class_stats_2026-12-21.py`.
Labels: **V** verified by me against source tables / decompiled code today; **M** user-measured (facts.md); **A** assumed / not checkable from tables; **X** mismatch with Gemini's note.
No engine or sim_port runs were done (Gemini is editing sim_port); the sim_port `battle.rs` was only read.

## 1. Verdict on Gemini's work
| Claim | Status | Evidence |
|---|---|---|
| 30 classes, base HP/ATK/DEF/SPD % and extras (Block, Crit rate, Block Pierce, Crit RES, Healing) | **V, 0 mismatches** | Script compared every CSV row with `TbProfessionBaseInfo.FeatureProps` (rate/100), rank, `LevelPropId`, badge id: 30/30 match. Spot reads: Warrior 900/600/900/600; Knight 1500/900/1500/1100 + Block 1000; Sorcerer 1000/1900/900/1200 + BlockAvoid 1000; Sage 1250 all + CritAvoid 500 + Cure 1000; Magister (LegendHuimiezhe) 3700/5400/3600/4000 + BlockAvoid 2000. Also agrees with `class_choice.md` / `mage_sorcerer_vs_sage.md`. |
| In-game names | **V** | Spot-checked 19 names against `data\game_names.csv` (Doushi=Duelist, Zhangkongzhe=Dominator, LegendHuimiezhe=Magister, ...). |
| Player level base (class 1: Lv1 300/60/60/48, Lv50 6634/1326/1326/1061, Lv100 25658/5131/5131/4105) | **V** | `level_props.csv`. |
| Sub-rank battle prop (class 50): +MoveDist 4, CritPower +50%, BlockValue +100%; Rank5 +2701/540/540/432, Rank10 +13975/2795/2795/2236 | **V** | `level_props.csv` class 50 (45 levels; CritPower is 5000 and BlockValue 10000 at every level). `PlayerSubRankBattlePropId=50`, `PlayerLevelBattlePropId=1`. Gemini calls the index "Rank"; it is the sub-rank step index 1-45, not class rank. |
| Class level curve 3060-3089, e.g. class Lv20 Warrior-curve 660/132/132/104 +2%, Knight-curve 1490/298/298/237 +2% | **V** | `level_props.csv` 3060 and 3062 (curve runs to level 1000). |
| Caps/floors: MinCritPower 1.3, MinBlockValue 1.5, FixedDmgLimit 9000, ContinuousAbnormalDebuffRateDecay 0.5, CureAddSoftCapThreshold 50000, CureAddOverflowScale 25000 | **V** | `TbGameSettings.Battle`; use in `battle.rs` lines 327-362 (crit chance clamp [0,1], block chance clamp [0,1], `max(1.3, 1+CritPower-defender CritAvoid)`, `max(1.5, 1+BlockValue-attacker BlockAvoid)`). Matches facts R002. |
| Healing soft cap formula "overflow scaled by 2.5/(2.5+excess)", asymptote +750% | **X (formula wrong, asymptote right)** | `BattleFormulaHandler.ApplyCureAddSoftCap`: above 5.0, result = 5.0 + (x-5.0) * 2.5 / x, where x is the raw total (not 2.5+excess). Limit as x grows is 5.0+2.5 = 7.5 (+750%), so the asymptote holds. Example x=6: real 5.42, Gemini's formula 5.71. |
| Speed interval = 100000/sqrt(SPD); turns in 10 rounds = floor(sqrt(SPD)/5); 1-CD skill casts = floor(turns/2) | **Interval V (code); round length 2000 A; cast rule V by user measurement** | `BattleFormulaHandler.SpeedToTime`. Round length 2000 is NOT in client code (facts B031 marks it assumed); one user measurement fits it: SPD 3690 -> 12 turns (B030, M). Cast rule is B008/B021 (M: first cast in round 2, then every other). Gemini's note tags this [C]; it should be [A] for the round length. |
| 14 speed rows in `stat_breakpoints.csv` (8-21 turns) | **V arithmetic** | Script: floor(sqrt(SPD)/5) gives the stated turn count and the value is the first SPD that does so; casts = turns//2 for all 14. |
| **Speed breakpoints are the same for every rank** | **X (omission, important)** | Turn time is `100000/sqrt(max(1,SPD) * SpeedScale)` and `TbFightRankOffsetDamageInfo.SpeedScale` is 1 for Norank..Saint, **10 for Legend, 150 for Angel, 1500 for Godtouched/Demigod**. Gemini's SPD thresholds are valid only up to Saint (which includes the user's rank). At Legend the same turn counts need SPD/10 (12 turns at SPD 360, 20 turns at SPD 1,000). Opponents are scaled the same way, so compare turns, not raw SPD, across ranks. |
| Sub-rank flat-rating dilution: Blackiron 30/26/36, Elite 381/339/469 (12.7x), Silver 1313/1167/1616 (3.45x) | **V at level 1, X as a general statement** | 88 of 120 `rank_denominator` rows re-derived from `level_props.csv` level 1, 0 mismatches (the other 32 are the Godtouched+ group, class 9, not re-derived). But the divisor is a **curve over sub-rank level, not a constant**: crit denominator class 3 (Bronze) rises 381 -> 3255 by level 70; Silver 1313 -> 182,167 by level 170; Gold 5032 -> 1.26M; Saint 14302 -> 13.2M. The 12.7x / 3.45x ratios are level-1-to-level-1 only. Also stops at Silver: Gold 5032, Saint 14302, Legend 59414 (level 1) are missing from the note text (they are in the CSV). |
| "% stats do not dilute with rank" | **V (code)** | `battle.rs`: CritRatePercent is added directly; only `*PercentValue` ratings are divided by `Base*PercentValue`. |
| ATK counts twice | **V (code)** | `n = (atk*frac+fixed) * atk/(atk+def)`. |
| Block Pierce / Crit RES effects | **V, but incompletely described** | Block Pierce (BlockAvoidPercent) lowers the defender's block chance AND the block mitigation (`bm = max(1.5, 1+BlockValue - BlockAvoid)`). Crit RES (CritAvoidPercent) lowers crit chance AND crit power. Both are double-acting. |
| Per-class "needs" (Sorcerer: DMG Boost%, Effect Rate; Sage: MaxHP via SkillCureByHp, Cure Add; Duelist: Crit Power) | **Partly V** | `SkillCureByHp` exists and scales with MaxHp (`Cure()`); crit/block mechanics are V. Which stat each class's *skills* use (Effect Rate, DMG Boost, ElementMaster vs KongFuMaster) is **unverified** here: needs the skill/entity tables, not done. |

### Omissions in Gemini's note (not wrong, but the hub needs them)
- **Rank-intrinsic mitigation:** Gold-rank class group (class_id 5..7 curves) carries `ProSkillDmgReduceScale` 2200 (Gold) / 4500 (Saint) / 7100 (Legend) and `PlayerSkillDmgReduceScale` 3850 (Legend) at level 1; not mentioned by Gemini. (V values, effect scale assumed 10000 = 100%: A.)
- **Class matchup stats exist:** `ZhanshiDmgAddScale`, `HuweiDmgAddScale`, `DoushiDmgAddScale`, `ShushiDmgAddScale`, `XianzheDmgAddScale` and the matching `...DmgReduceScale` (in-game: "DMG Boost against Knights", "RES to Sorcerer DMG", ...). PvP-relevant; no source of them was traced.
- **Rank damage scale:** `TbFightRankOffsetDamageInfo.DamageScale` (Blackiron-Silver 7000, Gold 150000, Saint 950000, Legend 3000000, Angel 7000000, Godtouched 9M+) multiplies damage by rank gap in PvE (`battle.rs` `rank_scale`); a rank gap outweighs any class-stat choice.
- Gemini's "Rank 1-8 table" columns are fine, but only the class line chain matters: each rank 3+ class replaces (does not add to) the previous class's percentages (V, `mage_sorcerer_vs_sage.md` point 3: only the current class's feature bonus applies; flat class-level stats from every unlocked class do add).

## 2. Per-class table (all 30; values from `TbProfessionBaseInfo.FeatureProps`, V)
Percentages multiply the Base stat (level + sub-rank base), they are not final stats. Examples of final base: player Lv100 + sub-rank step 10: HP 25658+13975, ATK 5131+2795, DEF 5131+2795, SPD 4105+2236, before class multiplier and class-level flat/percent.
| Rank | Class | Line | HP% | ATK% | DEF% | SPD% | Extra (table) |
|---|---|---|---|---|---|---|---|
| 1 | Warrior | - | 9 | 6 | 9 | 6 | - |
| 1 | Mage | - | 5 | 14 | 5 | 6 | - |
| 2 | Knight | Knight | 15 | 9 | 15 | 11 | +10% Block |
| 2 | Duelist | Duelist | 10 | 15 | 10 | 15 | +10% Crit rate |
| 2 | Sorcerer | Sorcerer | 10 | 19 | 9 | 12 | +10% Block Pierce |
| 2 | Sage | Sage | 12.5 | 12.5 | 12.5 | 12.5 | +5% Crit RES, +10% Healing |
| 3 | Paladin | Knight | 24 | 16 | 24 | 18 | +15% Block |
| 3 | Berserker | Duelist | 17 | 24 | 17 | 24 | +15% Crit rate |
| 3 | Archmage | Sorcerer | 16.5 | 29.5 | 16 | 20 | +15% Block Pierce |
| 3 | Arcanist | Sage | 20.5 | 20.5 | 20.5 | 20.5 | +7.5% Crit RES, +15% Healing |
| 4 | Guardian | Knight | 34 | 26 | 34 | 28 | +20% Block |
| 4 | Conqueror | Duelist | 26.5 | 34.5 | 27 | 34 | +20% Crit rate |
| 4 | Destroyer | Sorcerer | 27 | 39 | 26 | 30 | +20% Block Pierce |
| 4 | Dominator | Sage | 30.5 | 30.5 | 30.5 | 30.5 | +10% Crit RES, +20% Healing |
| 5 | Templar | Knight | 44 | 36 | 49 | 38 | +20% Block |
| 5 | Ravager | Duelist | 37 | 44 | 37 | 49 | +20% Crit rate |
| 5 | Magister | Sorcerer | 37 | 54 | 36 | 40 | +20% Block Pierce |
| 5 | Prophet | Sage | 45.5 | 40.5 | 40.5 | 40.5 | +10% Crit RES, +20% Healing |
| 6 | Justicar | Knight | 56 | 48 | 64 | 49 | +20% Block |
| 6 | Marauder | Duelist | 48.5 | 55.5 | 49 | 64 | +20% Crit rate |
| 6 | Arcanarch | Sorcerer | 48 | 68 | 49 | 52 | +20% Block Pierce |
| 6 | Hierarch | Sage | 60.5 | 53 | 52.5 | 51 | +10% Crit RES, +20% Healing |
| 7 | Vindicator | Knight | 68 | 60 | 79 | 60 | +20% Block |
| 7 | Doomreaver | Duelist | 60 | 67 | 61 | 79 | +20% Crit rate |
| 7 | Thaumaturge | Sorcerer | 59 | 82 | 62 | 64 | +20% Block Pierce |
| 7 | Demiurge | Sage | 75.5 | 65.5 | 64.5 | 61.5 | +10% Crit RES, +20% Healing |
| 8 | Caelifer | Knight | 80 | 72 | 94 | 71 | +20% Block |
| 8 | Infernifer | Duelist | 71.5 | 78.5 | 73 | 94 | +20% Crit rate |
| 8 | Entropist | Sorcerer | 70 | 96 | 75 | 76 | +20% Block Pierce |
| 8 | Omnifex | Sage | 90.5 | 78 | 76.5 | 72 | +10% Crit RES, +20% Healing |

Class line = who it is promoted from. Warrior line splits into Knight (tank, Block) and Duelist (speed, Crit); Mage line into Sorcerer (ATK, Block Pierce) and Sage (balanced, Crit RES, Healing). Rank 1 has no extra stat.

### Which stats a class can or cannot use (reasoned)
- **Cannot gain from the class bonus (V):** Knight-line has no Crit rate or Block Pierce from class; Duelist-line has no Block, Block Pierce, Crit RES or Healing; Sorcerer-line no Block/Crit/Healing; Sage-line no Block/Crit rate/Block Pierce. These can still come from gear and relics, so "cannot use" means only "the class gives none".
- **Hard-useless stats (V, code):** Block % is capped at 100% and Crit chance at 100%; stacking beyond is wasted. Fixed damage reduction beyond 90% and DMG-RES denominators below 0.1 are floored. Healing above +500% is heavily diminished.
- **Unverified (A):** whether any class skill ignores ATK (e.g. summon/heal-only Sage kits); needs skill tables.

## 3. Breakpoints that matter (value where each triggers)
1. **Speed (turns in 10 rounds, A round length 2000, M one point at 3690):** turns = floor(sqrt(SPD x SpeedScale)/5). Saint and below: 12 turns at 3,600, 13 at 4,225, 14 at 4,900, 15 at 5,625, 16 at 6,400, 18 at 8,100, 20 at 10,000. A 1-cooldown skill adds one cast only on every second turn step, so **even-numbered turn counts (12, 14, 16, 18, 20: SPD 3,600 / 4,900 / 6,400 / 8,100 / 10,000) are the real breakpoints**; odd counts (13, 15...) give extra turns but no extra 1-CD casts. Legend: divide those SPD values by 10.
2. **Crit:** chance = 5% + class/gear Crit% + Crit rating/denominator - target Crit RES; clamp [0,100%]. Power multiplier floor 1.3 (base 1 + 0.5 from sub-rank + gear Crit Power). Duelist line starts +10/15/20% Crit rate (rank 2/3/4+), so 100% needs about 80% more from gear at rank 4+.
3. **Block:** chance = Block% (+ rating/denominator) - attacker Block Pierce; clamp [0,100%]. Mitigation divisor = max(1.5, 2.0 + gear Block Value - attacker Block Pierce) with the sub-rank's +100%: base 2.0x, floor 1.5x reached once attacker's Block Pierce exceeds 50% (relative to the defender's Block Value). Knight line starts +10/15/20% Block.
4. **Sorcerer Block Pierce** +10/15/20% is worth double: it cuts block chance and block value together.
5. **Rating dilution (V at level 1; A that it applies the same way for the user's level):** a flat rating point is worth 1/Base where Base is the sub-rank curve value at the player's sub-rank level (30 -> 381 -> 1313 -> 5032 -> 14302 -> 59414 at level 1 of each group, then growing). Same rating item loses value on promotion; % affixes do not.
6. **Healing soft cap:** raw healing add above +500% yields 5.0 + (x-5)*2.5/x, max +750%.
7. **Fixed damage reduction cap** -90%.

## 4. Stat priority per class line (table-derived reasoning, NOT simulation)
Reasoning only from multipliers, formulas and class bonuses above. No fights were simulated; do not treat as a ranking of builds.
- **Knight line (Warrior > Knight > Paladin > Guardian > Templar > Justicar > Vindicator > Caelifer):** highest DEF and HP bonus of any line (DEF up to +94%). Priority: DEF and MaxHP first, then Block% until near 100% against the enemy's Block Pierce, then Block Value; ATK still counts twice for its own damage. SPD low value unless it crosses an even-turn breakpoint.
- **Duelist line (... Berserker, Conqueror, Ravager, Marauder, Doomreaver, Infernifer):** SPD +94% at rank 8 and Crit +20%. Priority: SPD to the next even-turn breakpoint, Crit rate to 100% (then Crit Power), ATK. Skip Block.
- **Sorcerer line (... Archmage, Destroyer, Magister, Arcanarch, Thaumaturge, Entropist):** highest ATK bonus (+96% at rank 8). Priority: ATK, then SPD to even-turn breakpoint, Block Pierce (double effect vs blocking targets; low value vs monsters that do not block: A), elemental mastery for the element used (A).
- **Sage line (... Arcanist, Dominator, Prophet, Hierarch, Demiurge, Omnifex):** highest HP, balanced others, Crit RES and Healing. Priority depends on kit (summons, damage-over-time or healing): HP and Healing for heals, ATK for summons/damage (A, skill-dependent); Crit RES helps survive crits.
- **All lines:** SPD matters only in steps; ATK is the only stat that counts twice; % affixes beat flat ratings as sub-rank rises (V).
- Compare at equal Base: the class percentage differences between rank-8 lines are 70-96% on one stat; the rank gap damage scale (section 1) is far larger than any of them.

## 5. Needs engine runs (not done)
1. Confirm round length 2000 and the speed breakpoints for the user's real rank and for Legend (SpeedScale 10) with a measured fight (M at another SPD).
2. Simulate each class line at the same gear tier to rank stat priority (ATK vs SPD vs Crit vs Block Pierce) per region; compare to section 4.
3. Which stat each class skill actually scales on and which element/KungFu mastery each class's kit uses (skill/entity tables; sim data).
4. Effect of `ProSkillDmgReduceScale`/`PlayerSkillDmgReduceScale` and class matchup scales on PvE/PvP.
5. Healing soft cap with the real engine (Gemini's formula was wrong).
6. Dilution at the user's actual sub-rank level for rating items (curve, not constant).
7. Verify the 32 Godtouched+ denominator rows and the DamageScale effect for ranks above Legend (not needed for the current player).

## 6. Fields the hub page needs
- Per class: `class_name`, `rank`, `line` (Knight/Duelist/Sorcerer/Sage), `pre_class`, `base_hp_pct`, `base_atk_pct`, `base_def_pct`, `base_spd_pct`, `block_pct`, `crit_pct`, `block_pierce_pct`, `crit_res_pct`, `cure_add_pct` (all already in `class_stats.csv`), plus `level_prop_id`.
- Base layers: player level curve (class 1), sub-rank curve (class 50), class-level curve (`level_prop_id`), so the hub can show final base stats at a chosen level / sub-rank step / class level.
- Rank constants: `SpeedScale`, `DamageScale` (TbFightRankOffsetDamageInfo), rating denominators per sub-rank group AND level (not just level 1), `ProSkillDmgReduceScale`.
- Caps/floors: MinCritPower 1.3, MinBlockValue 1.5, crit/block clamp [0,1], FixedDmgLimit 0.9, CureAdd soft cap (correct formula), debuff decay.
- Speed table: with a rank selector (SpeedScale), turns for a chosen SPD, with an "assumed round length" flag.
- Priority panel marked "table reasoning, not simulation", filled from the engine runs in section 5 once done.
