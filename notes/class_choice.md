# Sorcerer or Sage (2026-12-16)

Labels: **T** table, **M** measured by the user, **S** simulated (model, not checked in game), **A** assumed.

## Answer
**Sorcerer, by a small margin.** For PvE with the current stats the two are a near tie (S). Sorcerer wins the tie: less of its damage rests on guesses, and its line gets much more ATK in later classes (T).

This replaces the "Sorcerer about 28% faster" figure in `HANDOFF.md` section 6 and `facts.md` B040: that run modelled four skills per class and left out Erosion, most passives and real summons.

## Class line and cost
- Mage -> Sorcerer or Sage needs Mage class level 18 and total class level 20 (T). The rating notes use Mage 20 (A): check in game.
- Changing class opens at **player level 100** (T, `TbFunctionLimitInfo` FreedomProfession). Then free once every 168 h, otherwise one Class Shifter; 8 h to undo (T).
- A change maps skills by type and quality, so ranks survive (code reading). Whether class levels bought with badges move to the other class is **unverified**.
- Sorcerer and Sage badge costs are the same per level (T, sampled rows).
- All Mage skills stay usable (T). Each class adds 11 skills, 2 active and 2 passive of them Orange (T).

## Class stats (T)
| | HP | ATK | DEF | SPD | extra |
|---|---|---|---|---|---|
| Mage | +5% | +14% | +5% | +6% | |
| Sorcerer | +10% | +19% | +9% | +12% | Block avoid +10% |
| Sage | +12.5% | +12.5% | +12.5% | +12.5% | Crit resist +5%, healing +10% |

Later classes, ATK bonus Sorcerer line / Sage line (T): 29.5 / 20.5, 39 / 30.5, 54 / 40.5.

At promotion (S, from M stats ATK 6,760 / SPD 3,820): Sorcerer ATK 6,914, SPD 3,901; Sage ATK 6,735, SPD 3,908.

## Speed
Turns in 10 rounds = sqrt(SPD) / 5, rounded down (M at 3,690; round length A). 12 turns now; 13th at 4,225, 14th at 4,900. Both classes sit at about 3,900, so speed does not separate them.

## Hardest fight beaten
Monster HP and ATK multiplied by k; k = highest value still won half the time (S, geometric mean per group, solo, no pets or partners).

| skills | class | farm packs | Golem / Geocrusher / Golem 50 | Cinder Ridge bosses | Aqualis bosses |
|---|---|---|---|---|---|
| Mage today | | 3.07 | 0.73 | 1.35 | 1.60 |
| + new Blue and Purple | Sorcerer | 3.39 | 0.86 | 1.60 | 1.89 |
| | Sage | 3.32 | 0.85 | 1.57 | 1.83 |
| + new Orange too | Sorcerer | 3.89 | 0.92 | 1.72 | 1.95 |
| | Sage | 3.60 | 0.93 | 1.74 | 2.01 |

Promoting matters more than which class.

## Best builds, every combination tried (S)
All 4-technique x 4-charm choices from your four equipped Mage skills of each kind plus the new class skills: 2,450 per class early, 26,460 Sorcerer and 14,700 Sage later (Resurrection left out, solo). Relics at level 5. Scored on kill speed and survival over the farm, boss and Cinder Ridge fights. Skill cast order fixed by rule, not searched.

| | techniques | charms |
|---|---|---|
| Sorcerer early | Blazing Fire Ring, Flame Jet, Wind's Delight, Flickering Stars | Elemental Mystery, Lightning Mystery, Wind's Shadow, Elemental Harmony |
| Sorcerer later | Flame Jet, Wind's Delight, Fiery Star Trail, Light of Dawn | Elemental Body, Lightning Mystery, Void Bubble, Raging Wildfire |
| Sage early | Flame Jet, Wind's Delight, Flame Wolf Summon, Dark Bullet | Heart of Flame, Elemental Mystery, Tough Soul, Shadow Erosion |
| Sage later | Treantling Summon, Flame Wolf Summon, Shadow Impact, Dark Bullet | Elemental Mystery, Soul Impact, Shadow Erosion, Soul Spark |

Several builds tie, so one or two charm slots barely matter; Fireball is in none of the best ones.

## Sensitivity: Sorcerer against Sage (S)
From the earlier one-swap-at-a-time search, at today's relics; its picks ranked 1st to 4th in the full run.
Positive = Sorcerer ahead. "early" = Blue and Purple new skills, "later" = all.

