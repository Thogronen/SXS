# Rank promotion materials: where they drop and what they cost

Script: `python scripts\rank_sources.py C:\Github\SXS\data` prints the full per-step table (all 39 promotions) and the stage list per item.
Labels: **V** = table value; **C** = my reading of client code; **U** = unknown.

## The key finding
Every boss-type 43xxx rank item drops from the **public-area monster (entity 5011), which costs 5 stamina per kill**. The flowers and tears (40500-40503) come from **TapRank entities, which cost no stamina**. (V: `TbItemEntityLocationInfo`, `TbEntityExtendParameterInfo`.)

## How the drop works (V tables, C for the chance reading)
- Each monster stage has a `MonsterAwardGroupId` (1) and a main monster; `TbMonsterRewardInfo` maps that monster to rule ids, `TbRewardRuleInfo` gives the roll.
- Tier-1 chalk/slime style rules: Percent 0.35, then weights 8600:1400 for the first two items, count 1. So **chance per kill = 0.301 for the item you need, 0.049 for the "block" version** (43004 Chalk Stone Block etc., a higher item you do not need for promotion).
- Later maps (Plush Filling, Volt Battery, frost/magma items, maps 19, 21, 23): Percent 0.35, same weight scheme but the needed item gets 100% of the weight inside the rule, so **0.35 per kill**.
- My independent derivation from rules gives the same stage list as the game's own `TbItemEntityLocationInfo` (17 stages for 43003, 4 for 43027, etc.).
- Which monster is "main" in a mixed stage depends on body size (not decoded); all stages listed here are single-type waves, so no ambiguity shows up. Ties flagged by the script: none.
- The stage a kill happens in is what the spawn gives you: group `TbMapEntityGroupInfo` Id 201 etc. each fix a StageId list for entity 5011. Map ids per item come from `TbItemEntityLocationInfo.MapClassIds` (map 11, 12, 13, 14, 17, 19, 21, 23). The mapping of those map ids to region names in the UI is not decoded here.

## Per promotion (stamina = expected kills x 5, one item at the best chance)
Kills = need / chance. Only expected values; the real draw varies a lot (about +/-40% at 1 sigma for 5 items).

| Step | Boss-type item (need) | Maps | Chance | Exp. kills | Exp. stamina | Flower (need) | Flower taps (0 stamina) |
|---|---|---|---|---|---|---|---|
| Blackiron1 (600 Rolla) | 43003 Chalk Stone Shard (2) | 11-14 | 0.301 | 6.6 | 33 | none | none |
| Blackiron2 (5,500) | 43003 (5) | 11-14 | 0.301 | 16.6 | 83 | 40500 Bellflower (20) | 9.2 |
| Blackiron3 (10,500) | 43015 Rotting Petal (5) | 11 (stage 5007) | 0.301 | 16.6 | 83 | Bellflower (30) | 13.8 |
| Bronze1 (20,000) | 43012 Mantis Scythe (5) | 11, 12 (5015, 5115) | 0.301 | 16.6 | 83 | Bellflower (40) | 18.3 |
| Bronze2 (36,200) | 43027 Depleted Core (5) | 12 (5103-5106) | 0.301 | 16.6 | 83 | 40501 Copper Rose (30) | 13.8 |
| Bronze3 (51,700) | 43021 Crab Claw (5) | 12 (5108) | 0.301 | 16.6 | 83 | Copper Rose (40) | 18.3 |
| Silver1 (64,800) | 43024 Spiky Ball (5) | 12 (5110) | 0.301 | 16.6 | 83 | Copper Rose (50) | 22.9 |
| Silver2 (110,900) | 43036 Shattered Magatama (5) | 13 (8 stages) | 0.301 | 16.6 | 83 | 40502 Ocean's Tear (30) | 13.8 |
| Silver3 (115,500) | 43039 Straw Rope (5) | 13 (5205) | 0.301 | 16.6 | 83 | Ocean's Tear (40) | 18.3 |
| Gold1 (179,800) | 43042 Shell Shard (5) | 13 (5206, 5207) | 0.301 | 16.6 | 83 | Ocean's Tear (50) | 22.9 |
| Gold2 (215,800) | 43048 Inner Core (5) | 14 (9 stages) | 0.301 | 16.6 | 83 | 40503 Misty Dream (30) | 13.8 |
| Gold3 (259,300) | 43051 Dusty Puppet Mask (5) | 14 (5310, 5311) | 0.301 | 16.6 | 83 | Misty Dream (40) | 18.3 |
| Saint1 (297,000) | 43054 Tattered Talisman (5) | 14 (5312, 5313) | 0.301 | 16.6 | 83 | Misty Dream (50) | 22.9 |
| Saint2 (433,200) | 43057 Brittle Twig (5) + 43060 Sharp Horn (5) | 17 | 0.301 each | 16.6 each | 166 | none | none |
| Saint3 (452,800) | 43063 Runic Fragment (5) + 43069 Micro Mass (5) | 17 | 0.301 | 16.6 each | 166 | none | none |
| Legend1 (589,800) | 43066 Fallen Crest (5) + 43069 Micro Mass (5) | 17 | 0.301 | 16.6 each | 166 | none | none |
| Legend2 (912,600) | 43072 Plush Filling (5) + 43073 Volt Battery (5) | 19 | 0.35 | 14.3 each | 143 | none | none |
| Legend3 (1,016,100) | 43074 Arcane Winder (5) + 43075 Metal Screw (5) | 19 | 0.35 | 14.3 each | 143 | none | none |
| Angel1 (1,580,000) | 43072 (20) + 43075 (20) | 19 | 0.35 | 57 each | 571 | none | none |
| Angel2 (1,690,000) | 43076 Magma Stalagmites (10) + 43078 Frost Crystals (10) | 21 | 0.35 | 28.6 each | 286 | none | none |
| Angel3 (1,800,000) | 43077 Molten Drops (10) + 43079 Frostborn Snowball (10) | 21 | 0.35 | 28.6 each | 286 | none | none |
Steps beyond Angel3 repeat the same items (Godtouched/Demigod: 43072/43075 x20, 43076/43078 x10-20, 43081-43086 on map 23). The script prints all.
Where two items are needed, kills for both can come from different stages, so the stamina is the sum (a stage drops only one of them). Stamina for all boss-type items from Blackiron1 to Demigod3_3 is about 9,800 on expectation.
At Norank the kill stamina is 5 x 6.6 = 33 for the first promotion (Blackiron1: 2 Chalk Stone Shard + 600 Rolla), roughly a third of a day of regen.

