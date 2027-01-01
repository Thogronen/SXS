# Review of the Sorcerer year planner (answers `gemini_brief_5_debrief.md`), 2027-01-01

Independent review, read only: nothing was run but small table queries and short scripts over saved files. No planner, solver or fight was run.

Marks: **[proven]** = code or tables, quoted. **[numbers]** = supported by our own numbers or my arithmetic on them. **[guess]** = neither.
Arithmetic uses `plans/sorcerer_one_18.6254.json`. That plan is from before slots, so sizes are for a near relative of the 18.6374 start.
Scores are mean log Power: +0.01 is about +1%.

## The three things you missed, in order of expected Power

| | What | Expected gain | How sure |
|---|---|---|---|
| 1 | Spare dungeon pieces: their value is counted double, and they are sold the worst way | First a **loss**: trade income falls about 22%. Then selling shards returns about a third of it. Power: guess +0.5 to +1.5% from the better sale, measured from the corrected plan | Error: proven. Income: numbers. Power: guess |
| 2 | Gems: at most 8 are used and none can be sold | **+0.007** from filling the sockets, plus about 5,000 or more idle tier 1 gems to sell | Rule: proven. +0.007: numbers. Sale: depends on buyers |
| 3 | The Off-Hand is raised as fast as the other four pieces for 40% of the gain | about **+0.005** (range 0.002 to 0.008) | Rule: proven. Size: estimate |

### 1. Spare dungeon pieces

**The error [proven].** Two kinds of Mythic reward are melted at one price.

- `sim_port/builder/src/economy.rs`, `gear_sources`: `lots = PieceMergeCount / RecycleGroupCount` and `melt = RecycleReward x lots`. That is 100 shards x 2 = 200 Divinecraft Stone for one piece. It is right for 100 loose shards.
- A whole piece does not return 100 shards. `TbItemInfo.RecycleReward`: 20551 `{"703":50}`, 20620 `{"620":50}`, 20700 `{"760":50}`; season 1 pieces 20539 `{"702":20}`, 20600 `{"704":20}`.
- Shard 620: `{"41302":2}`. So a whole piece from season 2 on gives **100** stones, not 200. In season 1 it gives 40 Refined Ore, not 200.
- `events_modes.py`, Daily Dungeons: pieces that ascend to Mythic enter as `mythic / a_run` units of `DUNGEON_<tier>`. `dungeon melt` turns every unit into `a_run x 200` stones, so each ascended piece pays 200.
- The 2% whole piece in the rating reward has the same error, but small.

**How much hangs on it [numbers].**

| Season | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|
| Stones from ascended pieces | 5,735 | 29,418 | 57,357 | 86,698 | 111,588 | 139,745 |
| Stones from rating rewards | 6,618 | 12,153 | 12,948 | 14,419 | 15,923 | 16,893 |

- The plan sells about 468,000 stones for 4.68M of its 6.12M gross trade income (77%).
- After monthly tax, trade income is about 3.03M Dawnium. With the right yield it is about **2.37M (-22%)**.
- This touches most results since FG097 that depend on Dawnium: the Pact's worth (FG099), bought runs, and the value of Hard runs.

**The better sale [proven that it is allowed and not modelled].** `economy.py` `tradable` keeps only items in `FOLLOWED` or `TREE_MERGES`, so set shards cannot be sold at all.

- `TbTradingPostItemInfo`, prices per lot of 10: Mythic shards (620 to 626 and others) 250, Divine (631 to 636) 400, top Divine (637) 1,200, Divinecraft Stone (41302) 100.
- Per shard: Mythic 25 Dawnium sold, 20 as stones. Divine 40 against 30. Holyseal 120 against 100.
- Shards sell only in their own rank and days (`RankLimitOp` "=", `DaysLimit` to `RemoveDays`, INV001). Newest-tier runs fit that.
- Repricing the melted pieces at 25 a shard gives about 2.61M net, +235,000 on the corrected 2.37M.

**Possibly larger [guess on price].** Whole pieces can go to the Auction House (AH005).

- It has its **own** monthly tax bands (`TbTradeTaxRateInfo`, `Auction`: 10 / 20 / 30%, nothing higher). The Trading Post goes to 50% above 100,000 and 70% above 200,000. `TradeUtils.GetMonthlyIncome` counts income per trade source.
- The plan is above 200,000 gross a month for most of seasons 4 to 7, so each further Trading Post sale keeps only 30%.
- No real auction price has been measured (GR008). Do not build this before one has.

