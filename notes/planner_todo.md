# Planner to-do (1 Jan 2027; list passed on by the session "Planner: open areas by winnable fights", to be done in the review session)

Done: playback in Rust everywhere except the rough draft (FG170); hunts, Dawnium offers, a dungeon's own rewards, season end (FG168-170).

Corrections
1. DONE (FG171; saved plan is 18.5221 now). Dungeon melt yield: a whole Mythic piece = 50 shards = 100 Divinecraft Stone (season 1: 20 = 40 Refined Ore); 100 loose shards = 200. builder economy.rs ~719, events_modes.py ~120. New baseline: score old and new plans again.
2. DONE: a piece is at most one level of all slots, untouched ladders are offered 5 levels (lp.rs). The 0.6 plans in `in_parts`: tried, no gain, slower. Choosing left-out columns by room: no difference at 113 days; the 618-day comparison was stopped unfinished, so not in.
3. DONE: after its first pass `proven` only raises a requirement, so it ends by itself.
Stronger
4. DONE (FG173). Sale days of everything on the Trading Post put right with it.
5. DONE (FG174).
6. DONE for the Off-Hand (FG175). Uneven skill and relic slots: measured, not worth it (FG179).
7. Mostly gone: wanted and done uses agree within a few percent over 113 days. Left: a recipe of which the average income is only part of one.
Income not counted
8. DONE (FG176).
9. DONE for the large ones (FG177, with the small ones left out listed).
10. CHECKED: bingo and visits were in already; recipes see 7.
Speed
11. Solver: overlapping windows, left-out columns by room, HiGHS "Unknown"; fight results kept between runs; memory per fight engine.
12. Python out: the solver is DONE (FG172, planner/yplay/lp.rs with vendor/highs). Still Python: rough draft (also HiGHS, can use the same file) (frame.py `solve`, `play_draft`), year.py loops, tables/systems.
Then
13. Full 618 days with fights against plans/sorcerer_one.json (18.6254 then) re-scored under the corrected rules, in percent. Ask first.
14. Stand-in season 8: DONE (FG178), season 9 not; average-luck and nine-in-ten plans side by side; graphs per stretch.

Limits: one heavy job at a time (13 crashes since 28 December, one more on 1 Jan 04:41), stop under 2.5 GB free; no edits or rebuilds while a plan runs; look at the Royale session's edits before a rebuild; no commits; no typed numbers, all from the tables; list findings before fixing.

## State, 1 Jan 2027 morning (items 2 to 10 done)
New baseline: the saved plan under the corrected rules scores **18.5818** over 618 days (was 18.5221) and 15.1206 over 113 days (no fights).
113 days: four solver steps 15.1461, 15.1844, 15.2011, 15.2083, a fifth 15.2114; with all 1,366 fights and the dungeon runs won **15.1772** (best before: 15.1483).
Parity 6 of 6 the same, builder tests 7 of 7. year_plan.exe, strength.exe, sxs-builder.exe and planner_model.json are the new ones; before: plans/engine_before_shards_gems.
Older plans are converted when read (`search.py` `read`, mark `pieces`).
Open: the solver ends "stopped short of certain" on 618 days (the playback judges, so no wrong plan comes of it); rough draft still Python; items 13 and 14.

## State, 1 Jan 2027, look-ahead and second full check (FG178 to FG185)
Look-ahead of one season, season by season with fights, spaceship rewards, ruins, the hang on late days: done. Parity 6 of 6 the same, and the late stretches over day 618; builder tests 7 of 7; cut off and taken further works.
New programs, `planner_model.json` and two parts of the fight pack are installed; before: plans/engine_before_lookahead.
Next: item 13, the full run from `plans/sorcerer_seasons.json` (ask first; about 1.5 to 2 hours, estimate). Open: Affection Tokens from Bounties (no number a day in the tables), sales assume buyers (FG182), remaining Python (item 12), item 14 without season 8.

## State, 1 Jan 2027, evening (FG186 to FG189)

