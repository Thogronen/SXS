# Handoff: Day-1 F2P Progression Gaps

> Updated 2026-12-28. The five causes in the first version were checked against tables and code. Facts: `notes/facts.md` FG001-FG035.

## Before and after (free run, 1 round; 'now' is the 214-day plan of 2026-12-28)

A longer plan holds back season-only upgrades, so a 46-day plan is higher on day 46. Differences under about 5% between runs are noise.

| Day | Chart, free row | First version | Now | 46-day plan |
|---|---|---|---|---|
| 1 | 28-30k | 18.9k | 23.7k | 23.7k |
| 2 | 45-50k | 41.9k | 46.9k | 47.2k |
| 3 | 58-62k | 58.5k | 74.2k | 74.6k |
| 4 | 90-110k | 95.5k | 115.4k | 116.7k |
| 6 | 135-160k | 142.3k | 167.3k | 169.2k |
| 7 | 180-215k | 162.8k | 203.2k | 209.1k |
| 11 | 260-299k | 255.0k | 280.0k | 282.5k |
| 15 | 520-590k | 434.4k | 597.1k | 620.2k |
| 20 | 820-900k | 655.5k | 833.5k | 884.5k |
| 30 | 1.7-1.9M | - | 1.71M | 1.76M |
| 46 | 4.0-4.2M | - | 3.25M | 4.16M |
| 47 | 1.85-2.0M | 1.70M | 1.94M | - |
| 60 | 4.0-4.2M | - | 3.32M | - |
| 80 | 9-10M | - | 8.57M | - |
| 98 | 16.7-17.6M | - | 14.13M | - |
| 103 | 19.5-21M | - | 15.61M | - |
| 113 | no free row | - | 25.50M | - |
| 114 | 7.2-8.15M | 5.62M | 6.39M | - |
| 116 | 9.04-9.64M | 6.01M | 6.96M | - |
| 119 | 10.6-11.2M | 6.73M | 8.56M | - |

### Latest (2026-12-28, after FG039 to FG043; one solver round, no fight checks)
| Day | Chart | Before | Now, 214-day plan |
|---|---|---|---|
| 46 | 4.0-4.2M | 3.25M | 3.64M (a 46-day plan: 4.64M) |
| 47 | 1.85-2.0M | 1.94M | 2.07M |
| 60 | 4.0-4.2M | 3.32M | 3.76M |
| 80 | 9-10M | 8.57M | 11.35M |
| 98 | 16.7-17.6M | 14.13M | 20.23M |
| 103 | 19.5-21M | 15.61M | 22.09M |
| 114 | 7.2-8.15M | 6.39M | 7.39M |
| 116 | 9.04-9.64M | 6.96M | 8.05M |
| 119 | 10.6-11.2M | 8.56M | 9.45M |
| 150 | - | 29.5M | 39.0M |
| 213 | - | 124.2M | 221.7M |

The cause was income the exporter wrote but the year planner never read, above all repeating achievements for relic pulls and prayers (FG041).

## Done
1. **Model and command check.** `planner_model.json` rebuilt without `--cached-regions`; `tier_gear()` does not panic. The reply check names the commands that answer.
2. **Destiny Fruit: not a problem.** 6 left on day 114. It peaks near 120 on day 57 and is spent. No cap added.
3. **Cooking.** Dishes were already eaten. Shop dishes (Arena Shop, Mysterious Merchant) were skipped and are now options.
4. **Gear.** Worn quality already came from the tables; Blue/Purple is only a fallback. Missing were the two Daily Dungeon runs a day for sale. The plan now decides on which island to spend each run, wears those pieces and melts spares.
5. **Ability trees and related.** Trees were already wired. Fixed: guild stations (60 times too low, not 6), Library totals and gates (`guild.rs`), affinity per companion, class levels from badges (`classes.rs`), tradable tree materials.
6. **Also fixed.** Equipment Cabinet grades (were all given for free), dungeon ore (every island every day, twice over), Arena challenge tokens, Quest Scrolls, a rank can be taken as soon as its needs are met.

