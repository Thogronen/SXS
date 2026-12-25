# Are the fight engines correct and complete? (2026-12-24, about 21:00-22:00)

**No.** Every released class Technique and Charm has a rule row, and the engine copies agree with each other.
But the grid engine has two scoring errors that reach the gear page and the skill book, it fights with one test character,
and no engine has been checked for correctness against real fight results as a whole.

"Checked" below means run or read in this session. Other sessions had uncommitted edits in `rules_engine.rs`, `royale.rs` and `lib.rs`;
the tests ran on those files as they were, built into a scratch folder.

## 1. Engines in use

| Engine | What it is | Who calls it |
|---|---|---|
| `sim_port/rules/engine_rules.mjs` (JavaScript) | grid, one player against monsters, skills and Charms as data | **all hub measurements**: `sets_search`, `skill_rate`, `skill_mine`, `stat_worth`, `set_worth`, `spread`, `line_worth*`, `crucible_pick`, `sets_review`; `rules/tier_list.mjs`; `build_pvp_skill_tiers.mjs`, `sim_class_kits.mjs` |
| `rust/src/rules_engine.rs` | the same engine in Rust, plus stage files with arena-behaviour monsters (`rules_stage`, `rules_dungeon`) | `rules_search`, parity tests, WASM. **No hub script calls it** |
| `rust/src/battle.rs` | turn timeline, no grid | progression planner (`planner/combat.rs`), web build (`api.rs`), `region`, `pets`, `tsearch`, `badges`; `sim_port/web/sxs_sim.wasm` for `relics_modes.mjs` |
| `rust/src/royale.rs` | grid, monster group against monster group | `royale` program; monster behaviour for grid stage files |
| `rust/src/lib.rs` (first engine) | five test stages | `search.rs`, `main.rs`, `wasm.rs` |
| `scripts/battle_sim.py` (+ `companions.py`) | Python timeline model | `stat_data.py`, `growth.py`, `growth_all.py`, `setup_details.py`, `pet_model.py`, `engine_export.py`, `export_stage.py` and others (some only read its tables and formulas) |
| `scripts/grid_sim.py`, `js/engine.mjs`, `engine/core.js` | older copies | grid_sim itself; parity references; the old page build |

So there is not one grid engine yet. The hub measures with the JavaScript copy, the planner with the engine that has no grid.

## 2. What was run

| Test | Result |
|---|---|
| `cargo build --release`, `cargo test --release` | builds; 40 passed, 2 ignored |
| `test_rust_parity.mjs`, all ten variants | bit-identical (8,065 fights) |
| `test_kit`, `test_mech`, `test_surv`, `test_scen`, `test_break`, `test_elem`, `test_all` (203 of 203 skill rows run; 28 deal no damage) | pass |
| `test_rules_wasm` (fresh WASM) | was failing on every variant; **fixed**, now 6,270 of 6,270 identical |
| `test_search quick` | **fails**: the JavaScript and Rust search give different results (error A). The full run first stopped at `no rank table for rank 6`: `rules/out_scen` holds no rank tables until `rank_tabs.py` is run again |
| `test_parity.mjs baseline` | 338 of 540 identical to the old hand-written engine (the README still says 540). Expected after the kit changes (assumed); the old reference is no longer a check |
| `test_rules_wasm` with the committed `rules/wasm/rules_engine.wasm` | not run; that file is from 18 Dec |
| Timeline parity programs (`battle_parity`, `region_parity`, ...) | not run |

The fix: `rules/test_rules_wasm.mjs` now asks the JavaScript side for the fight-wide round, which the WASM build always uses.

## 3. Errors found

### A. The JavaScript engine counts your own turns unless told otherwise (checked)
The measured rule is a fight-wide round: the average turns of the units alive (facts RT003-RT006). Rust and WASM use it.
JavaScript uses it only when the caller passes `rounds`. Only `sets_search.mjs` and `stat_worth.mjs` do.
`skill_rate`, `skill_mine`, `set_worth`, `spread`, `line_worth`, `line_worth_events`, `crucible_pick`, `sets_review`, `tier_list`,
`arena_tier_diff`, `build_pvp_skill_tiers`, `sim_class_kits` and `search_rules.mjs` (unless the request has `rounds`) count own turns (10 to 15).
Stages with a player-turn limit (801 stages, RT001) should count own turns; the others should not. No caller picks by stage.

