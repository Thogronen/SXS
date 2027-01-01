# Working on another computer

The repository is private and must stay so: older commits hold raw game tables and text.

## Set up (Windows)
1. Install Git, Rust (1.100 or later, with the Visual Studio C++ build tools), Python 3.14 and Node 24 (Node only for the website).
2. Clone to the same folder, because 72 files hold fixed paths:
   `git clone https://github.com/Thogronen/SXS.git C:\Github\SXS`
3. Build the planner (about 2 minutes), from `C:\Github\SXS\sim_port\rust`:
   `cargo build --release --bin year_plan`
4. Check it, from `C:\Github\SXS`. The score must be 22.725375:
   `sim_port\rust\target\release\year_plan.exe play plans\current\model_719.json plans\current\plan_719.json plans\current\played.txt`

Quicker builds while trying things (about 20 seconds; the program runs a little slower): set
`CARGO_PROFILE_RELEASE_LTO=off` and `CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16`.

## What is there
- `plans/current/model_719.json`, `plan_719.json`: the planner's prepared input (from our own tables) and the current Sorcerer plan.
- `plans/current/model_214.json`, `plan_214.json`: the first 214 days, for short tests.
- Branch `faster-solver`: the quicker strength calculation and the solver in stretches of days, still being tested
  (`notes/faster_solver.md` on that branch).

## What needs the first computer
Anything that reads the game database (`data\sxs.db`) or the decompiled code: new game data, model repairs in
`scripts/year_calc`, `sim_port/builder`, `scripts/q.py`. Make the new input there and push `plans/current`.
To do this elsewhere too, copy `data\sxs.db` (about 110 MB) by hand; the builder also needs `data\json` and `data\strings_en_zh.csv`.

## Two computers
Pull before starting, push when stopping. Heavy planner runs: one at a time, and keep at least 2.5 GB of memory free.
