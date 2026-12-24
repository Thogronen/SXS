# Data builder in Rust (stream A), 2026-12-23

Port of `scripts\export_planner_model.py` and what it pulls in. No crates, no SQLite: it reads `data\json`, the CSVs,
the placement files and the unlock cells directly.

## Fixes that differ from Python on purpose (2026-12-23)
The default build has these, and `sim_port\data\planner_model.json` is a default build (running the Python
exporter over it would drop the new blocks). `--python-parity` leaves the fixes and new blocks out. Do not check parity
against that file: run the Python exporter to another path and compare with that. Checked 2026-12-23 after the last
exporter changes: 757,164 values, 0 differences, 59/59 blocks. The default build equals the current
`planner_model.json` (768,121 values, 0 differences).

| field | change | planner |
|---|---|---|
| `regions[].rcmd` | new: CombatRatingLevelValues[RecommendCombatRatingIndex], 0 if none (src\fight_rules.rs) | planner, optional |
| `gap` | new: {upper, bands: {level: [[RangeLimit, A, B]]}}, all-zero levels left out; bands equal `sim_port\data\suppression.json` | planner, optional |
| `groups[].elm` | new: element -> damage taken (1 - Value) from the monster's passives, 31 groups; read from fight_entities.jsonl, absent without it. Assumes the status sits on the passive skill itself (true of all today) | planner, optional |
| `chests` | new: {chest id: {give: {item: expected count}, choose: [{item: count}], picks}} for the 811 chests that cost only themselves; class rules taken for the Mage; pity minimums and rank multipliers not applied | planner |
| `island` | adds the coin shops `kingdom_offers.csv` lacks (map 25, coin 41, 40 lines), from TbMapNationShopInfo; a test (`cargo test`) checks the same derivation reproduces the CSV for its 8 islands | reads it already |
| `unlock` | new: [name, stat curve, map, level needed, journal item, count] for the 24 partners 8401-8455 (src\unlock.rs); map 0 for Reina and Akane, whose waiting condition names no map | planner |
| `pet_roll` | new: {item, level, every, rows} for the Fantomon summon (src\pet_roll.rs); the chest comes from TbGachaInfo GachaType Pet, its open level from condition 3050 (typed id, facts PT025; the chest also needs home furniture 4017) | planner |
| `partner_rewards` | new: per partner {met, levels, story} one-time items from profile pages and story dialogues (src\partner_rewards.rs). Every dialogue with a reward is gated, so `met` is empty; `levels` wait for affinity only, `story` also or only for a region or player level | planner |
| `level_achievements`, `partner_achievements` | new (src\achievements.rs): player-level rewards [level, repeat step, repeat count, items] and per-partner affinity rewards [name, affinity level, items]. Claim rules read from the client parser; claim order inside a group not verified | planner |
| `mop_up` | same shape, new values: one tool = one hit of average damage (MU001, 11 today) x attack-rule count, plus break rewards x damage / Durability (MU002). `measured_hit` is used only for parity. | reads it already |
| `astral_ladder` | new: [[Astral Pact level, MaterialAmount, {prop: value}]], all 520 levels, table values (bp for percents) | value-check / planner |
| `seasons[].equip_cost`, `relic_cost`, `pet_exp` | new, one entry per season level from 1: {item: count}, {item: count}, cumulative Exp | planner |
| `seasons[].equip_cap`, `relic_cap`, `pet_cap` | new, by player season level from 0, like `skill_cap` (0 for seasons 6 and 7: that is what the rows give) | planner |
| `seasons[].equip_poses`, `star_divisor` | new: the gear positions of the cost rows; `SourceStarRateMatrial` as is (its scale is unverified, facts AP001) | planner |

Object XP by sub-rank (XP003) is now in the Python exporter too, as `table_rules.object_xp` (src\table_rules.rs).
Assumed here: overkill damage on a break is ignored; free chests stay left out. Ids set by hand: level curve 100
(mop-up attack and crit). Relic sources of the Bed bonus are already in `relics`.

**Parity no longer passes (2026-12-23 evening):** the builder derives the islands from TbTreasureGachaInfo and, with island 25's
files now extracted, includes it (941 regions); the Python exporter still has 836. The 1,421 differences are from that.