**Flowers** (V rules, small/large mapping is C): entity pairs 8031/8032 (Bellflower, map 11), 8041/8042 (Copper Rose, map 12), 8051/8052 (Ocean's Tear, map 13), 8061/8062 (Misty Dream, map 14). Rules 130/131 etc. give 2 or 4 each (now verified: entity 8031 uses rule 130, 8032 uses rule 131, from the raw `WorldTap.g.bin`); spawn weights 1000:100, so mean 2.18 per tap. Group spawn counts per refresh: 1, 2, 3 or 10 entities at 600:300:100:2 (`TbMapEntityGroupInfo` 290/390/490/590). The flowers on later ranks come from the **map matching the flower**, so you must have that map unlocked. Refresh timing of the groups is not in the tables. (U)

## Time to next promotion vs the multiplier
At 120 stamina a day (no boosts), every 83-stamina promotion item set is about 0.7 day of stamina, but only if the right map is open; the cheaper binding constraint is **Rolla** (600 to 5,500 at the start, 20,000 at Bronze1, 36,200 at Bronze2). Kill income also grows with promotion: Battle Essence per kill goes x1, 1.6, 2.1, 2.65, 3.35, 4.15, 4.95, 5.75, 6.65, 7.7, 10 (Norank to Gold1). So the ideal order is simply: promote as soon as Rolla and the 83 stamina are available; each promotion up to Gold1 raises kill BE income by 20-60%.

## Shops, dungeons and other sources (checked this round, V)
I searched every decoded table for the 33 rank items (4050x and 43xxx) as item ids and as reward-rule members:
- **Shops: none sell them.** The only `TbShopGoodsInfo` / `TbShopInfo` hits were shop-good ids 40501-40503 that happen to equal item ids (they sell items 6851, 118, 304 for currency 17).
- **Daily dungeons: none.** Rule-by-rule check of `TbDailyDungeon*` tables: no rank-item rule is referenced (the apparent hits were map ids). Mop-up (`TbMopUpDungeonInfo`, tools 100-103) generates ore/sand/Rolla mines and gnoll monsters, not rank items.
- **Fixed gift:** `TbFixedRewardInfo` 24 (guide reward, once): 2,000 Rolla + 2 Chalk Stone Shard (that is exactly the Blackiron1 promotion cost of 600 Rolla + 2 shards, so the first promotion is covered by the guide).
- **Chest 6520 "Flat Pouch"** (`TbChestInfo`, costs 1 item 6520): rule 65200 gives one of 9 items at equal weight, count 3 each (Raw Meat, Gray Feather, Chalk Stone Shard, Rotting Petal, Slime Oil, Spider Web, Mantis Scythe, Enamel Fang, 20 Military Ration). So 1/9 x 3 = 0.33 Chalk Stone Shard per pouch. I found no table that hands out a Flat Pouch, so it is not a plannable source. (U)
- **Rule 510** (Bellflower and Copper Rose, 8 each) is in no table I could attach to a source. (U)
- **Hand-in** (`TbHandInItemInfo` 2 and 3): one-time hand-ins that consume 5 Ocean's Tear and 5 Straw Rope; not a source.
- **Merge** (`TbItemMergeInfo`): 3 of the tier-1 item make 1 of the next tier (43003 x3 gives 43004 Chalk Stone Block). It goes up only; the next tier is not a substitute for the promotion item.
- **Locations inside a map:** `TbItemMapLocationInfo` lists, per item, the map and area numbers where its entity spawns, for example 43003 on map 11 areas 0, 1, 12, 18, 26, 29, 30, 39, 56 and Bellflower on map 11 areas 5, 10, 13, 17, 34, 53. This is where to go. Area ids are numbers; the in-game area names are not decoded.
- Rolla for promotions: Cart, Daily 7000 (2,000 Rolla), gold ore taps (12 x multiplier per 5 stamina, see `stamina_budget.md`).

## Open gaps
1. Items 43081-43086 have no English name in the text pack (late map 23). Whether map 23 is open on your server is unknown.
2. Where the Flat Pouch and rule 510 come from.
3. Exact drop rule (Percent semantics) needs an in-game sample: 20 kills at stage 5004-type monsters should show about 6 chalk shards.
4. Which stage ids appear in your current map regions (spawn tables by map region are in `TbMapEntityGroupInfo`/`TbMapWorldRefreshGroupLocationInfo`, not yet mapped to what you can reach).
