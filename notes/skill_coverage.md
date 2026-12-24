# What the rules fight engine does with every Technique and Charm

Written by `sim_port\rules\coverage.py` from the extracted rules; run it again after `extract_rules.py`. Class ranks 1 to 8 (Mage and Warrior skills are listed under the lines that carry them). Rank 9 is newer than the released game and is left out.

**The engine has not been checked against the real game.** "Works" means: everything the in-game text says is computed, with numbers from the game's tables. It does not mean the result was compared with a real fight. The Knight, Duelist and Sage lines were read skill by skill against their text. The Sorcerer line has no one-by-one test fights yet, so a "works" there is less certain. What is still marked partly or does nothing needs allies, enemies that debuff or push you, or a figure the tables do not have.

Assumed for every skill: flat damage, shield and stat points are read on the level curve of the first skill group (later groups have steeper curves, so late skills are probably too weak); one character against monsters that hit only that character; the order in which several effects of one hit fire.

| Line | Skills | Works | Partly | Does nothing | Missing |
|---|---|---|---|---|---|
| Knight | 107 | 105 (was 49) | 2 (was 7) | 0 (was 10) | 0 (was 41) |
| Duelist | 107 | 107 (was 51) | 0 (was 6) | 0 (was 4) | 0 (was 46) |
| Sage | 107 | 106 (was 49) | 1 (was 15) | 0 (was 3) | 0 (was 40) |
| Sorcerer | 107 | 107 (was 64) | 0 (was 3) | 0 (was 8) | 0 (was 32) |

"Was" is the state before 24 December 2026 by the same rules, except that known gaps in a playing skill were not listed then (they counted as works).

## Knight line (107 skills)

