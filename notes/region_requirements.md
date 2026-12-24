# Region requirements: what opens a region and what is needed to beat it

**Region names** (V): in-game English/Chinese names come from localisation keys `region_<map>_<region>` / `Mainland_<map>` (`LanguageUtils.GetRegionNameKey`), extracted by `python scripts\region_names.py data` -> `data\entities\region_names.json` (all 879 world-map regions covered); they are columns `name`, `name_zh` in `region_requirements.csv/json` and shown in `world_map.html` (hover title, tick "names" for labels). Rebuild order: `region_names.py`, `region_requirements.py data work\cfg`, `entity_map_html.py data work\cfg data\entities\world_map.html`.

Tags: **V** = table-verified (read from decoded tables/decompiled client code in this pass), **U** = unresolved (reason given). Built by `python scripts\region_requirements.py data work\cfg` (needs `entity_regions.py` output; ~2 s) then `python scripts\entity_map_html.py data work\cfg data\entities\world_map.html`. Outputs in `data\entities\`: `region_requirements.csv/.json` (879 regions of maps 10-14,16,17,19,21,23), `condition_types.csv` (all 4,516 conditions by shape), `frontier.md`. Hover a region in `world_map.html`: OPEN / BEAT / progress / bosses / gates lines. Season maps 422xx are not covered (not done).

## What opens a region (V unless noted)
`TbMapRegionInfo` gives four things, all combined with AND (client `MapUtils.IsMapRegionBlocked`, `MapRegionInfo.IsUnlockTimeReached`):
1. `AccessibleConditionId` -> `TbConditionInfo` (types below). 2. `LimitLevel` = player level needed (`MapRegionInfo.IsLimitedByType`). 3. `LimitServerRank` (+ day offset) = server rank gate; only map 16 uses it among the 10 world maps (38 of its 43 regions); the other nine have none; map 16's rank is a server-wide state, the unlock date is server-side (U). 4. `ReleaseTimeId/Offset` = release date gate; **no world region uses it** (0 rows).
- Level gates: Main regions with condition 0 often have only `LimitLevel` (map 12: region 0 needs level 36; region 9 needs 42; region 12 needs 44). 
- **Branch regions have no condition at all** (680 of the 879 regions are Branch). How a Branch opens is not in the tables (U): presumably by reaching the adjacent main region; client code not traced. 22 Main regions (not region 0) also have no condition and no level limit: 11:8, 11:10, 11:38, 11:56, 12:17, 12:55, 12:77, 13:38/60/82, 14:21/31, 16:1/6/19/24/40, 17:33, 19:70, 21:73, 23:34/67 (several are small, ~80 progress points); also U.
- A "clear" condition is `WorldMapProgressCondition`: progress of that region >= `Progress`/100 percent, where percent = player progress / region max (`MapRegionProgressManager`; `Formula.CalcWorldMapRegionProgress`). 10000 = 100%. Region max progress and per-entity progress: see below.
- **How map N opens map N+1 (region 12:0 etc.) is not in the region tables**: region 12:0 has only LimitLevel 36. Entry is through portal entities (class 6000 etc.); not traced (U).

### Condition types in region access (counts over all 879 regions' leaf conditions)
| type (json keys) | count | meaning | status |
|---|---|---|---|
| MapClassId,Region,Progress | 58 | region progress >= X% (always 100% = 10000 here) | V |
| StoryKey,Count,Op | 90 | story named key has been played >= N times | V meaning; trigger of each key below |
| Status,StoryKey | 1 | story status (End) e.g. `MountLiftAfterBattle` 12:33 | V meaning |
| Ids | 24 | composite of several condition ids | **V: AND.** Recovered from the raw table bytes with `scripts\condition_raw.py` (see below); table-wide 292 And, 111 Or (Or only e.g. 7010 on season maps). Inline conditions inside `TbMapTalkInfo` rows (7 uses) carry no id, so their And/Or stays U |
| StageId,Op | 2 | stage cleared (demon-battle stages 101/102 inside story conditions) | V |
| Level,Op | 1 (+ LimitLevel) | player level | V |
| Tag | 1 | map logic entity with that tag has ended (region 14:15, tag 混沌群落_惠的盾牌) | V meaning (`ClientMapLogicEntityEndByTagCondition`), completion route U |
| ActivityId, ClassId+Count+Op, SubRank+Op | 4 | activity open; hold item; rank | only on season maps 92/93/42053, not world maps |
Whole table `TbConditionInfo` has 55 shapes (`condition_types.csv`); other kinds seen elsewhere: server rank+days, NPC friendship, monsters killed, combat rating at rank, dungeon grade, stage cleared, equip/bless level, profession, item types, region/channel/media flags, payment, activity type. Not used by world regions.

### What sets each story key (31 distinct keys on the 10 maps)
- **Resolved to a touchable NPC** (`TbMapTalkInfo` Touch row; NPC placement and region from the decoded placements): SenSenThanks (NPC tag 森森_月影之森, region 5 of map 11; needs stage 101 = tutorial demon battle cleared), CureWorldTree (森森_世界树, 11:16), FirstMeetNina (妮娜_日常, region 17 of map 12; this is the Nina first-meet dialogue, consistent with `progression.md`), MountLiftBeforeBattle (梅克娜_魔能邃渊, 12:32, needs stage 102), SecondMeetWuJi (无忌_破军山, 14:107), PantheonWayAfterBattle2 (4 NPCs in 17:102).
- The remaining 17 keys are not played by NPCs: they are auto-run story graphs, resolved below.

### Story-key triggers (V: decoded from the story graph assets; see `scripts\story_dump.py`, `story_key_triggers.py`, `data\entities\story_key_triggers.csv`)
How decoded: each key is an xNode `StoryGraph` asset (`TbStoryInfo.ResPath`, bundle `ScriptableConfig/Story/...` in the YooAsset DefaultPackage; node typetrees are stripped, so node classes come from MonoScript names and field values were read from raw bytes). All 17 have `AutoRunOnMeetCondition=1`: the client (`StoryAutoListenManager`) loads the graph at login and its start nodes (`WaitStartStoryNode` + condition nodes) fire when the conditions hold. So **no table row, NPC or stage plays these: the story auto-starts when the player stands in the named map region (`PlayerOnMapConditionNode`) and the extra conditions hold**; the "AfterBattle/Finish" naming means the graph waits in the arena region where the fight happened. The server records the play (`OperPlayerFinishStory`). Not verified in-game.

| key | auto-starts when player is in | extra conditions / notes | sets entity states |
|---|---|---|---|
| GriffonEndStory | map 11 region 40 (Hurricane Heights) | also needs logic entity `金宝箱_森国圣兽` (golden chest of the forest beast) ended |  |
| PhoenixFinish | map 12 region 61 (Mount Molten) | needs logic entity `凤凰_私区` (phoenix private area) ended and story PhoenixActive played | 米特_山国圣兽 [米特_山国圣兽] ; 卡尔_山国圣兽 [卡尔_山国圣兽] |
| JiangJunLingAfterBattle | map 14 region 47 (Warlord's Rest) |  | 无忌_将军陵 [无忌_将军陵] |
| AbyssalFortressFinish | map 17 region 41 (Riftwatch Fortress) |  | 维迦尔_深渊堡垒 [维迦尔_深渊堡垒] |
| NarakuFinish | map 13 region 45 (Orochiland) | needs logic entity `大蛇_私区` (serpent private area) ended and story CallNaraku played | 未央_泽国圣兽 [未央_泽国圣兽] ; 终末_泽国圣兽 [终末_泽国圣兽] ; 十兵卫_泽国圣兽 [十兵卫_泽国圣兽] |
| BellTowerAfterBattle | map 19 region 1 (Clockwork Spire) |  |  |
| CrystalSpiralTreeAfterBattle | map 17 region 1 (Crystal Spiral Tree) | run sets this story; TbStoryEntityListenInfo: entity 结晶螺旋树 state 2 -> story End | 伊丝娜_初见 [伊丝娜_初见] |
| EternalGardenAfterBattle | map 17 region 14 (Eternal Garden) |  | 阿斯特丽德_永恒花庭 [阿斯特丽德_永恒花庭] |
| HuiAfterBattle | map 14 region 1 (Demonseal Gorge) | also condition 4206 = stage 52 cleared | 惠_初见 [惠_初见] |
| OrderHallAfterBattle | map 17 region 71 (Temple of Order) |  | 薇兰_秩序神殿 [薇兰_秩序神殿] ; 阿斯特丽德_秩序神殿 [阿斯特丽德_秩序神殿] |
| SuoYaoTowerAfterBattle | map 14 region 57 (Demonbind Tower) | also condition 4230 = story SuoYaoTowerEnd played | 茗_锁妖塔 [茗_锁妖塔] |
| WaterShrineAfterBattle | map 13 region 47 (Aquorigin Shrine) | only if not yet played (IsStoryState guard) | 未央_源水大社 [未央_源水大社] |
| AfterSubmitSeaTears | no map/region condition in graph (not auto-started by a region; trigger not client-visible [U]) |  | 花山铃_初见 [花山铃_初见] ; 灯笼鬼_引路2 [灯笼鬼_引路2] |
| Armageddon | map 17 region 103 (Regal Lair) |  | 格鲁德_君临之巢 [格鲁德_君临之巢] ; 阿斯特丽德_君临之巢 [阿斯特丽德_君临之巢] ; 伊丝娜_君临之巢 [伊丝娜_君临之巢] ; 维迦尔_复活 [维迦尔_复活] ; 芙蕾雅_复活 [芙蕾雅_复活] ; 西尔维娅 |
| EnterUndergroundFactory | map 42171 region 0 (Underground Factory I) |  |  |
| SuiMoGuideToTongTianTower | no map/region condition in graph (not auto-started by a region; trigger not client-visible [U]) |  | 岁末_神龙 [岁末_神龙] ; 惠_神龙 [惠_神龙] ; 茗_神龙 [茗_神龙] |
| SuiMoReturn | map 14 region 73 (Loong's Perch) | also condition 4198 = story DragonDescend played |  |

Unresolved: **AfterSubmitSeaTears** and **SuiMoGuideToTongTianTower** have no start condition in their graph and are referenced by no other graph, table row or dialog option: they are started from outside the client data (server or code) [U]. **EnterUndergroundFactory** starts on map 42171 (Underground Factory I, a non-world map) region 0 with no further condition, not on a world map. **Armageddon** starts in 17:103 with a CompositeOr condition whose ids were not read; its six `AfterArmageddon-*` follow-up graphs query its play count. BellTowerAfterBattle starts in 19:1 with no extra condition.

### How regions really open (client code, V unless noted)
- **Walking:** the client cuts any move path at the first region where `MapUtils.IsMapRegionBlocked` is true = `AccessibleConditionId` not met (or `ForbidExplore`); it then plays `NotAccessibleMapTalkId` (e.g. `1203Stop`). So **a Branch or any condition-free region is not blocked at all: you can walk into it from an adjacent region.** `LimitLevel` does not stop walking (`MapRegionAccessibleHandler`, `TryCalcMapMovePathClipsIndex`). `AdjacentRegions` is only used for path search to the nearest teleport entry (`EntityHandler.FindRegionNearEntry`).
- **Region states:** Private (entered, solo area) vs Public (activated: required for the Explore button, `WorldExploreBtn`, and for waypoints/teleports in it). UI states (`MapRegionDescHelper`): Public / Private no limit / Private limit not met / Private limit met. `LimitLevel`, `LimitServerRank` and release time are the "limit"; with the limit met the region can be activated. **What triggers Private to Public is set server-side (`SetMapRegionStatus`), not visible in client code (U);** `kAllRegionActivedProgressValue = 100` shows that "all regions activated" adds 100 points to map progress.
- **Rank suppression waiver:** `IsPlayerLimited` ignores the level limit when your rank beats the region's rank, but `CalcRankSuppression` returns 0 for any player below `GameSettings.SuppressUnlockRank` = **Gold1**, so for Bronze1 the level limits always apply. (Region `SubRank` vs yours also matters for combat suppression from Gold1 up.)

### Raw bytes of TbConditionInfo (how the And/Or was read)
`conditions.g` is a TextAsset in Config bundle `6a53196f...` (452 tables there, Luban binary, not msgpack). Layout: varint row count 4516 (`91 a4`), then rows: ClassId varint, type id as `F0` + 4 bytes **big-endian** (And -2028226293, Or -1270231663 = the `__ID__` constants in the decompiled classes), `00 01`, count, ids. Details in the docstring of `scripts\condition_raw.py` (run: `python scripts\condition_raw.py apk_pull\split_UnityDataAssetPack.apk data`, writes `data\entities\composite_types.json`, which `region_requirements.py` reads). All 404 composite rows matched, no misses. The same file could give the exact type of every other condition row if needed.

## What it takes to beat a region
- **Power.** `CombatRatingLevelValues` has 4 tiers; the client's recommended value is index `GameSettings.RecommendCombatRatingIndex` = 2 (V). `FastStageCombatRating` = the 4th tier = rating needed for fast clear/mop-up (V: equals the last tier in all rows checked). Examples: 12:3 recommended 65,500, fast 75,500; 12:9 102,500 / 118,000; 12:18 130,500 / 150,000. No table says a rating is *required* to open a region (only recommended); `StrengthDisplayType=CombatRating` only controls what the UI shows (V from client enum use; the in-game enforcement U).
- **Progress.** Entity `Progress` points (TbEntityExtendParameterInfo): public/standard monsters, taps (8011/8012/8021/8026), boxes and touch objects 10, elites/steles/caves 20, bosses 50 (5005, 5006, 5028) or 100 (5007-5009, 5017); 206 classes have 0. `progress_total` in the CSV is the sum over all placements in the region (`progress_respawning` = part from public mobs 5011 and taps; those respawn so they are not one-off). Regions carry 300-570 points; region "100%" = all of the region's progress entities done. **Whether the client's per-region max (`MapInfoWrap.MaxRegionProgressDict`, precomputed in the map data) equals my sum is unverified (U)**; I could not locate that precomputed dictionary.
- **Bosses.** Boss placements per region (stage id, monsters) are in the CSV `bosses` column; stages are scaled by region level (`LevelTypeInPrivateMap=RegionLevel`), so stage `Level` in `TbStageInfo` is a dummy 1.0. Explore bosses (`TbStagePartInfoMapExploreBoss`, 49 rows, 3600 s timer) are bounty-style spawns by NPC id and `CheckStageId`; their regions come from `TbStageMapLocationInfo` (these list where a stage's drops/location apply, e.g. stage 1095 -> regions 31 and 56 of map 11).
- **Region tasks** (`TbMapRegionTaskInfo`, 27 rows) exist only on maps 21 and 23 (condition ids 4458-4491, 4509-4552, each +10 progress): none on maps 10-19.

## Gates and keys (V from CostItems + placements)
Gate classes with `CostItems` and where they sit (counts in the world maps): Vine 8628 (key 321 Withering Potion; map 11: 5, 12: 3, 13: 2, 14: 1), Boulder 8629 (322 Magic Drill; 11: 3, 12: 5, 13: 3, 14: 1, 17: 2, 19: 2), 8630 (323 Water Mine), Key door 8638 (320 Gateway Key; maps 11-23 except 16), bridge locks 8641/8649 (324 Cloud Jade 14/17; 327 Brick Switch 19), Chaos crystal 8646 (326 Purifying Hammer, 17: 5), rank gate 8652 (2230 Giant Clockwork, 19: 1), ice/fire roadblocks 8657/8658 (328/329 on 21), 8663/8664 (318/317 on 23), puzzle terminals 6501/6502 (325 Golden Beetle), altars 6693/6697-6699 (2215/2200/2202/2207, map 14), stele 6168 (2243-2248 gems, map 23). `TbMapEntityLockInfo` has only 4 rows (the three I read, 8366, 6705, 8397, have `LockedEntityClassId -1` and `IsIgnoreClick`; no unlock rule) (V). `LoEntityLockComponent` appears on some placements as `[0,""]` (no lock id set).
**None of these gates is on the main path**: no Main region's open condition references a key item; the gates guard optional chests/branches inside regions (`gates` column lists them per region: e.g. 11:19, 11:36, 11:45 key doors; 11:47, 11:66-69, 11:74 vines; 11:70-72 boulders; 11:21/30/39/57/61/66/73 puzzle terminals).
Key sources (`item_flows`; the CSV/JSON `key_items` lists all): **Gateway Key 320** = shop (`TbShopGoodsInfo` 17 rows), battle pass, wheel, reward rule 106, and **two fixed placements that give 1 key: object 8210 in 11:37 and 8213 in 12:56**. Withering Potion 321, Magic Drill 322, Water Mine 323, Cloud Jade 324, Purifying Hammer 326, Brick Switch 327, Flame/Frost Hammer 328/329, 317/318: shop goods and paid gift packs only (no map source in tables). Golden Beetle 325: battle pass, reward rule 50019 (249 rows), shop, `TbGameSettings`. Frostflame Key 319: season sign-in. 2200/2207 reward rules 780/783; 2202/2215/2230: fixed rewards 49/69/82. 2243-2245 lucky gacha.

## Frontier now (level 42, Bronze1): map 11 nearly done, map 12 next
Main regions only; "gap" = `LimitLevel` minus 42. Full list per region: `data\entities\region_requirements.csv`.
Frontier for player level 42, rank Bronze1. Main regions of maps 11 and 12 (generated by region_requirements.py).

| map:region | lvl | rank | player level gap | opens when | rec. combat rating | progress pts | bosses / gates |
|---|---|---|---|---|---|---|---|
| 11:0 | 10 | Blackiron1 | ok | none in table  |  | 470 |   |
| 11:2 | 12 | Blackiron1 | ok | map 11 region 0 progress >= 100%  | 8500 | 430 |   |
| 11:6 | 14 | Blackiron1 | ok | story 'SenSenThanks' played >=1 (set by: Touch NPC '森森_月影之森' in region 5 needs stage 101 cleared >= (MapDemonBattle) ) | 12000 | 390 |   |
| 11:8 | 16 | Blackiron1 | ok | Main region with no condition in table; opens by adjacency/level rule not in tables [U] | 13600 | 310 |   |
| 11:10 | 19 | Blackiron1 | ok | Main region with no condition in table; opens by adjacency/level rule not in tables [U] |  | 80 |   |
| 11:12 | 18 | Blackiron1 | ok | story 'OldManAlways2' played >=1 (set by: Function NPC 'None') | 14800 | 520 |   |
| 11:15 | 20 | Blackiron2 | ok | story 'CureWorldTree' played >=1 (set by: Touch NPC '森森_世界树' in region 16) |  | 420 |   |
| 11:20 | 22 | Blackiron2 | ok | player level >= 20  | 23600 | 520 |   |
| 11:25 | 24 | Blackiron2 | ok | player level >= 20  | 27000 | 400 |   |
| 11:27 | 26 | Blackiron2 | ok | map 11 region 25 progress >= 100% AND player level >= 22  | 30000 | 420 |   |
| 11:29 | 28 | Blackiron2 | ok | player level >= 24  | 34000 | 400 |   |
| 11:32 | 30 | Blackiron2 | ok | map 11 region 29 progress >= 100% AND player level >= 26  | 37000 | 470 |   |
| 11:38 | 30 | Blackiron3 | ok | Main region with no condition in table; opens by adjacency/level rule not in tables [U] |  | 540 |   |
| 11:42 | 32 | Blackiron3 | ok | story 'GriffonEndStory' played >=1 (set by: no TbMapTalkInfo row; trigger is a stage/script event [U] (9 dialog lines in TbDialogInfo)) | 43000 | 430 |   |
| 11:44 | 34 | Blackiron3 | ok | player level >= 30  | 46500 | 480 |   |
| 11:50 | 36 | Blackiron3 | ok | map 11 region 44 progress >= 100% AND player level >= 32  | 52000 | 430 |   |
| 11:52 | 38 | Blackiron3 | ok | player level >= 34  | 54500 | 500 |   |
| 11:54 | 40 | Blackiron3 | ok | player level >= 36  | 58500 | 440 |   |
| 11:56 | 40 | Bronze1 | ok | Main region with no condition in table; opens by adjacency/level rule not in tables [U] |  | 80 |   |
| 12:0 | 40 | Bronze1 | ok | player level >= 36  |  | 450 |   |
| 12:3 | 42 | Bronze1 | ok | map 12 region 1 progress >= 100% AND player level >= 38  | 65500 | 480 |   |
| 12:5 | 44 | Bronze1 | ok | map 12 region 4 progress >= 100% AND player level >= 40  | 93500 | 500 |   |
| 12:9 | 46 | Bronze1 | ok | player level >= 42  | 102500 | 500 |   |
| 12:12 | 48 | Bronze1 | +2 | player level >= 44  | 107000 | 530 |   |
| 12:17 | 48 | Bronze1 | ok | Main region with no condition in table; opens by adjacency/level rule not in tables [U] |  | 80 |   |
| 12:18 | 50 | Bronze1 | +4 | story 'FirstMeetNina' played >=1 (set by: Touch NPC '妮娜_日常' in region 17) AND player level >= 46  | 130500 | 490 |   |
| 12:27 | 50 | Bronze2 | ok | map 12 region 18 progress >= 100%  |  | 500 |   |
| 12:29 | 52 | Bronze2 | +6 | map 12 region 27 progress >= 100% AND player level >= 48  | 156000 | 530 |   |
| 12:33 | 54 | Bronze2 | +8 | story 'MountLiftAfterBattle' status End (set by: Touch NPC '梅克娜_魔能邃渊' in region 32 needs (story 'MountLiftBeforeBattle' played >=1 (set by: Touch NPC '梅克娜_魔能邃渊' in region 32 needs story 'MountLiftAfterBattle' <=) ALL/ANY? stage 10 | 170500 | 550 |   |
| 12:37 | 56 | Bronze2 | +10 | map 12 region 33 progress >= 100% AND player level >= 52  | 187000 | 520 |   |
| 12:39 | 58 | Bronze2 | +12 | map 12 region 37 progress >= 100% AND player level >= 54  | 195000 | 440 |   |
| 12:42 | 60 | Bronze2 | +14 | player level >= 56  | 218500 | 490 |   |
| 12:55 | 60 | Bronze3 | ok | Main region with no condition in table; opens by adjacency/level rule not in tables [U] |  | 450 |   |
| 12:57 | 62 | Bronze3 | +16 | map 12 region 55 progress >= 100% AND player level >= 58  | 242000 | 470 |   |
| 12:59 | 64 | Bronze3 | +18 | player level >= 60  | 254000 | 380 |   |
| 12:69 | 66 | Bronze3 | +20 | story 'PhoenixFinish' played >=1 (set by: no TbMapTalkInfo row; trigger is a stage/script event [U] (11 dialog lines in TbDialogInfo)) AND player level >= 62  | 270000 | 450 |   |
| 12:72 | 68 | Bronze3 | +22 | player level >= 64  | 279500 | 460 |   |
| 12:74 | 70 | Bronze3 | +24 | player level >= 66  | 292500 | 570 |   |
| 12:77 | 70 | Silver1 | ok | Main region with no condition in table; opens by adjacency/level rule not in tables [U] |  | 80 |   |

### Reading the frontier
- **Map 11:** every remaining Main region is open at level 42 (highest gate 36, `11:54`). The ones with stories are not level-gated: 11:6 SenSenThanks (touch the NPC in region 5), 11:12 OldManAlways2 (script NPC), 11:15 CureWorldTree (NPC in 11:16), 11:42 GriffonEndStory (played after the Storm Griffin fight, 11:40; U for the exact trigger). 11:56 (Bronze1, 80 pts) is the boundary region with no condition.
- **Map 12 at level 42:** open now: 12:0 (36), 12:3 (38; needs 12:1 at 100%), 12:5 (40; needs 12:4 at 100%), 12:9 (42), 12:17. **Next level gates: 12:12 needs level 44; 12:18 needs level 46 + FirstMeetNina (touch Nina in 12:17); 12:27 needs 12:18 at 100%; 12:29 needs 12:27 at 100% and level 48; 12:33 needs level 50 + MountLiftAfterBattle + stage 102 (6 levels beyond 42 + a fight), 12:37 level 52 + clear 12:33.** Bronze2 regions start at 12:27.
- Recommended combat rating rises fast: 12:3 65,500, 12:9 102,500, 12:18 130,500, 12:29 156,000 (fast clear 179,500). Tables list it as a recommendation only (U whether the game enforces it).

## Map colours (`world_map.html`)
Colour selector at the top. **Region level** (default): hue from blue (lowest level on that map) to red (highest), higher level slightly lighter; the legend shows the map's range. **What opens it**: grey = no condition (branches and free regions), green = level limit only, yellow = needs a previous region cleared to 100%, orange = needs a story flag, red = story flag plus a clear. White lines connect adjacent regions; numbers are region ids; hover for the full text.

## Gaps (unresolved)
1. (Resolved) composite And/Or: AND for the 16 composites used by world-map regions (7010 on a season map is Or). Still U only for the 7 inline composites inside `TbMapTalkInfo` conditions.
2. Branch and condition-free Main regions are walkable (resolved above); what **activates** a region (Private to Public) is server-side (U); how a map opens the next map (portals) not traced.
3. Two story keys (AfterSubmitSeaTears, SuiMoGuideToTongTianTower) have no client-visible trigger; Armageddon's composite condition ids unread.
4. Region max progress: my sum of entity `Progress` vs the client's precomputed `MaxRegionProgressDict`; whether public-mob/tap progress counts (the CSV gives both totals).
5. Server rank / release-time dates (map 16 rank gate; no world region uses release time).
6. Whether recommended combat rating is enforced anywhere (only displayed).
7. Season maps 422xx and the 17 Tag/activity conditions there: not processed.
8. Region names in game text are not decoded (ids only).

## Key items: where they come from (checked 2026-12-21, for the map redesign)
- Gate objects are placed entities with map x,y (`entities.db` placement): Gateway Key gates (class 8638) 37 on maps 11-23; Boulder Blockade (8629, Magic Drill) 16; Vine Blockade (8628, Withering Potion) 11; Water Mine gates (8630) 15; Chaos Crystal (8646, Purifying Hammer) 5, all on Aethyris (17); Cloud Jade buildings (8641) 10; puzzle terminals (6501/6502) 128 + 149, most in dungeon maps 41xxx/42xxx. [V]
- Overworld pickups: only the Gateway Key has placed pickups, 2 of them: map 11 instance 37 (class 8210) and map 12 instance 56 (class 8213, generic pickup classes whose item is set per instance). No other key item lies on the overworld in the decoded data. [V; per-instance pickups of other generic classes not exhaustively checked]
- Shops: Gateway Key, Withering Potion, Magic Drill, Water Mine 3,000 region currency each (Abundance Leaf 11 / Alloy Gear 12 / Shimmer Scale 13 by region shop); Golden Beetle 50 Dawnium plus battle pass and many reward pools; Gateway Key also battle pass, wheel and reward pools; Magic Drill also the dig-sand gacha. Others (Cloud Jade, Purifying Hammer, hammers) shop and paid packs only. [V]
