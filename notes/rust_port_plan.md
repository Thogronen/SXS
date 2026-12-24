# Plan: replace Python with Rust/WASM (2026-12-23)

Goal: no Python anywhere, no hand-set game values, one engine that can say why it did something.
Objective for the engine (user): as strong as possible while efficient; targets are a floor; keep something for next season; free run before paid.

## Rules for every session
- Nothing is committed yet. All sessions share this checkout: stay inside your own files. No stash, reset, checkout or branch switch.
- Do not delete Python. It is the reference until its replacement matches; deleting needs the user's yes.
- Release gate (`notes\release_gate.md`) still applies. Read `CLAUDE.md` for the data rules.
- No new downloaded dependencies without asking the user.

## Phase 1 (running together)
| Stream | Owns | Done when |
|---|---|---|
| A. Data builder in Rust | `sim_port\builder\` (new crate) | writes a `planner_model.json` equal in value to the Python one, from a given data root |
| B. Spending decisions | `sim_port\rust\src\planner\`, `planner.rs`, `notes\decision_engine.md` | reserves and purchases are judged over a lookahead, each with a stated reason |
| C. Value check | `notes\typed_values_check.md` (read-only otherwise) | every value in sections 4 and 6 of `notes\typed_values.md` has a source or "not in tables", with a range |
| D. Python inventory | `notes\python_inventory.md` (read-only otherwise) | every script marked live, reference or one-off, with its port order |

## Phase 2 (after A matches)
- Move the section 2 values of `typed_values.md` into the builder (one owner: the builder stream, plus the matching `model.rs` fields after B is done).
- New tests in Rust that replace the Python parity reference (`planner_ref.json`).
- Tests that fail on game names, IDs or unexplained numbers in engine code; an old and a new patch both build.

## Phase 3
- Section 3 choices decided by search (setup search: skills, charms, relics, Fantomon; then invest).
- Port the rest in the order D gives: build chain (`build_db`, decode), public build and release gate, site and wiki exporters, pet model, screenshot readers.

## Known gaps after 2026-12-23
- No Dawnium is held back at all: no rank costs Dawnium, so the promotion hold never applies to it. The old "1,000 reserve" was only a sentence.
- The upgrade score (Power over share of held stock) and the island and Dawnium scores (Power now per coin) look no further than today.
- Stamina: regen stops at 300, holding cap 1,200 (`TbItemCountLimitInfo`). Both are typed, and the walk never banks stamina above 300 on purpose.