| Class rank | Skill | Kind | State | Why |
|---|---|---|---|---|
| 1 | Edge Strike | Technique | works |  |
| 1 | Heavy Impact | Technique | works |  |
| 1 | Lion Combo | Technique | works |  |
| 1 | Wind Blade Slash | Technique | works |  |
| 1 | Quadrant Slash | Technique | works |  |
| 1 | Whirlwind Slash | Technique | works |  |
| 1 | Leap Attack | Technique | works |  |
| 1 | Gravity Pull | Technique | works |  |
| 1 | Luminous Shield | Technique | works |  |
| 1 | Diving Gale | Technique | works |  |
| 1 | Boiling Bloodlust | Technique | works |  |
| 1 | Mountain Collapse | Technique | works |  |
| 1 | Phantom Assault | Technique | works |  |
| 1 | Insightful Eye | Charm | works |  |
| 1 | Crystal Armor | Charm | works |  |
| 1 | Life Blessing | Charm | works |  |
| 1 | Block Awareness | Charm | works |  |
| 1 | Feline Dance | Charm | works |  |
| 1 | Warrior's Essence | Charm | works |  |
| 1 | Strength Rules | Charm | works |  |
| 1 | Counter Blade | Charm | works |  |
| 1 | Pure Protection | Charm | works |  |
| 1 | Blade of Lament | Charm | works |  |
| 1 | Relentless Frenzy | Charm | works |  |
| 1 | Blade Tempest | Charm | works |  |
| 1 | Iron Fortress | Charm | works |  |
| 2 | Stunning Strike | Technique | works |  |
| 2 | Frostbite Blossom | Technique | works |  |
| 2 | Guardian Ring | Technique | works |  |
| 2 | Ricocheting Shield | Technique | works |  |
| 2 | Heart of Challenge | Technique | works |  |
| 2 | Valor Surge | Technique | works |  |
| 2 | Eye for an Eye | Charm | works |  |
| 2 | Pursuit of Victory | Charm | works |  |
| 2 | Defensive Assault | Charm | works |  |
| 2 | Rebound | Charm | works |  |
| 2 | Ripple Impact | Charm | works |  |
| 3 | Lunarwater Threads | Technique | works |  |
| 3 | Desperate Protection | Technique | works |  |
| 3 | Star Shattering Slash | Technique | works |  |
| 3 | Forceful Charge | Technique | works |  |
| 3 | Holy Purification | Technique | works |  |
| 3 | Stone Skin | Charm | works |  |
| 3 | Reflective Armor | Charm | works |  |
| 3 | Source of Vitality | Charm | works |  |
| 3 | Potential Rebirth | Charm | works |  |
| 3 | Block Mastery | Charm | works |  |
| 4 | Seismic Tide | Technique | works |  |
| 4 | Swirling Blade | Technique | works |  |
| 4 | Light Sword Array | Technique | works |  |
| 4 | Hamper Strike | Technique | works |  |
| 4 | Phantom Blade | Technique | works |  |
| 4 | Raging Maelstrom | Technique | works |  |
| 4 | Soul Protection | Charm | works |  |
| 4 | Oath of Vigil | Charm | partly | acts only with the pretend teammate switched on; alone it does nothing, as in the game |
| 4 | Iron Will | Charm | works |  |
| 4 | Holy Aegis | Charm | works |  |
| 4 | Frigid Glint | Charm | works |  |
| 4 | Frigid Aura | Charm | works |  |
| 5 | Last Stand | Technique | works |  |
| 5 | First Light | Technique | works |  |
| 5 | Dawnburst | Technique | works |  |
| 5 | Sacred Shine | Technique | works |  |
| 5 | Sanctified Soul | Technique | works |  |
| 5 | Iron Slashes | Technique | works |  |
| 5 | Holy Bulwark | Charm | works |  |
| 5 | Healing Shift | Charm | works |  |
| 5 | Punishment Sigil | Charm | works |  |
| 5 | Holy Restoration | Charm | works |  |
| 5 | Holy Recuperation | Charm | works |  |
| 5 | Sacred Rhythm | Charm | works |  |
| 6 | Aether Rush | Technique | works |  |
| 6 | Prism Aegis | Technique | works |  |
| 6 | Radiant Spiritblade | Technique | works |  |
| 6 | Phantom Current | Technique | works |  |
| 6 | Tidal Whirl | Technique | works |  |
| 6 | Radiant Twinshield | Technique | works |  |
| 6 | Retributive Might | Charm | works |  |
| 6 | Skyglow | Charm | works |  |
| 6 | Sacred Blessing | Charm | works |  |
| 6 | Ice Shackles | Charm | works |  |
| 6 | Tide Sigil | Charm | works |  |
| 6 | Fortified Shell | Charm | works |  |
| 7 | Counter Stance | Technique | works |  |
| 7 | Warforged Edge | Technique | works |  |
| 7 | Flurry Strike | Technique | works |  |
| 7 | Radiant Roar | Technique | works |  |
| 7 | Charged Slash | Technique | works |  |
| 7 | Frost Protection | Technique | works |  |
| 7 | Iron Solidarity | Charm | works |  |
| 7 | Divine Bulwark | Charm | works |  |
| 7 | Bulwark Will | Charm | works |  |
| 7 | Covenant Aegis | Charm | partly | acts only with the pretend teammate switched on; alone it does nothing, as in the game |
| 7 | Energy Flux | Charm | works |  |
| 7 | Frost Domain | Charm | works |  |
| 8 | Lumen Nova | Technique | works |  |
| 8 | Lucent Edge | Technique | works |  |
| 8 | Vapor Bloom | Technique | works |  |
| 8 | Frostcast | Technique | works |  |
| 8 | Starfall Sever | Technique | works |  |
| 8 | Fatal Verdict | Technique | works |  |
| 8 | Luminous Restoration | Charm | works |  |
| 8 | Last Bastion | Charm | works |  |
| 8 | Skyrider Rimefield | Charm | works |  |
| 8 | Stoneward Prayer | Charm | works |  |
| 8 | Adamant Reprisal | Charm | works |  |
| 8 | Skyknight's Might | Charm | works |  |

## Duelist line (107 skills)

