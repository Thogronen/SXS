# HANDOFF: Sword x Staff optimizer, full state (2026-12-16)

For the next agent. Read this first, then `notes\overview.md` (system map) and, for relics and the battle model, `notes\handoff_relic_sim.md`. Numbers below come from the notes and session reports; where a figure was not re-checked it says so.

## 0. Rules (from the user and `CLAUDE.md`)
- **Read-only on the game.** Never modify the game, touch its servers or automate play. Screenshot readers run locally.
- Query tables with `python scripts\q.py` (database `data\sxs.db`), not raw JSON in `data\json` or `data\exports`. Do not edit `data\sxs.db` or `scripts\q.py`.
- `notes\facts.md` is append-only. Not a git repo: no commits.
- Game art stays local: never publish pages that contain it (`relic_tiers.html`, `relic_tracker.html`, `world_map.html`, `data\icons\`). Send local pages with SendUserFile.
- Ask before any download, install or re-pull of the APK. Re-pulled APKs go to `C:\Github\SXS\apk_pull\` permanently.
- Run Python as plain `python`. In PowerShell, write scripts to a file instead of `python -c "..."` with quotes.
- The user follows on Remote Control: put questions in reply text. They want no "probably": mark every figure as table (T), measured (M) or assumed (A).
- The user finds too many sessions confusing (17 exist). Do not start sessions without being asked; work here or in a subagent.
- Every final reply starts with a spoken `**TL;DR:**` line (user's global CLAUDE.md).

## 1. Goal
A data-driven daily roadmap from the client's own data: "push as much and as far as we can every day", knowing what to push and what to keep. Free-to-play: push ahead early, spend what is needed, keep what end-of-season rewards and events need. End product: **one state file of the user's numbers + a daily planner** that loops unlocks -> income -> power -> fights -> push or upgrade or wait. Neither is built.

## 2. The user (latest known)
| | |
|---|---|
| Server | Global, started about 2026-12-11 |
| Class | Mage. Class II Sage vs Sorcerer undecided; sims recommend Sorcerer. Class switching only at level 100 (about four weeks out) |
| Level, rank | 44-45, Elite I (= Bronze1 sub rank) |
| Stats | ATK about 6.63K, SPD 3,690, power about 85,800 (level 44 screenshot: ATK 6.3K, DEF 4.29K, HP 25.6K, SPD 3.34K) |
| Gear | staff Orange +43; helmet Purple, armour Blue, greaves Purple +40. Four slots (no off-hand for base Mage) |
| Skills | Blazing Fire Ring, Flame Jet, Fireball, Wind's Delight (skills Lv 37 per `skill_rating.md`) |
| Map | just cleared Cinder Ridge V. Cinder Ridge VI needs level 46 and the Nina story step in Fortburg |
| Companions (affinity) | Killian 20, Hermes 20, Qin 20, Akane 17, Karlos 2, Chief 1. All Common. **No pets** |
| Other | Bed Blessing 20, 38 goddess statues, Monthly Pass (Bed 3,847 XP/h), guild "Calcifer" |
| Confirmed by user | every ready skill casts each turn (player) |
| Rules the user set for the sim | gear = average of Blue and Purple until the daily gear dungeon is cleared at S grade; "legendaries" read as Orange and above |

## 3. What exists
### Data
- `data\sxs.db`: 620 Luban tables + item ledger (`item_flows`). Schema `notes\schema.md`. Validation `notes\data_validation.md`, `ledger_report.md`.
- `data\entities\entities.db`, `world_map.html`, `region_requirements.csv` (recommended combat rating per region): from `notes\entity_decode.md`, `entity_regions.md`, `region_requirements.md`.
- `data\level_props.csv` (stat curves, incl. companion curves 5000-5010). `data\icons\` (game art, private).
- APK and asset packs: `apk_pull\` (see its README).

### Notes by system (state)
| System | Notes | State |
|---|---|---|
| Overview / map | `overview.md`, `systems_map.md` (first draft, outdated) | |
| Facts register | `facts.md` (B019-B040 battle, C001-C009 companions, X001-X002 interaction XP) | append-only |
| Daily shop, kingdom shops | `shop_value.md` (sections 13-22 override earlier), `shop_buy_guide.md`, `shop_q.py` | solid; random discount not confirmed live |
| Dawnium income | `dawnium_income.md` | solid |
| Stamina, taps, XP, Bed | `stamina_budget.md` (top part + update 3), `stamina_model.py`, `xp_model.py` | good |
| Rank / promotion | `progression.md`, `rank_promotion_sources.md` | drop rates unknown |
| Farming | `farming.md` | needs guild Hall/Shop levels |
| Map and unlocks | `region_requirements.md`, `unlocks.py` (lookup by level, rank, day, region; built late, unchecked) | |
| Gear and power | `rating_equip_relic.md`, `rating_model.md`, `rating.py`, `skill_rating.md` | 81-98% of 85.8K explained |
| Skills, prayer, class | `skills_upgrades.md`, `goddess_prayer.md`, `mage_sorcerer_vs_sage.md` | |
| Relics | `relic_tier_list.md`, `relic_tiers.html` (+ `tier_page.py`, `tier_stars.py`, `tier_stability.py`), `relic_tracker.html` (do not edit) | see `handoff_relic_sim.md` |
| Companions | `companions.md`, `companion_priority.md`, `companions.py/.json` | |
| Battle model | `battle_sim.py` (+ `battle_sim.md`), `grid_sim.py` (+ `grid_sim.md`, `battle_replay.html`), `damage_simple.md` | only the damage formula checked in game |
| Simulated player | `progression_bot_plan.md`, `battle_check.py`, `entrance_sim.py` -> `entrance_fights.md`, `day1_plan.md` | in progress, stopped (section 4) |
| Forum check | `forum_crosscheck.md` | done |

## 4. Work in progress (pick up here)
### a. Simulated player (session "sim-player", stopped on the usage limit)
Plan: `progression_bot_plan.md`. Pieces:
- **Power by part** (`skill_rating.md`, `rating.py`): done, not checked in game. Day-one account about 21,100 power (floor, no companions or pets).
- **Stats rebuild** (`entrance_fights.md`): built the level 45 account from rating parts; now ATK 5,919 / DEF 4,457 / HP 25,176 / SPD 3,683, against `battle_sim.SHEET` short by ATK 11%, DEF 9%, HP 23%. `SHEET` has 7,200 more HP than the level 44 screenshot; settle which record is right.
- **Entrance fights** (`entrance_sim.py`, `entrance_fights.md`): every region entrance for a day-one F2P mage. Says the tutorial boss needs level 10, which is implausible: the model is probably too harsh early. Uncalibrated.
- **Unlock lookup** (`unlocks.py`): built, not checked.
- **Planner loop**: not built.
- First `battle_check.py` run said the user loses the stage 102 story fight and the Geocrusher (stage 1293); that run used the too-weak account (about 2,700 ATK). Rerun on the rebuilt stats.
- **Conflict:** `battle_sim.py --checks` gives Geocrusher 100% with Killian, Hermes, Qin at partner level 44 (35% at 30, never at 20). The partner level is assumed; get it from the Geocrusher team screen.

### b. Relic tier page
See `handoff_relic_sim.md`. A rebuild (grouped by damage, health, defence and speed; boss elements; "vs X" tags) ran but was **not checked or sent**. Tiers still compare each relic within its whole element, so some groups have nothing above C. 83 of 300 top-four lists changed in an earlier rebuild without explanation: explain before recommending swaps (including the equipment session's suggestion to level Imp's Statuette and Thunderbolt Halberd). Build takes 30+ minutes: run in background.

### c. Battle model calibration
Fire Ring damage within about 1% of the user's hits. Wind's Delight corrected from its description (B026; about 3,290 vs 3,280 seen) and the turn count settled (B030). Never validated on a whole fight.

## 5. Waiting on the user (ask once, as one list)
1. **Battle Test** result: Boss, difficulty 1, 10 rounds, unlimited monster HP, monster damage 1 (model expects about 14,400 per round; older figures 14,800 / 21,700 are superseded).
2. ~~Wind's Delight~~ settled (user, 2026-12-16): description values in facts B026, 12 turns in 10 rounds at SPD 3,690 (B030). Stale "Wind's Delight is a guess" lines remain in `battle_sim.md` (lines ~98, 112, 118) and `grid_sim.md` line 48.
3. One recent hard fight: enemy, rounds taken, HP left.
4. Screenshots: full attribute page, power detail screen, skills with levels and ranks, worn and spare gear, partners, relics, Geocrusher team screen.
5. ~~Publishing rule~~ answered (user, 2026-12-16): no rule was removed. The project will become a website hosted by the user. Until then, publish nothing; game art stays local.
6. Lower priority, raised by older sessions: guild Hall/Shop levels (farming), spender budget, planner priority (recommend progress), after a realm hit one number or several items, today's vault discounts.

## 6. Established findings worth keeping in mind
- Interaction XP: rule 1 (10 XP) x sub-rank multiplier (class 2, Bronze1 3.5) = 35, matching the user's report; mine 70 = 2x. Where the rule is applied is not in client data.
- Sub-rank multipliers: TbLevelNumber class 6 (Bronze1 3.35) for materials, class 2 (3.5) for XP.
- Stamina: normal overworld kill 502 Battle Essence (150 x 3.35), no XP; sand tap 337 per 5 stamina; regen 5 an hour.
- Shop: each good gets a random discount (from code). Vault stamina free; Vault Stellatie 50 Dawnium; tool packs 40-60.
- Companions: every met companion's affinity stats add to the player. Cumulative affinity L10 4,100, L20 10,600, L30 19,750, L40 32,410, L50 49,010 (cap 50 at Elite I). Journal gifts x2, favourite category x1.25 (Akane flowers, Killian books, Hermes valuables, Qin/Karlos/Chief daily goods). Percent jumps at 20/30/40 (e.g. Akane 20 +1% damage, 30 and 40 +3% base ATK; Qin 30/40 +3% SPD). Cheapest next gain: Akane 17 -> 20 for 2,160 affinity.
- Best four-skill sets (sim only): Sorcerer Flame Jet, Wind's Delight, Light of Dawn, Fiery Star Trail; Sage Blazing Fire Ring, Flame Jet, Wind's Delight, Dark Bullet. Sorcerer about 28% faster kills.
- Skills start on cooldown; turns = rounds x sqrt(SPD) / 50.

## 7. Unexplained or not in client data
3,190 Battle Essence kill; sources of 8-9 idle treasures; where interaction XP is applied; live shop discounts and drop chances; realm swing damage; about 10% of power (cooking, exploration, visage, affix rolls are candidates).

## 8. Housekeeping
- Throwaway scripts in `scripts\` (`a1-a7`, `t1-t9`, `m1-m5`, `d1-d4`, `e1-e6`, `v1-v9`, `peek`, `probe` ...). Ask before deleting.
- `systems_map.md` outdated; `shop_value.md` has superseded sections; `facts.md` open questions partly answered.
- Preview server `tiers` (port 8765, `.claude\launch.json`) may be running; stop it only if you started it.
- 17 side sessions are idle; offer to archive them once their notes are confirmed in this folder (user's yes needed).

## 9. Suggested order for the next agent
1. Ask the section 5 list (items 1-5) in one message.
2. Check the relic page rebuild (desktop and phone width, no console errors), then send it.
3. On the Battle Test result: calibrate `battle_sim.py` and the rebuilt stats; settle the HP disagreement.
4. Rerun `battle_check.py` for stage 102 and the Geocrusher with the partner levels from the screenshot.
5. Study the unused tables listed in `overview.md` section 4 (rank damage scale, Battle Test difficulty, gear affix weights, gems) before trusting fight or power results. All 620 tables are in the database (`table_coverage.md`).
6. Write the state file (`data\state.json` or similar) from the screenshots, then build the planner loop on `unlocks.py`, income scripts, `rating.py` and the fight sim.

## 10. Battle model requirements added by the user (2026-12-16, after the above)
- Several modes per class, picked per map need (Sage: Shadow, support, or Mage-line skills). Skills limited to the class line.
- Skill unlocks follow wish income (`goddess_prayer.md`); later, real accounts: the player ticks owned skills and the sim says what to run where.
- Effect Rate gains value when the loadout has control (check boss resilience first). Model Effect Dodge (monster control effects) and boss abilities/passives.
- Also still open: later class tiers' skills, character growth per region, summons soaking damage, crossing out stats the loadout cannot use. Detail: `handoff_relic_sim.md`.
- Update: the relic page rebuild (grid, boss elements, class-line skills, "vs X" tags) was checked (desktop and phone width, no console errors) and sent to the user; section 4b and step 2 of section 9 are done.

## 11. Next goal from the user (2026-12-16): a solution per stage
- No "usual four" exists. For each stage/boss, recommend what to slot and which skills to run (relic + skill swaps first; gear swaps later, more work).
- Starting point: `tier_page.py` `bosses()` already builds each region's bosses with their attack elements and resistances; score them one boss at a time instead of averaged, and add a Region -> Boss picker. Boss mechanics are not modelled yet, so say so per stage. Removed the page's "Usual four" row; "Your best" (marked relics) is still a region average.

## 12. Relic page: setup swapper (user agreed to hand off, 2026-12-16; not built)
- Want: see how your current setup stacks up against something else. It replaces a "compare box" idea and the What to wear panel.
- Design proposed: your four per element, saved separately; "Try it" on any relic (owned or not) replaces one of the four; the replaced one goes to a bench row for one-tap undo; stars per relic (2-star vs 4-star must work, unowned too); show kill speed and survival against your setup, with Keep / Revert. Starting setup = the current What to wear suggestion.
- Limit to state on the page: totals would be single-relic results added up (assumed), so 1-2% differences are ties.
- Stars are not tied to rarity colour (user). How the game displays stars is unknown to us; a screenshot would help.
- Owned relics on the page are marked with a star-count badge top right.

## 13. Relic page: needs faster calculations and a code clean-up (user, 2026-12-16)
- Problem: results are precomputed by running simulated fights per relic x class x region x PvE/PvP x level x star. A full build takes 30+ min, so shortcuts crept in (1-4 stars were interpolated until 2026-12-16; now simulated by `python scripts/tier_page.py stars`, included in a full build), custom setups can only be added up, and player stats cannot be entered.
- The page code is messy: `scripts/tier_page.html` + `scripts/tier_page.py` grew request by request; features were patched in, some removed controls left dead state behind (level toggle, `levelMarks`, `tierRows`, `slotRow`), and data, rules and layout are mixed.
- Direction to evaluate (assumed, not tested): (a) a closed-form damage and survival estimate that runs in the browser, checked against `scripts/battle_sim.py`; (b) failing that, port the fight loop to JavaScript and run it on demand in a web worker; (c) cache results per relic and only rerun what changed. Then rewrite the page with data, rules and drawing separated.
- (a) or (b) would also allow real setup comparisons (section 12) and a stage picker using the player's own stats (section 11).
- **Decided (user, 2026-12-16): (b), in JavaScript first; port to Rust once the numbers are settled.** Started: `engine\` (see `engine\README.md`). The fight core matches `battle_sim.py` bit for bit on 558 recorded fights (369 with random rolls); about 280 µs per fight vs 1,150 µs in Python, not optimised. Unit building and scoring are ported too (`engine\build.js`, data in `engine\data\game.json`), matching Python on every recorded result. Next: rewrite the relic page on the engine (port `tier_page.py`'s skill-line swaps, boss lists, best-four search and tiers), then check it in a browser.

## 14. Relic page rewritten on the JavaScript engine (2026-12-16)
- New page: `notes\relic_app.html` from `web\` (`python scripts\page_build.py`, ~10 s; see `web\README.md`). Matches the old page's cards, tiers and set tables; adds editable ATK/DEF/HP/SPD.
- Sections 13 (speed, clean-up) is done. Still open on it: setup swapper (section 12), per-stage picker (section 11), one-tap marking, deleting the old pipeline once the user is happy.
- The stats boxes change your numbers only; how much relics are worth on later islands still assumes the recorded character grows with the monsters.


## 15. Platform design agreed (2026-12-16)
The site design is in `notes\platform_design.md` (audience, toolchain, art, pages, build order). Start there for any new page work; the relic page and engine are its first pieces.

## 16. Site, build step 1 done (2026-12-16)
- `site\` (TypeScript + Vite): shell, player profile with export/import, relic page on the shared profile. See `site\README.md`. No other packages.
- Relic page matches `notes\relic_app.html` in 15 setups at 1280 and 375 px (cards, what to wear, set tables identical). Phone speed not measured; not tried on a real phone.
- `web\view.js` and `web\pool.js` changed to take a profile store and a worker factory; the single-file build still works.
- Open: the model treats any entered stat screen as a Mage's at the recorded level/rank (matters for guild members); `engine\data\game.json`, and so the site bundle, holds the user's own stats and companion levels (decide before publishing); tied boss percentages can swap order between data builds (`tier_page.boss_hits`).
- Next step in the design: the map with area information.
