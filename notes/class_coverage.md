# Class coverage in the fight engines (2026-12-24)

Scope: released classes, class ranks 1-8, grid engine (`sim_port\rules\engine_rules.mjs` = `rust\src\rules_engine.rs`). Rank 9 (four classes, held by the release gate) has no rows and is left out.
**Nothing here is checked against real fights.** "Full" means: the in-game text was read beside the rule row and every effect in it that can act in a one-character fight is there, with numbers from the tables. It is not proof the engine times or stacks it as the game does.

## Answer
- **Not fully mapped, but close for Techniques and Charms:** 352 full, 23 partly, 1 unsure, 0 missing (each skill counted once; Warrior and Mage skills are listed once under the first line that uses them).
- **Fixed today** (marked † below): Frost Thorn, Frigid Spike, Frost Shatter and Frostfall Assault never froze anything; Eclipse Pursuit had range 2 for the text's 6 and no Blind. Changed `sim_port\rules\extract_rules.py` and `kit_lines.py`, rebuilt `rules\out`. `test_kit`, `test_mech`, `test_all`, `test_surv` pass; JS and Rust identical on `all`, `kit`, `mech`, `surv`. Not committed.
- **Only the grid engine plays class skills.** The planner (`planner\combat.rs`) uses four Mage skills for every class, and relics and pets use hand-typed four-skill kits (`battle_sim.py` `LOADOUT`). Fixing skill rows changes nothing there.
- **The class tables are only partly used** (next section but one).

## What is assumed for every skill
| Assumption | Effect | Source |
|---|---|---|
| Flat damage of every player skill read at skill slot level 38 and the pre-Expert curve | too low for higher slot levels and ranks | facts SL001, SL002 |
| Later-rank skills read flat points on the first group's curve | late skills probably weaker than in game | `skill_coverage.md` |
| Default skill rank 3 unless the measurement sets another | numbers move with real ranks | `extract_rules.py` |
| Monsters have no dispellable buffs | "dispels 1 buff" on enemies does nothing | rows |
| Airborne is not a state in the engine | effect in game unknown, not counted against a skill | rows |
| Summons use table units; summon level = player's | CF003 shows the Stonechief differs; other session's item | facts CF003 |

## Engine errors that affect every class (status 25 Dec, about 00:15)
- Dead monsters: **fixed** for survival fights (EA001): they leave the board and only health removed counts.
- Ties between sets that clear a stage: **fixed** (TK001): more damage first, then fewer turns to kill. It orders sets only; a stat or gear gain on an already-cleared stage still reads about 0.
- Round counting: **fixed** (EA002): the stage decides between your own turns and the fight-wide round.
- Fixed damage and monsters' Pro Skill DMG Reduce: **measured (SL003) and built (SL004)** in both engines.
- Searches now offer only skills of the character's class rank or below (SL005). Rankings rerun for islands 0-2 only (RR002); islands 3-7 wait for a character per island.

## Skill skins
`TbSkillSkinInfo`: a skin makes the fight use another skill id (`FightSkillBaseInfo`, `FightUsedSkills` in the class table lists them). All 20 Technique skins have the same damage factors and rank curve as their base skill (compared in `TbEntityProp`), so **rankings can use the base skill**. Three have no rule row (the Lava Bomber, Pyre Monarch and Eclipse Wraith skins) and Scorching Flint's row lacks its on-kill Blast Spirit; none is in a ranking pool. The rank 7 skins are unreleased. This settles the "7 skills with no row" question in `engine_check`.

