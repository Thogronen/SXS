# Handoff: rebuild the arena monster decisions from the game's tables (2026-12-25)

## Task
The arena engine (`sim_port/rust/src/royale.rs`, data from `scripts/royale_export.py`) decides what monsters do by rules guessed from recordings. Replace them with the game's own priority lists and settings, and check them decision by decision. Do not tune to winners.

## Rules
- Project `CLAUDE.md`. Rust only, in-game names only, no hand-set numbers (label anything assumed), no commits unless the user says so.
- `captures/` is private (login data). Never print ids or account data. Never touch the game or its servers.
- The session "Monster-vs-monster fights on the grid engine" (`local_a2201f67-bcc8-496e-b49e-8c55a7839b9c`) owns `royale.rs` too. Tell it before editing. Never copy a backup over a shared file; use exact string replacements.

## Where to start (`notes/facts.md` AR039, B057)
- `TbGameSettings.Battle.Ai`: MonsterAiPriorityId 7, MonsterNearAiPriorityId 8, SummonSkillAiPriorityId 36, SummonSkillLastAiPriorityId 4, CureSkill 2/3, RidiculeAiPriorityId 1, PreferredDistance 2, MinClampDistance 1, TooClosePenalty 1.5, DeviationScale 0.3, AvgDeviationScale 0.7, HasEnemyRoundDistanceAfterKeepAway 6, MaxAttackDist 7, EntityIdToAiPriorityOverrider.
- Lists: `TbAiPriorityInfo`. Per-skill override: `TbSkillInfo.AiPriorityId` (the only one the export reads now). Per-skill `Ai.DontKeepDistance` in the skill entity; `TbMonsterInfo.MonsterArrayType` may say which monsters count as "near" (unverified).
- The code that scores these rules is not in `decompiled/`. Each rule's meaning is a reading to test.

## Plan
1. Baseline: score the current engine per recorded decision (square, target, walk), not by winner. Old script `probe_il3.py` + `stat3.py`. First check it assigns actions by source unit: the capture interleaves units, so "whose turn message came last" is wrong.
2. Export the lists, settings and which list each skill and monster uses.
3. Implement the named rules in `royale.rs`; replace the guesses: `DEFAULT_PRIO`, the early "no enemy within reach" guard and `lays`, `retreat()` (AR038), the hop-then-walk-again rule, `approach()` choice.
4. Re-score after each rule. Keep a reading only if more decisions match across several monsters.
5. Then run the 13 winners as a check, not a target.

## State now
- Uncommitted. 38 library tests pass: `cargo test --release --lib --manifest-path sim_port/rust/Cargo.toml --target-dir <own temp dir>`.
- Real winner's win share: second run rounds 1-7 = 54, 62, 100, 77, 78, 50, 55; first run rounds 4-9 = 50, 88, 79, 91, 100, 3 (%). Round 9 of the first run was the original question and is still wrong.
- Decision match before today's fixes: about 68% exact unique choice, 78% among the engine's equal-best.
- Fixed today: bomb timer (AR036), top team turned 180 degrees (AR037), crab back-off (AR038).
- Open damage errors seen in replays: Momentum Backlash about 5x (Cyclopean Geocrusher), Energy Blade 1.9x, Chaos Absorption 1.46x, Blazing Burst about half.

## Check scripts
Copied to `captures/arena_check/` (private, holds decoded captures). Their paths still point at `%TEMP%\roy\`: repoint them. `all13.sh` prints the 13 winners.
