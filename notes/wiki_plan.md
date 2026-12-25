# Wiki data plan (2026-12-23)

Data plan. The relic slice of the export is built (`scripts\wiki_export.py`); no pages yet. **All numbers are from `data\sxs.db`, game version 173_157356** (switched earlier today, PL042), measured with `q.py`. The wiki is the "owl" page in `scripts\hub_design\PLAN.md`: search first, plain layout; every other hub page links into it.

## 0. The short version
- The site should read **one export** (entities + relations), never game tables.
- Names and ids are in good shape. **Sources are not**: 40% of the 10,603 holdable rows have no source in `item_flows` (pools and monster skills left out; this includes unreleased rows).
- Part of that gap was our scanner, not the game. Adding two skipped lists took relics with no source from 817 to 19 (done 12-23). Adding the gear shard merge took gear with no source from 1,285 to 585 (done 12-23).
- Gear, gems and relic shards are still mostly unsourced. Those pages must say "source not known", not "none".

## Rule first: what players could never see is not shown (user, 2026-12-23)
The site shows the data. What no player would ever see is flagged and either left out or given only as a rough range. Section 4a says how.

## 1. Entity types
Key = stable wiki id (section 3.2). "Name" = where the player-facing English comes from. `data\game_names.csv` holds **labels only** (class, rank, element, stat, slot, item type, quality), no entity names.

