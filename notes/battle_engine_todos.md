# Battle Engine (`sim_port`) Gaps & Prioritized To-Do List

Read-only audit combining [NEEDS_INGAME_DATA.md](file:///C:/Github/SXS/sim_port/rules/NEEDS_INGAME_DATA.md), [HANDOFF_2026_12_21.md](file:///C:/Github/SXS/notes/HANDOFF_2026_12_21.md), [decipher_status.md](file:///C:/Github/SXS/notes/decipher_status.md), and `data\sxs.db` checks (`TbMonsterInfo`, `TbSkillInfo`, `TbEntityProp`, `TbStatusEffectInfo`) (2026-12-21).

---

## 1. Data-Solvable To-Dos (No In-Game Screenshots Needed)

| Priority | Task | Why It Matters | Data / Files |
|---|---|---|---|
| **1** | **Monster element passives** (`tables_ready`) | Extracted `746` non-default monster entries (`Wind/Water/Fire/Light/DarkDamageReduce`, `ElementResistance`, `KongFuResistance`, etc.) into `decoded_monster_passives`. | [monster_element_passives.csv](file:///C:/Github/SXS/data/monster_element_passives.csv) |
| **2** | **Grid Summon simulation (`mode === "summon"`)** (`done`) | Implemented summon spawning and per-turn attacks in `engine_rules.mjs` (tested with `Stonechief Summon` `10019`: `8,960` DMG on `farm wolves`, `540/540` baseline parity preserved). | [engine_rules.mjs](file:///C:/Github/SXS/sim_port/rules/engine_rules.mjs) |
| **3** | **Fantasia Ascent wiring** (`done` for rank-offset) | Added `fantasia_rank_scale` (`+40%` Expert, `+100%` Champion+) to `battle.rs` and `api.rs` (`cargo test` & `cargo build --release` passed); `decoded_fantasia_floors` (`589` floors) ready in DB/CSV. | [battle.rs](file:///C:/Github/SXS/sim_port/rust/src/battle.rs), [api.rs](file:///C:/Github/SXS/sim_port/rust/src/api.rs) |
| **4** | **Status-driven DRs & trigger heals** (`tables_ready`) | Extracted `549` status prop factor rows (`24000–26999`: `StatusDmgReducePer`, `SuckHpByDamage`, `AttackScale`, etc.) into `decoded_status_effects`. | [status_effects_decoded.csv](file:///C:/Github/SXS/data/status_effects_decoded.csv) |
| **5** | **Equipment Suits (`2pc`/`4pc`) & 5 missing pets** (`tables_ready`) | Wire `data\equip_suits.csv` (`64` sets) into the gear optimizer, and add `Hexitty`, `Nyxarchon`, `Mumpkin`, `Brave Duck`, `Chomusuke` to `scripts\pet_scenarios.py`. | `data\equip_suits.csv`, `scripts\pet_scenarios.py` |

---

## 2. In-Game Verification To-Dos (Needs User Screenshots / Battle Test)

| Priority | What to Check in Game | Current Model Assumption |
|---|---|---|
| **1** | **Battle Test + 1 hard fight** (player-to-monster & monster-to-player hit numbers) | Forward damage checked on 2 hits only; monster-to-player `0` hits verified; monster skill rank assumed `3`. |
| **2** | **Monster skill pick order & resilience drain** | Pick order answered by facts AI001 (all ready skills, slot order; rules engine done; `lib.rs` still casts one; `battle.rs` casts all ready ones but not in slot order, see `unified_engine.md`); resilience drain server-side (1 observation: Frosty Nova `18`/hit). |
| **3** | **Counter reactions & 1-HP survives** | *Light Sword Array*, *Prism Aegis*, *Counter Stance* factors and *HpLimit* / *Shadow Form* durations not in tables. |
| **4** | **Unstable Aura check** | *Unstable Aura* (`0.45` in table vs. `0.40` in old model). *(Settled: Herbote heals every turn below 80% HP.)* |

---

## 3. Exported Tables & DB Tables

- [battle_engine_todos.csv](file:///C:/Github/SXS/data/battle_engine_todos.csv) -> `decoded_battle_engine_todos` (`9` rows)
- [monster_element_passives.csv](file:///C:/Github/SXS/data/monster_element_passives.csv) -> `decoded_monster_passives` (`746` rows)
- [status_effects_decoded.csv](file:///C:/Github/SXS/data/status_effects_decoded.csv) -> `decoded_status_effects` (`549` rows)
