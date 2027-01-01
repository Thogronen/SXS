# A 618-day investment planning problem with resets: how do we find a better plan, or prove ours is good?

I have a planner for a long-running progression game. It makes good plans. I want to know how to find clearly better ones, or how to show that not much is left. Please read the "Already known" and "Tried" parts before answering: the usual first suggestions are covered there.

## The problem

Every day you receive income, may do a limited number of actions, and may buy upgrades. Upgrades raise your strength. Strength unlocks new areas, which raise income. Some upgrades are wiped at the end of each season.

**Goal:** be strong on every evening, not just at the end.

    score = average over all evenings of [ ln(P) + 2 * ln(S) ] / 3

- `P` is a displayed power number. It is a sum over parts (gear, skills, relics, pets and so on).
- `S` is real fighting ability: sqrt(toughness * damage).
- A score difference of 0.01 means about 1% stronger on average.

## Size

| | |
| --- | --- |
| Days | 618 real ones, plus a 101-day copy of the last season so the plan does not burn everything at the end |
| Seasons | 7, ending on days 46, 113, 214, 315, 416, 517, 618 |
| Upgrade tracks | 628, each bought level by level, in order |
| Kinds of daily action | 3,327 (buy, sell, exchange, run a dungeon, open a box...) |
| Resources | 766, all with stock that carries over from day to day |
| Actions in a finished plan | about 58,000 entries (action, day, amount) |
| Fights that must be won | about 3,500 |

## Rules

1. **Stock:** tomorrow's stock = today's stock + income + what actions give - what actions and upgrades cost. Never below zero.
2. **Whole purchases only.** An upgrade level or an action is bought completely or not at all.
3. **Costs rise** with every level of a track.
4. **Caps:** most permanent tracks have a maximum level that goes up once per season. Our plan reaches the cap of the main tracks in every season. From season 3 on it buys those levels in the first fifth of the season.
5. **Limits:** many actions have a limit per day, week, month or season, some shared between several actions.
6. **Selling:** much can be sold for the main currency, but only so many listings a day. Prices are fixed in the model.
7. **Areas:** an area opens once you can win its fights. A fight is a simulation, but a minimum `P` per area predicts it well, so the planner works with such thresholds and checks with real fights afterwards. Opening an area raises income for good.
8. **Resets:** at a season's end, all seasonal levels go to zero. Permanent levels, most stock and collected items stay.
9. **Chance** (random draws) is counted as its average. The problem is deterministic.

## How strength is built

For a typical part:

    stat = (level stats * seasonal multiplier + flat bonuses) * (1 + percent bonuses) * share of its slot

- The seasonal multiplier is large: late in the plan about 33 times for some parts.
- Percent bonuses come from other tracks, so tracks help each other.
- `P` adds up all parts. At the end of season 6 one part is 50% of `P`, the next 31%, the next 10%.
- So the logarithm does not fully separate the tracks: multipliers inside one part become additive, but parts still add up inside the logarithm.

## What resets do

| Season ends on day | P that day | P next day | Kept |
| --- | --- | --- | --- |
| 46 | 3.8M | 2.2M | 57% |
| 113 | 41M | 8.3M | 20% |
| 214 | 248M | 27M | 11% |
| 315 | 562M | 68M | 12% |
| 416 | 1.08B | 173M | 16% |
| 517 | 2.50B | 420M | 17% |

## Where the real choices are

Because the main permanent tracks always reach their cap, "permanent or temporary" is mostly not a choice. These are:

- **Spend or carry over.** The same material can buy seasonal levels now or wait for the next season. In seasons 3 to 7, between 38% and 64% of two main materials' seasonal spending falls in the last fifth of the season, on levels that soon disappear. We do not know whether that is right.
- **Sell or use.** Materials sold buy other things through the main currency.
- **Order of slow permanent tracks without a tight cap:** random draws of relics and pets, companions, collections.
- **Timing of area thresholds:** push to open an area a few days earlier, or not.

## How our solver works now

1. **Exact replay.** A plan is a wish list of levels and actions per day. The replay plays it under all rules, in whole purchases, and gives the score.
2. **Linear step.** Around the current plan we measure what each upgrade is worth on each evening. A linear program (HiGHS) then moves purchases up to 60 days earlier or later, with all stock and limit rules in it. The result is rounded and replayed, and the stretches that raise the real score are kept. The steps then narrow to 14 and 3 days.
3. **Season by season.** Each season is solved together with the one after it, then all days together.
4. **Fights.** All fights are simulated. A lost fight raises that threshold and the plan is repaired.

## Speed

| | |
| --- | --- |
| One exact replay of all 719 days | 5.0 s on one core, 3.5 s of it computing strength |
| Replay from a changed day on | only the remaining days |
| One season solved | a few minutes |
| First three seasons, start to finish | about 20 minutes |
| Hardware | one ordinary desktop PC, one heavy job at a time |

A few hours of computing for a full plan is fine. Days are not.

## Already known

- It is a local optimum: the linear step finds no gain of more than about 1%.
- Solving the same thing twice gives scores that differ by up to 0.01 (1%). Smaller gains are noise.
- What the linear step promises is a poor guide to what it delivers: in one case it promised 6.2 and 1.6 came.
- Season 1 solved alone ends 25% stronger on day 46, but after re-solving seasons 2 and 3 behind it, it was about 1% worse over days 1 to 214. So looking ahead matters.
- Seasons 2 to 7 were never solved from a really different start.

## Tried

| Idea | Result |
| --- | --- |
| Random local edits, judged by the exact replay | Over 60 days about 6% stronger than our first linear solver, but still climbing slowly when stopped. The present linear step replaced it |
| Each season planned only to its own last day | Saves nothing for the next one. Looking one season ahead came within 0.5% of seeing everything (measured over the first three seasons) |
| Taking a linear step in pieces: each stretch of 14 days judged alone, the good ones combined | About 2% better than all or nothing |
| Moves of 60, 30, 14, 7 and 3 days | 60 was at least as good as the rest in a season |
| A bigger linear problem over all days at once | No gain over the first 214 days once the seasons were solved |

## What I want to know

1. **Ceiling.** How would you build a true upper limit on the score that is tight enough to be useful? It must be proven, not "a relaxed version solved by a greedy". How do you treat the sum of parts inside the logarithm, where each part is a product? How do you treat area thresholds that raise income?
2. **Different starts.** With only some tens of season solves to spend, how would you choose starts that lead to really different plans?
3. **Value at the reset.** How would you put a value on everything carried over a reset (hundreds of resources and levels), so that a season can be solved alone without being short-sighted? Could the prices from the linear program do this, and how do you keep them from oscillating?
4. **Crossing dips.** How would you find groups of purchases that only pay off together, without trying all pairs of 628 tracks?
5. **Any start.** The same planner must take a player in the middle, on any day with any account, and give a plan about as good as one worked out from there from nothing, in minutes. What should be prepared in advance?
6. **Simple rules.** From several good plans, how would you get a short list of rules a person can follow, and measure how much is lost by following only those?

## What a useful answer looks like

- Names the method, and why it fits these sizes and times.
- Says how many season solves or replays it needs.
- Gives a small test that would show within an hour whether it works here.
- Says what would make it fail.

Not useful here: methods that need thousands of full replays, a hand-tuned bot with weights, or advice to make the replay a thousand times faster.
