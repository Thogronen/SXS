# Battle simulator: which 4 relics to slot per element

Script: `scripts\battle_sim.py` (opens `sxs.db` read-only; reads `data\level_props.csv`, `notes\relics_all.csv`). Built 2026-12-16.

```
python scripts\battle_sim.py --pools 11,21,31              # all classes, chest pools you have now (about 40 s)
python scripts\battle_sim.py --class Mage --pools 11,21,31
python scripts\battle_sim.py --owned my_relics.txt         # only relics you own (id or name per line)
python scripts\battle_sim.py                               # every non-task relic in the game (long-range view, about 3 min)
python scripts\battle_sim.py --hits                        # predicted hit numbers to compare with the game
  options: --skill-rank N  --mastery N  --relic-level N  --survive W
```

## Read this first
- **The damage formula is checked against two in-game hits (2026-12-16).** Blazing Fire Ring hit 7,379 and 6,471 on the Battle Test's two elites; the model gives 7,369 and 6,462 (slot level 39, rank 6). That covers attack against defence, affinity, mastery, the level-gap bonus and these monsters' stats. It does **not** check kill times, win rates, skill order, Wind's Delight or other classes.
- The stat screen leaves out Charm stats; the script adds the Mage's four (`MAGE_CHARMS`).
- A slot adds only **+20%** of that relic's stats (owned relics already count). The sim ranks that +20%, with every slot at level 5.
- All 20 recommended slots together cut Mage time-to-kill by about 17% (model).
- Picks are not filtered by what you own. Take the listed ones you own, or use `--owned`. **Task relics are left out** (their value grows with a server-side counter).

## Recommended four per element (chest pools 11/21/31, Elite I, relic level 5, star 0)
Listed roughly best first for PvE. "same" = the same four for PvP. Names are in-game names; ids as in `relics_all.csv`.

### Mage
| Element | PvE | PvP |
|---|---|---|
| Wind | Fate's Grand Banner (61705), Stormcaller's Lyre (61205), Truestrike Arrow (61713), Megastinger (62211) | same |
| Water | Mirror of Reflections (61805), Frost Casket (61808), Cascade Kingblade (61809), Maelstrom Core (61303) | Mirror of Reflections (61805), Cascade Kingblade (61809), Nymph's Sword Hilt (61301), Waterfowl Charm (61806) |
| Fire | Everburn Throne (61405), Sunblade (61401), Hellbloom Delusion (61408), Pyrocycle Sigil (61404) | same |
| Light | Thunder Wraith (61505), Horn of Abundance (61005), Gold Seeker (62013), Exalted Queen (61515) | same |
| Dark | Abyssal Glyph Whip (61607), Abyssal Obsidian (61611), Blight Casket (61108), Phantom Hourglass (61606) | Eclipse Mirror (61608), Abyssal Glyph Whip (61607), Phantom Hourglass (61606), Blight Casket (61108) |

### Sorcerer
| Element | PvE | PvP |
|---|---|---|
| Wind | Fate's Grand Banner (61705), Megastinger (62211), Stormcaller's Lyre (61205), Truestrike Arrow (61713) | Fate's Grand Banner (61705), Megastinger (62211), Chronoflute (61716), Windrend Shell (62209) |
| Water | Mirror of Reflections (61805), Nymph's Sword Hilt (61301), Cascade Kingblade (61809), Frost Casket (61808) | Mirror of Reflections (61805), Nymph's Sword Hilt (61301), Cascade Kingblade (61809), Kami's Elixir (61812) |
| Fire | Everburn Throne (61405), Sunblade (61401), Hellbloom Delusion (61408), Pyrocycle Sigil (61404) | Everburn Throne (61405), Sunblade (61401), Hellbloom Delusion (61408), Phantomfire Chain (61905) |
| Light | Horn of Abundance (61005), Thunder Wraith (61505), Pinnacle Radiance (61007), Golden Monarch's Axe (61514) | Mirage Musicbox (61507), Horn of Abundance (61005), Thunder Wraith (61505), Golden Monarch's Axe (61514) |
| Dark | Abyssal Glyph Whip (61607), Blight Casket (61108), Abyssal Obsidian (61611), Phantom Hourglass (61606) | Abyssal Glyph Whip (61607), Phantom Hourglass (61606), Blight Casket (61108), Imp's Statuette (61604) |

### Sage
| Element | PvE | PvP |
|---|---|---|
| Wind | Fate's Grand Banner (61705), Megastinger (62211), Heat Propulsor (61708), Stormcaller's Lyre (61205) | Fate's Grand Banner (61705), Megastinger (62211), Stormcaller's Lyre (61205), Truestrike Arrow (61713) |
| Water | Mirror of Reflections (61805), Frost Casket (61808), Bubble Tube (62312), Cascade Kingblade (61809) | Mirror of Reflections (61805), Waterfowl Charm (61806), Cascade Kingblade (61809), Nymph's Sword Hilt (61301) |
| Fire | Everburn Throne (61405), Hellbloom Delusion (61408), Burst Arrow (61908), Sunblade (61401) | Everburn Throne (61405), Sunblade (61401), Wildfire Horn (61906), Dragonheart Inferno (61403) |
| Light | Thunder Wraith (61505), Horn of Abundance (61005), Golden Monarch's Axe (61514), Gold Seeker (62013) | Thunder Wraith (61505), Horn of Abundance (61005), Gold Seeker (62013), Exalted Queen (61515) |
| Dark | Abyssal Glyph Whip (61607), Blight Casket (61108), Clockwork Arcanum (61107), Imp's Statuette (61604) | Abyssal Glyph Whip (61607), Clockwork Arcanum (61107), Blight Casket (61108), Abyssal Obsidian (61611) |