## Class tables: what the engines read
| Table or field | What it holds | Grid engine measurements | Planner |
|---|---|---|---|
| `TbProfessionBaseInfo.FeatureProps` | HP/ATK/DEF/SPD % and the extra stat (below) | read, through `decoded_class_stats` (table export): the Mage sheet is re-scaled by class percent | read (only Mage and Sorcerer ever chosen) |
| `LevelPropId` curves 3060-3089 (flat HP/ATK/DEF/SPD and a % per level) | class level stats from every class you hold | **ignored** | read (`combat.rs`) |
| Player level and sub-rank curves | base stats | **not per island**: one Mage sheet, level 45 | read |
| `Skills` | the class's skill pool | read | only the Sorcerer line's costs and counts |
| `FightUsedSkills` | skin effects | rows built, not in any pool | ignored |
| `PrePro`, `PromoteConditon`, `TbProfessionLevelCostInfo` | line, promotion gate, badge costs | line only | read |
| `TbGameSettings.SkillProfessionRankFactors` | Power score weight of later-rank skills | not needed for damage | read by the Power rating |
| `TbEquipTypeInfo.Professions` | which weapons and off-hands a class wears | not used (gear is a finished sheet) | not checked |
| Class-against-class damage stats | PvP only | ignored | ignored |

Typed by hand: the character sheet and class levels in `battle_sim.py` (`SHEET`, `CLASS1_LEVEL`, `CLASS2_LEVEL` = 20) that pets and relics use, and its four-skill kits (`tier_page.py` overrides four of them).

Class level curves do **not** tell the lines apart: at level 100 every curve gives +10% to each of HP, ATK, DEF and Speed and the same flat points within a class rank (`data\level_props.csv`, classes 3060-3089). Only `FeatureProps` and the skills do.

## Base numbers per class (table-verified, `decoded_class_stats`)
The percentages replace the previous rank's, they do not add up.

| Class | HP% | ATK% | DEF% | SPD% | Extra | Class level curve |
|---|---|---|---|---|---|---|
| Warrior | 9 | 6 | 9 | 6 | - | 3060 |
| Knight | 15 | 9 | 15 | 11 | 10% Block | 3062 |
| Paladin | 24 | 16 | 24 | 18 | 15% Block | 3066 |
| Guardian | 34 | 26 | 34 | 28 | 20% Block | 3070 |
| Templar | 44 | 36 | 49 | 38 | 20% Block | 3074 |
| Justicar | 56 | 48 | 64 | 49 | 20% Block | 3078 |
| Vindicator | 68 | 60 | 79 | 60 | 20% Block | 3082 |
| Caelifer | 80 | 72 | 94 | 71 | 20% Block | 3086 |
| Duelist | 10 | 15 | 10 | 15 | 10% Crit rate | 3063 |
| Berserker | 17 | 24 | 17 | 24 | 15% Crit rate | 3067 |
| Conqueror | 26.5 | 34.5 | 27 | 34 | 20% Crit rate | 3071 |
| Ravager | 37 | 44 | 37 | 49 | 20% Crit rate | 3075 |
| Marauder | 48.5 | 55.5 | 49 | 64 | 20% Crit rate | 3079 |
| Doomreaver | 60 | 67 | 61 | 79 | 20% Crit rate | 3083 |
| Infernifer | 71.5 | 78.5 | 73 | 94 | 20% Crit rate | 3087 |
| Mage | 5 | 14 | 5 | 6 | - | 3061 |
| Sorcerer | 10 | 19 | 9 | 12 | 10% Block Pierce | 3064 |
| Archmage | 16.5 | 29.5 | 16 | 20 | 15% Block Pierce | 3068 |
| Destroyer | 27 | 39 | 26 | 30 | 20% Block Pierce | 3072 |
| Magister | 37 | 54 | 36 | 40 | 20% Block Pierce | 3076 |
| Arcanarch | 48 | 68 | 49 | 52 | 20% Block Pierce | 3080 |
| Thaumaturge | 59 | 82 | 62 | 64 | 20% Block Pierce | 3084 |
| Entropist | 70 | 96 | 75 | 76 | 20% Block Pierce | 3088 |
| Sage | 12.5 | 12.5 | 12.5 | 12.5 | 5% Crit RES, 10% Healing | 3065 |
| Arcanist | 20.5 | 20.5 | 20.5 | 20.5 | 7.5% Crit RES, 15% Healing | 3069 |
| Dominator | 30.5 | 30.5 | 30.5 | 30.5 | 10% Crit RES, 20% Healing | 3073 |
| Prophet | 45.5 | 40.5 | 40.5 | 40.5 | 10% Crit RES, 20% Healing | 3077 |
| Hierarch | 60.5 | 53 | 52.5 | 51 | 10% Crit RES, 20% Healing | 3081 |
| Demiurge | 75.5 | 65.5 | 64.5 | 61.5 | 10% Crit RES, 20% Healing | 3085 |
| Omnifex | 90.5 | 78 | 76.5 | 72 | 10% Crit RES, 20% Healing | 3089 |

