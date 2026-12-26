# Unified engine: checklist for the rebuild and after (2026-12-25)

An index, not a second plan. Detail and work order: `unified_engine_scout.md` (sections 4 and 5), `ue_ledger_ranked.md`.
Items taken from session reports are not independently checked.

## Before building
- [ ] Arena and planner work finished and committed; then record a new baseline (the one in `sim_port/baseline/2026-12-24` is stale).
- [ ] Decisions: scope, unchecked effects, ranking character, old engines. Decided: results must match exactly (no tolerance).
- [ ] Recorded fights: long Daily Dungeon boss, PvP, Legion boss or Arrest, long Battle Test, Knight, Duelist, Sage. Check the 18 new fight records first (`data/update_pull/173_157356/FightRecord`, unopened).

## While building
- Only one session edits `rules_engine.rs` until it is split and holds more than one player (scout steps 2 and 3).
- No new features in the JavaScript copy from the split on; it would be built twice.
- The completeness ledger must reach zero unaccounted items (one test fails on purpose until then).
- Stage rules added to today's engines on 2026-12-25 are not picked by rankings or the planner.
- Arena damage ramp is still typed by hand and counts own turns, not fight rounds.
- Faults found in preparation (`ue_formula.md`, `ue_hand_rows.md`, `ue_account.md`): Hellblood Frenzy, higher skill group shield/summon/stat values, character stat sums.

## After building
- [ ] Rerun ALL rankings against real monster stats (facts RR001).
- [ ] Add upgrade costs to the stat rankings.
- [ ] Replace example class letters on the Classes page with real ratings.
- [ ] Rebuild the planner's fight step, the web build, dungeon data and the WASM exports.
- [ ] Spending play styles become planner settings; rerun the comparison for every class (`spend_strategies.md` is provisional).
- [ ] Recheck gem choice and chest picks, which still use hand-set weights (`resources.md`).
- [ ] Recheck Speed relic scores (PL122).
- [ ] Add a "cheapest way to win, and when" step (`open_items.md`).
- [ ] Delete old engines only after the user says so.

## Other loose ends
- `data/level_props.csv` has 24 outdated rows (arena session).
- Run `python scripts\release_gate.py` after building anything public.