## Use (from C:\Github\SXS)
```
cargo build --release --offline --manifest-path sim_port\builder\Cargo.toml
sim_port\builder\target\release\sxs-builder.exe build <data root> <out.json> [--rules <rules.json>] [--cached-regions]
sim_port\builder\target\release\sxs-builder.exe compare <a.json> <b.json>
```
`compare`: objects by key in any order, lists in order, numbers bit-equal. Exit 1 on any difference.


## Result
| Data root | Against | Values | Differences |
|---|---|---|---|
| `.` | a fresh Python run written to another path | 757,164 | 0 (with `--python-parity`) |
| `.` `--rules` | `engine\data\rules.json` | 53 | 0 |
| `data\public_root` | Python run on the same mirror | 748,310 | 0 |

The `data\public_root` row and the 5,792 figure were measured before the `table_rules` changes and were not re-run.
Python still falls back to 42 days for a season with no entry in `length` (two places in events); copied as is.

The two roots differ from each other in 5,792 values. 1 and 1.0 would be tallied separately; there are none.

## Not ported
- `--ref` (`planner_ref.json`): accounts, fights and relic cases computed by the Python model. It needs `sim_account`,
  `power`, the fight sim and `expected_stats`. `export_planner_model.py --ref-only` still writes it. Phase 2 replaces it with Rust tests.
- The rest of `engine_export.py` (`cases.json`, `builds.json`, `game.json`): only `rules.json` was in scope.

## Where it behaves differently from Python (same output today)
- Regions are computed from the placements every time. Python reuses `data\planner_regions.json` if it exists, so a
  stale cache would change its output and not this one. `--cached-regions` (and a root without the placement files)
  reads the cache instead.
- Partner and dish stats read any curve in `level_props.csv`. Python only sees the curve ranges it happens to preload.
- Missing data stops the run with a panic message.

## Inputs still made by Python
`data\level_props.csv`, `items.csv`, `strings_en_zh.csv`, `game_names.csv`, `affinity_partners.csv`,
`kingdom_offers.csv`, `data\entities\*`, `work\cfg\unlock\*.g.bin`. Retiring Python needs those producers ported too.

## In use since 2026-12-23
`scripts\public_build.py` (on the released mirror) and `scripts\update_game.py` build `planner_model.json` with this crate.
A build takes 3 to 4 s; the Python export took 78 to 83 s on the same machine (three runs each). On the release mirror
`--python-parity` equals Python (751,591 values, 0 differences).

Still depends on Python: release snapshots lack `map_instances.jsonl`, `work\cfg\unlock` and `fight_entities.jsonl`, so the
mirror reads `data\planner_regions.json` (written by `export_planner_model.py --ref-only` in `update_game`, with no
island 25) and has no `groups[].elm`.

## Copied hand-set values
Listed at the top of `src\world.rs`; also inline: `KIT` (account.rs), `measured_hit` (economy.rs), curve ID ranges,
`assumed` (main.rs), shop, chest and reward-rule numbers. Nothing new was added. Moving them is Phase 2
(`notes\typed_values.md`).

## Copied although it looks wrong or fragile
- Vault companion gifts: the average count uses only the first offer found for each gift.
- Vault chance: within one group, per-item chances are averaged, not added.
- Battle pass: a reward rule listing the same item twice keeps only the last amount.
- Bingo draws: Daily tasks count 7 times, Weekly tasks once.
- Mop-up: each tool of a dungeon rescales the same totals, so a second tool would scale already scaled numbers
  (every dungeon has one tool today).
- Commissions: groups past the eighth map are dropped, and the map list is typed.
- `Days`-style unlocks on map 10 are always open; unknown conditions (story keys) never block.
- Guild Shop: a line listed twice counts once.
- Legacy gear set ignores the level limit and forces `oc` 1100.
- Season without a next dated season lasts 42 days.
- Arena award: rank 100 row, `PlanesCount` 1.

## Also noticed (not touched)
`sim_port\rust\src\json.rs` misread `\r`, `\b`, `\f` and surrogate pairs; fixed 2026-12-23, with a test in that file.
The builder has its own reader (`src\val.rs`), which also keeps ints and floats apart.
