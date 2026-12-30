# Planner review checklist (2026-12-29)

Gemini's 20 findings, each checked against the code, the game tables and the saved plan `game618` (stage 6 of 7).
Tick a box when the fix is in AND its check has passed.
"Confirmed" means the fault is there. The effect on Power is only known where a number is given.

## 1. Areas (first: everything later depends on when areas open)

- [x] **#1 Islands count as open before their entrance. Confirmed.** `region.py`: `FIRST[map]` is a side region without Power or level, sorted ahead of region 0. In the plan: island 14 day 33 instead of 47, island 17 day 76 / 114, island 19 day 142 / 215, island 21 day 253 / 322, island 23 day 383 / 468. Islands 12 and 13: same day, no effect. Daily Dungeons, commissions, shops and relic pools open with it.
  - Check: no region of an island is done before its region 0.
  - DONE 2026-12-29: new opening order (neighbours, entry conditions, main path). Test: 941 areas, 0 rule violations, every island opens at its entrance.
- [x] **#5 An area waits for the highest Power any earlier area asked. Confirmed.** 245 of 941 regions wait for more than 15% above their own recommended Power, up to 1.92x. Neighbours and entry conditions (180 regions have one) are not used. The client locks a region by time and level (`MapRegionInfo.IsLimitedByType`), never by Power.
  - Wrong in the finding: region (23, 27) does not ask level 250; that is its monsters' level.
  - Not confirmed: "no penalty from 94.3%". At level 170 I read the table as about 91%.
  - DONE 2026-12-29: an area asks its own Power only; rank and level keep the running highest. Neighbours and entry conditions are used; 5 circular conditions dropped. Waiting caused by the single order: 2 to 4 days on average; measure again on the new plan (season 6).
- [ ] **Found while checking: the plan stalls in season 6.** Day 480 to 618: Power 233M to 265M, rank stays Godtouched1_2, 6 more regions, no Season Levels in seasons 6 and 7. Season 7 is never entered. Likely from #5, #6, #7 and #10 together; not proven.

## 2. Seasons 6 and 7

- [x] **#6 Bed gear stops at season 5. Confirmed.** 168 of 190 rows of reward rule 11100 have their rank behind condition ids and are skipped (`economy.rs`); the 22 that are read end at Angel3.
  - DONE 2026-12-29: Bed gear read per class and rank to the last rank; unknown conditions stop the build. Engine test for the last two seasons passes.
- [x] **#7 Season 7 gear is treated as season 6 gear. Confirmed.** `tier_spec` stops at tier 7 (level 250) and `account.rs:332` at curve 1016; level 280 pieces use 1018. Refinement then gives nothing in season 7. (The formula quoted in the finding is not the one in the file; the result is right.)
  - DONE 2026-12-29: level 280 gear is its own tier with Refinement. Same engine test passes.
- [x] **#10 Crucible of Hieromon and Split Mirage stay at season 5 pay. Confirmed.** `events_modes.py` looks for "Godtouched11"; the table says "Godtouched1_1".
  - DONE 2026-12-29: ranks are looked up and an unknown name stops the run; both modes open at their real area.
- [x] **#17 Companions. Confirmed.** 10902 to 10906 (island 25) are left out. 60 Companions met through journal pages count as met at once.
  - DONE 2026-12-29: the 5 Companions are in. Journal Companions still count from when their commissions open: a few days early at most, left as is.

## 3. The test fights

- [x] **#2 Only 3 entrance fights are ever tested. Confirmed** (known, FG109). Camps, elites and bosses are never tested.
  - DONE 2026-12-29: every fight of every area is played (2,976 fights, 55 floors) with the arena engine and the real floor. A lost fight on the way in makes the area ask for more Power; any other lost fight is put off with its loot. All 6 classes, old plan: 1,765 to 2,617 fights in 10 to 16 s, 2 or 3 lost at first, 0 in the second round.
- [x] **#3 Technique level is fixed at 38, Technique and Charm ranks at 1 to 6. Confirmed.**
  - Wrong in the finding: monsters do not grow to level 170 to 190 flat damage. The exported curve 1801 stops at level 100, so above it their flat damage is **0** (652 of 941 regions). Both sides are too weak, so "main cause of the season 4 losses" is not proven.
  - DONE 2026-12-29: Technique and Charm levels and ranks come from the account; monsters use the curve their table names, which does not stop at level 100.
