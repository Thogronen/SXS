# Optimising your next year from the tables (plan, 2026-12-26)

Goal: `notes\planner_needs_from_engine.md`, section 0. Horizon: server day 15 to 400.
Rule: every number comes from a table, the game's code or your capture. Anything else is marked **assumed**.

## Milestones (the short version)

| # | Milestone | Done when | Your part |
|---|---|---|---|
| 1 | It knows your account | Planner Power equals the game's, 413,748, and so does every source of it | Nothing |
| 2 | It knows what you earn and pay | Its forecast of a day matches your next recording | Record a day later on |
| 3 | Its fights match yours | Damage and results match recorded fights | A few fights when asked |
| 4 | It knows what each target needs | Each target (the hard dungeon too) has a date, stats needed and your gap | Say if a target is missing |
| 5 | It finds the plan | Best on a short stretch where every path is tried; different starts agree | Judge whether the advice makes sense |
| 6 | It stays current | A new recording gives a new answer | Record when things change |

## 1. What exists today (read from the code)

| Part | State |
|---|---|
| Plays your account to day 399 | Works. One run takes 72 s (measured today, 16 cores on this PC). |
| Choosing how to spend | **No search.** `planner.rs` holds one fixed way of spending and scores it. |
| How it values a purchase | Power at a goal two seasons ahead; takes the best Power per Dawnium each day. |
| Upgrades | Buys every affordable step, apart from a few holds. |
| Mop-up tools | Used the day they arrive. |
| Fights | Four fixed Mage skills. |
| Your account | Level, gear, relics, bag. Stand-ins for sets, Techniques, Charms, Fantomons, companions, map, cart, dishes. |

## 2. The moments (the things a path is judged on)

| Moment | When | Table |
|---|---|---|
| Rank eras | days 47, 114, 215, then 316 | TbRankKeepTimeInfo (3, 8, 35, 67, 101 days) |
| Rank-up cost and level cap | each rank | TbPlayerSubRankInfo |
| Season end and score | day 47, 114, 215 | TbAstrologicalSeasonConfig, TbAstrologicalSeasonTopAwardInfo |
| Regions and bosses | by level and rank | TbMapRegionInfo, TbStageInfo, TbStageMonsters, TbMonsterGroupInfo |
| Development caps | by season and level | TbSystemLevelGapLimitInfo |
| Events and their shops | by server day | TbActivityInfo, TbSeasonLoopActivityInfo |

Dates assume server day 1 = 12 December (**assumed**).
Season 1 score counts each season level as: player 100, relic 57, gear 38, Fantomon 14, skill 13.

## 3. Money in, money out

**Money in**

| Source | Table |
|---|---|
| Daily and other tasks | TbTaskInfo |
| Stamina nodes (grow with rank) | entity rewards × rank multiplier |
| Grand mines | TbMapPeriodicityInteractionInfo |
| Mop-up tools | TbMopUpDungeonInfo |
| Arena (you: top 100) | TbArenaDailyAwardInfo |
| Events | TbActivityInfo, TbSeasonLoopActivityInfo |
| Season awards | TbAstrologicalSeasonTopAwardInfo |
| Monthly pass | to be located |

**Money out**

| Spent on | Table |
|---|---|
| Gear levels | TbEquipUpgradeMatInfo |
| Skill slot levels | TbSkillSlotUpgradeMaterialInfo |
| Relics | TbTreasureLevelInfo, TbTreasureUpgradeInfo |
| Techniques and Charms | TbSkillRankInfo |
| Fantomons | TbPetFoodInfo |
| Pulls | TbTreasureGachaInfo, TbGachaInfo |
| Shops | TbShopGoodsInfo, TbQuickBuyInfo |
| Auction | TbAuctionGoodsInfo |
| Selling | your rank against the item's |

## 4. The choices the search makes

A choice is only searched if the tables make it matter.

| Choice | Why it matters |
|---|---|
| Use mop-up tools and stamina now, or after a rank-up | Yields grow with rank, costs do not. From Expert I: Expert II +16%, III +34%, Champion I +74%. |
| Gear, relics, slots: which first | They share Rolla and compete for the next fight. |
| Permanent levels or season levels | Season levels count for score, then reset. |
| Dawnium: which offer, now or later | Offers have dates, daily limits and rising prices. |
| Pulls: when, and on which region or class | Pools change with region; class badges unlock classes. |
| Sell or keep | Selling windows depend on your rank and the date. |
| Techniques and Charms: which to rank up | Changes the loadout, so it changes fights. |

## 5. How two paths are compared

No hand-set weights. For each path the run records:

1. which moments it wins, and on what day;
2. by how much: how many more hits you survive, how many fewer turns a kill takes;
3. each season's score;
4. permanent stats at day 400.

Paths are ranked in this order (you said it is probably a good approach):

1. strength at day 400: the hardest fights you can win, and by how much;
2. how early each region, rank and boss is reached;
3. the season scores.

What you still hold at day 400 counts too, or spending everything just before it would look good.
A reward missed or a target reached late already costs strength, so rule 1 sees it.

## 6. How the search runs

- **Fights become targets first.** For each moment, fights on the grid engine find the stats that just win.
  The search then checks stats against those targets, which is cheap. This is working backward from the target.
- **Exact where the problem allows.** Level ladders with known costs, and dated shop offers, can be solved
  completely (dynamic programming), not guessed.
- **Whole-year comparison for the rest.** Change one choice, play to day 400, keep it if it wins. Then change
  choices that depend on each other together.
- **Snapshots.** A change on day 200 replays from day 200, not from day 15.
- **Budget.** At 72 s a run and 16 at once: about 800 runs an hour, before snapshots. A long search runs
  overnight; the daily answer re-checks only the near choices.
- **Real fights check the winner.** The winning path's moments are fought again with your loadout.

**Proof.** The search alone cannot show that no better path exists. A second calculation can: write the same income,
costs and dates as one optimisation problem and solve it with an exact solver (integer programming). It gives a
ceiling no path can pass. The answer then reads "this path is within X% of the best possible", and where the ceiling
and the path meet, it is proven optimal. It covers the known-value parts; pulls stay averages. Not yet tried on this
data, so how close the two get is unknown.

## 7. Build order, each with its test

| # | Step | Done when |
|---|---|---|
| 1 | Your whole account into the planner | Planner Power on day 15 equals the game's 413,748, source by source (`handoff_year_planner.md`) |
| 2 | Every income and cost, with its date gate | A predicted day matches your next capture |
| 3 | Your loadout fights on the grid engine; loadout picked from owned skills | Damage matches captured fights |
| 4 | Moments and their stat targets | Each moment lists date, enemies, stats needed |
| 5 | Comparison of section 5 and the search of section 6 | A different starting order finds the same path |
| 6 | Answer: today's actions, why, and what is saved for which moment | Redone from each new capture |

First search test after step 2: tools and stamina now against holding them to day 47.

## 8. What the tables do not hold

| Unknown | How it is handled |
|---|---|
| Server start date | **Assumed** 12 December; to be checked against your capture |
| Market and auction prices | **Assumed**, from what captures show |
| Pull results | Expected values, then checked over several random runs |
| Mop-up and tap payouts (server draws them) | Table averages, checked against your gains |
| Events not yet in the tables | Left out until an update adds them |
| Teammates in team content | Real players about your level |
