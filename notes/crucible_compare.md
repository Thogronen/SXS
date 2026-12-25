# Recorded Crucible fight against the fight engine (2026-12-24)

One fight: Storm Griffin (`SecretArea` 7000, boss level 70), six players, 10 rounds, level 73 Sorcerer. One fight and one build: treat the percentages as a sample, not a law.

**Engine used:** `sim_port/rules/engine_rules.mjs` (the JavaScript copy of `rules_engine.rs`, the proposed base), a scratch copy with logging added. The Rust engine itself was not run. `battle.rs`, `royale.rs` and `lib.rs` were not compared. Given to it: your recorded fight stats, the boss's recorded stats, your real skill and Charm ranks. No project code was changed.

**Recording check:** the decoded damage events match the game's own report: your Techniques 359,758 on the boss (report 359,763), Gnoll Flinger 51,944, Stonechief 22,816, total 434,523.

## 1. Same hits, engine formula: the engine is 19-24% low per hit

Each recorded hit on the boss recalculated with the engine's formula, using that hit's crit flag. Wind's Delight falloff (35%, compounding) applied.

**Corrected after the check of the other players.** An earlier version of this section missed a -30% Defence shred from a pet (status 24114, 3 stacks on all your hits). That gave a wrong boss Defence per round, and the claim that the fixed part fits exactly at level 73 does not stand as written.

| Technique | Damage hits | Recorded | Engine now | + boss relic | + real boss DEF | + fixed ATK at skill level (A) | or: player level and Pro Skill reduce (B) |
|---|---|---|---|---|---|---|---|
| Light of Dawn | 4 | 75,648 | -24% | -13% | -9% | +0.5% | -0.5% |
| Lightning Mystery | 11 | 118,251 | -24% | -14% | -12% | -1.3% | -0.3% |
| Wind's Shadow | 4 | 23,381 | -21% | -10% | -9% | +0.5% | -0.5% |
| Wind's Delight | 19 | 54,018 | -19% | -7% | -6% | +4.5% | +3.5% |
| Tempest Sphere (boss only) | 10 | 54,420 | -23% | -12% | -8% | +3.7% | +4.1% |
| Unstable Aura | 5 | 34,040 | -22% | -11% | -8% | +3.4% | +4.5% |

Columns are cumulative up to "real boss DEF"; A and B are two alternatives from there. Causes:

