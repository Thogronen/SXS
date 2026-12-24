# Review of HANDOFF_2026_12_21.md (checked 2026-12-21)

Method: files and timestamps, grep of the code, `node test_parity.mjs`, `sim_port\check_battle.ps1 --quick`, `python scripts\q.py` spot checks. No `cargo build` was run: `battle_cli.exe` (00:46) is newer than the changed sources (00:45), and the quick parity run uses that build. Nothing was verified in game.

## 1. Claims

| Item | State | Evidence |
|---|---|---|
| `engine_rules.mjs` `opts.arena` | verified | `arena: !!opts.arena` at line 68. 0.2x damage (lines 560, 718), 0.3334x infliction (591, 701, 710), Swift Resolution heal/shield -20% per turn from turn 12 (736, 751) |
| Parity 540/540 | verified | `node test_parity.mjs`: 540 fights, 540 bit-identical, 0 differ |
| `arena_tier_diff.mjs` -> `notes\arena_skill_tiers.md` | verified | Both exist (00:10). The note lists Sorcerer builds with standard vs arena damage (~27-30% ratio). Not re-run |
| Summon gap in `engine_rules.mjs` | not re-checked | Stated in the note header of `arena_skill_tiers.md` as well |
| `battle.rs` arena (`Rules.arena`, `arena_turn`, 0.2x, summon 0.6x, 0.3334x, turn 12+) | verified | Lines 104-105, 303-318, 428, 451 (pet hit x3 = 0.6 total), 461, 593, 788 |
| `pets.rs` `pvp = matches!(sp, Spec::Pvp{..})` | verified | `pets.rs:105` |
| `api.rs` petrun takes `arena` | verified | `api.rs:83-91` (arena restored afterwards). The `{opp: "<Class>"}` spec was not traced |
| Rust parity after the edit | verified | `check_battle.ps1 --quick`: all green (558/558 fights, 1050/1050 pet runs, 534/534 search, WASM 270/270 and 936/936, RustGame 51/51, xfx 40/40). The 69/69 region check also passed |
| `scripts\pet_scenarios.py` -> `data\pet_scenarios.csv`, `notes\pet_scenarios.md` | verified, but see section 2 | 4 classes (Mage, Sorcerer, Sage, Warrior) x 4 scenarios x 9 pets, 36 rows per class. Files created 00:46 |
| `dump_equip_suits.py` and `equip_suits` outputs | verified | CSV and md exist. 64 rows in TbEquipSuitInfo. The script was not re-run (it would overwrite) |
| `dump_equip_attributes.py` and outputs | verified (partly) | CSV and md exist. 25 sockets in TbEquipInlaySiteInfo. 253 attribute rows not re-counted |
| `dump_pet_potential_grid.py` and outputs | verified (partly) | 127 rows in TbPetPotentialInfo, Blue max Lv 7, Purple/Orange/Gold max Lv 40. Shard sums not re-added |
| `cart_priority.py` -> csv, md | verified | 3,024 rows in TbHangUpUpgradeMaterialInfo; furniture level 1 = 1.0, level 2 = 1.1, level 433 = 53.38 |
| `data\loose_configs\` (11 files) | verified | 11 files present. `avg_skill_rank_scale.csv` has rank 7 = 7200, rank 17 = 4550 |
| Facts AR001, LC001, EQ001, PT048 | verified | In `notes\facts.md` lines 570-573 |
| `table_coverage.md`: 620 tables | unverified | The file is dated 12-16, so it predates the "462 untouched" count. Its Battle and Arena rows still list `TbBattleRoyale*` and the five `TbArena*` tables, so section 4 item 4 fits |
| Equip suits "36 sets" vs "64 sets" | minor mismatch | 64 rows in TbEquipSuitInfo, 36 distinct SuitId in TbEquipInfo. The handoff says "All 64 sets"; only 36 are on gear |
| "Rebuilt cleanly via cargo build" | plausible | Binary is newer than its sources; the build itself was not re-run |
| Not in the git index | note | `sim_port\rules\`, `battle.rs`, `pets.rs` and `pet_scenarios.py` are untracked (canopy commits only some files) |

## 2. Open tasks (handoff section 4)

| Task | What is really left | Overlap or conflict | Files it touches |
|---|---|---|---|
| 1. `upgrade_steps` + `daily_income` in `strategy_tables.py` | Both tables do not exist anywhere. Raw inputs exist (`pet_potential.csv`, `pet_ability_summary.csv`, `equip_attributes.csv`, `cart_priority.csv`, TbHangUp*, shop tables). Much of this is already covered elsewhere | `strategy_tables.py` already builds commission_groups/series/regions/partners, kingdom_* tables, player_state, commission_targets, and views commission_daily, shop_level_now and shop_next_buys. Do not rewrite it. Put new tables in a separate script (for example `scripts\upgrade_tables.py`) called from `build_db.py`. Overlaps: `notes\skills_upgrades.md`, `notes\dawnium_income.md`, the flow web, and the upgrade-order and income to-dos in memory. The hub (`notes\hub_plan.md`) and the planner (`notes\planner_run.md`) are separate sessions. `player_state` is an input table, so income must not ask the user for personal numbers | new `scripts\upgrade_tables.py`; one line in `scripts\build_db.py` (shared, edit last) |
| 2a. Equip suits into the gear optimizer | Data is in `data\equip_suits.csv`. The optimizer and battle sim do not read it. The old to-do (section D) lists gear set bonuses as open | Rust `game.rs`/`battle.rs` and the JS engine share the exported rules, so each change needs the parity run. Relic-values session works on `engine\relic_values.mjs` and `web\compute.js` | `scripts\engine_data.py` or equivalent export, `engine\build.js`, `sim_port\rust\src\game.rs` |
| 2b. Grid summon simulation in `engine_rules.mjs` | Not started. `me.unsupported++` is still the only handling. 66 summon skills are affected | Changes outputs of `tier_list.mjs`, so the 540 parity baseline (non-summon) must stay identical and new cases added. The tier list is still waiting on real skill ranks and Sage/Warrior | `sim_port\rules\engine_rules.mjs`, `test_parity.mjs`, `arena_tier_diff.mjs` |
| 3. 14-pet scenario table | Handoff count is stale. `sim_port\data\pets.json` now has 19 pets: the 9 in `companions.PETS`, 5 named in the handoff, plus Aegiswing, Pandarial, Luminarch Steed, Cabbage Dog and Prismora. `pet_scenarios.py` scores only the 9. Also: `pets.json` is dated 12-20 18:48, before the Herbote fix, so the scenario numbers for Herbote (49.35 packs) need a re-check that the Rust petrun reads the every-turn-below-80% rule (`on: low_hp, below: 0.8` is in pets.json, so it looks right) | `scripts\pet_model.py` and `notes\pets.md` (PT047 to PT047f, per-region sheet) now give pet numbers by region; `pet_scenarios.py` still uses one fixed baseline (Lv 50, skill Lv 38). Decide whether it stays a quick static view or reads the per-region sheet | `scripts\pet_scenarios.py`, `data\pet_scenarios.csv`, `notes\pet_scenarios.md` |
| 4. TbBattleRoyale* (10 tables per coverage) and TbArena* (5 tables) | Unanalysed per `decipher_status.md` (item 22: "BattleRoyale (10, unread)"). The handoff says 9 tables, coverage says 10 | None found. Arena buff values already in AR001 | new `notes\arena_battleroyale.md`; `notes\facts.md` (append only) |

## 3. Conflicts with other sessions

- **Pet model**: the handoff predates Herbote every turn below 80% (PT047/PT047b), the per-region pet sheet (PT047d) and the assumption note PT047f. `pet_scenarios.md` states none of them; its tier letters are a fixed-baseline view and could disagree with `notes\pets.md`.
- **Regions**: `notes\region_scaling_status.md` says the late-region fights still show the character far behind (island 7: kill time 4,300 vs survival 104) because skill rank is fixed. Arena is unaffected, but any new "region" scenario would hit the same problem.
- **Engines**: `sim_port\rust\src\api.rs` and `game.rs` were also touched by the Herbote fix and the region work (api.rs shows as modified). Two sessions editing the same Rust files need one parity run each and must not both run `cargo build` at the same time.
- **Doc drift**: the handoff states 11 loose configs and 253 attributes; both fit. It does not say that `table_coverage.md` is still dated 12-16.

## 4. What needs work (prioritised, one session each)

1. **Refresh `pet_scenarios` for the current pet model** (small). Add the remaining 10 pets (5 named + 5 extra in `pets.json`), re-run after confirming the Rust build uses the current Herbote rule, add a line in the note on assumptions (PT047f). Files: `scripts\pet_scenarios.py`, `data\pet_scenarios.csv`, `notes\pet_scenarios.md`. Independent of the rest.
2. **Upgrade-steps and daily-income tables** (medium). New script `scripts\upgrade_tables.py` only; reads `data\pet_potential.csv`, `pet_ability_summary.csv`, `equip_attributes.csv`, `cart_priority.csv` and the flow-web inputs; no edits to `strategy_tables.py`. Then one line in `build_db.py` at the end. Check first with `notes\skills_upgrades.md` and `notes\dawnium_income.md` so nothing is duplicated.
3. **Equip suits into the gear model** (medium). Export suits to the engine data and apply 2pc/4pc stats in Rust and JS; extend the parity cases. Files: engine export script, `engine\build.js`, `sim_port\rust\src\game.rs`. Must not run in parallel with any other Rust-engine session.
4. **Grid summon simulation** (large). `sim_port\rules\engine_rules.mjs` plus new parity cases. Run after item 3 only if both change the same fight code; otherwise independent. Re-run `arena_tier_diff.mjs` afterwards.
5. **BattleRoyale and Arena tables** (medium, read-only). One note, append findings to `facts.md`. Independent.
6. **Housekeeping** (small): fix "64 sets" to "64 rows, 36 on gear" in `facts.md` EQ001 and the handoff; refresh `table_coverage.md`; mention the 19-pet count in `HANDOFF_2026_12_21.md`. Files: `notes\facts.md`, `notes\table_coverage.md`. Touches shared files, so do it last.

Parallel groups: (1), (2) and (5) touch disjoint files and can run together. (3) and (4) both go through the engine and parity files; do them one after the other.
