# Can you win a region's fights under Rcmd Power?

Script: `scripts\region_sim.py` (read-only; combat engine from `battle_sim.py`). Built 2026-12-16. **Every number it prints is simulated, not measured.**

```
python scripts\region_sim.py                        # Sorcerer, Cinder Ridge (map 12) Main regions (several minutes)
python scripts\region_sim.py --class Fashi --n 400  # Mage
python scripts\region_sim.py --region 12 --detail   # one region, every fight
python scripts\region_sim.py --csv out.csv
```

A region's limit is its hardest placed fight (minion, roaming minion, camp, elite or boss). "90% wins" = the lowest Power, as % of Rcmd Power, at which that fight is still won 9 times in 10.

## Taken from the game files or code
- Which fights are in each region (placements and their stage ids), monster waves, monster stats at the region's level and Rank, round limit per fight.
- The power-gap curve for the monster's level (facts R006).
- Damage formula, level-gap bonus, Rank-gap bonus (Blackiron to Silver are equal, so it does nothing on this map).

## Assumed (none confirmed)
| # | Assumption | Why it matters |
|---|---|---|
| 1 | The power gap is measured against the region's Rcmd Power | Without this there is no penalty curve to apply |
| 2 | The penalty changes only the damage you deal ("base"). "monsters hit harder" also raises theirs by the same factor | The server sends the value; the client does not show how it is worked out |
| 3 | Each table row starts at its RangeLimit; the cap on the bonus is the setting or 1 | Sets the step sizes |
| 4 | Today's Power for the stat sheet is 93,500 (facts B018) | Every "% of Rcmd" shifts with it |
| 5 | Lower or higher Power scales ATK, DEF, HP and SPD together. "stats drop faster" puts only 70% of Power in those four | Power also counts skills, relics, charms |
| 6 | Sorcerer = the Mage stat sheet with the class part swapped; its four skills and charm effects are a guessed loadout (`LOADOUT`, `PROCS` in `battle_sim.py`) | Biggest source of error for Sorcerer |
| 7 | No pets, no partners (solo stages), full HP at the start of each fight | |
| 8 | Your level is the region's entry level (or region level minus 4 where there is none); you stay Elite I | Level gap costs up to 16% |
| 9 | Monsters use monster group 0 (the stage's own) and hit one target; no movement, range or positioning | Model too harsh or too kind, unknown |
| 10 | Skill damage parts stay at slot level 38 whatever the Power | |

The model has been checked against single hits (facts B004, B019) and one total-damage test where it was 28% low (B023). It has **never** been checked on whether a fight is won.

## In-game fights that would confirm or break it
1. **One elite near the limit.** Note Power, pick a region elite whose Rcmd Power you are about 10% under, fight it, record win/loss, rounds and HP left. Compare with `--region N --detail`.
2. **Penalty on damage dealt:** the same non-crit skill on the same monster type in two regions with different Rcmd Power and the same monster level. Tests assumptions 1 to 3.
3. **Penalty on damage taken:** note one monster hit on you above and below Rcmd Power. Settles assumption 2.
4. **The step at parity:** the table jumps from +30% to +20% damage just under Rcmd Power and is +0% at 9% under. A hit just above and just below would show it.
5. **Your real Power for the current stat screen** (replaces assumption 4) and your real Sorcerer skills and stats (assumption 6).

## Results
Lowest Power that still wins the region's hardest fight 9 times in 10, as % of Rcmd Power (200 fights per point).

| Region | Rcmd Power | Sorcerer | monsters hit harder | stats drop faster | Mage |
|---|---|---|---|---|---|
| Cinder Ridge II | 65,500 | 85% (55,900) | 90% | 99% | 86% |
| Cinder Ridge III | 93,500 | 77% (71,800) | 80% | 82% | 76% |
| Cinder Ridge IV | 102,500 | 36% (37,000) | 44% | 52% | 36% |
| Cinder Ridge V | 107,000 | 88% (93,700) | 90% | 88% | 86% |
| Cinder Ridge VI | 130,500 | 93% (121,000) | 93% | 92% | 93% |
| Cinder Ridge VIII | 156,000 | 88% (136,700) | 88% | 80% | 88% |
| Cinder Ridge IX | 170,500 | 94% (160,000) | 94% | 88% | 95% |
| Cinder Ridge X | 187,000 | 85% (158,500) | 86% | 76% | 85% |
| Cinder Ridge XI | 195,000 | 92% (178,500) | 92% | 85% | 95% |
| Cinder Ridge XII | 218,500 | 98% (214,900) | 98% | 90% | 99% |
| Cinder Ridge XIV | 242,000 | 96% (232,500) | 96% | 82% | 97% |
| Cinder Ridge XV | 254,000 | 100% (254,100) | 100% | 92% | 102% |
| Cinder Ridge XVI | 270,000 | 92% (247,200) | 92% | 80% | 95% |
| Cinder Ridge XVII | 279,500 | 93% (259,100) | 93% | 81% | 96% |
| Cinder Ridge XVIII | 292,500 | 93% (272,800) | 93% | 82% | 98% |

## Reading the table
- Most regions need 75% to 100% of Rcmd Power; many need 85% or more. Cinder Ridge IV is the outlier (36%): it has no elite placed.
- Wins flip from almost never to almost always within a few percent of Power (50% and 90% thresholds nearly coincide in the runs).
- Several "stats drop faster" limits sit just above 80%, where the penalty table steps (20% under Rcmd).
- Sorcerer and Mage come out nearly the same, so the penalty and raw stats decide it, not the loadout (in this model).
- Easiest check in game, at today's Power (assumed 93,500): the model says the Cinder Ridge V Rockwolf Rider elite is won almost every time (99%), and the Cinder Ridge VI double Mechosaurus camp never.
