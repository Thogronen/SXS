# Class Base Stats, Stat Priorities, and Stat Breakpoints

Read-only analysis from `data\sxs.db` (`TbProfessionBaseInfo`, `TbRolePropGroupInfo`, `TbGameSettings.Battle`), `data\level_props.csv`, and `sim_port\rust\src\battle.rs` / `game.rs` (2026-12-21). Every claim is tagged **[T]** (table-verified), **[C]** (code-verified), or **[A]** (assumed/unverified). All classes use in-game names.

---

## 1. How Class Base Stats Are Built (`game.rs` + `level_props.csv`)

1. **Level + Sub-Rank Base (`class_id=1` + `class_id=50`):** **[T/C]**
   - Player level (`class_id=1`) sets `BaseMaxHp / BaseAttack / BaseDefence / BaseSpeed`:
     - Lv 1: `300 / 60 / 60 / 48`
     - Lv 50: `6,634 / 1,326 / 1,326 / 1,061`
     - Lv 100: `25,658 / 5,131 / 5,131 / 4,105`
   - Sub-rank (`class_id=50`) adds flat `Base*` (e.g. Rank 5: `+2,701 / +540 / +540 / +432`; Rank 10: `+13,975 / +2,795 / +2,795 / +2,236`), plus `MoveDist = 4`, `CritPowerPercent = +50%` (`1.5x` base crit), and `BlockValuePercent = +100%` (`2.0x` base block).
2. **Class `FeatureProps` (`TbProfessionBaseInfo`):** **[T/C]**
   - Multiplies `Base*` by `(1 + Base*Rate / 10,000)` and adds class-line secondary stats (`BlockPercent`, `CritRatePercent`, `BlockAvoidPercent`, `CritAvoidPercent`, `CureAddPercent`).
3. **Class Level Curve (`LevelPropId` `3060–3089`):** **[T/C]**
   - Adds identical flat `MaxHp / Attack / Defence / Speed` and `Base*Percent` per class level within each Rank tier (e.g. at class Lv 20: Rank 1 gives `+660 / +132 / +132 / +104` + `+2%`; Rank 2 gives `+1,490 / +298 / +298 / +237` + `+2%`).

### All 30 Classes (Rank 1–8 `FeatureProps`, `TbProfessionBaseInfo`) **[T]**

| Rank | Warrior / Knight Line | Warrior / Duelist Line | Mage / Sorcerer Line | Mage / Sage Line |
|---|---|---|---|---|
| **1** | **Warrior:** +9% HP, +6% ATK, +9% DEF, +6% SPD | *(same)* | **Mage:** +5% HP, +14% ATK, +5% DEF, +6% SPD | *(same)* |
| **2** | **Knight:** +15% HP, +9% ATK, +15% DEF, +11% SPD, **+10% Block** | **Duelist:** +10% HP, +15% ATK, +10% DEF, +15% SPD, **+10% Crit** | **Sorcerer:** +10% HP, +19% ATK, +9% DEF, +12% SPD, **+10% Block Pierce** | **Sage:** +12.5% HP/ATK/DEF/SPD, **+5% Crit RES, +10% Cure** |
| **3** | **Paladin:** +24% HP, +16% ATK, +24% DEF, +18% SPD, **+15% Block** | **Berserker:** +17% HP, +24% ATK, +17% DEF, +24% SPD, **+15% Crit** | **Archmage:** +16.5% HP, +29.5% ATK, +16% DEF, +20% SPD, **+15% Block Pierce** | **Arcanist:** +20.5% HP/ATK/DEF/SPD, **+7.5% Crit RES, +15% Cure** |
| **4** | **Guardian:** +34% HP, +26% ATK, +34% DEF, +28% SPD, **+20% Block** | **Conqueror:** +26.5% HP, +34.5% ATK, +27% DEF, +34% SPD, **+20% Crit** | **Destroyer:** +27% HP, +39% ATK, +26% DEF, +30% SPD, **+20% Block Pierce** | **Dominator:** +30.5% HP/ATK/DEF/SPD, **+10% Crit RES, +20% Cure** |
| **5** | **Templar:** +44% HP, +36% ATK, +49% DEF, +38% SPD, +20% Block | **Ravager:** +37% HP, +44% ATK, +37% DEF, +49% SPD, +20% Crit | **Magister:** +37% HP, +54% ATK, +36% DEF, +40% SPD, +20% Block Pierce | **Prophet:** +45.5% HP, +40.5% ATK/DEF/SPD, +10% Crit RES, +20% Cure |
| **6** | **Justicar:** +56% HP, +48% ATK, +64% DEF, +49% SPD, +20% Block | **Marauder:** +48.5% HP, +55.5% ATK, +49% DEF, +64% SPD, +20% Crit | **Arcanarch:** +48% HP, +68% ATK, +49% DEF, +52% SPD, +20% Block Pierce | **Hierarch:** +60.5% HP, +53% ATK, +52.5% DEF, +51% SPD, +10% Crit RES, +20% Cure |
| **7** | **Vindicator:** +68% HP, +60% ATK, +79% DEF, +60% SPD, +20% Block | **Doomreaver:** +60% HP, +67% ATK, +61% DEF, +79% SPD, +20% Crit | **Thaumaturge:** +59% HP, +82% ATK, +62% DEF, +64% SPD, +20% Block Pierce | **Demiurge:** +75.5% HP, +65.5% ATK, +64.5% DEF, +61.5% SPD, +10% Crit RES, +20% Cure |
| **8** | **Caelifer:** +80% HP, +72% ATK, +94% DEF, +71% SPD, +20% Block | **Infernifer:** +71.5% HP, +78.5% ATK, +73% DEF, +94% SPD, +20% Crit | **Entropist:** +70% HP, +96% ATK, +75% DEF, +76% SPD, +20% Block Pierce | **Omnifex:** +90.5% HP, +78% ATK, +76.5% DEF, +72% SPD, +10% Crit RES, +20% Cure |

