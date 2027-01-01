# Fourth round: everything whole, and a promise we can trust

**Read only, please.** Do not edit or create files, do not build, and do not run anything, not even a short test: this PC goes down under load (13 times in five days). Reading code and notes is fine.

Mark each claim as **proven from code** (file, function, line), **supported by our numbers**, or **guess**. If you need a measurement, describe the smallest one that would settle it and we will run it.

## Our goals

1. **Strong over the whole plan, as soon as possible.** The score is the mean of log Power over 618 days (7 seasons), so 0.01 is about 1% average Power. A little weaker early on is fine if the whole gets stronger. The community chart is a yardstick, not the goal.
2. **One plan.** One calculation in which every season counts at once, not parts that work against each other.
3. **The promise is the expectation.** What the calculation promises is what the play must give. The play is only the check.
4. **Everything whole.** Upgrades, purchases, sales and runs are bought whole in the game, so the calculation must do the same.
5. **Calculated, not stumbled upon.** No random search over plans where a calculation can do it, and no hand-written rules ("buy tools on Monday"). Prices, limits and odds come from the game tables.
6. **Nothing wasted that is still needed.** Buy cheap and early, prepare the next season, never spend what a later upgrade needs.
7. **Every run must be winnable**: the required Power on every run, and a won fight in our battle engine.
8. **Reasonable time and memory** on 8 cores and 31 GB. Because of the crashes, one light job at a time is what we can count on now.

Best full plan so far: 18.6254 (about 122.7 million average Power, every fight won). It was made with the old calculation, which still allows parts.

## How it works

- `scripts/year_calc/frame.py` `play` is the reference game. `sim_port/rust/src/planner/yplay.rs` is the same in Rust.
- `scripts/year_calc/one_plan.py`: play the plan, take its books, build one linear problem of changes to it (`build`), solve (`grow`), round and play (`plan`, `improve`), repeat.
- **New, not in the planner yet**, in `plans/whole_calc/`: `op2.py` (`one_plan.py` with corrections), `whole.py` (class `Whole`), `ts.py` (the stretches in order).

The new method:
1. Solve the linear problem over all days once. **Use only its prices** (the duals of the stock rows).
2. Go through the days in stretches of 7. In each, solve a whole-number problem (HiGHS): uses on those 7 days, and moving pieces of upgrades within those days plus 7 days of look-ahead. In the look-ahead, no uses are changed.
3. What is left at the end of the look-ahead is valued at its linear price, and may not fall below the least that the played plan has on any later day ("the floor").
4. The next stretch starts from what the earlier ones settled.

## What we measured (days 1-113)

**The old way, one step:** promised +0.0700, played +0.0258. Largest cause: 5,254 of 5,448 moved pieces were parts, and counted as Power. Other causes are in `notes/planner_open_points.md`, part A.

**The new way, one stretch by itself, promise against play:**

| Days | Promised | Played |
|---|---|---|
| 57-70 | +0.0060 | +0.0066 |
| 99-112 | +0.0019 | +0.0021 |

**Stretches in order, all 113 days,** from the plan where the old way was stuck. Only the 1,200 most valuable uses had to be whole, and the corrections below were not in yet:

| How far pieces may move | Promised | Played |
|---|---|---|
| 3 days | +0.0140 | +0.0054 |
| 7 days | +0.0162 | -0.0052 |
| 14 days | +0.0141 | -0.0052 |

**Everything whole, only days 1-28 replanned** (pieces may move 3 days):
- On the evening of day 28, all differences between expected and played stock together are worth 0.0000.
- Gain by day 56: +0.0025, where +0.0022 was promised.
- By day 113 it is -0.0137. We traced the first break, on day 63. The first stretches used 63,080 Rolla more than the start plan. The floor allowed it, because the least evening stock later on is about 70,070. But *during* day 63 the start plan goes down to 27,527. So one season relic level is missed by about 24,000 Rolla (1.7% of its price), Power stays below the demand of several statues, side areas and a Hard Daily Dungeon, and the loss spreads.
- Fix written, **not tested yet**: the engine reports the least stock within each day (`low`), and the floor uses that.

**The whole-number problem is hard to solve well.** One stretch has 4,400 to 4,800 whole variables. In 20 seconds on one thread we reach 0.21 to 0.52 of the linear bound for that stretch. Since the bound allows parts, we do not know how much of that gap is real. For 618 days, 20 seconds a stretch is about 30 minutes a pass, before the linear problem itself.

**Corrected along the way:**
- The day in both engines now goes on until nothing more can be bought. Before, it could stop with the price of a relic badge still in stock. The two engines have not been compared again since.
- A rank is paid from the morning's stock plus what is gathered, not from what the new rank gives later that day.
- Offers of a part per period count whole, as in the play.
- Only what was really thrown away can be won back.

## What we ask

**1. Is this the right way to split the problem?** A linear price plus a hard floor per item is crude:
- The floor is fixed by the old plan, so an early stretch can never use something that a later stretch could do without or earn back.
- The linear price is right for small changes only, and it comes from a problem that allows parts.

What would you do instead, at this size? For example: a value per item that falls as stock grows, a coarse linear problem for all later days inside each stretch, prices updated after each pass, or several passes with shifted stretches. Please pick one and say why, rather than listing options.

**2. How do we get good whole-number answers faster?** Look at `Whole.solve` in `whole.py` and `build` in `op2.py`. Is there a tighter way to write the order of levels, the limits per day, week and season, and the purchases that lie just short of a level? Which variables need no whole-number condition because they come out whole anyway? Is our loop (reopen a part of the best answer) sensible?

**3. Power demands are cliffs.** Statues, side areas, dungeons and demons open at a fixed Power, and the calculation takes them as open or closed from the played plan. How would you let a stretch see that it may close, or could open, such a door, without a hand-written safety margin? In round 3, rows that kept nearby doors open made no difference, but that was with parts allowed.

**4. Upgrades strengthen each other less than the sum of their worths.** That was 0.0103 of the 0.0700. We ask the engine for the worth of each piece by itself. What is the cheapest correction that stays linear?

**5. Is anything wrong in the new code?** Please check in particular:
- `Whole.solve`: what is fixed from earlier stretches (`done`, `past`), the floor at the end of the look-ahead, the scaling of rows and columns, and moves that cross the edge of a stretch.
- `op2.py` `build`: the row for paying a rank, `offered`, and the columns that win back what was thrown away.
- The end of the day in `frame.py` and `yplay.rs`: do both do the same, and can the loop ever run on or pay twice?

**6. What are we missing?** Given the goals, what would you expect to bring more Power than what we are working on now?

## How to answer

Start with the **three changes you expect to help most**, in order. For each: the expected gain and how sure you are, what to change and where, and the smallest test that would prove you wrong. Then answer the six questions. Say plainly where you would drop our approach.
