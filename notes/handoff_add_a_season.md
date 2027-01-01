# Handoff: add a season to a saved plan (written 2026-12-30)

Start only when the user says so. Part A comes before part B.
Read first: `CLAUDE.md`, `notes/planner_review_checklist.md` (last two sections), facts FG120 to FG128.

## User's wishes
- "very, very stable. And only change when you add resources or remove them." Keep days already played; change later days only where new content makes it worthwhile.
- No hard-coded purchases, fixed decision days, caps or fudge factors: everything from the game tables. Never ask for their level, coins or progress.
- No commits. Leave `site/`, `web/`, `scripts/hub_design/`, `.claude/worktrees` and the server on localhost:8767 alone. New content stays local until the user releases it (`notes/release_gate.md`).
- The user starts the Knight, Duelist and Sage plans themself. Do not start them.
- At most 3 solver runs at once, never fill the memory. Never edit planner code or rebuild engines while a plan is running.

## A. First: get past the Power walls (facts FG124)
The Sorcerer plan ran on 2026-12-30 (`plans/sorcerer_plan.json`, `plans/sorcerer_out.json`) and did NOT pass: season 5 is much weaker than with the old area order, seasons 6 and 7 gain no Season Levels. The old order's plan is in `plans/old/` for comparison.
0. DONE 2026-12-30 (facts FG125 to FG128). Areas open at the least Power that wins their way in; `--region-power` (now 1 by default) is only the first guess. Both walls are gone in short windows: day 366 233M instead of 74M, rank 25 on day 429 instead of 560, no fight lost.
   For the next session: old plan files keep their old doors, so plan with `--new`. A daily update keeps the saved doors and only raises them. Steps 1 and 2 below asked why Power stood still at the walls: check first whether anything is left of them. Preparing the doors adds about 10 to 60 s a window.
   Tools: `plans/checks/lowest.py` (lowest winning Power per area), `plans/checks/win.py` (a window before and after).
   The original question: User, 2026-12-30: "Sitting below power recs does not mean we can't attempt the fight. There's a limit to how well we can do there of course." The planner does the opposite: `--region-power 1` makes 100% of the recommended Power a closed door (`systems/region.py` `add`: `power = rcmd * share`), and the fight check (`raise_gates`, `asks`) can only raise a door or put a fight off, never lower it.
   Wanted: an area opens as soon as the account wins the fights that stand in the way, judged by the fight engine with the build of that day; camps, elites, bosses and caves not yet won come later, as now. No fixed lower share: the fights decide. Without any door (share 0) the plan stood at 0.47 to 0.76 of the recommended Power and lost most fights from season 3 on (facts FG109 to FG113), so this needs the real limit, not no limit.
   Check first: is the recommended Power anywhere an entry condition in the client or tables, or only shown? What does the game change below it (rank offset damage `TbFightRankOffsetDamageInfo`, anything by Power)? Does the engine count that?
   2026-12-30: the full seven-season Sorcerer run is done (facts FG131, `plans/sorcerer_new.json`). Open: Primostars in seasons 1 to 3 are under the community targets.\n\n   First test (minutes): for the walls, area 627 (asks 74.8M, plan had 71 to 74M) and area 756 (asks 243M, plan had 201 to 233M), and the areas before them in the queue: lowest Power at which the way-in fights are won, all six classes' builds or at least Sorcerer. Then the same for a sample of areas per season to see how far below the recommendation fights are won.
   Then make the plan use it, and only after that look at 1 and 2.
1. Season 5, days 316 to 370: why does the plan stand just under 74.8M for a month? Compare spending and income with the old plan on those days. Test cheaply: from day 316 of the new plan, plan only to day 416 with a push to 74.8M as early as possible.
2. Season 6, days 430 to 560: what is the most Power reachable by day 517 (plan ending there)? If still under 243M, look for missing late-game income or Power sources; if over, the search misses it.
3. Fix the cause without written-in rules, test on the short windows, then one full Sorcerer run (facts FG129: from nothing, about 50 minutes, estimate; `python scripts/year.py plans/sorcerer.json --plan plans/sorcerer_new.json`; `--start-from plans/sorcerer_plan.json` is about 20 minutes shorter but keeps the old plan's shape. Then `plans/checks/stars.py` for the Primostars).
Pass = mean log Power above 18.0269, every season at least as good as the old one, seasons 6 and 7 gain Season Levels, no fight lost.
Checks: `plans/checks/vfull.py <plan>`, `chart.py <result>`, `why.py`, `lim3.py` (late areas; needs lim paths). They are copies from a temporary folder, paths inside may need fixing. Set PYTHONIOENCODING=utf-8.
Then: the day 60 / 80 dip against the community chart, and whether the Primostar targets 800 and 2,880 pay (facts FG100, FG101; `target.py` needs adapting).

## B. Add a season
Now: `scripts/year.py` `refresh()` keeps `old["last"]`; a longer goal only prints a NOTE, and `--new` starts from nothing. `new_plan()` / `extend()` already resume an unfinished plan, but only while `old["tables"] == tables_mark()`, which a game update changes.
`GOAL_DAY` already comes from the tables (last rank tier with a known next date). `CHECKPOINTS` is a typed list ending at 618: take it from the season ends.
Season 8 starts on day 619 (then 720, 821); its Season Level costs are still empty in the tables. Until they come, season 7 stands in for it (`stand_in.py`, FG178): nothing to do by hand, `STAND_IN` in `tables.py` moves on once the tables hold season 8. Check after such an update that a 618-day plan is still taken further (`search.carry`).

Wanted: when the tables hold a season the saved plan lacks, the ordinary command
1. keeps every day already lived, and drops or remaps steps whose table rows changed, saying which;
2. drafts the new season from the plan's last day (`extend`);
3. searches again only the seasons that look ahead into it (a season is judged with the two after it), and keeps the old days unless the new ones score better over the whole plan;
4. saves after each season, so an interrupted run continues.

## C. Proof
- Dry run: hide season 7 from the tables (in memory or a snapshot, not in `data/`), plan seasons 1 to 6, bring season 7 back, add it. Compare with the seven-season plan: score about equal, days before season 5 unchanged. Use a short version first (seasons 1 and 2, then add 3).
- `scripts/year_parity.py` gives 6 "same"; `vfull.py` loses no fight; note the time against a full new plan (over an hour).
- Record results in `notes/facts.md` and tick the checklist.
