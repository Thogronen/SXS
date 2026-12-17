# Grid battle simulator (Mage, Battle Test)

`scripts\grid_sim.py` puts the Mage and the Battle Test enemies on the real battle grid. Stats, skill percentages and damage come from `battle_sim.py` (unchanged). It reads `data\entities\fight_entities.jsonl` and `sxs.db`, both read-only. Built 2026-12-16.

```
python scripts\grid_sim.py --battle-test              # five enemy types, 10 rounds, average of 20 random seeds
python scripts\grid_sim.py --replay 72004             # turn-by-turn log (72000-72004; 72004 = Dual Elite)
  options: --rounds N  --runs N  --seed N  --cd-wait  --order 10028,10031,10072,10036 (your slot order, top first)
```
Coordinates are (x, y); you start at (11, 9) and "up" (+y) is towards the enemies. Damage in the log is the expected value (crit and block averaged), so single hits differ from `--hits`.

## Results (difficulty 1, 10 rounds, average damage per round)
| Enemy | Grid | Gridless (`battle_sim.py --test`) |
|---|---|---|
| Minion | 16,445 | 16,444 |
| Boss | 14,437 | 14,437 |
| Monster Group 1 | 26,577 | not run |
| Monster Group 2 | 29,710 | not run |
| Dual Elite | 21,569 | 28,514 |

Both now fire every ready skill and start ready (user, in game). They agree on single targets; with two enemies the gridless model is higher because it lets areas hit without regard to position. Equal choices are broken at random, so runs differ a little.

Slot order changes Dual Elite: 23,906 with `--order 10036,10028,10072,10031`.

## Check in game (Battle Test, Dual Elite)
Turn 1 should fire all four skills. Your slot order matters; pass it with `--order`.

## From tables, entity data or code
| What | Source |
|---|---|
| 21x21 grid with walls; your start (11,9); enemy offsets from it | entity 1008 `FightGridGround` / `FightComponent`; `TbStageMonsterArrayInfo` (that your start anchors the offsets is read from the data, not seen in game) |
| Body size: elites 2x2, boss 3x3, minion and you 1x1 | entity `GridTransformComponent` |
| Move 4 (you), 5 (minion), 7 (elites, boss); skill movement is separate | level curves 50 / 500 x monster factor; in-game help string for 4 |
| Cast ranges and hit areas | `FightSkill` entities. Blazing Fire Ring: all within 2 of you. Flame Jet: 1x3 in front, 3 hits. Fireball: 3x3, up to 5 away. Wind's Delight: range 6, 7 waves, each on a random occupied cell of target/left/right, hitting a plus of 5 cells |
| Skills are ready on entering combat; after a cast, cooldown n skips the next n turns | user (in game); `GetSkillLeftCD` in client code |
| All ready skills cast in one turn, fixed at turn start; the last one prefers a safe spot | in-game help strings |
| Priority lists 5/6 (you), 7/8 (monsters) | `TbGameSettings`, `TbAiPriorityInfo` |

## Assumptions (not verified)
- **The AI itself is not in the client.** The list order is from the tables; what each rule measures is my reading: hit count = enemies hit (a large body counts once); move distance = steps; safer position = largest distance to the nearest enemy, then largest total; target distance = from the cast position, then same facing; final tie = fewest steps, then random.
- Skills cast in slot order, top to bottom. Default order: Blazing Fire Ring, Flame Jet, Fireball, Wind's Delight.
- The 4 (or 7) steps are one budget per turn, spendable between casts. Movement is 4-way, through allies, never through enemies.
- No skill ready: stand still. Skills ready but nothing reachable: walk towards the nearest enemy.
- Near-range monster skills use list 8, others list 7; monsters have no separate last-skill list.
- Areas turn with the cast direction (about the body centre for large bodies). Rushing Wolf (Boss Group enemy) hits in front without charging. Shield Bastion is logged but has no effect.
- Turn order by 100000/sqrt(SPD), no rank speed scale. A round = one of your turns.
- Monster stats at level 40; monster initial cooldown changes ignored; monster passives, resilience and class skills not modelled. Pet and what-if partners: `companions.md`.
- Wind's Delight damage is still `battle_sim`'s guess (30% per wave, 35% falloff on repeat hits). Skill slot level 38, as in `battle_sim`.

## Damage check
`battle_sim.py` is unchanged. At slot level 39 Blazing Fire Ring still gives 7,369 / 6,462 (observed 7,379 / 6,471). Plain `--hits` uses slot level 38 and shows 7,336 / 6,433.

## Later corrections (B019)
- One monster per array placement (was one per kind). The results table above predates this, the new slot order (Ring, Fireball, Flame Jet, Wind) and stepping back before casts.
- Your units move only as far as needed to cast, and jump back before the last skill only (user, in game). Watch it: `python scripts\\replay_page.py` -> `notes\battle_replay.html`.
- Skills start on cooldown: first cast in round 2 (B021). `--cd-ready` gives the old behaviour.
- Wind's Delight is no longer a guess: 32.3%+386 per wave (B026).
- 10 rounds = 12 Mage turns at SPD 3690 (B030), now computed from speed: rounds x 2000 / turn time (`ROUND_TIME`, assumed; B031).
