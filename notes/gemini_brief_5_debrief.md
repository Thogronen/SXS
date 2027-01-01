# Fifth round: what we built from your last review, and what did we miss?

**Read only, please.** Do not edit or create files, do not build, and do not run anything, not even a short test: this PC goes down under load. Reading code and notes is fine. The one exception is looking things up in the game tables with `python scripts\q.py` (small, read-only queries, see `CLAUDE.md`).

Mark each claim as **proven from code** (file, function, line), **supported by our numbers**, or **guess**. If you need a measurement, describe the smallest one that would settle it and we will run it.

## Our goals, in short

Strong over the whole 618 days (7 seasons), as soon as possible. One plan in which every season counts at once. Everything bought whole. What the calculation promises is what the play must give. Worked out from the game tables, with no hand-written rules. Every run winnable in our battle engine. The full list is at the top of `notes/gemini_brief_4_whole_numbers.md`.

The score is the mean of log Power over all days, so 0.01 is about 1% average Power.

## Your fourth review: what came of it

The full check is in `notes/planner_open_points.md`, "Gemini's fourth answer, checked".

- **Right, and built: gear, skills and relics are sold one slot at a time** (5, 8 and 20 slots a level). The planner bought whole levels. On days 1-113, four steps each from the same plan: 15.1098 with whole levels, 15.1315 by slot, so +2.2% average Power.
- **Right, only in the prototype so far:** the least stock within a day as a floor. With days 1-28 replanned, keeping it turned -0.0137 into +0.0028 over days 1-113 (promised +0.0021). Your version was one day off: the stock carried *into* day d must respect day d's low point.
- **Right, not built yet:** pieces never bought before, and long moves between stretches, get lost in `whole.py`; log(1 + sum of raw gains) fits better than a sum of logs; Power doors, end-of-season grades and offers behind locked tiers are not seen.
- **No gain:** one single HiGHS call instead of our rounds, leaving dishes out, holding badges for new pools, and your speed-ups inside `build`.

## New since then

**1. Slots.** `scripts/year_calc/slots.py` cuts every level into one step a slot. A ladder's level now counts slots: gear level 12 with two pieces at 13 is 62. Changes in `frame.py`, `strength.py`, `systems/*.py`, `yplay.rs`, `strength.rs` and `badges.rs`. Copy from before: `plans/engine_before_slots/`.

**2. A bug we found ourselves.** A relic's Season Level multiplies the relic's own stats, not its set bonus. Our Rust engine multiplied both. Fixed (fact FG167).

**3. Speed.** Copy from before: `plans/engine_before_speed/`.
- Fight files are shared instead of copied for every character (`json.rs` `Shared`, `grid_gate.rs`).
- Kept for the whole program instead of per thread or not at all: `combat.rs` `best_pair`, `strength.rs` `weights`, `refine.rs` `odds` and `cached`. Attack shapes are kept per thread (`rules_engine.rs` `geometries`).
- Refinement curves are computed only as far as needed.
- `year.py` `proven`: dungeon runs are checked only where something is new until nothing moves. Then one last round proves every planned run.

Our checks: six comparisons of the Python and Rust engines are the same, a 618-day playback is the same byte for byte, and the recorded Power and fight answers are the same.

| 618 days | Before | Now |
|---|---|---|
| One playback in Rust | 17.5 s | about 4 s |
| Start of a full run, with fights | 451 s | 128 s |
| One step without dungeon fights | about 650-683 s | 458 s |

## The latest step: still a large gap

One step over 618 days with slots, no dungeon fights, from 18.6374. **This is still the old calculation in `one_plan.py`, which allows parts.** The whole-number method in `plans/whole_calc/` is not in the planner and does not know slots yet.

| Pieces move up to | Promised at full size | Played at 1.0 | 0.8 | 0.6 | 0.4 | Solver | Columns | Left-out columns that would pay |
|---|---|---|---|---|---|---|---|---|
| 14 days | +0.0453 | 18.6148 | 18.6390 | 18.6398 | 18.6348 | 262 s | 528,471 | 228,727 |
| 7 days | +0.0408 | 18.6328 | 18.6334 | 18.6344 | 18.6323 | 163 s | 495,163 | 222,077 |
| 3 days | +0.0365 | 18.6303 | 18.6340 | 18.6336 | 18.6292 | 118 s | 473,800 | 212,991 |

(Promised = the solver's objective divided by 618.)

- The best whole step gives +0.0024, where the same calculation promised +0.0453 at full size.
- Trying it in stretches of 14 days (`in_parts`): 52 of 267 pieces gain by themselves. Together they reach **18.6495, +0.0121**. So most of the gain comes from the sorting afterwards, not from the calculation being right.
- HiGHS ends with status **"Unknown"** in all three, far inside its time limit. It runs the interior point method without crossover, at tolerance 1e-5. We have not looked into how far its answer and prices are off.
- `grow` is called with `rounds=1`. So the columns in the last column of the table are not solved for in that step. Up to 40,000 of them are let in for the next one.
- Time: solver 262 s, piece by piece 130 s, playing the suggestions 55 s, the rest 11 s. The three widths run side by side with 2 threads each. Least free memory: 3.1 GB of 31.

## What we ask

**1. What did we miss?** This is the main question. Given the goals, the game tables and the code as it is now, what costs the most Power that is not on any of our lists? Look for things the plan never considers, income we do not count, and steps that are cheaper than we think, like the slots were. Our lists: `notes/planner_open_points.md` and the FG facts in `notes/facts.md`.

**2. Are there other places where the game sells or gives something in smaller steps, or in another order, than we model?** The slots came from exactly that. Please go through `systems/*.py` against the tables (`python scripts\q.py table <name>` or `sql "select ..."`), and quote the rows you rely on. Say per system: right, wrong, or cannot tell.

**3. Did the slots break anything?** Please check in particular:
- `chunks` in `one_plan.py`: a day's purchases are still cut into pieces of at most 20 steps. That was 20 levels and is now 20 slots, which is one relic level but four gear levels. Does a piece of several slots bring back the old problem?
- Anything that still reads a ladder's level as whole levels: conditions, doors, factors, grades, `need` in `build`, prices shown to the player.
- The one shared order of slots. Below Elite the Off-Hand is not worn, but its levels must still be bought before the next gear level opens.

**4. Can a remembered answer be wrong?** For each of the kept tables above: is everything the answer depends on in its key? We know that `refine.rs` `cached` rounds its weights and leaves the costs out of the key. There is only one cost table, so we believe that is safe.

**5. Is the "new only" dungeon check safe?** In `proven`, can a run that was won earlier become lost in a later round and slip through, or can the loop swing back and forth without ending?

**6. What should we do about the gap first?** Choose one and say why:
- a) put the whole-number method in the planner, with slots;
- b) repair the old calculation: the "Unknown" status, the left-out columns, worths that add up too high;
- c) give up the single large problem, and build many small changes that the 4-second playback judges directly, since playback is now much cheaper and the sorting already brings most of the gain.

For c: how would you choose the small changes from the prices, so that it does not become a random search?

**7. Where is the next large gain in time?** The solver is now 57% of a step. Is there a cheaper way to the same prices at this size, for example fewer rows, days grouped further away, or starting from the last step's answer?

## How to answer

Start with the **three things you think we missed**, in order of expected Power. For each: the expected gain and how sure you are, where it is in the tables or code, and the smallest test that would prove you wrong. Then answer the seven questions. If you were wrong about something last time, or think we judged one of your points wrongly, say so plainly.
