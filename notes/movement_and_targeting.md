# Grid Movement & Targeting (`TbAiPriorityInfo` & `TbGameSettings.Battle.Ai`)

Read-only comparison of `TbAiPriorityInfo` (`40` rows), `TbGameSettings.Battle.Ai`, and `sim_port\rules\engine_rules.mjs` (`choose` & `approach`) (2026-12-21).

---

## 1. How the Game Does Movement & Targeting (`TbGameSettings.Battle.Ai`) **[T]**

Every cast evaluates `(move_cell, target_cell)` pairs across all reachable cells within `budget` (`MoveDist`) and filters ties sequentially using `TbAiPriorityInfo.AiPriorityTypes`:

- **Player default (`PlayerAiPriorityId = 5`, fallback `6`):**
  `PriorGameCharacterType` -> `MoreHitStatusCount` -> `MoreHitCount` -> `ShorterMoveDist` (or `SaferPos` on fallback `6`) -> `LowerTargetHp` -> `ShorterEnemyTargetPosDistAndSameDir`.
- **Monsters (`MonsterAiPriorityId = 7`, close-range `MonsterNearAiPriorityId = 8`):**
  `MoreHitStatusCount` -> `MoreHitCount` -> `ShorterTargetDist` (or `LeastMoveNearTarget` for `8`) -> `ShorterMoveDist` -> `ShorterEnemyTargetPosDistAndSameDir`.
- **Heals (`CureSkillAiPriorityId = 2`, fallback `3`) & Summons (`SummonSkillAiPriorityId = 36`, fallback `4`, `PlayerSummonAiPriorityId = 33`):**
  Use `StayAwayFromEnemies` (kiting with `PreferredDistance = 2`, `MinClampDistance = 1`, `TooClosePenalty = 1.5`), `PriorCloserTeammate`, and `ShorterEnemyDistToTargetPos`.
- **Taunt (`RidiculeAiPriorityId = 1`):** `ShorterMovedTargetDist` -> `MoreHitCount` -> `PriorTargetEntityPos` -> `PriorCloserTeammate`.
- **Boss / Large-Body (`TbAiPriorityInfo` `10–19`):** `BiggerBodyRange` and `PriorBiggerBodyHitCoverage`.
- **Target Weight Modifiers (`Battle.Ai`):** `FearWeightChange: -0.5`, `SpectralRevivalWeightChange: -1.5`, `CureSummonHpWeightChange: -0.7`, `BuffSummonWeightChange: -1`, `VoodooDollCountWeightChange: 1`.

---

## 2. What `engine_rules.mjs` Currently Implements vs. Missing **[C]**

| Rule / Behaviour | Status in `engine_rules.mjs` | Notes |
|---|---|---|
| `MoreHitCount`, `SaferPos`, `ShorterMoveDist`, `LeastMoveNearTarget`, `ShorterTargetDist`, `LowerTargetHp`, `ShorterEnemyTargetPosDistAndSameDir`, `PriorTargetEntityPos` | **Implemented** | Exact tie-narrowing in `choose()`; `approach()` moves to closest Manhattan cell when no cast is in range. |
| `MoreHitStatusCount`, `StayAwayFromEnemies` | **Implemented** | Added to `engine_rules.mjs` (`540/540` baseline parity preserved). |
| `PriorGameCharacterType` | **Missing** | Needed when player + summons + pets share the grid (`PlayerAiPriorityId = 5`). |
| `PriorCloserTeammate`, `ShorterEnemyDistToTargetPos` | **Missing** | Used by heals (`2/3`) and summons (`36/4/33`). |
| `BiggerBodyRange`, `PriorBiggerBodyHitCoverage` | **Missing** | Multi-cell boss targeting (`10–19`). |