---

## 2. What Stats Each Class Line Needs

- **All Classes:** **ATK** (counts twice: skill scaling + `ATK / (ATK + DEF)` armor penetration), **SPD** (turn frequency up to key cast breakpoints), and **Elemental / KungFu Mastery** matching the active skill kit **[T/C]**.
- **Knight Line (Tank / Block):** **DEF + MaxHP** (highest `BaseDefenceRate` up to `+94%`), **Block%** (starts at `+10%..+20%`, stacks toward `100%`), and **Block Value%** (multiplies mitigation above `1.5x` floor) **[T/C]**.
- **Duelist Line (Speed / Crit DPS):** **SPD** (highest `BaseSpeedRate` up to `+94%` to hit extra-cast turn breakpoints), **Crit Rate%** (starts at `+10%..+20%`), **Crit Power%** (raises crit above `1.5x` base), and **ATK** **[T/C]**.
- **Sorcerer Line (Burst / Anti-Block Caster):** **ATK** (highest `BaseAttackRate` up to `+96%`), **Block Pierce (`BlockAvoidPercent`)** (starts at `+10%..+20%`, counters Knight/boss Block), **DMG Boost%**, and **Effect Rate** (for DoT/ailment builds) **[T/C]**.
- **Sage Line (Support / Summon / Hybrid):** **MaxHP** (highest `BaseMaxHpRate` up to `+90.5%` — feeds `SkillCureByHp` & survivability), **Cure Add%** (starts at `+10%..+20%`), **Effect Rate** (for control/hexes), and **ATK** for solo/damage loadouts **[T/C]**.

---

## 3. Stat Breakpoints, Caps, and Rank Scaling

### A. Speed Breakpoints (`interval = 100,000 / sqrt(SPD * SpeedScale)`) **[C/A]**
In a standard `10`-round fight (round length `2,000` **[A]**, fitted to `SPD 3,690 -> 12 turns` -> `20,000` total time), `turns = floor(sqrt(SPD * SpeedScale) / 5)`. `TbFightRankOffsetDamageInfo.SpeedScale` is `1` for Norank..Saint, `10` at Legend, `150` at Angel, and `1500` at Godtouched/Demigod (divide the SPD column below by `SpeedScale` at Legend+). A `1`-turn cooldown skill casts on every 2nd turn starting turn 2 (`floor(turns / 2)` casts):

| Total SPD (up to Saint) | Legend SPD (`SpeedScale=10`) | Turns (10 rounds) | 1-CD Skill Casts |
|---|---|---|---|
| `2,500` | `250` | `10` | `5` |
| `3,025` | `303` | `11` | `5` |
| `3,600` | `360` | `12` | `6` |
| `4,225` | `423` | `13` | `6` |
| `4,900` | `490` | `14` | `7` |
| `5,625` | `563` | `15` | `7` |
| `6,400` | `640` | `16` | `8` |
| `8,100` | `810` | `18` | `9` |
| `10,000` | `1,000` | `20` | `10` |

