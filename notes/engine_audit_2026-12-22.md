# Engine and data chain audit, 2026-12-22

Read-only. Nothing built, nothing edited except this note and `facts.md` (AU001-AU002). Several sessions were editing: `sim_port\rust\src\planner.rs` changed at 22:05 today, so planner findings are as of then. Nothing here is checked in game.

Checks run: engine JS `compare` 558/558, `compare_build` 6/6, `compare_search` 550/550, `compare_import` 140/140, `sim_port\rules\test_parity.mjs` 540/540. `compare_valuer` stopped on a missing path argument (not run properly). Rust parity not run (needs a build). Resource and collectible coverage was checked by name search in code plus `item_flows`, so "not modelled" means "no reference found".

Severity: **H** = changes advice or is unsafe to publish, **M** = whole system missing or numbers disagree, **L** = tidy-up.

## 0. Top findings

The one thing to know: the progression planner (`planner.rs`, page `#/planner`) is mostly hand-set numbers, although its header says "exact tables" and "no hardcoded strategy rules". Only level EXP, gear and skill-slot costs, Bed curve and Cart costs come from `planner_tables.json`.

| # | Gap | Where | Sev | Who |
|---|---|---|---|---|
| 1 | Gear "+" cap uses the level cap. Tables give a plateau per tier (GS003, LM003): Elite I is 70, planner stops at 50; Expert I is 100, planner 80 | `planner.rs:529`, `:814` | H | planner owner |
| 2 | Gear upgrade charges 4 pieces; there are 5 slots (GS004, LM014) | `planner.rs:535` | H | planner owner |
| 3 | Pet level cap is a flat 120. Real cap follows rank (PT037: Elite I 50) | `planner.rs:567`, `:629` | H | planner owner |
| 4 | Level XP comes only from the Bed. No XP from kills, interactables or tasks (X001: 35 per interactable at level 44) | `planner.rs:418-431` | H | planner owner; EXP per object still needs measurement or decode |
| 5 | Power formula, income multipliers, daily incomes, stamina yields and boss Power gates are hand-set, partly fitted to one player. The separate rating model and fight engine are not called | `planner.rs:191-267`, `:348-607` | H | planner owner |
| 6 | One player's inventory is the page default ("Megane Lv. 69", cart levels too), and the same numbers are a start state in Rust. Would ship with a public site | `site\src\pages\planner.ts` (`DEFAULT_BAG`, `DEFAULT_LVS`), `planner.rs:144` | H | hub session |
| 7 | Promotion needs only Rolla (12,000 x rank) and a skill-shard gate. The table also asks for monster drops and flowers (F093: Elite I = 20,000 Rolla, 5 Mantis Scythe, 40 Bellflower) | `planner.rs:510-523` | M | planner owner |
| 8 | Cosmetic appearance levels add 1% to a stat per level (S031). No engine or planner counts them | `rating.py`, `engine\build.js`, `game.rs` | M | engine owner |
| 9 | Commissions (affinity, kingdom coins, 4 a day, CM001-CM006) are not in the planner; companion affinity comes only from gifts and two events | `planner.rs` | M | planner owner |
| 10 | Refined Ore: tables give about 38,000 one-off (GSUP004); `planner.rs` has a flat daily trickle plus Vault buys, `planner_run.md` (12-20) still says gear stalls at +29, and `planner.py` changed since (12-22) | planner files | M | planner owner; rerun `planner_run.md` |
| 11 | Two planners (`scripts\planner.py`, `planner.rs`) with different rules and incomes; neither matches `progression_engine_plan.md` (output contract) yet | repo | M | user decision, then one session |
| 12 | Market guide states "direct 1:1 convert" for Luminium to Dawnium. That is unverified (`auction_hall.md` marks it U) and is now on a hub page | `export_market_guide_table.py:122`, `site\public\data\market_guide.json` | M | hub session |

## 1. Resources

"Planner" = `planner.rs` state; "site" = planner page wallet (a typed number, not a model).

