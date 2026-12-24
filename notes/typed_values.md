# Typed-in values in the progression planner (2026-12-23)

Every value or pick written by hand instead of derived from the tables, by kind. Line numbers are as of 2026-12-23.

**Read:** `walk.rs`, `combat.rs`, `planner.rs`, `guide.rs`, `market.rs` (all in `sim_port\rust\src\planner*`), `scripts\export_planner_model.py`, and the constants it imports from `entrance_sim.py`, `planner.py`, `rating.py`.
**Only searched:** `model.rs`, `badges.rs`, `progression\relics.py`.
**Not covered:** the fight engine (`battle.rs`, `game.rs`, `region.rs`, `badges.rs` in full), `engine\data\rules.json` and its builder, and the scripts that make `data\entities\*.csv` and `data\kingdom_offers.csv`.

`walk` = walk.rs, `combat` = combat.rs, `planner` = planner.rs, `build` = export_planner_model.py.

## 1. Bugs and stale text found on the way
| What | State |
|---|---|
| Ore counted twice (table melt yield plus an old flat 20 Refined, 120 x rank Raw) | fixed 2026-12-23 |
| `ASSUMPTIONS` claimed a 1,000 Dawnium reserve | text removed; no Dawnium is held at all, see `rust_port_plan.md` stream B |
| `ASSUMPTIONS` misdescribed upgrade order and island goods | text fixed; the scoring itself is stream B |
| Items looked up by English name (Cart outputs, Wood, Stone) | open: a rename would silently give 0 |
| Stamina 1,200 on daily tasks | not a bug: regen stops at 300, holding cap 1,200 (`TbItemCountLimitInfo`); both are typed |

Line numbers below `walk` 1168 moved up by two or more after the fix.

## 2. Should be read from the tables
"Comment" = the code says it is a table value but still types it. "Look" = likely in a table, not checked.

| Value | Where | Status |
|---|---|---|
| Item IDs: Rolla, Dawnium, ores, sand, essence, stamina, tokens, badges | walk 11-32; combat 542, 591; planner.py 41-42 | follow table links |
| Cart names and opening levels | walk 34; planner 168 | comment (TbHangUpInfo) |
| Fantomon treats and EXP | walk 37 | comment (TbPetFoodInfo) |
| Stamina cap 300, regen 5; Bed holds 36 h | walk 40-42 | comment |
| 8 skill slots, 20 relic slots | walk 38, 688, 671 | look |
| Sand merge 5 to 1 | walk 699; combat | comment (TbItemMergeInfo) |
| Rank names; rank index for Off-Hand, class 2 | walk 43, 239, 322 | look |
| Sorcerer gate 18 / 20 | combat 40 | comment (the builder already exports `gate2`) |
| Level 10 for dailies and gear, 3 for Bed, 18 and area (11,6) for Vault, 30 stamina | walk 723, 975, 1162, 1503-1505 | look (TbFunctionLimitInfo) |
| Arena opens with map 12; maps from 11 have relics | walk 630, 1535 | comment / look |
| Gear tier curves, item-level caps, quality curves | combat 131-134, 538-540 | look |
| Relic stat lists | combat 529-537 | look |
| Fantomon team curves and `charms` count by rank | combat 140-147, 288 | curves: comment; counts: look |
| Skill-bonus levels 20 / 27 / 40 / +15 | combat 95-97 | look |
| Shop IDs 1, 2, 20, 30, 51; chest IDs 6201-6204; curve ID ranges; reward rules 2 and 1200; monster class 5011; seasoning IDs | build 178, 249, 387, 458, 709, 722, 786, 841, 1007-1020 | find by type or link |
| Currency numbers 1, 2, 5, 7 | build 180, 257, 714, 725, 792 | follow links |
| Coin and map lists | build 465, 811; planner.py 31 | derive (needed for new islands) |
| Treasure quality numbers, extra Gold quality | entrance_sim 47; build 1065 | comment (TbEquipRankInfo) |

## 3. Choices the engine should work out itself
This is where "nothing hard-coded" matters most: each one decides how you play.

