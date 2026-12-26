# Unified fight engine: scout before building (2026-12-25)

Read-only survey. No engine code changed, nothing committed. Replaces the 2026-12-24 `unified_engine*.md` drafts where they disagree.
Marks: **[code]** read in source or decompiled game code, **[table]** read from the game tables, **[run]** run today, **[fact]** from `facts.md`, **[inferred]**, **[not checked]**.

Two sessions were working in the checkout: `royale.rs` and `royale_export.py` have uncommitted edits (arena movement); the planner had no uncommitted edit yet (resource valuing, `notes/resources.md` is new). Recheck lines in those files.

## Short answer

Not ready to build on the drafts as written. The list of what a fight depends on was incomplete: stage-wide battle rules, parts of the game's damage code, several-unit mechanics and PvP skill scaling are missing from the drafts, from the engines, or both. Most of the gap can be closed from tables and game code. A few recorded fights and five decisions are needed.

## 1. Engines today

| Engine | What it does | Who calls it [code] | Changed since the drafts |
|---|---|---|---|
| **Grid** `rules/engine_rules.mjs` + copy `rust/src/rules_engine.rs` | one player (plus summons) against monsters on a floor; Techniques and Charms are data rows | JS copy: all hub scripts (`sets_search`, `skill_rate`, `skill_mine`, `set_worth`, `spread`, `stat_worth`, `line_worth*`, `crucible_pick`, `sets_review`), `tier_list.mjs`, `sim_class_kits`, arena skill tiers. Rust: `rules_search`, `rules_stage`, `rules_dungeon`, WASM | dead monsters leave (EA001 fixed); stage picks the round rule (EA002); clear-time tie-breaker (TK002); flat damage on the sub-rank curve and monsters' Pro Skill reduce (SL003, SL004); class-rank filter (SL005); monster buffs, shields, summons work in arena-behaviour mode (DG008) |
| **Timeline** `rust/src/battle.rs` (+ `scripts/battle_sim.py`, `engine/core.js`) | turn order without positions; several units, PvP, waves, pets, relic effects | planner (`planner/combat.rs`), web build (`api.rs`), `region`, `pets`, `tsearch`, `badges`, relic and pet tier scripts | round rule follows RT003; otherwise as drafted |
| **Arena** `rust/src/royale.rs` | monster group against monster group | `royale` program; monster behaviour for grid stage files | movement, aim priority from tables, ground bombs, start squares (AR029-AR042). Still being edited |
| **First** `rust/src/lib.rs` (+ `js/engine.mjs`, `scripts/grid_sim.py`) | five test stages | `search.rs`, `main.rs`, `wasm.rs` test page | nothing; retire |

Run today [run]: `cargo test --release` 39 passed, 2 ignored; `test_all`, `test_kit`, `test_mech`, `test_surv`, `test_scen`, `test_break`, `test_elem` report all ok (they include Rust/JS identity checks against the existing release binary). Not run: `test_search`, `test_rust_parity`, the timeline parity programs, a 100-day planner run.

Rankings: only islands 0-2 were rerun after the fixes (RR002). Islands 3-7, `stat_worth`, `spread`, `set_worth`, gear targets and class region tiers are stale. Leave them until the new engine (RR001).

## 2. Draft claims that are now wrong or need correcting

| Draft claim | Today |
|---|---|
| "Commit the engine sources first" | done (52ece8a; 48 Rust source files tracked). Generated inputs are still git-ignored: `rules/out*`, `sxs_sim*.json`, `royale_pve/`, `royale.json`, `sxs.db` |
| Baseline in `sim_port/baseline/2026-12-24` | **stale**: taken before the dead-monster, round, fixed-damage and tie-breaker changes. Record a new one. The planner-run drift was not rechecked |
| "Full monster and stage data for the grid" is a big job (item 7) | largely exists: `royale_pve/` covers all 414 monsters that stages use [run]; 240 of 1,399 used variants have an unmodelled part (DG008); `export_stage.py` builds 9,067 of 9,560 stages (DG009). Missing: 2 stat-curve sets for high ranks, server-levelled stages, merging the exporters into one |
| Dead monsters stay, round rule per caller | fixed |
| Fixed damage pinned to level 38 | half fixed: curve now follows sub-rank, but the slot level still defaults to a typed 38 (`extract_rules.py`, `SXS_SLOT`) and sub-rank to Elite I |
| PvP has no table source for x0.2, healing fade, etc. | **wrong**: they are stage statuses, see section 3 |