| Resource | Table sources / sinks (rows) | Planner | Site | Gap | Sev |
|---|---|---|---|---|---|
| Rolla, Dawnium, Stamina, Stellatie | all have both | yes, incomes hand-set | yes | incomes not derived from tables | H (see 0.5) |
| Raw Ore, Refined Ore | 4,418 and 3,652 / shown as 0 (AU001) | yes | yes | ledger misses the gear cost sink | L |
| Chrono Sand | 1,082 / 4 | yes, only as a small Power bonus, never spent | yes | relic upgrade sink not modelled | M |
| Rare / Epic Chrono Sand | 1,079 / 22; 7 / 102 | no | no | sinks, no modelled source (merge 5 to 1) | M |
| Battle Essence | not an item in `items` (caskets only) | yes, skill slots | yes | kill yield unexplained (502 table vs 3,190 measured) | M |
| Guild Token | 69 / 116 | yes | yes | fine | - |
| Covenite, Lucky Ticket | 1,775 / 2; 401 / 29 | only as "shard equivalent" | Covenite named | class-targeted value is a guess | M |
| Luminium | 2,282 / 0 | no | wallet, market guide | source, no spend row (FW002, AH004) | M |
| Temporal Crystal | 124 / 0 (speed-up use not counted) | no | wallet | source, sink not modelled | L |
| Mop-up tools (100-103) | about 1,300 / 1 each | no (`planner.py` has them) | wallet | main stamina spend; Rust planner invents a tap yield instead | H |
| Affection Token, Skill Shard Voucher | 165 / 2; 180 / 376 | no | Affection wallet | voucher has many sinks, no modelled source | M |
| Arena Token | 63 / 28 | no (arena weekly is a flat Stellatie gain) | wallet | arena shop not modelled | M |
| Island kingdom coins (Abundance Leaf, Alloy Gear, Shimmer Scale, Blade Coin, Aethyrine Crest, Frostflame Coin, Fatum Sigil, others) | hundreds to 1,500 / 16-47 | no | two wallet fields | region shops solved in notes and `shop_value`, absent from planner | M |
| Rare / Epic / other Auroral Badges, Destiny Fruits | - | yes | partly | pool odds hard-coded in code | L |
| Wheel Ticket, event tickets and currencies | 329 / 22 and more | no | two wallet fields | expire with the event (LM011) | L |
| Relic shards, gems, companion gifts, pet food, cooking ingredients | - | no (dishes and treats as flat values) | ingredient list only | pet food spend is one Rolla-to-EXP rule | M |
| Wood, Stone | - | Cart optimizer only | yes | two optimizers, not joined | L |

## 2. Collectibles

"Treasure" (item type, 61xxx) and "relic" are the same thing: 1,399 rows in `TbTreasureInfo`.

| Collectible | Table | Engine input | Hub page | Status / reason | Sev |
|---|---|---|---|---|---|
| Relics | yes | fight engines yes; planner counts them, ignores 20 slots and stars by relic | yes | relic page still on the old JS fight model | M |
| Techniques, skills | yes | yes | yes (skills, build) | real ranks still placeholders in tier lists; summons incomplete | M |
| Charms | yes | yes | inside skills/build | Unstable Aura value unchecked | L |
| Pets (Fantomons) | yes | yes | yes | planner cap wrong (0.3) | H |
| Companions | yes | stats yes | account only partly; no page | adventures (`TbNpcAdventureInfo`) and talent tree unread; no board in the hub design hand-over | M |
| Gear, "+", resonance | yes | `gear.rs`, `rating.py`; planner one number | designed, no page code | waits for per-page approval | M |
| Set bonuses | yes (decoded) | planner flat +8%; `region_gear.py` assumes two 2-piece sets | no | not joined to fight engine input | M |
| Gems | yes (8 lines x 15, GSUP005) | no | no | no reason recorded (`rating.py` lists it as not modelled) | M |
| Cosmetics, outfits | `TbAppearancePropInfo`, `TbFashionExpGroupInfo` | no | outfit section is a later to-do | stats forgotten (0.8) | M |
| Titles, badges | `TbHonorBadgeInfo` (44), title items (35) | no | no | no reason recorded; whether they give stats is unchecked | L |
| Dishes | yes | planner flat 0.8% per use; `cook_values.py` | recipe tab | values partly one-weapon upper bound | M |
| Home items (furniture, skins, theme) | yes | Bed and Cart levels only | designed (home scene), no page | cosmetic apart from Bed/Cart; not recorded anywhere | L |
| Astral Pact | `data\astral_pact_levels.csv`; adds to Bed rate (`xp_and_bed.md`) | no | no | no reason recorded | L |

