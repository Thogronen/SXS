# Pets (Fantomons) and partners in the battle simulators

Code: `scripts\companions.py`, config `scripts\companions.json`, used by `battle_sim.py` and `grid_sim.py`. Built 2026-12-16. All fight results are model output, not measured.

```
python scripts\battle_sim.py --checks     # bosses: no companions, configured party, each what-if pet
python scripts\battle_sim.py --parties    # all 20 trios against the team dungeon boss (Geocrusher)
python scripts\companions.py              # affinity stats per partner, now and 10 levels up
  options: --pet Falko|none  --party Killian,Hermes,Qin|none  --no-companions  --companions FILE
python scripts\grid_sim.py --battle-test --pet Falko [--party Killian,Hermes,Qin]
```

## Your data (your Companion screen, 2026-12-16)
No pets. Partners and affinity: Killian 20, Hermes 20, Qin 20, Akane 17, Karlos 2, Chief 1. Killian and Hermes show an upgrade arrow (meaning not checked). **Which partners you field is not known.**

## Stats partners give you
Every partner you have met adds affinity stats to you, fielded or not. These stats are a category of your own stat breakdown ("Companion Bonus Stats"), so they are **already in the ATK, DEF, HP and SPD you gave**, and the sims add nothing.

| Partner | Affinity now: ATK / HP / DEF / SPD / percent | 10 levels higher |
|---|---|---|
| Killian | 20: 138 / 768 / 145 / 145 / base HP 4%, DMG taken -1% | 30: 334 / 1,421 / 270 / 253 / base HP 7% |
| Hermes | 20: 153 / 925 / 138 / 116 / base ATK 4%, DMG +1% | 30: 283 / 1,602 / 334 / 216 / base ATK 7% |
| Qin | 20: 138 / 925 / 145 / 121 / base SPD 4%, DMG +1% | 30: 334 / 1,602 / 270 / 225 / base SPD 7% |
| Akane | 17: 138 / 665 / 145 / 81 / base ATK 4% | 27: 259 / 1,239 / 270 / 225 / DMG +1% |
| Karlos | 2: 0 / 109 / 0 / 0 / base SPD 1% | 12: 92 / 444 / 57 / 48 / base SPD 4% |
| Chief | 1: 0 / 0 / 0 / 0 / base HP 1% | 11: 54 / 306 / 57 / 69 / base HP 4% |

Affinity needed (same for all six): level 2 = 300, 11 = 4,660, 12 = 5,240, 17 = 8,440, 20 = 10,600, 27 = 16,630, 30 = 19,750. Your cap at Elite I is 50. Gift costs: `shop_value.md` section 21.

## Where fielded partners can fight
| Fight | Team allowed (`TbStageInfo.SupportTeam`) | Partners |
|---|---|---|
| Geocrusher, stage 30105 (daily team dungeon) | yes; 4 players, must be full (`TbGamePlayModeInfo`) | 3 |
| World Golem 64044 / 64050 | no | 0 |
| Battle Test, Arena | no | 0 |

That your Golem fights are stages 64044 and 64050 is an assumption carried over from the earlier model.

## Results (Mage, ATK 6,630, no pet)
| Fight | No companions: time-to-kill / time-to-die / win | With companions |
|---|---|---|
| Golem level 44 | 18,434 / 24,143 / 100% | same (solo) |
| Geocrusher | 27,224 / 15,856 / 0% | Killian+Hermes+Qin: 10,057 / 63,425 / 100% |
| Golem level 50 | 46,885 / 9,177 / 0% | same (solo, and you have no pet) |

The idea that missing pets and partners explain the losses **holds for the Geocrusher** (it is a four-person fight) and **does not hold for the level 50 Golem** (solo stage, no pet). If three partners could join the level 50 Golem the model would win (16,880 / 33,280), but the table says they cannot.

**Best party in the model:** Hermes+Qin+Karlos (9,654) and Killian+Hermes+Qin (10,057) are first; all 20 trios win. Qin and Karlos have the same kit and stats, so affinity does not matter for the fighter. The config fields Killian+Hermes+Qin.

**How much to trust the Geocrusher result (sensitivity):**
| Change | Result |
|---|---|
| 1 or 2 partners instead of 3 | still 100% |
| Partner level 38 / 30 / 20 instead of 44 | 100% / 35% / 0% |
| Every boss cast hits all four | still 100% (time-to-die falls to 15,856) |

