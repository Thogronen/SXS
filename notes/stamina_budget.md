# Stamina: costs, income and the daily plan (measured values lead)

Scripts: `python scripts\stamina_model.py C:\Github\SXS\data [regen_boost_%] [slot_level_now]` (daily plan from measured payouts), `python scripts\xp_model.py C:\Github\SXS\data 41 [statues] [bed_per_hour]` (XP). The old table-count model is kept as `scripts\stamina_model_tablecounts_old.py`.
Labels: **M** = measured by the user, **V** = table or code read, **C** = my reading of code, **I** = inference, **U** = unknown / server side.

## Rule: client table counts are relative units
The server scales payouts (`AwardUsePlayerLevelAndSubRank` on 2,822 stages, RandomReward placeholder items 50000 etc.). The client count x rank multiplier is about 100x too small for taps, and the shape (ratio between resources) is only a hint. **Everything below uses measured values.** Everything in the "Archive" section further down that quotes table counts (12 Rolla per tap, 150 BE per kill, "taps are a poor Rolla source") is superseded.

## Measured values (user, player level 41, assumed Bronze1) (M)
| Action | Cost | Yield |
|---|---|---|
| Gold tap | 5 stamina | 4,050 Rolla (810 per stamina) |
| Iron tap | 5 stamina | 407 Raw Ore (81 per stamina; 4,070 Rolla at shop price 10) |
| Sand tap | 5 stamina | **not measured**; formula gives 335 Chrono Sand (V formula, see below) |
| Monster kill | 5 stamina | 3,190 Battle Essence (638 per stamina; 25,520 Rolla at shop price 8) plus 0.301 chance of the tier item (V chance) plus EXP (U) |
| Material Realm hit, Iron Hammer | 1 tool | 428 Raw Ore |
| Material Realm hit, Gold Pickaxe | 1 tool | 2,948 Rolla |
| Material Realm hit, Sand Shovel | 1 tool | 211 Chrono Sand |
| Material Realm hit, Worn Knuckles | 1 tool | 368 Battle Essence |
Tools: Vault 5 for 100 Dawnium (20 each), 2 of 4 kinds a day (V). Free per day from dailies: Iron Hammer 5 (7001), Gold Pickaxe 5 (7001), Worn Knuckles 5 (7003), Sand Shovel 10 (7005 + 7012) (V).
**The formula (V, now explained, see `mining_model.py`):** tap payout = rule count x average of the RandomReward range x `TbLevelNumber[6][sub-rank]`. Gold: 12 x 100 (item 50000 = 80-120 Rolla) x 3.35 = 4,020 (you measured 4,050, +0.2 sd). Iron: 12 x 10 (item 50029 = 8-12 ore) x 3.35 = 402 (you measured 407). Sand: 10 x 10 x 3.35 = 335. The earlier "server scales by about 100" was wrong: the 5xxxx items are placeholders that `TbRandomRewardInfo` turns into a range. Realm hits fit table counts x 3.35 exactly too (428 = 127.8 units, 2,948 = 880 = 11 swings x 80, 211 = 63 = 9 x 7, 368 = 110 = 11 x 10). Only the monster kill does not fit: table 150 x 3.35 = 502 Battle Essence versus your 3,190 (6.35x), unexplained (a chain/auto kill? an event? please tell me how you killed).
Per rank step everything rises by the multiplier: Bronze2 x4.15 (+24%), Bronze3 +48%, Silver1 +72%, Gold1 +199%. A tool is worth roughly 3 to 5 stamina of the matching tap, except Worn Knuckles (0.6 stamina of kills), but see events below.

## Stamina income per day
| Source | Per day | Label |
|---|---|---|
| Regen 5/h | 120 | V (10/h if a growth-acceleration double is live: check the tooltip, U) |
| Vault stamina, free for you | 30 | M |
| Dailies 7005 and 7012 (+20 each, once unlocked) | 40 | V |
| Bed free 2 h speed-up | about 10 | C, unconfirmed |
| Total | 190 (200) = 38 (40) five-stamina actions | |
Passive regen stops at 300 held (hold limit 1,200, overflow by mail): spend the amount above 300 first, never sit at 300. Weekly 8002 (400 stamina) falls out of normal spending (about 1,330 a week).