## How each class scales, and the stats it wants
Confident (tables):
- The class percent multiplies only the level and sub-rank base, not gear. Its weight falls as gear grows.
- ATK counts twice in the damage formula (skill % of ATK, then ATK / (ATK + DEF)).
- Sorcerer line: highest ATK% (19 to 96) and Accuracy 10-20%; Accuracy does little until monsters block (Harpadia on). Techniques are mostly elemental (48 of 54 damaging or buff rows carry Water, Wind, Fire or Light), so Elemental Mastery over Physical.
- Sage line: even %, Healing and Crit RES; 22 of its Techniques are Dark, with summons, Erosion and healing.
- Knight line: highest DEF% and HP%, Block 10-20%; several Charms and Techniques scale with DEF; 30 non-elemental against 24 elemental Techniques, so both masteries.
- Duelist line: highest SPD%, Crit 10-20%; 25 non-elemental against 29 elemental.

Model estimate (SW020, one character, one Mage sheet, not checked in game). Gain per +10% of a stat or +5 points of a rate, Sorcerer / Sage / Knight / Duelist: ATK 13.6/12.5/12.7/13.5, HP 6.3/6.6/7.3/7.2, SPD 5.6/5.0/5.9/5.3, Damage 5.1/5.3/4.9/5.3, DMG taken 3.1/3.2/3.7/3.6, DEF 3.1/3.2/3.8/3.6, Accuracy 0.7/2.8/2.6/2.9. So the order for every line is ATK, then HP and Speed, then Damage; the lines differ by little. Speed pays in steps (SW014). Full advice: `stat_targets.md`.

Has to wait for fixes:
- Any difference **between** lines smaller than about 1 point: class level stats are missing, the sheet is a Mage's, and SW020 predates the later skill rules (SW021-SW026) and today's freeze fix.
- Speed, Crit and area values: the dead-monster and round fixes are in, the values have not been measured again. Flat-damage-heavy skills still wait (slot level and curve per character, SL001, SL002).
- Sage healing and team buffs (one character per fight), summon strength.
- Scaling across islands: needs a character per class and island from the tables and that island's monsters.