### Warrior
| Element | PvE | PvP |
|---|---|---|
| Wind | Frostbite Lance (61707), Stormcaller's Lyre (61205), Truestrike Arrow (61713), Heat Propulsor (61708) | Frostbite Lance (61707), Stormcaller's Lyre (61205), Truestrike Arrow (61713), Stormswallow Medal (61706) |
| Water | Hunter's Requiem (62311), Frost Casket (61808), Maelstrom Core (61303), Nymph's Sword Hilt (61301) | Hunter's Requiem (62311), Nymph's Sword Hilt (61301), Cascade Kingblade (61809), Waterfowl Charm (61806) |
| Fire | Everburn Throne (61405), Ashen Hoop (61907), Sunblade (61401), Burst Arrow (61908) | Phantomfire Chain (61905), Everburn Throne (61405), Flame Crest Charm (62411), Ashen Hoop (61907) |
| Light | Thunder Wraith (61505), Horn of Abundance (61005), Gold Seeker (62013), Exalted Queen (61515) | Mirage Musicbox (61507), Thunder Wraith (61505), Horn of Abundance (61005), Gold Seeker (62013) |
| Dark | Demon Scroll (61609), Blight Casket (61108), Imp's Statuette (61604), Abyssal Obsidian (61611) | Demon Scroll (61609), Abyssal Obsidian (61611), Eclipse Mirror (61608), Clockwork Arcanum (61107) |

### Knight
| Element | PvE | PvP |
|---|---|---|
| Wind | Heat Propulsor (61708), Frostbite Lance (61707), Stormcaller's Lyre (61205), Truestrike Arrow (61713) | Frostbite Lance (61707), Stormswallow Medal (61706), Stormcaller's Lyre (61205), Truestrike Arrow (61713) |
| Water | Frost Casket (61808), Maelstrom Core (61303), Nymph's Sword Hilt (61301), Mirror of Reflections (61805) | Nymph's Sword Hilt (61301), Maelstrom Core (61303), Waterfowl Charm (61806), Mirror of Reflections (61805) |
| Fire | Hellbloom Delusion (61408), Burst Arrow (61908), Everburn Throne (61405), Ashen Hoop (61907) | Everburn Throne (61405), Wildfire Horn (61906), Ashen Hoop (61907), Sunblade (61401) |
| Light | Thunder Wraith (61505), Horn of Abundance (61005), Golden Monarch's Axe (61514), Luminbomb (62016) | Thunder Wraith (61505), Golden Monarch's Axe (61514), Horn of Abundance (61005), Flawless Band (61513) |
| Dark | Blight Casket (61108), Phantom Hourglass (61606), Imp's Statuette (61604), Demon Scroll (61609) | same |

### Duelist
| Element | PvE | PvP |
|---|---|---|
| Wind | Frostbite Lance (61707), Stormcaller's Lyre (61205), Truestrike Arrow (61713), Fate's Grand Banner (61705) | same |
| Water | Hunter's Requiem (62311), Maelstrom Core (61303), Mirror of Reflections (61805), Nymph's Sword Hilt (61301) | Mirror of Reflections (61805), Cascade Kingblade (61809), Hunter's Requiem (62311), Nymph's Sword Hilt (61301) |
| Fire | Everburn Throne (61405), Sunblade (61401), Ashen Hoop (61907), Hellbloom Delusion (61408) | same |
| Light | Thunder Wraith (61505), Horn of Abundance (61005), Golden Monarch's Axe (61514), Pinnacle Radiance (61007) | Thunder Wraith (61505), Horn of Abundance (61005), Gold Seeker (62013), Exalted Queen (61515) |
| Dark | Demon Scroll (61609), Blight Casket (61108), Abyssal Glyph Whip (61607), Imp's Statuette (61604) | Demon Scroll (61609), Abyssal Glyph Whip (61607), Blight Casket (61108), Clockwork Arcanum (61107) |

