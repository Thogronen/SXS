# Sword x Staff data (decoded from the client)

Read-only analysis of the Android client (package com.zjcs.android.us). Nothing here modifies the game or talks to its servers.

## Layout
- `data/json/` 620 decoded Luban tables (`TbXxx.json`). TbBubbleDialogInfo, TbNpcInfo, TbNpcRegionImageInfo and TbPersonalPhotoNpcInfo need `scripts/dumper/stub_unity` (built as UnityEngine.CoreModule.dll next to the dumper) for Vector3.
- `data/exports/` CSV versions with an English name column.
- `data/text/` text packs per language and `resolved_keys.json` (key to text).
- `data/level_props.csv` per-level stat curves (class_id, level, prop, value_raw, scaled).
- `data/items.csv`, `data/strings_en_zh.csv`, `data/idle_model.json`.
- `decompiled/` game C# (Console, Assembly-CSharp) for formulas.
- `scripts/` Python analysis scripts. Run as `python scripts\<name>.py C:\Github\SXS\data`.
- `scripts/dumper/` .NET table dumper source (needs the decrypted game DLLs to rebuild).
- `notes/` findings (Dawnium income, etc.).
- Dawnium and shop value (what to buy and skip, daily routine): `notes/shop_value.md`; query with `python scripts\shop_q.py help` (db `data/shop_wiki.db`, built by `scripts/shop_wiki.py`; inputs `data/shop_value.csv`, `data/shop_by_rank.csv`).

## Entity data (per-entity components and map placements)
`data/entities/` (entities.jsonl, map_instances.jsonl, entity_rewards.csv, entities.db), built by `scripts/entity_decode.py`, `entity_maps.py`, `entity_rewards.py`, `entity_db.py` from the Config bundles in `apk_pull`. Region graph and supply: `data/entities/world_map.html`, `notes/entity_regions.md`. What opens and what beats each region (tooltip in the map, `region_requirements.csv`): `notes/region_requirements.md`, rebuilt by `scripts/region_requirements.py data work/cfg` then `scripts/entity_map_html.py`. Read `notes/entity_decode.md` first; query `entities.db`, do not open the jsonl/csv.

## Not kept (regenerable)
APK splits (3.3 GB), raw extracted bundles, decrypted DLLs. Pull the APK from the phone again to rebuild.

## Key facts so far
- Hot-update DLLs are AES-CBC; key is in Launch.dll (HCC class).
- Text keys are stored as xxhash64 only; 75% of strings are linked to keys.
- Item ids: 1 Rolla, 2 Dawnium, 100-103 mop-up tools.

## apk_pull/
Original APK and asset packs pulled from the phone (about 3.3 GB). Kept permanently; do not commit to git. Moved here from the session scratch folder.

Region names and story triggers: `scripts\region_names.py` (names -> `data\entities\region_names.json`), `scripts\story_dump.py` / `story_key_nodes.py` / `story_key_triggers.py` (story graph decode -> `data\entities\story_key_triggers.csv`, needs `work\story_assets\story_nodes.json`); see `notes\region_requirements.md`.

**Picking up the work:** `notes/HANDOFF.md` (full state, open items, next steps).
**Start here:** `notes/overview.md` (what is covered, what is missing, how systems connect).
