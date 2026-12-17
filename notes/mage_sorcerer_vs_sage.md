# Mage -> Sorcerer vs Sage (class 2 choice), from client tables

Scripts: `python scripts\class_skills_dump.py C:\Github\SXS\data Fashi Shushi Xianzhe` (skill list with English text). Internal names: Fashi = Mage, **Shushi = Sorcerer**, **Xianzhe = Sage**.
Labels: **V** = table/code read, **C** = code reading, **I** = inference, **U** = server side / not in the client.

## What the choice actually changes
1. **Nothing is lost** (V): usable skills = own class + all prerequisite classes (`IsSkillAvailableForProfession` walks `PrePro`). Mage keeps its 26 skills, you add 11. Mage's class level keeps adding stats (`CalcTotalProfessionLevelProps` sums every unlocked class). Promotion creates the new class at level 1.
2. **The choice is reversible** (V, see goddess_prayer.md section 7): class change is free once per 168 h, else one Class Shifter (item 121), 8 h undo window; ranks move to the mapped skill of the same type and quality. Class change *feature* gating by player level 100 is the user's finding; the 168 h free change is the table value. So the cost of picking wrong is small; the main lock-in is where you spend class badges (Sorcerer 354, Sage 355, same cost curve: 10 at level 2, 35 at 18, 40 at 20, 45 at 30, 55 at 40 per level).
3. **Stats** (V values, I scale: 1000 = 10%, consistent with the Monthly Pass 500 = 5%): only the *current* class's feature bonus applies.
| | HP | ATK | DEF | SPD | Extra |
|---|---|---|---|---|---|
| Mage (now) | +5% | +14% | +5% | +6% | none |
| Sorcerer | +10% | +19% | +9% | +12% | Block avoid +10% |
| Sage | +12.5% | +12.5% | +12.5% | +12.5% | Crit avoid +5%, Cure +10% |
Sorcerer vs Sage: ATK +6.5 points for Sorcerer; Sage +2.5 HP, +3.5 DEF, +0.5 SPD, healing +10%. Total points equal (50 each).
4. **Class level curve** (V, `level_props.csv`, class props 3064 Sorcerer / 3065 Sage): flat stats identical (class level 20: MaxHp 1,490, ATK 298, DEF 298, SPD 237; 40: 3,220 / 644 / 644 / 512; Mage's curve at 20 is 660 / 132 / 132 / 104, so the new class is about 2.25x per level). Percent bonuses differ: at class level 50 Sorcerer BaseAttack 6%, Speed 6%, HP 4%, DEF 4%; Sage ATK 4%, SPD 4%, HP 6%, DEF 6%. Level 20: all 2%.
**Verdict on stats alone: a wash** (Sorcerer slightly more damage, Sage slightly more survivability). The skills decide it.

## Skills added (V, in-game English text), 11 each
Quality is fixed per skill (Blue < Purple < Orange). Mage already has 8 Orange skills (4 active, 4 passive) = exactly the 8 loadout slots, so what a new class must beat is Mage's Orange set: Water Assault, Blazing Fire Ring, Wind's Delight, Void Blessing / Gale Shield, Mana Surge, Water to Ice, Flaming Path.

### Sorcerer (damage, wide area; the game calls it AoE)
| Skill | Type, quality | Effect (V) |
|---|---|---|
| Fiery Star Trail | Active Orange | Fire **Doom DMG** twice to all enemies within 3 grids of the caster |
| Light of Dawn | Active Orange | Light Doom DMG twice to a 1x8 line in front |
| Lightning Chain | Active Purple | Light DMG to 1 enemy within 4, chains up to 8 more times, each enemy once |
| Energy Burst | Active Purple | Next damaging Technique gets accuracy and +50% DMG |
| Flickering Stars | Active Blue | Light DMG in 1 grid at a chosen grid within 6, dispels 1 buff |
| Frosty Nova | Active Blue | Water DMG 1-grid square at grid within 3, 30% base chance Frozen 1 turn |
| Void Bubble | Passive Orange | First time HP < 50%: shield on max HP for 2 turns plus Dodge 2 turns |
| Raging Wildfire | Passive Orange | 20% chance to Burn grids in range when casting a Fire Technique |
| Wind's Shadow | Passive Purple | Every 3rd Wind hit on an enemy: 30% extra Wind DMG, 50% to delay the target 20% |
| Elemental Harmony | Passive Purple | + Elemental Mastery per distinct damaging element equipped, up to 4 stacks |
| Lightning Mystery | Passive Blue | 30% chance of extra Light DMG on each Technique hit |
Doom DMG is the game's "true damage" tag (UI key `ui_TrueDamage`; text says Doom DMG also does +100% to shields and summons, I) (V text, C meaning). The two Orange actives are both Doom DMG, which is a real offensive plus over Mage's Orange actives.
Game-recommended builds (`TbSkillRecommendInfo`, V): Frozen Torrent, **Burning Flame** (Blazing Fire Ring, Fireball, Fiery Star Trail, Flame Jet + Heart of Flame, Flaming Path, Raging Wildfire, Void Bubble; core Raging Wildfire), Windstorm, Thunderstorm. Mage skills are reused in three of the four, so they keep their value.

### Sage (summon, heal, dark damage-over-time)
| Skill | Type, quality | Effect (V) |
|---|---|---|
| Treantling Summon | Active Orange | Summon 1 Treantling behind caster, acts at once, inherits a share of caster stats, stealth, up to 5 turns, zero initial CD |
| Shadow Impact | Active Orange | Dark DMG once in 2-grid radius at a grid within 3; if the target has Erosion, triggers Erosion twice at once |
| Flame Wolf Summon | Active Purple | 2 Flame Wolves in front, stealth, 2 turns |
| Dark Bullet | Active Purple | Dark DMG on 1 enemy within 4, 50% Erosion |
| Weakening Hex | Active Blue | Dark DMG in 2-grid radius, 50% Weakened 1 for 2 turns |
| Radiant Restoration | Active Blue | Heals all allies within 4 grids once |
| Resurrection | Passive Orange | Revives a dead ally once per battle with Revitalization 2 turns |
| Soul Impact | Passive Orange | When a summon dies or expires, Dark DMG in 2 grids around it |
| Shadow Erosion | Passive Purple | 40% base chance to inflict Erosion when Dark DMG is dealt (Erosion: Dark DMG each turn start for 3 turns) |
| Soul Spark | Passive Purple | More ATK for summons, 2 turns shorter duration |
| Healing Mastery | Passive Blue | Stronger healing |
Recommended builds (V): Summon Squad (Treantling, Stonechief, Void Blessing, Radiant Restoration + Soul Spark, Soul Impact), **Dark Sorcery** (Iron Thorn, Dark Bullet, Weakening Hex, Shadow Impact + Shadow Erosion, Insight, Gale Shield, Elemental Mystery), Radiant Restoration (healing / Resurrection). Mage's Void Blessing, Stonechief, Healing Touch and Gale Shield are used in all of these.

### Skill by skill: Orange slot comparison (the 4+4 slots)
Mage already fills 8 slots with Orange skills. A new class only helps if its Orange skills beat Mage's. Each class adds 2 Orange actives and 2 Orange passives:
| Slot role | Mage Orange (keep) | Sorcerer adds | Sage adds |
|---|---|---|---|
| Wide damage | Water Assault, Blazing Fire Ring | Fiery Star Trail, Light of Dawn (both **Doom DMG**, hit twice) | Shadow Impact (single hit, big with Erosion) |
| Single target / sustained | Wind's Delight | Lightning Chain (Purple) | Dark Bullet + Shadow Erosion (Purple, DoT) |
| Support | Void Blessing | none | Treantling Summon (Orange), Radiant Restoration, Resurrection |
| Survival | Gale Shield | Void Bubble (shield + dodge) | Resurrection |
| Passives | Mana Surge (crit), Water to Ice, Flaming Path | Raging Wildfire (burn), Void Bubble | Soul Impact, Resurrection |
(I, my reading of the text, not simulated: the client has no skill damage coefficients, see below.)

## What a skill rank adds
- **Rank structure** (V, `TbSkillRankInfo`, 34 ranks): quality Blue 1-2, Purple 3-5, Orange 6-9, Gold 10-15, Red 16-23, Rainbow 24-34. Shards cumulative per rank: 10, 20, 30, 45, 60, 90, 150, 210, 270, 330, ... Each shard paid back as 0.2 class badges. `RankAddition` is only the star count shown.
- **Strength curve the client uses for combat rating** (V, `TbLevelNumber` 102 via `GameSettings.SkillRankAttack`): rank 1 0.67, 2 0.73, 3 0.845, 4 0.89, 5 0.935, **6 1.15**, 7 1.24, 8 1.33, 9 1.42, **10 1.715**, 11 1.835 ... 15 2.315, **16 2.735**, 20 3.575, **24 4.82**, 34 7.82. Steps of +0.05 to +0.12 inside a quality tier and +0.21 to +0.3 when the quality changes (Blue to Purple +0.115 at rank 3, Purple to Orange +0.215 at 6, Orange to Gold +0.295 at 10). I read this as the designers' power curve, so a rank 9 Orange skill is 1.42 vs 0.935 for rank 5, **about +50% power for 210 shards**. (I: the actual damage formula is server-side)
- Skill class factor (V, `SkillProfessionRankFactors`): class-rank 1-5 skills factor 1, so Class II skills are not weighted above Class I skills in the rating.
- Slot level (BE) is separate from skill rank and applies to the slot (V, skills_upgrades.md); both caps are the player level. The per-skill damage numbers (percent per hit, per skill rank, per slot level) live in the skill entity files, which are **not decoded** (U). Passive skill stat values use `PassiveRankFactorId` (2050 for the first skills) into tables I have not traced.
- Summons (Sage): summon stats are a fraction of the caster's by skill rank (`TbSummonRankAdditiveFactor`, V table: rank group 1000 rank 1 = Attack 70% of caster, HP/DEF/Speed 100%; groups 1001+ shift the mix). Which group the Treantling and Flame Wolf use is in entity data (U).

## Recommendation (I, with the reasoning)
- If the goal is faster stage clearing and Doom DMG area damage while questing: **Sorcerer** (more ATK, two Orange Doom DMG actives, the stats curve is equal). It is the more direct upgrade over Mage's AoE kit.
- If the goal is Arena / team content or fewer deaths: **Sage** (heal, revive, summons).
- Because the class change is free every 168 h and ranks survive a change, **pick Sorcerer first for questing and revisit when the Orange Sage skills are pulled**. Spend nothing class-specific (badges) until you commit. Verified: skills are not lost; unknown: whether promoting twice (Sorcerer then Sage) is possible without the change item.
- Open: skill damage numbers per rank cannot be compared from the client. Ask the user which of the 22 new skills they already own (Mage prayers only give Mage skills until promotion).