Every purchase is only an option with its table price and limit. The solver decides.

## Claims in the first version that were wrong
- Fruit hoarding, dishes never eaten, gear quality fixed at Blue/Purple, `b.trees` empty, the 6x station undercount, and `TbAppearancePropInfo.Exp` (its columns are `Level, Attribuate, ItemInfo`).

## Left
- **Latest full run (FG061):** below the chart on day 46 (5% under its low end), days 116 to 119 (6 to 8%), day 127 (5%) and day 1; at or above it elsewhere. Cause of the remaining shortfall is not established.
- **Fixed since FG048 (see FG049 to FG060):** gear Refinement is modelled (never chosen), shared Trading Post tax bands, daily reward ladders, season score is calculated, Demon Battlefield layers go by Power, the rank hold-back rule is gone.
- **Speed (open, 2026-12-28):** the single solve is nearly all the run time. Testing another solving method. Then parallel Power gains and fewer unknowns. The user wants a decision every day instead of the hand-picked 1/3/7/28-day spacing in `Calc.grid()`.
- **Since FG061:** Skill Shard Vouchers count toward Power (FG064); the plan is stable between runs (FG070). Tests pass with both (test_progression, test_rank_robust, income_check, engine 59, builder 6).
- **Next, agreed with the user:** (General Shop buy list done, FG072; not in the hub pages) (Mysterious Merchant offers done, FG073) class levels from voucher shards; days 116 to 127.
- **Slow:** a decision every day over 60 days had not finished after over an hour (about 4 minutes with 24 decision days).
- **Still a made-up rule:** Legion Boss layer rewards are spread on a guessed level curve.
- **Achievement kinds not counted:** listed by `scripts/income_check.py`. Class level achievements (badges every few levels) and the Destiny Fruits of the Demon Battlefield are the ones worth adding first.
- **Day 1.** Level 20 against the chart's 27 (24.3k against 28 to 30k).
- **Not modelled:** the Mysterious Merchant's ingredients, his Mythic Fantomon, Molly's other shops, Divine gear (Nightmare, season 3 on), selling spare Mythic pieces and shards, side quests, Companion adventure refresh, battle pass levels, picking the best commissions.
- **Unverified:** the plan sells cooking ingredients for most of its Dawnium and assumes there is always a buyer. Lost Goddess Statues off the main islands are taken at the quick-clear Power.
- Region fights are not checked in these runs (`--no-grid-check`).
- `scripts/precompute_curves.py` writes into `site/`, which this work may not touch, and its curves reach Nova. It was run on a scratch copy only.

## Build, Test & Benchmark Verification
1. Rebuild `strength.exe` (and `sxs-builder` if touched).
2. Run `cargo test --release --lib`.
3. Run `python scripts/income_check.py`.
4. Re-run `scripts/precompute_curves.py`.
5. Compare Day 1–114 EoD + Day 47 / Day 114 resets against Solaria F2P charts in `C:\Users\Thomas\.gemini\antigravity\brain\000d4348-7d59-42ec-9112-dd45047bc27d\scratch\community\`:
   - Day 1: Lv 27 `28k–30k` (Guild Hall Lv 3)
   - Day 2: Lv 37 `45k–50k` (Guild Hall Lv 4)
   - Day 3: Lv 40 `58k–62k`
   - Day 4: Lv 45 `90k–110k+` (Guild Hall Lv 5)
   - Day 6: Lv 53 `135k–160k`
   - Day 7: Lv 57 `180k–215k`
   - Day 11: Lv 70 `260k–299k`
   - Day 15: Lv 79 `520k–590k+` (Guild Hall Lv 9)
   - Day 20: Lv 90 `820k–900k+` (Expert III; Guild Hall Lv 10)
   - Day 47 Reset: Lv 102 `1.85M–2.00M`
   - Day 114 (S3 start): Lv 133 `7.20M–8.15M`
   - Day 116: Lv 138 `9.04M–9.64M`
   - Day 119: Lv 142–143 `10.6M–11.2M`
