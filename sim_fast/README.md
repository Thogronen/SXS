# sim_fast: SXS build search in seconds

Recommends the best four-technique set, slot order and four charms for the Sorcerer-path Mage, per stage group
(farm packs, bosses). Same model as before (grid fights from `ref\grid4.py`, damage from `cls_sim`/`mine`), faster engine.
Nothing outside this folder was changed; `scripts\grid_sim.py` is only monkey-patched in memory.

## Use
```python
import sys; sys.path.insert(0, r"C:\Github\SXS\sim_fast")
import engine as E, search as S
if __name__ == "__main__":                                  # needed on Windows (process pool)
    ch = E.default_character()                              # dict: sheet, element, ranks, relic_delta, monster_level, stages
    ch["sheet"]["Attack"] = 7100                            # edit from the user's screenshots
    eng = E.Engine(ch)                                      # ~8-10 s once: imports, pool, warm-up. Keep it for many requests.
    r = S.recommend(engine=eng, pool=S.POOL, charms=S.EQUIPPED_CHARMS, charm_pool=S.ALL_CHARMS, mode="quick")
    S.show(r)                                               # r["groups"]["packs"|"bosses"]: best_set, order, charms, charm_gain, top_sets
```
Or the service: `python sim_fast\serve.py` then `POST http://127.0.0.1:8765/recommend` (`GET /defaults` lists the inputs).
CLI: `python sim_fast\search.py --mode quick`.

Inputs: `character.sheet` (Attack, Defence, MaxHp, Speed from the stat screen), `element` {Wind..Dark: [add, reduce]},
`ranks` {skill or charm name: rank} (owned ones), `relic_delta` (stat gain still to come from relic upgrades; {} if the sheet is final),
`stages` {name: TbStageInfo id}; `pool` = owned technique names, `charms` = equipped four, `charm_pool` = owned charms,
`groups` = {label: [stage names]}. Modes: `quick` (about 1.3 s), `fast` (4.6 s), `thorough` (11 s), `exact` (all sets, 48 s).

## What made it fast
1. **The profile**: 90% of a fight was `grid_sim.choose` (about 285,000 `aim` calls per 5 fights): every reachable cell x range cell x area cell built Python sets.
2. `fastchoose.py` scores all (position, range cell) candidates at once on a bitmask occupancy grid with numpy and applies the
   AI priority rules as lexicographic columns; ties are drawn uniformly (the original orders ties by `rng.random()`). Plus faster `reachable`/`approach`. Fight: 253 ms -> 24 ms.
3. **Search**: log-score of a set is almost additive in its techniques (on the exhaustive table an additive fit from 60 random sets already had the true best set in its predicted top 20, both groups), so score about 2-3.5 x pool-size random sets,
   fit per-technique effects, fully score only the predicted best 6-40 sets, then slot order (neighbour swaps or all 24) and charm swaps
   (screened on one stage, leaders verified on all stages). Both groups run in one pool call; big fights go first.

## Timing (this PC: 8 cores / 16 threads, 14 workers; fight times single process)
| step | before (slow ref) | after |
|---|---|---|
| one fight, mean of 5 stages | 253 ms (wolves 152, riders 120, slime pack 594, Golem 238, Geocrusher 160) | 23.7 ms (20, 18, 45, 22, 12) |
| all 1,820 sets, 3 pack stages x 2 seeds + 2 boss stages x 1 seed, + order + charms | 985 s (432 + 553; 12 workers, some other load) | 48 s (`exact`) |
| full recommendation (set, order, charms) | not run end to end (set search alone 16 min) | quick 1.3 s (343 fights), fast 4.6 s (1,500), thorough 11.4 s (3,800) |
| `quick`, one process, no pool | n/a | 7.2 s |
| one-time start (imports, pool, warm-up) | 4 s imports per process | 8-10 s, then reused |
Pool throughput is about 350 fights/s (8 physical cores); `quick` is limited by that, not by Python overhead.

## Checks (all in this folder)
- `check_choose.py`: 1,472 real chooser calls on all 5 stages; the slow chooser's pick is always in the fast tie set (0 mismatches).
- `compare_tables.py`: full 1,820-set table, slow (`ref_full.py`) vs fast (`fast_full.py`), same seeds and scoring.
  Packs: log-score correlation .9975, mean ratio .997, per-set sd 2.2% (two-seed noise, present in both), same best set, ref top-20 / fast top-20 share 18.
  Bosses: correlation 1.0000, identical top 5.
- `bench.py`: quick/fast/thorough (3 sampling seeds each) pick the same best set as the slow exhaustive table for both groups
  (its slow score = 100% of the slow best). Charm result: Raging Wildfire for the last slot (+8.8 to +9.0%) on packs, Elemental Harmony (+1.3%) on bosses.
- `test_character.py` + `test_exact2.py`: a different character (ATK +15%, Speed -5%, three techniques and two charms not owned):
  `quick` and `fast` find the same best sets as the exhaustive run on that character (6,700 fights, 19 s).

## Not verified
- Nothing here checks the model against the real game; speed-ups keep the model's assumptions (monster damage ignored, Unstable Aura, Lightning Chain range).
- Fast and slow fights are not bit-identical (tie breaking uses a different random draw, and the slow code itself varies between runs via set ordering); only distributions and rankings were compared.
- Slot order: neighbour search (`quick`) can stop at an order that is within noise of the best (packs: quick and fast gave different orders, scores within 1%).
- Only the Sorcerer class model, 5 stages and today's relic delta are wired; no screenshot parsing; no browser/JS port yet (a port needs the same
  chooser as a table lookup; the search itself is about 340 fights in `quick`, about 7 s in one Python process).
- Pool timings are from one machine with other sessions' processes around.

Files: `engine.py` (character -> model, warm pool), `search.py` (recommend), `fastchoose.py`, `serve.py`, `ref\` (copies of the scratchpad
scripts = slow reference), `results\` (tables and logs).
