p="notes/class_choice.md"
s=open(p,encoding="utf-8").read()
a=s.index("## Builds the search picked (S)"); b=s.index("## Sensitivity: Sorcerer")
new="""## Best builds, every combination tried (S)
All 4-technique x 4-charm choices from your four equipped Mage skills of each kind plus the new class skills: 2,450 per class early, 26,460 Sorcerer and 14,700 Sage later (Resurrection left out, solo). Relics at level 5. Scored on kill speed and survival over the farm, boss and Cinder Ridge fights. Skill cast order fixed by rule, not searched.

| | techniques | charms |
|---|---|---|
| Sorcerer early | Blazing Fire Ring, Flame Jet, Wind's Delight, Flickering Stars | Elemental Mystery, Lightning Mystery, Wind's Shadow, Elemental Harmony |
| Sorcerer later | Flame Jet, Wind's Delight, Fiery Star Trail, Light of Dawn | Elemental Body, Lightning Mystery, Void Bubble, Raging Wildfire |
| Sage early | Flame Jet, Wind's Delight, Flame Wolf Summon, Dark Bullet | Heart of Flame, Elemental Mystery, Tough Soul, Shadow Erosion |
| Sage later | Treantling Summon, Flame Wolf Summon, Shadow Impact, Dark Bullet | Elemental Mystery, Soul Impact, Shadow Erosion, Soul Spark |

Several builds tie, so one or two charm slots barely matter; Fireball is in none of the best ones.

"""
s=s[:a]+new+s[b:]
s=s.replace("## Sensitivity: Sorcerer against Sage (S)\n","## Sensitivity: Sorcerer against Sage (S)\nFrom the earlier one-swap-at-a-time search, at today's relics; its picks ranked 1st to 4th in the full run.\n")
s=s.replace("""| Blue and Purple new skills | +7% | -2% | +2% |
| all new skills | -11% | +6% | +1% |""","""| Blue and Purple new skills | +8% | -3% | +3% |
| all new skills | -11% | +9% | -1% |""")
s+="\nThese figures are from the run over every combination. With all new skills the toughest fight is now level (Sage by under 1%).\n"
open(p,"w",encoding="utf-8",newline="").write(s)
