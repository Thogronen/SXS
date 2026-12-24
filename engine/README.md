# Fight engine (JavaScript)

A port of the combat part of `scripts\battle_sim.py` (`Unit` ... `run`), so fights can run in the browser.
Decided with the user (2026-12-16): JavaScript first while the model is still changing; Rust once the numbers are settled.

| File | What |
|---|---|
| `core.js` | Fight core: `makeRules`, `makeUnit`, `hitDamage`, `run`. Pure (units and rules in, units out); `rng = null` gives the expected-value fight the scores use |
| `build.js` | `new Game(data, rules, player)`: characters, relics, monsters, stages, companions, teams, `ttkTtd` / `score` / `winrate`. Pure; a different `player` object is another person's numbers |
| `pyrandom.js` | Python's `random.Random` (MT19937) bit for bit, so seeded fights replay exactly |
| `data\game.json` | Table slices the builders need (1.7 MB: curves, skills, monsters of modelled stages and region bosses, relics, companions) plus the player's numbers and model choices. **Contains game data: stays local until the user decides** |
| `search.js`, `searchpool.js` | Technique-set search (port of `scripts\build_search.py`): `SearchModel` (setup, score, explain, rankSets) and a worker job pool with `searchAll` |
| `importer.js` | Screenshot reader (port of `scripts\import_screens.py`): Skill page icons, ranks, Lv numbers, Power, level; profile card Power, level, ATK/DEF/HP/SPD. Pure: pixels in, values out |
| `data\import.json` | Reader data (1.6 MB): digit glyph templates drawn from the game's own fonts, and icon descriptors (derived numbers, not images). Game data: local until published |
| `data\search.json` | Search bundle (0.65 MB: 63 map-12 regions, 182 fights, pool skills, curves). Game data, no player numbers |
| `data\rules.json` | Constants from the tables (crit/block floors, level-gap scale, ...), written by the exporter |
| `test\cases.json` | Fights recorded from the Python model (about 7 MB, regenerable) |
| `test\builds.json`, `test\compare_build.mjs` | The same check for unit building and scoring |
| `test\compare.mjs` | Replays them; passes only if every result is identical to the last bit |

```
python scripts\search_export.py     # search bundle + Python recordings (about 90 s); after any change to build_search.py / region_sim.py
node engine\test\compare_search.mjs  # 330 checks: scores, explain rows and six full 715-set rankings identical to Python
node engine\test\bench_search.mjs [workers]  # whole search over worker threads, checked against Python
python scripts\engine_export.py     # re-record after any change to battle_sim.py or the tables (about 6 s)
node engine\test\compare.mjs        # check the fight core
node engine\test\compare_build.mjs  # check unit building and scoring
```

## State (2026-12-16)
- 300/300 unit constructions and 558/558 fights identical to Python, 369 of them with random rolls (all six classes, PvE stages, PvP, every pet, Battle Test).
- Builders match too: 6 characters, 6 loadouts, 234 monsters, 8 relic sets, 468 relic combinations, 24 partners, 9 pets, 270 time-to-kill/die and win-rate results (identical), 6 scores (within 1e-12).
- Speed: about 280 µs per one-on-one expected-value fight (Python about 1,150 µs); 1.6 ms for one fight's time-to-kill, time-to-die and win rate together. Not optimised.
- Not run in a browser yet (no Node-only calls in `core.js`, `build.js`, `pyrandom.js`).
- Not ported: the relic page's own logic (`tier_page.py`: class-line skill swaps, island boss lists, best-four search, tier letters). `make`/`team`/`ttkTtd`/`winrate` take a `skills` argument for other sets.
- Model choices that are code in `battle_sim.py` (skill hit areas, procs, pet and partner tables) are exported into `game.json`, so change them in Python and re-record.
- Rule while the numbers are unsettled: change `battle_sim.py` first, re-record, then make the JavaScript match.

## Search port (2026-12-17)
- JS result identical to Python: 330/330 checks (score and mean turns exact, explain rows, six full rankings over 715 sets).
- Speed: whole search (715 sets x 40 fights, best 12 per swap count x 400, both enemy groupings, explain) 0.9 to 2 s on 15 worker threads, 2 to 4.6 s on 3; Python needs about 25 s. Single thread 3 to 6 s per grouping.
- `core.js` gained `R.gap` (the power-gap multiplier `region_sim.GAP`) and `R.trace` (explain counters); both unused by the older recordings, which still pass.

## Screenshot reader (2026-12-17)
- `python scripts\import_screens.py --export | --record | --raw` writes `data\import.json`, `test\import_cases.json`, `test\skills.rgba` / `profile.rgba` (decoded test screenshots, local only: they show a real profile).
- `node engine\test\compare_import.mjs`: 140/140 identical to Python on the two test screenshots (1080x2400). About 1 s per Skill page in Node and in Chrome.
- Digits are read by matching to glyphs rendered from the game's fonts (Asap Condensed, MPLUS Rounded 1c, six stroke weights): no OCR, no screenshot library. Fonts were taken from the asset bundles into `data\fonts` (local, not published).
- Weakest part: star counting for ranks (position and JPEG sensitive; the browser read differs from Python on one icon). The page makes the rank editable before applying.

