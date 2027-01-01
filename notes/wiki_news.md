# The wiki's "New in this update" page (2026-12-31)

- `scripts\hub_design\wiki_news.py`. Every wiki build keeps what its cards say in `data\wiki\versions\<version>\cards.json` (local only). At the next release the cards are compared with the last copy of the version before (`history` in `data\release.json`). No earlier copy, or no differences: no page and no button.
- Listed as new: regions, bosses, elites, pets, techniques, charms, relics, gear sets, gems, dishes, ingredients and materials. Only things with an English name.
- Listed as changed: what a skill, pet, relic, set, gem, dish or effect does. Not listed: sources, drops, shop prices, strength per level, chests, shards, currencies, small wording.
- A change of a game system that is on no card cannot be found this way. The official notes could be pasted in by hand (`patch_notes`, notes\release_gate.md); nothing shows those yet.
- Private look at the newest data: `python scripts\update_hub.py --try`. It now writes its own item list; the next run wipes it.
- 160 to 173 today gives one line: Umbral Chain, 4 pieces, 100% to 30%. Nothing new is listed because the English text here is from 15 December.

## English text of a new version (table-verified, reader not built)
The phone pull has it: `data\update_pull\<version>\ConfigRawFile\CacheFiles\*\*\__data`, one file per language (for 173 English is `d0bf3b06...`).
Format: u32 count, then count times (u64 xxhash64 of the key, u32 offset), then the texts, each with a u16 length in front. Keys are those of `data\text\resolved_keys.json`, for example `item_<id>_name`, `equip_suit_<id>`, `equip_attributes_<id>_desc`.
173 has 100,348 lines, 6,786 of them new. Of 245 new relics 5 have a name (Oblivion Nexus and others): the rest is unfinished content and stays out by itself.
Next step: read it in `update_game.py`, so new things get their names without hand work.