| Class rank | Skill | Kind | State | Why |
|---|---|---|---|---|
| 1 | Edge Strike | Technique | works |  |
| 1 | Heavy Impact | Technique | works |  |
| 1 | Lion Combo | Technique | works |  |
| 1 | Wind Blade Slash | Technique | works |  |
| 1 | Quadrant Slash | Technique | works |  |
| 1 | Whirlwind Slash | Technique | works |  |
| 1 | Leap Attack | Technique | works |  |
| 1 | Gravity Pull | Technique | works |  |
| 1 | Luminous Shield | Technique | works |  |
| 1 | Diving Gale | Technique | works |  |
| 1 | Boiling Bloodlust | Technique | works |  |
| 1 | Mountain Collapse | Technique | works |  |
| 1 | Phantom Assault | Technique | works |  |
| 1 | Insightful Eye | Charm | works |  |
| 1 | Crystal Armor | Charm | works |  |
| 1 | Life Blessing | Charm | works |  |
| 1 | Block Awareness | Charm | works |  |
| 1 | Feline Dance | Charm | works |  |
| 1 | Warrior's Essence | Charm | works |  |
| 1 | Strength Rules | Charm | works |  |
| 1 | Counter Blade | Charm | works |  |
| 1 | Pure Protection | Charm | works |  |
| 1 | Blade of Lament | Charm | works |  |
| 1 | Relentless Frenzy | Charm | works |  |
| 1 | Blade Tempest | Charm | works |  |
| 1 | Iron Fortress | Charm | works |  |
| 2 | Flash Dash | Technique | works |  |
| 2 | Fire Slash | Technique | works |  |
| 2 | Shattering Sigil | Technique | works |  |
| 2 | Sunset Sword | Technique | works |  |
| 2 | Darkness Descends | Technique | works |  |
| 2 | Flame Aura | Technique | works |  |
| 2 | Indomitable Will | Charm | works |  |
| 2 | Blazing Clash | Charm | works |  |
| 2 | Frame of Battles | Charm | works |  |
| 2 | Crit Mastery | Charm | works |  |
| 2 | Potential Vitality | Charm | works |  |
| 3 | Asura's Grasp | Technique | works |  |
| 3 | Eclipse Slash | Technique | works |  |
| 3 | Doom Blade | Technique | works |  |
| 3 | Hunter's Judgment | Technique | works |  |
| 3 | Gale Dance | Technique | works |  |
| 3 | Blade Siphon | Charm | works |  |
| 3 | Soul Splash | Charm | works |  |
| 3 | Desperate Valor | Charm | works |  |
| 3 | Blade of Judgment | Charm | works |  |
| 3 | Soulfire Protection | Charm | works |  |
| 4 | Hellfire Requiem | Technique | works |  |
| 4 | Blade Storm | Technique | works |  |
| 4 | Soul Piercer | Technique | works |  |
| 4 | Flickering Blade | Technique | works |  |
| 4 | Flash Fire | Technique | works |  |
| 4 | Dreadful Shadow | Technique | works |  |
| 4 | Blazing Momentum | Charm | works |  |
| 4 | Piercing Assault | Charm | works |  |
| 4 | Soul Breaker | Charm | works |  |
| 4 | Sharp Feathers | Charm | works |  |
| 4 | Spirit in Fire | Charm | works |  |
| 4 | Tactical Adaptation | Charm | works |  |
| 5 | Air Break | Technique | works |  |
| 5 | Night Curse | Technique | works |  |
| 5 | Shattering Dance | Technique | works |  |
| 5 | Solaris Storm | Technique | works |  |
| 5 | Glacial Song | Technique | works |  |
| 5 | Shadow End | Technique | works |  |
| 5 | Windless Lord | Charm | works |  |
| 5 | Tempest Edge | Charm | works |  |
| 5 | Dominant Gaze | Charm | works |  |
| 5 | Shadowstep | Charm | works |  |
| 5 | Flaming Heel | Charm | works |  |
| 5 | Scarlet Zeal | Charm | works |  |
| 6 | Raining Blades | Technique | works |  |
| 6 | Shadowflash Dance | Technique | works |  |
| 6 | Doomcord | Technique | works |  |
| 6 | Hellfire Fist | Technique | works |  |
| 6 | Sinseal | Technique | works |  |
| 6 | Inferno Sever | Technique | works |  |
| 6 | Grim Pursuit | Charm | works |  |
| 6 | Razor Momentum | Charm | works |  |
| 6 | Zephyr Battle Zeal | Charm | works |  |
| 6 | Ruinblight | Charm | works |  |
| 6 | Hellblood Frenzy | Charm | works |  |
| 6 | Blight Armor | Charm | works |  |
| 7 | Tempest Call | Technique | works |  |
| 7 | Whirling Blades | Technique | works |  |
| 7 | Void Slash | Technique | works |  |
| 7 | Shadow Devour | Technique | works |  |
| 7 | Ignition Strike | Technique | works |  |
| 7 | Starfire Annihilation | Technique | works |  |
| 7 | Temporal Swiftness | Charm | works |  |
| 7 | Starfire Edge | Charm | works |  |
| 7 | Ironclad | Charm | works |  |
| 7 | Shadow Stealth | Charm | works |  |
| 7 | Shadow Shatter | Charm | works |  |
| 7 | Bloodlust Zeal | Charm | works |  |
| 8 | Phantom Blitz | Technique | works |  |
| 8 | Skyfall Gale | Technique | works |  |
| 8 | Crimson Harvest | Technique | works |  |
| 8 | Wraith Strike | Technique | works |  |
| 8 | Cinder Rend | Technique | works |  |
| 8 | Flamesoul Covenant | Technique | works |  |
| 8 | Bladegale Conflux | Charm | works |  |
| 8 | Zephyr Cascade | Charm | works |  |
| 8 | Nethercrown | Charm | works |  |
| 8 | Abyssal Shadowmark | Charm | works |  |
| 8 | Soulrend Detonation | Charm | works |  |
| 8 | Shadowward | Charm | works |  |

