# Spending Dawnium: which strategy wins, and what to pay (2026-12-25)

Model results from a private copy of the planner on released data. Nothing is checked in game. Price limits for every shop and market line: `data\buy_limits.csv`.

## Plain answer
- **Nothing clearly beats the planner's own choices.** Also selling spare Mythic and Divine shards is the one addition worth making: about 10-13% more Dawnium at standard and high income, and Power level or up to 5% higher (inside the noise). At low income it changes nothing.
- **Sell everything, buy only relic badges:** as good as the planner to day 120 at low and standard income (a few percent behind at day 30 at standard). At high income it falls behind late (day 180: Sorcerer -14%, Warrior -7%).
- **Sell everything, buy gems instead of badges:** worse. Standard income: -4 to -6% at day 120, -11 to -14% at day 180. High income: -11 to -20% at day 180. Low income: from 5% behind to 2% ahead, about level at day 180. You were right that gems are worse.
- **Knowing every day's shop offers makes no measurable difference.**
- **A fixed buy list does about as well** to day 90 (within 2.5%). Later it ranges from 3% ahead to 13% behind, mostly inside the noise, and it can sit on unspent Dawnium for a while.
- **Fights barely differ:** the highest monster level beaten is within 1 level for every strategy at days 120 and 180.

## What to do (standard income)
| Item | Where | Verdict |
|---|---|---|
| Rare, Epic, Legendary, Mythic, Elemental Auroral Badge | travelling merchant | always buy |
| Rare and Epic Auroral Badge | daily shop | always buy |
| Rare and Epic Auroral Badge | home visit | buy (at some ranks Rare only at the cheaper price steps) |
| Legendary and Mythic Auroral Badge | home visit | buy up to the limit below; take the discounted steps |
| Rare Auroral Badge at 8 each | quick buy | where leftover Dawnium goes; nothing better left |
| Stellatie (50 each and up) | daily shop, home visit | only where the limit below reaches the price |
| Worn Knuckles | daily shop, home visit, quick buy | only at some ranks |
| Destiny Fruit, Gold Pickaxe, Iron Hammer, Sand Shovel, Rename Card, Quest Scroll, Shapeshifting Mirror, Refined Ore, tickets | Dawnium shops | skip (Sand Shovel is worth it in a few early rank cases) |
| Affection gifts (24 each) | daily shop | skip, apart from a few rank and class cases |
| Dish ingredients | Trading Post | sell, don't buy |

Price per unit offered: merchant Rare 2, Epic 6, Legendary 18, Mythic 40, Elemental 27; daily Rare 4, Epic 12, Stellatie 50; home visit Rare 4-7.2, Epic 7.5-13.5, Legendary 22.5-40.5, Mythic 50-90, Stellatie 50-90.

## Price limits by rank (Dawnium per unit, standard income; Sorcerer/Warrior where they differ)
| Rank | Rare | Epic | Legendary | Mythic | Elemental | Stellatie |
|---|---|---|---|---|---|---|
| Elite I | 17 | 32 | 70 | 118 | 209 | 74 |
| Elite III | 8 | 15 | 30 | 52 | 90 | 33 |
| Expert I | 7 | 17 | 31 | 59 | 92 | 34 |
| Expert II | 7 | 17 | 29 | 58 | 91 | 34 |
| Expert III | 8 | 26/19 | 43/32 | 84/60 | 131/99 | 59/40 |
| Champion I | 15 | 31 | 52 | 86 | 166 | 74 |
| Champion II | 8 | 16 | 28 | 47 | 86 | 40 |
| Champion III | 8 | 14 | 27 | 43 | 78 | 41 |
| Master I | 7 | 26 | 47 | 81 | 134/158 | 64 |
| Master II | 8 | 33 | 60 | 107 | 153 | 82 |
| Master III | 8 | 16 | 30 | 48 | 83 | 31 |

- A limit is relative: the item's Power divided by what the last Dawnium spent buys. It moves when that "next best thing" changes, so it jumps between ranks.
- **Budget hardly moves the limits** (Champion II Epic: 16 at low, standard and high). Budget changes how much you can take, not the price. If Dawnium is short, take the offers furthest under their limit first: merchant Rare (about 4x), Elemental (3x), Epic (2.7x), daily Rare (2x), then Legendary and Mythic.
- The buy/skip line for Stellatie and Worn Knuckles is close at many ranks; do not read much into it.