### B. Hard Caps & Floors (`TbGameSettings.Battle` + `battle.rs`) **[T/C]**
- **Crit Chance:** Base `5%`, clamped `[0%, 100%]`. **Crit Power floor:** `MinCritPowerPercent = 1.3` (`1.3x` minimum crit even against high Crit RES).
- **Block Chance:** Clamped `[0%, 100%]`. **Block Value floor:** `MinBlockValuePercent = 1.5` (`1.5x` minimum mitigation divisor).
- **DMG RES & Effect Dodge Denominators:** Floored at `0.1` (`max(0.1, 1 + DmgReducePercent)` and `max(0.1, 1 + EffectDodge / BaseEffectDodge)`).
- **Control / Status Infliction:** Capped at `100%` (`1.0`); consecutive abnormal debuffs decay by `ContinuousAbnormalDebuffRateDecay = 0.5` (`50%`).
- **Healing (`CureAdd`):** Soft cap starts at **`+500%`** (`CureAddSoftCapThreshold = 50,000`); above `5.0`, result = `5.0 + (x - 5.0) * 2.5 / x` (`CureAddOverflowScale = 25,000`, where `x` is the raw total), asymptotically approaching **`+750%`** (`8.5x` heal).
- **Fixed Damage Reduction:** Floored at `FixedDmgLimitPercent = 9000` (`-90%` max reduction).
- **Armor (`ATK / (ATK + DEF)`):** Smooth diminishing returns (`1:1` = `50%` damage through, `2:1` = `66.7%`, `3:1` = `75%`).
- **Rank Mitigation & Matchup Scales:** `ProSkillDmgReduceScale` (`2,200` Gold / `4,500` Saint / `7,100` Legend), `PlayerSkillDmgReduceScale` (`3,850` Legend), `TbFightRankOffsetDamageInfo.DamageScale` (PvE rank-gap multiplier), and class-matchup scales (`ZhanshiDmgAddScale`, etc.).

### C. Flat-Rating Dilution by Sub-Rank (`TbRolePropGroupInfo` `ID=1`) **[T/C]**
Flat secondary ratings (`CritRatePercentValue`, `BlockPercentValue`, `EffectRate`, `ElementMaster`, etc.) are divided by the sub-rank's `Base*` curve value at your sub-rank level (growing with level, not constant):
- **Level-1 `BaseCrit/Block` denominators:** Norank/Blackiron `30`, Elite (`Bronze`) `381` (`12.7x`), Silver `1,313` (`3.45x` Elite), Gold `5,032`, Saint `14,302`, Legend `59,414`.
Percentage (`*Percent`) stats do **not** dilute with rank, making `%` affixes increasingly valuable as you promote.

---

## 4. Stage-by-Stage Class Targets & When to Drop Stat Skills

Engine-readable data: [stage_stat_targets.json](file:///c:/Github/SXS/sim_port/data/stage_stat_targets.json), [stage_stat_targets.csv](file:///c:/Github/SXS/data/stage_stat_targets.csv) (`decoded_stage_stat_targets`, `40` rows), and [stat_skill_thresholds.csv](file:///c:/Github/SXS/data/stat_skill_thresholds.csv) (`decoded_stat_skill_thresholds`, `61` rows).

| Map | Stage Tier | Duelist Crit Target (Gear Needed) | Knight Block Target (Gear Needed) | Enemy Block (Sorcerer Pierce Target) | 12-Turn / 16-Turn SPD |
|---|---|---|---|---|---|
| `10` | Norank | `95.0%` (`95.0%` as Warrior) | `100.0%` (`100.0%`) | `0.0%` | `3,600` / `6,400` |
| `12` | Bronze | `98.66%` (`83.66%` as Berserker) | `103.66%` (`88.66%` as Paladin) | `7.33%` | `3,600` / `6,400` |
| `14` | Gold | `101.66%` (`81.66%` as Ravager) | `106.66%` (`86.66%` as Templar) | `13.32%` | `3,600` / `6,400` |
| `17` | Saint | `114.56%` (`94.56%` as Marauder) | `115.35%` (`95.35%` as Justicar) | `30.7%` | `3,600` / `6,400` |
| `19` | Legend | `117.57%` (`97.57%` as Doomreaver) | `121.75%` (`101.75%` as Vindicator) | `35.63%` | `360` / `640` |
| `23` | Godtouched | `125.07%` (`105.07%` as Infernifer) | `130.0%` (`110.0%` as Caelifer) | `51.55%` | `2.4` / `4.3` |

### When to Replace Stat-Granting Skills
- **Crit Rate (`Boiling Bloodlust` `10051`, `Insightful Eye` `10500`, `10554`):** Drop once `class_crit_pct + gear_crit_pct >= target_crit_pct` (`95% + enemy_crit_avoid_pct`).
- **Block% (`Luminous Shield` `10024`, `Block Awareness` `10507`):** Drop once `Knight class_block_pct + gear_block_pct >= target_block_pct` (`100% + enemy_block_avoid_pct`).
- **Speed (`Feline Dance` `10510`, `10670`):** Drop whenever removing it keeps your total SPD at or above the next even-turn breakpoint (`spd_12t`, `spd_14t`, `spd_16t`, etc.).
- **Crit Power / Block Value / Effect Rate / Cure (`Crit Mastery` `10588`, `Block Mastery` `10587`, `10559`, `10514`):** Swap out `CureAdd` once Sage healing passes `+500%`; swap out `EffectRate` once above `100% + enemy_effect_dodge_pct`; keep `Attack` (`Warrior's Essence` `10524`) and matching `ElementMaster` / `KongFuMaster` unless replaced by a stronger multiplier.
