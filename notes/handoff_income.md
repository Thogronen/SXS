# Handoff: year planner income (2026-12-26)

## Goal
The year planner (about 400 server days) starts from **day 1 with nothing** and counts every free income source.
The user can type in their own numbers. Success: strength at day 400, how early targets are reached, season scores.

## Read first
- `notes\materials_income.md` (every material: spent on, sources, counted or not; made by `python scripts\materials_map.py`)
- `notes\facts.md` AF021-AF032 (AF032 corrects AF031: there is no stealing from plots)
- `notes\handoff_year_planner.md` (the earlier state of the planner; `notes\year_plan.md` milestones)

## State
Branch `main` at 52ece8a; all planner work is **uncommitted**, and other sessions share the folder.
Last checked: `cargo test --release` 39 + 2 passed, 2 ignored. Latest run: day 399 Power about 75.4M.
Today's account is server day 15 (day 1 = 12 Dec, assumed).

- Builder: `sim_port\builder` (`sxs-builder.exe build . <out>` writes the model, installed as `sim_port\data\planner_model.json`)
- Planner: `sim_port\rust\src\planner\` (`walk.rs`, `guide.rs`, `decide.rs`, `model.rs`)
- Run: `sim_port\rust\target\release\guide.exe <plan_input.json> > <plan.json>` (about 90 s; build about 100 s)
- Account input: `scripts\plan_from_account.py`; `captures\` is private

## Steps
Do them in order; one writer, since they change the same files.

1. **Clean day 1 run.** `guide.rs` already plays a standard account up to today and then applies the user's "real"
   input. Check that it runs with no "real" input at all.
2. **Optional inputs** (default: nothing, as on day 1): plot tool levels and plantings so far, guild boss fights a day,
   plot helps a day, rank (default 100). Existing ones: shop level, token glyph bonus.
3. **Income by source.** Tag each `give()` in `walk.rs` with its source; output material x source x amount over the run.
4. **Coverage check.** Extend `scripts\income_check.py` so a paying table is counted or has a written reason.
   The "counted" marks in `materials_map.py` are hand-written and unconfirmed.
5. **Add sources**, rerunning after each and reporting the change in day 399 Power and materials:
   1. Plot tools (TbLegionMapHangUpToolInfo, Farming / SheepBreeding / ChickenBreeding): levels 2-5 after
      40/160/480/1440 plantings, +10..40% tree material, +30..120% treats. `chests.rs` crops() leaves them out.
   2. Guild boss: 2 fights a day, **both paid**: 150 Guild Token, 10 Dawnium, 10 Contribution Point each; on a kill
      100 Guild Token and 1 Destiny Fruit (rules 40001-40005). Also guild work bonus item drops.
   3. Helping on plots: 1 Affection Token per help. No daily limit, but a timer per plot
      (LifeHangUpOperationTimeRange 1800-3600 s, probably that timer: unverified).
   4. Bounties (TbArrestMonsterInfo, rules 2870/2871: 30 Affection Token and Rolla), guild war by guild rank
      (TbLegionFightResultAwardInfo; only the losing minimum is counted now), timed mail.
   5. Team challenges and rankings at rank 100; events that have run or are running. Leave future events out.
6. **Then check:** the plan is about half a free player's Power near days 126-132 (7.5-9.4M against 14-21M), so
   levelling or income is still short; the Ignis I wall (0% win, days 316-399); today's start gap (-16k Power).

## Decisions (do not reopen)
- No hand-written strategy rules: the engine decides what is worth it. Tables first; ask only what tables lack.
- No stealing from plots. The user's own ranks run about 20-50; plan with 100.
- The long-run goal includes all Fantomon trees (about 286k material against about 15.8k planned in 400 days).

## Open with the user
- How many helps and bounties a day.
- A remark about something that may reset or stay "in the morning" (tokens or not) was unclear: ask if it matters.
- Shop level and the daily planting limit are unconfirmed.

## Limits
No commit or baseline without the user's go-ahead. Never touch the game or its servers. No stash, reset or branch
switch. Don't read `data\json` or `data\exports` directly (use `scripts\q.py`).

## Check
`cargo test --release` in `sim_port\rust` passes; `python scripts\income_check.py` exits 0; a day 1 run finishes
and lists income by source.