### Rank detection (2026-12-17)
Rank = first rank of the border colour (blue 1, purple 3, orange 6) + number of stars. Rule from facts B006, inferred not verified.
- Border colour: median hue of the ring at .93 R, skipping the star corner. Unchanged; reads orange and purple correctly on all 19 test icons.
- Stars: no more fixed-point saturation probes. The pale fill of each star is thresholded by hue/saturation/value in a window left of the icon, 4-connected blobs are labelled (the dark outline separates stacked stars), and star j counts if a blob of star size sits at angle 19, 3.5, -12 degrees above the horizontal (j = 0, 1, 2). Caps: blue 1, purple 2, orange 3 stars. Blobs touching the icon side of the window are icon art and ignored. Same code in `scripts\import_skills.py` (`stars`) and `importer.js` (`stars`).
- Test screenshot truth by eye: Tough Soul and Flaming Path have TWO stars (rank 8), Elemental Body one (7), Wind's Shadow purple two (5). The old probes read Tough Soul as 1.
- `python scripts\test_rank_robust.py`: ranks identical after PNG, JPEG q40/q70, and rescaling to 720/900/1440 px wide. Chrome canvas in the built site reads the same 19 ranks as Python.
- Unverified: other phones, 3-star orange stacks (the rim's diamond mark makes a blob near the third star's spot, so the third star needs a bigger blob), blue/green frames (hue ranges guessed), anything not 9:20.


## Support Techniques in the set search (2026-12-17)
Stonechief Summon, Healing Touch, Void Blessing (all owned, rank 7) and the Sorcerer Techniques Fiery Star Trail, Light of Dawn, Energy Burst (not owned: unticked on the site) are in the pool, so every Technique the user can own is searched (19 ids, 16 owned: 1,820 sets). Numbers and assumptions: `notes\facts.md` B-TQ1..7.
- Engine (Python `battle_sim.py`, JS `core.js`): skill keys `bless` (Void Blessing: absorb at the start, removed after 3 of your turns), `amp` (next damaging cast x1.5), `ready` (starts off cooldown), `summon` with a tuple (Stonechief's Rock Break / Earthquake through your stats with Attack x0.7; the old float form for the Sage summon is unchanged), `heal` with a precomputed `_heal`. `R.trace.turn` (explain) credits summon damage to the summon Technique.
- `POOL` entries carry `extra.kind` (summon, heal, bless, amp); `search.json` pool rows have `owned`, and `summon` / `bless` table numbers. Recordings now carry `pool` and `have` per case (one case searches all 19 with supports equipped).
- Screening gives up on a set with no win in its first 10 of 40 fights (`PROBE`); finals are never cut.
- Speed (whole search with Charm stage, 15 workers): 1.9 to 4.9 s, 3 workers 3.3 to 11.4 s (earlier 715 sets: 0.9 to 2 s); in headless Chrome with 6 workers 8.4 s for Sand Cluster. Slower than the old target because there are 2.5 times as many sets.
- Not modelled, on purpose: Stonechief taking hits for you or standing on the map, Healing Touch's dispel, Energy Burst's Accuracy, Cyclone's knockback and pull (needs positions). Unverified: all of it against real fights.

## Charms (2026-12-17)
- Model (`scripts\build_search.py` CHARM_*, notes `facts.md` B-CH1..3): Charm choice is a second dimension. `charm_effect(charms, techs)` builds stats and procs for a Charm set (stat Charms, Lightning Mystery, Unstable Aura 45% (table; was a 40% guess), Wind's Shadow, Gale Shield (shield only), Elemental Harmony (depends on the Technique elements)). Not modelled: Flaming Path, Curse Resonance (reasons in B-CH2).
- Search: Techniques first (unchanged), then `rank_charms` on the Technique sets at 0, 1, 2 swaps and the best: all one-swap Charm sets, two-swap sets from the 6 best incoming Charms (screen 40 fights), baseline plus best 6 per swap count replayed with 400 (same seeds, so the gain is a paired difference). `charm_advice` suggests the fewest swaps whose win rate is at least 5 points above the baseline (A threshold). Swap counts for Techniques and Charms are reported separately.
- JS: `search.js` `effect()`, `scoreCharms`, `charmSets`, `charmPairs`, `rankCharms`, `charmAdvice`; `searchpool.js` `searchAll(..., {charms:{have, owned, modelled}})` adds the stage and `picks[k].charm` (`base`, `pick`, `best`, `pickExplain`). The bundle carries `charm_model` and neutral defaults only (no player Charm sets); the player's Charms come in through `cfg.charmsNow`.
- Check: `node engine\test\compare_search.mjs` 550/550 identical (adds Charm scores, a Charm explain, and the full Charm stage for the four full-search cases). `node engine\test\bench_search.mjs [workers]`: Techniques plus Charms together 3.2 to 6.2 s on 15 workers, 6 to 12 s on 3 (the Technique search alone was 1.3 to 4.8 s on 15). In Chrome (pane hidden) 5 to 8 s. Slower than the 1-4 s target: the Charm stage adds roughly 40,000 fights per grouping; cut `top`/screen counts in `rank_charms` if too slow on phones.
- Unverified: model accuracy against real fights for any Charm, phones, Safari/Firefox. The 5-point threshold is a judgement.