## Relic picks
- Chest pools 11/21/31: **no Mage pick changes** from the party (PvE or PvP). Gains from each relic are smaller against the Geocrusher.
- All relics: one change with the party, Light: Grip of Light out, Colorful Realm in.
- If you get a pet, some Light, Dark, Wind or Water picks would move (pools 11/21/31): every pet changes at least one Dark pick. Rerun with `--pet NAME --pools 11,21,31` then.

## What-if pets (not yours today)
Level 30, unupgraded assist skill, main slot; the pet's stats are added because they are not on your panel. Damage per round in the Battle Test Boss rises from 14,437 to about 15,900 (Falko, Sylvaerie), 16,300 (Terragon), 17,100 (Kels), 18,000 (Zeioletus). No pet turns the level 50 Golem into a win.

## How it is modelled
| Part | Source | Model |
|---|---|---|
| Affinity stats | `NpcFriendshipLevelPropChunck`, `TbNpcInfo.LevelPropId`, curves 5000-5018; `CharacterPropCalculateIntent` lists them as their own category | already in your panel |
| Pet stats | `PetPropChunck`, `CalculatePetPropsAsOrnament`, curves 5080-5082; main 100%, 3 sub slots 50%, others 20% | what-if pet only, main slot, no ability tree |
| Pet assist skill | one per fight (`FightPetComponent`); `TbPetInfo`, `TbEntityProp`, curves 2021/2022, buff entities 243xx; triggers and limits from skill descriptions | damage, shield, heal, ATK buff, DEF stacks, ATK reduction on the target |
| Partner stats in a fight | `NpcFightData.CalcPropsWithoutSkill` = monster formula: `TbNpcLevelDetailInfo` role curve x class factors, plus stat passives (`CalcSkillPassiveProps`) | at level 44, Elite I |
| Partner skills | `TbNpcProfessionDetailInfo` (4 actives, 4 passives, ranks 5/6/6/5) | damage, Healing Touch, Void Blessing (extra absorbable HP once), Boiling Bloodlust (crit, 4 turns) |

The passive formula reproduces your Charm values (Tough Soul rank 6 = 2,026 HP, Elemental Mystery 180).

| Partner | Actives |
|---|---|
| Akane, Chief | Void Blessing, Ice Spike, Iron Thorn, Healing Touch |
| Hermes | Cyclone, Iron Thorn, Wind's Delight, Tempest Sphere |
| Qin, Karlos | Boiling Bloodlust, Leap Attack, Diving Gale, Mountain Collapse |
| Killian | Stonechief Summon, Iron Thorn, Water Assault, Fireball |

## Assumptions (not verified)
- Partner level = 44. The rule is on the server (`NpcFightProps`: rate 0.5, minimum 20, at most +5; how they combine is unknown).
- Affinity level does not change a partner's fighting stats or skills (the client formula uses only class, level and rank).
- Monsters do not scale with team size, use single-target skills and spread them evenly over the team.
- Gridless areas: enemies hit per skill are read from the descriptions.
- Pet skills are cast with your stats; their flat part uses skill level 38; unupgraded rank = first rank of the skill's colour (blue 1, purple 3).
- "Large target" (Zeioletus +20%) = monster with a Resilience bar.
- Stonechief uses the same guess as the Sage summon (45% ATK, 5 turns); Wind's Delight the same guess as yours.
- Only you have a pet: partners' own pets and the PvP opponent's pet are left out.

## Not modelled
Partner passives with triggers (Gale Shield, Unstable Aura, Blade Tempest, Wind's Whisper triggers if any), freeze, immobilize, armor break, knockback, dispels, airborne, pet ability tree, potential and materialization (level 100), relics on partners, Stellar Deity talent trees, event bonuses.

Grid Battle Test without pet: Boss 14,437 a round alone, 39,424 as a team with `--party Killian,Hermes,Qin` (a what-if).

In `grid_sim.py`, partners are a what-if only (`--party`, the game does not allow them in the Battle Test); their buff and heal skills are left out there, and the pet's area is "1 square around the target" read as a square.

## Screenshots that would settle it
1. **Daily dungeon team screen before the Geocrusher:** which partners fill the three slots, with each one's level, rank and Power.
2. **Each fielded partner's detail page:** level, HP, ATK, DEF, SPD, and the four skills with their icon colours, plus passives.
3. **Your stat details dialog, Companion category:** the affinity ATK/HP/DEF/SPD totals (model: ATK about 567 + percent, HP 3,392, DEF 573, SPD 463).
4. **The level 50 Golem screen before the fight:** whether an invite or assist button exists, and your exact stage.
5. **When you get a pet, the pet screen:** name, level, which slot (main or sub), assist skill name and icon colour, ability page.
6. A team-dungeon result screen (damage per member, rounds) would be the first real check of the party model.
