# Grand Treasure Hunt (秘宝大作战) - what the tables say

Date 2026-12-20. Status tags: **T** table-verified, **I** inference, **U** unknown (server side or not in tables), **A** assumed.
Yardstick: 1 stamina = 4.8 Dawnium (A, `shop_value.md`). "Sticker D" = `TbItemInfo.Price` in Dawnium.

## 0. Name
There is no "Gran" in the tables. The event strings read "Grand Treasure Hunt" (T): "refreshes once weekly. Complete quests or purchase packs to earn Auroradrasil Energy", "Use Auroradrasil Energy to unseal treasures and exchange for various rewards". **I:** it is the 84-activity pay-event family `TbActivePayInfo` (every row has ItemId 17 = Auroradrasil Energy), a task-fed currency plus a 5-level shop. The "seals" are only flavour: **no gacha, no odds table** is attached (the 17-row `TbTreasureGachaInfo` is the Treasure Hall collection book, a different system).

## 1. How energy comes in (T)
Each of the 84 activities lists the same tasks: `TaskIdList = [11007..11013, 11141, 11142, 11300]`.

| Task | Energy | Repeat | Condition (T, partly decoded) |
|---|---|---|---|
| 11007, 11010, 11011, 11012, 11013 | 30 each | daily | 1 action; a 3-step task; all dungeons x10; 1 run; shop buys x4 (shops 1, 2) |
| 11008, 11009 | 45 each | daily | one Guild (legion) boss fight; 2 of something (exact action not decoded) |
| 11141 | 280 | once per activity | 25 purchases in shops 1 and 2 |
| 11142 | 280 | once per activity | stamina count 600 (spend vs gain not decoded) |
| 11300 | 0 | - | jump link |

- Daily total 240, so **1,680 a week** if every daily is done (T). Plus **560 once** per activity.
- The 10/15-energy daily set (11000-11006), weekly tasks (11100-11122) and season tasks (11200-11202, 3,600 once per season) exist in `TbTaskInfo` but are **not** in any activity's list (T), so I do not count them. Which one the live event uses beyond this list is U.
- Paid packs (`TbActivePayGiftInfo`, 602 rows, 10 to 2,800 energy each) and the comeback shop (1,250 to 2,000) also give energy. Money side is not valued here.
- Unused energy carries to the next season (string, T).

## 2. Cost per attempt and odds
There is no attempt: it is a fixed-price shop (`TbShopInfo` Type ActivePay, ids 201-205 and the 85 sibling groups). Every good has stock -1 (unlimited) and refresh None (T). **No odds exist.** Shop level rises with energy spent (`TbShopLevelGroupInfo`, currency {"17":1}): levels unlock at cumulative 0 / 240 / 640 / 1,240 / 2,040 (T). Whether the level resets each activity or keeps across them is U (each activity has its own group, so I assume it resets: A).

Level goods (energy price, T), sticker D from `TbItemInfo.Price`:

| Level | Price | Fixed goods (same in all 84) |
|---|---|---|
| 1 | 240 | Raw Ore, Chrono Sand, Basic Treats (amounts scale, section 3) |
| 2 | 400 | Refined Ore x900; Random Rare Gift x30; Iron Hammer x45 (the tool changes: Gold Pickaxe, Sand Shovel, Worn Knuckles in other groups) |
| 3 | 600 | Destiny Fruit x25; Random Epic Gift x10; Epic Auroral Badge x100 |
| 4 | 800 | Stellatie x25; Legendary Auroral Badge x55; Bond Trinket x15 |
| 5 | 1,200 | one rotating chest (below); Covenite x40; Mythic Auroral Badge x40 |