## 3. Events

`TbActivityInfo` has 615 rows in about 50 activity types.

| System | State | Note | Sev |
|---|---|---|---|
| Bingo, Scratch Card, Puzzle | **modelled** in planner (days 14/21/28 every 21, matches tables) | reward values are estimates | L |
| Seven-day tasks, Growth Fund, Battle Pass free track, monthly | **partly** (flat lumps) | LM009 values not used | M |
| Arena | **combat rules modelled** (JS, Rust); rewards flat; shop missing | | M |
| Fantasia Ascent | **combat scale only** (`battle.rs`), floors decoded (`data\fantasia_floors.csv`); no rewards or stamina task in planner | | M |
| Weekly Legion (guild) shop | **modelled**; legion fights, buildings, plunder not | | L |
| Daily Dungeon | **partly** (one paid extra run; base runs inside a flat number) | | M |
| Grand Treasure Hunt | **script only** (`gran_hunt.py`), not in either app | | M |
| Auction Hall, Trading Post | **notes + hub market table**; no income model | | M |
| Commissions | **notes only** | | M |
| Battle Royale | **notes only** (`arena_tables.md`, `TbBattleRoyale*` tables) | | L |
| Season ranking, season badge, sign-in (astrological season) | **missing** | progression plan output expects a season score | M |
| Secret Area, Joint Strike, Difficulty Challenge, Funny Boss (LM008) | **missing** | | M |
| Starfrost Fete (running now, EV209) | **notes only**, one wallet field | ends 8 Jan | M |
| Festival shops, ActivePay, pay gifts, gachas, linkages, minigames | **missing** | mostly pay or cosmetic; no written decision to skip | L |

## 4. Progression

Gap type: T = table gap (not readable or server-side), E = engine gap (data exists), M = needs in-game measurement.

| Item | State | Gap | Type | Sev |
|---|---|---|---|---|
| Player level cap by rank | planner matches (+10 per rank) | none | - | - |
| Level blessing and bless caps (LM001-LM005) | decoded | planner ignores bless; bless EXP conversion is server-side | E, T | M |
| Gear, pet, relic, gem, skill caps | decoded (`system_level_caps.csv`) | planner does not load the file | E | H |
| Rank open days | planner 4 / 12 / 47 matches `TbRankKeepTimeInfo` OpenTest | ranks after Champion III open without a gate | E | L |
| Unlock gates | 329 of 431 "unknown" (story flags) | planner uses no gates except day and Power | T, E | M |
| Upgrade costs: skill, gear | planner uses tables | - | - | - |
| Upgrade costs: pet, relic, bless, gem | decoded (`upgrade_costs.csv`) | planner uses a hand-copied pet curve and no relic cost | E | M |
| Level income (kills, objects, tasks) | EXP per object partly decoded | not in planner | E, M | H |
| Stamina per action | 5 on 4 entities only | map action costs | T, M | M |
| Mop-up and ore tap yields, Grand Mine payout | unexplained (`CLAUDE.md`) | | M | M |
| Refined Ore per day, map-drop item level, gear bless scale | open (GS007, todo I) | | M, T | M |
| Goddess and Lost Statue counts | Verdantglade, Cinder Ridge table-verified (PL005) | Aqualis and Loong Haven counts in planner are assumed | E | L |
| Milestones | `data\milestones.csv` | planner uses only day 7 and 14 lumps | E | M |
| Season score | cumulative thresholds decoded (LM002) | not computed | E, T | L |
| Fight results vs real game | never checked | monster element passives, summons, status logic | M, E | M |
| Treasure and shard sources | 9 relics, most shards have no table source | | T | L |