| Type | Count | Source tables (key) | Name | Icon (`data\icons\`) | Hub page |
|---|---|---|---|---|---|
| Item (any holdable) | 10,603 | TbItemInfo (ClassId) | `Name_en` | `items\<id>` | Inventory, Wiki |
| Currency | 88 | TbItemInfo, money and token types | `Name_en` | `items\` | Ledger, Wiki |
| Gear piece | 1,421 | TbEquipInfo (ClassId = item) | `Name_en` | `equipment\<id>` | Gear |
| Gear set | 73 | TbEquipSuitInfo (SuitId) | `SuitName_en` (10 blank) | none seen | Gear |
| Gem | 360 (240 are dead) | TbGemPartInfo, TbItemInfo | `Name_en` | `items\` | Gear |
| Relic | 1,644 | TbTreasureInfo (ClassId), shard = TreasurePieceId | `Name_en` (265 blank) | `relics\<id>` | Relics |
| Relic set | 393 | TbTreasureSuitInfo (ClassId) | `Name_en` (60 blank) | **none** | Relics |
| Skill and charm (player) | 870 items | TbSkillInfo (ClassId = item) | `Name_en` | `items\` | Skills |
| Pet | 21 | TbPetInfo (ClassId = item) | `Name_en` | `petui\`, `companions\pet_heads` | Pets |
| Companion | 169 rows (which are recruitable: not checked) | TbNpcInfo (Id) | `NameKey` via localisation | `companions\` | Companions |
| Monster | 513 | TbMonsterInfo (Id) | `Memo_en`/`CustomTypeName_en` (a developer memo: **check against the game**) | `monsters\<IconId>` | Wiki, Map |
| Island | 9 named | TbMapInfo (ClassId) | TbTreasureGachaInfo `MainTitle_en` | `minimap\` | Map, Classes |
| Region | 2,281 | TbMapRegionInfo (ClassId + Region) | `data\entities\region_names.json` (built 12-15, before 173) | none | Map |
| Dish / recipe | 123 | TbCookingInfo (Id = item), Materials | item `Name_en` | `items\` | Dishes |
| Shop | 593 | TbShopInfo (Id), TbShopGoodsInfo | **no name column**; kingdom shops via `kingdom_shops.csv` | none | Ledger, Wiki |
| Event | 689 rows | TbActivityInfo (Id + ActivityType) | **not found yet** | `events\` | Season calendar |
| Quest, task, commission | 6,790 | TbTaskInfo (ClassId): 3,309 commissions, 909 main, 162 side | **no name column**; localisation keys not mapped | none | Wiki, Home |
| Class | from `game_names.csv` | TbProfessionBaseInfo | `game_names.csv` | `classes\` | Classes |
| Rank and unlock | 40 ranks, 444 unlock rules | TbPlayerSubRankInfo, TbFunctionLimitInfo, TbConditionInfo | `game_names.csv` | none | Wiki |

Not wiki entities: reward pools (2,340), monster skills (1,496, shown only as text on a monster), minigame tables, chat, mail, payment tables.

## 2. Connections

### 2.1 How solid is "solid"
The database has **no declared foreign keys**. `links` (1,204 rows) is inferred from matching values: 1,162 match fully, 42 at 90-99.9%. 86 of them rest on values only, so a full match can be coincidence with small ids. A relation is "checked" below only if it was tested for orphans for this plan.

### 2.2 Relations a page needs
| Relation | From | Status |
|---|---|---|
| Item sold in shop, for which currency | TbShopGoodsInfo ItemId, Currency | checked, 0 orphans in 5,696 |
| Which shop that offer is in | TbShopInfo FixedGoodsList | **partial**: 2,791 of 5,696 offers are in no fixed list (group lists not traced) |
| Monster drops | TbMonsterRewardInfo, MonsterId to RuleIds to TbRewardRuleInfo | checked, 0 orphans; 357 of 513 monsters have a rule; odds not exported |
| Where a monster lives | entity files (`data\entities\`) | not in the database |
| Region drops relics | TbMapRegionInfo DropItems | checked (483 relics, 0 orphans); in `item_flows` since 12-23 |
| Relic from prayer, by island | TbTreasureGachaInfo ChestGachaItems | checked (1,570, 0 orphans); in `item_flows` since 12-23 |
| Shard unlocks relic | TbTreasureInfo TreasurePieceId | checked |
| Relic set members | TbTreasureSuitInfo Treasures | checked (1,572) |
| Gear set members | TbEquipInfo SuitId | checked (387 pieces, 72 sets). It is a **weighted roll** between sets, so the page says "can roll as" |
| Recipe: ingredients to dish | TbCookingInfo Materials | checked (123 dishes are items) |
| Merge | TbItemMergeInfo | checked (38) |
| Gear made by merging | TbEquipPieceMergeInfo EquipIdList | in `item_flows` since 12-23; only source for 700 of its 783 items (Thor and Destiny shards have no starting source) |
| Chest contents | TbChestInfo to reward rules | scanner; fixed vs random vs filtered differ, keep the distinction |
| Can be auctioned / traded | TbAuctionGoodsInfo, TbTradingPostItemInfo | checked, 0 orphans; not in the ledger |
| Companion friendship item, pet shard | TbNpcInfo, TbPetInfo | checked |
| Task rewards, event rewards, sign-in, pass | many tables | scanner (`item_flows`) |
| What something unlocks / what unlocks it | TbConditionInfo, `unlock_gates.csv` | weak: 329 of 431 gates were "unknown" (audit 12-20) |
| What an item is spent on | `item_flows` cost rows | scanner; upgrade costs better from `upgrade_costs.csv` |
| Where ingredients are gathered | `ingredient_gather_rules.csv` | separate analysis, not in the ledger |

**Missing or server-side:** shop discount rolls, which commission is dealt, drop odds for many pools (promotion items, F101/F102), per-object EXP and most stamina costs, gear drop generation, how relic shards are awarded, PvP results, anything granted by the server only.

### 2.3 Measured coverage
"No source" = no reward, drop or shop row outside pool tables and self-references.

| Group | Rows | No source | English blank | No icon path |
|---|---|---|---|---|
| Currency | 88 | 9 | 11 | 6 |
| Gear | 1,421 | 585 | 198 | 0 |
| Gem | 360 | 320 | 0 (240 are `DNT`) | 0 |
| Relic | 1,644 | 19 | 265 | 0 |
| Relic shard | 1,644 | 1,612 | 265 | 0 |
| Skill and shard | 870 | 0 (68 only through a filtered pool) | 100 | 0 |
| Pet items | 54 | 12 | 0 | 0 |
| Companion items | 262 | 117 | 75 | 116 |
| Cooking | 340 | 27 | 39 | 0 |
| Chest | 756 | 266 | 71 | 11 |
| Material | 190 | 81 | 20 | 21 |
| Other (cosmetics, home, titles, rest) | 2,974 | 1,161 | 478 | 433 |

- **Bag items with a name** (3,123): 1,359 have a ledger source (44%).
- **Ambiguous names:** 626 groups share the same name **and** item type. Pages and links must use ids; search results need quality or rank beside the name.
- **Untranslated:** blank English with Chinese present. After a patch this is partly our pipeline (new English text is a manual step), so it is "not ready", not proof of "unreleased".
- **Icon files:** 1,744 of 10,603 have no `items\<id>.png` (1,226 of those also have no name). Bag items: 359 missing. All 393 relic sets, 245 relics and 22 pieces per gear type lack one. Extraction scripts still read the 160_157112 manifest, older than the data.

## 3. Export layer

### 3.1 One script, few outputs
`scripts\wiki_export.py` (to build) reads `sxs.db`, the named analysis CSVs and `region_names.json`; writes `data\wiki\`:

| File | Content |
|---|---|
| `meta.json` | game version, build time, schema number |
| `entities.json` | `key, kind, name, label ids (quality, rank, slot), icon key, page` |
| `edges.json` | `from, rel, to, qty_min, qty_max, via, basis` (`basis`: direct, pool, filtered pool) |
| `detail\<kind>.json` | the few fields each page shows (set bonuses, recipe inputs, prices) |
| `excluded.json` | key and reason (never published) |
| `report.md` | coverage table of 2.3, orphans, new blanks |

All of the above splits into `data\wiki\public\` (`game`, `play` and `rough` values; the sole input to the site) and `data\wiki\private\` (everything, for our own checks). The report counts both.

Split `edges` and `detail` by kind so a page loads only its part. The hub's planned `hub_data.py` copies these into `site\public\data` with hashes; it should not build its own item list. JSON, not another database: the site is static.

### 3.2 Ids
`kind:gameid`, for example `item:57`, `monster:3201`, `region:11/3`, `shop:12`. Relics, pets, skills, dishes and gear are all `item:<id>` (they share the item id space) with a `kind` field, so a link never changes when a page is reorganised. URL text (slugs) is decoration and never the key. A removed id stays in a `retired` list so old links explain themselves. That the game never reuses an id is **assumed**; the diff flags a changed name on an old id.

### 3.3 A game patch
1. `update_game.py` (existing) pulls, decodes, backs up, switches the database.
2. Refresh English text and icons (manual today; the icon scripts need the manifest path as a parameter).
3. `wiki_export.py`, keeping the previous export in `data\wiki\versions\<version>\`.
4. `wiki_diff.py`: compare **by key, field by field**: added, removed, renamed, changed number, gained or lost a source. This is also the player-facing changelog.
5. Gates that stop publishing: a new orphan, an entity kind shrinking, names going blank, source coverage dropping.

`diff_db.py` cannot do step 4: it compares whole rows, so in the 172 to 173 report every old item counts as removed and every new one as added (+14,439 / -12,788).

## 4. What stays out
| Rule | How to tell | Rows |
|---|---|---|
| Internal reward pools | ItemType `RandomReward` | 2,340 |
| Monster skills as items | `MonsterActiveSkill`, `MonsterPassiveSkill` | 1,496 |
| Dead rows | `Name_en` = `DNT` or Chinese name marked 废弃 | about 240 |
| Test rows | 测试 / "test" in the name | 2 found |
| Not yet in English | blank `Name_en` | 2,282 rows (1,522 outside pools and monster skills) |
| Non-island maps | MapType puzzle, hide-and-seek, activity | 164 of 379 |
| Payment, GM, chat, mail tables | never exported (allow-list of tables, not a block-list) | |

**Publish only what the game has text for** (user, 12-23). An entry is public only if the game text holds its name key (`item_<id>_name`, `Mainland_<map>`, `region_<map>_<region>`). Our text is from the 160_157112 APK, so entries added by the 173 update stay private until newer text is read.

**Islands: show all of them** (user, 2026-12-23). The rest of this paragraph is the earlier state.

**Unreleased is not solved.** `TbRegionReleaseTimeInfo` dates 46 of 208 US rows in 2050 or later (placeholders), but only 5 map regions point at a release group and I could not tie the rest to content. Later islands are fully present and translated in the tables. Which of them players may see is a choice, not something the data decides (question at the end). Recommended: give every entity an `island` or `season` field where it can be derived, and let the site fold away anything past a chosen point.

## 4a. Visibility: what may be shown
**The site starts filled with data** (user, 2026-12-23, replaces the earlier "show nothing until confirmed"). The exception is what no player would ever see.

| `basis` | Meaning | What is published |
|---|---|---|
| `game` | The game shows it: on a screen or in game text. Most numbers | the value |
| `play` | Players see it by playing: later costs, unlocks, timers | the value; player reports correct it |
| `rough` | No player sees it, for example enemy skill scaling | a rough range, "between X and Y", labelled as an approximation |
| `hidden` | Internal rows with no meaning to a player: pool rules, developer memos, dead, test and unreleased rows | nothing |

- **Done 12-23** (`notes\wiki_visibility.md`): a full pass over the tables to sort each table and field into these four, with the evidence (the game-text string or the screen that shows it). Output `data\wiki_visibility.csv` and `notes\wiki_visibility.md`.
- One row in the register (table, field, basis, evidence) covers all its rows. The export reads the register.
- `hidden` values are left out of the published files, not just off the screen.
- `rough` ranges are built from the table values, so they still come from extraction; the game's terms (section 7) apply to them too.
- **To do in the wiki work** (user, 2026-12-24): find out which monster stats and skill numbers cannot be seen in game, because the site ships them as plain data. The user says stats show on the stage screen and believes skill numbers do not; neither is checked. Today `site\public\data\search*.json` carries 190 monsters with all stats, and each skill's damage per hit, area and cooldown.
- Reading "rough numbers between X and Y" as the treatment for never-seen combat values is mine.

## 5. Certainty
Only assumed figures are marked. Table values carry no tag. An assumed value gets `assumed: "<short reason>"` on that field or edge. Two cases are not "assumed" but must read correctly:
- no known source: the page says "Source not known yet";
- filtered pool: "can come from a random pool".

Likely first flags: monster names (developer memo), shard sources, anything from `unlock_gates.csv`, dish value shares (RC009), scanner-inferred upgrade uses.

## 6. Build order
0. **Visibility register** (`data\wiki_visibility.csv`), from the 08:20 pass. The export reads it.
1. **Smallest slice: relics (built 12-23; counts in `data\wiki\report.md`).** `wiki_export.py` with meta, relic and set entities, edges for set, shard, island prayer pool and region drop, plus `excluded.json` and `report.md`. Names, icons and links are the most solid here and the hub page exists. Done when every relic confirmed as visible shows its set and confirmed sources, nothing unchecked is in `public\`, and the report has 0 orphans.
2. `wiki_diff.py` and the patch gates (**built 12-23**; the export keeps a copy per game version in `data\wiki\versions\`).
3. Items index for search (**built 12-23**: every holdable item, with shop, chest and merge links and source types; monster and task links wait for names). Relic effect text and set bonuses are in too. Add the remaining skipped lists (map object awards and recipe outputs; gear merge is done) to `ledger.py`.
4. Scanner sweep: a first pass is done (side session 12-23; small or mixed ids can be missed); trace the shop groups (2,791 offers), shard awards and gear drops.
5. Dishes and recipes, pets, skills and charms (each has a hub page waiting).
6. Gear and sets.
7. Monsters and regions (needs the name check and the entity placements).
8. Shops, events, tasks, companions (names must be found first).

## 7. Publication risk
The game's terms restrict spreading game content and art without written consent. A public wiki is exactly that: names, numbers, icons, and upcoming content if included. The git repo has a GitHub remote and already tracks `data\items.csv`, `data\game_names.csv`, site data slices and 56 design-board images (whether the repo is public was not checked). Keep `data\wiki\` out of git until the publishing decision is made.

## 8. Not done
Event, shop and task names not traced; monster names not compared with the game; shard and gear sources not traced; all named islands are shown (user, 12-23); only relics are exported; prayer subtitles are not in the export; effect numbers use level curves dated 12-15; region names and English for new items need the current text pack from the game.
