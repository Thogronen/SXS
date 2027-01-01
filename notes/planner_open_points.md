# Year planner: what we ran into (list first, fixes after)

Started 2027-01-01. Sizes: mean log Power on days 1-113, one step of 14 days from the same start (15.0659), unless said otherwise. Nothing here is fixed yet.
Scripts: scratchpad `aud/` (gap.py, value.py, value2.py, books.py, dive.py, whole_gap.py).

## A. Promise +0.0700, played +0.0258
Steps down: Power asked for the wanted whole levels +0.0597; for the levels really reached +0.0268; played +0.0258.

1. **Part levels count as Power (largest).** 5,254 of 5,448 moves are parts; 0.0506 of 0.0679 promised comes from them (in the old engine that allowed parts). XP on the way to the next level: 0.018. Chrono Sand on the way: 0.008. The plan it starts from is whole, so this phantom comes back every step.
2. **What is short breaks more after it.** Even with levels nearly whole in the calculation (dive.py, 0.98): promise +0.0397, played -0.0080; the levels as planned would give +0.030. Lost there: Daily Dungeon levels 0.014, relic badges 0.005, Astral prayer 0.005, season relic 0.005. Purchases are still in parts and the play goes on with what it has, in its own order.
3. **Upgrades strengthen each other less than the sum of their worths:** 0.0103.
4. **XP over its cap is counted on to be won back:** 0.0058. Not checked whether it can be.
5. **Hours missing on a day a source starts are booked as waste that can be won back** (Stamina, quick play, gathering on day 1). Small: about 0.0004.
6. **Rank materials are gathered by a fixed rule in the play** (`for_rank`), also when the plan has them from elsewhere: day 1, 86 Stamina. A rule beside the plan. Small so far.
7. Relic badges 302 and 303 stay unbought on about 90 evenings though the evening's stock pays for them. Cause unknown.

## B. Small amounts (whole 618 days, start plan)
8. Wanted against done: dishes 948 / 314, bingo tasks 341 / 239, recipe unlocks 37 / 12, visitor offers 59 / 29. All or nearly all wishes are below one at a time, spread over 148 dishes. Dishes cost little Power on days 1-113 (0.0002).

## C. Income not counted
9. Summon Crystals from Fantomon pulls (chest 6003), and their shop 7 (weekly: Legendary Fantomon 18, Mythic 60, tree materials). The plan pulls about 3,500 times in 618 days: roughly 150 (4.2% raw) to 420 (12.04% shown in game) crystals if one each. Amount per hit not checked.
10. Achievements: 19 of the 50 kinds paid when last counted (FG041, 2026-12-28); not recounted.
11. Refinement: is modelled since (season.py `season N refine`); FG048 is out of date.

## D. No fault, or no gain
- Prices, limits and daily income in the books agree with the play (unexplained difference 0.0002).
- Crediting rank-ups, statues and Astral Pact for the income they multiply: no gain on days 1-113 (FG165). Later seasons not tested.

## Whole upgrades and purchases in the calculation (2027-01-01, in progress; not in the planner yet)
Scripts: `plans/whole_calc/` (op2.py = one_plan.py with the changes, whole.py = the stretches, ts.py = all stretches in order, slip.py / late.py / cmp.py = where play and books part). Test input there too.
Method: the calculation over all days only gives the prices; then 7 days at a time are solved with whole upgrades and purchases, each from what the one before left, never taking what later days need.
- One stretch by itself: promise and play agree (57-70: +0.0060 and +0.0066; 99-112: +0.0019 and +0.0021).
- From the plan where the old way was stuck (15.1123), chained over 113 days with only the 1,200 most valuable things whole: reach 3 promised +0.0140, played +0.0054; the others lost.
- Everything whole, days 1-28 changed only: played stock = expected stock on day 28 (all differences together worth 0.0000). Gain to day 56 +0.0025 of the +0.0022 promised, then lost from day 63 (-0.0137 in all): a relic level is paid before that evening's rewards, which need it.
Changed in both engines (reference and Rust; copy before: `plans/engine_before_day_end/`): the day goes on until nothing more can be bought (A7). All 8 test plans no worse, +0.0003 to +0.0054. The two engines have NOT been compared again since.
Changed in the calculation only: a rank is paid from the morning's stock and the gathering (A6), offers of a part a period count whole as in the play, only what was really thrown away can be won back (A4, A5).
Written, not tested (PC went down during the first run): the engine reports the least stock in the day (`low`), later days keep that much.
Next: that test; all 113 days; into `one_plan.py`; engine against reference; one pass over 618 days; then Gemini.
Checked 2027-01-01 (one light replay): the break on day 63 is the evening floor. Replanned days 1-28 use 63,080 Rolla more than the start plan; the evening of day 63 has 70,070 left, but the least during that day is 27,527. Relic missed by about 24,000. cmp.py and expected stock only hold up to the last look-ahead day (day 35 there); later days show the start plan.
Question for Gemini: `notes/gemini_brief_4_whole_numbers.md`.