| Choice typed in | Where |
|---|---|
| Fight skills: starter three plus one pulled skill, with hit counts and areas | build 440-444; entrance_sim 114-115; combat 291 |
| Class line: Mage then Sorcerer only (gear types, skill pool, badge costs) | build 208, 316, 698; walk 322, 779; combat 43, 52-54 |
| Four day-1 partners, affinity split evenly | entrance_sim 48; walk 252-261 |
| Starter and chest gear sets | entrance_sim 44-45 |
| Fantomon team make-up by rank | combat 140-147 |
| Class-level and affinity schedules | entrance_sim 41, 49; planner.py 187-188 |
| Gear set pair picked by Power at the tier cap; 4-piece only for a lost fight | combat 76-93, 663-673 |
| All 20 relic slots together; look 20 pulls ahead; own both extra relic regions | walk 631-634, 688 |
| Season skill levels always bought | walk 187, 1051 |
| Reserve only for the next promotion | walk 1022-1034 |
| Upgrade scoring rule; 1,000-currency block for judging a purchase | walk 1073, 26 |
| Farm order: rank materials late, then Rolla, Ore, Essence by days short | walk 1118-1134 |
| Bed collected when it fits under the cap | walk 988-993 |
| Which six kinds of Vault offer exist at all | build 263-264 |
| General shop: which items count as materials | walk 1460 |
| Purchases ranked by Power, not by fights won | planner 62-99 |

## 4. Not in the tables, or unverified
These cannot be derived. Each needs one file, a source, and a range.

| Value | Where |
|---|---|
| Tap yields 1,200 Rolla, 120 Raw Ore, 150 Essence per 5 stamina | walk 1135, 1123 |
| Promotion item drop chance 0.301 per kill, "on the right map" | walk 1119, 1122 |
| Object XP at levels 17, 44, 66 | build 1068 |
| Mop-up hit per tool (measured) | build 498-499 |
| Cart unit values in Rolla | walk 34-35; planner 169 |
| Dawnium-equivalent weights (ore 10, essence 8, refined 25) | planner.py 72 |
| Gear rolls per hour unit; dungeon grade S assumed; branches equal | build 387, 405, 365 |
| Discounts equally likely | build 248, 761 |
| Season length 42 days when the next has no date | build 559; walk 482, 589, 1248 |
| 4 Destiny Fruit and 4 commissions a day; merchant odds constant | walk 1531, 1214; planner 37 |
| Badges per pull 1.78; every 8th drop guarantee trigger | walk 39, 303 |
| Season level adds ordinary-level stats; skill score counts 8 slots | walk 215, 227 |
| Stamina starts at 150 | walk 182 |
| Bingo line chance, scratch-card pool reading | build 648, 683 |
| All events and tasks completed; buyers for every sale | walk 1195, 1213; 476, 583 |

## 5. Your settings, not game data
| Setting | Where |
|---|---|
| Play hours by day | walk 171-175 |
| 100 objects or fights an hour | walk 1507 |
| Win test: at least half of 6 seeded fights | walk 874, 888, 890 |
| Arena daily award at rank 100 | build 707 |
| Monthly pass | walk 144 |

## 6. Game mechanics, fine as code
Bed rate formula (walk 966-971), Power rating (combat 383-526), piece stats (combat 157-171), dish diminishing returns (walk 1581-1586), relic expectation (combat 571-623). They should still take their numbers from the tables: `50.0` Bed base (walk 971) and the lost-statue thirds (walk 276-281) are worth checking.

## 7. The builder's own inputs
`build` imports `planner.py`, `entrance_sim.py`, `battle_sim.py` and `rating.py`, and reads `data\entities\*.csv`, `data\kingdom_offers.csv`, `data\game_names.csv` and `engine\data\rules.json` (made by `engine_export.py`). Replacing the Python builder means replacing that chain, not one file.

`planner_ref.json`, the parity reference, also comes from Python. Retiring Python ends that check, so the tests for the new builder have to be in place first.