## 3. Systems the drafts miss or under-state

### 3.1 Stage-wide battle rules (new finding, most important)
`TbStageInfo.Status` points at a set in `TbFightStageStatusInfo` (43 sets): statuses put on players, monsters, factions or professions for the whole fight, some starting after N rounds [table]. The values are in `TbEntityProp`. **No engine reads them** [code: no reference in any exporter]. The link is matched by ids and values, not read from client code [inferred], but it reproduces four hand-set or measured numbers exactly:

| Set | Stages | Rule [table] | Engine today |
|---|---|---|---|
| 1, 2 | Arena, duels, 2v2, 4v4, legion fight | damage -80% (summons -40%), debuff chance -66.66%; after round 12 damage +10% per step, healing and shields -20% | typed x0.2, x0.3334, turn-12 ramp |
| 8 | Battle Royale | max HP -60%, healing -60%, shields -40%; after round 4 damage +20% | typed 0.4, 0.4, 0.2 (AR001, AR002, AR013) |
| 26-28 | Daily Dungeon (1,120 stages) | healing and shields -20% / -55%; after round 8 damage +25% per step | **nowhere** |
| 36, 37 | Legion boss (510), Arrest (159) | player and monster-faction statuses (24691, 26116) | **nowhere**; effect of 26116 not decoded |
| 32, 33, 34, 6 | some Main, Ruin, LegionPlunder | monsters: ATK down / HP up, or the reverse; ATK up | **nowhere** |
| 14, 15, 31 | companion adventures, story fights | NPC +10% damage; scripted one-shot | **nowhere** |

`TbStatusEffectInfo` (175 rows, temporary buffs and debuffs, limited by stage type through `TbStatusEffectScopeInfo`) is also read by no engine. What grants each one was not looked up.

### 3.2 The damage, heal and stat code is the specification
`decompiled/src_Console/Common/BattleFormulaHandler.cs` holds `Damage`, `Cure`, `SuckHp`, `StatusDamage`, `ReboundDamage`, `CalcRepulseDamage`, `CalcTrueDamage`, resilience, summon inherit, `ScaleSrcPropsByPvp`, round interval and skill cooldown, plus every account stat sum (gear, gems, relics and suits, legion library, cooking, extra props) [code]. Not in any engine [code: name search]: ignore-DEF, fixed damage add/vulnerable, flat crit/block resist, pet-skill reduce, final character/summon damage scale, rebound, repulse damage, true damage, PvP prop scale (85 entities differ from 100%). Port this file term by term, with a test that lists every `PropType` it reads.