- [x] **#4 Season Levels of worn dropped gear and Refinement count in Power but not in the fight. Confirmed** (`combat.rs`, `piece`).
  - DONE 2026-12-29: both count in the fight, by the same code as in Power.
- [x] **#14 Fantomon skill off, monsters' elements and resilience never found (named "m5001" instead of "Wind Slime"), 4-piece sets never used, always the same starter Techniques. Confirmed.**
  - Check for the group: rerun the season 1 to 4 fights before and after, for every class.
  - DONE 2026-12-29: elements, resilience, set effects, class Techniques and Falko are in. Not in the fight: Companions, dishes, statue blessings, other Fantomons.

## 4. Income

- [x] **#12 Grand Treasure Hunt: top goods bought without unlocking them. Confirmed.** 85 of the 88 hunts used in the plan break the rule (0 / 240 / 640 / 1240 / 2040 Energy spent in that hunt).
  - DONE 2026-12-30: every good counts towards the Energy spent in its hunt and a tier opens with it. Searched 113-day plan: 31 tier goods bought, 0 too early; 5 of 11 hunts used go to the top tier.
- [x] **#15 Two season 2 tasks are paid from season 1. Confirmed.** A daily one (30 Dawnium, 2 gems; needs island 14, region 55) and a weekly one (30 Dawnium, 3 of item 3900; from day 47).
  - DONE 2026-12-30: the daily one waits for its area, the weekly one for day 47.
- [x] **#18 Events. Confirmed, one part likely.** `OpenConditionId` is never read, so events of other regions are paid. Season previews are paid on day 1. The season 1 Growth Fund is counted twice (320 Rare Auroral Badges too many): likely, since fund 100 carries condition 999999999 and 1000 replaces it.
  - DONE 2026-12-30: conditions of region, release and server kind are read (builder and Python alike); previews are paid on their own season day; the switched-off Growth Fund is gone. Badges over the whole game: 4,620 to 4,300 Rare, 4,682 to 4,662 Epic.
- [x] **#11 Commissions pay no Affection. Confirmed.** 120 points each, 4 a day: about 480 a day, 297,000 over the plan. It goes to the commission's own Companion, not to a free choice.
  - DONE 2026-12-30: commissions pay their own Companion, by island. Small: 0.10% Power on day 113, 0.23% on day 214.
- [x] **#8 Chests are dropped without a warning. Confirmed, size overstated.** Joint Strike and Team Challenge gem boxes, Fantomon material chests, and chests in events and seven-day tasks. "175,000 chests" is wrong: that is a repeat limit; a few come per 350 Fantomon points. The gem boxes are about 0.4 plus 0.4 a day.
  - DONE 2026-12-30: chests are opened wherever they are paid; one with a choice (3 Fantomon material chests) leaves it to the plan. Also found: the Team Challenge gem box was added again at every rank; now once.
- [x] **#9 Relics from the Mysterious Merchant are worth 0. Confirmed.** The plan buys none.
  - DONE 2026-12-30: they reach the relic model; 3 more add 0.18% (Epic), 0.60% (Legendary), 1.55% (Mythic) Power on day 113. The plan buys 6 by then. Drawn from all open islands, each relic of the colour as likely.
- [x] **#16 Side islands. Confirmed, size unknown.** 192 sub-maps with 24,513 objects are not read, and the side islands of seasons 6 and 7 are missing. What they pay is not worked out.
  - DONE 2026-12-30: 1,002 areas with 22,471 objects are read and paid on their day, rank and Power: 2,118 to 17,590 Dawnium per rank tier, plus ore, Chrono Sand, gems, badges.

## 5. Updates and playback

- [x] **#13 The daily update. Confirmed in the code.** Looks 1 season ahead where the full plan looks 2, then is judged on all 618 days; does not follow what an upgrade gives; with only ticks reported it may change anything; targets can jump the day after its window; an earlier day's purchase is valued at today's rank.
  - DONE 2026-12-30: the update looks as far ahead as a new plan (season 1 by itself, later ones two seasons on), follows what upgrades give, changes only what the ticked things touch, values an old purchase at the rank of its day, and tries both ways of joining the old plan. Also found: taking purchases back handed out free materials (+10% Power with nothing ticked); fixed. Test on a 113-day plan, day 50: nothing new 5 s and unchanged; 40,000 Dawnium more 35 s, +1.4% on day 113.