## 3. What rotates (T)
1. **Level 1 amounts grow with the activity number:** activity 1 pays Raw Ore 12,000 / Chrono Sand 10,000 / Basic Treats 1,200; activities 17-33 pay 48,000 / 40,000 / 4,800; 34-50 pay 102,000-108,000; 51-67 pay 180,000-190,000; 68-84 pay 285,000 / 240,000 / 28,500 (for the same 240 energy). All are about 500 Rolla of sticker value per energy at activity 1 (12,000 x 10 R / 240), rising to about 12,000 R per energy at activity 68+.
2. **The level-5 chest rotates:** Mythic Relic Selection Chest (Cinder, Aqua, Loong I and II, Aethyris I-III, Harpadia I-III, Ignis I-III), Special Relic Selection Chest I-IV, Class III-VII Skill Shard Selection Chest (x180 shards), Lucky Statue, Primal Gem. Cycle: roughly Special I, Special II, skill-shard chest, mythic chest, repeating; early activities (1-16) use Lucky Statue / Primal Gem / skill-shard chests.
3. **U:** which activity number is live for a Global player at level 44-45, and whether activity numbers advance weekly. Nothing in the tables dates them.

## 4. Value of each reward (energy -> sticker D, then stamina at 4.8 D/S)
Sticker D per energy = amount x sticker / price.

| Good (tier) | D per energy | Note |
|---|---|---|
| Covenite x40 (L5, 1,200) | 3.33 | Premium prayer ticket (`goddess_prayer.md`: 1 each); arena gives 3 a week for 500 tokens each |
| Mythic Auroral Badge x40 (L5) | 3.33 | badges only feed relic chests (`shop_value.md`) |
| Stellatie x25 (L4, 800) | 3.13 | the shard source for skill ranks; rank-9 target needs about 1,550 S (F163) |
| Legendary Auroral Badge x55 (L4) | 3.09 | |
| Bond Trinket x15 (L4) | 3.00 | |
| Epic Auroral Badge x100 / Epic Gift x10 / Destiny Fruit x25 (L3) | 2.5 each | Destiny Fruit has no sink in any table (`shop_value.md`): value 0 to you |
| Refined Ore x900 / Rare Gift x30 / Iron Hammer x45 (L2) | 2.25 | tool value is open (swings per hit are server-side) |
| Skill Shard Selection Chest (x180 shards at 15 D) | 2.25 | shards only count if you rank that class's skills |
| Lucky Statue / Primal Gem x1 (2,400 D sticker) | 2.0 | use unknown |
| Raw Ore, Chrono Sand, Basic Treats (L1, 240) | activity 1: 500 R per energy (about 2.4 D at 207.5 R/D, Bronze1); activity 68+: 12,000 R per energy | see below |
| Relic Selection Chests (Mythic, Special I-IV) | not valued: items 6851+, `TbItemInfo.Price` empty | `forum_crosscheck.md` lists what they give (e.g. Maneki Neko, Infinity Hourglass) |

The energy itself is stickered at 2 D, so every tier from L2 up returns 2.25 to 3.3 D of sticker per energy: **1.1 to 1.7x**. A week of dailies (1,680) is worth about 3,800 to 5,600 sticker D, i.e. about 800 to 1,150 stamina at 4.8 D/S **only if you value sticker D at par** (A). By the shop_value rule that bought Stellatie at 50 D is 2x par, and Stellatie at 100 D is par, this event is a par-or-better Stellatie/Covenite source, not a bargain.

**What the player needs** (`stamina_budget.md`, `shop_value.md`, `goddess_prayer.md`): equipment 41-70 needs 530,850 ore and 1,061,700 Rolla (A, planning figure); Rare Chrono Sand and Covenite/Stellatie for prayers; relic chests.
- At activity 68+ one L1 buy (240 energy) pays 285,000 Raw Ore, which is **54% of the whole 41-70 ore need** (T arithmetic on A need); at activity 1 it is 2.3%. So the ore tier is the standout *only* if the live activity is a high number. Check the amount on the L1 slot in game before spending.
- Skill-shard chest (x180) only if it is the class you are ranking.
- Relic chests are the one line with real upside for a Mage; value unpriced (U).