## Trading Post (buy below, sell from)
- "Sell from" = limit / 0.9 (lowest tax bracket, 10%).
- **Mythic set shards:** buy while a gear slot still lacks its piece of the current dungeon set; the model values them above the standard 25 at most ranks, and at nothing from Champion III to Master II. Once the piece is owned, sell spares. Shards are locked to your rank (`market_timing.md`).
- **Tier 5 gems:** judged alone, Ruby and Beryl come out above the standard 1,800 from Expert I on (Beryl not at Master III). **Do not act on this:** the runs that kept and bought gems ended weaker. Buying a few gems next to badges was not tested.
- **Ingredients:** worth under 4 Dawnium each to your own known dishes, far below any market price. Sell at any price.
- **Divine shards, pet essences, cooked dishes, gift boxes, Divinecraft Stone:** not valued ("not tested").

## Rolla and token shops
Judged by Power per coin only; no strategy run changes them.
- **Rolla (general shop):** buy Stellatie, Rare badges, Battle Essence, mostly Chrono Sand. Skip Stone, Wood, Basic Treats, mostly Bond Trinket.
- **Arena:** Elemental badge, Rare badge, Stellatie. **Guild:** Rare badge, Stellatie.
- **Island shops:** Stellatie, Epic and Mythic badges first (Warrior puts Stellatie later); Legendary badges, books and gifts with leftover tokens; skip ingredients, recipes and cosmetics.

## Saving up
- **Nothing found that needs Dawnium saved.** No rank promotion costs Dawnium. Lucky Bingo does not count Dawnium spent (AU006; tickets count Destiny Fruit), and no other table task does.
- Not looked at: the Dawnium recipe shop (800 to 4,800 a recipe) and event shops outside the planner's offers.

## Income (Sorcerer, by day 120)
| Income level (sale price) | Dawnium received | of which ingredient sales |
|---|---|---|
| low (table minimum) | 157,000 | |
| standard | 295,000 | about 164,000 (gems about 63,000) |
| high (table maximum) | 474,000 | |

Income rests on every listing finding a buyer at that price. Selling is about half the game's Dawnium or more, so these totals are only as good as that assumption.

## Tables
Power against the planner's own choices in the same shop world: mean difference, standard deviation in brackets, 8 worlds. Days 30 to 180. "relics" = only the five badges; "gems" = keeps and buys tier 5 gems, no Dawnium shop buying.

Planner's Power (Sorcerer, standard): day 30 0.90M, 60 1.95M, 90 3.46M, 120 4.16M, 150 5.96M, 180 9.95M.

### Sorcerer
| Income | Strategy | 30 | 60 | 90 | 120 | 150 | 180 |
|---|---|---|---|---|---|---|---|
| low | know the shops | -0.1 (0.2) | -0.2 (0.3) | -0.5 (0.8) | -0.2 (0.2) | -0.5 (0.7) | -2.6 (4.6) |
| low | planner + shards | -0.1 (0.2) | -0.2 (0.3) | -0.3 (0.8) | -0.0 (0.3) | +0.4 (1.9) | -1.2 (7.8) |
| low | sell all, relics | -1.5 (0.3) | -0.0 (0.4) | -0.5 (0.7) | +0.3 (0.4) | -0.6 (0.8) | -3.4 (8.6) |
| low | sell all, gems | -2.3 (0.2) | -1.5 (0.4) | +2.1 (0.9) | -0.7 (0.3) | -0.3 (0.8) | +0.9 (5.8) |
| low | fixed list | -0.8 (0.2) | +1.1 (0.5) | +2.3 (0.8) | -0.1 (0.6) | -0.3 (0.8) | +2.7 (8.5) |
| standard | know the shops | -0.3 (0.4) | -0.2 (0.4) | -0.5 (0.7) | -0.2 (0.4) | +0.3 (1.3) | -1.7 (3.7) |
| standard | planner + shards | -0.3 (0.4) | -0.1 (0.3) | +0.3 (0.5) | +2.2 (5.1) | +2.1 (2.8) | +5.0 (9.7) |
| standard | sell all, relics | -3.0 (0.3) | -0.3 (0.4) | +0.1 (0.5) | -1.2 (2.4) | +0.3 (1.1) | -4.2 (7.6) |
| standard | sell all, gems | -3.8 (0.4) | -2.2 (0.4) | -1.1 (0.5) | -3.8 (2.3) | -3.6 (1.0) | -14.3 (5.6) |
| standard | fixed list | -1.9 (0.6) | +1.2 (0.4) | +1.5 (0.6) | -0.4 (2.5) | +1.2 (1.1) | -3.4 (9.2) |
| high | know the shops | +0.0 (1.0) | +0.6 (1.7) | -0.4 (0.7) | +0.0 (0.5) | -0.7 (3.5) | +0.2 (4.3) |
| high | planner + shards | +0.0 (1.0) | +0.2 (0.5) | +0.9 (0.4) | +1.3 (1.5) | -1.7 (5.9) | -0.7 (5.0) |
| high | sell all, relics | -2.3 (1.0) | +0.1 (0.3) | +0.6 (0.8) | -1.5 (2.3) | -6.5 (4.3) | -14.2 (8.1) |
| high | sell all, gems | -3.4 (1.0) | -2.5 (0.3) | -3.3 (0.8) | -5.8 (0.7) | -12.7 (3.4) | -19.7 (3.5) |
| high | fixed list | -0.5 (1.4) | +0.3 (0.2) | +2.5 (0.8) | +1.5 (1.1) | -5.4 (4.7) | -12.7 (7.8) |