## Mage: how firm is this
Re-ran with one assumption changed at a time (skill rank 4 to 9, mastery 0 to 1500, Wind's Delight at half or double, survival weight 0 to 1, relic level 1 to 10):
- **Firm at relic level 5 and up:** Fate's Grand Banner (Wind), Mirror of Reflections (Water), Everburn Throne (Fire), Abyssal Glyph Whip (Dark). At level 1, Mirror and Abyssal Glyph Whip drop out. Fire is all Gold and the easiest element to fill.
- Skill rank 4 to 9 and Wind's Delight at half or double change nothing; mastery changes at most one relic (rerun after the cast-everything change).
- **Soft:** Light and Dark (no Light or Dark skill equipped, differences under 1%) and the last two Water slots.
- Weighting survival fully swaps relics toward HP and DEF.
- Relic level matters: at 1 or 10 several picks change. Re-run when the cap moves.

## Model
- **Damage** follows `BattleFormulaHandler.Damage`: (ATK x skill % + flat) x ATK/(ATK+DEF), flat damage add/reduce, element or physical affinity and mastery against the target's base values, damage add/reduce %, level-gap table, block, crit (5% + rate; multiplier at least 1.3). Turn interval 100000/sqrt(SPD).
- **Skills:** percentages, flat part, cooldown from `TbEntityProp` x the rank curve (rank 6), level curve 1801 at slot level 38. Attack is assumed as the base stat for every damage skill. Cooldown n = unavailable for your next n turns. All skills start ready, and every ready, useful skill is cast on your turn (user, in game), strongest first; heal only below 65% HP, shield only when none. There is no basic attack when nothing is ready.
- **Monsters:** `TbStageInfo` -> `TbMonsterGroupInfo` -> `TbRolePropGroupInfo` curve x the monster's factors. Targets: level 44 Sylvanwolf pair (stage 62044), pack with rider (63044), Golem level 44 and 50 (64044, 64050), dungeon Cyclopean Geocrusher (30105). Control does not work on monsters with a Resilience bar.
- **Relics:** level-curve value x star factor, +20% in a slot. Base-% relics apply to the computed base stat (Mage base ATK 1,880).
- **Score** used to rank: -ln(time to kill) + w x ln(time to die), averaged over scenarios. w: Mage, Sorcerer, Duelist 0.35; Sage, Warrior 0.5; Knight 0.8. Top single relics, then the best four of the top seven per element.

## Assumptions (none verified unless said)
| Topic | Assumed |
|---|---|
| Your stats | stat screen 2026-12-16: ATK 6,630, DEF 4,940, HP 32,600, SPD 3,690, crit 5.32% / 54.8%, mastery 280, affinities Wind 540, Water 66, Fire 302, Light 204, Dark 144 |
| Other classes | your sheet, minus the Mage class part, plus theirs from the tables; class levels 20 (+20 for the second class). Gear does not change |
| Skills, Mage (your Fire set) | Blazing Fire Ring, Flame Jet, Fireball, Wind's Delight; slot level 38; rank 6 (orange is rank 6 to 9). Wind's Delight damage is a guess (30% per wave, 7 waves). Charms: Heart of Flame, Elemental Mystery, Elemental Body, Tough Soul (identified from the icons) |
| Skills, other classes | one fixed four per class, in `LOADOUT` in the script; edit it to match yours |
| Charm procs, burn, shields, summons (other classes) | chances and sizes are guesses (`PROCS`, `summon=`) |
| Monster skills | physical, single target on you; monster mastery and affinity as tabled |
| PvP opponent | same level, rank and sheet, its class's default skills, **no relic slot bonus**, equal Power so both get the +0.3 damage gap bonus (facts R006); heals and shields halved |
| Not modelled | partner passive procs and pet ability trees (pets and partners themselves: `companions.md`), goddess blessings, movement and range, airborne/knock-back positioning, dispels, buffs such as Valor Surge |

## Other findings
- PvP win rates swing from 0% to 100% on small changes because crit and procs are the only randomness. Compare time-to-kill and time-to-die instead.
- With your real stats the Mage beats the level 44 Golem in the model but not the Geocrusher or level 50 Golem. Pets and partners are left out, so it is likely too harsh.
- Do not compare classes against each other from this: other classes' skill sets and procs are rough.
- Without `--pools` the list is mostly later-season Gold relics you cannot get yet.

## What is still unverified
- Kill times, win rates, skill order, Wind's Delight, monster skill targeting, PvP reference Power, the Power-gap cap.
- Which stat other skills scale on (Attack is confirmed only for Blazing Fire Ring).

## Calibrate in game: Battle Test
Character panel, Skills tab, Battle Test button (unlocks at level 40). Pick enemy type, Difficulty, 10/30/50 rounds, monster HP normal or unlimited, monster damage normal or 1. The result screen shows total damage, rounds and average damage per round.
- **Comparing relics:** keep the settings, swap one slot, run a few times each and compare averages. No simulator needed.
- **Comparing with the model** (`--test`; Difficulty 1, unlimited HP, damage 1, 10 rounds, your Fire set): Minion Monster about 8,800 a round, Boss 7,700, Dual Elite Monsters 14,800. The Wind's Delight guess and area coverage affect these; the gap tells us how wrong they are.
- **Single hits** (`--hits`, non-crit): Fireball should show about 6,870 on the Shielded Sylvanwolf Warrior and 6,020 on the Shaman; Flame Jet about 3,630 and 3,190 per hit.