**Smallest test that would prove it wrong.** Look at the melt preview of one Champion or later Mythic piece in the game: 50 shards, or 100? One look settles the error. For the sale: add `sell shard` uses, fix the yield, play the same plan with and without the new uses.

### 2. Gems

**[proven]**

- `power_systems.py`, gems: 8 steps, each raising all 8 gem kinds together. After 2,976 tier 1 gems nothing can take another.
- `strength.rs`, `full_build`: `m.gems.lines.iter().take(sockets)`. One gem per kind, so never more than 8, however many sockets are open.
- The game allows 1, 2, 3, 4, 4, 5, 6 gems per piece in seasons 1 to 7 (`TbAstrologicalSeasonConfig.InlayGemCount`), so 5 to 30 on five pieces. A kind fits several pieces (`TbGemPartInfo.InlayEquipPos`: Ruby in Main, Boots and Off-Hand). The client's `InlayGem` has no check against the same kind twice.
- With fewer than 8 sockets open, the first kinds in the list are used, not the best.
- Tier 5 gems trade at 1,800 Dawnium from day 14 (5005, 5105 ... 5705). `tradable` leaves them out.

**[numbers]**

- The saved plan finishes the gem ladder on **day 120** and ignores gems for 498 days. About 13,000 more tier 1 gems arrive after that, 13.4 a day of them from Crucible of Hieromon and Split Mirage.
- Filling the sockets with what is there gives +0.0072 on average: season 1 +0.001, 2 +0.001, 3 +0.006, 4 +0.011, 5 +0.009, 6 +0.008, 7 +0.008.
- After that about 5,000 tier 1 gems are still idle at the end, about 138 tier 5 gems or 250,000 Dawnium gross.
- The gain is small because `Base*Percent` raises only the level's own stats: 1% on all four is worth 0.03% Power on day 46 and 0.002% on day 618. My sum leaves out the damage, crit and damage-reduction lines.

**Against it.** SC007 found that selling every tier 5 gem changed nothing in the old day planner. That planner was not out of uses for gems on day 120. Buyers are an assumption, as for ingredients.

**Smallest test.** In the game: put the same gem kind in two pieces. In the code: ask `strength.exe` for one day-315 account with 8 and with 20 tier 8 gems. Under +0.4% proves my size wrong.

### 3. The Off-Hand should lag

**[proven]**

- The Off-Hand's main and second-stat curves are 0.4 times those of the other four (curves 1504 to 1004, 1554 to 1054, and so on).
- All five cost the same: every `TbEquipUpgradeBlessMatInfo` row has one `EquipPoses` list with all five. Silver level 1 is 9,280 Raw Ore and 18,560 Rolla for each.
- The client has no gap rule between pieces. `PlayerEquipDataExt.CanUpgradeBlessLevel` only asks that all are at the normal cap before Season Levels start, and `TbSystemLevelGapLimitInfo` has rows for Fantomons, skills and relics, none for gear.
- `slots.py` and `combat.rs` `raised()` let pieces differ by one level at most. The Off-Hand goes last, but must be bought before anyone's next level.
- Season gear cost rises at most 2.49 times within a season (season 1: 9,280 to 23,105). That is below 1 / 0.4 = 2.5. **On gear stats alone, an Off-Hand Season Level is never the best buy** until the others are nearly full.

**[numbers]**

- Same ore on four pieces: in a season that reaches level 82 on five, four reach about 100. That is about 10 to 13% more gain from Season Levels.
- With FG037 (+5 levels = +0.6 to +0.8%) this is about +1 to +1.5% at the end of seasons 3, 4 and 7, less in 5 and 6, almost nothing in 1 and 2. Over all days about +0.5%.
- What is lost is small: the five-piece resonance is +2% of one base stat per 5 levels (`TbEquipResonanceInfo`).

This is a wider case than the Off-Hand below Elite, which you already know. There the client also refuses the upgrade while the slot is empty, so the planned levels are not only worthless but impossible.

**Smallest test.** One Power question: a day-214 account with season gear 82 on all five, against 102 on four and 0 on the Off-Hand. If the second is not at least 0.5% stronger, drop it.

## Question 1: what else was missed

