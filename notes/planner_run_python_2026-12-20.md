# Planner run: a free-to-play Mage, server days 1-14

Written 2026-12-20 by `python scripts\planner.py --days 14 --md notes\planner_run.md` (about 10 s; `--daily rank`, `--gate full`, `--objects-per-hour N`, `--s-rank` change one assumption each). Marks: **T** table-verified, **C** code, **A** assumed. **Nothing here has been checked in game.** Fights come from the uncalibrated entrance sim (`entrance_fights.md`); XP and loot per object from one measurement (`day1_plan.md`). Static region data is cached in `data\planner_regions.json` (`--rebuild`).

**Correction (same day):** the first run counted a Goddess statue on every region with `GoddessActivePropAwardDict` (49). That field marks the **Lost Goddess Statue** regions (entity class 6011, 49 placements in Verdantglade). The Goddess statues (class 6010) number 17 in Verdantglade and 18 in Cinder Ridge (`map_instances.jsonl`, one per placement, placed in its region). Blessing level = Goddess statues + 1; each Lost Goddess Statue adds +1% to the Bed base. This run uses that. The earlier "18th statue comes in Verdantglade around level 29" is withdrawn: the x3 Bed jump needs the 18th Goddess, the first one in Cinder Ridge, as `day1_plan.md` said.