## Daily plan (output of stamina_model.py, default 190 stamina)
1. **Dailies all done** (about 170 Dawnium + 25 free tools + 40 stamina; the stamina and tools drive everything below). 7003 "consume 30 stamina" is covered by the kills.
2. **Realm hits: spend all 25 free tools** (and 7004 needs 5 hits; event tasks count hits too: battle-pass weekly 50, scratch-card 40, season tasks 50 each, so buying extra tools for an event is reasonable if a season needs more than the 175 free a week, but the table cannot say what future seasons ask): about 2,140 Raw Ore, 14,740 Rolla, 1,840 Battle Essence, 2,110 Chrono Sand. Hits cost no stamina. With Monthly Pass Dawnium spare, buy Iron Hammer then Gold Pickaxe (26 and 18 stamina-equivalents per 100 Dawnium, versus 20 for shop stamina, which you already get 30 of free). Do not buy Worn Knuckles (3 per 100).
3. **Kills, about 55 stamina a day (11 kills, about 35,000 Battle Essence)**: the first 30 (task 7003) plus about 25 per new player level, because skill slot levels are capped by player level and cost 1,285 to 1,825 BE each (all 8 slots, 41 to 50 = 114,120 BE = 36 kills = 179 stamina in total; 30 to 41 = 86,680 if your slots are at 30). BE is cheap; **EXP is the bottleneck**, not BE.
4. **Rank item for Bronze2**: aim the kills at Depleted Core (43027, map 12 stages 5103-5106, 0.301 per kill, 5 needed, about 17 kills = 83 stamina) so the promotion is ready when you reach level 50. Copper Rose (30) from free taps. Rolla 36,200 (= 9 gold taps).
5. **Everything left (about 135 stamina, 27 taps)**: mostly **iron taps** (about 80%) and some gold. Reason (V tables): equipment level cap is 70 at Bronze1, not the player level, and each piece-level costs Raw Ore plus twice as much Rolla (level 41: 2,180 Ore + 4,360 Rolla per piece). Five pieces 41 to 70 = 530,850 Ore + 1,061,700 Rolla = about 1,320 iron taps (6,600 stamina, five weeks of all your stamina) + 264 gold taps. Relics are capped at level 5 at Bronze1 (4,500 sand + 750 Rare Chrono Sand + 14,850 Rolla each), so sand is a minor need for now (sand taps 335 each).
6. If kills turn out to pay good EXP (unmeasured), shift taps to kills: that overrides step 5. This is the single most useful measurement.

## Stamina to overworld mining: the formula
Full output: `python scripts\mining_model.py C:\Github\SXS\data Bronze1 41 70`.
1. Spend 5 stamina on a tap, get n x avg x M (above). Per stamina at Bronze1: 804 Rolla, 80 Raw Ore, 67 Chrono Sand.
2. Every stamina also feeds Grand Mine events (`TbMapConsumingEventInfo` 101/102/103): probability 0.01, guaranteed within 75, and each event is tied to ONE tap type (gold taps only roll the gold mine, iron the iron mine, sand the sand mine) (V). Mean 53 stamina (if 1% is per stamina) to 70 stamina (if per tap), i.e. one mine per 11 to 14 taps of that type, never more than 15.
3. A Grand Mine lasts 600 s, is shared 1/2/3 times (weights 100:160:40, mean 1.8), and its big tap costs no stamina and pays about 2x a small tap (earlier raw-file reading, C). That is roughly +29% per stamina if you tap one type only (I). Mines you miss can be retrieved (text key, U details).
4. Slime and other events (100/204/205/226) roll on every kill and tap too; payouts are server-side (U).
So the planner rule: concentrate taps on the one ore you need (iron), do not alternate, and answer the Grand Mine prompt each time (it is worth about 3 to 4 taps).

## Stamina-spending tasks (V)
7003 daily consume 30 (50 Dawnium, 5 Worn Knuckles, 20 Contribution Point); 8002 weekly consume 400 (50 Dawnium, 30 Rare Auroral Badge); 30601 battle-pass weekly consume 500 (120 Seasonal Pilgrimage Point). Event tasks are event-only.

## Open questions for the user (please measure)
1. EXP bar before and after 10 monster kills (XP per kill), and after one gold tap and one realm hit.
2. EXP still needed for the next level (shown on the level bar) and your current level.
3. One sand tap (Chrono Sand).
4. Regen per hour in the stamina tooltip (5 or 10) and what the Bed screen shows as EXP per hour, plus the number of Goddess statues you have activated.
5. Current skill slot level (all 8 slots).