- **Trading Post shelves are not modelled [proven].** `TbGameSettings.TradingPostSetting`: 8 shelves, 16 more only with the paid perk, a listing lasts 24 hours. One listing holds `SellCountMaxLimit x TradeFixedCount` (1,000 stones, 99 tier 5 gems). The plan needs a median of 16 to 34 listings a day, mostly small lots of different ingredients, and more than 8 on nearly every day. If goods sell within hours the shelves turn over and this costs little; if not, the small ingredient sales are too optimistic. Stones need only 1 to 3 shelves.
- **Demand for stones [guess].** The plan sells about 1,500 stones a day in season 7 at the standard price. No number we have shows that buyers exist for that.
- **Order of work.** Do item 1 first. All prices of Dawnium, and so the size of every other idea, depend on it.

## Question 2: system by system

| System | Verdict | Basis |
|---|---|---|
| Player level, rank, cart, tools, stamina | right, nothing found | read against tables |
| Gear, normal and Season Levels | **wrong**: pieces may differ by any amount (item 3) | proven |
| Gear refinement | right as steps. But with half the stones it is shorter still; FG145 already has it short 100% of days | proven / numbers |
| Skills, normal and season 1 | **too strict**: no gap rule, slots may differ freely | proven |
| Skills, season 2 on | **too strict**: the table allows about 10 levels apart within a band, we allow 1. Later levels give more per essence, so depth first is better. Small: FG037 has +5 levels at +0.1 to +0.2% | proven / numbers |
| Relic slots, season 2 on | right: at most one level apart | proven |
| Relic slots, normal and season 1 | **too strict**: no gap rule (`TreasureHelper.CheckLevelLimits`). Gain: guess, 0.2% | proven / guess |
| Gems | **wrong** (item 2) | proven |
| Fantomon level | right | read |
| Fantomon ability trees | **coarse**: one step is 10 node levels (10 rows of `standard_trees` a step, `range(0, len(t_rows), 10)`); `TbPetAbilityPropInfo` sells single levels (1540 x 2 for node 1 level 1, again for level 2, and so on). The same kind of miss as the slots. Worth a try: trees matter (FG053, +1.4 to +2.7%), but the gain from finer steps is unmeasured | proven / guess |
| Relic pulls, prayers, Fantomon pulls | right: 10 at a time is how they are sold or close to it | read |
| Affinity | coarse (300 points a step), harmless | guess |
| Cooking, recipes | right, apart from the shelves | read |
| Daily Dungeons | runs and gates right; **melt wrong** (item 1). Nightmare not modelled (known, FG029) | proven |
| Shops with changing discounts | **averaged**: the General Shop's Stellatie-type goods cost 0.5, 0.4 or 0.3 of full price (`TbShopGoodsPriceOffInfo`), and we pay the mean. A player buys the cheap draws. Small; the odds are assumed (FG072) | proven / guess |
| Trading Post | tax bands right; shelves, gems and shards missing | proven |
| Auction House | not modelled | proven |
| Guild, guild boss, Legion Boss | cannot tell: rest on assumed members and damage | |
| Events, hunts, Side Islands, Demon Battlefield | right as far as read | read |
| Activity leaderboard | small bug: `getattr(c, "rank_bracket", 100)` does not read `c.config`, so the setting has no effect | proven |
| Achievements, Summon Crystals, Material Realm | gaps already on your lists | known |

## Question 3: did the slots break anything

`slots.py` itself is sound: `needs`, `within`, uses' `needs`, counts and last-slot gives are all converted **[proven]**. Three places in `one_plan.py` still think in levels:

1. **Ladders nobody has started yet grow five to twenty times slower [proven].** `chunks` offers `a + sum // 2 + 5` *steps*. For an untouched ladder that is 5 steps. It used to be 5 levels; it is now 1 gear level, 5/8 of a skill level or a quarter of a relic level per planner step. The saved plan has season 1 gear and skills and season 2 refinement at 0, exactly the ladders this hits. Fix: `5 x slots`. Test: print the number of offered steps per untouched ladder.
2. **Twenty steps in one piece [proven].** When more than one slot is bought on a day, up to 20 become one piece: 4 gear levels, 2.5 skill levels, 1 relic level. Freedom is lost at season starts, where most is bought. Fix: cap a piece at one level's slots.
3. **`need` in `build` is safe but too strict [proven].** A piece needs the whole piece of the other ladder that contains the level it asks for, so it can wait for up to 19 slots it does not need. Fix 2 removes most of this.

