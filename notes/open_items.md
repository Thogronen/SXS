# Open items (checked 2026-12-24, about 17:45 local)

Most useful first in each group. **Checked** = I looked at the file or process now. **Report** = taken from a session's last report or an older note, not rechecked. Nothing was run, built or tested for this list.

Other sessions were still editing while this was written (planner files changed at 15:14, hub files at 16:05), so re-check a line before acting on it. The app's session list shows only part of them; the rest I read from the transcripts on disk ("unlisted").

## Your answers (24 Dec, evening)

These override the tables below where they differ.

| Topic | Answer |
|---|---|
| Recording | Keep it running; you are using it. |
| Grid engine | Not done: movement and spawning rules, then 1v1 and 4v4, PvP and PvE. |
| Unified engine | Progression, fight and grid work in one. It says when to spend to reach a point and confirms you can. |
| Shop budget | Later: give the engine a monthly money budget and rate shop deals. Needs the optimized engine first. |
| Design canvas | Public side uses released data only; new data is ported once there is English text. |
| Recipes | Planner buys only what repays, but also needs a rough value for every recipe and material (buy or sell). |
| Hidden values | Planner and tier lists may use them, without showing it and without it being traceable. |
| Pets | Still to do: a pet walking around at home. |
| Gear page, map gather lists | Both need another pass. |
| Companions picture | OK. |
| Skill book | Needed every skill modelled. `skill_coverage.md` now: Sorcerer 107 and Duelist 107 of 107, Knight 105, Sage 106 (not checked in game). |
| Crucible | Storm Griffin, level 70, from today for almost three days. |

## Proposed sessions (none started; waiting for your go)

| Order | Session | Does |
|---|---|---|
| 1, alone | Commit check | Works out what to commit and what to ignore, rechecks section 2 against the current code, shows you the list before committing. |
| 2 | Grid rules | Movement and spawning against recorded fights. |
| 2 | Public side | Canvas on released data, planner page default bag and beam search wording, the untracked build script, hidden values not traceable. |
| 2 | Design | Gear page, map gather lists, pet at home, running events in Today. |
| 3 | Unified engine | 1v1 and 4v4, PvP and PvE, "cheapest way to win, and when", with-and-without comparison, recipe values. |
| 4 | Ratings refresh | Every ranking rerun on the unified engine (RR001: not before). |

## 1. Waiting on you

| # | Decision needed | Where it stands | Proof |
|---|---|---|---|
| 1 | **Network recording: keep or stop?** | Running since 05:20: recorder plus two watcher pages (port 8788, one reachable over Tailscale), writing `captures\live_1224_052000.pcapng`. Captures hold login data. Your own live map uses it. | Checked: process list and open ports |
| 2 | **May the work be committed?** Which files stay out? | 7 commits not pushed (last push 17 Dec), 64 changed tracked files. The fight and planner sources are untracked (only `api.rs` is tracked). `data\update_pull` (1.2 GB) is not ignored, so settle ignore rules first. | Checked: `git status`, `git log`, `.gitignore` |
| 3 | Grid engine: next job | Choices: monsters walking to the recorded square (138 of 354 now) with ranged monsters keeping distance; stage floors; other stages' rank. | Report: unlisted "arena round nine", "monster fights", coordinator |
| 4 | Unified engine: add a "cheapest way to win, and when" step? Will you record fights when asked? | No engine does the step. Recorded fights are the only judge when old and new disagree. | Report: unlisted "unified engine"; `unified_engine_parts.md`, `unified_engine_worklist.md` |
| 5 | Planner: build a with-and-without comparison for offers (Lucky Statue)? | Not in the planner (no such function found). Planning would get slower. | Report (spending session, 05:37); checked: no compare function |
| 6 | Gear page: does the latest pass make sense? | Built, not on the canvas. Other classes and islands not measured. | `hub_design\PLAN.md` (Gear passes); report: unlisted "hub pages" |
| 7 | Map gather list: draft A (tiles) or C (one list) | Both built, this computer only. The design session leans A. | `PLAN.md`; report: companions session |
| 8 | Skills book and Companions wall pictures: OK? | Waiting since 24 Dec. | `PLAN.md` |
| 9 | Should the design canvas use released data only? | `hub_design` scripts still read the full database, so unreleased content can reach the canvas. | `release_gate.md` "Limits"; report: unlisted "keep update content off" |
| 10 | Recipes: keep buying cheap unsellable dishes for eating? | Planner buys only what repays. | Report: unlisted "milestone plan"; may be overtaken by later planner changes |
| 11 | Wiki: may planner and tier lists use hidden values and show only results? | Not answered as far as I found. | Report: handover |
| 12 | Older small ones | Pet walking around at home; is today's Crucible boss Storm Griffin (server start 12 Dec)? | Report: handover, `PLAN.md` |

