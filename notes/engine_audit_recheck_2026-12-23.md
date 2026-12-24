# Engine audit recheck, 2026-12-23

Rechecks `engine_audit_2026-12-22.md` against code and data as of 2026-12-23 about 17:30. Read-only: nothing built or run that writes, no parity tests run, nothing checked in game. Planner files were being edited today (`walk.rs` 16:58), so line numbers can drift.

Status: **fixed**, **partly**, **open**, **not checked**. Short paths: `walk` / `combat` / `model` = `sim_port\rust\src\planner\*.rs`; `export` = `scripts\export_planner_model.py`; `page` = `site\src\pages\planner.ts`. "0.3" = audit section 0 row 3; "1:Sand" = the section 1 row.

The planner was rebuilt since the audit: `planner.rs` now only searches and serves, the walk is in `planner\`, and table values come from `sim_port\data\planner_model.json`.

## Severity H

| Ref | Finding | Status | Evidence |
|---|---|---|---|
| 0.1, 4 | Gear "+" cap per tier | **fixed** | `walk:1038` uses `equip_cap`; export reads `TbSystemLevelLimitInfo` (`export:38-53`). Export: Elite I 70, Expert I 100, Champion I 130 |
| 0.2 | Five gear slots | **fixed** (small gap) | `walk:239`, `:1040` charge 5 from Apprentice. `combat:392` counts Off-Hand in Power only from Elite |
| 0.3, 2:Pets | Fantomon cap by rank | **fixed** | `walk:236`, `:244`, `:1423`; export Elite I 50 |
| 0.4, 4:level income | XP only from Bed | **fixed** as far as data allow | `walk:935-954` objects and fights, `:1544` Bed speed-up. XP per object is still three measured points (`export:1068`) |
| 0.5, 1:Rolla etc. | Hand-set Power, incomes, yields, boss gates | **partly** | Power = game rating (`combat:383-526`); gates = fight model (`walk:864-877`); shop, event, commission, daily values from tables. Still hand-set: see next table |
| 0.6 | One player's inventory as page default | **open** (user: fine while testing, fix before shipping) | `page:11` cart levels, `:14-43` bag, `:313`, `:331`, `:637`. The Rust start state is now clean (`walk:178-189`). `main.ts` lists the planner page unconditionally |
| 1:Mop-up | Mop-up tools missing | **fixed** | `walk:1183-1192`; hit size is measured, not table (`walk:56`) |
| 4:caps | Gear, pet, relic, gem, skill caps | **fixed** except gems | `walk:233-236`, `:1043` skill slot = player level; gems are not modelled at all |

### Hand-set numbers still in the planner (0.5)
- Listed in `walk::ASSUMPTIONS` (`walk:46-84`): play hours, XP per object, tap yields 1,200 / 120 / 150 (`walk:1135`), mop-up hit, shop and Dawnium rules, 1,000 Dawnium reserve, season rules, pet team, companion split.
- Cart unit values 20, 20, 1, 10, 12.5, 8, 100 (`walk:34`, `planner.rs:169`). The page calls this optimizer "exact".
- Not in the list: +30 stamina a day once a region is entered (`walk:1503-1505`); 4 Destiny Fruit a day (`walk:1531`); charm count by rank (`combat:288`).
- **New: melted gear is counted twice.** `walk:732-734` gives the table melt yield of every idle roll (PL067), and `walk:1168-1169` still adds the old flat 20 Refined Ore and 120 x rank Raw Ore "spare gear melted". It inflates ore, so gear "+" may climb too fast.
- **New: the list is stale.** `walk:53` (Blue/Purple average gear) was replaced by drop-based gear (PL066, `walk:744-771`).

## Severity M

| Ref | Finding | Status | Evidence |
|---|---|---|---|
| 0.7 | Promotion needs drops and flowers | **fixed** | `walk:1009-1012`, farmed at `:1117-1123` (drop chance 0.301) |
| 0.8, 2:Cosmetics | Appearance levels not counted | **partly** | Planner counts them (`walk:271-275`, `:198`); no match in `rating.py`, `engine\build.js`, `game.rs` |
| 0.9, 3:Commissions | Commissions missing | **fixed** (expected value) | `walk:1207-1221`; delivery costs not charged |
| 0.10 | Refined Ore supply | **fixed**, see double count | `walk:732-740`, `:1224-1229`, `:1398-1405` |
| 5:stall +29 | `planner_run.md` not rerun | **partly** | Rerun 12-23 02:42 (gear reaches +147), but the model and walk changed at 15:45-16:58, so it and `milestone_plan.md` are old again |
| 0.11 | Two planners | **partly** | Rust is the planner; `export:13` still imports `planner.py`. Output contract in `progression_engine_plan.md`: not checked |
| 0.12 | Luminium 1:1 claim | **closed** by user (AU004) | |
| 1:Sand | Chrono Sand relic sink, Rare/Epic | **fixed** | `walk:665-715`, `SANDS` at `:32` |
| 1:Battle Essence | Kill yield unexplained | **open** | tap yield assumed 150 (`walk:1135`) |
| 1:Covenite/Ticket | Guessed value | **fixed** for Covenite | `walk:310-334`; Lucky Ticket not checked |
| 1:Luminium | No spend | **partly** | `walk:477` recipe purchases only |
| 1:Voucher, Affection Token | No modelled source | **open** | no reference in `walk` or `export` |
| 1:Arena | Shop missing | **fixed** | `walk:1535-1536` |
| 1:Kingdom coins | Region shops absent | **fixed** | `walk:1288-1325` |
| 1:shards, gems, gifts, food, cooking | Missing | **partly** | gifts, treats, dishes in; gems only sold (`walk:583`) |
| 2:Relics | Slots ignored; relic page on old JS | **partly** | planner raises 20 slots (`walk:685`, `:75`); page still `web\compute.js` (`site\src\relic.worker.ts:2`) |
| 2:Techniques | Placeholder ranks, summons | **not checked** | planner ranks now follow shards (`combat:100-111`); tier lists not opened |
| 2:Companions | Adventures, talents, no board | **partly** | `companion_adventures.md` and an export script exist; planner does not read them; board listed in `scripts\hub_design\PLAN.md:10` |
| 2:Gear page | Designed, no page | **not checked** | |
| 2:Set bonuses | Flat 8% | **fixed** in planner | `combat:62-93`, `:266`; owning the sets is assumed |
| 2:Gems | Not modelled | **open** | |
| 2:Dishes | Flat value | **fixed** | `walk:282-285`, `:341-475` |
| 3:Seven-day, funds, passes | Flat lumps | **fixed** (free tracks) | `export:534-549`; paid tracks, dated linkage events and Fantasia funds not read |
| 3:Arena rewards | Flat | **fixed** | `walk:1535` |
| 3:Fantasia Ascent | No rewards or task | **open** (combat scale only, `battle.rs:327`) | |
| 3:Daily Dungeon | Partly | **partly** | free runs in (`walk:735-740`); paid runs not bought |
| 3:Grand Treasure Hunt | Script only | **open** | |
| 3:Auction / Trading Post | No income model | **partly** | `walk:585` sales, `:405` purchases; buyers assumed |
| 3:Season ranking, badge, sign-in | Missing | **partly** | season score `walk:219-231`, sign-ins in events; badge and ranking not |
| 3:Secret Area, Joint Strike, etc. | Missing | **open** | |
| 3:Starfrost Fete | Notes only, ends 8 Jan | **open** | |
| 4:bless | Ignored | **partly** | season levels and season skills modelled (`walk:208-231`, `:1049`); gear/pet/relic bless not |
| 4:unlock gates | Unused | **partly** | `walk:833-862` region, level, day gates; unknown story keys never block; some levels hard-coded (`:723`, `:1162`) |
| 4:pet, relic, gem, bless costs | Hand-copied curve | **partly** | pet EXP from `TbLevelExp` (`export:1030`), relic level costs in model; gems not |
| 4:stamina per action | 5 on 4 entities | **open** | |
| 4:mop-up, ore tap, Grand Mine | Unexplained | **open** | |
| 4:Refined Ore/day, drop level, gear bless | Open | **partly** | drop sources found (PL065); gear bless not |
| 4:milestones | Day 7 and 14 lumps | **partly** | events from tables; `milestones.csv` not read |
| 4:fight vs real game | Never checked | **open** | still "uncalibrated"; model Power about a sixth low on 12-23 (PL059), about 9% after PL066 |
| 5:"Not a git repo" | `CLAUDE.md` | **open** | line 3; `sim_port\` planner files and `page` are still untracked |
| 5:fight model on relic page | No switch | **open** | `decipher_status.md:100` |

## Severity L

| Ref | Finding | Status | Evidence |
|---|---|---|---|
| 1:Raw/Refined Ore ledger | Cost sink missing | **open** | `item_sinks` has no 41300/41301 rows |
| 1:Temporal Crystal | Sink not modelled | **open** | |
| 1:Badges odds | Hard-coded | **fixed** | read from the model's `odds` (`model:396`) |
| 1:Wheel/event tickets | Expire | **partly** | event claims from tables; expiry not checked |
| 1:Wood/Stone | Two optimizers | **partly** | walk has `cart_day` (`walk:1233`); `cart_opt_json` still separate |
| 2:Charms | Unstable Aura | **open** | `decipher_status.md:22` |
| 2:Titles, badges | Not looked at | **open** | |
| 2:Home items | Not recorded | **not checked** | |
| 2:Astral Pact | Not in any engine | **open** | planner only records season score |
| 3:Legion fights, buildings | Missing | **open** | shop only |
| 3:Battle Royale | Notes only | **open** | |
| 3:Festival shops, gachas, minigames | No skip decision | **open** | |
| 4:rank days after Champion III | No gate | **fixed** | `walk:828-830`, `:1011`; run shows days 114, 215 |
| 4:statue counts | Two assumed | **fixed** | from region data (`export:100`); values not re-counted |
| 4:season score | Not computed | **fixed** | `walk:227` (skill part assumed) |
| 4:treasure sources | 9 with no source | **partly** | `item_flows` now shows a chest, pay award or shop row for up to 3; `CLAUDE.md` line is old |
| 5:Fantasia "not started" | `decipher_status.md:31` | **open** | |
| 5:Rust build broken | `todo_2026-12-20.md:31` | **open** (stale line) | |
| 5:db build risk | same file `:66`, `:72` | **open** (stale lines) | |
| 5:coordinator handoff | Superseded waits | **open** | "Sessions live now" table still there |
| 5:F080 "assumed" | `facts.md:85` | **open** | |
| 5:duplicate fact ids | 9 listed | **open, worse** | 34 ids repeat, including PL042-PL067 (rough script count; some may be row plus bullet) |
| 5:untagged facts | About 40 | **not comparable** | a rough pattern finds 28 |
| 5:old hub data | 12-19 / 12-17 | **partly** | site relics and search are 12-23; `engine\data\search.json` still 12-17 |

Also stale: the planner page still says "Beam search" with a "Beam width" box, which the planner now ignores (`planner.rs:132`, `page:645`, `:676`).

## Section 6 (user's answers)

| Answer | Status |
|---|---|
| Move to Rust/WASM | partly: export and relic page still need Python and JS |
| No hand-set numbers | partly: see H table |
| Five slots, Off-Hand from Apprentice | done, small Power gap |
| Promotion drops and commissions | done |
| Object XP measured points | done |
| Merge the Python model into Rust | done (walk, fights, map route, mop-up, melt) |
| 1:1 conversion, default inventory | closed; open until shipping |

## Recommended order
1. Remove the flat melt lines (`walk:1168-1169`), bring `ASSUMPTIONS` up to date, then rerun `planner_run.md` and `milestone_plan.md`.
2. Calibrate the fight model and Power against the game. Every gate and purchase depends on it.
3. Before any release: clear the page's default bag and cart levels, and fix the "beam search" and "exact" wording.
4. Income still assumed: tap yields, Battle Essence, stamina per action, Fantasia Ascent, the +30 stamina and Destiny Fruit lines.
5. Missing power sources: gems, titles, Astral Pact, Off-Hand before Elite; appearance levels in the other engines.
6. Events: Starfrost Fete first (ends 8 Jan), then Grand Treasure Hunt and the rest, or record a decision to skip.
7. Notes clean-up: `CLAUDE.md` git and treasure lines, F080, todo and `decipher_status` lines, duplicate fact ids.
