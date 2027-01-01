# Second review: our test results on your findings, and what we want checked next

Read only, please: do not edit any file, do not rebuild, and do not start `year.py` or `year_plan.exe`. A long run is using this code right now. If an experiment is needed, describe it and we will run it.

Mark each claim as **proven from code** (with file and line), **supported by our numbers**, or **guess**. Last time some guesses were labelled as certain. If you find you were wrong about something, say so plainly.

## What we tested

We copied season 2's plan at the moment the method got stuck (days 47-315, score 17.60678; 0.01 is about 1% average Power). Reach 14, one step at a time, everything played in the exact simulator. `floor` is today's rounding per piece; `sum` adds the pieces of a ladder up first, and the simulator then floors the total.

| Step fraction and rounding | Today's LP | LP with delaying allowed |
|---|---|---|
| LP's own predicted gain (full step) | +0.0325 | +0.0347 |
| 100%, floor | -0.0026 | -0.0064 |
| 60%, floor | -0.0037 | -0.0007 |
| 100%, sum | -0.0021 | **+0.0027** |
| 60%, sum | -0.0026 | **+0.0028** |
| 30%, sum | -0.0032 | -0.0021 |
| 10%, sum | -0.0034 | -0.0041 |
| 0% | 0.0000 | not run |

We then let the version with both fixes (delays allowed, `sum` rounding, fractions 100% and 60%) run on by itself. It got stuck again after one gain: step 1 17.6096 (best), then 17.6033, 17.6035, 17.6015 and 17.5983 at reach 14, 7, 3 and 1. So the two fixes are not the whole cause.

LP solve time: 69 s today (237,944 columns), 104 s with delaying (253,606 columns), one core, on a busy computer.

## Your claims, checked

- **Delays are never in the LP: confirmed.**
- **Per-piece rounding loses levels: confirmed as a cause.** It only pays off together with delaying; either fix alone still loses.
- **`reach` does not limit purchases or pieces not yet bought: confirmed in the code.** The effect is not measured yet.
- **More, smaller step fractions: not supported.** 30% and 10% lost in both versions.
- **Stop when the predicted gain is below 3e-4: would not have triggered.** The prediction was 0.03 at the stuck point.
- **`s.log.mean()` already is `score(again.canon)`: we think this is wrong.** `facts` is run on `to`, while `again.canon` is a new plan written from what was played. `facts` does make `score(to)` redundant, which saves a different replay. Please check.
- **Whole-year check, 480 s to 25-40 s in one pass: too optimistic.** In season 1 the first pass really lost 4 fights, so a second pass was needed. Passes 3 and 4 followed passes with nothing lost and took 134 s together.

## What you missed: relic tickets

We split the full step of today's LP (`sum` rounding):

| What changed | Real gain |
|---|---|
| Only the upgrade levels | +0.0036 |
| Only the purchases and other uses | -0.0054 |
| Only the uses that give relic tickets | -0.0053 |
| Everything except those ticket uses | -0.0083 |

These do not add up, so the parts interact strongly.

We then compared evenings with the **same upgrade levels and the same total tickets**, reached by a different buying route. `year_plan ask` gives the Power if the current plan's evening had those levels; the replay gives what the new route really had. On 11 sampled evenings the new route was weaker on 9, by 0.0021 on average and 0.0053 at worst.

Relevant code: `draw` (line 138) and `with_levels` (line 163) in `sim_port/rust/src/planner/yplay.rs`, and `plan_choose` and `plan_stats` in `sim_port/rust/src/badges.rs` (lines 868 and 857). Tickets are placed greedily in batches of `max(10, left / 4)`, using weights for the rank and level of that moment. What is already drawn stays.

Ideas we tested and dropped:
- "Any change at all redraws the relics": no. Moving 3 ticket purchases by one day changed nothing, in 6 tries.
- "The LP trades away things that give Power but are not on a ladder": no. Commission counts went up, not down.

## Questions

1. Why does the route matter this much? Separate what is real (a ticket spent early is chosen with that day's knowledge and cannot be undone) from what our method creates (batch sizes, greedy choice, weights of the moment, and `ask` drawing the difference in one go). Is the current plan favoured simply because it was selected on these exact draws?
2. How should relic tickets enter the LP so that its worths match what the replay will do? The solution must stay calculated, with no hand-written rules, and may not assume luck.
3. Why does a 10% step lose about as much as a 100% step? What in `plan()`, `in_order`, `make`, `drain`, `claim` or `advance` reacts to a small change with a fixed loss? One clue: in the 10% step (purchases only), areas opened up to a day later, and on day index 172 Power just missed an area's requirement (23.93 million against 24 million).
4. The LP promises about 0.03 and we get 0.003 at best. Where does the rest go? Please rank the candidates: worths taken one ladder at a time, 25-day sampling, Power doors missing from the LP, rank and area moves missing from the LP, relic route, order of purchases within a day.
5. What is the right way to limit purchases as the reach shrinks, given that stocks carry over and some purchases must move together with an upgrade?
6. How should Power doors (areas, dungeons, season awards) enter the LP without hand-written rules?
7. **Look for anything else.** Please go through `one_plan.py`, `search.py`, `frame.py`, `strength.py`, `year.py`, `yplay.rs` and `year_plan.rs` for:
   - wrong results: anything counted twice, never counted, or paid but not received
   - differences between the LP's rules and the replay's rules
   - differences between the Python reference and the Rust replay
   - options that can never be chosen, like the delays you found
   - remembered values that can go stale
   - work done twice

## The answer we would like

1. Corrections to your first review.
2. Answers to questions 1-6.
3. New findings, most serious first: file and line, what goes wrong, a concrete case, how sure you are, and the smallest test that would prove it.
4. The order in which to build the fixes, and which must land together because one alone makes things worse.