## 2. Unfinished work that stopped

| # | What | Where it stands | Proof |
|---|---|---|---|
| 1 | **Ratings refresh** after the skill fixes and new stat values | Still to do. Companion page data (`people_data.json`, 24 Dec 02:34) is older than the new stat values (05:57); pet data is 22 Dec and `relics_page.json` 22 Dec (`relics_modes.json` was rebuilt 24 Dec 14:16). `stat_targets.md` (04:39) predates the final SW020 values. No single command does the refresh. | Checked 24 Dec 18:00: file times; facts SW020 |
| 2 | Relic fight values: relics missing from `relics_all.csv` | `page_data.py` now leaves out sets with a piece not in the list (uncommitted change), so it should no longer stop on 71052; not rerun. The list is still 15 Dec with no known generator. | Checked: `git diff scripts\page_data.py`, csv has no 71052; facts PL120, PL121 |
| 3 | RR001: rerun all rankings on the unified engine | Deliberately waiting for that engine. Until then Speed relic scores are unreliable, so item 1 gives provisional numbers. | facts RR001, PL122 |
| 4 | Planner run does not repeat | Small differences from day 63 (0.2% Power). A fix existed only in a test copy. | `unified_engine_worklist.md`; report: spending session |
| 5 | Planner's fight cache ignores which gear is worn | Still true. The Power cache now includes worn gear (`worn_key`), the fight cache does not. | Checked: cache keys in `walk.rs` `power` and `fight_win` |
| 6 | Season-two tool buying and hunt energy saving | Test copy bought better early, weaker at day 214; question "weigh getting stronger sooner?" was superseded by item 1.5. The hunt itself is now in the planner. | Report: spending session; checked: `hunt.rs` |
| 7 | Speed rule not everywhere | Rust source has it. `sim_port\web\sxs_sim.wasm` is still from 23 Dec (the site's was rebuilt 24 Dec 15:26, from released data); own-turn limits and the 12-turn set search not rechecked. | `battle_rule_gaps.md`; checked: file times |
| 8 | Planner notes are stale | `planner_run.md` and `milestone_plan.md` are from 23 Dec 02:30-02:42, before today's gems, hunt and chest changes. | Checked: file times |
| 9 | Python to Rust, phase 2 and 3 | `update_game` now rebuilds planner tables, suits, planner model, WASM, PvE and monster data, but not `pet_stats`, `gear_curves` or `relic_pulls`. It needs `apk_pull\dumper_deps\decrypt_dlls.py`, which git ignores. Still Python: `build_db`, decode chain, exporters, parity reference. | Checked: `update_game.py`; `rust_port_plan.md` |

## 3. Open to-dos

| # | What | Where it stands | Proof |
|---|---|---|---|
| 1 | **Before any release: planner page starts with one player's bag** | Still there (`DEFAULT_BAG`). The page also still says "Beam Search" and offers a beam width. | Checked: `site\src\pages\planner.ts` |
| 2 | A clean copy does not build everything | `export_paid_shop.py` is untracked, and the ignore rule `bin/` hides 16 Rust programs (`sim_port\rust\src\bin`). Both are fixed by the proposed commit. 10 of 40 Rust tests need generated data that stays out. | Checked: trial clean copy, build and tests, 24 Dec |
| 3 | Check fight model and Power against the game | Never calibrated; every gate and purchase depends on it. | `engine_audit_recheck_2026-12-23.md`, `completeness_checklist.md` section 3, `battle_rule_gaps.md` tests A-G |
| 4 | Unified engine, work list items 0-13 | Map, contract, baseline and order written; nothing built. | `unified_engine_worklist.md` |
| 5 | Fight rule gaps | Own-turn limit, PvP skill scaling, Power-gap on monsters, several skill effects. Much of the older gap table is already done. | `battle_rule_gaps.md` status; `skill_coverage.md`; facts SW021-SW026 |
| 6 | Knight, Duelist and Sage sets not reliable | Some reaction skills counted as worth nothing or left out. SW021-SW025 built more afterwards; sets not rechecked. | `PLAN.md` "Skills page"; facts |
| 7 | Home "Today" list shows running events | Asked for twice; not designed. The events file has no Grand Treasure Hunt or Witching Hours. | `PLAN.md`; checked: `events_daily.json` |
| 8 | Hub pages still to make | Inventory, Classes (needs dungeon ratings and reasons), Wishes, Season calendar, Ledger, Wiki, phone versions. | `PLAN.md` "Order" |
| 9 | Planner completeness | Unticked: dialogue rewards, relic blessing, partner rewards and adventures, arena daily award, dungeon and cooking detail. Some (gems, events) are done since; the list was not updated. | `completeness_checklist.md`; facts PL123-PL125 |
| 10 | Typed values left over | Idle Fantomons, aptitude, relic advisor's element scale. | `typed_values_check.md` update line |
| 11 | Patch procedure steps 3b and 6 never run | | Report: handover |
| 12 | Not started | Resource realm and tier 4/5 gem sources; companion gift sorting by class. | Report: handover (gem income partly covered by PL124) |
| 13 | Housekeeping | `CLAUDE.md` still says "Not a git repo"; duplicate fact ids (PL126 appears twice); `wiki_plan.md` says two relic lists are missing. | Checked (first two); report (third) |
| 14 | Pilgrimage pass | Added by you 25 Dec: we had forgotten it. Not looked into. | Your note |
| 15 | Growth Fund | Added by you 25 Dec. Not looked into. | Your note |

## 4. Ideas for later (from your notes; not to start unasked)

| # | Idea | Source (memory) |
|---|---|---|
| 1 | One "what to upgrade next" list across all systems, judged against income at that rank | `upgrade-order`, `mining-income-gear` |
| 2 | Skill and Charm tier list per region and class, then class scaling per island (roadmap step 1) | `roadmap-2026-12-19`, `class-island-tierlist`, `all-classes-engine` |
| 3 | Gear priorities per class and gear scaling | `gear-priorities`, `gear-scaling` |
| 4 | Screenshot import of your account (the enabler for personal results) | `screenshot-import-goal` |
| 5 | Unlocks view and one limits table (rank, island, date) | `progression-unlocks`, `limits-table` |
| 6 | Fantasia Ascent and free income from exploring and AFK (partly modelled since) | `fantasia-ascent-income` |
| 7 | Affinity and commissions (`notes\commissions.md` exists, so partly answered) | `affection-commissions` |
| 8 | Optimize displayed Power versus real stats | `accuracy-and-cp` |
| 9 | Wardrobe extras: dyes, weapon looks, pet and weapon at home | `outfit-section`, `PLAN.md` |
| 10 | Speed and rounds write-up (without mentioning recordings) | `speed-rounds-writeup` |

## Sessions that can be archived

Finished, nothing waiting in them. Not archived by me.

- Check typed values against tables
- Rust data builder
- Extract island 25 map files (your planner model was rebuilt after it)
- Inventory the Python still in use
- Fix wrong Duelist and Sage skill rules

Keep: SXS Main; companions review (items 1.7, 1.8); stat session (2.1); spending session (1.5); live data reader (1.1); the grid, unified engine and hub sessions (1.3, 1.4, 1.6).

## Done since the handover (checked unless marked)

- Ore no longer counted twice (flat daily amounts gone from `walk.rs`).
- Grand Treasure Hunt, gems and chest relic choices are in the planner (facts PL113, PL115, PL123-PL125; report for behaviour).
- New wardrobe, map, home and profile on the shared canvas; old boards cleared (report).
- Site planner engine rebuilt from released data (facts PL126; report).
