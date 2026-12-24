# Relic values: brief for a second pass (2026-12-21)
All simulated, none verified against the real game. Regions 4-8 (island indexes 3-7) are unchecked.

## What exists
- Build: `python scripts\relic_values.py build` (~5 min) writes `site\public\data\relic_values.<hash>.json` (live: `a8bb8ecaa3`, schema 3; previous: `de56fe8949`). Old model: `build --old-model`, or `?model=old` on the page. Diff vs old: `PYTHONIOENCODING=utf-8 python scripts\relic_values_compare.py` -> `notes\relic_values_compare.md`; build-to-build diff -> `notes\relic_values_diff.md` (`1,321` of `1,334` relics / `31,439` cells moved vs `de56fe8949`, max move `1,100`).
- Model: one character per region (recommended combat rating of the region's median map -> level, sub-rank, stats; `scripts\region_characters.py`), valued by `web\compute.js` Valuer (survive/kill blend), 7 star steps (0 to 6). Notes: `notes\region_scaling_status.md`, facts RS001-RS003, CC001-CC002.

## Please check (in order of risk)
1. **RESOLVED (2026-12-21, `a8bb8ecaa3`):** `region_characters.py` now builds each region's stats directly from `base_parts` + Resonance + Orange B-family gear (`gear_curves.json`) instead of the assumed `0.58` flat share (`--flat-share` remains available for sensitivity runs).
2. **RESOLVED (2026-12-21, `a8bb8ecaa3`):** Because `region_characters.py` now adds real gear (`~70-74%` of late-game flat stats), `scale_from_curve` is the true Resonance base multiplier (`1.03x-1.24x`) rather than `CR`-scaled, so `Base-%` relics multiply only the real base.
3. **Per-region character**: island-to-map link (0->11 ... 7->23) is inferred, not a table. Level and sub-rank come from that map's median region.
4. **Skill growth** is a rule (level = min(100, level), rank = sub-rank + 1), not table data.
5. **Zero-value relics**: 32 of 1,330 are worth 0 at 6 stars in region 8. Look at whether that is a model effect.
6. **Sets view** now reads the file; spot-check a few sets against the old page (`?model=old`).
7. **Hunt**: `relic_values.hunt_chest_values()`; only 4 chests hold relics the page models. Copy value = star-step share, pieces for Star 0 inferred except Gold (60).

## Done (2026-12-21)
- Gear-backed region characters (`region_characters.py`), per-region pets & companions (`data\region_pets_companions.csv` / `decoded_region_pets_companions`), look-ahead hunt values (`relic_values.py hunt --horizon 7`), and score-to-stamina conversion (`--stamina`, `2,400 D / 4.8 = 500 S` Mythic copy anchor).
