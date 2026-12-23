# Release gate (2026-12-23)

Content newer than the **released** game version is used by the local planner only. Released now: **160_157112** (before the update that added the Nova island).
The released version is recorded in `data\release.json`. Anything not in that release stays hidden: a new update is held by default.

## What reads what
| | data |
|---|---|
| `data\sxs.db`, local Rust planner, analysis scripts | everything |
| `data\sxs_public.db`, site planner WASM, `site\public\data`, `data\wiki\public` | released only |

## Commands (PowerShell, from C:\Github\SXS)
```
python scripts\public_build.py                       # public db, site WASM, wiki public, paid shop
python scripts\public_build.py --site                # also the relic page data
python scripts\release_gate.py                       # leak check (exit 1 on a leak)
python scripts\release_gate.py --git                 # also report git-tracked files holding new content
```
`public_build.py` copies the current code plus the released snapshot (`data\releases\<version>\`, local only) to `data\public_root\` and runs the ordinary exporters there.
Public exporters (site_data, site_profile_data, site_pet_data, export_paid_shop, `relic_values.py build`) refuse to run outside that copy; `wiki_export.py` writes only `private\` outside it.
Run one there with `--run NAME.py`. Do not copy a `cargo build` WASM into `site\public` by hand: the leak check rejects it.

## Releasing (your decision, by hand)
Both should be true: players have started to unlock the new content, and the game has real English text for it.
1. Update the text (`python scripts\game_names.py` after a text pull) and check the names read well.
2. `python scripts\public_build.py --release <version in data\update_pull\current_version.txt> --site`
3. `python scripts\release_gate.py` must say clean.

A release of game data is a whole version. The one part release is a patch-note item (below). To undo, set `released` back in `data\release.json` and rebuild.
`release.json` also takes `hold_terms` (extra words the leak check must not find) and `allow_terms` (false alarms).

## Publishing one patch-note item
Official patch notes may be public before the data is. Add the item to `patch_notes` in `data\release.json`:
```json
{"id": "2026-12-nova", "date": "2026-12-22", "source": "official patch notes", "public": true,
 "text": "what the notes themselves say", "names": ["every new name the text uses"]}
```
`text` holds only what the official notes say: no numbers, names or details read from the tables. Only items with `"public": true` are written, to `data\wiki\public\patch_notes.json`; then run `python scripts\public_build.py --no-wasm`.
The names listed are allowed in that one file only, and only while it matches `release.json`; everywhere else they stay held. A held name in the text that is not listed fails the build. Nothing on the site shows this file yet.

## Limits
- The leak check looks for new item, skill, monster, NPC, stage, gear and map ids (ids of 10000 and up) and new names, plus the WASM fingerprint. It cannot read pictures: art from the new version is only excluded by id-named icon files.
- Balance changes to old content are held back too (the public side shows released values).
- Scripts under `scripts\hub_design\` still read the full database; the design canvas is not gated by this.
- A new script that writes public files must call `release_gate.require_public_tree()`.