The planner wires `unlocks.py` (regions, caps, promotion cost, server era), `rating.py` (Power), `entrance_sim.py` (win/lose rebuilt for the account's current level, rank, gear "+" and slot level) and the income notes. Names are in-game names.

## Result
- **Day 14: level 70 (Elite III cap, reached on day 14), Power 103,231, 103 regions cleared, 22 Goddess statues (17 + 5 in Cinder Ridge), 61 Lost statues, gear +29, slots 70.** Level by day: 22, 33, 40, 42, 46, 50, 53, 56, 58, 61, 63, 66, 68, 70. Elite I on day 4 (level 42 of 50), Elite II on day 6, Elite III on day 10. Expert I (day 12) is not reached: level 66 and 38 of 50 Copper Rose on day 12. The planner stops at Elite III anyway (`rating.py` and the sim have no Expert rows).
- **It is XP-limited after day 3, not fight-limited.** With 20 Goddesses the Bed pays about 4,000-4,600 XP an hour; each cap needs 10 levels, so levels arrive 2-4 a day. The Bed rate x3 jump arrives with the 18th Goddess (Cinder Ridge, day 3-4), later than the first run said.
- **First fight it could not win:** Originisle III elite (stage 1088) at level 3, 00:00 day 1; waited 4 hours (Bed, slot upgrades), won at level 5. Tutorial boss (stage 1096) lost at level 8, won at level 10 (3 h). Verdantglade IV elite (1081) lost at level 13 (17%), won at level 15 the same hour: matches `entrance_fights.md`.
- **Gear stalls at +29 from day 4: Refined Ore.** Every fifth step costs 310-350 Refined Ore per piece (T); the route's pickups give about 2,700 in all and 850 are left, while Rolla (1,090,000), Raw Ore (60,000) and Battle Essence (720,000) pile up. +29 is a floor: kingdom shop, tasks and battle pass are not modelled.
- **Still closed on day 14:** Cinder Ridge VI (stage 1262, 0% since day 9), Nimbus Isle (level 100; four stages without monster stats), Mushroom Woods (a level-70 region).

## Comparison with your pace (27 / 37 / 40 at the end of days 1 / 2 / 3)
| | Model | Your pace |
|---|---|---|
| End of day 1 | level 22, 7 Goddesses, Apprentice II, 18,336 Power | level 27, 12 Goddesses |
| XP on day 1 | objects 2,240 + fights 1,816 + Bed 4,324 | objects about 9,000 + Bed about 9,000 |
| End of day 2 | level 33 | level 37 |
| End of day 3 | level 40 (cap), Apprentice III at day 2 | level 40 |
| Elite I | day 4, level 42 | day 4, level 50 assumed in the old plan |
1. **Model is 5 levels behind on day 1 and 4 on day 2.** Cause on day 1: the sim loses the Leafy Camp, Gnoll Vale and Verdantglade VIII entrances at level 20-22 (they need about 28) and camps of three from level 12. The Bed is also smaller than your plan assumed (7 statues on day 1 give 490 XP an hour against your 835 at 17).
2. **Why day 1 collects about 360 objects, not 983.** Both. (a) The entrance gate: the walk stops at 31 regions (Originisle to Owl Camp); the entered regions are 358 of 365 collected, so inside them nothing is skipped, but the three entrances above stay shut. (b) The count: all 31 regions plus the other route regions up to number 31 hold only 480 placements in `map_instances.jsonl` (593 objects + 503 fights in the whole of Originisle and Verdantglade), so the 983 of `day1_plan.md` section 1c counts about twice as many things as the placements I can find; a closed gate cannot explain the other half. Your 18,247 XP on day 1 is not reachable from placements at 10 XP times the rank factor.
3. **Dailies gate (level 10 vs Apprentice III):** same level and Power each day within 0.1%; 170 Dawnium and about 45,000 Rolla difference by day 14. Side income only.

## Pace gate (`--gate pace --count progress`): the sim overruled by your pace
Rule: a fight opens once player level >= region level - k; the Verdantglade IV rider keeps its level 15 (`entrance_fights.md`) because it is stricter than 16 - k. It applies to every fight in the region, not only the entrance. Collection counts the placements the route walk counted (`Progress` > 0 in `TbEntityExtendParameterInfo`, minus public monsters 5011, taps; camps have Progress 0 and pay no XP) and pays Progress x rank factor (35 XP for a Progress-10 object at Elite I, 70 for a mine: your measurement X001).
**Fit** (grid k 0-8, 25-400 objects an hour, 3 days): **k = 4, 100 objects an hour** gives level 27 / 35 / 40; no setting gives 37 on day 2 (best error 2 levels). The placement-count rule fits worse (best 25 / 35 / 40 at k = 4, 50 an hour). k = 6-8 at 200 an hour fits equally well; 100 an hour at k = 4 is the lowest rate that does.

| Day | Entrance gate: level / rank / Power / regions | Pace gate (k=4): level / rank / Power / regions | Your pace |
|---|---|---|---|
| 1 | 22 / Apprentice II / 18,336 / 31 | 27 / Apprentice II / 23,865 / 49 | 27 |
| 2 | 33 / Apprentice III / 30,690 / 59 | 35 / Apprentice III / 31,815 / 61 | 37 |
| 3 | 40 / Apprentice III / 36,616 / 75 | 40 / Apprentice III / 37,531 / 86 | 40 |
| 4 | 42 / Elite I / 53,823 / 88 | 40 / Apprentice III / 37,531 / 86 |  |
| 5 | 46 / Elite I / 58,549 / 88 | 48 / Elite I / 61,010 / 108 |  |
| 6 | 50 / Elite II / 66,920 / 91 | 52 / Elite II / 69,653 / 115 |  |
| 7 | 53 / Elite II / 71,015 / 91 | 56 / Elite II / 77,214 / 130 |  |
| 8 | 56 / Elite II / 75,272 / 92 | 60 / Elite III / 87,792 / 140 |  |
| 9 | 58 / Elite II / 78,248 / 98 | 64 / Elite III / 94,726 / 146 |  |
| 10 | 61 / Elite III / 87,338 / 98 | 68 / Elite III / 104,493 / 158 |  |
| 11 | 63 / Elite III / 90,752 / 98 | 70 / Elite III / 108,344 / 161 |  |
| 12 | 66 / Elite III / 95,971 / 102 | 70 / Elite III / 108,344 / 161 |  |
| 13 | 68 / Elite III / 99,566 / 102 | 70 / Elite III / 108,344 / 161 |  |
| 14 | 70 / Elite III / 103,231 / 103 | 70 / Elite III / 108,344 / 161 |  |

Where they differ on day 14: pace mode ends at the same level 70 but three days earlier (day 11 instead of 14), with Power 108,344 against 103,231, 161 regions against 103, gear +39 against +29, 35 Goddesses against 22. The entrance gate is the stricter one from the day-1 camps on.

**Fights the sim still blocks inside pace mode (check in game):** of 114 region entrances taken in pace mode 70 are lost in the sim at that moment; of all 538 fights taken 305. The early ones are the cases where the sim and your pace disagree most: Originisle III elite (level 4 vs 5), tutorial boss (8 vs 10), Owl Camp elite (20 vs 23), Verdantglade VIII elite 1081 (21 vs 24), Leafy Camp elite (22 vs 26), Bubble Lake, Verdantglade X, Guardian Vale boss (26 vs 30), Verdantglade XII (26 vs 30), Amber Gorge, XIII, XIV, XV, Dream Sea, Jungle Crossing and XVII (level 38 vs 40-41). From Elite I the sim loses nearly every Cinder Ridge entrance, even minions four levels under the region (levels 47-70): that is the sim out of range, not a verdict. Full list: run `python scripts\planner.py --days 14 --gate pace --count progress --md out.md` (section at the end).

## What each count collected (placements up to Verdantglade region 31, tutorial island included)
- Route walk (day1_plan 1c): 691 by region 31 (983 by XII): every placement whose class has `Progress` > 0 except public monsters, taps and Goddess statues.
- Planner "placements" rule: 358 on day 1 / 480 placements through region 31: all fights (camps included) plus 8xxx pickups and chests that are not public nodes, not periodic taps and not touch nodes in `entity_caps.csv`.
- My recount of the route rule gives 617 through region 31 (69 tutorial + 548): the extra over the planner's rule are the Touch pickups (Rolla piles 8310, ore 8340, stone, wood, sand, cards), 18 portals (class 6000), 31 cooking nodes and the public herb nodes; the camps (39, Progress 0) are in the planner's count and not in the route's. The remaining gap to 691 is region assignment or the Progress>0 classes of other kinds I did not separate.
- **Closer to what should be collected: the Progress rule.** It is the game's own definition of region progress (and of the 100% that opens the next region, T), and Progress weighs XP: the pace fit works with it and your 18,247 XP on day 1 is reached (day 1 in pace mode: objects 7,732 + fights 3,501 + Bed 8,968 = 20,200). The placements rule undercounts pickups and so cannot reach your pace at any k.

## Day-by-day table (default run)
Columns: level (cap), rank, Power (`rating.py`: Blue/Purple average gear, no relics, pets or pulls), regions cleared (of 142), Goddess statues, XP by source that day, held at 24:00, spent that day.

| Day | Level (cap) | Rank | Power | Gear + / slot | Regions cleared | Goddesses | XP gained (objects / fights / Bed) | Held at 24:00 | Spent that day |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 22 (30) | Apprentice II | 18,336 | +19 / 17 | 31 | 7 | 2,240 / 1,816 / 4,324 | 66,597 Rolla, 2,833 Raw Ore, 252 Battle Essence, 430 Refined Ore; Bed store 7,130 XP | 14,180 Raw Ore, 34,460 Rolla, 8,640 Battle Essence, 560 Refined Ore, 7 Chalk Stone Shard, 20 Bellflower |
| 2 | 33 (40) | Apprentice III | 30,690 | +24 / 33 | 59 | 13 | 3,404 / 2,310 / 23,468 | 148,755 Rolla, 6,254 Raw Ore, 12,485 Battle Essence, 675 Refined Ore; Bed store 3,936 XP | 47,200 Battle Essence, 14,400 Raw Ore, 680 Refined Ore, 39,300 Rolla, 5 Rotting Petal, 30 Bellflower |
| 3 | 40 (40) | Apprentice III | 36,616 | +24 / 40 | 75 | 18 | 2,538 / 1,602 / 42,811 | 213,769 Rolla, 15,108 Raw Ore, 55,401 Battle Essence, 1,125 Refined Ore; Bed store 14,626 XP | 55,160 Battle Essence |
| 4 | 42 (50) | Elite I | 53,823 | +29 / 42 | 88 | 20 | 3,465 / 2,765 / 75,716 | 290,867 Rolla, 18,164 Raw Ore, 65,605 Battle Essence, 350 Refined Ore; Bed store 33,038 XP | 5 Mantis Scythe, 40 Bellflower, 62,800 Rolla, 21,400 Raw Ore, 1,200 Refined Ore, 20,080 Battle Essence |
| 5 | 46 (50) | Elite I | 58,549 | +29 / 46 | 88 | 20 | 0 / 0 / 99,116 | 305,607 Rolla, 20,707 Raw Ore, 129,729 Battle Essence, 350 Refined Ore; Bed store 33,038 XP | 45,920 Battle Essence |
| 6 | 50 (60) | Elite II | 66,920 | +29 / 50 | 91 | 21 | 1,320 / 960 / 99,470 | 330,627 Rolla, 27,889 Raw Ore, 79,031 Battle Essence, 500 Refined Ore; Bed store 34,455 XP | 53,600 Battle Essence, 5 Depleted Core, 30 Copper Rose, 36,200 Rolla |
| 7 | 53 (60) | Elite II | 71,015 | +29 / 53 | 91 | 21 | 0 / 0 / 103,366 | 498,287 Rolla, 30,541 Raw Ore, 36,069 Battle Essence, 500 Refined Ore; Bed store 34,455 XP | 45,240 Battle Essence |
| 8 | 56 (60) | Elite II | 75,272 | +29 / 56 | 92 | 21 | 160 / 200 / 94,893 | 646,027 Rolla, 33,193 Raw Ore, 197,972 Battle Essence, 560 Refined Ore; Bed store 43,350 XP | 49,560 Battle Essence |
| 9 | 58 (60) | Elite II | 78,248 | +29 / 58 | 98 | 22 | 1,600 / 1,120 / 104,914 | 709,522 Rolla, 38,833 Raw Ore, 315,854 Battle Essence, 700 Refined Ore; Bed store 45,530 XP | 35,440 Battle Essence |
| 10 | 61 (70) | Elite III | 87,338 | +29 / 61 | 98 | 22 | 0 / 0 / 109,272 | 676,082 Rolla, 41,485 Raw Ore, 304,740 Battle Essence, 700 Refined Ore; Bed store 45,530 XP | 56,760 Battle Essence, 5 Crab Claw, 40 Copper Rose, 51,700 Rolla |
| 11 | 63 (70) | Elite III | 90,752 | +29 / 63 | 98 | 22 | 0 / 0 / 109,272 | 792,902 Rolla, 44,648 Raw Ore, 267,217 Battle Essence, 700 Refined Ore; Bed store 45,530 XP | 40,240 Battle Essence |
| 12 | 66 (70) | Elite III | 95,971 | +29 / 66 | 102 | 22 | 1,400 / 1,200 / 109,707 | 1,014,299 Rolla, 51,755 Raw Ore, 446,832 Battle Essence, 815 Refined Ore; Bed store 46,400 XP | 63,960 Battle Essence |
| 13 | 68 (70) | Elite III | 99,566 | +29 / 68 | 102 | 22 | 0 / 0 / 111,360 | 1,036,079 Rolla, 54,918 Raw Ore, 583,205 Battle Essence, 815 Refined Ore; Bed store 46,400 XP | 45,040 Battle Essence |
| 14 | 70 (70) | Elite III | 103,231 | +29 / 70 | 103 | 22 | 500 / 250 / 111,476 | 1,086,701 Rolla, 60,316 Raw Ore, 717,855 Battle Essence, 850 Refined Ore; Bed store 46,690 XP | 46,960 Battle Essence |

### Entrance fights that blocked the walk

| Region (entrance fight) | Blocked at | Level / power / gear+ / slot | Win | Region level | Resolved at | Level / power / gear+ / slot | Hours waited |
|---|---|---|---|---|---|---|---|
| Originisle III (stage 1088) | d1 00h | 3 / 2,810 / +0 / 1 | 0% | 5 | d1 04h | 5 / 4,466 / +4 / 4 | 4 |
| Originisle V (stage 1096) | d1 04h | 8 / 5,662 / +4 / 4 | 0% | 10 | d1 07h | 10 / 8,637 / +9 / 9 | 3 |
| Verdantglade IV (stage 1081) | d1 08h | 13 / 10,865 / +14 / 13 | 17% | 16 | d1 08h | 15 / 12,300 / +16 / 13 | 0 |
| Wildbloom Coast (stage 1088) | d1 08h | 16 / 12,884 / +16 / 13 | 0% | 20 | d1 09h | 17 / 13,629 / +17 / 16 | 1 |
| Owl Camp (stage 1085) | d1 09h | 18 / 14,231 / +17 / 16 | 0% | 23 | d1 11h | 21 / 17,629 / +19 / 17 | 2 |
| Leafy Camp (stage 1085) | d1 10h | 20 / 16,851 / +18 / 16 | 0% | 26 | d2 08h | 28 / 23,823 / +19 / 17 | 22 |
| Gnoll Vale (stage 1157) | d1 10h | 20 / 16,851 / +18 / 16 | 0% | 29 | d2 09h | 29 / 25,546 / +21 / 29 | 23 |
| Verdantglade VIII (stage 1081) | d1 10h | 20 / 16,851 / +18 / 16 | 0% | 24 | d2 08h | 28 / 23,823 / +19 / 17 | 22 |
| Guardian Vale (stage 1095) | d2 09h | 29 / 25,546 / +21 / 29 | 0% | 30 | d2 19h | 33 / 30,648 / +24 / 32 | 10 |
| Amber Gorge (stage 1085) | d2 09h | 29 / 25,546 / +21 / 29 | 0% | 31 | d2 17h | 32 / 30,013 / +24 / 32 | 8 |
| Verdantglade XII (stage 1090) | d2 09h | 29 / 25,546 / +21 / 29 | 0% | 30 | d2 10h | 30 / 28,495 / +23 / 29 | 1 |
| Mushroom Woods (stage 1030) | d2 10h | 29 / 25,652 / +22 / 29 | 0% | 70 | not by the end | - | - |
| Verdantglade XIII (stage 1088) | d2 10h | 30 / 28,495 / +23 / 29 | 0% | 32 | d2 19h | 33 / 30,648 / +24 / 32 | 9 |
| Verdantglade XIV (stage 1088) | d2 19h | 33 / 30,648 / +24 / 32 | 0% | 34 | d3 08h | 36 / 32,753 / +24 / 33 | 13 |
| Dream Sea (stage 1192) | d2 19h | 33 / 30,648 / +24 / 32 | 0% | 37 | d3 15h | 40 / 36,565 / +24 / 39 | 20 |
| Jungle Crossing (stage 1089) | d3 08h | 36 / 32,753 / +24 / 33 | 0% | 41 | d4 09h | 41 / 51,235 / +24 / 40 | 25 |
| Verdantglade XVII (stage 1087) | d3 09h | 36 / 32,884 / +24 / 36 | 0% | 40 | d4 09h | 41 / 51,235 / +24 / 40 | 24 |
| Boulder Plain (stage 1308) | d3 12h | 38 / 34,313 / +24 / 37 | 0% | 69 | d14 09h | 69 / 101,391 / +29 / 69 | 261 |
| Cinder Ridge III (stage 1205) | d3 15h | 40 / 36,565 / +24 / 39 | 0% | 44 | d4 10h | 41 / 52,719 / +29 / 41 | 19 |
| Cactus Cliff (stage 1286) | d4 10h | 41 / 52,719 / +29 / 41 | 0% | 48 | d8 08h | 55 / 73,697 / +29 / 53 | 94 |
| Cinder Ridge IV (stage 1288) | d4 12h | 42 / 53,755 / +29 / 41 | 0% | 46 | d6 13h | 50 / 66,844 / +29 / 49 | 49 |
| Cinder Ridge V (stage 1456) | d6 13h | 50 / 66,844 / +29 / 49 | 0% | 48 | d9 09h | 58 / 78,248 / +29 / 58 | 68 |
| Passion Orchard (stage 1286) | d6 13h | 50 / 66,844 / +29 / 49 | 0% | 50 | d12 08h | 65 / 93,983 / +29 / 63 | 139 |
| Cinder Ridge VI (stage 1262) | d9 09h | 58 / 78,248 / +29 / 58 | 0% | 50 | not by the end | - | - |
| Nimbus Isle (stage 1207) | d14 09h | 69 / 101,391 / +29 / 69 | 0% | 100 | not by the end | - | - |

Expert I (needs server day 12) at the end of the run, held vs needed: {"Spiky Ball": [5, 5], "Copper Rose": [38, 50], "Rolla": [1086701, 64800]}


## Variants (level / Power / regions cleared at the end of days 1, 2, 3, 4, 8, 14)
| Variant | Result |
|---|---|
| Default | 22/18,336/31; 33/30,690/59; 40/36,616/75; 42/53,823/88; 56/75,272/92; 70/103,231/103 |
| Dailies at Apprentice III | identical levels and Power; 45,000 Rolla and 170 Dawnium less |
| Every fight must be won (`--gate full`) | 22; 33; 39; 42; 54; 69 levels; 31, 55, 60, 78, 89, 100 regions: about 1 level and 4-14 regions behind |
| 50 / 200 objects an hour | within one level from day 2 (21 to 22 on day 1, 32 on day 2, 69-70 on day 14): speed does not matter |
| Orange gear (`--s-rank`; your rule forbids it until the gear dungeon is cleared at S) | Power +7% at day 3 (39,774) and +6% at day 14 (109,479); 81 regions on day 3 vs 75 |

## Holds and reserves (A: event and season dates are server-side, not in the tables)
| Held | Until | Why | At day 14 |
|---|---|---|---|
| Dawnium, never spent | season end and events (Season 1 starts day 12) | forum advice about 1,000 | 6,370 |
| Chrono Sand, Stellatie, Temporal Crystals | Season 1 relics and pulls (day 12) | relics score 57 per level in Season 1 (`progression.md`) | 76,610 sand, 53 Stellatie |
| 20 of every 25 free realm tools | day 4 | Elite I pays 26% more than Apprentice III | all spent from day 4 |
| Next promotion's items and Rolla | from 4 levels below the cap | promotion comes before upgrades (multiplies all income) | Expert I: 5/5 Spiky Ball, 38/50 Copper Rose, Rolla 1,086,701/64,800 |
| Bed store | while at the cap, until the promotion lifts it | XP past the cap is lost | 46,690 XP stored |
| Rolla | nothing in the model buys more | relic and pet upgrades are not modelled | 1,086,701 idle |

Rule per hour: promote if open and affordable; walk regions whose entrance the sim wins (lost fights retried when stronger); collect the Bed whenever there is room under the cap; upgrades by Power per Rolla-equivalent cost (Rolla 1, Raw Ore 10, Refined Ore 25, Battle Essence 8, A) above the reserve; stamina on rank items first (kills, 0.301 per item), then on the resource whose next four upgrade steps are furthest from covered.

## What the model leaves out
Quest and first-clear XP, Dawnium spending, skill pulls (rank follows a schedule), class badges, pets, relics, companions beyond the sim's affinity schedule, Daily Dungeon, Demon Battlefield, Material Realm hits beyond the 25 free tools, promotion beyond Elite III.

## Assumptions (all A unless marked)
1. Dailies and weeklies open at player level 10 (task rows) or Apprentice III (Journal text): `--daily level|rank`. A: unresolved.
2. Each one-time object or fight placement in a region pays 10 XP x `TbLevelNumber[2]` (1 / 1.1 / 1.4 / 1.8 by Apprentice step), from the day-1 plan (one measurement). A. Quest XP, first-clear bonuses and any XP from kills are NOT added.
3. Object loot = expected value of the class's reward rules in `entity_rewards.csv` (rows without a condition) at the region's rank multiplier `TbLevelNumber[6]`. Chests' equipment rolls are not valued (loot of gear is assumed: Blue/Purple average, item level = player level, capped by rank). A.
4. Clearing speed: 100 objects or fights an hour while playing (`--objects-per-hour`). Play hours: day 1 hours 0-14, later days 8:00 for 12 h (days 2-3), 8 h (days 4-7), 6 h after. A: the data has no times.
5. Stamina starts at 150 (A), regenerates 5 an hour up to 300 (T). A tap or kill costs 5 (T). Yields: gold tap 1,200 Rolla, iron tap 120 Raw Ore, kill 950 Battle Essence, each x the rank multiplier (M: table formula, matches the level-41 measurements). Rank-item kills drop the tier item with chance 0.301 (T chance, A that the kill is on the right map).
6. Bed: 50 x `TbFurnitureLevelRuleInfo[2]` at (Goddess statues + 1) x (1 + 1% per Lost Goddess Statue) XP an hour from level 3, store 36 h, no Monthly Pass (T formula, matched one screenshot). Goddess statue = entity class 6010 (17 in Verdantglade), Lost Goddess Statue = class 6011 (49 flagged regions), one per placement, counted in its region (placements from `map_instances.jsonl`). The start of the Bed at level 3 is A.
7. A statue counts when every non-fight object in its region is done. Story keys (`StoryKey` gates) are treated as met when the neighbouring region is cleared. Cinder Ridge opens at level 36 after clearing the Verdantglade Main region of level 36 (A; the tables list only level 36).
8. Region cleared (the 100% that the next Main region asks for) = every non-fight object plus every fight the sim wins; fights it loses stay open and are retried when stronger (`--gate entrance`, the user's rule: the entrance fight decides). `--gate full` needs every fight won.
9. Fight win = at least half of 6 seeded fights in entrance_sim's model. Account for the sim: the planner's own level, rank, gear +, slot level; class level and companion level from entrance_sim's schedule; skill rank 0 / +1 / +2 / +3 above the lowest at levels <20 / 20 / 27 / 40; gear = four pieces, Blue/Purple average, item level = player level, Elite curves from Elite I; no relics, pets, pulls. Uncalibrated (entrance_fights.md).
10. Gear upgrade cost per level: `TbEquipUpgradeMatInfo[L]` for four pieces; slot cost: `TbSkillSlotUpgradeMaterialInfo[L]` x 8 slots, all slots kept at the same level. Skill ranks and class level are not bought: they follow the schedule above (pulls and badges not simulated).
11. Daily set: +40 stamina, +170 Dawnium, 25 free realm tools (yields per tool from stamina_budget.md scaled by the rank multiplier). Tools are banked before day 4 (only 5 used a day) and spent in full from day 4 (Elite I pays more). Vault: +30 stamina from level 18 once Verdantglade III is entered.
12. Reserves (season/event, all server-side dates A): Dawnium never spent (1,000 kept for season end/events), Chrono Sand and Stellatie kept (relics/pulls for Season 1 on day 12), Temporal Crystals kept, tools kept until day 4, the next promotion's Rolla kept once level is within 4 of the cap. Event dates and rewards are not in the tables.
13. Promotion needs level = the rank's cap, the items and Rolla, and the server era (Elite from day 4). Elite II and later need items (Depleted Core, Copper Rose) that come only from kills/taps here.
15. Loot check: over Originisle and Verdantglade at multiplier 1 the rule gives 160,000 Rolla, 14,600 Raw Ore, 8,500 Battle Essence, 3,100 Dawnium, 68 Bellflower (`day1_plan.md`: 169,000 / 13,000 / 9,000 / 3,600 / 68). That note's 983 objects on the day-1 route is about twice the placements found here.
16. Bed rates beyond blessing 20 (20 Goddesses give 3,000-4,600 XP an hour here) come from the table and are unmeasured except blessing 20.
17. Stages 1284, 1488, 1207, 1216 (Nimbus Isle) have no monster stats in `battle_sim`: counted as lost.
18. Promotion stops at Elite III (no Expert rows in `rating.py` and the sim's curve loader).

## Decision log by day (key lines; the walk is collapsed to counts)
#### Day 1: level 22, Apprentice II, power 18,336
- Entered 31 regions: Originisle I ... Owl Camp
- 7 Goddess statues lit (now 7 in total); last: Goddess statue 7 lit in Verdantglade VII: Bed 701 XP/h
- 01h Bed built (level 3)
- 01h nothing to clear: Originisle III (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 02h collected Bed 50 XP (blocked by level): level 3 -> 4
- 04h collected Bed 50 XP (blocked by level): level 4 -> 5
- 05h collected Bed 50 XP (blocked by level): level 8 -> 9
- 07h collected Bed 50 XP (blocked by level): level 9 -> 10
- 07h promoted to Apprentice I (cost 2 Chalk Stone Shard, 600 Rolla); income x1.6, caps 20/40
- 07h cannot beat camp stage 1171 in Verdantglade III (win 0% at level 12, power 9,772): skipped for now
- 07h cannot beat camp stage 1173 in Jungle Camp (win 0% at level 13, power 10,301): skipped for now
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 5 realm tools used, rest banked for day 4
- 08h collected Bed 572 XP (room under the cap): level 13 -> 15
- 09h cannot beat camp stage 1182 in Wildbloom Coast (win 0% at level 17, power 13,629): skipped for now
- 09h cannot beat camp stage 1162 in Grotto Peninsula (win 0% at level 18, power 14,231): skipped for now
- 09h collected Bed 642 XP (room under the cap): level 18 -> 19
- 10h collected Bed 678 XP (blocked by level): level 19 -> 20
- 10h promoted to Apprentice II (cost 5 Chalk Stone Shard, 20 Bellflower, 5,500 Rolla); income x2.1, caps 30/40
- 10h cannot beat elite stage 1085 in Verdantglade VII (win 0% at level 20, power 16,851): skipped for now
- 11h collected Bed 707 XP (blocked by level): level 20 -> 21
- 11h cannot beat camp stage 1180 in Owl Camp (win 17% at level 21, power 17,629): skipped for now
- 13h collected Bed 713 XP (blocked by level): level 21 -> 22
- 23h day total: stamina 5 kills, 2 gold taps, 51 iron taps (x2.1); upgrades gear +19 steps (now +19), slot +16 steps (now 17); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 2: level 33, Apprentice III, power 30,690
- Entered 28 regions: Leafy Camp ... Jungle Vault
- 6 Goddess statues lit (now 13 in total); last: Goddess statue 13 lit in Verdantglade XIII: Bed 962 XP/h
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 5 realm tools used, rest banked for day 4
- 08h collected Bed 13,547 XP (blocked by level): level 22 -> 28
- 08h cannot beat camp stage 1054 in Verdantglade X (win 0% at level 29, power 24,574): skipped for now
- 09h cannot beat camp stage 1174 in Verdantglade XI (win 0% at level 29, power 25,546): skipped for now
- 09h cannot beat boss stage 1092 in Gnoll Basecamp (win 0% at level 29, power 25,546): skipped for now
- 10h cannot beat elite stage 1088 in Vine Cluster (win 0% at level 29, power 25,652): skipped for now
- 10h collected Bed 861 XP (room under the cap): level 29 -> 30
- 10h promoted to Apprentice III (cost 5 Rotting Petal, 30 Bellflower, 10,500 Rolla); income x2.65, caps 40/40
- 11h nothing to clear: Guardian Vale (entrance); Amber Gorge (entrance); Verdantglade XIII (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 12h collected Bed 914 XP (blocked by level): level 30 -> 31
- 16h collected Bed 914 XP (blocked by level): level 31 -> 32
- 17h cannot beat camp stage 1178 in Amber Gorge (win 0% at level 32, power 30,013): skipped for now
- 19h collected Bed 929 XP (blocked by level): level 32 -> 33
- 19h cannot beat camp stage 1058 in Verdantglade XIII (win 0% at level 33, power 30,648): skipped for now
- 19h cannot beat elite stage 1089 in Blooming Jungle (win 0% at level 33, power 30,648): skipped for now
- 23h day total: stamina 27 kills, 0 gold taps, 17 iron taps (x2.65); upgrades gear +5 steps (now +24), slot +16 steps (now 33); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 3: level 40, Apprentice III, power 36,616
- Entered 16 regions: Verdantglade XIV ... Zephyr Cluster
- 5 Goddess statues lit (now 18 in total); last: Goddess statue 18 lit in Cinder Ridge II: Bed 3,579 XP/h
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 5 realm tools used, rest banked for day 4
- 08h collected Bed 12,795 XP (blocked by level): level 33 -> 36
- 08h cannot beat story rift stage 1097 in Verdantglade XIV (win 0% at level 36, power 32,753): skipped for now
- 08h cannot beat cave stage 143 in Verdantglade XV (win 0% at level 36, power 32,753): skipped for now
- 08h cannot beat elite stage 1085 in Verdantglade XVI (win 0% at level 36, power 32,753): skipped for now
- 08h cannot beat elite stage 1085 in Cape Lair (win 0% at level 36, power 32,753): skipped for now
- 09h cannot beat elite stage 1082 in Ruin Cluster (win 0% at level 36, power 32,884): skipped for now
- 09h cannot beat elite stage 1084 in Sunken Forest (win 0% at level 37, power 33,578): skipped for now
- 10h nothing to clear: Dream Sea (entrance); Jungle Crossing (entrance); Verdantglade XVII (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 12h collected Bed 1,161 XP (blocked by level): level 37 -> 38
- 12h cannot beat cave stage 144 in Cinder Ridge II (win 0% at level 38, power 34,313): skipped for now
- 13h collected Bed 3,605 XP (blocked by level): level 38 -> 38
- 14h collected Bed 3,605 XP (blocked by level): level 38 -> 39
- 15h collected Bed 3,605 XP (blocked by level): level 39 -> 40
- 15h cannot beat elite stage 1086 in Zephyr Cluster (win 0% at level 40, power 36,565): skipped for now
- 16h collected Bed 3,656 XP (blocked by level): level 40 -> 40
- 17h collected Bed 3,656 XP (blocked by level): level 40 -> 40
- 18h collected Bed 3,656 XP (blocked by level): level 40 -> 40
- 19h collected Bed 3,656 XP (blocked by level): level 40 -> 40
- 23h day total: stamina 38 kills, 0 gold taps, 0 iron taps (x2.65); upgrades gear +0 steps (now +24), slot +7 steps (now 40); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 4: level 42, Elite I, power 53,823
- Entered 13 regions: Jungle Crossing ... Searing Cliff
- 2 Goddess statues lit (now 20 in total); last: Goddess statue 20 lit in Cinder Ridge III: Bed 4,075 XP/h
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 85 realm tools used
- 08h collected Bed 47,534 XP (blocked by level): level 40 -> 40
- 08h nothing to clear: Jungle Crossing (entrance); Verdantglade XVII (entrance); Mushroom Woods (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 09h promoted to Elite I (cost 5 Mantis Scythe, 40 Bellflower, 20,000 Rolla); income x3.35, caps 50/70
- 09h collected Bed 3,656 XP (right after the promotion (cap lifted)): level 40 -> 41
- 09h cannot beat camp stage 1187 in Seaside Forest (win 17% at level 41, power 51,235): skipped for now
- 09h cannot beat camp stage 1189 in Seaside Spider Nest (win 0% at level 41, power 51,235): skipped for now
- 09h cannot beat elite stage 1087 in Spider Queen Forest (win 0% at level 41, power 51,235): skipped for now
- 10h cannot beat boss stage 1093 in Spider Queen Lair (win 0% at level 41, power 52,719): skipped for now
- 10h cannot beat elite stage 1281 in Cinder Ridge III (win 0% at level 41, power 52,719): skipped for now
- 10h collected Bed 3,876 XP (room under the cap): level 41 -> 41
- 11h collected Bed 4,130 XP (blocked by level): level 41 -> 41
- 12h collected Bed 4,130 XP (blocked by level): level 41 -> 42
- 13h collected Bed 4,130 XP (blocked by level): level 42 -> 42
- 14h collected Bed 4,130 XP (blocked by level): level 42 -> 42
- 15h collected Bed 4,130 XP (blocked by level): level 42 -> 42
- 23h day total: stamina 9 kills, 0 gold taps, 25 iron taps (x3.35); upgrades gear +5 steps (now +29), slot +2 steps (now 42); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 5: level 46, Elite I, power 58,549
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 25 realm tools used
- 08h collected Bed 70,207 XP (blocked by level): level 42 -> 45
- 08h nothing to clear: Mushroom Woods (entrance); Cactus Cliff (entrance); Cinder Ridge IV (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 09h collected Bed 4,130 XP (blocked by level): level 45 -> 45
- 10h collected Bed 4,130 XP (blocked by level): level 45 -> 46
- 11h collected Bed 4,130 XP (blocked by level): level 46 -> 46
- 12h collected Bed 4,130 XP (blocked by level): level 46 -> 46
- 13h collected Bed 4,130 XP (blocked by level): level 46 -> 46
- 14h collected Bed 4,130 XP (blocked by level): level 46 -> 46
- 15h collected Bed 4,130 XP (blocked by level): level 46 -> 46
- 23h day total: stamina 34 kills, 0 gold taps, 1 iron taps (x3.35); upgrades gear +0 steps (now +29), slot +4 steps (now 46); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 6: level 50, Elite II, power 66,920
- Entered Cinder Ridge IV, Boulder Settlement, Cliff Camp
- 1 Goddess statues lit (now 21 in total); last: Goddess statue 21 lit in Cinder Ridge IV: Bed 4,251 XP/h
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 25 realm tools used
- 08h collected Bed 70,207 XP (blocked by level): level 46 -> 49
- 08h nothing to clear: Mushroom Woods (entrance); Cactus Cliff (entrance); Cinder Ridge IV (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 09h collected Bed 4,130 XP (blocked by level): level 49 -> 49
- 10h collected Bed 4,130 XP (blocked by level): level 49 -> 49
- 11h collected Bed 4,130 XP (blocked by level): level 49 -> 49
- 12h collected Bed 4,130 XP (blocked by level): level 49 -> 49
- 13h collected Bed 4,130 XP (blocked by level): level 49 -> 50
- 13h promoted to Elite II (cost 5 Depleted Core, 30 Copper Rose, 36,200 Rolla); income x4.15, caps 60/70
- 13h cannot beat camp stage 43 in Cinder Ridge IV (win 0% at level 50, power 66,844): skipped for now
- 13h cannot beat camp stage 1405 in Boulder Settlement (win 0% at level 50, power 66,844): skipped for now
- 13h cannot beat elite stage 1287 in Cliff Camp (win 0% at level 50, power 66,844): skipped for now
- 14h collected Bed 4,307 XP (blocked by level): level 50 -> 50
- 15h collected Bed 4,307 XP (blocked by level): level 50 -> 50
- 23h day total: stamina 0 kills, 0 gold taps, 0 iron taps (x4.15); upgrades gear +0 steps (now +29), slot +4 steps (now 50); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 7: level 53, Elite II, power 71,015
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 25 realm tools used
- 08h collected Bed 73,218 XP (blocked by level): level 50 -> 52
- 08h nothing to clear: Mushroom Woods (entrance); Cactus Cliff (entrance); Cinder Ridge V (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 09h collected Bed 4,307 XP (blocked by level): level 52 -> 52
- 10h collected Bed 4,307 XP (blocked by level): level 52 -> 52
- 11h collected Bed 4,307 XP (blocked by level): level 52 -> 52
- 12h collected Bed 4,307 XP (blocked by level): level 52 -> 53
- 13h collected Bed 4,307 XP (blocked by level): level 53 -> 53
- 14h collected Bed 4,307 XP (blocked by level): level 53 -> 53
- 15h collected Bed 4,307 XP (blocked by level): level 53 -> 53
- 23h day total: stamina 0 kills, 30 gold taps, 0 iron taps (x4.15); upgrades gear +0 steps (now +29), slot +3 steps (now 53); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 8: level 56, Elite II, power 75,272
- Entered Cactus Cliff
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 25 realm tools used
- 08h collected Bed 73,218 XP (blocked by level): level 53 -> 55
- 08h cannot beat camp stage 1473 in Cactus Cliff (win 0% at level 55, power 73,697): skipped for now
- 09h collected Bed 4,335 XP (blocked by level): level 55 -> 55
- 09h nothing to clear: Mushroom Woods (entrance); Cinder Ridge V (entrance); Passion Orchard (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 10h collected Bed 4,335 XP (blocked by level): level 55 -> 55
- 11h collected Bed 4,335 XP (blocked by level): level 55 -> 55
- 12h collected Bed 4,335 XP (blocked by level): level 55 -> 55
- 13h collected Bed 4,335 XP (blocked by level): level 55 -> 56
- 23h day total: stamina 53 kills, 26 gold taps, 0 iron taps (x4.15); upgrades gear +0 steps (now +29), slot +3 steps (now 56); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 9: level 58, Elite II, power 78,248
- Entered 6 regions: Cinder Ridge V ... Fortburg
- 1 Goddess statues lit (now 22 in total); last: Goddess statue 22 lit in Cinder Ridge V: Bed 4,466 XP/h
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 25 realm tools used
- 08h collected Bed 82,367 XP (blocked by level): level 56 -> 58
- 08h nothing to clear: Mushroom Woods (entrance); Cinder Ridge V (entrance); Passion Orchard (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 09h cannot beat elite stage 1284 in Vale Settlement (win 0% at level 58, power 78,248): skipped for now
- 09h cannot beat camp stage 1458 in Sand Vale (win 0% at level 58, power 78,248): skipped for now
- 09h cannot beat elite stage 1288 in Sand Cluster (win 0% at level 58, power 78,248): skipped for now
- 09h collected Bed 4,335 XP (room under the cap): level 58 -> 58
- 10h collected Bed 4,553 XP (blocked by level): level 58 -> 58
- 11h collected Bed 4,553 XP (blocked by level): level 58 -> 58
- 12h collected Bed 4,553 XP (blocked by level): level 58 -> 58
- 13h collected Bed 4,553 XP (blocked by level): level 58 -> 58
- 23h day total: stamina 38 kills, 0 gold taps, 0 iron taps (x4.15); upgrades gear +0 steps (now +29), slot +2 steps (now 58); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 10: level 61, Elite III, power 87,338
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 25 realm tools used
- 08h collected Bed 86,507 XP (blocked by level): level 58 -> 60
- 08h nothing to clear: Mushroom Woods (entrance); Cinder Ridge VI (entrance); Passion Orchard (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 09h promoted to Elite III (cost 5 Crab Claw, 40 Copper Rose, 51,700 Rolla); income x4.95, caps 70/70
- 09h collected Bed 4,553 XP (right after the promotion (cap lifted)): level 60 -> 60
- 10h collected Bed 4,553 XP (blocked by level): level 60 -> 61
- 11h collected Bed 4,553 XP (blocked by level): level 61 -> 61
- 12h collected Bed 4,553 XP (blocked by level): level 61 -> 61
- 13h collected Bed 4,553 XP (blocked by level): level 61 -> 61
- 23h day total: stamina 11 kills, 0 gold taps, 0 iron taps (x4.95); upgrades gear +0 steps (now +29), slot +3 steps (now 61); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 11: level 63, Elite III, power 90,752
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 25 realm tools used
- 08h collected Bed 86,507 XP (blocked by level): level 61 -> 63
- 08h nothing to clear: Mushroom Woods (entrance); Cinder Ridge VI (entrance); Passion Orchard (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 09h collected Bed 4,553 XP (blocked by level): level 63 -> 63
- 10h collected Bed 4,553 XP (blocked by level): level 63 -> 63
- 11h collected Bed 4,553 XP (blocked by level): level 63 -> 63
- 12h collected Bed 4,553 XP (blocked by level): level 63 -> 63
- 13h collected Bed 4,553 XP (blocked by level): level 63 -> 63
- 23h day total: stamina 0 kills, 16 gold taps, 0 iron taps (x4.95); upgrades gear +0 steps (now +29), slot +2 steps (now 63); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 12: level 66, Elite III, power 95,971
- Entered 4 regions: Passion Orchard ... Stone Ruins I
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 25 realm tools used
- 08h collected Bed 86,507 XP (blocked by level): level 63 -> 65
- 08h cannot beat camp stage 1473 in Passion Orchard (win 0% at level 65, power 93,983): skipped for now
- 08h cannot beat elite stage 1286 in Orchard Settlement (win 0% at level 65, power 93,983): skipped for now
- 08h cannot beat elite stage 1284 in Lost Vale (win 0% at level 65, power 93,983): skipped for now
- 09h collected Bed 4,640 XP (blocked by level): level 65 -> 65
- 09h nothing to clear: Mushroom Woods (entrance); Cinder Ridge VI (entrance); Boulder Plain (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 10h collected Bed 4,640 XP (blocked by level): level 65 -> 65
- 11h collected Bed 4,640 XP (blocked by level): level 65 -> 65
- 12h collected Bed 4,640 XP (blocked by level): level 65 -> 66
- 13h collected Bed 4,640 XP (blocked by level): level 66 -> 66
- 23h day total: stamina 51 kills, 28 gold taps, 0 iron taps (x4.95); upgrades gear +0 steps (now +29), slot +3 steps (now 66); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 13: level 68, Elite III, power 99,566
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 25 realm tools used
- 08h collected Bed 88,160 XP (blocked by level): level 66 -> 67
- 08h nothing to clear: Mushroom Woods (entrance); Cinder Ridge VI (entrance); Boulder Plain (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 09h collected Bed 4,640 XP (blocked by level): level 67 -> 67
- 10h collected Bed 4,640 XP (blocked by level): level 67 -> 67
- 11h collected Bed 4,640 XP (blocked by level): level 67 -> 68
- 12h collected Bed 4,640 XP (blocked by level): level 68 -> 68
- 13h collected Bed 4,640 XP (blocked by level): level 68 -> 68
- 23h day total: stamina 38 kills, 0 gold taps, 0 iron taps (x4.95); upgrades gear +0 steps (now +29), slot +2 steps (now 68); upgrades are chosen by rating per Rolla-equivalent cost

#### Day 14: level 70, Elite III, power 103,231
- Entered Boulder Plain
- 08h dailies (level 10 variant): +40 stamina, +170 Dawnium, 25 realm tools used
- 08h collected Bed 88,160 XP (blocked by level): level 68 -> 69
- 08h nothing to clear: Mushroom Woods (entrance); Cinder Ridge VI (entrance); Boulder Plain (entrance). Waiting on XP/resources: upgrades, stamina, Bed.
- 09h cannot beat elite stage 1288 in Boulder Plain (win 0% at level 69, power 101,391): skipped for now
- 09h stage 1284 in Nimbus Isle cannot be simulated (no monster stats): counted as lost
- 09h stage 1488 in Nimbus Isle cannot be simulated (no monster stats): counted as lost
- 09h stage 1207 in Nimbus Isle cannot be simulated (no monster stats): counted as lost
- 09h stage 1216 in Nimbus Isle cannot be simulated (no monster stats): counted as lost
- 09h collected Bed 4,640 XP (room under the cap): level 69 -> 69
- 10h collected Bed 4,669 XP (blocked by level): level 69 -> 70
- 11h collected Bed 4,669 XP (blocked by level): level 70 -> 70
- 12h collected Bed 4,669 XP (blocked by level): level 70 -> 70
- 13h collected Bed 4,669 XP (blocked by level): level 70 -> 70
- 23h day total: stamina 38 kills, 0 gold taps, 0 iron taps (x4.95); upgrades gear +0 steps (now +29), slot +2 steps (now 70); upgrades are chosen by rating per Rolla-equivalent cost

