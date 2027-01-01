# Search plan: a stronger year plan, from day 1 and from any day

1 January 2027. Based on two outside answers, checked against our planner. Nothing here has been started.
Numbers come from `plans/sorcerer_base.json` (7 seasons, 618 days, plus a stand-in season to day 719). Times marked "rough" are guesses.

## Verdict on the outside plan

| Its idea | Verdict | Why |
| --- | --- | --- |
| Audit the current plan first | Yes, done below | Found one thing worth testing |
| Start from several different plans | Yes | Seasons 2 to 7 were never tried from nothing |
| Wipe one season and solve it again | Yes | Our solver already works per season |
| Ban the favourite upgrade for a while | Yes | A cheap way to leave a local peak |
| Add or remove upgrades that belong together as one move | Yes | Single purchases cannot cross such a dip |
| Ceiling from a relaxed version | Yes, changed | Must be a real upper limit, see counter 5 |
| A full replay in 1 to 5 milliseconds | No | Ours takes 5.0 s, so about 1,000 times too slow |
| A bot with 12 to 15 tunable weights, 500 to 2,000 tries | No | 2,000 replays is nearly 3 hours on one core, for a bot weaker than our solver |
| Keep 20 states per reset, 5 to 10 branches each | Much smaller | Each branch is a season solve of minutes: days of computing |
| Last stretch purely for strength | No | Players go on after day 618; the stand-in season is there to prevent this |

## Counters

1. **Fix the game model first.** The outside plan assumes the simulator is right. Ours still misses things worth far more than a better search (step 1).
2. **Seasons are not 100 days.** They end on days 46, 113, 214, 315, 416, 517 and 618.
3. **"Permanent or temporary" is mostly not a choice here.** Permanent player, gear, skill and relic levels have a cap per season, and the plan is at the cap at the end of every season. From season 3 on, the materials for them are spent in the first fifth of the season. The real choices are:
   - spend materials now, or carry them over the reset;
   - sell on the Trading Post, or use;
   - which slow permanent things come first: relic pulls, Fantomons, Companions;
   - Refinement: which lines, and when.
4. **Two numbers do not describe a reset.** Strength so far and strength after the reset leave out the bag, pulls and unlocks. Judge a state by solving the next season from it.
5. **A smoothed problem is not a ceiling by itself.** It is only one if every smoothed curve lies on or above the real one and the solver proves its answer. Greedy or gradient search proves nothing.
6. **Small differences are noise.** Solving the same thing again differs by about 1%. A smaller gain counts only if it shows up twice.
7. **Missing from the outside plan:** fights must be won, and the plan must also work from any day.

## Second outside answer (checked)

- **"Make the replay 1,000 times faster" is not where the time goes.** The replay is already Rust with numbered arrays. Three solver steps over 214 days took 393 s: 70% the linear problem (about 404,000 columns, 282,000 rows) with a few replays in it, 25% asking what each upgrade is worth (about 160,000 questions a step), 5% the rest. An instant replay would save very little. Faster strength questions could save up to a quarter; a smaller linear problem more.
- **Upgrades that multiply each other are not the dips.** In the logarithm, a product of factors splits into a sum. What is left inside one part is at its largest when that part is half of Power: two upgrades of 10% each on the part gain only about 2% more together than apart. Toughness and damage do not help each other at all in this score. Real dips come from thresholds: areas, dungeon doors, sets. So bundles should be made around those.
- **Diminishing returns per track are already in.** Every level is its own piece with its own worth. What is missing is that many tracks moved at once lower each other's worth.
- **"One season ahead is proven" goes too far.** It was measured over the first three seasons, under older rules.

## Audit of the current plan (done)

**Power around each reset**

| Season ends on day | Power that day | Next day | Kept |
| --- | --- | --- | --- |
| 46 | 3.82M | 2.17M | 57% |
| 113 | 41.3M | 8.33M | 20% |
| 214 | 248M | 26.7M | 11% |
| 315 | 562M | 68.4M | 12% |
| 416 | 1.08B | 173M | 16% |
| 517 | 2.50B | 420M | 17% |
| 618 | 5.33B | 2.03B | 38% (stand-in season, not real) |

**Areas: no problem.** From season 2 on, every area of a season is open by day 15 to 26 of that season.