The shared slot order is otherwise fine. Below Elite the plan buys Off-Hand slots the client refuses.

I did not check the prices shown to the player.

## Question 4: can a remembered answer be wrong

**No wrong answer found.** Read, not tested.

| Store | Verdict |
|---|---|
| `combat.rs` `best_pair` | Safe. Everything asked follows from rank and class, which are the key |
| `strength.rs` `weights` | Safe. The bare account has only rank, level and class; the objective is in the key |
| `refine.rs` `odds` | Safe. The costs are the key |
| `refine.rs` `cached` | Safe today. The curve is worked out from the *rounded* worths that form the key, so it never depends on who asked first. Costs are not in the key; the only caller (`combat.rs` `rolled`) always passes the same ones. Add them before a second caller appears |
| `rules_engine.rs` `geometries` | Safe. `Shape` compares every field, and id and centre are in the key |
| `json.rs` `Shared` | Safe where used. Two places in the other engine match on lists without `own()` (`battle.rs` 162 and 233, `game.rs` 109) and would misread shared data. They do not get any now |

One weakness: none of these keys knows about the tables. That is fine as long as one process loads one set of tables.

## Question 5: is "new only" safe

- **Can a run that is lost slip through? No [proven].** `proven` returns only after a pass with `every == "all"` that changes nothing, and that pass plays every planned run. "New only" merely saves time before it. Results are remembered by rank and Power rounded to 1; two different accounts could share that, but it is very unlikely.
- **Can it swing for ever? Nothing forbids it [proven], and it is unlikely [guess].** In `dungeon_asks` the asked Power can also go *down*, when a later path shows a win at less Power. Each pass narrows the gap between the highest loss and the lowest win above it, so it should settle, but there is no limit on passes.
- **Fix:** inside `proven`, only ever raise a requirement, and stop with a message after 10 passes. Lowering belongs in `settle`, which checks the score.

## Question 6: which way

**Pick c: many small changes judged by the playback, with the solver's prices only choosing what to try.**

**Why the promise fails.** Loss = promise x share - played change, for the 14-day pieces from 18.6374 **[numbers]**:

| Share done | Promised | Played | Lost |
|---|---|---|---|
| 0.4 | +0.0181 | -0.0026 | 0.021 |
| 0.6 | +0.0272 | +0.0024 | 0.025 |
| 0.8 | +0.0362 | +0.0016 | 0.035 |
| 1.0 | +0.0453 | -0.0226 | 0.068 |

If gains merely overlapped, the loss would grow with the square of the share: 0.4 would lose 0.011, not 0.021. About 0.02 is lost at any size. So better worths (the third part of b) cannot close the gap alone. The fixed part fits things that jump **[proven to exist, their sizes not measured]**:

- **Parts.** Pieces and uses are rounded (`plan`: `floor(x + 0.5)`; `yplay.rs`: `wanted`). Your own whole-number test had 0.0506 of 0.0679 in parts of levels.
- **Claims.** `yplay.rs` `claim` keeps materials for the earliest due upgrade. One that is slightly short holds up all later ones.
- **Doors.** `build` checks each piece's own Power door at the *old* Power. Areas and planned dungeon runs are not checked when other moves lower the Power of those days, and moves of up to 60 days later are offered. Opening an area earlier is worth nothing to the solver either.

*Test:* for the 1.0 plan, count the days on which the region differs from the start plan, and the dungeon runs not made. If both are zero, doors are not the cause.

**Why not a:** it took four rounds to get right on 113 days, does not know slots, and still has the doors and claims problem. **Why not b:** "Unknown" and the left-out columns make the prices poor, but better prices do not repair a loss that comes from jumps.

**How to choose the changes from prices**

1. Keep one solve, 7-day width, as now. Take its prices, not its plan.
2. For each move of one slot or level: value = worth gained - cost at the prices on the new day + cost at the prices on the old day. Keep the best few hundred, at most a few per ladder and fortnight.
3. Make each one pay for itself. If it lacks a material, add the cheapest source at the prices, or move the ladder with the lowest value per cost later. `year_plan.exe` already works out how to pay for a plan (`buy`); use that on the window.
4. Play each from its first changed day. `parts` already does this: 267 pieces in 130 s, about 2 a second.
5. Accept the best, then add others that do not touch the same days, as `in_parts` does. Lower the value of kinds that keep failing.