Affected pages: skill book and Goddess Statue (`skills_rate.json`, `skills_mine.json`), gear page targets and set ratings (`spread.json`, `set_worth.json`, `line_worth_events.json`).

### B. Killed monsters stay on the board and keep taking hits (checked, both copies)
Target choice leaves out hidden units only (`choose` in both), not dead ones. Dead monsters stop acting but absorb attacks, and that damage is counted.
With 3x Attack: Golem 5.6 times its total HP counted, a wolf pack 16 times, a Rockwolf pair 28 times.
Consequences: fights with deaths are scored as training-dummy fights; area and single-target skills, on-kill effects and pack fights are mis-ranked;
once all monsters are dead the round count turns into own turns. In the game overkill is not counted (B024).
Speed value is affected too: in one test (Sorcerer, boss stages) Speed x1.1 to x6 added 0% damage, because the bosses die and the round then counts only your turns.
Events whose boss cannot die (Crucible) are not affected. This also corrects `unified_engine_features.md` ("dead enemies leave the fight: yes").

Not fixed: it changes every grid number and needs a decision on what a fight should score (damage up to the kill, turns to kill, or both).

### C. Monster skills and fixed damage are pinned to one level (from code and CF001)
Every player skill's flat damage uses curve 1801 at slot level 38 (`export_data.py`), whatever the island. CF001 measured that this is too low.

## 4. "One character" problem (checked)
- The grid engine's player is one Mage sheet: level 45, rank scale 0.7, one account's stats.
- Other classes are that sheet times class percentages; monsters are rescaled to the average class.
- "Island" in `sets_search` changes the skill pool (class rank) only. Player level, rank, flat stats and monsters stay the same.
- Gear page: example bag with random lines, fixed "usual share" multipliers (2.0 / 1.75 / 1.6 / 1.7) for everything that is not gear; targets measured for the Archmage on Aqualis only.

So "measurements for other classes and islands" cannot be produced by changing a label: it needs a character per class and island built from tables, and that island's monsters.
The pieces for the monsters exist (`export_stage.py`, another session, uncommitted, 9 stage files so far).

## 5. Coverage

### Class skills
`skill_coverage.md`: Sorcerer and Duelist 107 of 107; Knight 105 and Sage 106 with the rest acting only with the pretend teammate. All four base-to-rank-8 lines have a row for every class skill in the release (checked).
- "Works" means the in-game text is computed, not that it matches the game. The Sorcerer line has had no one-by-one test fights (the note says so).
- Rank 9 (48 skills): no rows, held back by the release gate.
- Not covered by the note: 7 skills listed only in `FightUsedSkills` (10133, 10185, 10187, 10270-10273) have no row. Whether they need one is unchecked.
- Rows still carry 129 values marked `assumed` and 190 `hand`.
- Flat points of later-group skills and Charms are assumed on the first group's curve.

### Other systems

| System | Grid engine | Timeline engine (planner) |
|---|---|---|
| Positions, areas, movement | yes | no |
| Relic effects | **missing** | partly |
| Gear stats | only as a finished stat sheet | stat sheet |
| Gear set effects | **missing** in the engine; `set_worth.mjs` fakes the five 4-pieces as extra Charms on a modified copy of the engine that is not in the repo | partly |
| Gems | stat sheet only | stat sheet only |
| Fantomon (pet) assist | **partly**: one (Kels), rank and element by hand | partly |
| Companions | **missing** (a pretend teammate, assumed) | partly |
| Several players, PvP | arena damage flag only, no opposing player | yes, without a grid |
| Waves | **missing** (first wave only) | yes |
| Player-turn limit by stage | **missing** | **missing** |
| Element damage swing (DG005, x0.8 to x1.2) | **missing** | **missing** |
| Summons | hand-made units for class summons | partly |

