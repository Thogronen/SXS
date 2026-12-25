# What each class should aim for (2026-12-24)

> **Out of date (2026-12-25).** The stat values were rebuilt with one test character per island (facts IC001). The ceilings table and round rule still stand; do not rely on the stat order or play styles below until this guide is redone.

Marks: **[table]** read or derived from game tables; **[sim]** fight engine result, not checked in game; **[assumed]** rests on a guess.
Numbers and method: facts.md SW008-SW016; scripts/hub_design/stat_worth.mjs.

## Every class
- ATK first, about twice anything else. **[sim]**
- HP and Speed next, close together. Then Damage bonus, DEF and Damage reduction. **[sim]**
- Speed pays in steps: in 10 rounds, aim for an even number of turns, because one-turn-cooldown skills get one more cast. **[sim]**
- A round passes when everyone still alive has averaged one more turn (facts RT003-RT006), so what counts is your speed against the whole enemy side. **[measured]**

| Turns in 10 rounds | Speed against one enemy | Against five |
|---|---|---|
| 10 | same | same |
| 12 | 2.25x | 1.6x |
| 14 | 5.4x | 2.3x |

(computed from the rule, nobody dying)

- Stages that limit your own turns (some arrests, emergencies, legion fights) are different: speed there only changes who moves first. **[table]**
- Healing bonus, effect resistance and block strength add next to nothing in one-character fights. **[sim]**

## Ceilings by island **[table]**
| Island | Crit does nothing below | Crit full at | Monster block (Accuracy to cover) | Block Rate full at |
|---|---|---|---|---|
| Verdantglade | 0% | 101% | 2% | 101% |
| Cinder Ridge | 0% | 104% | 7% | 104% |
| Aqualis | 0% | 105% | 9% | 105% |
| Loong Haven | 2% | 107% | 13% | 107% |
| Aethyris | 15% | 120% | 31% | 116% |
| Harpadia | 31% | 136% | 46% | 135% |
| Ignis | 35% | 140% | 56% | 141% |
| Aeperis | 44% | 149% | 67% | 149% |

Crit DMG does nothing until your bonus passes 30% plus the monster's crit RES. Accuracy past the monster's block still cuts its block strength, for up to 50 more points.

## Sorcerer
- ATK, HP, Speed, Damage bonus, then Elemental Mastery and Damage reduction. **[sim]**
- Accuracy: the class gives 10% early and 20% later, so it adds nothing extra until Harpadia. **[table + sim]**
- Crit is useful early and fades on later islands. **[sim]**
- Play style: the usual mixed set beat the burn and healing themes. **[sim, weak]**

## Sage
- Wants a bit of everything: ATK, HP, Speed, then Damage, Elemental Mastery, Damage reduction, DEF; Accuracy from Cinder Ridge; Effect Rate from Aethyris. **[sim]**
- Team healing and buffs for others are **not measured** (one character per fight), so this undersells Healing and HP.
- Summon sets look much stronger, but summon strength is a guess. **[assumed]**

## Knight
- ATK, HP, Speed; then Damage, DEF, Damage reduction. **[sim]**
- Accuracy from Cinder Ridge (no class Accuracy). Block Rate is worth more than for Sorcerer or Sage. **[sim]**
- Both masteries count. **[sim]**
- Play style: healing Charms die less; block and shield themes are mixed. **[sim, weak]**

## Duelist
- ATK, HP, Speed; then Damage, DEF, Damage reduction. **[sim]**
- Accuracy from Cinder Ridge. **[sim]**
- Crit is probably worth a bit more than shown for sets without Tempest Edge, and less with it: that Charm is modelled as firing on every hit. **[assumed]**
- Play style: healing Charms die less. **[sim, weak]**

## Not covered
- Relics were not re-measured. Gear lines: facts.md SW002 (level 44 only, older run).
- Missing or wrong skills: facts.md SW015 and skill_coverage.md. They are never picked by the set search.
- Upper-island monster damage cuts are not applied by this engine; they scale results, not the order of stats. **[assumed]**
