# sim_port: SXS fast build search in JavaScript and Rust (Python-free)

Port of `sim_fast` (grid fight + additive-screen search). Nothing here changes `sim_fast`, `scripts`, `site`, `web`, `engine`.
Model: the same as `sim_fast`; **not verified against the real game** (monster damage ignored, Unstable Aura, Lightning Chain range, ... as in sim_fast\README.md).

## Layout
- `export_data.py` – reads the live Python model once and writes `data\sxs_sim.json` (41 KB: terrain cells, AI priority rules, skill shapes/ranks/damage inputs,
  player base stats + per-charm per-rank stat deltas, charm proc constants, rank curves, monster kinds/stats/layouts per stage, search settings)
  and `data\reference.json` (Python's exhaustive tables, 361 recorded chooser cases with tie sets, Python fight means). Re-run when tables or the character change (16 s):
  `python sim_port\export_data.py`
- `js\engine.mjs` (fight + chooser), `js\search.mjs` (screen, order, charm search), `js\pool.mjs` + `js\worker.mjs` (Node worker_threads / Web Workers, same code), `js\wasm_*.mjs` (WASM glue).
- `rust\` – crate `sxs_sim` (no dependencies; own JSON reader): `src\lib.rs` fight, `src\search.rs`, `src\wasm.rs` (C ABI), `src\main.rs` CLI.
- `web\` – `index.html` (JS in the browser), `wasm.html` (Rust WASM in the browser), `serve.mjs` (static server, `node sim_port\web\serve.mjs 8123`), `sxs_sim.wasm` (built).

## Run
```
node sim_port\js\test_chooser.mjs                 # 361 recorded Python chooser calls: tie sets equal
node sim_port\js\test_fights.mjs                  # fight means vs Python, ms per fight
node sim_port\js\validate_tables.mjs              # exhaustive 1,820 sets vs ref_full.pkl and fast_full_3.pkl
node sim_port\js\accuracy.mjs 10                  # quick/fast/thorough vs exhaustive, 10 seeds
node sim_port\js\node_bench.mjs quick,fast 3      # recommendations, one thread
node sim_port\js\node_pool_bench.mjs 14 quick,fast,thorough 3   # with worker_threads
cd sim_port\rust; cargo build --release --offline
.\target\release\sxs.exe chooser | fights | recommend fast 3 14 | validate 14      # run from sim_port\rust (data in ..\data)
cargo build --release --offline --lib --target wasm32-unknown-unknown ; copy target\wasm32-unknown-unknown\release\sxs_sim.wasm ..\web\
node sim_port\js\node_wasm_test.mjs
```
Same random generator in JS, Rust and WASM: fights are bit-identical across the three (checked on 100 fights and the 200-seed means).
They differ from Python only in tie-break draws (distributions and rankings agree).

## Results (this PC, 8 cores / 16 threads; fight times = mean of the 5 stages, 12 turns)
See `notes\..` / the report. Python figures are those in `sim_fast\README.md` (not re-measured).

| | Python fast | JS Node | JS browser pane | Rust native | Rust WASM (Node) | Rust WASM (browser pane) |
|---|---|---|---|---|---|---|
| one fight, ms | 23.7 | 0.73 | 0.88 | 0.45 | 0.63 | 0.63 |
| slime boss pack, ms | 45 | 1.84 | 2.07 | 1.20 | 1.42 | 1.63 |
| start-up | 8-10 s | about 10 ms (parse, build) | 7 ms | under 15 ms | 12 ms | 12 ms |
| `quick`, 1 thread | 7.2 s | 0.25-0.29 s | 0.31 s | 0.145 s | 0.20 s | 0.21 s |
| `fast`, 1 thread | n/a | 1.13 s | 1.33 s | 0.66 s | 0.90 s | 0.95 s |
| `thorough`, 1 thread | n/a | 3.06 s | n/a | 1.76 s | 2.4 s | 2.5 s |
| 1,820-set exhaustive (15,732 fights), 1 thread | n/a | 15.1 s | n/a | 8.5 s | 11.7 s | 12.0 s |
| `quick`, 14 workers/threads | 1.3 s | 0.05-0.25 s | 0.06-0.17 s | 0.026 s | n/a | 0.033 s |
| `fast`, 14 workers/threads | 4.6 s | 0.18 s | 0.18 s | 0.124 s | n/a | 0.13 s |
| `thorough`, 14 workers/threads | 11.4 s | 0.43 s | 0.46 s | 0.245 s | n/a | 0.32 s |
| exhaustive, 14 workers/threads | 48 s | 1.9 s | 2.3 s | 1.2 s | n/a | 1.6 s |

## Checks
- Chooser: 361/361 recorded Python calls (281 with a move) give the same tie set (JS, Rust).
- Fights: boss stages (deterministic) equal Python to the digit; pack stages within noise (worst 2.6% on 30 vs 200 seeds, sd of the Python mean is 1.5%).
- Exhaustive table vs Python slow table: packs corr(log) 0.9973, same best set, top-20 overlap 16; bosses corr 1.0000, identical top 5. Same vs fast table.
- Search: quick = best set 8/10 seeds on packs (worst 96.7% of best), 10/10 bosses; fast = 10/10 both; thorough picks a set within 1% of the table best (its 4-seed estimate beats the 2-seed table, so "same best" is not a fair test there).
- Expected results reproduced: packs Blazing Fire Ring + Fiery Star Trail + Light of Dawn + Wind's Delight (Raging Wildfire +9%), bosses Light of Dawn + Flame Jet + Wind's Delight + Tempest Sphere (Elemental Harmony +1.3%).

## Not done / caveats
- Chooser tie-set cache (35% repeat rate in Python) not built: a fight is 0.3-1.8 ms, key building would cost about as much as the call. Identical (order, charms, stage, seed, turns) jobs ARE memoised.
- Base stats (sheet + relics) come from the Python export; a screenshot parser must produce the same stat dict (`player.stats`), skill/charm ranks (`skills[].rank`, `player.charm_rank`) and stage list. Only the Sorcerer-path Mage model and the 5 stages are exported.
- Cast logic of some skills is special-cased exactly as in grid4 (Tempest Sphere, Lightning Chain, Cyclone, waves, Energy Burst); a new skill type needs code in both ports.

## Battle engine in Rust (2026-12-18): the single fight engine
`scripts\battle_sim.py` (Python reference), `engine\` (JS port) and the Rust crate now all run the SAME battle model; Rust matches Python/JS bit for bit.
Not the grid fight in `lib.rs` (the 5-stage Technique-set model of sim_fast): that stays separate. Same crate, new modules:

| Module | What | Port of |
|---|---|---|
| `battle.rs` | Unit, hit formula, casts, pets, turn timeline, `run`; Python `random.Random` (MT19937: random, getrandbits, shuffle, seeding); `Trace` for explain; planner flags | `battle_sim.py` Unit..run, `engine\core.js`, `engine\pyrandom.js` |
| `game.rs` | characters, relics, monsters, stages, partners, pets, teams, `ttk_ttd`, `score`, `winrate`, Neumaier `py_sum`; class lines | `engine\build.js`, `battle_sim.py`, `companions.py` |
| `tier.rs` | `best_loadouts` (relic tier list core), `reason_parts` | `battle_sim.best_loadouts`, `tier_list.reason` |
| `pets.rs` | `PetCfg` (the pet planner's globals SHARE, SKL, GS, SUBS, APT, stats-only trick), `pet_run`, planner patches (Sage ally heal, healing counted in time to die), pets bundle merge | `pet_model.run`, `_stats`, `_fix_sage_ally_heal`, `_count_healing` |
| `tsearch.rs` | Technique-set search: setup, score, explain, rank_sets, Charm stage | `engine\search.js`, `build_search.py` |
| `region.rs` | region win rate / lowest Power, battle_check fight and needed, entrance_sim multi-wave fight | `region_sim.py`, `battle_check.py`, `entrance_sim.fight` |
| `api.rs`, `wasm_battle.rs`, `bin\battle_cli.rs` | JSON in / JSON out front (ops: fight, tier, relics, character, with_relics, ttkttd, player); C ABI `sxsb_init/sxsb_call/sxsb_result_ptr`; CLI | new |

Data: `engine\data\game.json` + `rules.json` + `search.json` (as the JS engine reads them) and `data\pets.json` (`python sim_port\export_pets.py`, the planner's current pet list; re-run when `pet_model.py` / `companions.py` change).
Browser: `engine\rust_game.js` (`RustGame.load(wasm, game, rules, player)`) is a drop-in for `engine\build.js` `Game` (the methods `web\compute.js` uses).

Checks (all pass, run `sim_port\check_battle.ps1 [--quick]` from `C:\Github\SXS`; recordings from Python in `engine\test` and `sim_port\data\battle_rec`, regenerate with `sim_port\record_battle\rec_*.py`):
- 558/558 recorded fights bit-identical (369 with random rolls, all classes, PvP, pets, Battle Test); 270/270 time-to-kill/die and win rates, 468 relic sets, 6 characters.
- Tier list core (`best_loadouts`, pool 11, level 5, Mage/Sage/Knight, PvE and PvP): picks and all single-relic gains identical (6/6). 0.4-1 s native, Python 2-4 s.
- Pet planner `run()` 594/594 identical (all 19 pets, 6 classes, level/rank/skill level/share/GS/sub slots/aptitude flat+percent).
- Technique search 550/550 identical incl. the full 715-set rankings and Charm stage (native 3-10 s per full search single thread).
- Region checks 69/69 (region_sim win rate + lowest Power, battle_check fight + needed, entrance_sim multi-wave fights incl. "monsters cast one skill").
- WASM (Node): 270/270 fights; `RustGame` vs JS `Game`: 51/51. WASM is about 1.5x slower than native.
- `powi` is not bit-stable between native and WASM: falloff powers use a correctly rounded `pow_int` (double-double); this also matches Python and V8.
Model caveats are unchanged: not verified against the real game; the Python and JS references are still in the repo.

## Progression planner
`rust/src/planner.rs` (+ `planner/`), data from the Rust builder (from the repo root: `cargo build --release --offline --manifest-path sim_port\builder\Cargo.toml` then `sim_port\builder\target\release\sxs-builder.exe build . sim_port\data\planner_model.json`; details in `builder\NOTES.md`), parity reference from `python ..\scripts\export_planner_model.py --ref-only`; `cargo run --release --bin planner_parity`, then `--bin plan_opt -- 60 8`. See `..\notes\progression_engine_plan.md` section 4e.

## Relic badges: which region, which badge (2026-12-23)
`rust/src/badges.rs`, tables in `data/relic_pulls.json` (`python scripts\export_relic_pulls.py`). Rules: `notes/facts.md` RF005-RF016. Asked through the battle API like every other op (`sxsb_call` in the WASM build, `battle_cli` natively); 1-3 s natively for five regions, so call it from a worker and cache the answer.

Counted: draw odds and all guarantees, duplicates turning into shards, shards of relics not owned yet, stars 0-6, set bonuses (4 owned, all 3 stars, all 6 stars) including sets whose pieces lie in two regions, 20 slots with their own levels, +20% for slotted relics, unslotted relics at the lowest slot level of their element. A new relic costs nothing to level.
Simplified: universal shards only finish star 6 (no 1:1 use for lower stars, no 6-to-1 merge); strength adds the gain of each stat measured alone; a region is added to the split only if it gains more than 0.3%.

Request (only `cls` and `regions` are required):
```
{op: "badges", cls: "Shushi",
 relics: [61005, {id: 61108, star: 2, shards: 95}, {id: 61205, star: -1, shards: 12}],   // star -1 = shards only; shards = total collected, not the rest
 regions: [11, 21, 31],            // open relic regions (TbTreasureGachaInfo ids). Locked ones: leave out, they are never mentioned
 slots: {Wind: [7,7,6,6], Water: [..], Fire: [..], Light: [..], Dark: [..]},   // missing = level 1
 subrank: "Bronze3",               // optional: slot steps above this rank's cap are not offered
 held: {"301": 120, "302": 80, "303": 20, "304": 0, "311": 10}, universal: {"730": 5},
 since: {"302": {"Epic": 3, "Legendary": 40}},   // draws since the last relic of that quality with that badge (default 0)
 first: [304],                     // badges never used yet: their first pull is a sure relic. Default: all four if no relic is owned, else none
 fights: [{boss: 1293, level: 64, team: false} | {stage: "name"} | {opp: "Huwei"}], pvp: false,   // default: the named PvE fights
 by: "strength" | "power",         // what to rank by (default strength)
 skills, stats, base, base_scale,  // optional overrides of the character ("player" op first for another account)
 sets: true, slotting: true,       // switch set bonuses / the slot bonus off
 horizon: 20, far: 300, runs: 300, seed: 1, stats_out: true, target: {id: 62013, star: 0}}
```
Answer: every gain is `{power, strength, stats?}`; strength is in relic page points (100 = 1% better at the chosen fights). Unlike the relic page's figures, which show what putting a relic in a slot adds (20%), these count the whole relic.
```
{by, horizon, now: {owned, power},
 badges: [{badge, name, held, pulls,          // pulls = held / 10
   regions: [{region, island, name, element?, // best first, by the average over the next `horizon` pulls (5 for the Elemental Badge)
     next, next_new,                          // the next pull: expected gain, chance of a new relic (exact)
     mean, mean_sets, mean_new,               // average per pull over the horizon; mean_sets = the part from set bonuses
     curve: [[n, power, strength], ..],       // gain per pull once n pulls are done here
     move: {after, region, ..} | null,        // pulls after which the best other region is worth more
     sets: [{id, name, step, now, after}]}]}],// chance of a set step now and after `horizon` pulls
 plan: [{badge, pulls, gain, one_region, even_split, stays: [{region, island, name, element?, pulls, gain}]}],   // best split of the badges held; gains in the `by` unit
 slot_steps: [{element, slot, to, cost, gain}],   // best next slot level per element: a separate choice, its cost is not in the ranking
 target: {id, name, region, open, star, pulls: [{badge, mean, half, most}]} | null}   // pulls to get it: average, half of players, 90% of players
{error: "plain words"}
```
For a one-line hint use `plan` (it fits the badges in hand); `regions[0]` is the answer for someone who keeps pulling.

The planner (`planner/walk.rs` `pull_relics`) spends badges with the same tables. `combat::relics` (even split) is kept only for `planner_parity`.

Checks: `cargo test --release --lib badges`; `python sim_port\badge_check\compare_prototype.py [1] [3]` (against `scripts\hub_design\relic_pulls2.py`, about 25 s an island); `node sim_port\js\node_badges_wasm_test.mjs`; `python sim_port\badge_check\examples.py` prints advice for five example collections.