| change | kill speed early / later | hardest fight early / later |
|---|---|---|
| base | +2 / -1 | +2 / -2 |
| Erosion tick halved | +18 / +7 | +6 / +4 |
| Erosion tick 1.5x | +1 / -12 | -1 / -6 |
| Treantling arrow 10% per hit | +2 / +3 | +2 / 0 |
| Treantling arrow 35% per hit | +2 / -11 | +2 / -5 |
| new skills rank 9 | +22 / -8 | +7 / -2 |
| new class level 20 | +7 / -8 | +2 / -2 |
| ATK x0.9 | +15 / -8 | +4 / -2 |
| ATK x1.2 | +10 / -12 | -1 / -1 |
| SPD x0.9 | +2 / -2 | +1 / -1 |
| SPD x1.2 | +5 / 0 | +3 / -1 |
| all Mage Orange skills owned | +6 / 0 | +1 / +8 |
| Light affinity +200 (extra relics) | +8 / 0 | +3 / -1 |
| Dark affinity +200 (extra relics) | +2 / -5 | +2 / -3 |
| no new Blue skills | -17 / -17 | -10 / -9 |

The last row is Flickering Stars and Lightning Mystery (both Blue) doing much of the early Sorcerer's work.

## Arena
No verdict. Simulated duels of equal characters end in 1 to 3 turns and go mostly to whoever moves first. With early skills Sage won more in either order; with full sets the first mover won about 90% or more. Real Arena gear gaps are not modelled.

## Guild and team play
Sage has a heal (Radiant Restoration) and one revive per battle (Resurrection). Their value to a team is **not modelled**. This is the main reason to pick Sage.