- [x] **#19 Python and Rust playback. Mostly harmless.** Differences only in the unused combat mode and in raw solver plans. The `max_stock` part is wrong: the search refuses such plans (`search.py:65`).
  - DONE 2026-12-30: playback equal on six plans of 30 to 120 days, also with the new income; the finding needed no change.
- [x] **#20 "Power reached" rewards missing. Confirmed, small.** Only when a new plan starts in the middle of the game.
  - DONE 2026-12-30: they count from any day; what the account has behind it is worked out from its own Power.

## After the fixes

- [x] Make a lookup that fails loudly when a name, chest or rank is not found (#6, #7, #8, #10 and #14 were all silent).
  - DONE 2026-12-30: unknown ranks, conditions and side-area ranks stop the run. Every item the planner drops was listed: relics, relic shards and Technique shards of hunts, events, tasks and commissions were worth nothing (model key `worth` now). Left out on purpose: cosmetics, starter Techniques, cooked dishes, minigame coins, named single shards.
- [x] Rebuild the model and engines, run all tests, compare the model with the old one.
  - DONE 2026-12-30: 64 engine tests pass, playback equal on 6 plans; builder tests (7) passed before the `worth` table, which adds one key and changes no other.
- [x] Found while running: plans prepared at the same time mixed up each other's area lists.
  - DONE 2026-12-30: fixed in `systems/region.py`; 0 of 12 tries mixed, before 2 of 6 (facts FG119).
- [ ] New whole-game plan; compare with the community chart; test the fights of every area.
- [ ] Retest the Primostar targets.
- [ ] Speed ideas from the review, not checked yet: keep the parsed map and event data between account builds; drop only part of the cache when it is full; play plans in Rust instead of Python.
  - 2026-12-30: the solver works on dates at least 4 days apart: 265 s to 133 s on 113 days, same or better plan. The other ideas are still open.

## Before the plans for the other classes (2026-12-30)
- [x] Find why starting plans take about 7 times longer than the day before, fix it, check the plans stay as good
  - DONE 2026-12-30: weekly hunts put two dates a week into the solver (facts FG122).
- [x] Weapon and off-hand types per class from the game table (`GEAR_SLOTS` in the builder is Wand and Book for everybody; Knight is Sword and Shield, Duelist Sword and Glove, Sage Wand and Ball): income, Power and fights. The Sorcerer's numbers must stay the same
  - DONE 2026-12-30: facts FG120. First-season trial per class: every fight won.
- [x] Gear set pairs, relic draws and Companion gifts valued for the class being planned, not the Sorcerer. Also class rewards in chests (`chests.rs` PROFESSION is Mage)
  - DONE 2026-12-30: per class. Chests pay all classes the same amounts, nothing to change.
- [x] An unknown class name in the input file is refused, not turned into Sorcerer
  - DONE 2026-12-30, also a plan file of another class.
- [x] Side areas no longer block the main path (facts FG123)
- [ ] New Sorcerer plan with that order: seasons 6 and 7 must rank up; compare with the chart
  - 2026-12-30: ran, did NOT pass (facts FG124): season 5 weaker than before, no Season Levels in seasons 6 and 7. Next steps in notes/handoff_add_a_season.md, part A. No class runs before this is fixed.
- [x] Areas open when their fights are won, not at 100% of the recommended Power (user, 2026-12-30)
  - DONE 2026-12-30: facts FG125 to FG128. Recommended Power is no entry condition; barrier doors in side areas are (now counted). Both walls gone in short windows, no fight lost; 64 engine and 7 builder tests pass, playback equal (6 same). Full run still to do.
- [x] Day 60 against the community chart: a choice, not missing income (2026-12-30). A plan that ends on day 60 reaches 4,090k (chart 4,000-4,200k); the 113-day plan has 3,928k there and is above the chart on days 80, 98 and 103.
- [x] Run made shorter; every season judged by the whole plan, season 1 too (2026-12-30, facts FG129)
- [ ] Runs: Knight, Duelist, Sage (the user starts them)

## New seasons (asked by the user 2026-12-30; later, brief in notes/handoff_add_a_season.md)
- [ ] A saved plan cannot grow by a season: `year.py` keeps its last day (`refresh`) and only `--new` goes further. Wanted: keep the days before the new season, replan only what the new content changes, add the new season.
- [ ] Dry run: hide season 7 from the tables, plan 1-6, give season 7 back, add it; compare with the seven-season plan.
- [ ] `CHECKPOINTS` in `year.py` is a typed list of days ending at 618: take the season ends from the tables.
