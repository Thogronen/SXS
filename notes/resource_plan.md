# Resource plan (2026-12-23, second round)

Question: is every resource used well, and what holds us back? Free-to-play Mage/Sorcerer, model results from `planner_run.md`.

## Seasons
The season follows the **server's** rank, not your own. Witching Hours (season 1) is server days 12 to 46 and ends at 08:00 on day 47 (2027-01-27 if server day 1 was 2026-12-12, which fits Expert I opening on 12-23). Season 2 ends on day 114, season 3 on day 215.

## Refined Ore: not short any more
The planner had missed the **Refined Ore map node**: 4 a day, about 120 each, no stamina, on every world map from Verdantglade (most areas can spawn one). It is now read from the game tables (`daily_nodes` in the exporter). With it gear reaches the cap (+130 by day 113) and about 24,000 ore is left over by day 120.

The one-time sources (tasks 9,590, Daily Dungeon grades 8,220, Fantasia Ascent 3,705, free battle pass 3,360, stages 3,000, dialogue 960) are still not modelled; they only matter early.

## Finding the ore node
No fixed spots and no positions in the tables: areas can spawn one (Verdantglade 65 of 81, Cinder Ridge 76 of 105, Aqualis 90 of 111). Your Fantomon can collect it as you pass (Fantomon Map Auto Pick).

## Source check (second pass)
Added: Dawnium for reaching Power milestones (30 each, about 1,950 over 120 days; assumes the planner's Power matches the in-game number). One-time map loot and the capped nodes are counted.

Found and **not** modelled:
| Source | Gives | Why not yet |
|---|---|---|
| Partner friendship achievements | up to 5,820 mop-up tools | needs friendship per partner |
| Daily Dungeon rating, first time (claimed as achievements) | 60 Refined Ore per dungeon and difficulty (rating D 15, C 20, A 25), plus Rolla. Verdantglade to Aqualis: 780; Loong Haven: 960; all eight regions: 8,220 | needs a dungeon fight model |
| Server record achievements (Power, map progress, Fantasia Ascent) | Dawnium | depends on other players |
| Partner adventures | Stellatie, Covenite, Dawnium | recurring, not built |
| Arena daily reward, Destiny score awards | Dawnium, Stellatie | not built |
| Free battle pass, event tasks | Rolla, ores, sand, tools | partly covered by event estimates |

The totals in the tables cover every row, so what one account can reach is lower and not worked out. Mop-up tools matter most: the planner barely receives or uses any beyond the daily ones.

## Carts
The planner now upgrades a Cart when it pays for itself within 30 days (it was 14; 3 and 7 were worse, 60 about the same).

| Server day | Wood, Stone | Rolla, Raw Ore | Chrono Sand, Battle Essence, Treats |
|---|---|---|---|
| 3 | 15 | 12 | 13 (Treats not open) |
| 11 | 27 | 22 to 23 | 24 |
| 24 | 41 | 33 to 34 | 35 to 37 |
| 46 onwards | 52 | 48 to 49 | 50 to 51 |

Wood and Stone have no priority: stopping those two Carts at 30 changed Power by under 0.4%, and stopping them at 1 by under 1%. Rolla is what upgrades wait on.

A Cart level is also capped by your home level (goddess statues + 1). The planner does not check this; it did not reach the cap in these runs.

## Other resources
| Resource | State |
|---|---|
| Rolla | The binding one: relic slot levels and Carts wait on it |
| Chrono Sand | Not short (590,000 left on day 120). Do not spend stamina on it |
| Raw Ore | Short early, piles up after gear reaches +130 (800,000 on day 113) |
| Battle Essence | Season 1: none left for season skill levels, stamina goes to Raw Ore. Season 2: about 20 per slot |
| Wood, Stone, Basic Treats | Pile up; harmless |
| Iron Hammer | Refined Ore from its mines is flat; Raw Ore from them rises with your rank. Use after a promotion |

## Gems
- Witching Hours opens them. Each piece has one socket from the start; the second opens at piece level 130 (whether that means "+130" is not verified).
- **Gem node**: 5 T1 gems a day, no stamina, only from Loong Haven on. A T5 gem needs 36 T1.
- Earlier sources: Joint Strike, team challenge boxes, events, step awards.
- Power from gems is **not modelled**: the planner collects them and does nothing with them.

## Still not planned
- Gem merging and gem stats.
- Season Rating: only Progression is counted.
- Ingredient nodes and cooking.
- Stamina and Rolla are split by fixed rules; only Dawnium spending is searched, and not since Season Levels.
- Some Covenite bought with Dawnium sits unused: the planner has no third class.
