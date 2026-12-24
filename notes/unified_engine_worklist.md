# Unified engine: speed, baseline, work list, questions (2026-12-24)

Companions: `unified_engine_contract.md`, `unified_engine_features.md`. Recorded answers and harness: `sim_port/baseline/`.

## Speed [measured]

One thread, release build, best of 3, on this PC while other sessions were open. Frozen copy of the source of 2026-12-24 14:25. Full table: `sim_port/baseline/2026-12-24/results/speed.tsv`.

| Fight | Grid, one fight | Timeline, one fight | Grid is slower by |
|---|---|---|---|
| Golem boss, 12 rounds | 380 µs | 112 µs | 3.4x |
| Geocrusher boss, 12 rounds | 301 µs | 98 µs | 3.1x |
| Packs (grid 10-19 monsters; timeline 2-3, so not the same fight) | 230-800 µs | 40-92 µs | about 3-10x |

The two engines run their own stage data and player stats, so this compares cost per fight, not like for like.
Others: first engine 450-1,900 µs (slower than the grid engine); arena engine, monsters against monsters, 8-46 ms.

**Progression engine [measured]:** a 100-day run takes about 17 s, of which 2.1 s is fights: about 3,400 fight calls, 20,500 seeded fights (about 100 µs each).
**Projection [assumed]:** at 300-800 µs a grid fight the same run spends 6-16 s in fights, so roughly 21-31 s in all. Acceptable without a quick estimate mode. The searches (`tsearch`, `badges`) run many more fights and were not measured as whole runs.

## Baseline [measured]

- Repeats exactly over three runs: `grid_rules_engine`, `grid_first_engine`, `timeline_api`, `timeline_pets`, `timeline_sets`, `planner_fights`.
- **The progression run does not repeat.** Identical for days 1-62, then small differences from day 63; day-100 Power 3,644,312 to 3,650,576 (0.2%), level, rank and regions cleared the same. Cause not found (assumed: order of hash-map iteration). Fix before using it to judge the move.
- `grid_dungeon` and `arena_royale` were recorded once; their repeatability was not checked. With the default character the dungeon rooms mostly end in death, so those rows say little.

## Found on the way (not fixed; no existing file was edited)

1. The progression engine's fight cache key (`walk::fight_win`) leaves out which gear is worn; the Power cache includes it. A gear change can reuse an old win chance. [code]
2. The progression engine's fights use single-hit, single-target monsters, one Mage kit and no relic or gear procs. [code]
3. No engine handles the "your own turns" round limit that 801 stages use (RT001). [code]
4. A grid `Scratch` reused on a second data file crashes. [measured]
5. The engine sources in `sim_port/rust` are untracked in git (only `api.rs` is tracked). [measured]
6. While this was recorded, another session's half-saved edit left the crate not compiling for a few minutes. [measured]

## Work list, in order

| # | Work | Depends on | Done when |
|---|---|---|---|
| 0 | Commit the engine sources; fix the progression run's drift | your yes (commit) | two identical progression runs give identical files |
| 1 | Write the contract's types (`Fight`, `Unit`, `Result`); wrap the grid engine in them without changing behaviour; split `rules_engine.rs` into modules | 0, and the current sessions on grid and arena finishing | baseline grid rows unchanged |
| 2 | `rules_search` uses the new request | 1 | its results unchanged |
| 3 | One account-to-unit builder (class, gear, relics, sets, pets, companions, skills, Charms) | 1 (types only) | stats match today's three builders, differences listed |
| 4 | One monster behaviour (grid's own and arena's); add the own-turns limit; one round rule | 1 | differences on grid and arena rows explained |
| 5 | Measurement modes: unkillable units, fixed-round damage, expected values | 1 | pet rows can be reproduced or differences explained |
| 6 | What the grid lacks: waves, power gap both ways, relic and gear set effects | 1 | region and planner fights can be expressed |
| 7 | Full monster and stage data for the grid for every stage callers use, exported by Rust | 1 | no caller needs a thin stand-in monster |
| 8 | Several players: companions, partners, PvP, pet team skills | 6 | `timeline_api` PvP and pet rows compared |
| 9 | Speed: batch across threads, reuse per-build tables, profile | 1, then ongoing | searches no slower than the user accepts |
| 10 | Move `region`, then `planner/combat` and the progression engine | 3, 6, 7 | planner fights and 100-day run compared and explained |
| 11 | Move `api.rs`, `tsearch`, `pets`, `badges`; one browser export | 3, 8, 9 | pages keep their request shapes |
| 12 | Arena program on the shared engine | 4 | replays against captures no worse |
| 13 | Retire the first engine, then the timeline engine and the JS and Python copies | all above, and your yes to delete | nothing calls them |
| V | Check against recorded game fights (runs alongside everything) | recordings | each disputed rule has a recorded fight that decides it |

**Can run side by side** after item 1: items 3; 4 with 12; 7 (with the other Python exporters); 5, 6 and 8 if they land in separate modules from the split; V. Without the split, everything that touches `rules_engine.rs` goes one at a time.
Items 2, 10, 11 and 13 follow their dependencies.

## Questions for you

1. **May the engine sources be committed before work starts?** Without that there is no history and no way back, and several sessions edit the same files.
2. **Will you record a few fights when we list them?** When old and new engines disagree, only a recorded game fight says which is right.

Not needed yet: whether a quick estimate mode is acceptable (only if the searches prove too slow), and deleting old engines (item 13).
