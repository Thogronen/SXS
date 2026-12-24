# SXS (Sword x Staff) data project

Read-only analysis of decoded game tables. Never modify the game, touch servers, or automate play. Tools that read players' screenshots process them locally. Not a git repo.

## Rules for sessions
- **Query the database, do not read raw data.** Use `python scripts\q.py ...` against `data\sxs.db`. Do NOT open `data\json\*.json` or `data\exports\*.csv` directly (they are huge and have run sessions out of context). Only `notes\*.md` and `README.md` are fine to read.
- Keep answers small: use `--limit`, select named columns, aggregate in SQL.
- Check `notes\facts.md` before relying on a number: each claim is marked table-verified, user-measured or assumed/unverified. Add new findings there.

## Commands (PowerShell, from C:\Github\SXS; plain `python`, not `-I`)
```
python scripts\build_db.py                    # rebuild data\sxs.db from scratch (~10 s) + notes\schema.md + notes\ledger_report.md
# the rebuild also loads all decoded_* and other export tables (scripts\extra_tables.py: every data\*.csv becomes a table); see notes\db_build.md
python scripts\q.py item 57                   # item by id or name: sources and sinks (compact)
python scripts\q.py item "Chrono Sand"        # by name (several matches: lists ids, details for first)
python scripts\q.py find <text> [--limit N]   # items, skills, tasks, strings, table names
python scripts\q.py table TbShopGoodsInfo     # columns, row count, 3 sample rows, FK links
python scripts\q.py tables <pattern>          # list tables
python scripts\q.py sql "select ..." [--limit 20] [--width 60]
```

## Where things are
- **Player-facing text uses in-game names, never file names** (Elite I not Bronze1, Sorcerer not Shushi, Off-Hand not SecondWeapon). Look them up in `data\game_names.csv` (`python scripts\game_names.py` rebuilds it from the client localisation).
- `data\sxs.db`: one table per Luban table (Tb names, 616; scalars are columns, nested lists/dicts are JSON text, use `json_extract`/`json_each`). `<col>_en` = English of a Chinese text column. Views: `items(id,name,name_zh,type,quality)`, `skills`, `tasks`, `monsters`, `shops`, `item_sources`, `item_sinks`. Tables: `strings(zh,en)`, `links` (inferred foreign keys), `_tables`, `_columns`, `item_flows`.
- `item_flows(item_id,item_name,source_table,row_id,role,amount_min,amount_max,note)`; role reward/drop/shop_good = obtained, cost/shop_price = spent, other = referenced. Reward pools (TbRewardRuleInfo, TbRandomRewardInfo) are expanded per referring row; `note` says "via rule N" / "FILTER pool". Pool rows themselves appear as source_table TbRewardRuleInfo/TbRandomRewardInfo (not independent sources). Heuristic scanner: absence of a source is evidence, not proof (server-side and client-code sources are invisible).
- `notes\schema.md` (index of all tables), `notes\ledger_report.md` (ledger validation), `notes\facts.md` (verified facts), `notes\systems_map.md` and other topic notes.
- `decompiled\` game C# for formulas (search with Grep, never read whole). `scripts\` older one-off analysis scripts.
- All 620 tables are decoded (TbNpcInfo and three others need the UnityEngine stub in scripts\dumper\stub_unity when re-dumping). Partner affinity values: `python scripts\affinity.py`.

## Verified facts (details and status in notes\facts.md)
- Item ids: 1 Rolla, 2 Dawnium, 15 Luminium, 57 Stamina, 100-103 mop-up tools, 110 Stellatie, 120 Temporal Crystal, 41400 Chrono Sand, 41401 Rare Chrono Sand (merge 5 Chrono Sand -> 1 Rare, TbItemMergeInfo).
- Stamina (57): regen 5/hour, cap 300 (TbItemInfo Effects). Table-visible spend: TbEntityExtendParameterInfo CostItems, 5 per action on 4 entities only; most map action costs are not in tables.
- Treasure ids (61xxx) are unlocked by their shard item (63xxx, TbTreasureInfo.TreasurePieceId). The ledger finds NO table source for treasures 61021, 61111, 61119, 61218, 61220, 61221, 61311, 61411, 61418 nor most of their shards: treat treasure acquisition as unknown (unverified).
- Unexplained / unverified: Battle Essence kill table 502 vs user-measured 3190 (6.35x); ore tap yields; Grand Mine payouts.
