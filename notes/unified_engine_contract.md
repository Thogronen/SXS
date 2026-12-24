# Unified engine: the contract (draft, 2026-12-24)

What one fight takes and returns, and how each current caller moves onto it. Nothing here is built.
Companion files: `unified_engine_features.md` (the four engines compared), `unified_engine_worklist.md` (order of work, speed, baseline).
Marks: **[code]** verified in the source, **[measured]** measured here, **[game]** backed by a fact in `facts.md`, **[proposed]** a design choice, **[assumed]** not checked.

## The pieces [proposed]

The engine is more than the fight loop. Today the same account can reach a fight with different numbers depending on who asks **[code]**, so the contract covers three layers:

1. **Tables**: everything read from the game, loaded once per game version. No hand-set values.
2. **Account to unit**: one function that turns a player's account (level, rank, classes, gear, relics, pets, companions, skills, Charms) into the unit that fights.
3. **Fight**: units and an encounter in, a result out.

Power (the game's combat rating) stays a separate function beside layer 2: it reads the same account but runs no fight.

### Who builds units today [code]

| Place | Builds | From |
|---|---|---|
| `planner/combat.rs` `account` | progression planner's player: one Mage kit | `data/planner_model.json` |
| `game.rs` `character`, `with_relics`, `plan_stats` | web build's player, relics, pets, teams | `engine/data/game.json` |
| `tsearch.rs` `setup`, `skill`, `effect` | technique search's player and Charms | `engine/data/search.json` |
| `region.rs` `player_stats` | class sheet scaled to a Power figure | `game.json`, constant `POWER_NOW = 93500` (hand-set) |
| the grid engine | takes a prepared "player" block | `data/sxs_sim*.json` |

## Request [proposed]

```
Fight {
  sides: [ Side { units: [Unit] } ]          // two or more
  encounter: Floor { ground, placements, waves: [[Unit]] }
  rules: { kind: Pve | Pvp | Arena,
           limit: FightRounds(n) | OwnTurns(n),
           power_gap: [you, them],
           round_buffs: [id], suppression_bands (only if the engine computes the gap) }
  seed: u32
  detail: Summary | Log
}

Unit {
  stats            // the finished sheet, every permanent bonus already applied
  level, rank_scale, body (squares), element passives
  position, facing               // optional: the encounter places it otherwise
  skills: [ {id, rank, level} ]  // in slot order
  charms: [ {id, rank, level} ]
  relic_effects, gear_set_effects, passives
  pet: { assist, skill level } | none
  control: PlayerAi | MonsterAi  // one behaviour per kind, not two inside one engine
  invulnerable: bool             // for the "time to kill / time to die" measurements
}
```

Batch form: `run_many(tables, [Fight], threads)`. Working memory is owned by the engine, one per thread, and tied to one set of tables (reusing it across tables crashes today, **[measured]**).

## Result [proposed]

```
Result {
  winner side | timeout, round reached, waves cleared
  per unit: dealt, taken, healed, hp_left, max_hp, turns_taken, death_turn
  dealt_early          // first 4 own turns (rules_search uses it)
  casts_missed
  share_enemy_hp_removed
  per skill: casts, hits, procs, damage   // tsearch "explain" uses it
  unsupported: [what the engine could not simulate]
  log: [events]        // only when asked
}
```

Averaging over seeds, win rates, time-to-kill and scores are built **on top** of `Result`, in one place, not inside the engine.

Rules that hold for every request **[proposed]**: same request and same tables give the same result on every machine and thread count; no global switches (`RECORDED_RULES` becomes a field or goes away); anything not simulated is listed in `unsupported`, never silently replaced.

## Callers

Numbers in the last column are the work items in `unified_engine_worklist.md`.

| Caller | What it asks today [code] | On the contract | Gaps to close first | Items |
|---|---|---|---|---|
| **Progression engine** (`planner.rs`, `planner/walk.rs`, `decide.rs`, `hunt.rs`, `guide.rs`; programs `plan_opt`, `guide`; browser planner page [assumed]) | `walk::fight_win` -> `combat::fight(build, account, stage, level, rank, recommended Power, 6 seeds)` -> win share; 0.5 or more counts as beaten. `combat::toughness` orders a region's fights. `combat::power` (no fight) drives every purchase. | Layer 2 from the planner's `Build`; a `Fight` per seed with waves and `power_gap`; win share computed by the caller. Its cache key becomes a hash of the finished unit and encounter. | waves, power gap and level gap on the grid; monster skills as full data instead of one single-target hit; every class and Technique choice; relic and gear set procs; speed (see the work list). Today's cache key leaves out which gear is worn, so a gear change can reuse an old answer. | 3, 6, 7, 10 |
| `planner/combat.rs` | builds the account, runs `region::entrance_fight_rules`, retries each 4-piece set | becomes layer 2 plus a thin caller | as above | 3, 10 |
| `region.rs` | `win_rate`, `lowest_power` (bisection), `check_fight`, `needed`, `entrance_fight` | each is a loop over `Fight` | waves, power gap both ways, a Power-scaled unit builder without the hand-set 93,500 | 6, 10 |
| `pets.rs` | `pet_run`: time to kill and time to die against 40 rounds, expected values, first two units unkillable | `invulnerable` units, `limit: FightRounds(40)`, `detail: Summary` | pet assist and pet team skills on the grid; companions as units; an expected-value answer or enough seeds | 5, 8 |
| `tsearch.rs` | thousands of `run` calls: win rate and turns per skill set; `spread` halves skill areas; `explain` wants per-skill totals | real placements replace `spread`; `per skill` result replaces `Trace` | real placements for every region encounter; Charm procs from data rows; speed | 4, 7, 9 |
| `api.rs` (web build) | ops `fight`, `ttkttd`, `petrun`, `tier`, `badges`, `pets_tierlist`: time to kill/die, win rate, PvP | same requests, new numbers underneath; keep the JSON shapes so pages do not change | PvP and several players on the grid; partners; Fantasia waves | 8, 11 |
| `badges.rs` | `gm.score` (from time to kill/die) as the strength of a stat list, very many times | score built on `Result` | speed above all | 9 |
| `rules_search.rs` | `run_fight_pet` with 4 skills + 4 Charms, stage, seed, turns; reads dealt, early, missed, HP left, death turn, taken | closest to the contract already | only the request type changes | 2 |
| `royale` program | `fight(data, rules, group A, group B, seed)` -> winner, rounds, survivors, HP; `--log`, `--replay` | two monster sides, `kind: Arena`, round buffs | one monster behaviour shared with the grid; log format kept for comparing with captures | 4, 12 |
| `rules_dungeon` program | grid fights with and without arena-behaviour monsters on recorded rooms | a `Fight` on a recorded floor | the two behaviours merged | 4 |
| `search.rs`, `main.rs`, `wasm.rs` (first engine) | `run_fight` -> damage | retire | nothing the grid lacks | 13 |
| browser builds (`wasm_battle.rs`, `wasm_search` in `rules_search.rs`, `wasm.rs`) | wrap the above | one export of the contract | build and page wiring | 11 |

## Exporters: inputs still written outside Rust [code]

"No Python" also means replacing what writes the engine's inputs:

| Input | Written by |
|---|---|
| `sim_port/data/sxs_sim*.json` | `sim_port/export_data.py` (243 lines), `export_dungeon.py` |
| `sim_port/rules/*/rules_*.json` | `sim_port/rules/extract_rules.py` (805) |
| `data/royale.json`, `royale_pve.json` | `scripts/royale_export.py` (650), `sim_port/export_royale_pve.py` |
| `sim_port/data/planner_model.json` | `scripts/export_planner_model.py` (1,224) |
| `engine/data/game.json`, `search.json` | `scripts/engine_export.py`, `search_export.py` [assumed from their names and references] |
| `sim_port/data/pets.json` | `sim_port/export_pets.py` |

`extract_rules.py` also holds hand-written rows and values (`rules/hand.json`, `patched_rows.json` sit beside it) [assumed: not read]; "no hand-set values" needs that reviewed.