## Gemini's fourth answer, checked (2027-01-01; no planner code changed). Scripts: `plans/whole_calc/chk2.py` to `chk5.py`
Test that the crash cut off: the floor from the least stock within a day works. Days 1-28 replanned, 18 s a stretch: promised +0.0021, played +0.0028 over days 1-113 (was -0.0137).

RIGHT
- Gear, skills and relics are bought 5, 8 and 20 slots at once in the model; the tables price one slot. Paying slots ahead only from stock nothing else touches until that level is bought: +0.0091 on days 1-113, +0.0052 on 618 days (season relics +0.0056 / +0.0035, relics +0.0029 / +0.0011). Estimate: worth of a slot taken as its share of the level; better planning with slots and doors opened earlier not counted. The engine has one-slot-more for gear and skills, not for relics.
- `whole.py`: a piece never bought before can never be bought (`end < T`). At reach 3 these are 1,126 of 6,751 moves, 0.0004 of 0.0417 promised. Moves of 14 days, and some of 8 and 10, fall between two stretches (2,629 of 17,027 at reach 14).
- `whole.py`: within the look-ahead the least stock in a day is not kept. His fix is one day off: the stock carried INTO day d (`stk[d-1]`) has to respect `low[d]`. His forecast that day 63 breaks again with the chain to day 70 did not come true, but at 10 s a stretch that chain hardly changed anything (+0.0004 / +0.0004).
- Worths add up in Power, not in its log: log(1 + sum of raw gains) is within 1.9% of the truth on all 11 days tried, the sum of logs up to 5.5% too high. Explains only part of the 0.0103.
- Power doors are fixed to open or closed from the played plan. End-of-season Destiny Score grades are not seen: start plan of 618 days misses the next one by 52 points on day 113 and by 115 on day 46.
- Offers behind a hunt tier, island shop level or dungeon gate the plan has not reached are left out.
- Badges are always pulled at once (`alone`), so the calculation's later badge moves are undone in the play.
- No upper bound on 77,271 of 95,922 use columns. If a stretch finds no answer, the books after it are wrong (not seen so far).
- Refinement IS modelled (season.py): C11 above is out of date.

WRONG OR NO GAIN
- One HiGHS call instead of our rounds: nothing found in 4, 5 or 20 s (days 57-63), also with all his other changes. Our rounds reach 34 to 39% of the bound.
- Dishes are 39% of the use columns, not 75-80%; leaving them out changes nothing (38% and 38%). Having the dishes is worth 0.2 to 1.2% Power, not 0.0002 (that was the loss from dishes not cooked).
- Holding badges for new pools: 3 days +0.0002 on days 1-113, all else loses; on 618 days 3 days -0.0013, 10 days -0.0036. All badges at all pools only; single cases not tried.
- Python speed-ups in `build`: best_open 0.19 s and net 0.10 s of 9.7 s. The Power questions take 7.4 s.
- "Stocks are at zero on 50-96% of days": that is the share of days on which a next level cannot be paid (FG145). The floor is near zero for Dawnium, Stamina and tools, not for Rolla or Chrono Sand.

NOT TESTED: coarse plan for later days inside each stretch; doors as choices; Season Levels not reached yet in seasons 4-7; Summon Crystals; fight checks kept between steps; fights by build instead of Power.
Time matters: 10 s a stretch finds almost nothing, 18 to 20 s does.

## Slot by slot: built (2027-01-01)
In both engines and in `one_plan.py`'s model. Result and the relic set fix: facts FG166, FG167. Backup before it: `plans/engine_before_slots/`.
Limit: below Elite the Off-Hand is not worn, but its levels must still be bought before the next gear level opens (one shared order; as before).
Speed fixes, built and installed (2027-01-01), results identical (parity 6 of 6, 618-day playback byte for byte, recorded Power and fight answers). Backup: `plans/engine_before_speed/`. Fight files shared instead of copied, attack shapes, pair, relic and refinement tables remembered for the whole engine, dungeon runs re-proved only when new until the last round.
Measured on 618 days: playback 17.5 s -> about 4 s; start of a full run 451 s -> 128 s; one step without dungeon fights about 650-683 s -> 458 s: solver 262, judging its suggestions 55, piece by piece 130, rest 11. Least memory free 3.1 GB. A step with fights is not measured since (before: about 1,050 s).
Ways to gain, not built: the solver (largest part); the Python playback in the fight rounds (`frame.py play`, about 24 s against 4 s in Rust); keep fight results between runs; ask the Power questions of the three stretch lengths once; memory per fight engine (over 1 GB each).

Debrief for Gemini, fifth round (2027-01-01): `notes/gemini_brief_5_debrief.md`.
