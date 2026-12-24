# How the planner decides what to spend (design, 2026-12-23)

Code: `sim_port\rust\src\planner\decide.rs` (new), used by `walk.rs`, `planner.rs`, `guide.rs`.

## The question every purchase answers
**How much strength, for how long, per unit of what it costs?**

`value = Power it adds x days that Power is ahead of what free play would give anyway`

Power is the game's combat rating, computed by the engine from the tables. The new part is the second factor.

## Days: how long a gain lasts
Counted from today to the **end of the next season** (the lookahead horizon).
- The current season's end and the next season's length come from the season rank dates in the tables.
- **Permanent and not covered by free play** (badges, Stellatie, dishes; gifts and any material that free income will not supply enough of for the levels this season opens): all the days to the horizon.
- **Permanent but free play gets there anyway** (for example Rolla or ore when income already exceeds every level still open this season): only the days it saves, `units bought / units earned a day`.
- **Capped today** (treats at the pet cap, sand at the relic cap): valued with the next rank's caps, counted from the day that rank can be taken.

**Battle Essence in a season is never "covered".** Past the permanent levels it buys season skill levels. Those reset, but their score becomes Primostars, which buy permanent Astral Pact levels. The score-to-Primostar rate is not in the planner's data, so it is not weighed more finely than that.

"Not covered" is worked out from: held + daily income x days left in the season, against the cost of every gear, skill, relic, pet and affinity level up to the season's top rank.

## Reserves: what is held back, and why
A reserve always names what it is for. Four kinds:

| Held | For | Rule |
|---|---|---|
| Rolla, ores, essence, promotion items | the next rank | the part of its cost that income will not bring again before the rank opens (already there) |
| Dawnium | better offers that are coming | see below |
| Battle Essence | next season's first skill levels | season skill levels vanish at the reset; before buying them, keep what the next rank's skill levels need and income cannot earn back in time |
| Stamina | a higher rank multiplier just ahead | see below |

### Dawnium
The daily shop, travelling merchant and quick buy are forecast day by day (which offer appears, its price, how many it gives, and the larger amounts at a higher rank). For an offer on sale today with value per Dawnium `v`:

`reserve = the most that better offers (value per Dawnium above v by 5% or more) will cost, up to any day of the next 30, minus the Dawnium earned by then`

The value of an item was measured on one block of it (about 1,000 currency's worth; relic and pet levels come in steps), so no reserve is held for more than one block, or for more than the season can still use. It is bought only if what is left covers the reserve. So Dawnium is never held "just in case": it is held for listed offers on listed days, and otherwise goes into the best thing on sale. Daily income is measured from the last 7 days.

### Stamina
Regeneration stops at 300; the bag holds 1,200 (granted stamina goes above 300). Stamina spent after a promotion farms more, because the rank multiplier rises. So when the next rank can be taken in `h` hours (level and materials ready, only its opening day missing), stamina is banked if

`(next multiplier / current - 1) x banked > regeneration lost while banking`

Stamina is also spent out before a season reset, which clears it.

## The next season
- Gains that stay (gear, skill, relic, pet levels, relics, dishes, affinity) count through the next season, so they beat anything that ends at the reset.
- Season skill levels end at the reset: they get essence only after the reserve above. In the 115-day run that reserve never had to hold anything, because income covers the next rank's levels.
- Dawnium carries over: the forecast runs past the reset, so offers early in the next season can hold Dawnium now.

## Where each purchase type stands
| Spending | Order |
|---|---|
| Gear, skill slot levels | they share no resource, so every affordable level is taken; gear waits only for a relic level that gives more Power per Rolla (same resource) |
| Island shop, guild shop, arena shop | highest value per coin or token (value as above, not today's Power) |
| Dawnium offers | highest value per Dawnium, subject to the reserve |
| Rolla shop, cart, dishes, recipes | unchanged |

## Why, in words
Every Dawnium and island purchase and every reserve records a sentence (what, how much Power, how many days, why held). `log` on `plan_opt` prints them; the hub's `guide` output carries today's.

## What this does not know (needs table values from the builder)
| Value | Table | Why it matters |
|---|---|---|
| Recipes sold for Dawnium on each new island (800 / 2,400 / 4,800) | TbShopGoodsInfo, shop 58, UnlockTimeConfig MapClassId | a permanent stat source worth holding Dawnium for; not in the model, so no reserve for it |
| Other Dawnium goods behind season or event conditions | TbShopGoodsInfo currency 2 | same |
| Stamina holding cap 1,200 | TbItemCountLimitInfo item 57 | typed in the engine |
| Which currencies reset at a season change | not found in tables | assumed: only Bed XP, stamina and season levels |

## Result against the old planner (115 days, 2026-12-23, model run, not checked in game)
| Day | Power old | Power new | | Season | Score old | Score new |
|---|---|---|---|---|---|---|
| 47 | 1,189,280 | 1,185,345 (-0.3%) | | 1 | 4,060 | 4,164 |
| 60 | 1,869,789 | 1,878,863 (+0.5%) | | 2 | 5,120 | 5,008 |
| 80 | 2,630,256 | 2,635,238 (+0.2%) | | | | |
| 100 | 3,127,330 | 3,142,364 (+0.5%) | | | | |
| 113 | 3,669,089 | 3,574,110 (-2.6%) | | | | |
| 115 | 3,603,401 | 3,548,511 (-1.5%) | | | | |

Levels and regions match on days 47, 80 and 100; day 60 is one level higher. Days 1 to 100: ahead on 40, behind on 56, average -0.15% (measured before the last speed-up, which moved later days slightly). So the rules now give reasons, but **do not make the account measurably stronger**, and are behind late in season 2.

Cause of the late gap (as far as measured): less Dawnium goes to Stellatie and more to Rare badges, Rolla and tools. Skill pulls pay off through class levels, which a 10-pull block does not see.

Run time for 100 days: 18 s old, 24 s new.

## Limits of the method
- "Power x days" is a ranking rule, not a simulation of the rest of the season. It does not see a gain unlocking a fight earlier.
- Future offers are valued at today's Power per unit.
- Income is assumed to continue at its recent rate.
- A block of 10 Stellatie misses the class levels that many pulls add up to, so pulls are likely undervalued.
- A lumpy item (a relic level needs a lot of sand) can look far better than it is when the held stock is just short of a step.

## Numbers typed into `decide.rs`
`FORECAST_DAYS` 30, `BETTER_BY` 1.05, `INCOME_DAYS` 7 (choices of method); `STAMINA_HOLD` 1,200 and `RELIC_SLOTS` 20 (table values not in the model export); the 20-cook limit when valuing a recipe.

Also needed from the builder: score-to-Primostar rate (`TbAstrologicalSeasonConfig`) and Astral Pact level bonuses, to weigh season score against Power.

## Season levels and Astral Pact (2026-12-23)
Gear, relic, Fantomon and skill season levels are bought when affordable, keeping what the next rank's permanent steps need beyond income. At season end the score (all slots) becomes Primostars, which climb the Pact ladder: stats, Bed experience and mop-up output are applied.
Assumed: cost per piece and per slot; four Fantomon slots level separately; score divisor = rate / 1000. Not applied: dungeon and gem bonuses, Bed overflow turning into Primostars.
Known weakness: stamina farms whatever is most days short, not what gains the most score per stamina.