**Cheap first step [proven gap].** `in_parts` only gets the plans at share 1.0 (`SHARES[0]`), the worst of the four. Give it the 0.6 plans too.

*Would prove the pick wrong:* 300 such changes from 18.6374 in the time of one step, gaining less than the +0.0121 of `in_parts`.

## Question 7: the next gain in time

1. **Fewer rows through overlapping windows.** Pieces move at most 14 days, yet every step solves 618 days at once. Solve about eight windows of some 100 days with 20 days of overlap, two to four at a time. Hold the stock at each window's end at what was played. Interior-point time grows faster than size, so this should be several times faster and need much less memory **[guess on size]**. Monthly and season limits must be split by what the rest of the plan uses. Test: one window alone; compare its prices with the full solve.
2. **Let in the right columns [proven].** `grow` picks the 40,000 left-out columns by `abs(rc)`, which is per unit of each use. One Dawnium and one dungeon run are not comparable. `room` (gain x how much fits) is worked out two lines earlier and only summed into `bound`, which is never reported. Choose by `room`, and print `bound`: it shows how far off the prices are.
3. **Starting from the last answer does not help this solver.** HiGHS' interior-point method cannot use a starting point. That only pays with simplex or a first-order method.
4. Grouping far days saves little once windows are in.

With pick c, prices only rank candidates, so one rough solve can serve several steps.

## Not checked

- Nothing was played or solved. All Power gains are arithmetic on a saved plan.
- Whether buyers exist for shards, gems or stones, and at what price.
- In-game proof of the 50-shard melt and of two gems of one kind. Both are read from tables and client code.
- Gain from finer Fantomon tree steps and from uneven relic slots.
- Guild and Legion Boss assumptions, `plans/whole_calc/`, most of `frame.py`, and the prices shown to the player.

## Added later (2027-01-01): where the promised +0.0453 goes

Worked out from the saved files of the 618-day step (start 18.6374, 14-day width) by arithmetic: no solver, no playback. Worth of levels = the step's own Power answers, each ladder alone. Share 0.4 is the one whose play was kept, so only that one can be followed to the end **[numbers]**:

| Share 0.4 | Mean log Power |
|---|---|
| Promised (0.4 x 0.0453) | +0.0181 |
| After rounding to whole levels, as written in the plan | +0.0140 |
| Levels really reached when played | -0.0032 |
| Played | -0.0027 |

- **The worths are right:** levels reached predict the play within 0.0005. Adding up single worths is not the problem.
- **Rounding is the smaller part:** 0.0079 of 0.0453 at full size. This replaces the 0.0506 of 0.0679 from the older 113-day test for this step.
- **Season upgrades before their Season Level:** 0.0124 of 0.0453 at full size, 0.0048 at 0.4 (3-day width: 0.0122 and 0.0048). Season 6 relics are planned at 21 and 35 of 60 slots on days 431 and 432; Season Level 1 comes on day 433, in the start plan and in the play. Likely cause (read, not tested): `build` lets automatic ladders (`free`) move earlier in parts, and the order rows then allow the same part of what needs them; `plan` never writes those moves down.
- **Daily Dungeon levels not reached:** 0.0120 of the 0.0172 lost between plan and play at 0.4. The runs stay in the plan, but Power is lower on the days around a door. Day 434: region 834 instead of 836, 69 fewer dishes, dungeon 123 at 0 instead of 51, Power 352M instead of 388M; that dungeon ends at 16 in the 3-day plan, 51 at the start. Which move lowers the Power first was not traced.

Fixes to try, in this order: an automatic level may not open anything before the day it was really reached; then, no step may lower Power below a door on the day the start plan passed it. Test both on days 1-113 first.

### Tried (2027-01-01): automatic levels open nothing early. No gain, taken out again

`build`: `if m in C and not s.L[m]["free"] and v<=C[m][-1][1]:` in place of `if m in C and v<=C[m][-1][1]:`. Days 1-113, same start 15.0926, four steps, 3 threads, no fights **[measured]**:

| | Promise of step 1 (14 days) | Played after steps 1, 2, 3, 4 | Best | Time |
|---|---|---|---|---|
| As it was | +0.0611 | 15.1099, 15.1247, 15.1315, 15.1313 | 15.1315 | 115 s |
| With the change | +0.0473 | 15.1062, 15.1163, 15.1248, 15.1291 | 15.1291 | 120 s |

