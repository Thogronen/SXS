# Region map, supply, stamina value, daily caps, treasure recheck

Built from the entity decode (see `entity_decode.md`). Status: table-verified unless marked. Assumption set by you: **tables are correct** (kills 502/504, tap 4,030 match them); the earlier 3,190 and the other pre-decode measurements are dropped.

## Do we have a map? Yes: a region graph with cell shapes
- `data\entities\world_map.html` (open in a browser; 0.4 MB, no network): pick a map, regions drawn from the game's own cell lists, coloured by level, lines = adjacency, hover = level, rank, access condition, supply per region. Rebuild: `python scripts\entity_map_html.py data work\cfg data\entities\world_map.html`.
- Data: `regions.csv` (1,856 regions: level, rank, access condition in words, adjacency, cells, centroid), `region_edges.csv`, `region_supply.csv` (per region and entity kind: placements, base Battle Essence, drops), `regions.json`. Rebuild with `python scripts\entity_regions.py data work\cfg`.
- Source tables: `TbMapInfo` (map chain: 10 start island -> 11 Verdantglade/Forest -> 12 mountain -> 13 marsh -> 16 whale island -> 14 dragon -> 15 tower entry; 17 feather land; 19 Harpadi; 21 Ignis; 23 Epsy; plus ~290 season/tower maps), `TbMapRegionInfo` (`AdjacentRegions`, level, rank, `AccessibleConditionId` -> `TbConditionInfo`), unlock-grid bundle (cells per region). All 1,856 world-map regions have cells, and every placement of the tracked kinds lands in a region (0 unassigned).
- Connectivity rule: regions are a graph. A "Main" region opens when its condition is met: clear (100% progress) of the previous main region, or a story flag (e.g. map 11: region 2 = clear region 0, 6 = story SenSenThanks, 12 = story OldManAlways2, 15 = story CureWorldTree, 42 = story GriffonEndStory); branch regions hang off a main region. Level and rank per region rise with distance (map 11: 10 to 40 Blackiron; map 12: 40 to 70 Bronze1 to Silver1).
- Not decoded: the in-game name of each region (only ids), and world coordinates in 3D (cell grid only). Seasonal maps 42xxx are in the data but only 42238/42239 are in the HTML.

## Supply per map (placements of each kind; the planner needs these)
| map | regions | level | public mobs (5 st) | minions | elites | bosses | camps | caves | small taps gold/iron/sand (5 st) | big taps |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 start | 5 | 1-10 | 0 | 17 | 2 | 0 | 6 | 0 | 0 | 0 |
| 11 Forest | 77 | 10-100 | 89 | 338 | 52 | 3 | 76 | 3 | 11/19/20 | 0 |
| 12 Mountain | 99 | 40-100 | 141 | 487 | 81 | 4 | 103 | 3 | 17/16/17 | 0 |
| 13 Marsh | 106 | 70-100 | 168 | 511 | 84 | 3 | 106 | 3 | 14/36/14 | 0 |
| 16 Whale island | 43 | 100-114 | 0 | 150 | 36 | 6 | 37 | 2 | 0 | 0 |
| 14 Dragon | 111 | 100-140 | 89 | 520 | 139 | 3 | 121 | 3 | 16/24/21 | 12 |
| 17 Feather | 112 | 129-160 | 65 | 556 | 88 | 6 | 113 | 5 | 12/13/14 | 0 |
| 19 Harpadi | 112 | 160-190 | 35 | 613 | 95 | 7 | 144 | 0 | 29/28/44 | 0 |
| 21 Ignis | 110 | 190-220 | 99 | 508 | 92 | 7 | 122 | 0 | 32/41/42 | 0 |
| 23 Epsy | 104 | 220-250 | 61 | 578 | 86 | 8 | 133 | 0 | 18/25/31 | 0 |
Placements are spawn points; how many are live at once and how fast they respawn is set by `TbMapAreaInfo.RefreshGroups/RefreshIntervals` (map 11: taps 3, public mobs 10, plants 300-3600, **unit not verified, server-side**) and `TbMapEntityGroupInfo` (each refresh spawns 1, 2 or 3 of the entity at 60/30/10%). Whether supply or stamina limits you: with these short intervals stamina is the limit (unverified unit).
Your frontier (level 42, Bronze1): map 11 is nearly done (its top region is level 44; 56 is the Bronze1 main region). Map 12 opens at level 40 (regions 0-17 are level 40-48, rank Bronze1; region 18 needs story FirstMeetNina; region 27 needs clearing 18 and is Bronze2).

