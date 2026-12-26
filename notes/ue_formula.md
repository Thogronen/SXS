# Unified engine prep A2: the game's formulas against the grid engine (2026-12-25)

Source: `decompiled\src_Console\Common\BattleFormulaHandler.cs` and `PVPSkillPropsScaleOnBattleProcessor.cs`, against `sim_port\rules\engine_rules.mjs` and `sim_port\rust\src\rules_engine.rs` as in the working tree today. Read from code and tables. Nothing was run against the game; no engine code changed.

Scope: the grid engine's own player, summon and monster hits. Arena-behaviour monsters (`royale.rs`, `rules_engine\guest.rs`) were not compared. The Rust twin was spot-checked at the terms of errors 1-7 and has all of them; it was not read line by line.

## Errors (a term the engine has, computed differently)

| # | Game | Engine (mjs / rs) | Effect |
|---|---|---|---|
| 1 | `StatusDmgAddPer` (attacker) and `StatusDmgVulnerablePer` (target) are **one sum**: `x (1 + add + vuln)` | multiplied: `(1 + add) x (1 + vuln)` (`hit`, `kitHit`, `unitHit`) | too high whenever both exist: +0.45 and +0.25 gives 1.81 instead of 1.70 |
| 2 | Hellblood Frenzy's second stage (status 24068) is a **vulnerability** of 100%: incoming damage x2 | row turns it into a damage reduction of -1; `1 + red` is floored at 0.1 | incoming damage **x10** in turns 4-6 |
| 3 | A monster's own `StatusDmgAddPer` raises its hits; the player's vulnerability raises what the player takes | `monHit` uses neither `g.dmgMult` nor `me.vuln` | monster self-buffs (Chaos Power, Asura's Grasp, Underground Boon, Loong form) do nothing |
| 4 | Lifesteal = `(damage x share + flat) x (1 + CureAdd)` (`SuckHp`, `SuckHpByOnceHit`) | no `CureAdd` factor | lifesteal heals about 23% low for the current character (CureAddPercent 0.234) |
| 5 | "More damage per share of HP lost" (`SkillTargetReduceHpPer`) is its **own factor**, on top of the status sum | added into the status sum | too low when other bonuses are up (6 rows use it) |
| 6 | `PlayerSkillDmgReduceScale` divides the Attack part and the flat-bonus part, **not** the skill's fixed damage (it is added afterwards) | divides everything | slightly low against monsters that have it (10 of 32 stage monster kinds) |
| 7 | Block damage divisor subtracts `BlockAvoidPercent + BlockAvoidPercentValue / base`; crit multiplier likewise for `CritAvoidPercentValue` | only the percent; the `Value` part is left out of the multiplier (it is used for the chance) | 2 Charm statuses give `BlockAvoidPercentValue`; no unit carries `CritAvoidPercentValue` today |
| 8 | Level gap beyond the table (>20): 10% (`MaxLevelOffsetDamageScale`) | the table's largest value, 16% | only for gaps over 20 |
| 9 | Turn interval `100000 / sqrt(Speed x SpeedScale of the unit's rank)` | no `SpeedScale` | none up to Gold/Saint (scale 1); from Legend (10) up it changes turn order between units of different rank |

## PvP

The engine's arena mode is a flat x0.2 damage, x0.3334 chances and a turn-12 fade. The game also does this:

| Term | Game | Engine |
|---|---|---|
| Per-skill PvP scale | when the stage is PvP, **every skill prop except CD** is multiplied by `TbEntityProp.PvpPropScale`. 43 entities the grid rules read have a value below 100% (mostly 50%, some 56%, 45%, 33%) | **nowhere** |
| Level and rank offsets | skipped in PvP | still applied in arena mode |
| Power suppression | always applies in PvP | only if the caller passes `suppressionMult` |
| Whole-damage scale, skills with `AffectedBySkillRank` (1,676 entities) | product of: catch-up for skill ranks above the server-day average; a cap so the softest combatant's share of HP per hit does not exceed `MinSurvivalRatio` (10%); a balance value by level and rank (`TbBalanceValuInfo`) | **nowhere** |
| Same-profession and stage-type scales | table values are all 1.0 or empty | nothing needed |

The last-but-one row is new: it is not in the scout report. The processor is in the client code but its call sites are not in the decompiled folder, so **when it applies is inferred**. PvP stage types (settings): PlayerDuel, the 2v2 and 4v4 types, Arena, LegionFight, FreeBattle, LegionPlunder.

So arena skill tiers from the grid engine overrate the skills behind those 43 entities against unscaled ones.

## Term by term

`ok` = same result. Numbers refer to the errors above.

### `Damage`

| Term | Status |
|---|---|
| Blinding, dodge, immunity on a hit | player dodge and monster Blind: modelled. **Monster `DodgePercent` against the player: missing** (Charming Glance, 40%). Attacker `BlindingPercent` stat: missing (no unit has it) |
| Ignore-DEF: `DEF - (DEF x StatusIgnoreDefence + Fixed)` | ok for the one status the rules use (25081); not a general stat term |
| Basis x factor + fixed, x `ATK / (ATK + DEF)`; DEF- or shield-based skills keep ATK in the ratio | ok |
| `PlayerSkillDmgReduceScale` (floor 1) | 6 |
| `PetSkillDmgReduceScale` | missing |
| Flat points `DmgAdd - DmgReduce`, crit and block points, x factor, floor -90% of base | ok |
| Flat points `FixedStatusDmgAdd`, `FixedDmgVulnerable`, `FixedstatusDmgVulnerable`, `FixedStatusDmgReduce` | missing as terms (no table source used by the rules except one row folded into `DmgAdd`) |
| `ProSkillDmgReduceScale` | ok |
| Element add / reduce / mastery / resistance, physical = average of five and KongFu | ok |
| `DmgAddPercent`, `PlayerDmgAddScale` or `MonsterDmgAddScale`, `DmgReducePercent`, `PlayerDmgReduceScale` or `MonsterDmgReduceScale`, floor 0.1 | ok |
| `DmgVulnerable`; class-against-class add and reduce scales; `MonsterSpecialProp` (boss marks, relics) | missing (timeline engine has the boss marks) |
| `FinalDamageScale` | missing (no entity has it) |
| Crit multiplier, floor `MinCritPowerPercent` 1.3 | 7 |
| Block divisor, floor `MinBlockValuePercent` 1.5; block excludes crit | 7; exclusion ok |
| Level offset (not PvP) | ok up to 20 levels, 8 beyond |
| Power suppression, both directions | player's side only, via `suppressionMult`; monsters' hits never get it |
| Cooking: final damage add and reduce, general and per element | only Cold's water reduction |
| `FinalCharacterDamageScale`, `FinalSummonDamageScale`, `FinalPetEntityDamageScale` | missing (no entity the rules read has them) |
| `SkillTargetReduceHpPer` | 5 |
| `SkillDmgAddPerByTargetHp`, `DistanceAddDmg`, `DistanceAddDmgPercent` | missing (no entity has them) |
| `SkillDmgAddPerByLargeTarget` | missing (6 entities have it, none read by the rules) |
| Status sum `StatusDmgAddPer + StatusDmgVulnerablePer` | 1, 2, 3 |
| `/ max(0.1, 1 + StatusDmgReducePer)` | ok for the player as target; monsters as targets have no such status in the rules |
| Rank offset (not PvP) | ok |
| Demon Battlefield second rank offset | missing (stage type not modelled) |
| Element matchup `x (1 - confrontation)` | ok in form, values not checked here |
| Result truncated to a whole number, never below 0 | engine keeps fractions (negligible) |

### Other methods

| Method | Status |
|---|---|
| `Cure` | ok for the `ByHp` form, soft cap included. `ByAttack` and `ByTargetHp` missing (no entity uses them) |
| `SuckHp`, `SuckHpByOnceHit` | 4 |
| `StatusDamage` (share of the original value plus flat, with a cap) | not traced to a caller; the engine computes damage over time as full hits. **Not checked** which statuses use which |
| `SkillDamageFalloff` `(1 - f)^k` | ok |
| `CalcResilienceChangeValue` | partly: `BreakResiliencePercent` ok, the separate `BreakResilience` value is folded into the rule's break number (not checked) |
| `ResilienceBrokenDamage` | ok |
| `EffectRate` | partly: **missing** `EffectRateValue`, `EffectDodgeValue`, `DebuffRateScale`, `AbnormalDebuffRateScale`, and the cube penalty `(base / target base)^3` for abnormal debuffs from a weaker source |
| `CalcRepulseDamage` `min(10% of target HP, 60% ATK)` | missing |
| `ReboundDamage` 65% of the unblocked damage | missing |
| `CalcTrueDamage`: +100% against shields (`TrueDamageAddPerWhenHasShield` 1.0) | missing; matters only where the target has a shield |
| `CalcSkillCostHp`, `CalcConvertShieldConvertToHp`, summon inherit | not checked |
| `CalcRoundInterval` / `SpeedToTime` | 9 |
| `CombatRatingDeductProps` (stats lowered by settings) | not checked |
| `CalcSkillProps` (rank x level x factor curves), account stat sums | left to A5 and the earlier sub-rank work; not checked |

## For step 4a of the unified engine

Port `Damage` as written, in its order, with the sums as sums, and take the PvP scales as an input of the stage. Errors 1-4 are the ones that move results in ordinary fights; 1-3 change both engine copies and every baseline. Test: for each `PropType` the handler reads, one case against hand-computed numbers from this file's order.