**Temporary spending late in the season: worth testing.** Share of a season's temporary spending that falls in its last fifth, seasons 3 to 7:

| Material | For | In the last fifth |
| --- | --- | --- |
| Basic Treats | Season Fantomon levels | 50 to 64% |
| Chrono Sand | Season relic levels | 38 to 51% |
| Rolla | Mostly Season relic levels | 32 to 46% |
| Raw Ore | Season gear levels | 0 to 19% |
| Battle Essence | Season skill levels | 0 to 6% |

This may be right: income grows, and the last evenings count too. But these levels are gone within about 20 days, and the same materials would help right after the reset. Step 2 tests it.

## Steps

**1. Repair the game model** (needs a go-ahead)
- Fantomon aptitude trees in the game's order, and Fantomon Potential. Measured together, with Mythic Potential half done: day 416 +18% Power, day 516 +14%; real stats +49% and +36%. Right after a reset only +3 to 4%.
- Nightmare and Hell dungeons: about +11% Power at the end of season 6 (fights not checked). Abyss as well, not measured yet.
- Relic pulls and Refinement lines chosen by the same score as everything else, not by Power alone.
- Done when: the replay check passes, and seasons 4 to 6 are compared with free players again.

**2. Test the late spending**
- Seasons 3 and 4: forbid seasonal spending of Chrono Sand and Basic Treats in the last 20 days of season 3, solve both until nothing improves, lift the ban, solve again.
- One step before and after the ban is not enough: season 3 took 7 steps to settle.
- Done when: we know whether carrying over gains more than 1%, or the plan goes back to what it was.

**3. Ceiling for season 1**
- Linear upper limit: straight lines above the logarithm, two-sided upper limits on each product (McCormick), parts of purchases allowed.
- Limits on each factor per day, not per season: strength grows more than tenfold in a season, so season-wide limits say nothing.
- Areas first without whole-number decisions (still a valid ceiling). Season 1 has 287 areas, so one yes/no per area and day is over 13,000; add only the few that matter.
- If days are put together, a group gets its whole income on its first day. Otherwise it is no ceiling.
- Work the limit out again from the solver's prices, because our solver sometimes stops short of certain.
- Done when: we can say "at most X% is left in season 1". Under 5% is useful, over 20% says nothing.

**4. Different starts, by force**
- Random starts fall back to the same plan, so force opposite choices, solve, then lift the force and solve again:
  - late spending of the two main materials forbidden for the last 20% or 40% of a season;
  - selling of key materials forbidden, or as much as allowed;
  - one slow permanent family (relics, Fantomons, Companions) counted three times.
- The normal score judges every result. About 10 pairs of seasons; a pair took 2 to 5 minutes, so about an hour (rough). One heavy job at a time.
- Done when: the results end within 1% of each other (stop here), or one wins clearly (use it in step 6).

**5. Any day as a start**
- Full account import. What a player cannot enter is filled in from the plan at the same Power and marked as assumed.
- Solve only to the end of the season, plus a value for what is carried over. That value comes from the solver's own prices at the reset, worked out beforehand for weak, middle and strong accounts.
- Test on day 250: bag 30% larger and 30% smaller, with the value against solving two seasons. Accounts far outside the prepared range get the two-season solve.
- Done when: the plan's own account on days 60 and 250, typed in, gives the same Power and bag, and a new plan from there is within 1% of the full plan.

**6. Full run from zero** (ask first)
- Season by season, with what step 4 showed. Every fight won.
- Then one improvement round per season: wipe and re-solve, ban the favourite upgrade, move upgrades that belong together.

**7. Rules and visuals**
- Draw short rules from several good plans, using only what a player can see: days left in the season, at the cap or not, days of income in stock, distance to the next area.
- Measure what each rule costs by making the solver obey it. A simple bot would also lose on messy details and blame the rule.
- What all good plans do becomes the "what to focus on" advice; where they differ becomes a play style.

## When to stop

| Check | Stop when |
| --- | --- |
| Different starts | They end within 1% of each other |
| Improvement rounds | One round over all seasons gains under 1% |
| Ceiling (season 1) | Under 5% left, or making it tighter no longer helps |
| Community | No stretch where free players are clearly ahead without a known reason |

This shows a plan is hard to beat. Only a tight ceiling can show how much could still be left.
