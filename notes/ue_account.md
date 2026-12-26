# A5: account-to-unit specification (2026-12-25)

Every system that adds a stat or a passive to the player's fighter, with its table and formula, and which builder has it today. Read from tables, decompiled game code and our code. Nothing was run and nothing checked in game. No engine code changed.

Marks, per line:
- **table**: table-verified. The table exists and the formula is read from game code. Not the same as checked in a fight.
- **measured**: user-measured.
- **assumed**: typed in, inferred, or an open link.

Sources: `decompiled\src_Console\Common\` (`PlayerPropContext.cs`, the `*PropChunck.cs` classes, `BattleFormulaHandler.cs`). The game's enum `EPropHandleType` lists **every source of the player's stats**: 19 real ones plus `GmProp` (GM only, left out). That enum is the completeness check for the builder; in-fight effects (part C) are outside it.

## A. How the game assembles the unit

| # | Step | Mark |
|---|---|---|
| A1 | Add all sources except equipped skills. Split into battle and non-battle stats by `TbPropCfgInfo` | table |
| A2 | Add the passive stats of the **equipped** skills of the current plan that the class can use | table |
| A3 | `Base*Rate` multiplies `Base*` (class feature) | table |
| A4 | Then `Base*Percent` (all sources summed) adds `Base* x percent` to the flat stat; the same for mastery, resistance and effect percents (flat stat x percent); then the leftover `Base*` moves into the flat stat | table |
| A5 | Then `AttackPercent`, `DefencePercent`, `MaxHpPercent`, `SpeedPercent` multiply the total; then `*Scale` props | table |
| A6 | Gear terms that convert one stat into another run after A1 (`CalcEquipTermExchangeProps`) | table |
| A7 | In PvP every prop outside a white list is multiplied by the entity's PvP scale (`ue_formula.md`) | table |
| A8 | Stage rules then put statuses on the unit (`ue_stage_rules.md`) | table (link assumed there) |

So `Attack = (ΣAttack + ΣBaseAttack x (1+rate) x (1+Σbase%)) x (1+ΣAttackPercent)`, for HP, DEF and SPD alike.

## B. Stat sources

In-game names used where known. "Curve" = `level_props.csv` (table `level_props` is left out of `sxs.db`), read as (curve id, level).

| # | System (game class) | Table and formula | Mark |
|---|---|---|---|
| B1 | Level and sub rank (`BattleBasic`) | curve 1 at level + curve 50 at sub rank (both `Base*`; 50 also block strength, crit power, move) + the player's constants `TbRolePropGroupInfo(1, sub rank)` at level: curve 2..10 by rank | table |
| B2 | Class levels | every held class: `TbProfessionBaseInfo.LevelPropId` at its class level. Curves carry flat stats **and** `Base*Percent` | table |
| B3 | Class feature | current class only: `FeatureProps` (`Base*Rate`, a few percents) | table |
| B4 | Non-battle basics (`NoBattleBasic`) | curves 100 and 150 (map tools, mop-up). Not used in fights | table |
| B5 | Gear main and side stat (`Equip`) | `TbEquipInfo`: curve(Main/SecPropId, item level) x (1 + curve(1200, slot "+")) x (1 + curve(Main/SecRankPropId, item level)), plus bless (curve at bless level, only at the gear's own rank) | table |
| B6 | Gear extra lines | curve(`OtherPropId`, item level) x the rolled factor (`TbEquipRankInfo`), plus bless. Rolls are per piece: account data | table |
| B7 | Gear attributes and terms | `TbEquipAttributeInfo` (MultipleProp 171, SingleProp 68, SpecialProp 17, PassiveSkill 156) with `TbEquipAttributesPropsInfo` / `...PassiveSkillInfo`. `IsApplyInBattle` marks those that act only in a fight. Only the effective ones count (`CheckEquipsAllEffectTerm`) | table; effectiveness rules not traced |
| B8 | Gear sets | `TbEquipSuitInfo.SuitAttributes` by piece count (2 and 4); only pieces of the current rank count. Stats add here; the 4-piece effects are in part C | table |
| B9 | Resonance (`EquipResonance`) | `TbEquipResonanceInfo`: total for the activated level | table |
| B10 | Gems | `TbGemPartInfo`: curve(`PropId`, gem rank, `PropType`), for every valid socketed gem | table |
| B11 | Skill passives (Techniques and Charms) | per equipped skill: group level curve `TbEntityPropGroupLevelInfo(PassiveGroupLevelPropId, sub rank)` at the **slot** level x curve(`PassiveRankPropId`, rank) x `PassivePropFactors` x curve(`PassiveRankFactorId`, rank) | table (SL001) |
| B12 | Relics (`Treasure`) | every active relic: `TbTreasureInfo`: curve(level prop by season, shared or slot level) x bless factor x star curve; effect props scale with hit count; +20% in a slot (`TreasureSlotPropAddRate`). Relics of some qualities also raise companion affinity stats by 1-30% (`TreasureNpcFriendshipQuality`) | table |
| B13 | Relic sets (`TreasureSuit`) | `TbTreasureSuitInfo`: curve(`PropId`, 0) per activated step | table |
| B14 | Fantomons (`Pet`) | **every owned** Fantomon: (curve(pet `LevelPropId` by season, level) x bless + ability nodes `TbPetAbilityPropInfo`) x (slot factor 1 / 0.5 / 0.5 / 0.5, idle 0.2, + `TbPetPotentialInfo` value/10000) | table |
| B15 | Companion affinity (`NpcFriendshipLevel`) | curve(`TbNpcInfo.LevelPropId`, affinity level), every companion, raised by B12 | table |
| B16 | Companion talents (`NpcTalentTree`) | `TbNpcTalentTreeMapPropInfo`: listed props of curve(`PropId`, `PropLevel`) per unlocked node | table |
| B17 | Dishes (`Cooking`) | curve(dish `PropId`, item rank) x efficiency steps of `TbCookingPropEffectFullInfo` x times used | table |
| B18 | Visage levels (`Appearance`) | `TbAppearancePropInfo`, all rows up to the level (`Base*Percent`, monster damage add/reduce). Honor titles add `TbAppendAppearanceInfo.EffectProp`: no row has one today | table |
| B19 | Astral Pact (`Astrological`) | `TbAstrologicalLevelInfo` total for the cost spent (`Base*Percent` for fights; the rest is income) | table |
| B20 | Legion library (`Legion`) | `TbLegionMapSkillStudyLevelInfo.PlayerProps` per entry level (`Base*Percent`, damage add/reduce, crit, block, monster damage). `Props` on the same rows are production bonuses | table |
| B21 | Armory (`EquipCabinet`; in-game name not checked) | `TbEquipCabinetEvaluateInfo` by season rank and score (`Base*Percent`, damage add/reduce) | table |
| B22 | Lost statues (`LostGoddess`) | `TbMapRegionInfo.GoddessActivePropAwardDict` per activated statue. **All 1,725 non-empty rows hold idle-income props only** | table |
| B23 | Monthly card (`PeriodIcCar`) | `TbPeriodicCardPayInfo.ExtraProps`: income only | table |
| B24 | Permanent extra stats (`Extra`) | curve(`PropId`, level, `PropType`) x count. One source: the summoned Lost Goddess Statue draw (see E4). Others **not traced** | table formula; other sources unknown |

## C. Passives and effects that act only in a fight

| # | System | Table | Mark | Where modelled |
|---|---|---|---|---|
| C1 | Techniques (cast) | skill entities | table | grid: full list (see scout 3.3); timeline: fixed kits |
| C2 | Charm effects | `TbSkillInfo.PassiveStatusIdList` (540 skills of all kinds have one) | table | grid; web procs table; search `charm_model`; planner none |
| C3 | Gear set 4-piece effects | `TbEquipSuitInfo` | table; our values **assumed** (typed) | timeline `apply_suit4_prebattle` |
| C4 | Gear granted passives | `TbEquipAttributesPassiveSkillInfo` (173) | table | **none** |
| C5 | Relic effects | `TbTreasureInfo.RawEffect` | table | timeline; boss bonus only there |
| C6 | Fantomon assist and abilities | `TbPetInfo`, `TbPetAbilityInfo` | table | timeline; grid Kels only |
| C7 | Companions fighting beside you | `TbNpcInfo` + level tables. Their stats are theirs, not yours | table | web (partner units); grid pretend teammate |
| C8 | Summons | `TbSummonMonsterAdditive` / `TbSummonMonsterFix`: inherit a share of the unit's stats | table | grid |
| C9 | Dishes and potions, fight-only (`CookFinal*`, cure medicine) | `TbCookingInfo` | table | medicine partly; final damage none |
| C10 | Stage statuses, temporary effects | `TbFightStageStatusInfo`, `TbStatusEffectInfo` | see `ue_stage_rules.md` | none |
| C11 | Player choices: cast order, walking, plan slots, Charm order | `TbGameSettings` priority lists; Charm order = slot order | assumed (A6) | grid partly |

## D. What each builder includes

**P-fight** = `planner\combat.rs` `account()`; **P-Power** = `rate()` (judges nearly every spend); **Web** = `game.rs` `character()` + `with_relics` + `add_to_player` (also the base of the region checks); **Search** = `tsearch.rs` `setup()`; **Grid** = `engine_rules.mjs` / `rules_engine.rs` with `export_data.py`; hub island scripts = `island.mjs`.

"sheet" = only inside one measured stat screen (`battle_sim.SHEET`), not modelled, so it never changes with the account. **no** = missing. All "yes" below is from reading code (table: what the code does; correctness of values is not implied).

| # | System | P-fight | P-Power | Web | Search | Grid |
|---|---|---|---|---|---|---|
| B1 | Level, sub rank, constants | yes | yes | sheet + constants | sheet + curve 3 | sheet |
| B2-3 | Classes | Mage line only | Mage line only | swaps class on the sheet | sheet (Sorcerer) | sheet (Sorcerer) |
| B5 | Gear main/side | yes, expected pieces; no bless | yes; Off-Hand +500 curve **assumed** | sheet | sheet | sheet |
| B6 | Extra lines | yes, expected | yes, expected | sheet | sheet | sheet |
| B7 | Attributes, terms | **no** | **no** | sheet | sheet | sheet |
| B8 | Gear set stats | best two 2-piece **assumed** | same | `equip_suits` input; wrong base (E3) | sheet | sheet |
| B9 | Resonance | yes | yes | sheet | sheet | sheet |
| B10 | Gems | via `bonus` (socket = "+" level **assumed**) | yes | sheet | sheet | sheet |
| B11 | Skill passives | typed ElementMaster only | skill score, not the stats | typed Mage Charm stats; procs | equipped Charms, yes | Charm rows, yes |
| B12 | Relics | expected stats | yes | chosen relics, one level and star; slot bonus | sheet | sheet |
| B13 | Relic sets | inside the relic expectation | same | **no** | sheet | sheet |
| B14 | Fantomons | level curve and slot factor; no abilities, potential, bless | same + skill score | what-if pet or formation; reference levels 1/50/100/150 in the fallback | sheet | sheet |
| B15 | Companion affinity | yes, from level 10 | yes | sheet | sheet | sheet |
| B16 | Companion talents | **no** | **no** | sheet | sheet | sheet |
| B17 | Dishes | via `bonus` | yes | sheet | sheet | sheet |
| B18 | Visage | via `bonus` | yes | sheet | sheet | sheet |
| B19 | Astral Pact | four base % via `bonus` | yes | sheet | sheet | sheet |
| B20 | Legion library | **no** | **no** | sheet | sheet | sheet |
| B21 | Armory | **no** | **no** | sheet | sheet | sheet |
| B22 | Lost statues | idle income; the rare statue's stat draw by Destiny Fruit | same | sheet | sheet | sheet |
| B24 | Extra stats | **no** | **no** | sheet | sheet | sheet |
| C | In-fight effects | set 4-piece; fixed 4-skill kit | none | loadouts, procs, pet, partners, relic effects | pool Techniques, Charm model | Techniques, Charms, summons |

The sheet is one Elite I Sorcerer's screen (**measured**: ATK, DEF, HP, SPD and the percents; **assumed**: mastery, elements, effect hit and resist). Hub island scripts and the region checks scale its four main stats by a Power ratio (**assumed**); `island.mjs` also raises secondary stats to match the bosses (**assumed**). So rankings have no account system at all except skills, Charms and class percents.

## E. Faults found while reading (E3 open; the rest fixed 2026-12-25)

| # | Fault | Mark |
|---|---|---|
| E1 | **Fixed 2026-12-25.** `account()` took the player constants from curve 3 (Bronze), capped at level 70, for every rank; it now uses `TbRolePropGroupInfo(1, sub rank)` at full level | table |
| E2 | **Fixed 2026-12-25.** Relic and curve-companion `Base*Percent` did nothing in planner fights; all sources' percents are now summed and applied | table |
| E3 | `game.rs` `apply_suit_block` multiplies the **total** stat by a `Base*Percent`; the game multiplies only the base (A4) | table |
| E4 | **Fixed 2026-12-25.** The planner gave every map Lost Statue a stat draw. Map statues (B22) give idle income only. The draw belongs to the statue met in Destiny exploration (1 in 11,400 per Destiny Fruit, or Lost Goddess Statue's Token, item 2016, no table source). The planner now values it from `table_rules.statue`: stats, character level (that share of the next level's XP), skill rank (Power only, on an equipped skill: **assumed**), the 20,000 pity count (meaning **assumed**) and any token held | table + client code; user agrees |
| E5 | **Fixed 2026-12-25** in `account()`: Base percents now multiply level + rank base raised by the class rate, class-level percents summed with the rest (A3-A4). `rate()` (Power) was not changed | table |

## F. Input the new builder needs from an account

Level, sub rank, season; held classes with levels and the current one; each gear piece (class id, item level, bless, side stat, extra line rolls, attributes, set id) and slot "+" levels; resonance level; socketed gems; skills with rank, slot levels and the equipped plan in order; relics (active, star, level, slot, shared levels); Fantomons (level, slot, abilities, potential, skill ranks); companions (affinity, talent nodes); dishes used; Visage level; Astral cost; library entries; Armory scores; extra stats. All of it is screen or profile data: none can be derived from tables. Where a value is unknown the builder should say so and take the planner's expected value, never a typed one.

A stat screen (the game's out-of-fight total: all of B except B11) is the test: the built unit must reproduce one real screen, source by source.