## 5. Spend order (if all goods are available)
1. Day one: take every daily; do the once-only 25-purchase and 600-stamina tasks (560 energy) when they come free with normal play.
2. First 2,040 energy unlocks level 5 (1.2 weeks). Spend on L1 only as far as needed (240), then L2/L3 only if you want the tool or ore; **skip L3 Destiny Fruit and Epic gifts**.
3. From level 4: Stellatie, then level 5: Covenite and the rotating chest if it is a relic or the class shard chest you use. Mythic Auroral Badge only if a relic chest waits on badges.
4. Do not spend on Basic Treats or Chrono Sand unless a skill or relic level is waiting on sand (`shop_value.md`).

## 6. Not in tables (U)
Which activity is live; pay-pack prices; whether shop level persists; the effect text of the 600-stamina task (count of spent vs gained); exact conditions for tasks 11008/11009; any seasonal calendar; whether packs are available on Global.

Data: `TbActivePayInfo`, `TbTaskInfo` (11000-11300), `TbShopLevelGroupInfo`, `TbShopInfo` 201-1551, `TbShopGoodsInfo` Currency 17 (1,322 rows), `TbItemInfo.Price`.

## 7. Decision function (added 2026-12-20): spend or skip, which goods
Code: `scripts\gran_hunt.py` (`decide(activity, energy, profile, horizon=4, margin=0.05)`, run `python scripts\gran_hunt.py decide 68 2040`). Table of all 84 activities: `data\gran_hunt_activities.csv` (rebuild: `python scripts\gran_hunt.py table`). Port to the engine later; the logic is 60 lines.

**Rule.** Energy has no use except this shop and carries over (T string), so the alternative use of energy is a later activity. For the energy in stock E:
1. For each target level k (1-5) with E >= unlock threshold, simulate buying one good at a time: until level k is unlocked buy only the best lower-level good (the climb), afterwards the best unlocked good by marginal stamina value per energy. Each buy reduces the remaining need of that item, so a capped need stops the value (e.g. 50,000 ore lacking is worth 50,000, not 285,000). Best k = value now.
2. Do the same for the next `horizon` activities with the same E. Value if wait = the best of those (A: one activity per week; the tables hold no dates).
3. **spend** if value now > 0 and value now x (1 + margin) >= value if wait, else **skip** (keep the energy). The output lists goods, buys, level reached, and the per-level S-per-energy for each activity.

**Inputs (everything the function needs; nothing else is assumed)**
| Input | Used for | Default (tag) |
|---|---|---|
| `remaining_need[item]` units still lacking (Raw Ore 41300, Chrono Sand 41400, Refined Ore 41301, Stellatie 110, Covenite 118, badges 302-304, tools 100-103, gift ids 53000/53001, skill shard chests) | caps value per item, units beyond count at `salvage_S` | unlimited (the page must supply it) |
| `unit_value_S[item]` stamina value of one unit | override the default | Raw Ore 1/402 S, Chrono Sand 1/335 S (M, `shop_value.md`); gifts 200 R each at the rank rate (T); Basic Treats and Destiny Fruit 0 (T no sink); everything else sticker Dawnium / 4.8 (A) |
| `salvage_S[item]` | value of units beyond need | 0 |
| `chest_value_S[item]` | Mythic Relic Selection Chests (6851-6857, 6903-6911), Special Relic I-IV (6870-6873), Lucky Statue, Primal Gem | **none: counted 0 and listed under `unpriced`**; relic value has no table price |
| `swings_per_hit` | prices Iron Hammer / Gold Pickaxe / Sand Shovel / Worn Knuckles by the swing rule (270 R per swing, T) | None: sticker price |
| `rolla_per_stamina` | converts Rolla values (rank dependent) | 804 (Bronze1, T/E008) |
| `stellatie_alt_D` | cheapest repeatable Dawnium price of Stellatie, Covenite, Bond Trinket and skill shards (par 100; half price 50 in the Vault) | 100 (par) |
| `horizon`, `margin` | how many later activities to compare, how much better a later one must be | 4, 5% (A) |
| activity number | which row of `TbActivePayInfo` | live number is U; the page reads it from the player |

