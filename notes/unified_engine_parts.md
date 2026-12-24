# Unified engine: what it must cover, and which part to take from where (2026-12-24, proposal)

For the user to assess before anything is built. Companions: `unified_engine_features.md` (evidence), `_contract.md`, `_worklist.md`.
Stage counts are rows of `TbStageInfo` (table); part choices are **proposals**. No engine is verified against the game.
Mode names marked * are the table's internal type names: the in-game names were not looked up.

## Scope asked for
Full grid for every battle; PvE in all forms; PvP in all forms (1v1, 4v4); the battle engine; the progression engine.
Read here: "battle engine" = the fight core the web build and planner run today (`battle.rs`). Its features move to the grid and the separate no-grid fight goes away.

## Fight types in the tables

| Group | Types (stage rows) | What it needs beyond one player against a pack |
|---|---|---|
| Ordinary PvE | Main (2,644), NormalMaterial* (120, up to 3 waves), Ruin* (104), StoryFight* (116), NpcAdventure* (880), MapTreasureBattle* (9), SecretArea* (7), StoneCastle* (50) | waves |
| Party PvE (players or companions fill slots) | Daily Dungeon (1,940), Joint Strike (1,349), Void Fissure (225, moves on at a health share) | several allied players and companions |
| Large shared bosses | Legion boss (510, limits your own turns, join midway), Demon Battlefield (585, layers), Crucible of Hieromon* (MapExploreBoss 55; assumed mapping), BattleStele* (74, rating levels), activity bosses (about 110) | shared health or layers, own-turn limit, several players |
| Larger group fights | Arrest* (164, 10 players), Emergency* (126) | 10 players, own-turn limit |
| PvP | Arena (1v1 against saved players), PlayerDuel*, FreeBattle* (29), Tournament 2v2 and 4v4, Nexus 2v2 and 4v4, LegionFight*, LegionPlunder* | two sides of players, PvP damage rules, win on survivors and health |
| Monster against monster | Battle Royale (5, 40 rounds, 88 round buffs) | what `royale.rs` does now |
| Test fights | DamageTest* (5), debug stages | useful for checking against the game |

**Missing from your list:** 2v2 (alongside 1v1 and 4v4), monster-against-monster Battle Royale, party and shared-boss PvE with several players, and the two PvP legion modes.

**Also needed, not fights:** one account-to-unit builder; Power; the set and build searches and the badge planner; Rust exporters for the engine inputs; the web builds; recorded game fights to check against.

## Which part from where

| Part | Take from | Also needed |
|---|---|---|
| Who is on the field | **Arena's shape**: any unit on either side, same structure | the grid engine is built around one player (210 references to "unit 0", player state kept on the fight) and must move it onto each unit. **The largest job.** |
| Turn order and rounds | Grid / timeline (speed gaps; round = average turns, measured RT003, RT006) | own-turn limit (no engine has it) |
| Movement, areas, shapes | Grid | |
| Aiming at the centre square, delayed hits | Arena (aiming measured) | |
| Player Techniques and Charms | Grid: 105-107 of 107 per class line work (`skill_coverage.md`, not checked in game) | |
| Player's choices (skill order, moving) | Grid | |
| Monster turns | Grid and arena agree: every ready skill in slot order (AI001) | one behaviour, not two |
| Monster targeting | Arena (priority names per skill, from tables) | player-side taunt, marks and clones from grid |
| Monster skills, passives, traps, forms | Arena's decoder | must cover every stage monster, not only arena ones |
| Damage formula | Grid's, plus from timeline: monsters' extra damage cuts, relic bonus against a named monster | rolled or expected crit as a request option |
| PvP rules | Timeline (no level or rank gap), grid's "Beauty of Balance I" status | PvP scaling of every skill number (PC002): **in no engine**. Balance II is computed by the server: unknown |
| Power-gap suppression | Timeline and `region.rs` (tables' bands) | applies always in PvP (PC002) |
| Waves | Timeline | |
| Relic effects, gear sets, own pet, companions, pet team skills | Timeline | |
| Shared health, layers, move-on-at-health-share, join midway | **none** | new |
| Battle log | Arena (full log, replay); timeline's per-skill totals | |
| Random numbers | the grid and arena generator | timeline's Python-style one only served parity |
| Round buffs (Battle Royale) | Arena | |
| First engine (`lib.rs`) | only the grid geometry others import | the rest is dropped |

## Progression engine
Keep `walk`, `decide`, `hunt`, `market`, `model`, `guide` and the Power rating. Replace only its fight call (`planner/combat.rs` `fight`) and merge `account` into the one builder.

## What this changes in the work list
Item 1 ("wrap the grid engine") is not enough for 4v4 or party fights. Before adding features, the grid engine has to hold every player's state per unit. Do it in small steps, each checked against the baseline, with nobody else editing `rules_engine.rs`.

## Where the planner's time goes (measured 2026-12-24)
Timed copy in the scratchpad, 100 days, one thread, 14.8 s. Groups are summed from per-function self time (approximate).

| Work | Seconds | Share |
|---|---|---|
| Computing Power (`combat::rate`, ~40,000 calls, ~105 µs each) | ~4.5 | ~30% |
| Relic choice and relic stats | ~3.5 | ~24% |
| Valuing what to buy (`worth`, Dawnium reserve) | ~3.2 | ~22% |
| The fights themselves (~20,600 seeded fights) | ~1.7 | ~12% |
| Building fight inputs, everything else | ~1.9 | ~12% |

## What to spend to beat something, and when (verified in code)
- The planner buys what adds most Power at the goal. A fight only answers win or not (`fight_win`, `beats`).
- A lost fight changes little: under the recommended Power it affects chest picks, and the blocked region affects spare tool use.
- Missing piece for the unified planner: for a blocked fight, try upgrade steps, run the fight after each, keep the cheapest
  set that wins, and date it from the income rates the planner already tracks. Not in any engine as one step.
- It needs real monster stats and worn gear in the fight cache key first (both findings above).