The promise gets more honest, the plan does not get better: -0.0024 after four steps, though the changed one was still gaining. Later steps promise almost as much as before (+0.0510 against +0.0569 at step 4), so this is not the main cause. Only two season starts fall in these days; seasons 3 to 7 not tested. The delayed regions and dungeons are next: in steps 2 to 4 nearly every whole step plays worse than its start.

### Built (2027-01-01): upgrades first, then the dungeon that they open

Traced on days 1-113. Every large group of dungeon runs that was planned but not made fell on a day on which Power passed that dungeon's door (days 5, 24, 62, 106). The playback did the day's runs before the day's upgrades; the planned dungeon was still closed, so the runs went to an older one. The solver counted on the evening's Power. Now a planned dungeon that is not open yet waits until the evening's upgrades are made; only when nothing moves any more does an older one get the runs. In `yplay.rs` (`hold`) and `frame.py` (`upgrades_first`) **[measured, no fights]**:

| | Before | After |
|---|---|---|
| The saved plan, days 1-113, nothing solved anew | 15.0926 | 15.1020 |
| The saved plan, days 1-618, nothing solved anew | 18.6374 | 18.6451 |
| Best after four steps, days 1-113 | 15.1315 (115 s) | 15.1407 (121 s) |

One plan tuned to the old order got worse (15.1291 to 15.1195): an extra Season Level took the experience of a player level, which came a day late and with it region and rank.

**Fantomon Ability Trees node by node.** One step was ten nodes; now one (`power_systems.py`, `strength.rs`; `search.read` turns old saved plans into nodes). Four steps: 15.1416 in 122 s, against 15.1407. `year_parity.compare`: Rust and Python the same on all levels and Power, 113 and 618 days, both ways of playing.

**Looked at, not the cause or not worth it:**
- Rounding of levels in `plan` (at 0.5, 0.3, 0.1, 0.001): 15.1091 to 15.1100 with the 14-day width.
- Solver pieces of at most 5 instead of 20 levels: 15.1426, but 183 s instead of 121 s. Left at 20; within a piece single slots were already bought one by one.

Before these changes: `plans/engine_before_upgrade_first`.

- "Automatic levels open nothing early" (above), tried again with the new order: 15.1401 in 129 s against 15.1416. Still no gain, left out.

**With every fight fought** (days 1-113, `proven`, 1366 fights and the planned dungeon runs, all won at the end): saved plan 15.1025 to 15.0987, the four-step plan 15.1416 to 15.1357. The fights cost 0.004 to 0.006. The old order's best plan was not put through the fights.

**Still open:** the first step promises about +0.05 and brings +0.014 to +0.017. This fix explains only part of that. Not run: a solver step over all 618 days; no saved plan file was made anew.

## Why it overpromised and where the domino effect came from (2027-01-01) [measured, days 1-113]

A promised gain that does not come was given its reason, day by day, and the changed purchases were put back kind by kind.

1. **A door paid for with what is behind it (the domino effect). Fixed**, `one_plan.py` `own_door`. An Auroradrasil hunt opens its next tier once enough is spent in it. The solver dropped the first tier's purchase and paid the entry with a part of a reward that this very entry opens the same day. In the playback the hunt never opened: seven rewards gone, prayers and badges late for the rest of the span. Putting the 16 changed hunt choices back turned a step from 15.1244 into 15.1486. Now what an offer gives on the day it opens does not count for its own opening until the next day. The same full step from 15.1434: -0.0286 before, +0.0087 after.
2. **Worths were asked every 25 days only. Fixed**, now every 5 (`EVERY`). Ability tree pieces counted about four times too much (0.0107 against 0.0027 with daily questions). First step, 14 days wide: promise 0.0604 to 0.0514, played +0.0160 to +0.0193. Every day: +0.0200, but 32 s instead of 10 s to build.
3. **A started Season Level went on into the player level. Fixed**, `season.py`. Game text: "any Blessing EXP beyond your current level will award proportional points", and the reset at the season's end. Now it gives its part of the Season Score and the bar is empty. A (not proven, server side): that nothing of it stays. Points at the price of the last level, the dearest. Saved plan, 618 days: 18.6452 to 18.6436.
4. **Still there: Season Levels and player levels counted in part** (0.6 of a level opens 0.6 of what needs it): about 0.0155 of a gap of 0.0256. Closing it for upgrades ("automatic levels open nothing early") gives an honester promise but not a better plan, third time tried: 15.1456 against 15.1481.