The energy-income side (1,680 a week of dailies) is not needed by the function; the page can show it.

**Table of all 84 activities (T amounts; verdicts use default profile, 2,040 energy, par values, everything lacking)**
| Activities | Raw Ore / Chrono Sand / Basic Treats per 240 energy | L2 tool | L5 chest | Default verdict |
|---|---|---|---|---|
| 1-6 | 12,000-18,500 / 10,000-15,400 / 1,200-1,850 | rotates | Mythic Relic (Cinder, Aqua), Lucky Statue, Primal Gem, Class III-IV shard chest | spend, 0.5 S/energy (stellatie tier is the best use) |
| 7-16 | 24,000-28,800 / 20,000-24,000 | rotates | Class IV, Primal, Loong I-II Mythic Relic, Lucky Statue | spend |
| 17-29 | 48,000 / 40,000 / 4,800 | rotates | Mythic Relic (Aethyris I-II), Special Relic I-II, Class V shard chest | spend early, skip when step-up is near |
| 30-34 | 48,000 / 40,000 (34: 102,000 / 85,000) | rotates | Special Relic I-II, Aethyris Mythic, Class V | skip: activity 35 pays 2.2x |
| 35-50 | 108,000 / 90,000 | rotates | Special Relic III-IV, Harpadia Mythic I-III, Class VI | spend; Raw Ore beats the Stellatie tier |
| 51 | 180,000 / 150,000 | | Special Relic III | skip: 52 is 5% better and 52+ pay Chrono Sand best |
| 52-67 | 190,000 / 160,000 / 19,000 | rotates | Special Relic III-IV, Class VII, Ignis Mythic I-III | Chrono Sand at 1.9-2.0 S/energy |
| 68-84 | 285,000 / 240,000 / 28,500 | rotates | same set | **best tier**, 2.8-3.0 S/energy on Chrono Sand while it lacks |

With a capped need the verdict changes: if the player lacks 50,000 ore and no sand, activities 30 and 68 are both worth about 0.56 S/energy (Stellatie, Epic Badge and Refined Ore fill the rest) and the function spends in both. So the **ore/sand tier decides the week only while the player lacks that much**; once ore and sand are covered the weekly value falls back to 0.5-0.7 S/energy, which is below par and should not drive any plan.
Correction to section 4: values are stamina at 4.8 D per S; the earlier "about par" comment still holds for tiers 2-5.

