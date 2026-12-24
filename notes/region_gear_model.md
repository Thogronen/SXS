# Per-region gear model (2026-12-21)

Code: `scripts\region_gear.py` (gear of one region/class line) and `region_characters.build_gear()` / `python scripts\region_characters.py --gear-model [--plus-cap] [--mythic]`.
Outputs (new, old ones untouched): `data\region_characters_gear.json` (per island: `stats` = CR-fitted sheet, `stats_table` = no-CR sheet, gear per class line and scenario, shares), `data\region_gear.csv` (island x class line x scenario: item level, "+", flat stats, Base-% , sets).
Old numbers still reproduce: `region_characters.build(BASE_SHARE)` (fixed 0.58-0.035 share, what `relic_values.py --old-model`-style runs use) and `build()` (gear-backed, no CR) are unchanged; the default CLI still writes `data\region_characters.json`.
Tags: T table, C code, U user-measured, **ASSUMED** my modelling choice.

## What the model does
For each region (island index 0-7 -> map 11,12,13,14,17,19,21,23, median recommended-CR region -> level, sub-rank):
1. **Gear worn (ASSUMED)**: five pieces of the B family (+8%, same as before), quality Orange (switch `--mythic`), **item level = min(rank cap, player level)** (calibration: user lvl 44 wears 40-43), **"+" = min(rank cap, player level)** (user +43/+40 at lvl 44; switch `--plus-cap` uses the cap 40/70/100/130/160/190/220/250 [T `system_level_caps.csv`], upper bound). Caps do not bind inside a rank except at the top step; the "20-30 levels ahead" in `system_level_caps.csv` is the gap between the "+" cap and player level at the first sub-rank of a tier; I did not assume the player reaches it (cost: `upgrade_cap_cumulative.csv`, 285k Rolla per slot at Elite cap, 5 slots).
2. **Per piece (T formula)**: floor(base curve(item level) x (1 + "+" curve 1200) x (1 + quality)). Slot pairing per class line (ASSUMED): Sorcerer Wand+Book, Sage Wand+Ball, Knight Sword+Shield, Duelist Sword+Glove, plus Helmet, Armor, Boots. Off-Hand curve = 40% of Main (T).
3. **Average roll (ASSUMED, no single player rolls the average)**: secondary stat = 40% of the main curve of the stat, expected over the item's SecPropTypes with their table weights (T lists, equal weights; crit/block 11 of 722); affix lines = quality's line count (Orange/Mythic 4, Purple 3, Blue 1.5) x each of 20 types with probability 1/20 (C `GenerateEquipOtherProps`) x curve 1100+rank at item level x mean roll factor (Orange 0.975, Mythic 1.025). Gives flat ATK/DEF/HP/SPD lines and, per stat, **Base-%** (4 lines x 1/20 x 10% = about 2% of base per piece, 10% over five pieces). Percent/crit/block/mastery/RES lines and the 2%-weight "special/passive" lines are NOT counted in the flat sheet.
4. **Resonance** (T `gear_resonance.csv`): all five slots at the same "+" -> levels as before; 200 = 2% of base per step (unit still A).
5. **Sets (T text, scenario `sets`)**: from Expert rank on there are suits per rank (`equip_suits.csv`). Scenario: 4 Mythic set pieces at item-level cap + 1 other piece, bonuses of the best two distinct suits' 2pc lines (2pc + 2pc + 1), ranked by Base-% rating. 4pc + 1 gives one 2pc line plus a skill/special effect (not flat stats): for the flat sheet 2pc+2pc+1 is always at least as good; 4pc + 1 is better only if its effect is wanted (not modelled). `auto` uses `sets` where the rank has suits (islands 2-7) else `plain`. Chosen suits (ASSUMED best for a 2.5/2.5/0.5/3.125 weighting of the base): Expert Repulsion+Barrier (+20% to ATK/DEF/HP/SPD), Champion Cratering+Ephemeral, Master DNT+Anchor, Paragon Divination+Battle Zeal Surge, Saint Umbral Blaze+Antecedent, Ethereal Tidebreak+Fervor.
6. **Bless levels: NOT modelled** (unit unresolved, see below).

