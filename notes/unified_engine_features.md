# The four Rust fight engines, feature by feature (2026-12-24)

Read from the code in `sim_port/rust/src`, not from file headers. Replaces the guesses in `unified_engine.md`.
Every entry is **verified in code** unless marked (assumed). None of the four is verified against the game as a whole.
Other sessions were editing `royale.rs` and `rules_engine.rs` while this was written: re-check a line before relying on it.

Names used below: **grid** = `rules_engine.rs` (2,278 lines), **timeline** = `battle.rs` (891), **arena** = `royale.rs` (1,419), **first** = `lib.rs` (651).

## What each one is

| | grid | timeline | arena | first |
|---|---|---|---|---|
| Who fights | one player (plus summons) against monsters | any number of units on any number of sides | monster group against monster group; one player only as an unhurt "host" through `Guest` | one player against monsters |
| Positions on a 69x69 grid | yes | no: targets are "the first N enemies" (`area`) | yes | yes |
| Skill data | data rows (`rules*.json`), shapes and modes | a small `Skill` struct (hits, area, cooldown, a few effects) | decoded monster skills (`data/royale.json`) | five test stages, few hard-coded Charms |
| Used by | `rules_search.rs`, `rules_dungeon`, `rules_parity` | web build (`api.rs`), progression planner, region, pets, technique search, badges | `royale` program, and the grid engine's "arena behaviour" monsters | `search.rs`, `main.rs`, `wasm.rs` |

## Monster turns

| | What a monster does on its turn |
|---|---|
| grid | Burn and damage ticks, skip if controlled. With survival rules: **every ready skill in slot order** (fact AI001), one shared movement pool, walk closer if nothing was cast. A stance needs no target. Without survival rules monsters still choose, move and cast, but do no damage. |
| grid, arena behaviour | For stages switched on with `use_arena_monsters` (only the `rules_dungeon` program does this), the turn is handed to `royale::Guest`: the arena rules below, with hits returned to the grid engine's damage formula. |
| arena | Start-of-turn statuses, ground traps, passives; ready = cooldown passed and uses left; **every ready skill is attempted in slot order** (unlocked skills appended), shared movement pool; walk to the nearest enemy if something is ready but nothing was cast; end-of-turn passives; statuses tick. |
| timeline | **Every ready skill, ordered by the engine's own value score**, not slot order. With `mon_one_skill` only one. |
| first | **Only the first ready skill**; monsters never deal damage. |

## Features

yes / part / no. "part" is explained in the last column.

| Feature | grid | timeline | arena | first | Notes |
|---|---|---|---|---|---|
| Movement, walls, standing room | yes | no | yes | yes | |
| Aiming by shape | yes | no | yes | part | arena aims at the enemy's centre square (measured); grid picks targets its own way |
| Delayed / segmented hits | part | no | yes | no | arena spreads hits over 0.15 s steps |
| Player skill order | ready skills in slot order | by value score | monsters: priority names per skill | slot order | the game uses slot order (assumed for the player; AI001 is monsters only) |
| Statuses, stacking buffs and debuffs | yes | part | yes | no | timeline: burn, amp, bless, pre-buff |
| Damage over time, burning ground | yes | part | part | part | |
| Mines / traps | yes | no | yes | no | |
| Control (stun etc.) | yes, accumulating | yes (`ctrl`) | statuses only, no accumulation | part | |
| Resilience (break) bar | yes | no | no | no | |
| Shields, heals, potions | yes | part | yes | no | |
| Summoned units | yes, own AI | part | yes, plus minion copies | no | |
| Knockback, taunt, stances, counterattacks | yes | part (counter) | part | no | |
| Charms | yes (data rows) | part (stat, proc, shield, harmony: built by the caller) | no | part (five ids) | |
| Relic effects (`_suit_*` stats, low-HP shield, cheat death) | **no** | yes | no | no | |
| Gear set effects | no (must arrive as stats) | yes through stats and `Procs` | no | no | |
| Own pet's assist | part (one hit after a cast) | yes (`Pet`, `Fx`) | no | part | |
| Companions / partners | no (only a pretend teammate flag, `ally`) | yes (extra units) | no | no | |
| Several players, PvP | no | yes | no (monsters only) | no | |
| PvP / arena damage scaling | yes (`arena` flag: damage x0.2 etc.) | yes | the whole engine is arena rules | no | two different arena models |
| Waves with HP and cooldowns carried over | no (cold/frost logic is not waves) (assumed: no wave loader found) | yes (`run_from`) | no | part | |
| Player can die | yes (survival rules) | yes | yes (monsters) | no (HP 1e9) | |
| Crit and block | expected value | rolled, or expected with no seed | rolled | expected | |
| Level gap and rank scale | yes (player level/rank from the data file) | yes | no | yes | |
| Power-gap (suppression) | part: one factor on damage you deal | yes, both directions (`gap`) | no | no | |
| Element matchups, monster element passives | yes | yes | yes | part | |
| Round = average turns of living units (RT003, RT006) | yes | yes | **no**: round = time / slowest unit's first interval | no (player turns) | |
| "Your own turns" round limit (`IsPlayerRoundLimit`, RT001) | **no** | **no** (stated in `run_from`) | no | counts player turns for everything | 801 stages use it |
| Damage rising late in a fight | only with `arena`: +10% a turn from turn 12, heal and shield fading | only with `arena`: same kind of rule from `arena_turn` | always: +20% a round after the 3rd (measured) | no | the two PvP models and the arena engine do not agree |
| Seed | own 32-bit generator | Python-compatible MT19937, optional | own generator (`lib::Rng`) | `lib::Rng` | |
| Battle log | **no** | player skill totals only (`Trace`) | full text log, plus `replay` | no | |
| Skill ranks as input | yes (`RankSpec`) | caller computes numbers | no | no | |
| Dead enemies leave the fight | yes | yes | yes | **no** (still targeted) | |

## Things that will bite when they are joined

1. **A global switch.** `battle::RECORDED_RULES` changes round counting in both the timeline and grid engines. The unified engine should carry it in the request.
2. **A grid `Scratch` belongs to one loaded `Model`.** It caches per-build damage tables by stage and monster kind. Reusing it on a second data file crashed with an out-of-range index (seen while recording the baseline).
3. **Two monster behaviours inside one engine** (grid's own and `royale::Guest`), with different target choice.
4. **The progression planner feeds the timeline engine thin monsters**: every monster skill is a single hit on one target at rank 1, and the player is one fixed Mage kit with no relic or gear procs (`planner/combat.rs`, `monster`, `account`, `entrance_fight_rules`). Moving it to the grid engine changes its answers for this reason as much as for the grid.
