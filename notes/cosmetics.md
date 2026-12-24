# Wearable cosmetics

Data: `data/cosmetics.csv` (rebuild: `python scripts\hub_design\cosmetics.py`, ~15 s). Item icons: `scripts\hub_design\sprites\cosm\` (local only). Picture rendering: `scripts\hub_design\spine.py` + `chardraw.py`.

Columns: item_id, name (game's English), slot, rarity, who (Male/Female/Anyone), obtained, collection_points, dye, skin (game's picture id, not for players), icon, art, on_walker, hidden (reason; empty = fine to show).

## Shown / total (2026-12-23)
| Slot | Shown | All | Draws on walking character |
|---|---|---|---|
| Outfit | 144 | 214 | yes |
| Hair | 172 | 219 | yes |
| Headwear | 129 | 183 | yes |
| Face | 54 | 63 | yes |
| Back (wings etc.) | 11 | 16 | yes, hung on the back bone |
| Face paint | 10 | 13 | yes |
| Main weapon look | 347 | 428 | no |
| Off-hand look | 510 | 621 | no |
| Title | 35 | 39 | no (text in game) |
| Free creator choices (face shape, eyes, brows, mouth, ears and horns) | 87 | 87 | yes |

1,499 of 1,883 shown in total.

## How obtained (from the tables)
Paid outfit packs, gear (the look comes with the equipment), character creator, companion bond, shop, event draw, chest, total-spending reward, event sign-in, team challenge, season rank, collaboration event, quest, mail.

## Stats
No piece has its own stats. Each gives collection points by rarity (TbFashionExpGroupInfo); the collection level gives stats (TbAppearancePropInfo).

## Hidden (not to be shown to players)
No English name, placeholder name, no known way to get it, or picture missing.

## Assumed or missing
- Table-only check: a named item with a source may still belong to an event that has not run yet. Assumed already seen.
- No mounts and no avatar frames were found in the item tables.
- Weapon looks are a separate battle rig; placing them in the character's hand is not worked out. Their icons are extracted.
- Dyes, skill skins and home/furniture skins are not in the list.
- Dark effects (for example Shadow Veil) may render flatter than in game: blend and physics are simplified.
