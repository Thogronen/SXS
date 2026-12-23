# Wiki visibility register (2026-12-23)

Register: `data\wiki_visibility.csv` (table, field, basis, evidence, game_screen). Data: `data\sxs.db`, game version 173_157356 (version as recorded in `notes\wiki_plan.md`). Covers all 636 `Tb` tables and their 4,645 columns. Our own analysis tables (`item_flows`, `unlock_gates`, …) are not listed: they take the basis of the source table.

## How it was decided, and how far to trust it
- Evidence is a scan of `decompiled\`: which screen class reads the column, with file and line. Most rows are **automatic**; the main tables got a hand check, the rest did not.
- `game` = a screen class reads the column (printed, drawn, or a name/cost/reward-like value). It is read from code, **not seen in game**.
- A match on a column name alone is not accepted (it gave false hits, e.g. a player's level read as a gear level). Those rows say "only a same-name match" and are `unsure`.
- `play` = only game logic reads it, or it is a server rule players run into (marked `[inferred]`).
- A table row (`field = *`) does not override its field rows. **The export should use the field row.**
- Row-level exclusions (reward pools, monster-skill items, `DNT`, test) are listed as `TbItemInfo (rows: …)`; blank English names are `unsure`.

## Counts
| basis | tables | field rows |
|---|---|---|
| game | 330 | 766 |
| play | 190 | 1,895 |
| rough | 41 | 247 |
| hidden | 58 | 1,129 |
| unsure | 17 | 614 |

Field rows include the extra rows described above (split and row-level rules), so they add to 4,651. Most `hidden` fields are internal keys, sort orders and art wiring.

## Player-facing screen per main table
| table(s) | screen |
|---|---|
| TbItemInfo | item detail, bag, award pop-ups |
| TbEquipInfo, TbEquipAttribute*, TbEquipSuitInfo, TbGemPartInfo | gear detail, reroll odds dialog, set bonuses, gem merge |
| TbTreasureInfo, TbTreasureSuitInfo | relic detail (stars, shard, set x/y) |
| TbSkillInfo, TbSkillRankInfo | skill/charm detail and promote panel |
| TbPetInfo, TbPetAbility*, TbPetPotentialInfo | Fantomon panels |
| TbNpcInfo, TbNpcFriendship*, TbNpcAdventure* | partner detail, gifts, dispatch |
| TbProfessionBaseInfo | class panel |
| TbMonsterInfo, TbMonsterGroupInfo | monster info, monster stats dialog, skill pop-up |
| TbStageInfo, TbStagePartInfo* | stage and challenge dialogs (Rcmd Power on battle steles) |
| TbMapRegionInfo, TbMapInfo, TbEntityExtendParameterInfo | world map, region panel, map object details |
| TbTaskInfo | quest and commission detail |
| TbCookingInfo | cooking panel |
| TbShopInfo, TbShopGoodsInfo | shop panels |
| TbRewardRuleInfo, TbRandomRewardInfo, TbChestInfo | reward previews and chest "Detail Preview" odds |
| TbTreasureGachaInfo, TbGachaInfo | prayer and summon panels |

The wiki plan still says payment tables are never exported, whatever their basis here.

## Rough range list (publish only as "between X and Y", labelled approximate)
| What | Tables / fields |
|---|---|
| Enemy scaling | TbEntityProp `PropFactors` (monster rows) and group-level factors, TbEntityPropGroupLevelInfo, TbRolePropGroupInfo, TbSummonMonster*, TbSummonRankAdditiveFactor, TbLevelPropDefaultValue, TbNpcTemplateInfo, TbBattleRoyaleMonster*, TbActivityDomainBossPropCorrectionInfo, TbMonsterSpecialPropTypeInfo, TbMonsterHpPliesInfo |
| Rank, level and Power gap penalties | TbFightRankOffsetDamageInfo, TbFightLevelOffsetDamageInfo, TbFightCombatRatingSuppressionInfo, TbDemonBattlefieldFightRankOffsetDamageInfo, TbScoreLevelGroupInfo |
| Enemy behaviour | TbMonsterInfo `AiType`, `CDChangeAtStart`; TbSkillInfo AI priority and random skill weights |
| Drop and roll weights with no odds screen | TbRewardRuleInfo / TbRandomRewardInfo weights, TbShopGoodsInfo `Weight`, gear substat weights, TbRandomAwardGuaranteeInfo |
| Other server rules | shop price-off, auction price steps, matchmaking, random home rewards, map spawn rules |

"Rough" here means **no screen prints the number**. Two cases need care:
- A monster skill's value **at that monster's level** is printed in its pop-up (code), so that single number can be `game`; the scaling rule behind it stays rough.
- Where a chest or gacha has a "Detail Preview", its odds are `game` even though the same weight column is rough for other pools.

## Unsure (614 field rows, 17 whole tables)
Columns that no screen was found reading. The largest groups are events (103), world map (95), event minigames (54), dialogue and mail (40), payments (33), challenge modes (38) and rank/level (31). Filter the CSV on `unsure`. Until checked, **treat as not publishable**, except names, which the site already shows from the item table.

Whole tables: ActivityLinkagePuzzleTaskImage, ActivityLite*, ActivityMinigameCharacterCollision, ActivityRandomBoss*, CharacterCollision*, GridEntityPenGroup, LuckyTemplate, MinigameNumberLink, PcPayVoucher, QuickBuyLimitGroup (all `…Info`). Mostly events and internal data.

## Checklist: things to look at in game (12)
No personal numbers needed, only whether the game shows it.
1. **Monster stats:** tap a map monster and open its stats. Are HP, ATK and the other stats listed?
2. **Monster skill pop-up:** do the descriptions show actual percentages or damage values?
3. **Monster title:** is there a type or title line besides the name? (`CustomTypeName`)
4. **Gear set:** does a set piece show the set's name, or only the bonuses?
5. **Island prayer:** what title and subtitle does the prayer screen show on each island you can open?
6. **Shop refresh:** does the refresh button show its cost and currency?
7. **Commission or quest detail:** is there a time limit, and does it name who to accept from or hand in to?
8. **Dish:** does the cooking panel say how many dishes one cook makes?
9. **Item detail:** for a use item (e.g. a stamina item), is the effect amount printed?
10. **Chest or prayer "Detail Preview":** which chests and banners have it? Those are the ones whose odds we may publish exactly.
11. **Skill promote panel:** is a "score" or rating shown for a skill rank?
12. **Map region:** besides Rcmd Power, is a second "fast clear" Power shown anywhere?
