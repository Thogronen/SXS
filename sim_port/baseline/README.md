# Baseline: what the engines answered before the unified engine

A record of current answers on a fixed set of builds, so a later move can be compared and every difference explained.
**It is not a test of correctness**: none of these engines is verified against the game.

```powershell
.\sim_port\baseline\run.ps1                                                  # frozen copy: should repeat 2026-12-24\results
.\sim_port\baseline\run.ps1 -Root C:\Github\SXS -Out sim_port\baseline\new   # live engines and live data
.\sim_port\baseline\run.ps1 -Sections speed                                  # one section only
```

- `harness\main.rs` calls only public functions of the `sxs_sim` library. Builds go to `%TEMP%\sxs-baseline`; nothing is written into the source tree.
- `2026-12-24\snapshot\` is the source and the input data as they were when recorded (about 23 MB). The files were untracked in git, so this copy is the only way to rebuild those answers.
- `2026-12-24\results\*.tsv`: one row per build and fight, seed averages.

| File | What |
|---|---|
| `grid_rules_engine` | 8 four-skill builds x 2 Charm sets x every test stage x 12 and 30 turns, PvE and arena rules, 40 seeds |
| `grid_dungeon` | recorded dungeon rooms, plain monsters against arena-behaviour monsters |
| `grid_first_engine` | the same builds on `lib.rs` |
| `timeline_api` | 6 classes x 4 relic sets x named stages, dungeon boss, Fantasia and PvP |
| `timeline_pets` | 6 classes x every pet |
| `timeline_sets` | technique search: sets against region fights |
| `planner_fights` | 5 accounts along a run x every region fight, plus their Power |
| `progression_100_days` | the progression engine's day-by-day run |
| `arena_royale` | monster group pairs, 400 seeds |

## Comparing

Compare two result folders row by row. A difference comes from one of: the engine, the input data, or run-to-run noise.
Run the old engine on the new data (copy the new data files into a copy of the snapshot) to separate the first two.
Run-to-run noise: see "Repeatability" in `notes\unified_engine_worklist.md`.

## Not covered

`region.rs` win-rate checks (they need region data prepared by Python), `badges.rs`, `rules_search.rs` as a whole run
(its fights are the grid rows), and anything in the browser builds.
