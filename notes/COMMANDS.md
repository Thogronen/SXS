# SxS Engine & Planner Commands

Quick reference for the unified table-driven engine, calendar, checklist, and verification suite.
Run from `C:\Github\SXS` in PowerShell unless noted otherwise.

## 1. Event Calendar & Daily/Weekly Checklist
Pure table-driven (`data\sxs.db` + `sim_port\data\planner_model.json`). Works with manual inputs (normal mode) or any account JSON.

```powershell
# Normal mode (manual inputs only):
python scripts\event_calendar.py --day 15 --level 75 --rank Silver1 --region US --server-start 2026-12-12

# Account JSON mode with JSON export:
python scripts\event_calendar.py --input captures\live_1226_stats_plan_input.json --window 21 --json captures\calendar_day15.json
```

## 2. Unified Progression + Combat Planner (Through Day 618 / Nova)
One saved day-by-day plan, improved by search and judged by the exact playback; see `notes\year_calc.md`.

```powershell
# Make the plan (slow, once), or take an unfinished one further:
python scripts\year.py captures\day1_input.json --plan captures\my_plan.json --price-guide --json captures\my_plan_days.json | Out-File -FilePath captures\my_plan.md -Encoding utf8

# Update it with today's inventory (about a minute; seconds when nothing differs):
python scripts\year.py captures\today_input.json --plan captures\my_plan.json | Out-File -FilePath captures\my_plan.md -Encoding utf8

# Is the fast playback still equal to the reference?
python scripts\year_parity.py captures\my_plan.json
```

Optional CLI flags on `scripts\year.py`:
- `--days` (how far a new plan goes, default day 618), `--new` (start over), `--seconds 120` (search per season), `--refresh-seconds 15`, `--threads`
- `--rank-bracket 100` (default `100` for Arena/Guild War/Team Challenge bracket)
- `--bounties-per-day 0` (daily Bounty count; server-side, not in client tables)
- `--plot-helps-per-day 0` (daily Guild Plot help count)
- `--market-band low|standard|high` (default `standard`)
- `--min-season-score 0` (optional minimum Season Score target)
- `--no-grid-check` (skip grid combat verification for faster dry runs)

## 3. Database Queries & Coverage Checks
Always query `data\sxs.db` through `scripts\q.py`:

```powershell
python scripts\q.py tables
python scripts\q.py table TbActivityInfo
python scripts\q.py item 118
python scripts\q.py sql "SELECT AssistFriendCoinDailyLimit, FriendCoinWeeklyLimit FROM TbGameSettings"
python scripts\income_check.py
```

## 4. Rust Builder, Tests & Release Binaries

```powershell
# Rebuild planner_model.json after table/builder changes:
Set-Location C:\Github\SXS\sim_port\builder
cargo test --release
cargo run --release -- export ..

# Run sxs_sim tests and build release binaries:
Set-Location C:\Github\SXS\sim_port\rust
cargo test --release --lib
cargo test --release --test round_rule
cargo build --release --bin strength --bin guide --bin plan_opt --bin rules_parity
```

## 5. Grid Combat Rules Re-Export & Rust/JS Parity

```powershell
# Re-export rules_surv.json:
$env:RULES_OUT = "c:\Github\SXS\sim_port\rules\out_all"
$env:SXS_SIM_DATA = "c:\Github\SXS\sim_port\data\sxs_sim.json"
python C:\Github\SXS\sim_port\rules\extract_rules.py

# Verify bit-identical parity across all 5 suites (6,460 fights):
Set-Location C:\Github\SXS\sim_port\rules
$env:RULES_OUT = "c:\Github\SXS\sim_port\rules\out_all"
node test_rust_parity.mjs baseline
node test_rust_parity.mjs surv
node test_rust_parity.mjs kit
node test_rust_parity.mjs stage
node test_rust_parity.mjs effects
```