## Sage line (107 skills)

| Class rank | Skill | Kind | State | Why |
|---|---|---|---|---|
| 1 | Water Shot | Technique | works |  |
| 1 | Tempest Sphere | Technique | works |  |
| 1 | Water Assault | Technique | works |  |
| 1 | Iron Thorn | Technique | works |  |
| 1 | Cyclone | Technique | works |  |
| 1 | Stonechief Summon | Technique | works |  |
| 1 | Healing Touch | Technique | works |  |
| 1 | Fireball | Technique | works |  |
| 1 | Blazing Fire Ring | Technique | works |  |
| 1 | Ice Spike | Technique | works |  |
| 1 | Wind's Delight | Technique | works |  |
| 1 | Void Blessing | Technique | works |  |
| 1 | Flame Jet | Technique | works |  |
| 1 | Unstable Aura | Charm | works |  |
| 1 | Gale Shield | Charm | works |  |
| 1 | Heart of Flame | Charm | works |  |
| 1 | Dew's Blessing | Charm | works |  |
| 1 | Wind's Whisper | Charm | works |  |
| 1 | Tough Soul | Charm | works |  |
| 1 | Mana Surge | Charm | works |  |
| 1 | Elemental Mystery | Charm | works |  |
| 1 | Insight | Charm | works |  |
| 1 | Water to Ice | Charm | works |  |
| 1 | Flaming Path | Charm | works |  |
| 1 | Curse Resonance | Charm | works |  |
| 1 | Elemental Body | Charm | works |  |
| 2 | Radiant Restoration | Technique | works |  |
| 2 | Treantling Summon | Technique | works |  |
| 2 | Weakening Hex | Technique | works |  |
| 2 | Flame Wolf Summon | Technique | works |  |
| 2 | Shadow Impact | Technique | works |  |
| 2 | Dark Bullet | Technique | works |  |
| 2 | Healing Mastery | Charm | works |  |
| 2 | Soul Impact | Charm | works |  |
| 2 | Resurrection | Charm | partly | acts only with the pretend teammate switched on; alone it does nothing, as in the game |
| 2 | Shadow Erosion | Charm | works |  |
| 2 | Soul Spark | Charm | works |  |
| 3 | Abyssal Hand | Technique | works |  |
| 3 | Mana Blast | Technique | works |  |
| 3 | Waterling Summon | Technique | works |  |
| 3 | Shadow of Termination | Technique | works |  |
| 3 | Frenzy Totem | Technique | works |  |
| 3 | Summons Frenzy | Charm | works |  |
| 3 | Night's Blessing | Charm | works |  |
| 3 | Overhealing | Charm | works |  |
| 3 | Linked Misfortune | Charm | works |  |
| 3 | Shadow Vengeance | Charm | works |  |
| 4 | Chaos Rune | Technique | works |  |
| 4 | Spirit Aegis | Technique | works |  |
| 4 | Rock Rex Summon | Technique | works |  |
| 4 | Rejuvenating Rain | Technique | works |  |
| 4 | Decoy Clone | Technique | works |  |
| 4 | Dark Starburst | Technique | works |  |
| 4 | Aberrancy | Charm | works |  |
| 4 | Soul Pact Resonance | Charm | works |  |
| 4 | Soulbond Restoration | Charm | works |  |
| 4 | Phantom Light | Charm | works |  |
| 4 | Mantra of Blessings | Charm | works |  |
| 4 | Falling Dark Star | Charm | works |  |
| 5 | Thalasson Summon | Technique | works |  |
| 5 | Soul Reap | Technique | works |  |
| 5 | Hexed Blast | Technique | works |  |
| 5 | Desperate Shadow | Technique | works |  |
| 5 | Radiant Rhythm | Technique | works |  |
| 5 | Void Chant | Technique | works |  |
| 5 | Summoning Pact | Charm | works |  |
| 5 | Soulweave | Charm | works |  |
| 5 | Shadowy Current | Charm | works |  |
| 5 | Ring of Omen | Charm | works |  |
| 5 | Rejuvenating Elixir | Charm | works |  |
| 5 | Cursed Armor | Charm | works |  |
| 6 | Phantom Summon | Technique | works |  |
| 6 | Flamewyrm Summon | Technique | works |  |
| 6 | Healing Radiance | Technique | works |  |
| 6 | Darkveil Formation | Technique | works |  |
| 6 | Void Assault | Technique | works |  |
| 6 | Judgment Word | Technique | works |  |
| 6 | Eidolon Whisper | Charm | works |  |
| 6 | Pact Hex | Charm | works |  |
| 6 | Hallowed Aegis | Charm | works |  |
| 6 | Hex Edict | Charm | works |  |
| 6 | Nightshade Soulplate | Charm | works |  |
| 6 | Veritas Pact | Charm | works |  |
| 7 | Flora Summon | Technique | works |  |
| 7 | Wraithguard Summon | Technique | works |  |
| 7 | Eclipse Burst | Technique | works |  |
| 7 | Ravenous Curse | Technique | works |  |
| 7 | Shadow Wraith | Technique | works |  |
| 7 | Merciful Wish | Technique | works |  |
| 7 | Deathrattle | Charm | works |  |
| 7 | Soulbinder | Charm | works |  |
| 7 | Soul Corrosion | Charm | works |  |
| 7 | Cursed Link | Charm | works |  |
| 7 | Elixir Mastery | Charm | works |  |
| 7 | Guardian Totem | Charm | works |  |
| 8 | Triune Salvo | Technique | works |  |
| 8 | Tideguard Summon | Technique | works |  |
| 8 | Starlight Descent | Technique | works |  |
| 8 | Shadow Undertow | Technique | works |  |
| 8 | Dual Rejuvenation | Technique | works |  |
| 8 | Doom Spiral | Technique | works |  |
| 8 | Nightglow Pulse | Charm | works |  |
| 8 | Hexecho | Charm | works |  |
| 8 | Benevolent Aegis | Charm | works |  |
| 8 | Brink Benediction | Charm | works |  |
| 8 | Phantomcraft | Charm | works |  |
| 8 | Spiritune | Charm | works |  |

