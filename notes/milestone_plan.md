# Milestone plan (2026-12-23)

Goal: stay ahead on levels, be as strong as possible for your level as early as possible, keep a good lead, prepare for season end.
Source: Rust planner (`plan_opt`), free-to-play Mage then Sorcerer. All day-by-day figures are model results with an uncalibrated fight model.

## The main finding: there is no idle wait
XP past your rank's cap is not lost. At the last sub-rank of a season (Expert III, Champion III, Master III) it becomes **Season Levels**. They add stats while the season lasts, then turn into Primostars for the Astral Pact, which is permanent. Once every skill slot is at the cap, Battle Essence buys season skill levels too.

| Season | Rank | Opens at level | Ends (next rank opens) |
|---|---|---|---|
| 1 | Expert III | 100 | day 47 |
| 2 | Champion III | 130 | day 114 |
| 3 | Master III | 160 | day 215 |

At the reset, unclaimed Bed XP and stamina are cleared. The season follows the server's rank, not yours (PL029); season 1 is Witching Hours. Resources: `resource_plan.md`.

## Unlock days: what each needs
| Day | Promote to | Level | Rolla | Materials | Model on the evening before |
|---|---|---|---|---|---|
| 4 | Elite I | 40 | 20,000 | 40 Bellflower, 5 Mantis Scythe | ready |
| 12 | Expert I | 70 | 64,800 | 50 Copper Rose, 5 Spiky Ball | ready |
| 47 | Champion I | 100 | 179,800 | 50 Ocean's Tear, 5 Shell Shard | ready |
| 114 | Master I | 130 | 297,000 | 50 Misty Dream, 5 Tattered Talisman | ready, but see the risk below |
| 215 | Paragon I | 160 | 589,800 | 5 Fallen Crest, 5 Micro Mass | ready, but see the risk below |

Promote at the 08:00 reset on the day itself. Master is the big jump: its rank multiplies damage against Champion monsters, so Loong Haven (289-292 regions cleared all through the wait) goes to 395 regions within two days. Power alone does not do this.

**Risk to check in game:** the game's list of where to get Misty Dream and Tattered Talisman names only deep Loong Haven areas, and for Fallen Crest and Micro Mass only Aethyris areas. The model cannot reach those areas in time, but farms the items anyway. Misty Dream is already needed for Champion II (30 of them), so **check around day 50** that you can get it (and, before day 215, the Aethyris items). If you cannot, pushing into Loong Haven becomes the first job.

## The window day 71 to 114
1. **Day 62:** Champion III. From here, farm the Master I materials with stamina (about 900 stamina for both, at the assumed drop chance).
2. **About day 72:** level 130. Keep playing: collect the Bed whenever you like, keep using the 2 h speed-up, clear objects and fights. All of it is Season Level XP (about 20 season levels by day 113).
3. **All window:** skill slots at 130, then spend Battle Essence on season skill levels (about 20 per slot by day 113).
4. **Do not** spend Fantomon treats past the cap; they are worth real levels after Master.
5. **Keep** 297,000 Rolla.
6. **Day 113, then again just before 08:00 on day 114:** collect the Bed, use all stamina. Both are cleared at the reset.
7. **Day 114, 08:00:** promote to Master I.

The same routine applies before day 47 (Expert III, level 100 from about day 27) and, briefly, before day 215 (level 160 comes only around day 200).

## Season skill levels
In season 1 the planner now spends stamina on Raw Ore for gear (the Refined Ore node makes +130 reachable), so it buys no season skill levels then. In season 2 it buys about 20 per slot. This is a fixed rule, not a search; the earlier spend-or-keep comparison was made before the ore node was known.

## Power at key days
| Day | Power | Gear + |
|---|---|---|
| 46 | 1.68M | +99 |
| 47 | 1.76M | +102 |
| 71 | 3.12M | +121 |
| 113 | 4.25M | +130 (cap) |
| 120 | 4.53M | +147 |

## What runs short
- **Rolla** for relic slot levels and Carts.
- **Raw Ore** early, while gear is still climbing.
- **Stamina just before a promotion**, if the materials are left to the last day.
- Details: `resource_plan.md`.

## Assumed, not from the tables
- A Season Level adds the same stats as an ordinary level. The Power gains above depend on this.
- The season skill score counts every one of the 8 slots. If it counts once per level, the score gain from spending is about eight times smaller; the Power gain stays.
- Primostars: the score divisor is unverified (AP001). With the divisor read as rate / 1000, seasons 1 and 2 give about 46 and 183.
- Season Fantomon levels are not modelled (the Fantomon does not stay at the cap).
- The spending policy (what to buy with Dawnium) was not searched again with Season Levels in the model.
