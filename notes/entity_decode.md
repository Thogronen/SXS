# Entity component decode (per-entity data from the asset pack)

Status key: **table-verified** = read from decoded data/decompiled C# in this pass; **unresolved** = not explained by any client data.

## What was decoded
The Config YooAsset package (in `apk_pull\split_UnityDataAssetPack.apk`, `assets/yoo/Config/*.bundle`, UnityFS, **not encrypted**, UnityPy reads them) holds the entity data as TextAssets in three bundles (hashes from `data/manifests/PackageManifest_Config_*`):
| bundle | file | content |
|---|---|---|
| `cb57a5f2...` (config_ec) | `World*_partN.g`, `Action*`, `Fight*`, `map_<mapId>.g`, `ecentity_catalog`, `index` | entity **class** component data + per-map **placements** |
| `3c570584...` (maprootentitylite) | `<mapId>.g` (373) | map root lite data (grid/regions; not decoded further) |
| `4adbf59a...` (mapregionactiveunlockposinfo) | `<mapId>.g` (210) | region unlock grid cells (not decoded further) |

Decoded outputs (all in `data\entities\`, regenerable, do not commit):
- `entities.jsonl` (866 entity classes, 73.8k components; 11% of component payloads are still `{"_raw": hex}` because their msgpack layout was not matched). Per line: `id`, `file`, `in_catalog`, `comps{ComponentName: msgpack-decoded Info}`. Component layouts are the `*ComponentInfo` classes in `decompiled\src_Console\Common\` (`[Key(n)]` = array index).
- `map_instances.jsonl` (51,860 placements in all maps): `map, inst, class (EntityClassId), name (zh), pos, comps{LoXxxComponent}`. Per-placement overrides: `LoStageBehStageComponent` = `[[StageIds],[LevelAdds]]` (this is where a monster's stage comes from), `LoStageResultAwardComponent`, `LoStageResultAwardItemComponent` (direct item grants, e.g. fixed objects 8210-8214 give equipment/Stellatie), `LoLevelComponent`.
- `entity_rewards.csv` (also table `entity_rewards`): every class/placement award rule expanded to items (rule, condition, item, prob, count, `mult`, roll range). `mult=subrank:6` = count x `TbLevelNumber[6][(int)SubRank]` (Norank int 1, Blackiron1 2, Bronze1 5, Gold1 11, Saint1 14).
- `entities.db`: the same three as SQLite (`entity_class`, `placement`, `entity_rewards`). Query with `python scripts\q.py` style SQL via sqlite3 (q.py points at sxs.db; use `sqlite3.connect('data/entities/entities.db')`). Do not open the jsonl/csv in an editor (30 MB, 10 MB).

**Important: only files listed in `ecentity_catalog` are live.** `WorldTap`, `WorldTouch`, `WorldLock`, `WorldEntry`, `WorldSecretArea`, `WorldExploreBoss`, `WorldMonsterParty`, `WorldBonus_part9`, `WorldBuilding_part6`, `WorldGamePlay_part6`, `WorldMapCharacter_part5` are NOT in the catalog (legacy duplicates; `in_catalog=false`). E.g. the old `WorldTap` 8011 has no `AdditionPropType`, the catalog `WorldBonus_part1` 8011 has 29. The earlier `scripts\entity_awards.py` read the legacy files by mistake; use `entity_decode.py` output instead.

## Rerun
```
python scripts\entity_decode.py apk_pull\split_UnityDataAssetPack.apk work\cfg data\entities   # extracts 3 bundles to work\cfg (skipped if present), writes entities.jsonl
python scripts\entity_maps.py work\cfg data\entities                                           # map_instances.jsonl
python scripts\entity_rewards.py data                                                          # entity_rewards.csv (needs sxs.db)
python scripts\entity_db.py data                                                               # entities.db
```
`work\cfg` (43 MB) can be deleted; it is recreated from the apk.

## Answers
**1. Public monster 5011 kill (table-verified mechanics, one number unresolved).**
- Entity 5011 (`公共区域-小怪`, 747 placements; stamina 5 via `TbEntityExtendParameterInfo.CostItems`) has no award component. Its reward is the **stage** set per placement (`LoStageBehStageComponent`): 121 distinct stage ids (5001-51xx...). Every one of them has `TbStageInfo.Awards=[82,6]`, `AwardUsePlayerLevelAndSubRank=1`, `MonsterAwardGroupId=1`.
- Rule 82 = map-currency items with count 0 (pays nothing). **Rule 6 = 150 Battle Essence x `TbLevelNumber[6][SubRank]`** (Bronze1 3.35 -> 502). Drops: monster group 1 rule 911/912/..., 35% chance of one 43xxx item (e.g. stage 5004: 43003 at 30.1%, 43004 at 4.9%). Stage waves are `[[3204,3204]]` (two monsters) but awards are per stage, not per monster.
- **New mechanism found:** class 5011's `StageBehStageComponent` has `AdditionPropType = 29 = TiliCostEntityAwardAddPercent` (all other monsters have 0). So the server multiplies the kill reward by (1 + the player's TiliCostEntityAwardAddPercent). In tables that stat appears only as event rows `TbOutputAdditionInfo` 201 (Test) and 4014 (Spring festival, activity 217), +10000 = +100% each. Same flag (29) is on the **small taps 8011/8021/8026** (catalog), not on the big taps.
- So the formula is 150 x rank mult x (1 + P). Measured 3,190 / 502.5 = 6.35, i.e. P = +535%. **Unresolved:** no table value gives +535% (only +100% rows exist); source of P is server-side (events, privileges, treasures?). The game shows the live value on the Output Addition detail button (`OutputAdditionDetailButton`, line "+X%" per prop type): checking it in-game would settle it. Note the same P should also inflate the small-tap payouts if it were ~535%; your measured gold 4,050 / iron 407 match P = 0 (12 x 100 x 3.35 = 4,020; 12 x 10 x 3.35 = 402). So P is not multiplying taps the way it does kills, or applies differently: the 6.35x gap remains **unresolved** (and the cleanest test is one kill after reading the Output Addition panel).

**2. Taps (table-verified).** Catalog class awards: small taps pay `count x U(roll) x TbLevelNumber[6][SubRank]`:
| class | stamina | rule | per tap at mult 1 | at Bronze1 (3.35) |
|---|---|---|---|---|
| 8011 gold (pub) | 5 | 115 | 12 x U(80,120) Rolla = 1,200 | 4,020 |
| 8021 iron (pub) | 5 | 183 | 12 x U(8,12) Raw Ore = 120 | 402 |
| 8026 **sand** (pub) | 5 | 194 | 10 x U(8,12) Chrono Sand (41400) = 100 | **335** |
| 8012 gold big | none in table | 117 | 24 x U(80,120) = 2,400 | 8,040 |
| 8022 iron big | none | 184 | 24 x U(8,12) = 240 | 804 |
| 8027 sand big | none | 195 | 20 x U(8,12) = 200 | 670 |
The 5xxxx item in the rules is a placeholder; `TbRandomRewardInfo` 50000 (Rolla 80-120), 50029 (Raw Ore 8-12), 50045 (Chrono Sand 8-12). Sand tap 8026 = **10 rolls of 8-12 sand = ~335 at Bronze1** (range ~268-402 at 3.35), 203 placements. Small taps carry `AdditionPropType=29` like the kill (see above), big taps 0. **Big taps** ("Grand" mines 8012/8022/8027) are limited by `TbMapPeriodicityInteractionInfo` group 16 = **50 interactions per week per player** (`IsIgnoreOwner=1`), and have no stamina cost in `CostItems`. They are only 3-5 placements each, so check whether they are reachable. Other limited entities: 8024 refined-stone node 4/day, 8006 gem node 5/day, per-day caps from `TbMapPeriodicityInteractionInfo` groups 11:4, 12:5, 13:20, 14:10, 15:5 (plants 8034/8036/8037 use 13/14/15).

**3. The 17 idle treasures: entity data adds no source.** No entity class or placement (award rules, direct items, stages, pools) references any of the 17 treasure ids or their 63xxx shards; the only treasure-type items entity chests give are 61925 and 61927 (XL chest 8203, not in your list). The existing ledger (`item_flows`) sources stand: chest rows give 61010, 61011, 61110, 61219, 61310, 61319 (TbChestInfo 6870-6875) and shards 63210/63410 (chest 6880); shop 5100/5101 sell 61210/61410. **Still no source anywhere in client data** for 61021, 61111, 61119, 61218, 61220, 61221, 61311, 61411, 61418 (and their shards): they must come from server-side grants, events or gacha not visible in tables or entities. Status: unresolved.

**4. Stamina costs / multipliers in components.** Costs are only in `TbEntityExtendParameterInfo` (5 stamina: 5011, 8011, 8021, 8026); components add no stamina cost. Gates/keys cost 1 key item each (8628 vine 321, 8629 boulder 322, 8638 key door 320 ...). The only multiplier found in components is the `AdditionPropType` above (29 on the monster and small taps). No yield multiplier is stored per placement (`LoLevelComponent` is a level, awards use the player's rank).

**5. Daily-planning items.** (a) the weekly 50-tap cap on big mines; (b) daily caps on gem/plant nodes (list above); (c) all entities pay by the **player's** rank multiplier (`AwardUsePlayerLevelAndSubRank`), so a rank promotion scales every kill/tap; (d) 5011 has 747 placements, taps 8011/8021/8026 about 550, so supply is not the limit, stamina is; (e) fixed objects 8210-8214 (white/blue/purple/orange/gold) grant specific items per placement (e.g. 359 purple objects give item 115, 553 orange give Stellatie 110): see `entity_rewards.csv` source `map_item`.

## Open gaps
- The +535% on kills (item 1 above). Test: read the in-game Output Addition panel before a kill; one more kill after changing nothing.
- 11% of component payloads are `_raw` (unmatched layouts); `maprootentitylite` and unlock-grid bundles and `Fight*` monster files (stats, skills) not decoded.
- 9 of the 17 treasures have no client-visible source.
- Whether big taps are reachable and their per-tap stamina (none in tables).

## Fight monster files (second pass)
`python scripts\entity_fight.py work\cfg data\entities` writes `data\entities\fight_entities.jsonl` (8,232 entities: 7,356 FightSkill, 402 FightMonster, 256 FightStage, 99 FightNpc, 40 FightPet, others).
- **They contain no economy data.** FightMonster components are battle-engine scaffolding: grid mover, round/status agents, AI hooks (all payloads null), a gameplay tag on 27, form switchers on 4, summon on 29. No stats, drops, rewards, stamina or levels. Monster stats, skills and rewards come from the tables (`TbStageInfo`, `TbMonsterRewardInfo`, rule tables), which the earlier work already used. FightStage holds the grid/spawner config per battle (256 stages, game ids like `game_100`); FightSkill holds hit/status definitions (not planning-relevant).
- So the only kill-value data in the pack is the stage/monster reward chain below.

### Kill value per entity class (base Battle Essence before rank multiplier, table-verified)
Per placement stage: stage `Awards` plus the sum over the wave's monsters of `TbMonsterRewardInfo` rules. Multiply by `TbLevelNumber[6][SubRank]` (Bronze1 3.35) and, for 5011 only, by (1 + `TiliCostEntityAwardAddPercent`).
| class | what | placements | base BE per kill | at 3.35 |
|---|---|---|---|---|
| 5001 Minion | private/new-area minion fight | 8,577 | 8 per distinct monster (16 if both monsters of a duplicated wave pay; 275 stages 0) | 27 to 54 |
| 5003 Elite | new-area elite | 1,910 | 24 | 80 |
| 5005 Boss | new-area boss | 145 | 40 | 134 |
| 8601 camp | camp fights, varies by monsters | 1,248+ | 8 to 88 (mostly 16 or 40, 64) | 54 to 295 |
| 5012/5013/5014 chest monsters | gold/silver/iron | 16/52/28 | 24 | 80 |
| 5110 Encounter | tree-amber fights | 14 | 40 to 64 (+48 stage rule) | 134 to 214 |
| **6320/6321 Dread Hollow, Chaos Cradle** | monster caves | 19/5 | **750** (rule 530) | 2,513 |
| 5011 public monster | respawning public-area mob | 747 | 150 | 502 (x(1+P)) |
| 7016 hide-and-seek event mob | event map | 686 | 150 | 502 |
**Assumption recorded (from you): kills count only in new areas, not the respawning mobs in cleared areas.** Under that rule the public monster 5011 (and 7016) drop out of the plan, and the new-area values are the 5001/5003/5005/camp rows, plus the monster caves. None of them gives 3,190 at a table multiplier: the nearest is a cave stage, 750 x 4.15 = 3,113 (needs rank multiplier index 6, i.e. Bronze2) or 750 x 4.25 (not a table value). So the 3,190 measurement is still **unresolved**; the useful next check is which entity you killed (a cave at 5 stamina would fit the size), and your exact rank. Per-class values are queryable: `select class_id,name,rule,count from entity_rewards where item_id='42200'` in `entities.db`.

## Update: user kill measurements
User killed a wolf in Verdantglade area 1 (502) and a spider in Seaside Forest (504), both respawning public mobs (class 5011). Table: 150 x 3.35 = 502.5, so the table is right and the +535% extra-bonus idea above is refuted for 5011 (504 is +0.3%, probably a tiny addition or rounding, unexplained but negligible). The earlier 3,190 therefore came from something other than a 5011 mob (a monster cave at 750 base x ~4.25, or an event/other kill) and is still unidentified.

## Follow-up
Region graph, supply per map, stamina ranking, caps and the treasure recheck are in `entity_regions.md` (scripts `entity_regions.py`, `entity_map_html.py`, `entity_caps.py`).