## Model limits
- Not calibrated on whole fights (B023-B029). Shifts both classes; matters only where the error sits in Erosion or summons.
- Relic resonance +20%: the stat screen used as input already shows the displayed relics (Wind 540 on both screens, M), so it does not move this comparison.
- The screen is read as a Mage's; the Mage class part is swapped out at class level 20 (A).
- No grid positions: how many enemies an area hits is assumed. Fiery Star Trail is centred on the caster.
- Assumed: Dark Bullet's Erosion tick equals Shadow Erosion's factor; Leaf Arrow 20% per hit; Flame Wolf hit pattern; Sorcerer and Mage skill ranks (new skills at their colour's first rank).
- Relic list is incomplete (icon matching from screenshots).

## Also found
- Doom DMG is +100% against shields and summons only (T, `TbGameSettings.Battle`), not true damage as `mage_sorcerer_vs_sage.md` says.
- Skill and summon damage factors are in the tables (`TbEntityProp`, `TbSummon*`), contrary to that note.

Script (temporary, may be cleaned up): `C:\Users\Thomas\AppData\Local\Temp\claude\s\790750413266\scratchpad\cls_sim.py`.

## Rerun with the full relic list (user's screenshots, 2026-12-16)
22 relics (M; identified by matching icons to the game art):
- Light: Luminous Silhouette, Explorer's Lens, Thunderbolt Halberd, Mystic Scarab
- Dark: Imp's Statuette, Spiderweb Eyepatch, Goblin's Wig
- Fire: Muddy Wax Seal, Searing Volcano, Mystic Firestone, Flame Dancer, Ashen Hoop, Firebird Quill, Charstnut
- Water: Ripple Stone, Pearl Bracelet, Waterflow Veil
- Wind: Fox Hunter's Claw, Fruit of Retribution, Scout's Whistle, Windrunner's Sling, Hero's Arbor Emblem

Every owned relic gives its stats; the four displayed per element give 20% more. Table values with that rule reproduce all ten affinity and aegis totals on the screens exactly (M).

With everything at level 5 (S): Sorcerer ATK 7,289, SPD 4,104; Sage ATK 7,110, SPD 4,111. 13th turn needs 4,225.

| Sorcerer against Sage | kill speed | survival | hardest fight |
|---|---|---|---|
| Blue and Purple new skills | +8% | -3% | +3% |
| all new skills | -11% | +9% | -1% |

The answer stands (Sorcerer, narrowly), but with all new skills Sage now kills 11% faster.

Display: only Wind and Fire have a choice. The best four per class beat today's four by under 1% (S), so no swap is needed. Relic trigger effects and the bonus against named bosses are not modelled.

These figures are from the run over every combination. With all new skills the toughest fight is now level (Sage by under 1%).

## Grouping test (S, 2026-12-16)
The model has no grid: an area skill always hits as many enemies as its assumed area allows, so all figures above already assume enemies are well grouped. "Spread" below = every skill hits one enemy. Best builds searched again for each case (every combination).

| kill speed, Sorcerer against Sage | early grouped | early spread | later grouped | later spread |
|---|---|---|---|---|
| all 11 fights | +8% | +4% | -11% | -13% |
| 4 multi-enemy fights only (2, 3, 3, 5 enemies) | +5% | -15% | -22% | -34% |

Grouping matters mainly to the Sorcerer (packs 39% slower early, 19% later when spread; Sage 13% and 0%). Only 3 of the 11 fights have more than one enemy. The five-enemy pack is made up for this test. Times move in turn-sized steps, so treat the pack figures as rough. Pulling itself (Cyclone, range, positions) is still not simulated.

## Sorcerer build from the user's owned skills (S, 2026-12-16)
Owned (user): all Mage skills except Water to Ice and Mana Surge; all Sorcerer skills except Fiery Star Trail, Light of Dawn, Energy Burst, Void Bubble, Raging Wildfire. Areas reach half the enemies (imperfect grouping). Multi-start swap search (not every combination: ~1.8 million), all 11 fights.

**Recommended:** Tempest Sphere, Flame Jet, Wind's Delight, Blazing Fire Ring || Lightning Mystery, Elemental Mystery, Wind's Shadow, Gale Shield. Against the current Mage set as a Sorcerer: kills about 50% faster over all fights (farm 22%, bosses 51%), survival about the same.

- Water Shot instead of Blazing Fire Ring ties (slightly better on bosses).
- Unstable Aura instead of Gale Shield scored higher, but its damage (40% of ATK) is a guess and it knocks enemies apart. Flaming Path likewise needs adjacent enemies; left out.
- Assumed: unused skills at their colour's first rank; Stonechief and Unstable Aura damage. Tempest Sphere cannot hit within 2 grids (range 3 to 5); positions are not simulated.
- Sage has not been re-run on owned skills, so the class comparison above still assumes every new skill.

Free Orange charm (S): **Water to Ice** over Mana Surge. Without Unstable Aura it gives +1% kill speed (Water Shot, Tempest Sphere, Wind's Delight, Flame Jet || Lightning Mystery, Gale Shield, Elemental Mystery, Water to Ice); with Aura it ties Elemental Harmony. Mana Surge never improves a build. User accepts Aura's knockback risk; its damage (40% ATK) is still a guess, worth about +17% kill speed if right.

Correction (S): Mana Surge does help (about +6% crit chance, about +3% damage); kill times move in turn steps and hid it. Damage over 30 turns against unkillable copies: Mana Surge is 1.6% behind Water to Ice with Gale Shield, 0.5% behind with Unstable Aura. Effectively a tie. Mana Surge works with any skills; Water to Ice needs a Water technique, so **Mana Surge is the better long-term pick**.

Grouping for the owned-skill Aura + Mana Surge build (S, damage over 30 turns on the multi-enemy fights): grouped is +39% over spread. Blazing Fire Ring instead of Water Shot: +16% grouped, +11% half grouped, -3% spread. Cyclone instead of Water Shot: +3% / +4% / -10%; its pull is not simulated (if it turns half grouped into grouped, up to about +30% over Water Shot). Kill-time figures were too coarse to show any of this.

## Grid simulation of the owned-skill Sorcerer build (S, 2026-12-16)
Scratch scripts grid2.py/grid3.py/mortal.py (grid_sim movement + class model damage; monster damage ignored; 12 turns; all 715 four-skill sets from 13 attack skills, then slot orders). Real layouts have far more enemies than the gridless model used (farm 62044: 15; 63044: 10; stage 1242: boss + 18 slimes), so pack advice above is superseded.

Turns to clear, enemies dying (16 seeds):
| set (slot order) | wolves | rider pack | slime boss | Golem | Geocrusher |
|---|---|---|---|---|---|
| Blazing Fire Ring, Flame Jet, Wind's Delight, Tempest Sphere | 8.0 | 9.5 | 14.6 | 10 | 10 |
| Blazing Fire Ring, Fireball, Lightning Chain, Wind's Delight | 6.3 | 7.9 | 16.5 | 14 | 12 |

Use the second for trash packs, the first for anything with a boss. Cyclone, Fire Ring, Wind's, Chain is about equal to the second. Charms unchanged (Aura beats Gale Shield by 15-24% damage if Aura's guessed 40% ATK is right; Elemental Harmony ties Mana Surge). Lightning Chain has no hit entity: range 4 and 8 chains from its description.

## After unlocking Void Bubble, Raging Wildfire, Energy Burst (S, 2026-12-17, grid, immortal dummies, damage over 12 turns)
Best sets from all 1,820 (16 attack skills incl. Fiery Star Trail and Light of Dawn as voucher candidates; voucher = 30 shards, Orange unlock = 90):
- Packs, owned skills only: Fireball > Lightning Chain > Blazing Fire Ring > Wind's Delight.
- Bosses, owned only: Flame Jet > Wind's Delight > Water Shot > Tempest Sphere.
- Adding Fiery Star Trail: packs +22%, bosses -1% (+3% with Raging Wildfire). Adding Light of Dawn: packs +6%, bosses +6.5%. Both: packs +24%, bosses +2%.
- Charms: Raging Wildfire instead of Mana Surge: packs +6.6%, bosses +1%. Energy Burst is in no best set. Void Bubble's value is survival, not measured here.
- Not evaluated: using shards to rank up existing skills instead. Current skill ranks unknown.
