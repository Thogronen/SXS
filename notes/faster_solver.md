# Faster solver (being tested, not the real planner yet)

Started 2027-01-01. Two things:

**Quicker strength answers** (`planner/fast.rs`, `badges.rs`). 477,724 answers identical to the old engine's.
Questions 1.65 to 2 times as fast; a whole solver step on 214 days 100 s -> 92 s, same plan to the byte.

**The plan in stretches of days** (`planner/yplay/small.rs`, `many` in `bin/year_plan.rs`). Every step cuts the days into
stretches (50 days works best so far) that are solved side by side with everything outside them frozen; the edges move every step.
Each stretch is replayed, and added only for as long as the whole plan gets stronger.

    year_plan.exe many <model> <plan> <out> <threads> <solvers> <steps> 50 2 10000 <seconds>

## Found so far (score: mean log strength, 0.01 = about 1%)
| Test | Full problem | Stretches |
|---|---|---|
| 214 days from plan_214 (18.8770) | 18.8939 after 217 s | 18.9053 after 96 s, 18.9175 after about 5 min |
| From there, does the full problem find more? | +0.0003 | |
| Gear 40 days late (18.768) | 18.9092, 231 s | 18.9110, 173 s |
| Pets 40 days late (18.793) | 18.8957, 244 s | 18.9059, 171 s |
| Relic levels 40 days late (18.259) | 18.6986, 257 s | 18.7580, 188 s |
| 719 days, one step (22.7254) | 22.7296, 1643 s (2 threads for the questions, other work beside it) | 22.7278, 88 s |

What did not work: leaving out rules or stock rows that had no price (the promise explodes), and freezing choices over the whole timeline (hardly quicker).

## Open
1. Memory: on 719 days it grows to 9 GB after the first step and was stopped by the 2.5 GB guard in the second. Probably the
   relic answers each thread keeps (`HELD`, `KEPT`). **Run 719 days only with a memory guard until this is fixed.**
2. Several steps on 719 days: how far it gets compared with full steps, above all in seasons 3 and 4.
3. Promises: the solver promises about ten times what the replay delivers. Find which stage loses it: the levels, the rounding or the replay.
4. Before it goes into the real planner: take out the `SPENT` timers and the measuring modes, and run the Rust tests.