- Done: team rewards after a week, small achievements, Bond Odyssey, Dispatch from season 3, resource map. Installed: model, year_plan, strength, sxs-builder; before: `plans/engine_before_small_ach/`.
- `plans/sorcerer_seasons.json` replays at 18.6910 to day 618 with these rules (18.7015 before): start the full run from it.
- After the full run: `python scripts/resource_map.py <plan>`, then the visuals the user wants: what to expect and what to focus on.
- Evening, later (FG190 to FG194): score = Power once, real stats twice; Affection Prayers; listing limit; 60-day steps, stop rule. `plans/engine_before_stats/` holds everything from before it. Old scores do not compare.
- Done: a table change gets a season solve from today on (`new_tables` in year.py). FG195: dungeon bars fixed.
- To do: relic pulls and the lines a Refinement keeps are still chosen by Power.
- Agreed 2027-01-01: the base plan has no holiday events; they are slotted in per server (FG199).
- Agreed 2027-01-01: the merchant reserve (FG197) is a target like any other in the inventory graph: keep = what the plan has assigned (an upgrade, a dated purchase, the merchant), free = the rest. Today the planner only assigns materials to upgrades due that day; KEEP and BUY in `p_chest.py` are typed examples.
- Done: home shops of friends and guild members (FG203), keep-or-spend list with the merchant (FG204). Not done: the storage page still shows typed examples.

## Day 36-46 dip against the community chart (1 Jan 2027, evening)
- Measured on the newest plan (`plans/sorcerer_base.json`, seasons 1-5 done): +14% above the chart's middle on day 35, 0% on day 37, -9% on days 43-44, -10% on day 45, -7% on day 46, +14% on day 47.
- Older runs point at planning ahead (FG035, FG061, FG110, older rules): season 1 planned alone ended day 46 at 4.52M or more, with two seasons ahead 3.64M to 3.81M. Spending only the leftovers of day 46 (+0.8%) does not test this.
- The 128 Primostars belong to the chart's author at 4.89M, not to the free row (4.0-4.2M at level 123; ours 127).
- TO RUN after the full run, one at a time: a plan for days 1-46 only under today's rules (new plan file, nothing overwritten). Day 46 at 4.0M or more = the dip is a choice. Under it = look for missing income, then Power-only scoring and holiday events.
- Decided by the user, 1 Jan 2027: everything listed on the Trading Post finds a buyer, and average drops are fine. No weaker-sales or luck runs (drops the luck part of item 14).
- Full run `plans/sorcerer_base.json` (1 Jan, no holiday events): seven seasons and one pass over all days, 3,524 fights, 0 lost; 22.7254 over 719 days from 22.5613 (+18%). The memory guard stopped it in the second pass, no final report. Graph: `plans/power_per_day.html`.
- Result (FG205): the stronger season 1 loses about 1% over days 1-214, so the plan's opening stands and the dip on days 36-46 is saving for season 2.
- `plans/resource_map.json` and `notes/resource_map.md` redone for `plans/sorcerer_base.json` (1 Jan 2027).
- Open: seasons 2 to 7 were not tried from nothing; days 81-214 came out 4-5% stronger when worked out only to day 214, which may just be not saving for season 4.

## Planning from any day (measured 1 Jan 2027, evening)
- User: a full run from zero, and the same from wherever a player is, still as strong as possible.
- Round trip of the plan's own account typed in as an input (plain fields: player level, rank, areas, gear, skills, relics, prayers, Fantomon pulls, relic boxes, bag): day 60 reads as 2.79M Power instead of 4.25M, day 250 as 26M instead of 100M. Part is the test (Fantomon level, companion affinity and carts have fields that were not filled, or not in the right order).
- No plain field: statues, Astral Pact, vouchers, season levels and refining, Fantomon aptitudes, gems per slot, island shops, dungeon gates and grades, Demon Battlefield, dishes, achievement counts, bingo, hunt progress, what this week's limits have left. `personal_upgrades` can name any ladder, but charges the bag for it.
- An update on a saved plan only searches `--refresh-seconds` (15) in the near seasons; later days keep the old plan. A far-off account needs every season from that day worked out again.
- To do: full account import, missing parts filled from the plan at the same Power and marked as assumed; test = typed account equals the plan's account (Power, stocks, next day); then a new plan from day 60 and 250 against the rest of the full plan.

- Before the next full run: season 6 gap against free players (FG206), first Nightmare, Hell and Abyss dungeons (FG098).
- Steps from here to the next full run: `notes/planner_search_plan.md` (proposed 1 Jan 2027; not approved yet).
