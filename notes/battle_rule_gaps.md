# Battle rule gaps (2026-12-23)

Read-only review of the fight engines against the game's own code (`decompiled\src_Console\Common\BattleFormulaHandler.cs`, "BFH" below) and the tables. Nothing was run against the game, no engine was changed, parity checks were not rerun.

## The three engines
| Short name | Files | Used for |
|---|---|---|
| Planner | `sim_port\rust\src\planner\combat.rs` + `battle.rs` | the planner's stage gates |
| Turn | `battle.rs` / `game.rs` / `region.rs` (same model as `scripts\battle_sim.py`, `engine\core.js`; parity claimed in `sim_port\README.md`) | relic tier list, pets, partners, region checks |
| Grid | `sim_port\rust\src\rules_engine.rs` = `sim_port\rules\engine_rules.mjs` | Technique builds, Technique tier list |

Status: **OK** modelled and matches the code I read; **Missing**; **Wrong**; **Unknown** (the game's rule cannot be read, the engine assumes something).
Effect sizes are my arithmetic from the formula and tables, not measured in game.

## Fix first (largest effect on a result)

| # | Rule | Status | Engines | Evidence | Size | Confirm in game |
|---|---|---|---|---|---|---|
| 1 | **Power gap bonus or penalty in PvE** (your Power against the stage's recommended Power) | Missing | Planner; Grid (only `tier_list.mjs` passes it). Turn: in region win rates only | `combat.rs` fight builds the rules with `gap = None` and `entrance_fight_rules` never sets it. BFH 400-417, 3020-3040; table `TbFightCombatRatingSuppressionInfo`; facts R006. Applies from monster level 11, not when your rank is above the monster's | At recommended Power you deal **+30%**; more above it (cap +100%); slightly below it turns into a penalty, down to half damage | Test A |
| 2 | **Monsters cut player damage from Expert rank up** (two reductions, divided one after the other) | Missing | all three | BFH 127-139, 151-165. The stats are in the monster curves (`data\level_props.csv`) and the engine loads them, but no hit formula reads them | Elite: under 1%. Expert: about -5% at level 60, -9% at 80, -23% at 100, -28% at 120. Champion -28% to -40%. Master about -40% and more. Paragon -58% and more | Test B |
| 3 | **Round limit counts time, not your turns** (one round is about 2,000 time units; turn = 100000 / √SPD) | Wrong | all three | `battle.rs` `run` stops after `max_turns` of your turns; `rules_engine.rs` does `n += 1` per player turn. Facts B030-B032: 12 turns in 10 rounds at SPD 3,690. Round length is inferred (1,976-2,140), not in the client | At SPD 5,400 about **1.47 turns a round**, so a 20-round fight gives about 29 turns, not 20. Only matters when the limit is what ends the fight | Test C |
| 4 | **Element immunity and weakness of monsters** (slime families immune to their own element; Dimensional Golem takes -20% Light, +20% Dark) | Missing | Planner; Turn region checks. OK in Grid and `game.rs` stages | `combat.rs` `monster()` returns no element multipliers, so all are 1. Values in `engine\data\rules.json` / Grid `monster_elem` | 0% on most fights; -20% to -100% for that element on the affected monsters. The planner's four skills are Water and Fire | Test D |
| 5 | **Positions: area skills only hit what stands in the shape** | Wrong | Planner, Turn | Both take `min(area, number of enemies)` targets with no positions, movement or range | Overstates area skills on spread-out packs; simulated 99% against 53% wins between bunched and spread (facts B-SC1) | Covered by any pack fight |
| 6 | **The planner fights with four fixed Mage skills only** | Missing | Planner | `combat.rs` `account()` builds `m.kit` (4 skills) for every class, with no passive (Charm) effects beyond Elemental Mastery, no Fantomon assist, no partner fighting beside you, no heals | Unknown, likely large and in both directions. Grid README: Kels alone adds 2% on packs, 12% on bosses | Compare one planner gate with the real fight |

## Damage formula details

| # | Rule | Status | Evidence | Size | Confirm |
|---|---|---|---|---|---|
| 7 | Base hit (ATK x skill % + fixed) x ATK / (ATK + DEF), element bonus and Mastery against the target's base values, DMG bonus / reduction, level gap, rank gap, block, crit chance and floors | OK | BFH 106-383, 492-501; hit matched to 0.1% (facts B004) | | done for one skill |
| 8 | Crit damage is also lowered by the target's flat Crit RES (not only the percent) | Wrong, all three | BFH 377; engines use `CritAvoidPercent` only for the multiplier (correct for the chance) | Monsters have no flat value: only changes monster hits on you, a few percent | Test E |
| 9 | Block strength is also lowered by the attacker's flat Block Pierce | Wrong, all three | BFH 382 | Small: monsters block about 2% at level 44, more later (15% at level 150) | with Test E |
| 10 | Flat bonus damage on crit and flat damage removed on block | Missing, all three | BFH 143-151 | Only if gear skills or food grant them (`TbEntryInfo`, `TbCookingInfo` carry them). Small to moderate | equip one, compare hits |
| 11 | Ignore part of DEF | Missing, all three | BFH 108; 7 entities in `TbEntityProp` | Per skill. About +5% to +15% for a build that has it (rough) | single hit with and without |
| 12 | Extra damage as the target loses HP; extra damage against large targets | Missing, all three (Turn has "large" for Fantomons only) | BFH 468-489; 10 and 6 entities | Per skill, can be large on bosses | hit a boss at full and at low HP |
| 13 | Cooked-dish "final damage" bonuses and reductions | Missing, all three | BFH 418-445; 15 and 8 entities | Only while such a buff is active; unknown size | hit with and without the dish |
| 14 | Relic bonus damage against Storm Griffin, Flamoenix, Yamata no Orochi, Primordial Loong | Missing, all three | BFH 348, 367; facts B041 | +15% on those four only | hit with the relic in and out |
| 15 | Healing: soft cap, healing-received bonus (lifesteal too) | Wrong in Planner / Turn; OK in Grid direct heals | BFH 665-738 | Only for builds with heals; planner has none | read one heal number |
| 16 | Level gap beyond 20 levels is 10%, not the table's last 16% | Wrong, all three | BFH 387; `MaxLevelOffsetDamageScale` 1000 | Tiny, rare | not worth testing |
| 17 | Which stat each skill scales on | Unknown (ATK assumed) | BFH 123-124 reads a type the client never sets; facts R003 | A DEF or HP skill would be far off | hit numbers for each new skill |
| 18 | PvP: class-against-class bonuses, dodge and blind | Missing | BFH 306-347, 23-26 | PvP only | arena only |

## Turns, control, monsters

| # | Rule | Status | Evidence | Size | Confirm |
|---|---|---|---|---|---|
| 19 | Skills start on cooldown, cooldown n = every n+1 turns, all ready skills cast, faster unit acts more often | OK | facts B021, B009, B031 | | done |
| 20 | Monsters' starting cooldowns are randomly shortened | Missing, all three (meaning inferred from the name) | setting `IsRandomReduceMonsterCD = true`; the code that uses it is not in the client | Survival only: monsters hit earlier | Test F |
| 21 | Break bar (Resilience): control lands after it breaks; the break itself hurts | Missing in Planner / Turn (immune forever). Grid: modelled, one observation for the drain rate | `TbMonsterGroupInfo.ResilienceInfo`; `rules\BREAK_TEST_PLAN.md` | Boss fights with control skills only; +2% to +4% damage (Grid test) plus lost monster turns unmodelled | BREAK_TEST_PLAN T1-T8 |
| 22 | Do monsters also get the Power gap bonus when you are under the recommended Power? | Unknown | BFH 603-624 allows it; the value comes from the server. One win suggests no (facts B-SC3) | Decides win or loss below recommended Power (88% against 11% wins) | Test G |
| 23 | Monster skills: hit counts, fixed damage part, choice order | Wrong / Unknown | Planner and Turn keep only the first damage value, one hit, no fixed part; Grid assumes rank 3 and first-ready order | Survival only; fixed part 5-8% of a hit, multi-hit skills more | Test F |
| 24 | Summons (Stonechief and others), damage-over-time and passive chances | Unknown / Missing | Grid does not run summon units; Turn chances and sizes are guesses (`battle_sim.py` `PROCS`) | Large for summon builds | Battle Test total, that skill alone |
| 25 | Status timing and stacking, several flat buff stats, about half of passive effects | Missing / Unknown | `rules\CHECKLIST.md` sections B, D, H | Per build | per status |

## Battle Test and fight checks, in order

Battle Test (Skills tab) is the clean bench: hit matching in facts B004 shows no Power or rank bonus there. Items 1-3 need a real stage, because the Battle Test has no recommended Power and its monster rank is not known.

- **Test A (item 1).** Note Power, stage name, its recommended Power. Screenshot one non-crit hit of one skill on a story monster while well above recommended Power, then the same skill in the Battle Test. After defence and monster stats, the stage hit should be larger by about 1.3 + (Power − recommended) / recommended.
- **Test B (item 2).** At Expert rank, one non-crit hit on an Expert-region monster of level 80 or more. Compare with the engine's number after item 1 is allowed for. Expect about 10% or more less.
- **Test C (item 3).** Battle Test, 30 rounds, unlimited HP, monster damage 1: count how many times you act. Engine says 30; expected about 30 × √SPD / 50 (44 at SPD 5,400).
- **Test D (item 4).** One Light and one Fire hit on the Dimensional Golem; one hit of a slime's own element on that slime.
- **Test E (items 8, 9).** A few monster crits and blocks of monster hits, with your Crit RES and Block Pierce noted from the stat screen. Low priority.
- **Test F (items 20, 23).** Watch a boss: which turn each of its skills first lands, over several tries; note hit counts.
- **Test G (item 22).** Below recommended Power, note one monster hit on you; compare with the same monster type where you are above it.

## Suggested order before the next engine test
1. Add items 1, 2 and 4 to the hit path (formula is readable, no in-game data needed).
2. Run Test C once, then change the round limit (item 3).
3. Only then compare kill times. A comparison made now would mix these four errors together.

## Status 2026-12-23
- Items 1, 2 and 4 are in the Rust planner (`combat.rs`, `battle.rs`); item 2 also reaches the Turn engine through `battle.rs`.
- Not done: item 2 in the Grid engine (`rules.json` monster stats carry no `SkillDmgReduceScale` props), item 4 in Turn region checks, the JS and Python engines, item 3 (waits for Test C).
- Parity against the Python recordings now differs where monsters have the cuts or element passives (planner 87/93, region 64/69, search 533/550); with the cuts switched off: 92/93, 69/69, 550/550.
- Item 3 scope (2026-12-24, facts RT001): only stages with `IsPlayerRoundLimit=0` are affected. On the 801 stages with a player-turn limit, counting your turns is correct.
- Item 3 (2026-12-24, facts RT002): do not hard-code 2,000 yet. The round may depend on the units in the fight. Test C should be run twice: one monster, then a monster group.
- Item 3 SOLVED for fights without deaths (2026-12-24, facts RT003/RT004): round = average turns taken by all units, rounded up; summons left out. Not a fixed 2,000. Deaths mid-fight still to test.
- Item 3 IN THE RUST ENGINE (2026-12-24): battle.rs run_from, region.rs waves and rules_engine.rs count rounds as the average turns of living units (summons left out); RECORDED_RULES keeps the old count for parity. Test: sim_port/rust/tests/round_rule.rs reproduces RT003/RT005. Parity with recordings (old count): battle, game, planner 93/93, search, rules JS vs Rust all identical; region not run. ASSUMED: a new wave joins at the current round. Not done: stages limiting your own turns (IsPlayerRoundLimit) are not told apart; JS and Python engines; web/WASM build and generated tier lists not rebuilt.