---
# Archive (earlier session, table counts; verified facts about costs, regen and tasks remain true, yields are superseded)


Scripts: `python scripts\stamina_model.py C:\Github\SXS\data [subrank] [regen_boost_%] [cap_boost_%]`. Shared loader: `scripts\sxs_common.py`.
Labels: **V** = read directly from a client table. **C** = my reading of client code (server may differ). **U** = unknown.

## Where the costs live (this closes the gap)
They are NOT in the raw entity files. `StageBehaviourComponent.GetCost` reads `TbEntityExtendParameterInfo.CostItems` (list indexed by the entity's current state) from the decoded table `data/json/TbEntityExtendParameterInfo.json`. No raw .bin re-extraction was needed for costs. (V, code path in `StageBehaviourComponent.cs`, `MapAutoInteractionUtils.cs`)

## Stamina cost per action (V)
Only four entity classes in all 621 rows cost stamina, 5 each:

| Entity | Type | What it is | Cost |
|---|---|---|---|
| 5011 | NormalMonster | the public-area monster (all ~157 monster stages are spawned as entity 5011) | 5 |
| 8011 | TapGold | gold ore, Rolla (item 1 per `TbItemEntityLocationInfo`) | 5 |
| 8021 | TapIron | iron ore, Raw Ore 41300 | 5 |
| 8026 | TapSand | sand ore, Chrono Sand 41400 | 5 |

Free (no stamina cost row): the rank flowers (TapRank 8031-8062), chests/Box, puzzles, gates, NPCs, daily dungeons, stele, mines (GoldMine/IronMine/SandMine big ore), boss entities. Their gates use other items (keys 319-329, Golden Beetle 325, etc.). So for the map, stamina buys exactly two things: public-monster kills and the three ore taps.
- Entities spawned through the Explore feature are stamina-free: `FilterCostByEntitySource` removes item 57 from the cost when the entity source is Explore or DemonInvade. (V, `FormulaHandler.cs:864`)
- The auto-interaction ("auto touch / kill") UI sums the per-target cost x remaining count, no extra fee. (V)

## What the actions yield
**Public monster kill** (per kill = 5 stamina), from `TbStageInfo.Awards` [82, 6] and `TbMonsterRewardInfo` (V):
- Rule 6: 150 Battle Essence (42200) x `TbLevelNumber[6][subrank]`. Norank x1, Blackiron1 x1.6, Bronze1 x3.35, Gold1 x10, Saint1 x19. That is 30 BE per stamina at Norank, 100 at Bronze1, 300 at Gold1. This is the same multiplier table you quoted for Material Realm, so promotions raise kill income directly.
- Rule 82 (map-group rows with CountList 0) gives nothing in the client reading. Server may add something. (U)
- Monster rule (911 for slime stages, 912 for chalk stone stages, etc.): Percent 0.35 (0.35 also for later maps), then one item picked by weight, count 1. For the tier-1 item that is 0.301 per kill, tier-2 0.049 (weights 8600:1400). (V table; the Percent = "chance per kill" reading is C.)
- `TbItemEntityLocationInfo` lists the same stages I derive independently from the reward rules (17 stages for 43003 both ways), which confirms the monster-to-item mapping.

**Ore taps** (5 stamina each). VERIFIED from the raw entity file `WorldTap.g.bin` (StageResultAwardComponent -> reward rule), script `scripts\tap_yields.py`:
- Gold ore 8011: rule 115 = 12 Rolla x `TbLevelNumber[6][subrank]`. Raw Ore 8021: rule 183 = 12 Raw Ore x the same multiplier. Sand ore 8026: rule 194 = 10 Chrono Sand x the same multiplier.
- Per stamina: Norank 2.4 Rolla, 2.4 Raw Ore, 2 Chrono Sand; Bronze1 (x3.35) 8.0 / 8.0 / 6.7; Gold1 (x10) 24 / 24 / 20.
- Context: the Cart base is 1,000 Rolla/h (about 24,000 a day, `systems_map.md`), so 120 stamina a day of gold taps adds 288 Rolla at Norank or 965 at Bronze1, about 1 to 4% of cart income. Taps are a poor Rolla source; use stamina on kills and the tasks instead. (Cart figure is from my earlier note, not re-verified.)
- Each tap also carries rule 82 (a map-token item with count 0, nothing granted in the client reading) and the flower taps carry rule 81 (EXP, count 0).

**Consuming events**: every stamina spent on 5011 or the three ores rolls random events (`TbMapConsumingEventInfo`, entity weights all 5). Per stamina: slime event 0.4% (class 100) and 0.8% (class 226), a guaranteed-after-300 event (class 204, 0.4%), a rarer one (class 205, 0.1%, pity 1200), and big-mine events 1% per stamina with pity 75 (classes 101-103, one each for gold/iron/sand, they point the player at a Grand Ore Mine, `PlayerActionId` 22163). Payouts of those events are not in the tables. (V for rates, U for payout.) A treasure (62308 Sage Jellyfish Helm) also triggers "for every 40 stamina consumed" in battle. (V)

## Stamina-spending tasks (V, TbTaskInfo)
| Task | Spend | Reward | Per stamina |
|---|---|---|---|
| 7003 daily "Consume 30 Stamina" | 30 | 50 Dawnium, 5 Worn Knuckles, 20 Contribution Point | 1.67 Dawnium |
| 8002 weekly "Consume 400 Stamina" | 400 | 50 Dawnium, 30 Rare Auroral Badge | 0.125 Dawnium |
| 30601 battle pass weekly "Consume 500 Stamina" | 500 | 120 Seasonal Pilgrimage Point | n/a |
| 11400 / 11700 (Bingo / Scratch card events, daily) | 60 | 1 Bingo Ticket / 1 Random Scratch Card | only while event runs |
| 11120, 11122 pay-activity weekly | 600 | Auroradrasil Energy 100 / 280 | pay events |
| activity 100-105 day tasks | 500 to 10,000 | 10 event tokens + Quest Scroll (+10 Fatum Sigil), one per step | event only |
The daily 7003 is by far the best stamina use per point: 30 stamina buys 50 Dawnium (the shop sells stamina at 4.8 Dawnium each, so the task pays back about 1.7 stamina per stamina spent in shop terms).

## Income
**Regen (V):** item 57 effect `IncreaseSpeed 5/h`, `MaxCount 300`, `CalcOverflow true`, speed multiplied by `(1 + HangUpTiliAddPercent)` (`PlayerAutoIncreateItemPropManager.cs`). 120/day, 60 h from empty to the passive cap.
**The 300 is not the whole cap (V):**
- Item text (English): "Passive recovery stops at 300 Stamina. You can hold up to 1,200 Stamina." `TbItemCountLimitInfo`: 57 MaxCount 1200, overflow goes by mail (`MoreSendMail`). So gifts and purchases can take you to 1,200 while regen stops at 300. Do not spend gift stamina first and leave regen idle; spend the amount above 300 first.
- `TiliMaxCountAddPercent` and `TiliSpeedAddPercent` are output-addition props (`TbOutputAdditionInfo`): +100% each (value 10000) from four sources: GrowthAcceleration (classes 1051/1052), PlanesMergeActivity (2051/2052), ActivityComeback (3051/3052), Test. With one active: 10 stamina/h and a 600 passive cap. They use the activity UI text "Limited-Time Double Rewards". `TbActivityGrowthAccelerationInfo`: RequiredRegisterDays 7, MaxOutputAdditionDays 21. I read that as a new-account window, which you may be inside (day 4). Activation rules are server side. **Needs your in-game confirmation: check the stamina regen number in the stamina tooltip; 10/h means the double is live.** (C)
- `CalcOverflow`: when AFK-reward settlement credits more hours than fit under the cap, the overflow hours are still added on top (`AutoIncreaseItemHangUpRewardHandler.cs`). So idle time away from the game is not wasted at 300; it can land you above 300 (up to 1,200 hold). (C)
**Boosts found in tables (V):** Treasure 61311 Vitality Elixir: +HangUpTiliAddPercent, base 0.10 with the star scale 4005 (my earlier note: x1.0 star 0 up to x4.0 at star 6), so +10% to +40% (C on the scaling). It is the only table source of HangUpTiliAddPercent. `HangUpTiliAdd` (flat) and `HangUpTiliMaxStore` exist as prop names but no table grants them.
**Flat grants (V):** daily tasks 7005 "Challenge Fantasia Ascent Once" (unlocks after stage ids 61 and 3010) and 7012 "Complete 1 Vista Dispatch" (unlocks at map group 11 region 1 node 1) give 20 stamina each, shop goods 20101: 30 stamina for 144 Dawnium, stock 1 per refresh (cycle type "Default", cadence not decoded). Bed (HangUp 101) is the regen itself: rule 11005, 5/h. The Bed's free daily speed-up (2 hours, `TbFastHangUpInfo`) lists hang-up 101 in `ExtraHangUpRewardList`, so I expect about +10 stamina a day from it. (C)
**Retrieval (V text):** unclaimed Bed stamina/EXP from missed days can be retrieved (`award_retrieve_24`).
**Pets (V):** `NaturalRecoverEnergy 50` and `MasterLoseHpRecoverEnergy 6` are used only by `PetSkillEnergyEntryNavigateHandler`, i.e. pet skill energy in battle. They do NOT add stamina.
**Gifts/events (V):** Bingo grid awards give 10 stamina each (30 squares), pay-gift packs 10 to 100 (`TbActivityPayGiftInfo`, `TbDailyPayGiftInfo`), scratch card prizes 20/12/6, Joint Strike waves. Event specific.

## Daily budget (Norank, no boosts, not in a double window)
| Item | Per day |
|---|---|
| Regen 5/h | 120 |
| Daily tasks 7005 + 7012 (once unlocked) | 40 |
| Bed free speed-up (inferred) | about 10 |
| Total without paying | 120 to 170 |
| With Vitality Elixir star 6 (+40%) | 168 regen (+48) |
| With Growth Acceleration live (x2 speed, cap 600) | 240 regen |

Order of use (highest value per stamina first):
1. The first 30 spent each day: task 7003 (50 Dawnium + items). Do it with kills; the stamina still counts for yield.
2. Kills on the stage that drops the tier item you need next (see `rank_promotion_sources.md`). Every kill is 30 BE per stamina at Norank, rising with rank, so kills never waste the spend.
3. Weekly 400 (task 8002) about 57 a day; battle pass weekly 500 about 71 a day. These sit on top of normal spending, no separate cost.
4. Ore taps only when you need Rolla, Raw Ore or Chrono Sand more than rank items. Yield per tap is not known yet.
Never sit at 300: regen stops there (600 while doubled). At 5/h that is 2.5 days unspent.

## Open gaps / needs in-game confirmation
1. The big-mine and slime random-event payouts (action ids 22163 etc.). The raw tables are on disk at `C:\Users\Thomas\ClaudeSecond\scratch-workspaces\8873d8ea-...\scratch-2026-12-15-05a798\tables` (APK at `...\apk_pull\split_UnityDataAssetPack.apk`), so this can be decoded next.
2. Whether the Growth Acceleration double is active for you (look at the regen rate).
3. Percent 0.35 as a per-kill drop chance and per-kill Battle Essence 150 x multiplier: test by killing 20 monsters and counting.
4. Whether quick-kill (`TbMapEntityStageAction.QuickKillAction` 22096) changes cost or yield.
5. Shop 20101 refresh cadence.

## Task names (what the ids are called in game)
Every task has an English title in the text pack (`task_<id>_title`, `task_<id>_desc`). `python scripts\task_names.py C:\Github\SXS\data` prints the named list of dailies, weeklies, battle-pass dailies/weeklies, with rewards and unlock conditions. TaskType in `TbTaskInfo`: Daily (11), Weekly (5), Main (759, the main quests), Branch (146, side quests), Delegate (2,884, the commissions), BattlePassDaily/Weekly/Season, SevenDayTask (the new-player 7-day event, 1,348 rows across activities), plus event types. No commission pays stamina directly (0 of 2,884 have it in the Reward dict; commission rewards via rule ids were not checked).
Dailies (all): 7000 Log in Today, 7001 Make 2 Purchases at the Vendor Booth, **7003 Consume 30 Stamina**, 7004 Explore Material Realms 5 Times, **7005 Challenge Fantasia Ascent Once (+20 stamina)**, 7007 Complete Daily Dungeon Once, 7008 Participate in Conquest Once, 7009 Complete 1 Arena Challenge, 7010 Claim Crucible of Hieromon Rewards Once, 7011 Clear Wave 3 in Split Mirage, **7012 Complete 1 Vista Dispatch (+20 stamina)**.
Weeklies: 8000 Sign in 3 Days, 8001 Make 15 Vendor Booth Purchases, **8002 Consume 400 Stamina**, 8004 Do 20 Destiny Explorations, 8005 Claim Daily Dungeon Rewards 6 Times.
Correction to `dawnium_income.md`: daily 7000 (Log in Today) also pays 2,000 Rolla and 1 Stellatie, which that note did not list.

## Monthly Pass and "where do I find that"
`TbPeriodicCardPayInfo` id 1 is the "Monthly Pass" (30 days): immediate 300 of item 15, periodic award 200 Dawnium, extra props +5% final EXP (`AddFinallyAwardExpPercent`) and +5% cart (`HangUpCartAllPercent`). **It contains no stamina effect**, so the stamina boosts discussed above do not come from it. The 7-day card (id 2, "7-Day Prayer") gives 680 of item 15 and 10 of item 110.
The user confirms the 200 Dawnium arrives daily (the table only says `PeriodicDuration 1`). Dawnium income is therefore about 170 (dailies) + 200 (pass) = ~370/day, before weeklies.
To see whether a stamina double is active, open the Bed/Home stamina tooltip and read the regen per hour: 5 = no boost, 10 = doubled. The Growth Acceleration event shows in the activity list with the text "Limited-Time Double Rewards" (`activity_growthacceleration_boost_activity_desc`); I cannot tell the exact menu location from the data.

## Follow-up 2: stamina buying, Vendor Booth, events, map 23, rule 510

### Does reward scale with rank? (V)
Yes for **rewards**, not for **cost or regen**. Tap and kill rewards use `SubRankCountId [6]` = `TbLevelNumber` id 6 (Norank x1, Blackiron1 x1.6, Bronze1 x3.35, Gold1 x10, ...). A tap still costs 5 stamina and regen is still 5/h. So pushing rank multiplies what every stamina buys.

### The 407 Raw Ore from one tap (NOT confirmed)
My table model gives 12 (small tap 8021) or 24 (big tap 8022, Grand Ore Mine) times the multiplier. 407/12 = 33.9 and 407/24 = 16.96. Neither is a value in the multiplier table (1, 1.6, 2.1, 2.65, 3.35, 4.15, 4.95, 5.75, 6.65, 7.7, 10, 10.8, ...), so **I cannot reproduce 407 and I will not claim it matches**. Possible causes I could not check from the client: an event bonus on stamina-cost entities (`TiliCostEntityAwardAddPercent`, +100%, only in the Spring-festival and Test addition rows, applied server-side), the Grand Ore Mine / big-mine bonus (`BigMineAwardAddPercent`), or another multiplier added by the server. Needed from the game: your rank, whether the ore was a small or big (Grand) mine, and whether an event banner was active.

### Slime and big-mine events (what the client knows)
- `TbMapConsumingEventInfo`: class 100 slime event 0.4% per stamina spent, class 226 0.8% per stamina, 204 0.4% (pity 300), 205 0.1% (pity 1200). Big mine classes 101-103 (gold, iron, sand): 1% per stamina, pity 75.
- The slime is "Stellar Slime" (monster 3292, stages 7600-7656 named Scattered / Swarming / Converged / Overflowing, weights 400:300:200:100). Those stages have **no Awards and no monster reward group in the client**, so the payout is server-side. Same for the event bonus props.
- The "Grand Ore Mine" is activity entity 27/28/29 (`TbMapActivityEntityInfo`): spawns the **big taps 8012 (gold), 8022 (iron), 8027 (sand)**, lasts 600 s, shareable (share counts 1/2/3 at weights 100:160:40). A big tap pays double the small one by the table (24/24/20 base x multiplier). Untouched mines can be retrieved later at your "collectible share" (text `AwardRetrieveRuleDialog_content_4_3`).
- Event addition rows (`TbOutputAdditionInfo`): Spring festival (class 4002-4014) gives +100% on big mine, +100% on slime, +100% on stamina-cost-entity rewards. Not a permanent effect.
- So the expected value of the 1%-per-stamina big mine is: each 100 stamina spent on ore = about 1 Grand Mine = 24 base x mult x 1 tap (plus shares), roughly +1% to +10% over plain taps depending on share count. This is inferred, the client does not give the actual payout.

### Vendor Booth (General = shop 1, Vault = shop 2) (V)
The UI title "Vendor Booth" is the panel; its tabs are General and Vault. Both refresh **daily** (RefreshCycleType Daily). `python scripts\shops.py C:\Github\SXS\data 1 2` prints everything.
- **Daily task 7001 (2 purchases) and weekly 8001 (15 purchases)**: the cheapest repeatable purchase is General **Water, 500 Rolla, unlimited stock** (good 10701). 2 per day = 1,000 Rolla; 15 per week = 7,500 Rolla. The Vault Golden Beetle (50 Dawnium) and Shapeshifting Mirror (100) are also unlimited but cost Dawnium, so use Water.
- General shop (all Rolla): fixed Water, plus per-map foods (Pepper 1,000, Sugar 1,500, Salt 2,250, Woodfruit Powder 4,000, Paradise Milk / Cream / Topaz Cheese 9,000 each, shown only for that map). Daily random goods, scaled to your rank bracket: Raw Ore at 10 Rolla each, Chrono Sand at 12, Rare Chrono Sand at 60, Battle Essence at 8, Basic Treats at 100, Wood and Stone at 20, plus Stellatie, Rare Auroral Badge and Bond Trinket at steep Rolla prices. Refresh by Rolla: 4,000, 8,000, 12,000, 20,000, 30,000, 48,000, 80,000, 120,000, 160,000, 240,000 (10 refreshes max a day).
- Buy-price comparison: Raw Ore 10 Rolla means one gold tap (12 Rolla at Norank) is worth far less than one iron tap (12 Raw Ore = 120 Rolla at shop price). That is only the shop price, not the value to you.
- Vault (Dawnium, no refresh option): Stamina 30 for 144 (4.8 each, stock 1/day), Stellatie 200 Dawnium, Rare Auroral Badge 20 for 160, Bond Trinket 160, Destiny Fruit 60 (stock 2), Epic Auroral Badge 5 for 75, Iron Hammer / Gold Pickaxe / Worn Knuckles / Sand Shovel x5 for 100 (2 of 4 a day), Refined Ore 100-200 for 1 Dawnium each, books/cards 30-150, Blessing Card 60, Quest Scroll 120, Golden Beetle 50 (unlimited), Mirror 100 (unlimited), Rename Card 500. Several lines appear from account day 2-4 (`Day>=`).

### Dawnium and stamina with the Monthly Pass (200/day)
- Dawnium income is about 370/day (170 dailies + 200 pass). The shop stamina is capped at **30 per day (144 Dawnium)**, so buying it is affordable every day (39% of income) but the cap means it adds only 30 stamina/day (+~20%).
- Daily 7003 "Consume 30 Stamina" pays 50 Dawnium, which refunds about a third of that purchase if you spend the stamina anyway. Net cost of the 30 bought stamina is about 94 Dawnium.
- Stamina is not the only Dawnium sink: Destiny Fruit (60, 2/day), Blessing Card (60) and the Stellatie (200) are the others you should rank. I have not valued them, so I cannot say stamina is the best use.

### Map 23 and rule 510
- **Map 23 is Aeperis**, the eighth world (text `ui_npc_adventure_condition_mapGroup_23`, client memo "Radiant Star"). Order: Verdantglade 11, Cinder Ridge 12, Aqualis 13, Loong Haven 14, Aethyris 17, Harpadia 19, Ignis 21, Aeperis 23. Aeperis is a late world (item names 43081-43086 have no English text). `TbRegionReleaseTimeInfo` has a JP release only (2025-07-23); I could not find a US date for it, so I cannot say if it is open for you.
- **Rule 510** is a conditional drop: Norank and up gives 8 Bellflower, Bronze1 and up gives 8 Copper Rose. It is referenced as a reward in `TbChestInfo` only as a count (chest 9265 gives 510 of item 41400, which is a different thing). I found no table that grants rule 510 as a reward, so **its source is unknown**.

### CORRECTION (measured, user at level 41, assumed Bronze1 x3.35)
User measured one gold tap = about 4,050 Rolla and one iron tap = 407 Raw Ore, each for 5 stamina. The table model (12 x 3.35 = 40 each) is about **100 times too small in absolute terms**, so the client counts for ore taps are relative units, not the paid amounts: items 50000 (Rolla), 50029 (Raw Ore), 50045 (Chrono Sand) are ItemType `RandomReward` placeholders whose real amount is computed by the server (not decodable here).
Pattern: gold 4,050 : iron 407 is 10 : 1, which equals the shop buy price of Raw Ore (10 Rolla each). So **a tap seems to pay about the same Rolla value whichever ore it is** (about 4,000 Rolla-equivalent per 5 stamina = ~800 per stamina at Bronze1). Model 12 x 3.35 x 100 = 4,020 gold / 402 iron; the measured numbers are 0.7% and 1.2% above that (unexplained small bonus or rounding). Inferred, two data points.
Consequence: my earlier line "120 stamina of gold taps is only 1 to 4% of the cart" is **wrong**. At ~800 Rolla/stamina, 120 stamina is about 96,000 Rolla-equivalent a day against a cart of about 24,000 a day. Stamina into taps is worth several times the cart. Monster Battle Essence (rule 6) may be inflated the same way; unmeasured.
To confirm: one sand tap (predicted ~335 Chrono Sand), and the Battle Essence from one monster kill (5 stamina).

### Material Realms (Journal) - added after the user's 368 hit
`TbMopUpDungeonInfo` has 4 realms, each hit costs 1 tool (no stamina): Iron Hammer (100) -> Raw Ore realm (generator rule 13000: Raw Ore Mine 80%, Refined Ore Mine 15%, Abandoned Ore Chest 5%); Gold Pickaxe (101) -> Rolla realm (13001: Rolla Mine 90%, **Dawnium Mine 5%**, Chest 5%); Worn Knuckles (102) -> skill-material realm (13002: gnoll fights, Bruiser/Archer/Shielder/Sentinel 20% each, Rider/Warrior 7.5%); Sand Shovel (103) -> Chrono Sand realm (13003: Sand Mine 80%, Moment Sand Mine 15%, Chest 5%). Payout size is server-side. Tools: Vault sells 5 for 100 Dawnium (20 each, 2 of the 4 offered per day); daily 7003 pays 5 Worn Knuckles. Daily task 7004 needs 5 explorations. User measured 368 from one hit (realm not stated).
Measured (user, one hit each): Material Realms Raw Ore 428, Rolla 2,948, Chrono Sand 211, Battle Essence 368. At shop buy prices (ore 10, sand 12, essence 8 Rolla) that is 4,280 / 2,948 / 2,532 / 2,944 Rolla-equivalent per tool. Compare one 5-stamina tap: gold 4,050, iron 407 ore (4,070), monster 3,190 essence (25,520 Rolla-equiv). So a tool is worth about one tap for ore and gold, less for sand, and the Essence realm is about 9x worse than a monster kill per use.


## Update (user measurements)
- Sand tap measured 337 for 5 stamina; formula predicted 335 (V, within noise). Tap formula now confirmed for all three tap types.
- Kill 3,190 Battle Essence is a 5-stamina kill, so the 6.35x gap to the table (502) is real and unexplained. Same number as the Bed model at 18 statues (3,190/h); probably coincidence (U).
- User is on 20 statues: Bed model 3,446 EXP/h in client units.

## Update 2 (user corrections)
- Stamina kills give NO EXP. XP comes from the Bed (and quests). Regen is 5/h (user corrected).
- Normal overworld kill = 502 Battle Essence = table 150 x 3.35 (M, matches). The 3,190 kill was something else (special mob or event, U). So Battle Essence costs real stamina: slots 41->50 = 114,120 BE = 227 kills = 1,137 stamina. Plan now gives kills 80 stamina a day.
- Bed screen: blessing level 20, 3,663/h = 2,655 (blessing level; = 50 x 53.1) + 1,008 (Goddess statues); Monthly Pass +5% on top = about 3,846/h = 92k/day, so about 3 player levels a day until the rank cap. Client model gives only +20% = 531 for 20 statues, so the statues' 1,008 is unexplained (U).
- Grand Mine pays 1 hit, costs no stamina, 50 a week cap, and mines compete for attention: left out of the plan.

## Update 3: Bed fully explained (from the user's Bed screenshot)
Blessing level 20 = 19 Goddesses activated + 1 (not statue count). Lost Goddess Statues (38) are a separate +1% each of the base. Base 3,663 = 2,655 (50 x 53.1) + 1,008 (38% of 2,655, shown truncated), +5% Monthly Pass = 3,847/h (V, matches screen exactly). Reserve cap 138K = 36 h. 92k EXP/day = 41->50 in about 2.4 days of Bed. Next Goddess adds only about +3% (blessing 21 = 3,963/h); big jumps are at blessing 19 (done) and near 40. `python scripts\xp_model.py data 41 38 3847`.