### Warrior (approximation, see below)
| Income | Strategy | 30 | 60 | 90 | 120 | 150 | 180 |
|---|---|---|---|---|---|---|---|
| low | know the shops | +0.0 (0.3) | -0.2 (0.4) | -0.3 (0.3) | -2.1 (3.2) | -1.7 (2.6) | -0.8 (4.1) |
| low | planner + shards | +0.0 (0.3) | -0.2 (0.4) | -0.3 (0.3) | -1.1 (4.6) | -1.1 (3.5) | +1.0 (7.8) |
| low | sell all, relics | -0.2 (0.2) | -0.7 (0.3) | -0.7 (0.6) | -1.8 (3.3) | -3.7 (2.4) | -5.3 (4.8) |
| low | sell all, gems | -1.8 (0.1) | -3.9 (0.3) | -1.8 (0.6) | -5.4 (3.2) | -4.7 (2.6) | -0.5 (6.5) |
| low | fixed list | -0.1 (0.4) | +0.1 (0.4) | +0.2 (1.1) | -1.2 (3.3) | -3.3 (2.6) | -2.1 (6.4) |
| standard | know the shops | +0.1 (0.5) | -0.0 (0.1) | +0.0 (0.2) | +2.0 (3.4) | +1.3 (2.1) | -1.0 (2.5) |
| standard | planner + shards | +0.1 (0.5) | +0.1 (0.2) | +0.4 (0.4) | -0.3 (2.8) | +3.1 (2.2) | +4.3 (6.4) |
| standard | sell all, relics | -0.1 (0.5) | -0.3 (0.3) | +0.2 (1.0) | -0.9 (3.5) | -0.7 (1.5) | -6.2 (8.8) |
| standard | sell all, gems | -2.6 (0.5) | -5.4 (0.2) | -5.1 (0.6) | -6.1 (2.2) | -3.5 (1.3) | -11.2 (2.1) |
| standard | fixed list | -0.6 (0.7) | +0.1 (0.5) | -1.1 (1.9) | -3.3 (3.2) | -2.9 (2.9) | -10.3 (9.0) |
| high | know the shops | +0.3 (0.7) | -0.1 (0.2) | -0.2 (0.4) | -0.0 (0.7) | +0.3 (0.5) | -0.0 (3.9) |
| high | planner + shards | +0.3 (0.7) | +0.1 (0.1) | +0.2 (1.1) | +0.3 (2.4) | +2.8 (2.6) | +3.2 (8.9) |
| high | sell all, relics | +0.2 (0.7) | +0.3 (0.2) | -1.7 (3.2) | -3.8 (3.6) | -0.9 (2.9) | -6.6 (6.9) |
| high | sell all, gems | -2.8 (0.7) | -7.0 (0.3) | -6.5 (1.4) | -6.7 (1.7) | -5.8 (1.2) | -10.9 (4.8) |
| high | fixed list | +0.3 (0.8) | -0.2 (0.2) | -2.4 (2.6) | -5.9 (2.9) | -5.4 (3.9) | -8.3 (9.2) |

The "relics only" and "gems only" variants with normal selling are in `scripts\spend\work\tables.md`.

## Noise
- One run nudged by 0 to 100 extra Dawnium at the start spreads Power by under 1% to day 90, and up to 8.5% from day 120.
- With 8 paired worlds, treat differences under about 5% from day 120 as noise. See also SW-late in `facts.md` (about 12% on a single day-214 run).

## Not tested
- Real market prices, whether listings sell, and how one sale across a tax step is taxed.
- Selling cooked dishes (the planner never does), buying recipes, Luminium.
- Mixed gem and badge buying; saving for specific event shops.
- Warrior is approximated: Warrior class percentages, level curves, relic fight values and four skills placed in the Sorcerer slots, no elements. No element resistances for either class. Fight model uncalibrated.
- Rolla and token shop verdicts and Trading Post limits come from item values, not from strategy runs.

## Rerun
```
python scripts\spend\setup.py
python scripts\spend\grid.py --workers 7 --seeds 8
python scripts\spend\analyze.py
python scripts\spend\grid.py --workers 7 --seeds 8 --only list
python scripts\spend\analyze.py
```
`setup.py` copies `sim_port\rust\src` and patches the copy; `sim_port` is not changed. It needs rerunning after planner changes and deletes the old copy and its data.