## Rankings and pages to redo together
| Output | Page | Made by (`scripts\hub_design\` unless another script folder holds it) | Uses class skill rows? | Why redo |
|---|---|---|---|---|
| `sets.json` | setup / set pages | `sets_search.py` | yes | freeze fix (Frost Thorn, Frigid Spike, Frost Shatter, Frostfall Assault are in stored Sorcerer sets), dead-monster and round fixes |
| `skills_rate.json`, `skills_mine.json` | Goddess Statue, skill book | `skill_rate.mjs`, `skill_mine.mjs` | yes | older than SW017-SW026 |
| `stat_worth.json` -> `people_data.json` | companions | `stat_worth.mjs`, `people_data.py` | yes | `people_data.json` is older than the newest stat values |
| `spread.json`, `set_worth.json`, `line_worth*.json` | gear (forge), armory, castle, wall | `spread.mjs`, `set_worth.mjs`, `line_worth*.mjs` | yes | rounds rule; scratch engine copy for set effects |
| `class_tier_list.md`, `class_region_tiers.csv` | class tier list | `sim_class_kits.mjs`, `build_class_tier_list.py` | yes (game's recommended kits) | 21 Dec |
| `arena_skill_tiers.md` | arena tiers | `build_pvp_skill_tiers.mjs` | yes | 21 Dec |
| `pets_data.json` | pets | `pets_data.py` (Python timeline) | no, typed kits | only after moving to the grid engine |
| `relics_modes.json`, `relics_page.json`, `relic_tier_list.md` | relics, planner relic picks | `relics_modes.mjs` (`battle.rs` WASM), `tier_list.py` | no, typed kits | same |

Order: first a character per class and island, with its skill slot level and sub-rank curve (the tie-breaker is in, TK001); then `sets`, `skills_rate`, `skills_mine`, `stat_worth`, `people_data`, `spread`, `set_worth`, `line_worth`, tier lists. Pets and relics wait for the unified engine. **No ranking was rerun.**

# Skills per class
† = fixed on 24 Dec. Proof for "full" rows is the text-against-row reading; `notes\skill_coverage.md` has the earlier line-by-line run.

## Knight line

### Warrior (class rank 1): 23 of 26 full

- Techniques, full: Edge Strike, Heavy Impact, Lion Combo, Quadrant Slash, Whirlwind Slash, Leap Attack, Luminous Shield, Diving Gale, Boiling Bloodlust, Phantom Assault
- Charms, full: Insightful Eye, Crystal Armor, Life Blessing, Block Awareness, Feline Dance, Warrior's Essence, Strength Rules, Counter Blade, Pure Protection, Blade of Lament, Relentless Frenzy, Blade Tempest, Iron Fortress

| Not full | State | What differs | Proof |
|---|---|---|---|
| Wind Blade Slash | partly | knockback not applied | text: chance to knock back; row has no knock op; engine moves monsters only from Charm ops |
| Gravity Pull | partly | the pull to you is not done, only the damage | text: pulls them to the caster; row has no post/pull (no damage-less hit in entity 10700) |
| Mountain Collapse | partly | knockback not applied | text: chance to knock back; row has no knock op; engine moves monsters only from Charm ops |

### Knight (class rank 2): 10 of 11 full

- Techniques, full: Stunning Strike, Frostbite Blossom, Guardian Ring, Ricocheting Shield, Heart of Challenge
- Charms, full: Eye for an Eye, Pursuit of Victory, Defensive Assault, Rebound, Ripple Impact

| Not full | State | What differs | Proof |
|---|---|---|---|
| Valor Surge | partly | the dispel it gives allies / you is not applied | text against row (no dispel op); matters only when a monster has put something on you |

### Paladin (class rank 3): 9 of 10 full

- Techniques, full: Lunarwater Threads, Desperate Protection, Star Shattering Slash, Holy Purification
- Charms, full: Stone Skin, Reflective Armor, Source of Vitality, Potential Rebirth, Block Mastery

| Not full | State | What differs | Proof |
|---|---|---|---|
| Forceful Charge | partly | knockback not applied | text: chance to knock back; row has no knock op; engine moves monsters only from Charm ops |

### Guardian (class rank 4): 10 of 12 full

- Techniques, full: Seismic Tide, Swirling Blade, Light Sword Array, Hamper Strike, Phantom Blade
- Charms, full: Soul Protection, Iron Will, Holy Aegis, Frigid Glint, Frigid Aura

| Not full | State | What differs | Proof |
|---|---|---|---|
| Raging Maelstrom | partly | knockback not applied | text: chance to knock back; row has no knock op; engine moves monsters only from Charm ops |
| Oath of Vigil (Charm) | partly | acts only with the pretend teammate on | SW026 |

### Templar (class rank 5): 12 of 12 full

- Techniques, full: Last Stand, First Light, Dawnburst, Sacred Shine, Sanctified Soul, Iron Slashes
- Charms, full: Holy Bulwark, Healing Shift, Punishment Sigil, Holy Restoration, Holy Recuperation, Sacred Rhythm

### Justicar (class rank 6): 11 of 12 full

- Techniques, full: Aether Rush, Prism Aegis, Phantom Current, Tidal Whirl, Radiant Twinshield
- Charms, full: Retributive Might, Skyglow, Sacred Blessing, Ice Shackles, Tide Sigil, Fortified Shell

| Not full | State | What differs | Proof |
|---|---|---|---|
| Radiant Spiritblade | unsure | the 5-Charge bonus gives +30% at the default rank; the text says 50% | TbEntityProp(24079) 0.5 x rank curve against item_10137_func_desc |

### Vindicator (class rank 7): 10 of 12 full

- Techniques, full: Counter Stance, Warforged Edge, Radiant Roar, Charged Slash, Frost Protection
- Charms, full: Iron Solidarity, Divine Bulwark, Bulwark Will, Energy Flux, Frost Domain

| Not full | State | What differs | Proof |
|---|---|---|---|
| Flurry Strike | partly | knockback on the last hit not applied | text: chance to knock back; row has no knock op; engine moves monsters only from Charm ops |
| Covenant Aegis (Charm) | partly | acts only with the pretend teammate on | SW026 |

### Caelifer (class rank 8): 12 of 12 full

- Techniques, full: Lumen Nova, Lucent Edge, Vapor Bloom, Frostcast, Starfall Sever, Fatal Verdict
- Charms, full: Luminous Restoration, Last Bastion, Skyrider Rimefield, Stoneward Prayer, Adamant Reprisal, Skyknight's Might


## Duelist line

### Duelist (class rank 2): 11 of 11 full

- Techniques, full: Flash Dash, Fire Slash, Shattering Sigil, Sunset Sword, Darkness Descends, Flame Aura
- Charms, full: Indomitable Will, Blazing Clash, Frame of Battles, Crit Mastery, Potential Vitality

### Berserker (class rank 3): 10 of 10 full

- Techniques, full: Asura's Grasp, Eclipse Slash, Doom Blade, Hunter's Judgment, Gale Dance
- Charms, full: Blade Siphon, Soul Splash, Desperate Valor, Blade of Judgment, Soulfire Protection

### Conqueror (class rank 4): 11 of 12 full

- Techniques, full: Hellfire Requiem, Blade Storm, Soul Piercer, Flickering Blade, Flash Fire
- Charms, full: Blazing Momentum, Piercing Assault, Soul Breaker, Sharp Feathers, Spirit in Fire, Tactical Adaptation

| Not full | State | What differs | Proof |
|---|---|---|---|
| Dreadful Shadow | partly | Fear not applied | status 24194 listed, no effect; entry text: it will not target you first, so it matters only with summons |

### Ravager (class rank 5): 12 of 12 full

- Techniques, full: Air Break, Night Curse, Shattering Dance, Solaris Storm, Glacial Song, Shadow End
- Charms, full: Windless Lord, Tempest Edge, Dominant Gaze, Shadowstep, Flaming Heel, Scarlet Zeal

### Marauder (class rank 6): 11 of 12 full

- Techniques, full: Raining Blades, Shadowflash Dance, Doomcord, Sinseal, Inferno Sever
- Charms, full: Grim Pursuit, Razor Momentum, Zephyr Battle Zeal, Ruinblight, Hellblood Frenzy, Blight Armor

| Not full | State | What differs | Proof |
|---|---|---|---|
| Hellfire Fist | partly | knockback not applied | text: chance to knock back; row has no knock op; engine moves monsters only from Charm ops |

### Doomreaver (class rank 7): 12 of 12 full

- Techniques, full: Tempest Call, Whirling Blades, Void Slash, Shadow Devour, Ignition Strike, Starfire Annihilation
- Charms, full: Temporal Swiftness, Starfire Edge, Ironclad, Shadow Stealth, Shadow Shatter, Bloodlust Zeal

### Infernifer (class rank 8): 12 of 12 full

- Techniques, full: Phantom Blitz, Skyfall Gale, Crimson Harvest, Wraith Strike, Cinder Rend, Flamesoul Covenant
- Charms, full: Bladegale Conflux, Zephyr Cascade, Nethercrown, Abyssal Shadowmark, Soulrend Detonation, Shadowward


## Sorcerer line

### Mage (class rank 1): 23 of 26 full

- Techniques, full: Water Shot, Tempest Sphere, Water Assault, Cyclone, Stonechief Summon, Fireball, Blazing Fire Ring, Ice Spike, Wind's Delight, Void Blessing, Flame Jet
- Charms, full: Unstable Aura, Gale Shield, Heart of Flame, Dew's Blessing, Wind's Whisper, Tough Soul, Mana Surge, Elemental Mystery, Insight, Flaming Path, Curse Resonance, Elemental Body

| Not full | State | What differs | Proof |
|---|---|---|---|
| Iron Thorn | partly | Immobilize not applied (only the resilience bar damage) | status 24020 is listed but has no effect in the engine |
| Healing Touch | partly | the dispel it gives allies / you is not applied | text against row (no dispel op); matters only when a monster has put something on you |
| Water to Ice (Charm) | partly | the 30% chance to Freeze is missing | text; row has only the extra hit |

### Sorcerer (class rank 2): 10 of 11 full

- Techniques, full: Flickering Stars, Lightning Chain, Fiery Star Trail, Frosty Nova, Light of Dawn
- Charms, full: Lightning Mystery, Void Bubble, Wind's Shadow, Raging Wildfire, Elemental Harmony

| Not full | State | What differs | Proof |
|---|---|---|---|
| Energy Burst | partly | the Accuracy part is missing; +50% damage works | text; row has only the damage multiplier |

### Archmage (class rank 3): 10 of 10 full

- Techniques, full: Divine Wrath, Howling Hurricane, Aqua Vortex, Meteoric Flames, Fire Blast
- Charms, full: Incarnation of Light, Repelling Wind, Radiant Sear, Rapid Cast, Frost Guard

### Destroyer (class rank 4): 10 of 12 full

- Techniques, full: Starlight Burst, Wind Blade Spiral, Formation Breaker, Thunder of Judgment, Protective Rune
- Charms, full: Fiery Burst, Overload Protection, Fiery Rejuvenation, Cyclone Lament, Explosive Spirit

| Not full | State | What differs | Proof |
|---|---|---|---|
| Flowing Doom | partly | knockback not applied | text: chance to knock back; row has no knock op; engine moves monsters only from Charm ops |
| Shattering Ice (Charm) | partly | fires only from freezes other Techniques cause (Water to Ice causes none) | follows from Water to Ice |

### Magister (class rank 5): 11 of 12 full

- Techniques, full: Blast Spirit, Frost Thorn †, Crimson Whirl, Light Burst, Twin Gale
- Charms, full: Frostsoul Ward, Thunder Judgment, Thunderbolt Mark, Radiant Warp, Ember Flare, Vital Rhythm

| Not full | State | What differs | Proof |
|---|---|---|---|
| Storm Rhapsody | partly | knockback not applied | text: chance to knock back; row has no knock op; engine moves monsters only from Charm ops |

### Arcanarch (class rank 6): 12 of 12 full

- Techniques, full: Tideburst, Frigid Spike †, Blackflame Scorch, Flare Eruption, Riftwind Wheel, Judgment Thunder
- Charms, full: Surging Tide, Riptide, Pyre of Souls, Omnirune Sigil, Rupture Storm, Glare Fusion

### Thaumaturge (class rank 7): 11 of 12 full

- Techniques, full: Frost Shatter †, Ravaging Flame, Gale Plume, Backdraft Strike, Void Lightwave, Lightning Grid
- Charms, full: Frost Undertow, Phoenix Rise, Scorching Resonance, Void Gale, Sigil Resonance

| Not full | State | What differs | Proof |
|---|---|---|---|
| Gale Scar (Charm) | partly | the 5% Cripple chance is missing | text; row has only the extra hit |

### Entropist (class rank 8): 12 of 12 full

- Techniques, full: Rime Shackle, Frostfall Assault †, Ashfall Inferno, Emberfall Inferno, Wayward Gale, Lumen Pulse
- Charms, full: Fluidshift, Frostflow Pact, Cinder Dominion, Flameward, Banishing Wind, Eclipse Pursuit †


## Sage line

### Sage (class rank 2): 10 of 11 full

- Techniques, full: Radiant Restoration, Treantling Summon, Weakening Hex, Flame Wolf Summon, Shadow Impact, Dark Bullet
- Charms, full: Healing Mastery, Soul Impact, Shadow Erosion, Soul Spark

| Not full | State | What differs | Proof |
|---|---|---|---|
| Resurrection (Charm) | partly | acts only with the pretend teammate on | SW026 |

### Arcanist (class rank 3): 10 of 10 full

- Techniques, full: Abyssal Hand, Mana Blast, Waterling Summon, Shadow of Termination, Frenzy Totem
- Charms, full: Summons Frenzy, Night's Blessing, Overhealing, Linked Misfortune, Shadow Vengeance

### Dominator (class rank 4): 11 of 12 full

- Techniques, full: Spirit Aegis, Rock Rex Summon, Rejuvenating Rain, Decoy Clone, Dark Starburst
- Charms, full: Aberrancy, Soul Pact Resonance, Soulbond Restoration, Phantom Light, Mantra of Blessings, Falling Dark Star

| Not full | State | What differs | Proof |
|---|---|---|---|
| Chaos Rune | partly | Frenzy not applied | status 24217 listed, no effect in the engine; entry text: enemies hit each other |

### Prophet (class rank 5): 12 of 12 full

- Techniques, full: Thalasson Summon, Soul Reap, Hexed Blast, Desperate Shadow, Radiant Rhythm, Void Chant
- Charms, full: Summoning Pact, Soulweave, Shadowy Current, Ring of Omen, Rejuvenating Elixir, Cursed Armor

### Hierarch (class rank 6): 11 of 12 full

- Techniques, full: Phantom Summon, Flamewyrm Summon, Darkveil Formation, Void Assault, Judgment Word
- Charms, full: Eidolon Whisper, Pact Hex, Hallowed Aegis, Hex Edict, Nightshade Soulplate, Veritas Pact

| Not full | State | What differs | Proof |
|---|---|---|---|
| Healing Radiance | partly | the dispel it gives allies / you is not applied | text against row (no dispel op); matters only when a monster has put something on you |

### Demiurge (class rank 7): 11 of 12 full

- Techniques, full: Flora Summon, Wraithguard Summon, Eclipse Burst, Ravenous Curse, Shadow Wraith
- Charms, full: Deathrattle, Soulbinder, Soul Corrosion, Cursed Link, Elixir Mastery, Guardian Totem

| Not full | State | What differs | Proof |
|---|---|---|---|
| Merciful Wish | partly | the dispel it gives allies / you is not applied | text against row (no dispel op); matters only when a monster has put something on you |

### Omnifex (class rank 8): 12 of 12 full

- Techniques, full: Triune Salvo, Tideguard Summon, Starlight Descent, Shadow Undertow, Dual Rejuvenation, Doom Spiral
- Charms, full: Nightglow Pulse, Hexecho, Benevolent Aegis, Brink Benediction, Phantomcraft, Spiritune