### Monster mechanics
- Test stages: simple monster skills (20 rows) cast in slot order (AI001), stances and knockback built (SW022). Not every monster status reaches the player.
- Stage files with arena behaviour: best monster model so far; matches 57% of recorded dungeon choices (DG001).
- Resilience bar: modelled from tables with assumed rate and order; unverified.
- Planner: each monster skill is **one hit on one target at rank 1** (`planner/combat.rs`, checked), so every area attack, status and monster mechanic is missing from the gates that drive the plan.

### Modes

| Mode | State |
|---|---|
| Region and boss fights | grid: test stages only; planner: thin monsters |
| Crucible, Starfrost, Conquest, Tyrant, Invasion | grid, hand-built event stages; CF001 and CF003 show level errors (fixed damage, summon level) |
| Dungeon | arena-behaviour rooms, partly; not used by any rating |
| Arena / PvP | no grid PvP; `arena` flag only scales damage; three different late-fight damage rules across engines |
| Arena vote (monsters) | `royale.rs`, checked against captures in other sessions; not rechecked here |

## 6. Disagreements with tables or measurements (from facts.md, not remeasured)
- CF001: fixed-attack level 38 wrong; an unexplained few percent per player.
- CF003: Stonechief summon has level 59 and 70% of caster ATK; the engine gives summons the player's level.
- B023: the older grid model was about 28% low on a measured Battle Test. **No current engine has been re-run against B023-B030**, the best end-to-end check available.
- DG001: monster target choice 57% on dungeon rooms.
- PL059: planner Power about a sixth low at one point, about 9% after PL066.
- RR001: rankings older than the unified engine are provisional, Speed relics unreliable (PL122).

## 7. Never checked against the game
Total damage or turns to kill of the rules engine; almost every skill row (timing, stacking, proc order, buff duration); enemy debuff chance; resilience bar; set effects; pet assist; class stat multipliers; all Knight, Duelist and Sage behaviour.

## 8. Derived data that is stale or not reproducible
- `skills_rate.json`: 23 Dec 22:56, before SW017-SW026.
- `relics_modes.json` (feeds planner relic picks) is made with `sim_port/web/sxs_sim.wasm` from 23 Dec, older than the current `battle.rs`.
- `pets_data.json` 22 Dec, `class_tier_list.md` and `arena_skill_tiers.md` 21 Dec, `tier_list` outputs 19-20 Dec.
- `set_worth.json` and the gear page depend on scratch-folder copies of the rules and engine.
- `sxs_sim.json` 17 Dec, `sxs_sim_scen.json` 18 Dec (player and monsters not refreshed since).

## 9. Fixes, in order

Before any gear measurement or skill-book pass:
1. **Dead monsters leave the fight** (both copies), and decide the score for a fight that can be won. Small code, changes every number.
2. **One round rule chosen by the stage** (fight-wide unless the stage has a player-turn limit), as the default in JavaScript too; make `test_search` green.
3. **Commit the engine sources and the measuring scripts' engine changes** (your go), so results can be reproduced. Put the Repulsion line in the engine.
4. **Character from tables per class and island**: level, rank, rank scale, class stats, slot level for flat damage, island monsters (finish `export_stage.py`).
5. **Calibrate**: re-run B023-B030, CF001 and one recorded fight per class line. Without this, 1-4 only make the model consistent.

Then rerun: `sets`, `skills_rate`, `skills_mine`, `stat_worth`, `spread`, `set_worth`, `line_worth_events`.

Before rankings and planner gates (the unified-engine work list, `unified_engine_worklist.md`):
6. Relic and gear set effects, element damage swing, waves on the grid.
7. Real monsters for the planner; move it to the grid engine.
8. Companions, pets, PvP on the grid.
9. Move the hub scripts to Rust, retire the JavaScript copy, then the timeline engine and `lib.rs`.
10. Rerun all rankings (RR001).

Steps 1-5 do not need the whole unified engine and would make the gear page and skill book trustworthy to "model estimate, checked against a few fights".