### 3.3 Other gaps
| System | In tables | Where modelled | Checked in game |
|---|---|---|---|
| Techniques and Charms (released, ranks 1-8) | yes | grid: 352 full, 23 partly, 1 unsure (SW027) | only a few skills (SL003); no Knight, Duelist or Sage fight |
| Player choices (cast order, walking, jumping back before the last cast, B022) | priority lists in `TbGameSettings` | grid, partly; `PriorGameCharacterType`, teammate and big-body priorities missing (as of 21 Dec, not rechecked) | no |
| Monster turns | yes | grid own rules and arena rules: **two behaviours** | arena: 22/24 winners, 78% of cast choices (AR042); walks 38%. Dungeon choices 57% (DG001) |
| Monster damage | yes | grid | median 0.984 of recorded on 374 hits (DG010) |
| Resilience bar | yes | grid only | rate and order assumed |
| Element matchups | yes | grid, arena, timeline | monster to player -0.2 not checked (DG007) |
| Relic effects | yes | timeline; boss bonus `MonsterSpecialProp` only there; **not in grid** | boss bonus yes (CF001) |
| Gear set effects | yes | timeline (some values typed in `game.rs` `apply_suit4_prebattle`); not in grid; `set_worth` uses a scratch copy outside the repo | no |
| Gem, gear line and skill-granting attributes (`TbEquipAttributesPassiveSkillInfo`, 173 rows) | yes | stat sheet only; granted passives not modelled | no |
| Fantomon assist and abilities (`TbPetAbilityInfo`) | yes | timeline; grid one pet (Kels) by hand | no |
| Companions, talents (`TbNpcTalentTreeMapPropInfo`) | yes | timeline; grid has a pretend teammate | no |
| Several players, shared boss, HP layers (`TbMonsterHpPliesInfo`, `TbStagePartInfo*`), join midway, layer and rank offsets (`TbDemonBattlefieldFightRankOffsetDamageInfo`) | yes | **none** | no |
| Waves | yes (68 NormalMaterial stages) | timeline; not grid | no |
| Own-turn limit | yes (801 stages) | grid both copies; not timeline | RT001 table and code |
| Round = average turns | code + recordings | grid, timeline; arena uses time / slowest | RT003-RT006 |
| Power-gap, level, rank suppression | yes | region and grid partly; planner passes no gap (battle_rule_gaps #1) | no |
| Event modifiers (`TbActivityDifficultyChallengeBuffInfo`, activity boss difficulty and prop correction) | yes | none | no |
| Cooking and potions, cure medicine (`UseCureMedicine`) | yes | medicine partly; dish final-damage bonuses none | no |
| Minigames using stages (match-3, quiz, jump, collision skills) | yes | none | probably out of scope (decision) |

### 3.4 Component coverage
Fight entities use 177 component types [run on `fight_entities_current.jsonl`]. Many are plumbing, but no exporter names these effect-like ones: status damage-reduce-absolute, stack change, hit summon, HP increase unit, skill replay, global-round update, apply-to-targets, form switcher, segment damage, voodoo doll, combo, air combo, back to life, rate and cooldown modifiers. A name search is only a proxy. **The completeness guarantee should be a generated ledger**: every component type, `PropType`, stage type and stage status is either handled, or listed as left out with a reason, and a test fails on anything new.

### 3.5 Hard-coding to remove
Typed values found: skill slot level 38 and sub-rank default; `battle.rs` arena multipliers; `royale.rs` `HP_SCALE`/`CURE_SCALE`/`RAMP_PER_ROUND`; suit values in `game.rs`; `rules/hand.json` and `patched_rows.json` (not audited); one Mage character and four-skill kits for planner, pets and relics. Arena readings "fitted to 13 fights" (AR038, AR040) are not table values and should be labelled as such.

## 4. What is missing before building

### A. Can be done now from tables and code
1. Decode the stage status sets and `TbStatusEffectInfo`; confirm the `Status` link in client code or by the values.
2. Term-by-term list of `BattleFormulaHandler` against the grid engine, including PvP prop scaling.
3. The completeness ledger (3.4) as a generator and test.
4. Decode or list the remaining unmodelled monster parts; extract the server-independent stat curves for the high ranks (needs the newer app files if not already pulled).
5. Account-to-unit specification: every system that adds a stat or a passive, with its table and formula.
6. Audit of hand-set rows (`hand.json`, `patched_rows.json`, `extract_rules.py` "assumed" 129 / "hand" 190).
7. A new baseline from current code.

### B. Needs a recorded fight from you (any one of each; no input is sent, you just play)
| # | Fight | Settles |
|---|---|---|
| 1 | Daily Dungeon boss that lasts past 8 rounds | stage-rule link and timing in PvE, party turns |
| 2 | A player-against-player fight (arena or duel) | the -80% rule, PvP prop scale, healing fade |
| 3 | A Legion boss or Arrest fight | statuses 24691 / 26116, own-turn limit, joining midway |
| 4 | Long solo Battle Test with your normal set, Fantomon and relics | your cast order and walking, pet assist, set and relic procs |
| 5 | One fight each as Knight, Duelist, Sage line (your own alts, or another player in a party fight) | nothing of these lines has ever been checked |

Existing recordings already cover Battle Test, one Crucible, a dungeon and the Battle Royale rounds; check them first for 1.

### C. Needs a decision from you
1. **Scope of the first version.** Recommended: solo and party PvE, then PvP, then shared bosses; minigames and scripted story fights left out.
2. **When is it "right"? DECIDED by the user 2026-12-25:** no tolerance band ("we have the numbers. Should be flawless where we can"). Working meaning (mine): with the recorded random outcomes replayed, every hit, heal, shield and turn matches to the number; every mismatch is traced and fixed, never tuned; what cannot be matched is listed with the reason.
3. **Unverified mechanics:** build from the tables and flag the result (recommended), or leave them out until recorded.
4. **Which character do rankings use per island?** Recommended: the planner's own character at that point, so nothing is typed in and you enter nothing.
5. **Old engines:** freeze now (no fixes, only the arena and planner work already running), delete only after your yes.

## 5. Revised work order

"Alone" means no other session edits the listed files meanwhile.

| Step | Work | Files | Side by side with |
|---|---|---|---|
| 0 | Arena movement and resource-valuing sessions finish or commit; freeze old engines; new baseline | `royale.rs`, `royale_export.py`, planner | - |
| 1 | Specification: items A1-A6 (notes and generators only, no engine change) | `notes/`, new scripts | all of A can run side by side |
| 2 | Types (`Fight`, `Unit`, `Result`) in a new crate or module; split `rules_engine.rs` (board, unit, turn loop, formula, effects, monster AI) with identical results | `rules_engine.rs`, `rules_engine/`, `lib.rs` | **alone** |
| 3 | Move player state from the fight onto each unit, so any unit on either side can be a player | turn loop, unit | **alone**. The largest and riskiest step; the drafts put it too late |
| 4a | Damage and heal formula complete | formula module | 4b, 4c, 4d |
| 4b | Stage rules: status sets, waves, limits, power gap, round rule | stage module | 4a, 4c, 4d |
| 4c | One monster behaviour (arena's, plus the grid's resilience bar); Battle Royale runs on it | monster module, `royale.rs`, `royale_export.py` | 4a, 4b, 4d; **clashes with any arena work** |
| 4d | Account-to-unit builder | new module, `planner/model.rs`, `game.rs` | 4a-4c; **clashes with planner work** |
| 5 | Effects on the player: relics, sets, pets, companions, gear passives, cooking | effects module | after 2-3; clashes with 4a on shared hooks |
| 6 | Shared boss, layers, join midway, events | stage and turn modules | after 3 and 4b |
| 7 | Exporters in Rust, one data build per game version, release gate on anything public | `sim_port/builder`, `export_*.py`, `extract_rules.py` | from step 2; **clashes with 4c on the monster exporter** |
| 8 | Move callers: hub scripts, then planner, then web/WASM; retire the JS copy last | hub scripts, `planner/`, `api.rs` | hub scripts and web side by side; planner alone |
| 9 | Rerun all rankings, then add upgrade costs to the stat rankings | data outputs | after 8 |
| V | Check each step against recordings | `sim_port/baseline`, tests | always |

Until step 2 is done, only one session should touch `rules_engine.rs`. The JS copy gets no new features from step 2; anything added to it would have to be built twice.

## 6. Not checked
Timeline-engine features line by line; `decompiled/` beyond the formula handler and stage status; which source grants each `TbStatusEffectInfo` entry; speed since the drafts; whether `export_royale_pve.py` output is current after today's arena edits; web pages.
