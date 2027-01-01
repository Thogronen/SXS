# Third round: test results, one design, one inventory

Read only, please: do not edit any file, do not rebuild, and do not start `year.py` or `year_plan.exe`. **`scripts/year_calc/one_plan.py` is being edited while you read**, to build in the fixes under "What we are building now". Quote functions by name as well as by line.

Mark each claim as **proven from code** (file, function, line), **supported by our numbers**, or **guess**.

## What we tested from your second answer

One step at reach 14 on season 2's plan (days 47-315), from the plan where the method was stuck a second time (score 17.60960; 0.01 is about 1% average Power). Everything is played in the simulator. Each row adds to the row above, except where it says otherwise. All rows have delaying allowed and the pieces of a ladder summed.

| Added | LP predicts | 100% step | 60% step | 10% step |
|---|---|---|---|---|
| Round to the nearest level instead of down | +0.0342 | +0.0090 | +0.0016 | -0.0045 |
| Pieces not yet bought also limited by `reach` | +0.0337 | +0.0096 | +0.0080 | +0.0012 |
| Rows that keep near Power doors open (48 evenings) | +0.0337 | +0.0095 | +0.0080 | not run |
| Offers with `versions` and automatic conversions allowed on every day (without the door rows) | **+0.0505** | **+0.0231** | +0.0173 | not run |

- **Rounding cliff: you were right.**
- **`versions` lock-out: right, and the biggest find so far.** But the gain is mostly the General Shop (offers that exist once per rank; Raw Ore packs 329 -> 655), not the Daily Dungeons (1058 -> 1064 runs).
- **Door rows: no difference here.** We leave them out for now.
- **Astral Pact taken too late: wrong.** It costs Primostars, which are paid out at the end of a season. The market sales you named already happen on every one of the 269 days.
- The fights of these test plans have not been checked yet.
- Not tested yet: your relic ticket ladders, statue multipliers and XP, prayers before a class tutor day, and the key of `c.cleared`.

## What we are building now

1. `grow`: every move starts in the problem, also those with worth <= 0.
2. `plan`: pieces of a ladder are summed, then rounded to the nearest level.
3. `build`: for a piece not yet bought, the days it may be bought are limited by `reach`, counted back from the last day it can be bought.
4. `build`: on a day without any use of an offer that has `versions`, the best version open that day is offered. Its columns and those of the automatic evening conversions start in the problem.

## Task 1. Design the relic ticket ladders, in enough detail to build

You proposed one ladder per (relic pool, rank) with `alone=False`, so that Power no longer depends on the buying route. It touches the Python reference, the Rust replay and the LP, so we want the design settled first. Relevant code: `draw`, `with_levels` and `ask` in `sim_port/rust/src/planner/yplay.rs`; `plan_choose` and `plan_stats` in `sim_port/rust/src/badges.rs`; the relic part of `scripts/year_calc/strength.py`; `_alone`, `pools` and `play` in `scripts/year_calc/frame.py`; `write_model` in `scripts/year_calc/search.py`.

Please answer:
- What exactly is one step of the ladder (how many tickets, which pool, which rank or island), and how many steps does that make over 618 days?
- **What does the player really decide, and when?** In the game, tickets can be kept, a draw cannot be undone, and new islands add relics to the pool. The design may not give the player a redraw they do not have.
- Expected Power of a step: a table made beforehand, or worked out during play? Expected stats are not expected Power, so say where the averaging happens and how large the error could be.
- Which relics are equipped depends on what else has been drawn. How does a ladder with one worth per step deal with that?
- How do we get the nine-in-ten plan (bad luck) from the same design?
- Which functions change, what is saved in the state, and what becomes unnecessary?
- How do we prove the Python reference and Rust still give exactly the same Power?
- Is there a smaller change that removes most of the route effect? For example, working out all draws again from the total tickets per pool and rank. Compare its gain and its risk with the full design.

## Task 2. A complete inventory of what can never be chosen

The two biggest finds were options the solver was never allowed to pick. We want the whole list, not examples. Go through every filter, `continue`, bound, cap, starting set and fixed value in:

- `one_plan.py`: `chunks`, `build`, `grow`, `plan`, `in_order`, `as_played`
- `frame.py`: where uses and ladders are created, where they are dropped, and in `play`
- `search.py`: `write_model`
- `yplay.rs` and `year_plan.rs`: where a planned use is refused, reduced or replaced

For each one: where it is, what it leaves out, whether that is a rule of the game or a shortcut of ours, whether the option can still come in some other way, and how much it could matter. Known already, no need to repeat: the four points above, and that rank and region moves are not in the LP. For those two, tell us how you would add them.

## Task 3. Where the other half of the promise goes

The LP now predicts +0.0505 and the replay gives +0.0231. Give the smallest set of experiments that divides the missing 0.027 over its causes. For each: what to change or hold fixed, what outcome points to which cause, and how to avoid counting an interaction twice. We can replay a plan in seconds; an LP solve takes about 100 seconds.

## Task 4. Income the planner does not know

Compare what the game tables offer a free player with what the planner has as a use or as income. Use `python scripts/q.py` on `data/sxs.db` (see `CLAUDE.md`), not the raw files. Look for repeating or one-time sources of Dawnium, Rolla, Raw Ore, Battle Essence, Chrono Sand, relic tickets, pet and companion items and XP that are missing, or that are in the planner with another amount, limit or unlock. `notes/facts.md` says what is already known to be missing. Give the table and row for each, and say if an entry might be unreleased or unused.

## The answer we would like

1. Corrections to your second answer.
2. Task 1 as a design we can build from, with your own strongest argument against it.
3. Task 2 as one table, largest expected effect first.
4. Task 3 as a short list of experiments.
5. Task 4 as one table.

If it is too much for one answer, do them in this order: 2, 1, 3, 4.