## CR split and the new character
Budget (ASSUMED, from the Bronze1 calibration in `rating_equip_relic.md` section 9: flat 58%, relics 3.5%, advanced/percent about 20%, skills/pets/other about 22%, held constant): flat rating of the sheet = (0.58 - 0.035) x CR. Skills/pets/advanced stats are not flat stats, so they are outside the flat budget (their 42% stays unmodelled in the sheet, as before). **Base stats (level + class + companions, class-curve shape) = flat budget - modelled gear flat rating**, scaled so the base x (1 + Base-%) fills the remainder; then sheet = base x (1 + Base-%) + gear flat.
Because total flat rating is the same as before, the sheet only changes in its **mix**.

## Result (Sorcerer line, plain/auto, Orange, "+" = level)
| island | sub-rank | lvl | CR | gear flat rating | gear / CR | base left / CR | table base x needed |
|---|---|---|---|---|---|---|---|
| 0 | Apprentice II | 31 | 43.5k | 11.0k | 25% | 29% | 1.2 |
| 1 | Elite III | 64 | 254k | 45.6k | 18% | 37% | 2.6 |
| 2 | Expert II | 90 | 826k | 162k (sets) | 20% | 35% | 3.0 |
| 3 | Champion II | 120 | 3.59M | 431k (sets) | 12% | 42% | 7.0 |
| 4 | Master I | 152 | 12.8M | 1.08M (sets) | 8% | 46% | 12.5 |
| 5 | Paragon III | 183 | 40.8M | 2.5M (sets) | 6% | 48% | 16.6 |
| 6 | Saint II | 212 | 119M | 5.9M (sets) | 5% | 50% | 27.6 |
| 7 | Ethereal III | 241 | 306M | 13.1M (sets) | 4% | 50% | 33.7 |
(`table base x needed` = how many times larger the base must be than what level + class curves give. Gear lines differ by class line by under 2% in rating; the stat mix differs: Sage gets about +1,650 HP at island 0 for -300 ATK; see `data\region_gear.csv`.)

**Main finding:** the fixed shares only hold at the calibration point (Elite I). Table-derived gear (Orange, maxed "+", resonance, sets) is 25% of CR at island 0 and **4% at island 7**; level + class curves are 21% of CR at Elite I and **0.9% at Ethereal III** (recommended CR grows x7,000 while curves grow x160). The CR-fitted base therefore needs to be 1.2x the curves at island 0 and 34x at island 7. So the 'base' of the CR-fitted character hides everything the tables do not give: gear bless levels, relic stars (x4 at star 6), skills with RankScale, pets, companions, treasure suits. Either the real late-game flat stats are far above the table build, or the recommended CR measures something else (monster power) than the player's rating share. This cannot be resolved without a real late stat screen (see missing inputs). `stats_table` (no CR fit) is the other bound: 1.1x (island 0) to 8x (island 7) smaller attack than the CR-fitted sheet.

Sensitivity of gear share of CR (Sorcerer, plain/sets): Orange with "+" = level: 25% (island 0) to 4% (island 7); "+" at the cap adds 3.3 points at island 0 and 0.1 point at island 7; Mythic everywhere ("+" = level) adds 3.4 points at island 0 and 0.5 point at island 7. Quality and "+" choices move gear by under 4 points of CR; they do not matter next to the 34x gap.

Calibration (U): the user's four pieces at level 44 (Orange +43 ilv 40, Purple +40 ilv 41, Blue +40 ilv 41, Purple +40 ilv 43) are 21.3k flat rating (ATK 3,090 / DEF 1,590 / HP 11,500 / SPD 1,230); the model with the average roll gives 19.2k (-10%: ATK 2,150 / DEF 1,862 / HP 8,406 / SPD 1,598). The user's gear has more ATK/HP lines than average; total within 10%.

## Comparison with the earlier region characters
- vs fixed-share (`build(BASE_SHARE)`): total flat rating identical by construction, stat mix changes: Attack +2% to +17%, Max HP up to -14% (islands 4-6), Speed -8% to +13%, DEF within 3% except island 7 (-15%: Ethereal sets give no DEF). Monster-side unchanged.
- vs gear-backed no-CR (`build()`, live relic file `a8bb8ecaa3`): different idea (stats from curves, not from CR); CR-fitted sheets are 1.1x (island 0) to 8x (island 7) larger.
- **Relic values:** the mix change is small, so a rebuild with the CR-fitted gear model would move values only a little (my estimate, not run). The big question for relic values is which bound to use (CR-fitted vs table-only), not gear details. Coordinator decides; I did not rebuild. To switch: call `region_characters.build_gear()` instead of `build()` in `relic_values.py` (same keys: `stats`, `subrank_idx`, `skill_level`, `skill_rank`, `scale_from_curve`; extra keys are ignored).

