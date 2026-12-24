# One fight engine: where things stand (2026-12-24)

User direction (2026-12-24): work toward one new unified engine; do not patch the old ones. See also `rust_port_plan.md` (no Python) and `engine_audit_2026-12-22.md` section 6.

This is a map and a proposal. Nothing here has been built or moved. No engine is verified against the real game.

## Today: four fight models (Rust), plus copies

| Model | What it is | Used by | Copies |
|---|---|---|---|
| `rust/src/rules_engine.rs` | grid, one player against monsters, skills and Charms as data rows | `rules_search.rs`, `rules_parity` | `rules/engine_rules.mjs` (bit-identical) |
| `rust/src/battle.rs` | turn timeline without a grid, several units a side, PvP | `api.rs` (so the web build), `game.rs`, `pets.rs`, `region.rs`, `tsearch.rs`, `planner/combat.rs` | `engine/core.js`, `scripts/battle_sim.py` |
| `rust/src/royale.rs` | grid, monster group against monster group (arena vote) | `royale` binary; dungeon rooms being linked by another session | - |
| `rust/src/lib.rs` | first grid engine, five test stages | `search.rs`, `main.rs`, `wasm.rs` (`web/wasm.html` test page) | `js/engine.mjs`, `scripts/grid_sim.py` |

## Monster turns (facts AI001)

| Model | Skills per turn | Order |
|---|---|---|
| rules_engine | every ready one | slot (as measured) |
| battle | every ready one (`mon_one_skill` is an optional sensitivity run) | by the engine's own value score, not slot |
| royale | not checked | not checked |
| lib | first ready one only (wrong) | - |

## What only one of them has (from reading headers and keyword counts, not a full audit)

- Only `battle.rs`: relic effects, PvP, partners, pet fights as the planner uses them, waves and entrance checks, rank scale (Fantasia), round limits.
- Only `rules_engine.rs`: class skills and Charms as data (426 of them), grid movement and areas, summons, knockback and stances, monster statuses on the player, pretend teammate (facts SW026).
- Only `royale.rs`: monster against monster, newer target choice (aims at a target's centre square, facts from the arena captures: 85% match), floor and ground patches, hit delays.

## Proposal

Base: `rules_engine.rs`. It is the only one where a new skill is a data row and not new code.

1. **Freeze the old ones.** No behaviour changes to `lib.rs`, `battle.rs`, `engine.mjs`, `core.js`. Fixes go into the base.
2. **Write the shared contract:** what a fight takes (units with stats, skills, effects, a floor) and returns (damage, survival, turns, log). Both the planner and the pages call only this. Today each caller builds `battle::Stats` and `Skill` itself.
3. **Move in what the grid engines know** (small): centre-square aiming and hit delays from `royale.rs`, checked against the captured fights.
4. **Move in what `battle.rs` has**, one feature at a time: relic effects as data rows, then pets and partners, then waves and region checks, then PvP. Each step compares the old and new answers on the same builds and records why they differ; they will not match bit for bit, because one has a grid and the other does not.
5. **Switch callers** one at a time (`region.rs`, `pets.rs`, `tsearch.rs`, `planner/combat.rs`, `api.rs`).
6. **Retire** `lib.rs` first (nothing player-facing found on it), then `battle.rs` and the JavaScript and Python copies. Deleting needs the user's yes.

The JavaScript rules copy stays as the second opinion until the base has its own recorded tests.

## Open questions for the user

- Speed (answered 2026-12-24, rough): no quick estimate mode planned. Both engines ran well under 1 ms a fight on one core (planner engine 558 recorded fights in 0.3 s; rules engine 1,920 test fights in about 1.1 s; different fights, so not a like-for-like test). The planner asks 6 fights per check and caches them. Not measured: how many checks one plan makes, or large fights with many units. Revisit only if a plan becomes slow.
- What counts as "right" when old and new disagree? Recorded fights from the game are the only real judge, and there are few.
