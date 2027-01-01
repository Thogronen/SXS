# Standard Patch Update & Diff Procedure

**Everything at once (data, pictures, website):** `python scripts\update_hub.py` with the phone plugged in. It runs `update_game.py` when the phone has new data, keeps the new game package, remakes the pages in a private copy (`work\hub_try`), checks them and only then swaps them in. `--try` shows unreleased data privately, `--release <version>` is the manual release. See `scripts\hub_design\PLAN.md`, "Updating the website".

**Automatic (use this):** with the phone plugged in, `python scripts\update_game.py`. It pulls Config and HybridCLR, decrypts, decompiles, decodes, checks shapes, backs up, switches, rebuilds the planner and tests, and restores the backup if a step fails. `--no-promote` stops before switching; `--offline <pull folder>` needs no phone. The steps below are what it does, for when it breaks.
Still manual: English text for new strings/items; site data (`scripts\site_data.py`, market guide, recipe values).

Follow this workflow after every SxS APK or hot-update download to keep `data/sxs.db` safe while staging and diffing new tables.

## 1. Pull Latest Hot-Update Config (via ADB)
```powershell
adb devices
adb shell dumpsys package com.zjcs.android.us | Select-String -Pattern "versionName|versionCode|lastUpdateTime"
New-Item -ItemType Directory -Force -Path "c:\Github\SXS\data\update_pull" | Out-Null
adb pull /sdcard/Android/data/com.zjcs.android.us/files/yoo/Config "c:\Github\SXS\data\update_pull\Config"
Get-Content "c:\Github\SXS\data\update_pull\Config\ManifestFiles\PackageManifest_Config.version"
```

## 2. Diff Manifests to Find Changed Bundles
Compare the previous manifest `PackageManifest_Config_<old>.v3.bytes` against the new one using `scripts/yoo_manifest.py`.

## 3. Unpack Changed Bundles into Staging
Extract `TextAsset` `.bin` files from each changed `CacheFiles/<hh>/<hash>/__data` bundle into `data/update_pull/bins_<ver>/` using `UnityPy` (never overwrite `data/sxs.db` directly).

## 3b. When the game code changed: decrypt the new game DLLs (needed before step 4)
The table readers live in the game code (Console.dll, Luban.dll), which ships encrypted (HybridCLR). A new build can change table layouts, so re-derive the dumper from the new code:
1. Copy the HybridCLR folder of encrypted game DLLs from the phone (adb pull; same app files folder as step 1).
2. Decrypt: `python apk_pull\dumper_deps\decrypt_dlls.py <encrypted folder> apk_pull\dlls_dec` (AES method from Launch `HCC.A`; newer builds put a 4-byte length first and only that many bytes are encrypted, the script handles both). Output files should start with `MZ`.
3. Decompile if you need to read formulas or table classes: `ilspycmd` on `apk_pull\dlls_dec\*.dll` into `decompiled\`.
4. Copy the new `Console.dll` and `Luban.dll` into `apk_pull\dumper_deps\` and build `scripts\dumper` against them (the project references that folder). Four tables (TbNpcInfo and three others) also need the UnityEngine stub in `scripts\dumper\stub_unity`.
5. Tables whose bundles did NOT change are taken from the earlier pull in `apk_pull\tables_apk` instead of being re-dumped; list any table you could not read fresh in the patch report (version 173 left ten: 3 keep old contents, 7 missing).
6. New strings arrive untranslated: re-run `python scripts\game_names.py` after promotion.

## 4. Decode `.bin` → `Tb*.json` → Staging SQLite DB
Decode the staged `.bin` files into `data/update_pull/json_<ver>/` using the project dumper (`scripts/dumper` / `scripts/sxs_decode.py`), then build a staging DB:
```powershell
python scripts\build_db.py data\update_pull\staging_<ver>
```

## 5. Generate Row-by-Row Patch Notes
```powershell
python scripts\diff_db.py data\sxs.db data\update_pull\staging_<ver>\sxs.db notes\patch_<ver>.md
```

## 6. Review & Promote
Only after reviewing `notes/patch_<ver>.md`, back up `data/sxs.db` to `data/backup/` and promote the new DB + re-export `planner_tables.json` / `market_guide.json` / `recipe_values.json` as needed.
Then, for the planner (set `PYTHONUTF8=1`): `python scripts\export_planner_model.py --ref-only`, `cargo build --release --offline --manifest-path sim_port\builder\Cargo.toml` then `sim_port\builder\target\release\sxs-builder.exe build . sim_port\data\planner_model.json`, `python -X utf8 sim_port\export_planner_fights.py` (a fight the model names but the pack lacks stops the planner), `cargo build --release` in `sim_port\rust`, run `planner_parity`, rebuild the WASM into `site\public\wasm`, then `npm run typecheck` and `npm test` in `site`. The model build also writes `events_daily.json` beside the model (the homepage event file) and reads the Grand Treasure Hunt from the tables. Dated events need no list: the builder takes every one with a date on this server, and stops with a message naming any event part it has never seen; count its free rewards in `dated_event` (`sim_port\builder\src\events.rs`) or add it to the not-counted list there.

## 7. Release gate (public side)
A new version is **held** by default: only the local planner sees it. `update_game.py` rebuilds the site WASM and wiki through `python scripts\public_build.py`, which uses the released version in `data\release.json`. Doing steps 4-6 by hand: run that command instead of copying a WASM into `site\public`.
Releasing is a manual decision: `notes\release_gate.md`.

---
### Current Staging Snapshot (`173_157356`, pulled `2026-12-22`)
* Manifest `172_157343 → 173_157356`: `627` diff bytes across **4 bundles**:
  * `config_assets_config_ec.bundle` (`1,391` tables)
  * `config_assets_config_luban.bundle` (`461` tables)
  * `config_assets_config_luban_map.bundle` (`63` tables)
  * `config_assets_config_luban_npctalenttree.bundle` (`3` tables)
* Prior patch `166_157149 → 172_157343`: **26 changed bundles**, including **2 NEW**: `activity_liteentry`, `activityrandomboss`.
* All **1,918** TextAsset `.bin` files from patch `173` are unpacked in `data/update_pull/bins_173/`.