## Missing inputs (user could add on the progression page; none personal numbers needed now)
1. **Bless bonus per level** (curve 1153-1158 value at B and its unit; `TbEquipAttributeBlessScaleInfo` shows 1x-3x factor ranges for affix lines, level 0-300): one piece's stat at bless level 1, 10, 70 at Expert gives the unit. Largest unknown for islands 2-7 (players at the III step have bless 70-300).
2. **Which gear is worn per region**: quality mix, item level of normal drops (server side), whether Mythic set pieces are farmed in time (5.4 Hard S runs per piece, 5 slots x 2 sets).
3. **Rolled affix lines**: real lines per piece (the model uses averages); Base-% lines are the biggest swing (10% of base over five pieces on average, up to 12.5% per line).
4. **Real late-region stat screen** (stats and Power at about level 120 and 200): decides CR-fitted vs table-only.
5. **Set choice**: 4pc + 1 effects (skills) are not valued; suit pieces' slot availability (2 pieces of two suits need matching slots, ASSUMED free).
6. Secondary/affix percent lines (crit, block, masteries, RES) are not in the flat sheet; they matter for CR (20% advanced share).
7. Resonance unit (200 = 2%?) and gem inlays (5 per slot, Base-% up to +1,037% on gems in the table: not modelled, unlock conditions 706-770).

## Using both sheets as bounds in the relic values build (added on the coordinator's request)
Switch added to `scripts\relic_values.py` (nothing rebuilt, no relic values file written):
```
python scripts\relic_values.py build                        # unchanged: region_characters.build(...) (default call path)
python scripts\relic_values.py build --sheet gear-fitted    # rating-fitted sheet: region_characters.build_gear()["stats"]
python scripts\relic_values.py build --sheet gear-table     # table-only sheet: build_gear()["stats_table"] (curves + gear, no CR fit)
# add --scratch <dir> to write the file only, touching no manifest/history; --old-model still gives the fixed sheet
```
The diff in `build()` (about 8 lines): the single line `rc = region_characters.build(...)` becomes `if sheet == "default": <that line> else: rc = region_characters.build_gear(); for gear-table set x["stats"] = x["stats_table"]; drop gear_scenarios/stats_table`. The key set handed to `engine\relic_values.mjs` is the same (stats, level, subrank, subrank_idx, skill_level, skill_rank, scale_from_curve); the file's `character.model` text says which sheet was used. `scale_from_curve` in the gear sheets is 1 + average Base-% (resonance + affix + sets), unlike the default. A new session should run the two builds with `--scratch`, then `relic_values.py diff` style comparison, and show the user both; the tier lists should treat the pair as a range.

## Why the fixed-share character carries stats the tables do not explain, and what it means for regions 4-8
- The fixed-share sheet is built backwards: recommended CR x 0.545 = flat rating, whatever the tables say the player can have. At Elite I that matches (Bronze1 account: flat 58% of CR). Further up, recommended CR grows about x7,000 between island 0 and 7 while the sum of level + class curves plus the best table gear grows about x800 (curves x160, gear x1,200, island 0 to 7). The shares then need a base 34x the curve value in island 7 (1.2x, 2.6x, 3.0x, 7x, 12x, 17x, 28x, 34x by island).
- Nothing in the tables supplies that 34x: gear bless levels (unit unresolved), relic stars, skills with rank scale, pets, companions and treasure suits are all outside the flat base the model can derive. Either they really supply most of late-game stats, or the recommended CR is not the share-of-58% quantity measured at Elite I (for example it may be a monster-strength figure). Both readings are consistent with the data I have; the model cannot tell them apart.
- **Consequence:** regions 1-3 (islands 0-2, factor up to 3) are reasonable under either sheet; regions 4-8 depend almost entirely on the choice of bound: stats differ 2x to 8x between the fitted and the table-only sheet, which swings every relic value there (a relic worth a lot on a small sheet is worth little on a huge one). Treat regions 4-8 relic values as a range, not a number, and do not rank relics across regions 4-8 using one sheet only. A real late-region stat screen (see missing input 4) would settle it.