1. **Fixed damage uses level 38** (`SLOT_LEVEL` / `SLOT`), for every player. A higher level is needed; **which one is not settled**. A: the skill's own level (58-59 for you). B: the player's level (73), with the boss's "Pro Skill DMG Reduce" (10%) applied as the client code has it. Both fit your hits about equally well.
2. **Boss relic not applied.** Your stats hold +15% against this boss (`MonsterSpecialProp1`). It adds into the same bracket as damage bonus. The grid engines skip it; only `battle.rs` applies it.
3. **Boss Defence changes during the fight.** The boss stacks status 24381 (+ATK, +DEF, +SPD, 10% DEF per stack; probably Zephyr's Blessing, inferred from the effect): 1, 3 and 4 stacks at your hits in rounds 2, 6 and 8. With the pet shred the net DEF was -20%, 0% and +10%. With both in, each Technique gives the same ratio in every round.

Left over: Wind's Delight, Tempest Sphere and Unstable Aura come out 3-5% high under A and B. Cause not found.

## 2. Whole fight: the engine is far too high on volume

10 rounds, solo, 1,000 fights, your stats and ranks, recorded boss stats, player HP made very large. "Volume" is total ratio divided by the per-hit ratio from section 1.

| Source | Recorded | Engine now | Engine / recorded | Per hit | Volume | Fixed ATK at 73 (for scale) |
|---|---|---|---|---|---|---|
| Lightning Mystery | 118,251 | 196,948 | 1.67x | 0.76x | 2.2x | 245,741 |
| Light of Dawn | 75,648 | 121,632 | 1.61x | 0.76x | 2.1x | 147,004 |
| Tempest Sphere | 54,425 | 98,392 | 1.81x | 0.77x | 2.3x | 122,769 |
| Wind's Delight | 54,018 | 79,666 | 1.47x | 0.81x | 1.8x | 96,283 |
| Unstable Aura | 34,040 | 100,989 | 3.0x | 0.78x | 3.8x | 126,009 |
| Wind's Shadow | 23,381 | 26,046 | 1.11x | 0.79x | 1.4x | 31,478 |
| Stonechief Summon | 22,816 | 69,407 | 3.0x | - | - | 89,264 |
| Gnoll Flinger | 51,944 | not modelled | - | - | - | - |
| Pet | 52,348 | not run | - | - | - | - |
| Total, rows the engine has | 382,579 | 693,080 | **1.81x** | | | 858,548 |

Causes of the volume gap:

- **You cast far less than the engine does.** You had turns in rounds 1, 2, 3, 5, 6, 7, 8 and 10 and cast damaging Techniques only in rounds 2, 6 and 8. The last Light of Dawn hit nothing. The engine casts about 5 times. In the real fight round 3 fits the cooldown and round 5 was only walking; rounds 7 and 10 are unexplained (range, control or cooldown). With six players the boss also moves for other people, which a solo run cannot show.
- **Charm procs:** the engine averages them. Recorded Unstable Aura procs (5) were below the roughly 8 expected from 34 damage hits; Lightning Mystery (11) matched (about 10). Part of this is luck.
- **Stonechief:** the summon fights at its own level, 59 (11 below the boss, so about -14%); the engine uses your level (+12%). That is 1.30x. It also hit 7 times against the engine's 13. Its Attack (70% of yours) matches.

The engine runs here had neither the boss buff nor the pet shred. So the engine's total looks closer than it is: hits too weak and too many of them.

## 3. The engine's own Crucible boss stats are wrong

`scripts/hub_design/crucible_fights.py` builds Crucible stages with stats at the search's monster level (44).

| Stat | Engine stage | Recorded |
|---|---|---|
| Attack | 10,186 | 13,943 |
| Defence | 7,518 | 16,900 |
| Speed | 4,292 | 12,628 |
| Max HP | 172,568 | 150,000,000 |

With the engine's stage instead of the recorded boss, the same run gives 1,240,000 (3.2x the recorded). Boss sets searched on these stages use a boss with less than half the real DEF.

## 4. The other five players

Same recording, same method (client formula, real boss DEF per hit, boss relic as each player's stats hold it).

**Known** for each: level, all 8 skills with skill level and rank, full fight stats (relic and set effects already summed in, including +15% or +18% against this boss), the statuses on every hit, crit flags.
**Not known:** which relics and sets give those totals, any triggered relic or Charm effect, and combat-rating suppression (depends on Power).
**Assumed:** the strength per stack and status rank of the buffs and debuffs (scaled from tables). For players 2, 4 and 5 this includes Elemental Harmony, worth about 5-6% of their hits. Falloff skills are judged on their strongest hit; Meteor Strike is left out.

"Recorded / predicted" with the client formula as written, including the 10% Pro Skill reduce. The bracket is the spread between that player's skills: the fixed part is a different share of each skill, so a wrong level makes skills disagree. The average can be off for reasons that are not known, so the spread is the test.

| | Level, class | Skill levels | Damage hits | Fixed at 38 | at skill level | at player level |
|---|---|---|---|---|---|---|
| player 2 | 78 Sorcerer | 73-74 | 97 | 1.21 (4.0%) | 1.09 (0.7%) | 1.08 (0.2%) |
| player 3 | 76 Duelist | 67 | 38 | 1.16 (0.3%) | 1.05 (0.6%) | 1.02 (0.7%) |
| player 4 | 75 Sorcerer | 67-68 | 79 | 1.25 (7.5%) | 1.06 (1.5%) | 1.02 (0.7%) |
| player 5 | 76 Sorcerer | 70-71 | 112 | 1.28 (1.3%) | 1.10 (0.5%) | 1.07 (0.4%) |
| player 6 | 75 Duelist | 72-73 | 54 | 1.29 (4.8%) | 1.05 (0.7%) | 1.04 (0.9%) |
| you | 73 Sorcerer | 58-59 | 53 | 1.21 (7.1%) | 1.08 (5.9%) | 0.98 (5.0%) |

- **Level 38 is wrong** for players 2, 4 and 6, and weaker for player 5. Player 3's skills have equal shares, so they cannot tell.
- **Skill level or player level: not settled.** The five have skill levels within 3-8 of their player level. Player level fits a little tighter for players 2 and 4, skill level for player 6; the differences are too small to decide.
- **Boss DEF model holds:** buff and shred as above give the same ratio in every round for all six.
- **A factor per player is unexplained:** 2% to 10% over, different per player. Without the Pro Skill reduce, the five others range from exact to 7% under.
- A few hits are 40-60% above the rest (Heavy Impact of player 3, single Leap Attack and Darkness Descends hits). Probably a triggered effect; not checked.
- Not checked for the five: casts, procs, summons, whole-fight totals.

**What would settle the level:** one fight where skill level and player level are far apart on a stat-simple build, or the same player before and after levelling a skill.

## Not checked

- The 41,779,504 team total.
- Boss damage to you (9,634 taken, shield and absorb parts not decoded), turn order, movement, the boss's Techniques.
- Crit and proc **rates**: too few hits (17 crits in 54 of your damage hits).
- Whether Mana Surge is already in the recorded stats (assumed yes; not counted twice).
- Stonechief and Gnoll Flinger hit formulas: only roughly fitted.
- What the damage events' second figure (`AbsoluteDamage`) means.
- Whether fixed damage uses skill level or player level (section 4).

## For the unified engine, in order of size

1. Stop using the constant 38 for fixed damage. Skill level or player level still to be decided.
2. Read boss stats at the boss's real level and stat group.
3. Summons use their own level.
4. Apply the boss relics in the grid engine.
5. Model Defence changes: stacking monster passives, and teammates' or pets' shreds.