## 5. Consistency and stale claims

| Claim | Where | Now | Sev |
|---|---|---|---|
| "Not a git repo" | `CLAUDE.md` | It is one (branch `main`, commits, many uncommitted and untracked files; `planner.rs` is untracked) | M |
| Fantasia Ascent "not started", "no dedicated table" | `decipher_status.md` rows 16 and section 1; `todo` G | Decoded (`fantasia_ascent.md`), rank scale in `battle.rs` | L |
| Rust build broken | `todo` D | Fixed (G, `handoff_0121_review.md`) | L |
| "db build must call `add_decoded_to_db.py`", decoded tables dropped on rebuild | `todo` H and I | Done (DB001) | L |
| Sessions "waiting" (relic-values and others) | `coordinator_handoff` A | Superseded by `todo` I | L |
| Equipment cap 70 and costs "assumed" | `facts.md` F080 | Table-verified later (GS003, GS004, LM013) | L |
| Gear stalls at +29 | `planner_run.md`, PL003 | GSUP004 finds large one-off supply; not rerun | M |
| Fight model on relic page | `decipher_status` | Still no switch to the Rust build noted anywhere | M |
| Fact ids used twice: AP001, B041, B042, F020, F073, F099, F108, F127, RS001 | `facts.md` | Could be table row plus bullet; not inspected | L |
| About 40 fact lines without a status tag | `decipher_status` count | not re-counted | L |
| Hub data files dated 12-19 (search, relics, profile); engine `search.json` 12-17 | `site\public\data`, `engine\data` | older than the 12-21 db; whether content differs is unchecked | L |

## Recommended follow-up sessions

1. **Planner correctness** (highest): caps from `system_level_caps.csv`, five gear slots, pet cap, promotion items, and label every hand-set number as assumed; decide `planner.py` or `planner.rs` as the one planner. Start after whoever is editing `planner.rs` finishes.
2. **Hub safety pass** (small): remove the personal default wallet, mark the Luminium conversion as unverified.
3. **Income model**: stamina, mop-up tools, EXP per object, Fantasia Ascent, Daily Dungeon, commissions, kingdom coins, derived from tables into one file both planners read.
4. **Forgotten power sources**: appearance levels, titles, gems, set bonuses, Astral Pact into the stat builder.
5. **Notes clean-up**: `CLAUDE.md` git line, mark stale lines in `decipher_status` and `todo`, tag untagged facts.

## 6. User's answers (2026-12-22, later)

- Direction: move to Rust/WASM and retire Python and JavaScript (user: "probably").
- Planner goal: reach the level cap in every region, push as far as possible, prepare for the next region; follow region gates and the server schedule. No hand-set numbers.
- Gear: five slots, Off-Hand only from Apprentice (AU003). Refined Ore comes from buying or melting gear.
- Promotion drops belong in the planner. Commissions too, as an expected value since the daily orders vary.
- Row 0.12: the 1:1 Luminium conversion is correct (AU004); no change needed.
- Row 0.6: accepted while testing; fix before anything ships.
- XP correction to row 0.4: stamina monster kills give no EXP (user-measured, `xp_and_bed.md` section 3); object EXP is server-side, measured points 11 (level 17), 35 (level 44), 50 (level 66).
- `planner.rs` was last edited 12-22 22:05 by a Gemini (Antigravity) session the user was working in. `planner_run.md` is old.
- Neither planner is complete: `planner.py` walks the map route, simulates fights and gear, uses mop-up tools and melt; `planner.rs` has events, Legion, shops and pets. The Rust one needs the Python model merged in.