## 8. Relics through the Hunt: when, how many (added 2026-12-20)
Code: `scripts\gran_hunt_relics.py`; data `data\gran_hunt_relic_schedule.csv` (per relic: first activity, number of offers, which chests) and `data\gran_hunt_chests_by_activity.csv` (per activity: chest, 1,200 energy, relic options). Query one relic: `python scripts\gran_hunt_relics.py when 61012`. `gran_hunt.decide()` reports exclusive goods; the profile prices relics.
- **246 Gold relics** can be chosen from Level-5 Mythic and Special Relic Selection Chests in 63 of the 84 activities (T). One chest = one relic of choice for 1,200 energy.
- **Rarity of offers:** 180 of the 246 relics appear in **exactly one** activity of the 84, 20 appear twice, 20 three times, 20 six times; Special-chest relics (Maneki Neko, Golden Divine Tree, Infinity Hourglass, Philosopher's Stone, Lucky Statue, Primal Gem, ...) appear 12-22 times (T). If the season cycle repeats after activity 84 is U; so "this relic is offered only at activity N" is the planning fact for the relics that appear once.
- **Copies:** a duplicate Gold relic converts to **60 shards** of that relic (`TbItemInfo` AgioItemId/AgioAmount, T). Star steps cost (T `TbTreasureUpgradeInfo`, Gold) 60, 120, 240, 420, 660, 960 pieces = **2,460 pieces to the sixth star = 41 copies**, plus a seventh step of 960 pieces (1,320 as special pieces) and 120 of item 733. At 1,200 energy per copy that is 49,200 energy = **29 weeks of full dailies (1,680 a week) for one relic**. So the Hunt alone cannot finish relics; its value is the first copy (unlock) and a few copies.
- Special chests (Special Relic I-VII) hold 2-3 specific relics (e.g. Special I: Lucky Statue or Golden Divine Tree), so "which relic when" follows the table in the CSV.
- Remaining unknown: where the other relic shards come from (ledger shows no table source for most shards), and whether the player already owns the relic (a duplicate pays 60 pieces, not a new relic).
For the progression engine: input = list of wanted relic ids and copies needed; output = the activity numbers that offer each (CSV) and the energy to buy the copies; the energy value of that goes into `profile.chest_value_S`.

## 9. Are the 84 activities linked to server time? (added 2026-12-20)
Yes, only partly (T, `TbActivityInfo` rows of type ActivePay and ActivePayShop):
- **33 scheduled activities (1-33)**: activity n opens on **server day 7 x n** at 08:00 and lasts **167 hours** (one week); 1 = day 7, 2 = day 14, ..., 33 = day 231. Rows 19-33 also carry a different "AdvanceTest" day (147-245), a test/other-release variant.
- **Activities 34-84 have shop and task data in `TbActivePayInfo` but no start row in `TbActivityInfo`**: not yet scheduled in this data (A: content added ahead of release; unknown when or whether they run). The big ore tiers (35+, 52+, 68+) all live there; **within the scheduled 1-33 the cheapest-slot amounts are 12,000 to 48,000 Raw Ore (activities 17-33 = 48,000)**.
- Relics offered within scheduled 1-33: 124 of the 246 (100 appear once, 20 three times, 4 four times and 2 eight times); first offers fall on server days 7-175 (`data\gran_hunt_relic_schedule.csv`, columns first_server_day, n_scheduled).
- The Global server's age is not in the tables; the engine needs `server_day` as an input and maps it with `activity_for_server_day(day)`. Server day 0 = launch; a day-N player is in activity floor(N/7) if 7 <= N < 238, else none scheduled.
- Code: `gran_hunt.schedule()`, `gran_hunt.activity_for_server_day()`; `decide(..., known_only=True)` now compares only with scheduled coming activities (a better unscheduled tier is not counted as a reason to wait). The table `data\gran_hunt_activities.csv` has `server_day_start` and `scheduled`.
- Whether a cycle repeats after activity 33 is U.

## 10. Valuation principles (user decisions, 2026-12-20)
1. **No invented numbers.** A relic chest is worth the best option in its pick list (all chests are pick-one, GH008). The value of one relic copy comes from the relic tier list (`notes\relic_tiers.html` data, engine side) and the player's collection: copy 1 = unlocking it, later copies = star steps (Gold: 60/120/240/420/660/960 pieces), 0 when maxed or useless for the class. `scripts\gran_hunt.chest_values_from_relics({relic_id: value_S})` turns that into `Profile.chest_value_S`; unlisted chests stay "review". Starting from an empty collection is a valid input (every relic is a first copy).
2. **Material values move with need.** Ore, sand, treats etc. are valued by remaining need (`Profile.remaining_need`), so the same good is worth less as the need is met and more when a gear/relic plan needs it. The engine feeds the need; the hunt table gives amounts per activity (`data\gran_hunt_weekly.csv`).
3. **Server start date is an engine input.** Live activity = floor(server age in days / 7) for activities 1-33 (`activity_for_server_day`). Activities 34-84 have no schedule in the tables.
4. **Gift boxes are an allocation question, not a sell default.** The Trading Post sells appearance boxes (weapon appearance chests, Purple, dropped about 1-5% by monster/task rules) for about 270 Dawnium net, but a box can also be opened for its own progression. The engine compares the sell value with the own-use value in the long-term plan. Earlier "sell" wording in `auction_hall.md` is the sell option only.
