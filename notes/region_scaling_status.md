# Per-region character scaling: status (2026-12-21)

Goal: relic values judged on a character that grows with the region, not one fixed sheet (user decision: work back from the game's recommended combat rating, no personal sheet).

Done
- `scripts\region_characters.py` -> `data\region_characters.json`: per island (relic-page index 0-7 -> map 11,12,13,14,17,19,21,23, inferred), median recommended_cr of the map, level/sub-rank of that region, the four base stats = class-curve shape scaled so flat rating (2.5 ATK + 2.5 DEF + 0.5 HP + 3.125 SPD) = base_share x CR. base_share = 1.0 is an assumption (upper bound on stats). Simulated.
- `web\compute.js` Valuer takes `opts {stageLevel, player}`; defaults unchanged (monsters level 44, recorded sheet), so the relic page and `relic_values.py` still give the old numbers.

Finding (2026-12-21, dug into it): the data exists in the tables; the engine export only kept what the Bronze1 player needed.
- `engine\data\game.json` has 61 level curves, not the 28 monster curves of the other ranks (ids 500-586, up to level 700) and not the player's rank-specific level-constants curve. `engine\build.js` and Rust `game.rs` hard-code curve 3 (Bronze) for the player's Base* constants; the real one is TbRolePropGroupInfo group 1 by sub-rank (3 Bronze, 4 Silver, 5 Gold ...). With level > 70 it came out empty -> NaN fights.
- Stage levels in game.json are all 1.0; monster level must come from the region table. Monsters use the PLAYER's sub-rank for curve and RankScale (`this.p.subrank`), so the region's sub-rank has to be set on the player.
- Player RankScale defaulted to 0.7 (`PLAYER_RANK_SCALE`); the sheet now carries the rank's scale (Gold 15 ... Godtouched1 900).
- Fix for the prototype without touching the engines: `scripts\region_characters.py` also writes `data\region_curves.json` (monster curves of all ranks at the region levels, plus the player's rank curve aliased as curve 3); the build merges it into game.json in memory. Result: all 8 regions give finite fights.
- Still off: late regions (island 7) show the character losing badly (kill time 4,300 vs survival 104). Skill rank/level are still fixed (6/38), class levels 20, relic stars 0: skills must grow per region before those numbers mean anything. base_share 1.0 may also be off.
- Proper fix later: export these curves in `engine_data.py` (restricted to needed levels) and make build.js/game.rs pick curve 3 by sub-rank.

Next
1. Make the engine export carry the extra curves and rank-aware curve 3 (JS + Rust), keep the compare tests green.
2. Skills per region (rank/level growth, best set), then wire per-island sheet + stageLevel + merge into `engine\relic_values.mjs`, rebuild, read the diff report.
3. Pets, future-aware hunt values, planner.

## Proper fix done (2026-12-21, later)
- `scripts\battle_sim.py`: loads the monster level curves (prop groups 10-13) and the player's level constants (group 1) of EVERY sub-rank at the levels used by `data\entities\region_requirements.csv`; `engine\data\game.json` now has 92 curves (+70 KB). Bug found on the way: curve id 4 was already in the data with one prop, so rows are merged per prop.
- `engine\build.js` and `sim_port\rust\src\game.rs`: the player's level constants come from role-prop-group 1 by the player's sub-rank (`curve 3` was Bronze). `sim_port\web\sxs_sim.wasm` rebuilt (old copy kept in the session scratch only).
- Checks: compare.mjs 300/300 and 558/558, compare_rust_game 51/51, compare_valuer 198/198, compare_build 270/270 and 6/6 identical. Default relic values unchanged (Bronze1).
- `data\region_curves.json` and the in-memory merge are gone. Per region you now set: player {level, subrank, subrank_idx}, sheet = `data\region_characters.json` stats (incl. RankScale), stageLevel = region level. Not yet wired into `engine\relic_values.mjs`.
- Limits: `region.rs` and `tsearch.rs` still use curve 3 (Bronze players only); levels exported are the region-table levels only.

## Wired into the relic values build (2026-12-21)
- `python scripts\relic_values.py build` now uses `region_characters.build()` per region (stats from recommended CR, RankScale, level, sub-rank, monsters at region level, skill rank/level), schema 2, header `character` in the file. `--old-model` gives the previous fixed-sheet numbers. `relic_values.py diff` compares the newest file with the newest in `data\relic_values_history` and writes `notes\relic_values_diff.md` (a bug there, int vs string relic ids, is fixed).
- Skill growth ASSUMED (coordinator: technique and gear levels keeping up with player level is the progression engine's job): skill level = min(100, level), skill rank = min(34, sub-rank index + 1). Curves cap at 100 and 34. This is a rule of mine, not a table value.
- New build 9b749587a7 vs 11a453099c: 1,330 of 1,334 relics changed (36,526 cells); see `notes\relic_values_diff.md` (top movers Phantomfire Chain, Hellbloom Delusion, Skyward Tower).
- Result to treat with suspicion: Sorcerer-line median value of a relic at 0 / 6 stars, old -> new: region 1 18 -> 10 / 65 -> 26; region 3 15 -> 3 / 42 -> 9; region 5 12 -> 2 / 31 -> 4; region 8 11 -> 1 / 26 -> 2. Relics worth nothing even at 6 stars: region 4 15 -> 90 of 1,330, region 6 19 -> 323, region 8 24 -> 299. Cause: all CR sits in the four base stats (base_share 1.0, so a ~100x character) while relic stats follow only the table's relic level and a per-region scale; in the real game relics are part of that CR. So the shrinking is at least partly the model, not the game. Needs: relic share inside CR (subtract relics/gear/skills from the base stat budget) and relic level growth per region, before late-region relic values are used. Early regions (1-3) are usable as a sketch.
- Not touched: `strategy_tables.py`, `data\sxs.db`, `build_db.py`.

## Relic share + double-scaling fixed (2026-12-21, build 71b376c122)
- Cause of the late-region collapse found: the page's per-island `scale` (`tier_page.scales()`) already shrank relic stats by monster growth ("your stats grow as fast as monsters"), a fudge for the old fixed character. With a character per region it counted twice (scale reached 0.00 by island 5). `engine\relic_values.mjs` now sets the scale to [1,1] when a region character is used.
- Budget: sheet flat stats = recommended CR x (FLAT_SHARE 0.58 - RELIC_SHARE 0.035) = 0.545. ASSUMED: both shares come from one hand-checked Bronze1 account in `notes\rating_equip_relic.md` (flat stats 49.7k of 85.8k; relics 3.5%) and are held constant over regions. The sheet excludes worn relics (the valuer adds the one it values). Gear is inside the flat share; skills grow by rule (see above), not by CR.
- Result (Sorcerer line, PvE, median value at 0 / 6 stars): region 1 31/101 (Mage), 2 21/80, 3 19/82, 4 12/39, 5 9/27, 6 8/22, 7 7/20, 8 6/15; relics worth nothing at 6 stars: 1 of 70 ... 32 of 1,330 (was 299 before). Smooth decline, no collapse. Relic level per region = the table's relic level cap for the region (4, 7, 10 ... 25), already growing.
- Still ASSUMED/unverified: shares constant over regions, skill growth rule, base-stat shape from the class curve, median CR of a map as the region's power, island-to-map pairing. Regions 4-8 stay "unverified" until a real late-region stat screen or the planner's calibration checks them; the page does not read this file yet.
- `--old-model` still reproduces the fixed-sheet numbers (file 11a453099c is in `data\relic_values_history`).
