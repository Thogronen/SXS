# Review request: speeding up a long-horizon planner (LP + exact simulator)

You are reviewing an optimisation method. Please be critical: tell us where the approach is wrong or wasteful, not just how to tune it. Say which of your claims you are sure of and which are guesses. If you need a number we have not given, ask for it instead of assuming it.

## The problem

We plan 618 days of a resource-and-upgrade game for one player.

- Each day the player gets income, can buy, sell and convert resources (with daily, weekly, monthly and seasonal limits), and can take upgrades on many "ladders".
- Upgrades cost resources, may need other upgrades first, and some have an opening date or a minimum strength. Some raise later income, so timing compounds.
- Stocks carry over from day to day. Some have a maximum that depends on the player's rank.
- Objective: maximise the mean over all days of log(strength). A gain of 0.01 is about 1% more strength on average.
- Strength is a non-linear function of all upgrade levels together. We can compute it exactly, but it is not linear or separable.
- Certain fights must really be won in a separate fight simulator before areas open or runs count.
- We do not want hand-written strategy rules. The method must find the strategy itself.

The year has 7 seasons. We improve one season at a time, looking ahead over the next two:

| Season | Days searched | Number of days |
|---|---|---|
| 1 | 1-214 | 214 |
| 2 | 47-315 | 269 |
| 3 | 114-416 | 303 |
| 4 | 215-517 | 303 |
| 5 | 316-618 | 303 |
| 6 | 417-618 | 202 |
| 7 | 518-618 | 101 |

## The method now

It is a form of sequential linear programming around a plan that was really played. One step:

1. Play the current best plan in an exact simulator. This gives a ledger: all stocks and uses per day.
2. Ask the exact strength function what each piece of upgrade is worth on sampled days (every 25 days plus season edges, interpolated between). Each worth is measured with everything else held at the current plan.
3. Build one LP. Variables: fractions of upgrade pieces moved earlier or later by 1, 2, 4, 8 or 14 days (up to the current "reach"), changes in every purchase, sale or run per day, and stocks carried over. Constraints: resource balance per item per day, stock maximums, purchase limits, upgrade order.
4. Solve with HiGHS interior point (IPX), no crossover, optimality tolerance 1e-5, after our own row and column scaling. Only part of the possible purchases is included; ones that price out as useful are remembered for the next step. We do one such pricing pass per step, not repeated until none are left.
5. Play the LP's answer in the exact simulator twice: with the full change and with 60% of it. Keep the better one only if it beats the best so far.
6. If the step gained less than 0.0005, halve the reach: 14, 7, 3, 1. Stop after a small-gain step at reach 2 or less.

After each season, the whole year is checked: every fight and run is simulated, plans are corrected where something is lost, and the check is repeated until nothing changes.

## Measurements

Computer: 8 cores / 16 threads, 32 GB class desktop memory with about 15 GB free. A long run uses 6 threads.

LP as passed to the solver:

| Days searched | Columns | Rows | Non-zeros | Solve time |
|---|---|---|---|---|
| 1-214 | 154,034 | 166,008 | 664,279 | 22-25 s |
| 316-618 | 274,556 | 272,889 | 1,316,055 | 74 s |

- IPX uses one core here whatever the thread setting is.
- HiPO (the newer HiGHS interior point, parallel): 25 s on the small LP and 60 s on the large one with 6 cores. It crashed until we forced its BLAS library to an older CPU type.
- Loosening the tolerance to 1e-3 or 1e-4 on the small LP saves 1-2 s. On the large LP, 1e-2 cut 85 s to 54 s, but the played plan was worse (20.2870 instead of 20.2903).
- Other parts of a step in the later days: ledger about 10 s; playing one plan 11-15 s, done two or three times in a row; strength questions, which do use all threads.

Season 1, complete log of one run (score of the step, best so far, total seconds):

| Step | Reach | Step score | Best | Seconds |
|---|---|---|---|---|
| start | | 16.2812 | 16.2812 | 0 |
| 1 | 14 | 16.3119 | 16.3119 | 44 |
| 2 | 14 | 16.3208 | 16.3208 | 99 |
| 3 | 14 | 16.3348 | 16.3349 | 158 |
| 4 | 14 | 16.3390 | 16.3392 | 229 |
| 5 | 14 | 16.3349 | 16.3392 | 295 |
| 6 | 7 | 16.3254 | 16.3392 | 357 |
| 7 | 3 | 16.3284 | 16.3392 | 408 |
| 8 | 1 | 16.3284 | 16.3392 | 455 |

So half the search time went on four steps that gained nothing, and all four came out worse than the plan they started from.

Season 1 took 996 s in total: about 460 s of search, and about 480 s of checking the whole year in four passes (250, 93, 89 and 45 s). The rest was smaller checks. We expect the full run to take about two and a half hours.

## What we would like you to answer

1. Is sequential LP around a played plan the right method here? If not, what would you use instead, given that the exact simulator is the judge?
2. Steps 5-8 all came out worse than their start, even at the smallest reach. In a sound trust-region method, a small enough step should not lose. What are the likely causes, and what one test would tell them apart? Things we wonder about: worths measured one change at a time, sampled every 25 days, whole levels rounded down from fractions, purchases that are not limited by the reach, and only two step fractions tried.
3. How should the step size, the acceptance test and the stopping rule work instead?
4. Can the LP be made much smaller or faster to solve without losing quality (decomposition, time aggregation, warm starts, first-order solvers such as PDLP, a different formulation)? Which would you try first?
5. How would you cut the repeated whole-year check without missing a lost fight?
6. How can we get a trustworthy upper bound, so we know how far from the best possible plan we are?

## The change we are considering

After a step at reach 14 fails, run the 7, 3 and 1 steps at the same time, one core each, and play both fractions at the same time. We estimate this saves around half an hour of the full run. One catch: a failed step still adds to the list of remembered purchases, so parallel steps would not give exactly the same answers as steps run one after another.

Is this worth building, or does your answer to question 2 make it pointless?

Please finish with a ranked list of at most five changes. For each: expected gain in time or quality, risk, and the smallest experiment that would prove or disprove it.