Four steps, days 1-113, no fights (the rules changed at 3, so the first two rows are not exactly comparable):

| | Best | Time |
|---|---|---|
| Upgrades first, single tree nodes | 15.1416 | 122 s |
| + Power every 5 days | 15.1437 | 162 s |
| + started Season Level | 15.1434 | 159 s |
| + own door | 15.1481 | 153 s |

Full steps of 14 days now: +0.0166, +0.0082, +0.0051, but the fourth still loses 0.0172: at least one more such mistake. Find it the same way (put changed kinds back one by one).

Wrong guesses on the way: purchases of less than one whole (11,524 of 17,824) are not the main cause, making them whole in the plan brought back 0.0054 of 0.0286; a price on every new purchase did not help.

**Speed measured:** one playback, Rust 0.6 s (113 days) and 3.5 s (618 days); Python 3.5 s and 20-28 s. Before these changes: `plans/engine_before_season_bar`.

## Hunts, Dawnium offers and a dungeon's own rewards; the playback in Rust everywhere (1 Jan 2027)

Every shortage of a step was traced back to where it began (scratch `root.py`). Same start (15.1481 over 113 days), one full 14-day step:

| solver | full step |
|---|---|
| before | 15.1369 |
| offers and own rewards fixed | 15.1406 |
| hunt tiers too | 15.1512 |

1. **Hunt tiers** (`one_plan.py` `build`, "a tier opens with what is spent in the tiers below it"). Tiers already open in the played plan
   counted as open for good, so the solver dropped the cheap purchases that had opened them. Now an offer can only be had as far as the
   tiers below it have paid for its opening. `own_door` covered new purchases only.
2. **Offers that come on one day in two or three** (`offered`, `luck`, the same as yplay.rs). The solver had half an offer on the days between.
3. **A dungeon opened by its own rewards** (`best_open`): if an older one was done that day, the newer one was not open.
4. Tried, no effect: rows that keep Power above the doors it opens. In the solver's sums Power never fell below them.

Still there: Season Levels counted in part, and uses smaller than one whole.

**Playback:** `Calc.play` now runs `year_plan.exe run` (`yplay.rs` `run`, rule check `verify`; `search.py` `run` reads it). The Python one is
`play_draft`: only for the solver's rough draft (parts of levels, stretches of days) and for year_parity.py. Levels, stocks, income, spending,
uses, relic draws and going on from day 61 are the same for 113 and 618 days; 618 days take 5 s in place of 33. The memory of the last run
(`remember`, `before`) is gone. Before: plans/engine_before_rust_play.

**04:41: the PC rebooted by itself** while four solver jobs ran at once (three widths and one more). One job at a time since, on one core.

## Four steps with all planning fixes, and the corrected melt (1 Jan 2027)

Four solver steps over 113 days: 15.1481 -> **15.1564** (+0.8% average Power), each step still gains (15.1182, 15.1405, 15.1494, 15.1564). Fights not fought on it yet.

**Melt fixed** (to-do 1): builder `gear_sources` exports `melt` (a whole piece: 50 shards = 100 Divinecraft Stone, season 1: 20 = 40 Refined Ore) and `loose`
(what shards enough for a piece pay more, Normal and Hard); `events_modes.py` pays `loose` with the run, whole pieces are worn first. Only those 44 entries of planner_model.json changed.
Same plans, nothing solved anew (played, no fights):

| plan | old melt | right melt |
|---|---|---|
| saved plan, 113 days | 15.1022 | 15.1013 |
| new plan, 113 days | 15.1564 | 15.1554 |
| saved plan, 618 days | 18.6436 | **18.5221** (-11.4% average Power) |

618 days: last evening 4.82 -> 3.20 billion; Divinecraft Stone in 473,000 -> 258,000; Dawnium in 3.71M -> 2.97M (-20%). **18.5221 is the baseline for the saved plan now.** It was
made for income that is not there, so a new solve should win part of it back. Before: plans/engine_before_melt.
The Python playback (`play_draft`) gets very slow on this plan (over 70 s for 618 days, upgrades waiting pile up); Rust 14 s.
Exes still hold the old planner_model.json (built in); the planner reads the melt through Python, so nothing in the plan depends on that. Next build takes it along.