## Sorcerer line (107 skills)

| Class rank | Skill | Kind | State | Why |
|---|---|---|---|---|
| 1 | Water Shot | Technique | works |  |
| 1 | Tempest Sphere | Technique | works |  |
| 1 | Water Assault | Technique | works |  |
| 1 | Iron Thorn | Technique | works |  |
| 1 | Cyclone | Technique | works |  |
| 1 | Stonechief Summon | Technique | works |  |
| 1 | Healing Touch | Technique | works |  |
| 1 | Fireball | Technique | works |  |
| 1 | Blazing Fire Ring | Technique | works |  |
| 1 | Ice Spike | Technique | works |  |
| 1 | Wind's Delight | Technique | works |  |
| 1 | Void Blessing | Technique | works |  |
| 1 | Flame Jet | Technique | works |  |
| 1 | Unstable Aura | Charm | works |  |
| 1 | Gale Shield | Charm | works |  |
| 1 | Heart of Flame | Charm | works |  |
| 1 | Dew's Blessing | Charm | works |  |
| 1 | Wind's Whisper | Charm | works |  |
| 1 | Tough Soul | Charm | works |  |
| 1 | Mana Surge | Charm | works |  |
| 1 | Elemental Mystery | Charm | works |  |
| 1 | Insight | Charm | works |  |
| 1 | Water to Ice | Charm | works |  |
| 1 | Flaming Path | Charm | works |  |
| 1 | Curse Resonance | Charm | works |  |
| 1 | Elemental Body | Charm | works |  |
| 2 | Flickering Stars | Technique | works |  |
| 2 | Lightning Chain | Technique | works |  |
| 2 | Fiery Star Trail | Technique | works |  |
| 2 | Frosty Nova | Technique | works |  |
| 2 | Energy Burst | Technique | works |  |
| 2 | Light of Dawn | Technique | works |  |
| 2 | Lightning Mystery | Charm | works |  |
| 2 | Void Bubble | Charm | works |  |
| 2 | Wind's Shadow | Charm | works |  |
| 2 | Raging Wildfire | Charm | works |  |
| 2 | Elemental Harmony | Charm | works |  |
| 3 | Divine Wrath | Technique | works |  |
| 3 | Howling Hurricane | Technique | works |  |
| 3 | Aqua Vortex | Technique | works |  |
| 3 | Meteoric Flames | Technique | works |  |
| 3 | Fire Blast | Technique | works |  |
| 3 | Incarnation of Light | Charm | works |  |
| 3 | Repelling Wind | Charm | works |  |
| 3 | Radiant Sear | Charm | works |  |
| 3 | Rapid Cast | Charm | works |  |
| 3 | Frost Guard | Charm | works |  |
| 4 | Starlight Burst | Technique | works |  |
| 4 | Flowing Doom | Technique | works |  |
| 4 | Wind Blade Spiral | Technique | works |  |
| 4 | Formation Breaker | Technique | works |  |
| 4 | Thunder of Judgment | Technique | works |  |
| 4 | Protective Rune | Technique | works |  |
| 4 | Fiery Burst | Charm | works |  |
| 4 | Shattering Ice | Charm | works |  |
| 4 | Overload Protection | Charm | works |  |
| 4 | Fiery Rejuvenation | Charm | works |  |
| 4 | Cyclone Lament | Charm | works |  |
| 4 | Explosive Spirit | Charm | works |  |
| 5 | Blast Spirit | Technique | works |  |
| 5 | Frost Thorn | Technique | works |  |
| 5 | Crimson Whirl | Technique | works |  |
| 5 | Storm Rhapsody | Technique | works |  |
| 5 | Light Burst | Technique | works |  |
| 5 | Twin Gale | Technique | works |  |
| 5 | Frostsoul Ward | Charm | works |  |
| 5 | Thunder Judgment | Charm | works |  |
| 5 | Thunderbolt Mark | Charm | works |  |
| 5 | Radiant Warp | Charm | works |  |
| 5 | Ember Flare | Charm | works |  |
| 5 | Vital Rhythm | Charm | works |  |
| 6 | Tideburst | Technique | works |  |
| 6 | Frigid Spike | Technique | works |  |
| 6 | Blackflame Scorch | Technique | works |  |
| 6 | Flare Eruption | Technique | works |  |
| 6 | Riftwind Wheel | Technique | works |  |
| 6 | Judgment Thunder | Technique | works |  |
| 6 | Surging Tide | Charm | works |  |
| 6 | Riptide | Charm | works |  |
| 6 | Pyre of Souls | Charm | works |  |
| 6 | Omnirune Sigil | Charm | works |  |
| 6 | Rupture Storm | Charm | works |  |
| 6 | Glare Fusion | Charm | works |  |
| 7 | Frost Shatter | Technique | works |  |
| 7 | Ravaging Flame | Technique | works |  |
| 7 | Gale Plume | Technique | works |  |
| 7 | Backdraft Strike | Technique | works |  |
| 7 | Void Lightwave | Technique | works |  |
| 7 | Lightning Grid | Technique | works |  |
| 7 | Frost Undertow | Charm | works |  |
| 7 | Phoenix Rise | Charm | works |  |
| 7 | Scorching Resonance | Charm | works |  |
| 7 | Void Gale | Charm | works |  |
| 7 | Gale Scar | Charm | works |  |
| 7 | Sigil Resonance | Charm | works |  |
| 8 | Rime Shackle | Technique | works |  |
| 8 | Frostfall Assault | Technique | works |  |
| 8 | Ashfall Inferno | Technique | works |  |
| 8 | Emberfall Inferno | Technique | works |  |
| 8 | Wayward Gale | Technique | works |  |
| 8 | Lumen Pulse | Technique | works |  |
| 8 | Fluidshift | Charm | works |  |
| 8 | Frostflow Pact | Charm | works |  |
| 8 | Cinder Dominion | Charm | works |  |
| 8 | Flameward | Charm | works |  |
| 8 | Banishing Wind | Charm | works |  |
| 8 | Eclipse Pursuit | Charm | works |  |