## Stamina value ranking (table-only; stamina is the scarce resource)
Only four entity kinds cost stamina in the tables: public mob 5011, small taps 8011/8021/8026 (5 each). Everything else (private-area minions/elites/bosses/camps, caves, big taps, chests, gates) has no stamina cost in `TbEntityExtendParameterInfo`.
Payout per 5-stamina action = count x average roll x rank multiplier m (Bronze1 3.35, Bronze2 4.15, Silver1 5.75, Gold1 10, Saint1 19):
| action | per action at m=1 | per stamina | at Bronze1 per stamina |
|---|---|---|---|
| gold tap 8011 | 1,200 Rolla | 240 Rolla | 804 Rolla |
| iron tap 8021 | 120 Raw Ore | 24 ore | 80 ore |
| sand tap 8026 | 100 Chrono Sand | 20 sand | 67 sand |
| public mob 5011 | 150 Battle Essence (+0.301 chance of the stage's 43xxx rank item, 0.049 block version) | 30 BE | 100 BE |
At the shop buy prices in `stamina_budget.md` (ore 10, sand 12, essence 8 Rolla) all four are worth **240 x m Rolla per stamina**, i.e. the same (804 at Bronze1, 996 Bronze2, 1,380 Silver1, 2,400 Gold1, 4,560 Saint1). So ranking is by what you need, not by value:
1. **Need rank items (43xxx)** -> public mob 5011 in the region that drops your item (0.301 per kill = 0.06 per stamina; ~83 stamina per promotion set of 5; details in `rank_promotion_sources.md`; per-region drop table in `region_supply.csv`, e.g. map 11: Chalk Stone in regions 0/12/17/25/37, Mantis Scythe 8/32/50, Enamel Fang 20/27/42, Slime Oil 40/48/60, Rotting Petal 44/46).
2. **Need Rolla** -> gold tap. **Need ore/sand for treasure and gear** -> iron / sand tap. **Need skill upgrade Battle Essence** -> public mob.
3. Unlimited-stamina income: big taps 24/24/20 rolls each (8,040 Rolla or 804 ore or 670 sand at Bronze1) capped **50 per week** per player (`TbMapPeriodicityInteractionInfo` 16), but only on map 14 (12 spots, level 100+), so not reachable yet.
4. Free fights (no stamina cost in tables): minion 8, elite 24, boss 40 base BE per kill (x m), camps 8 to 88, caves 750 (monster caves exist on maps 11-17, 3 each). Distinct monsters counted once; if every spawned monster pays (client estimator) duplicated-monster stages are up to 2x.
Per-stamina rank multiplier (`TbLevelNumber[6][SubRank]`, SubRank int: Norank 1, Blackiron1 2, Bronze1 5, Gold1 11, Saint1 14) applies to all of the above (`AwardUsePlayerLevelAndSubRank` = your own rank).

## Daily and weekly caps (per player, `entity_caps.csv`)
- Big taps 8012/8022/8027: 50 per week (group 16). Gem nodes: 8006 5/day (group 12), 8024 4/day (11).
- Ingredient nodes (TouchCook, groups 13/14/15): 20/day, 10/day, 5/day per ingredient type (e.g. 土豆 potato 20, 嘟嘟莓 10, bird egg 5), 20 types across maps.
- Hero statues and witch statue (6570-6583, 6620): 1 per day each. Bounty boss/elite scrolls (5030/5031): 100 per week.
- Public mob 5011 and small taps have **no periodic cap**: only stamina.

## Treasure recheck (the 17)
- **61111 Quintessence Vial now has a source: arena season rewards.** `TbArenaSeasonLimitedTreasureInfo` slot `CommonTreasurePiece` = item 63111 every season, amount by final arena rank (`TbArenaSeasonMultiPlanesAwardInfo`, 1 plane: rank 1-10 = 20, rank 20 = 15, rank 50 = 12, 100 = 10, 200/500 = 8, 1000/2000 = 5, beyond 5000 = 0; 2 planes: up to 22). Source: table-verified, per-season award (not daily).
- Still no client-visible source: 61021, 61119, 61218, 61220, 61221, 61311, 61411, 61418 (and shards). Checked `TbItemSourceInfo` (371 rows; none list them), every table containing their ids (only definitions, hang-up upgrade material use, ids that coincide with stage ids), shops, chests, entity data. Presumably server-side or event grants. Limited season pieces 63025/63118/63421 (not on your list) come from arena slot `LimitedTreasurePiece` and season chests 6881-6883.

## What the capped nodes are (checked after the first write-up)
Spawning is not only fixed placements: `TbMapAreaInfo.RefreshGroups` lists `TbMapEntityGroupInfo` groups per area, and each refresh spawns `ExploreCounts` (1/2/3 at 60/30/10%) of the group's entities. The supply table above counts fixed placements only, so it is a lower bound for anything that also spawns from groups.
- **Refined Ore node 8024 (`TouchGem`, group 11):** 2 rolls x 55-65 Refined Ore (41301) = about 120 per touch, no rank multiplier (rule 187 has no SubRank column), **4 per day**, no stamina. Group 11 is in 65-102 areas of every world map 11-23.
- **Gem node 8006 (`TouchGem`, group 12):** one random T1 gem (ruby, obsidian, amethyst, beryl, sapphire...: `TbRandomRewardInfo` 51001), **5 per day**, no stamina. Group 12 exists only on maps 14, 17, 19, 21, 23 (not 11-13).
- **Ingredient nodes (`TouchCook`, groups 291/292/293):** 70% chance 4 (tier A) / 2 (tier B and C) of the plain ingredient, 30% the better one at half the count (rules 210-212); caps 20 / 10 / 5 per day by tier (periodicity groups 13/14/15, shared by all ingredient classes of that tier; whether the cap counts per class or per group is not verified). Map 11 has 71 areas with these groups. Cooking inputs, no stamina.
- **Big taps 8012/8022/8027:** 24/24/20 rolls (twice the small tap), 50 per week, no stamina, but in no refresh group: only 3-5 fixed placements per map (12 on map 14), so they are probably event-driven ("Grand Mine", F076, server side). Unresolved.

## Icons and node pictures (rerunnable)
- `data\entities\icons\<item id>.png` (1,621 item/treasure icons; path from `TbItemInfo.RawIcon`; money ids 1/2 are in an atlas, not exported) via `python scripts\entity_icons.py apk_pull\split_UnityDataAssetPack.apk data\manifests\PackageManifest_DefaultPackage_160_157112.v3.bytes data\entities\icons`.
- `data\entities\node_icons\<entity class>.png` (36 world sprites: taps 8011-8027, gem/ore nodes 8006/8024, ingredient nodes 8031-8034, others) via `scripts\yoo_cab_index.py` (writes `work\cab_index.json`) then `scripts\entity_node_icons.py`. `scripts\yoo_manifest.py` parses the YooAsset manifest (bundle hash by name; asset-to-bundle ids in the manifest are not usable directly, bundles are derived from the asset's folder name).
- `data\entities\node_sheet.png` (overview) and `node_sheet.html` (all 36 with ids, names, caps, reward icons; 4 MB).
- Finding: **8031/8032 are `TapRank` nodes** (Bellflower, item 40500, group 290 on map 11 only, 6 areas; rule 130 = 2 per tap, no rank multiplier visible) = a rank-item node type, not in the earlier rank-item note. 8032 is its large version.
