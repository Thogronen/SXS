# Fights at every region entrance, day-1 free-to-play Mage

Built 2026-12-16 with `python scripts\entrance_sim.py` (40 seeded fights per entry, about a minute). It reuses `battle_sim.py`'s damage and turn model. **Uncalibrated at these levels: no result here has been checked in game.** Treat it as "where to expect trouble", not as a verdict.

## Short answer
- Every entrance is won up to the **tutorial boss (10:4, level 9)**, which the model says needs level 10. A tutorial boss that cannot be beaten is implausible, so the model is probably harsh there.
- From level 10, entrances are won until **Verdantglade IV (11:8), a single elite** (Sylvanwolf Rider, stage 1081) at level 12. Winnable at 15 (14 with two lucky pulls), or at x1.3 ATK, DEF and HP.
- Three-monster camps lose earlier: 11:1 and 11:2 at level 9 (both flip at 10), then 11:6 at 12 (flips at 14).
- At level 27 (end of day 1) the Verdantglade XII elite entrance needs about level 31, or x1.4.
- Cinder Ridge: the first two entrances are won at 40; the third only with the residual below.

## Rule
Offsets are read off the loss table; "region level" is the table level of the region.
1. **Push** every minion pair. Most are won several levels under the region (exceptions: the Spider regions, Cinder Ridge III).
2. **Single elites and bosses, Verdantglade:** wait for XP until about the region level, give or take 2 (Guardian Vale's boss: +5).
3. **Camps of three or four:** region level -2 to +3 early on; from about region 28 several stay lost at 40. Leave them.
4. **Change what is equipped:** with Flame Jet and Healing Touch from pulls, equip both. Usually saves 1-2 levels; a few camps flip on the spot.
5. **Gear upgrades** only flip fights that are already close (column "Gear upgrade alone"; "no" for most). Do not spend ore to force one.
6. Try a fight once before waiting; the model is uncalibrated (the cost of a loss was not read from the tables).

Sensitivity (entrance fights won, of 58) is at the end: 32 as modelled, 36 with the residual, 36 with Orange gear, 37 at +25% stats, 48 at +50%.

## How the stats were calibrated
The account is built from the parts `rating.py` uses (class, rank, gear, upgrade, resonance, percent bonuses, companions, relics) as battle stats, then compared with your real level 45 account built the same way on your real gear (staff Orange +43; helmet Purple, armour Blue, greaves Purple +40).

| Part (level 45, your real gear) | ATK | DEF | HP | SPD |
|---|---|---|---|---|
| level, rank, class | 2052 | 1900 | 9502 | 1532 |
| gear | 2726 | 1676 | 10524 | 1411 |
| resonance | 67 | 67 | 337 | 54 |
| companions | 702 | 573 | 3813 | 530 |
| relics | 372 | 241 | 1000 | 156 |
| **built total** | 5919 | 4457 | 25176 | 3683 |

- **Closed by** (earlier version, ATK about 2,700): your real gear tier (Mech, curves 1003/1004 instead of the Verdantglade 1001), quality bonus on main and secondary stat (was missing), extra affix lines, resonance, companion affinity stats and relics.
- **Left over against `battle_sim.SHEET`:** ATK 11%, DEF 9%, HP 23%, SPD 0%. Candidates, none modelled: cooking, map exploration and visage (about 500 rating), pets (you have none), affix rolls above average, and changes since the gear was read.
- **The two records of your account disagree.** The level 44 screenshot (`rating_equip_relic.md` section 9) shows ATK 6.3K, DEF 4.29K, HP 25.6K, SPD 3.34K. The build is within 6%, 4%, 2% and 10% of that. `SHEET` has 7,200 more HP, which one level does not explain.
- **"Win+res" / "with residual"** multiplies each stat by real/built from the `SHEET` comparison, scaled linearly by level/45. **Assumed**: nothing says the missing part grows that way. At level 27 it is about +8% ATK and +18% HP.
- Affix lines use expected values (every listed type equally likely, assumed). Companion and relic numbers at 45 are your own panel and affinity, not predictions.
- **Four gear pieces, not five.** `TbEquipTypeInfo` lists no second-hand type for the base Mage, matching your screenshots. `TbEquipResonanceInfo` asks for 4 pieces up to upgrade 45 and 5 from 50, so a fifth slot matters later (after a class change).

## Assumptions (none verified unless said)
| Topic | Assumed |
|---|---|
| Walk | region number order. "Previous region" = highest lower-numbered adjacent region, Main preferred |
| Entrance fight | the minion, elite, boss or camp placement closest (straight line) to the previous region's cells. Arrival regions (x:0): the one farthest from the exit |
| Toughest fight | lowest win rate among those plus chest mobs, caves (6320) and the story rift in the region. Not included: stamina mobs (5011), locked holy beast and tree-amber fights, Demon Battlefield, Stone Castle, realm entries 6350-6370 |
| Win under 50% | counted as a loss. Results are mostly 0% or 100%: crit and block are the only randomness |
| Player level | tutorial 1, 3, 5, 7, 9; Verdantglade 0-5: 9, 6-11: 12, 12-19: 15, 20-26: 20 (`day1_plan.md` 1c, level on entering the block). IX-XII stepped 22, 24, 26, 27. Regions 42+: 30, 36, 37; Cinder Ridge 40 (day 3). Never below the region's level gate |
| Rank | Apprentice I at 10, II at 20, III at 30 (player rank curve only) |
| Mage class level | 1, then 3 at level 12, 5 at 15, 6 at 20, 8 at 27, 10 at 40 |
| Gear | four pieces. White level-3 starters; two Verdantglade chest pieces (curve 1001) at 12, four at 15, item level = your level (cap 40). **Quality = average of Blue and Purple** (bonus 17.5%, 2.25 extra lines at 0.85), no Orange until the daily gear dungeon is cleared at S (your rule; `rating.S_RANK_GEAR_DUNGEON` or `--s-rank`). Secondary stat = average of the possible rolls. Upgrade +3 at 9, +6 at 12, +8 at 15, +11 at 20, +16 at 27. Resonance included. Sets, gems, blessing: none |
| Companions | affinity stats from Killian, Hermes, Qin, Akane: level 2 at player level 10, 5 at 20, 8 at 27, 12 at 40. Which partners a day-1 account has met and how far it raises them is a guess |
| Skills | **Water Shot, Fireball, Ice Spike** and the Elemental Mystery Charm: the Mage's tutorial reward (`TbFixedRewardInfo` 13, table-verified; that a new Mage gets it then is read from its GuideReward tag). Unstable Aura, also given, has no damage row and is left out |
| "With pulls" | adds Flame Jet (Blue) and Healing Touch (Purple). Pulls are random, so this is luck, not a plan |
| Skill rank and slot | rank = lowest for the quality (Blue 1, Purple 3), +1 from 20, +2 from 27. Slot level 1, then 3 at 9, 6 at 12, 8 at 15, 11 at 20, 15 at 27, 20 at 40. Empty slots add nothing |
| Left out | relics, pets, goddess and other account bonuses on day 1. Partners do not fight: these stages allow no team (`SupportTeam` 0) |
| Fight | no movement or range: everyone can hit from turn 1. All ready skills cast each turn (confirmed by the user for the player; assumed for monsters). Skills start on cooldown |
| Monsters | region level and sub rank (stage rows carry level 1); active skills only; no passives or resilience; waves fought in order with HP and cooldowns kept |

## Results to distrust
- **Account strength** is still a build-up of assumptions for day 1 (companions, gear timing, gear level).
- **No movement.** A ranged Mage on the real grid probably takes fewer hits from melee monsters than here.
- The tutorial boss loss (above).
- Win rates jump from 0% to 100% over one level (rank, class level and gear steps land together). The exact level is not reliable.
- Level needed ">40" means not winnable before the day-4 cap lifts, in this model.

## How to calibrate (5 minutes in game)
Note ATK, DEF and HP on the stat screen at about level 10, 15 and 27, and whether the Sylvanwolf Rider at Verdantglade IV can be beaten and at what level. Model stats (ATK / DEF / HP): level 10: 440 / 375 / 2,375; 15: 865 / 766 / 4,116; 27: 1,696 / 1,635 / 8,011. With residual, level 27: 1,823 / 1,737 / 9,467.

## Per region
"(n)" after a stage id = monsters per wave. "You" = assumed player level. Losses table: the multiplier is on ATK, DEF and HP together at the current level; "Gear upgrade alone" = upgrade level that would win with nothing else changed (cap 40).

| Region | Tag | Reg lv | You | Entrance fight (monsters) | Win | Win+res | Toughest fight | Win | Win+res |
|---|---|---|---|---|---|---|---|---|---|
| 10:0 Originisle I | Main | 1 | 1 | minion 1002 (1) | 100% | 100% | minion 1001 (1) | 100% | 100% |
| 10:1 Originisle II | Main | 3 | 3 | minion 1033 (2) | 100% | 100% | minion 1003 (2) | 100% | 100% |
| 10:2 Originisle III | Main | 5 | 5 | elite 1088 (1) | 100% | 100% | elite 1088 (1) | 100% | 100% |
| 10:3 Originisle IV | Main | 7 | 7 | minion 1014 (2) | 100% | 100% | elite 1081 (1) | 100% | 100% |
| 10:4 Originisle V | Main | 10 | 9 | boss 1096 (1) | 0% | 0% | boss 1096 (1) | 0% | 0% |
| 11:0 Verdantglade I | Main | 10 | 9 | minion 1014 (2) | 100% | 100% | camp 1103 (2) | 100% | 100% |
| 11:1 Highland Woods | Branch | 12 | 9 | minion 1015 (2) | 100% | 100% | camp 1153 (3) | 0% | 0% |
| 11:2 Verdantglade II | Main | 12 | 9 | minion 1014 (2) | 100% | 100% | camp 1156 (3) | 0% | 0% |
| 11:3 Stone Ruins I | Branch | 12 | 9 | none | - | - | - | - | - |
| 11:4 Damp Woods | Branch | 16 | 9 | none | - | - | - | - | - |
| 11:5 Moonveil Woods | Branch | 12 | 9 | none | - | - | - | - | - |
| 11:6 Verdantglade III | Main | 14 | 12 | minion 1016 (2) | 100% | 100% | camp 1171 (3) | 0% | 0% |
| 11:7 Jungle Camp | Branch | 14 | 12 | minion 1016 (2) | 100% | 100% | camp 1173 (3) | 0% | 0% |
| 11:8 Verdantglade IV | Main | 16 | 12 | elite 1081 (1) | 0% | 0% | elite 1081 (1) | 0% | 0% |
| 11:9 Zephyr Vale | Branch | 17 | 12 | none | - | - | - | - | - |
| 11:10 Drasilgard | Main | 19 | 12 | none | - | - | - | - | - |
| 11:11 Troll Lair | Branch | 17 | 12 | minion 1027 (2) | 100% | 100% | camp 1178 (3) | 0% | 0% |
| 11:12 Verdantglade V | Main | 18 | 15 | camp 1151 (3) | 0% | 0% | camp 1151 (3) | 0% | 0% |
| 11:13 Monolith Ruins I | Branch | 18 | 15 | none | - | - | - | - | - |
| 11:14 Wildbloom Coast | Branch | 20 | 15 | elite 1088 (1) | 0% | 0% | elite 1085 (1) | 0% | 0% |
| 11:15 Verdantglade VI | Main | 20 | 15 | minion 1017 (2) | 100% | 100% | camp 1138 (2) | 100% | 100% |
| 11:16 Auroradrasil | Branch | 21 | 15 | none | - | - | - | - | - |
| 11:17 Grotto Peninsula | Branch | 21 | 15 | elite 1084 (1) | 0% | 0% | camp 1162 (3) | 0% | 0% |
| 11:18 Owl Camp | Branch | 23 | 15 | elite 1085 (1) | 0% | 0% | camp 1180 (3) | 0% | 0% |
| 11:19 Rabbit Vault | Branch | 26 | 15 | none | - | - | - | - | - |
| 11:20 Verdantglade VII | Main | 22 | 20 | minion 1016 (2) | 100% | 100% | camp 1179 (3) | 0% | 0% |
| 11:21 Monolith Ruins II | Branch | 22 | 20 | none | - | - | - | - | - |
| 11:22 Leafy Corridor | Branch | 22 | 20 | minion 1027 (2) | 100% | 100% | camp 1175 (3) | 0% | 0% |
| 11:23 Leafy Camp | Branch | 26 | 20 | elite 1085 (1) | 0% | 0% | camp 1179 (3) | 0% | 0% |
| 11:24 Gnoll Vale | Branch | 29 | 20 | camp 1157 (3) | 0% | 0% | camp 1157 (3) | 0% | 0% |
| 11:25 Verdantglade VIII | Main | 24 | 20 | elite 1081 (1) | 0% | 0% | camp 1055 (2) | 0% | 0% |
| 11:26 Bubble Lake | Branch | 26 | 20 | elite 1090 (1) | 0% | 0% | elite 1090 (1) | 0% | 0% |
| 11:27 Verdantglade IX | Main | 26 | 22 | minion 1026 (2) | 100% | 100% | elite 1088 (1) | 0% | 0% |
| 11:28 Lakeside Camp | Branch | 26 | 22 | minion 1014 (2) | 100% | 100% | camp 1163 (3) | 0% | 0% |
| 11:29 Verdantglade X | Main | 28 | 24 | elite 1090 (1) | 0% | 0% | camp 1054 (2) | 0% | 0% |
| 11:30 Stone Ruins II | Branch | 28 | 24 | none | - | - | - | - | - |
| 11:31 Guardian Vale | Branch | 30 | 24 | boss 1095 (1) | 0% | 0% | boss 1095 (1) | 0% | 0% |
| 11:32 Verdantglade XI | Main | 30 | 26 | minion 1027 (2) | 100% | 100% | camp 1174 (3) | 0% | 0% |
| 11:33 Gorge Camp | Branch | 29 | 26 | minion 1027 (2) | 100% | 100% | camp 1185 (3) | 0% | 0% |
| 11:34 Damp Coast | Branch | 30 | 26 | none | - | - | - | - | - |
| 11:35 Amber Gorge | Branch | 31 | 26 | elite 1085 (1) | 0% | 0% | camp 1178 (3) | 0% | 0% |
| 11:36 Gorge Depths | Branch | 36 | 26 | none | - | - | - | - | - |
| 11:37 Gnoll Basecamp | Branch | 31 | 26 | minion 1014 (2) | 100% | 100% | camp 1070 (4) | 0% | 0% |
| 11:38 Verdantglade XII | Main | 30 | 27 | elite 1090 (1) | 0% | 0% | elite 1090 (1) | 0% | 0% |
| 11:39 Monolith Ruins III | Branch | 30 | 27 | none | - | - | - | - | - |
| 11:40 Hurricane Heights | Branch | 30 | 27 | minion 1011 (2) | 100% | 100% | minion 1022 (2) | 100% | 100% |
| 11:41 Windless Cliff | Branch | 33 | 27 | minion 1022 (2) | 100% | 100% | camp 1144 (2) | 100% | 100% |
| 11:42 Verdantglade XIII | Main | 32 | 30 | elite 1088 (1) | 0% | 0% | camp 1058 (2) | 0% | 0% |
| 11:43 Dark Woods | Branch | 32 | 30 | none | - | - | - | - | - |
| 11:44 Verdantglade XIV | Main | 34 | 30 | elite 1088 (1) | 0% | 0% | story rift 1097 (4) | 0% | 0% |
| 11:45 Owl Vault | Branch | 40 | 30 | none | - | - | - | - | - |
| 11:46 Blooming Jungle | Branch | 35 | 30 | minion 1016 (2) | 100% | 100% | camp 1172 (3) | 0% | 0% |
| 11:47 Jungle Vault | Branch | 36 | 30 | none | - | - | - | - | - |
| 11:48 Dream Sea | Branch | 37 | 30 | camp 1192 (3) | 0% | 0% | camp 1192 (3) | 0% | 0% |
| 11:49 Zephyr Cluster | Branch | 39 | 30 | minion 1011 (2) | 100% | 100% | camp 1194 (4) | 0% | 0% |
| 11:50 Verdantglade XV | Main | 36 | 36 | elite 1089 (1) | 0% | 100% | camp 1174 (3) | 0% | 0% |
| 11:51 Jungle Crossing | Branch | 41 | 36 | elite 1089 (1) | 0% | 0% | camp 1175 (3) | 0% | 0% |
| 11:52 Verdantglade XVI | Main | 38 | 36 | minion 1016 (2) | 100% | 100% | camp 1179 (3) | 0% | 0% |
| 11:53 Cape Lair | Branch | 40 | 36 | minion 1016 (2) | 100% | 100% | camp 1180 (3) | 0% | 0% |
| 11:54 Verdantglade XVII | Main | 40 | 36 | elite 1087 (1) | 0% | 0% | camp 1187 (3) | 0% | 0% |
| 11:55 Damp Cliff | Branch | 40 | 36 | minion 1013 (2) | 100% | 100% | camp 1170 (4) | 0% | 0% |
| 11:56 Voyage Obelisk | Main | 40 | 37 | none | - | - | - | - | - |
| 11:57 Stone Ruins III | Branch | 39 | 37 | none | - | - | - | - | - |
| 11:58 Lost Prairie | Branch | 40 | 37 | minion 1028 (2) | 100% | 100% | chest mob 20034 (1) | 100% | 100% |
| 11:59 Ruin Cluster | Branch | 42 | 37 | minion 1013 (2) | 100% | 100% | camp 1170 (4) | 0% | 0% |
| 11:60 Seaside Forest | Branch | 41 | 37 | elite 1087 (1) | 0% | 0% | camp 1187 (3) | 0% | 0% |
| 11:61 Monolith Ruins IV | Branch | 42 | 37 | none | - | - | - | - | - |
| 11:62 Seaside Spider Nest | Branch | 42 | 37 | minion 1025 (2) | 0% | 65% | camp 1189 (3) | 0% | 0% |
| 11:63 Spider Queen Forest | Branch | 44 | 37 | minion 1025 (2) | 0% | 0% | camp 1188 (3) | 0% | 0% |
| 11:64 Spider Queen Lair | Branch | 42 | 37 | minion 1025 (2) | 0% | 65% | camp 1076 (4) | 0% | 0% |
| 11:65 Light Woods | Branch | 42 | 37 | none | - | - | - | - | - |
| 11:66 Monolith Ruins V | Branch | 40 | 37 | none | - | - | - | - | - |
| 11:67 Vine Peninsula | Branch | 40 | 37 | minion 1030 (2) | 100% | 100% | camp 1051 (2) | 100% | 100% |
| 11:68 Stagnant Jungle | Branch | 40 | 37 | none | - | - | - | - | - |
| 11:69 Sunken Forest | Branch | 40 | 37 | minion 1014 (2) | 100% | 100% | camp 1163 (3) | 0% | 0% |
| 11:75 Vine Cluster | Branch | 40 | 40 | minion 1026 (2) | 100% | 100% | camp 1183 (3) | 0% | 0% |
| 12:0 Cinder Ridge I | Main | 40 | 40 | minion 1204 (2) | 100% | 100% | camp 1318 (2) | 100% | 100% |
| 12:3 Cinder Ridge II | Main | 42 | 40 | minion 1203 (2) | 100% | 100% | camp 1421 (3) | 0% | 0% |
| 12:5 Cinder Ridge III | Main | 44 | 40 | minion 1205 (2) | 0% | 100% | camp 1412 (3) | 0% | 0% |
| 12:9 Cinder Ridge IV | Main | 46 | 42 | elite 1288 (1) | 0% | 0% | elite 1288 (1) | 0% | 0% |

### Losses (win under 50%)

| Region | Fight | You | ATK+DEF+HP needed | Win now with residual | Win now with 2 pulled skills | Gear upgrade alone | Player level, starter kit | Player level, with pulls | Player level, with residual |
|---|---|---|---|---|---|---|---|---|---|
| 10:4 Originisle V | entrance 1096 | 9 | x1.33 | 0% | 0% | no | 10 | 10 | 10 |
| 11:1 Highland Woods | toughest 1153 | 9 | x2.02 | 0% | 0% | no | 10 | 10 | 10 |
| 11:2 Verdantglade II | toughest 1156 | 9 | x1.86 | 0% | 5% | no | 10 | 10 | 10 |
| 11:6 Verdantglade III | toughest 1171 | 12 | x1.23 | 0% | 72% | +28 | 14 | 12 | 14 |
| 11:7 Jungle Camp | toughest 1173 | 12 | x1.23 | 0% | 72% | +28 | 14 | 12 | 14 |
| 11:8 Verdantglade IV | entrance 1081 | 12 | x1.29 | 0% | 0% | no | 15 | 14 | 14 |
| 11:11 Troll Lair | toughest 1178 | 12 | x1.69 | 0% | 0% | no | 15 | 15 | 15 |
| 11:12 Verdantglade V | entrance 1151 | 15 | x1.18 | 0% | 78% | +23 | 17 | 15 | 17 |
| 11:14 Wildbloom Coast | entrance 1088 | 15 | x1.29 | 0% | 0% | +32 | 18 | 17 | 17 |
| 11:14 Wildbloom Coast | toughest 1085 | 15 | x1.42 | 0% | 0% | +33 | 19 | 17 | 19 |
| 11:17 Grotto Peninsula | entrance 1084 | 15 | x1.47 | 0% | 0% | +38 | 19 | 18 | 19 |
| 11:17 Grotto Peninsula | toughest 1162 | 15 | x1.64 | 0% | 0% | no | 20 | 19 | 20 |
| 11:18 Owl Camp | entrance 1085 | 15 | x1.96 | 0% | 0% | no | 22 | 21 | 22 |
| 11:18 Owl Camp | toughest 1180 | 15 | x2.14 | 0% | 0% | no | 24 | 22 | 23 |
| 11:20 Verdantglade VII | toughest 1179 | 20 | x1.38 | 0% | 0% | no | 23 | 21 | 22 |
| 11:22 Leafy Corridor | toughest 1175 | 20 | x1.16 | 0% | 95% | +25 | 22 | 20 | 21 |
| 11:23 Leafy Camp | entrance 1085 | 20 | x1.71 | 0% | 0% | no | 27 | 25 | 26 |
| 11:23 Leafy Camp | toughest 1179 | 20 | x1.86 | 0% | 0% | no | 27 | 25 | 27 |
| 11:24 Gnoll Vale | entrance 1157 | 20 | x2.05 | 0% | 0% | no | 30 | 27 | 28 |
| 11:25 Verdantglade VIII | entrance 1081 | 20 | x1.38 | 0% | 0% | no | 24 | 23 | 23 |
| 11:25 Verdantglade VIII | toughest 1055 | 20 | x1.91 | 0% | 0% | no | 27 | 25 | 26 |
| 11:26 Bubble Lake | entrance 1090 | 20 | x1.48 | 0% | 0% | no | 25 | 24 | 24 |
| 11:27 Verdantglade IX | toughest 1088 | 22 | x1.36 | 0% | 0% | no | 26 | 24 | 25 |
| 11:28 Lakeside Camp | toughest 1163 | 22 | x1.57 | 0% | 0% | no | 27 | 25 | 26 |
| 11:29 Verdantglade X | entrance 1090 | 24 | x1.34 | 0% | 0% | no | 27 | 26 | 27 |
| 11:29 Verdantglade X | toughest 1054 | 24 | x1.97 | 0% | 0% | no | 31 | 30 | 30 |
| 11:31 Guardian Vale | entrance 1095 | 24 | x2.27 | 0% | 0% | no | 35 | 32 | 33 |
| 11:32 Verdantglade XI | toughest 1174 | 26 | x1.71 | 0% | 0% | no | 32 | 30 | 30 |
| 11:33 Gorge Camp | toughest 1185 | 26 | x1.43 | 0% | 0% | no | 30 | 28 | 29 |
| 11:35 Amber Gorge | entrance 1085 | 26 | x1.81 | 0% | 0% | no | 33 | 32 | 32 |
| 11:35 Amber Gorge | toughest 1178 | 26 | x2.07 | 0% | 0% | no | 34 | 32 | 33 |
| 11:37 Gnoll Basecamp | toughest 1070 | 26 | x3.06 | 0% | 0% | no | >40 | 39 | 40 |
| 11:38 Verdantglade XII | entrance 1090 | 27 | x1.38 | 0% | 0% | no | 31 | 30 | 30 |
| 11:42 Verdantglade XIII | entrance 1088 | 30 | x1.26 | 0% | 0% | no | 34 | 32 | 33 |
| 11:42 Verdantglade XIII | toughest 1058 | 30 | x1.84 | 0% | 0% | no | >40 | 37 | 38 |
| 11:44 Verdantglade XIV | entrance 1088 | 30 | x1.57 | 0% | 0% | no | 36 | 34 | 35 |
| 11:44 Verdantglade XIV | toughest 1097 | 30 | x1.62 | 0% | 0% | no | 40 | 35 | 37 |
| 11:46 Blooming Jungle | toughest 1172 | 30 | x1.71 | 0% | 0% | no | 39 | 35 | 37 |
| 11:48 Dream Sea | entrance 1192 | 30 | x1.98 | 0% | 0% | no | >40 | 39 | 40 |
| 11:49 Zephyr Cluster | toughest 1194 | 30 | x3.41 | 0% | 0% | no | >40 | >40 | >40 |
| 11:50 Verdantglade XV | entrance 1089 | 36 | x1.12 | 100% | 100% | +37 | 38 | 36 | 36 |
| 11:50 Verdantglade XV | toughest 1174 | 36 | x1.23 | 0% | 42% | no | 40 | 37 | 38 |
| 11:51 Jungle Crossing | entrance 1089 | 36 | x1.93 | 0% | 0% | no | >40 | >40 | >40 |
| 11:51 Jungle Crossing | toughest 1175 | 36 | x2.15 | 0% | 0% | no | >40 | >40 | >40 |
| 11:52 Verdantglade XVI | toughest 1179 | 36 | x1.89 | 0% | 0% | no | >40 | >40 | >40 |
| 11:53 Cape Lair | toughest 1180 | 36 | x2.11 | 0% | 0% | no | >40 | >40 | >40 |
| 11:54 Verdantglade XVII | entrance 1087 | 36 | x1.45 | 0% | 0% | no | >40 | 39 | 40 |
| 11:54 Verdantglade XVII | toughest 1187 | 36 | x1.67 | 0% | 0% | no | >40 | >40 | >40 |
| 11:55 Damp Cliff | toughest 1170 | 36 | x2.22 | 0% | 0% | no | >40 | >40 | >40 |
| 11:59 Ruin Cluster | toughest 1170 | 37 | x2.91 | 0% | 0% | no | >40 | >40 | >40 |
| 11:60 Seaside Forest | entrance 1087 | 37 | x1.66 | 0% | 0% | no | >40 | >40 | >40 |
| 11:60 Seaside Forest | toughest 1187 | 37 | x1.90 | 0% | 0% | no | >40 | >40 | >40 |
| 11:62 Seaside Spider Nest | entrance 1025 | 37 | x1.11 | 65% | 100% | +35 | 39 | 37 | 37 |
| 11:62 Seaside Spider Nest | toughest 1189 | 37 | x2.20 | 0% | 0% | no | >40 | >40 | >40 |
| 11:63 Spider Queen Forest | entrance 1025 | 37 | x1.40 | 0% | 0% | no | >40 | 39 | >40 |
| 11:63 Spider Queen Forest | toughest 1188 | 37 | x2.85 | 0% | 0% | no | >40 | >40 | >40 |
| 11:64 Spider Queen Lair | entrance 1025 | 37 | x1.11 | 65% | 100% | +35 | 39 | 37 | 37 |
| 11:64 Spider Queen Lair | toughest 1076 | 37 | x3.55 | 0% | 0% | no | >40 | >40 | >40 |
| 11:69 Sunken Forest | toughest 1163 | 37 | x1.74 | 0% | 0% | no | >40 | >40 | >40 |
| 11:75 Vine Cluster | toughest 1183 | 40 | x1.47 | 0% | 0% | no | >40 | >40 | >40 |
| 12:3 Cinder Ridge II | toughest 1421 | 40 | x2.02 | 0% | 0% | no | >40 | >40 | >40 |
| 12:5 Cinder Ridge III | entrance 1205 | 40 | x1.09 | 100% | 100% | +37 | >40 | 40 | 40 |
| 12:5 Cinder Ridge III | toughest 1412 | 40 | x2.61 | 0% | 0% | no | >40 | >40 | >40 |
| 12:9 Cinder Ridge IV | entrance 1288 | 42 | x2.52 | 0% | 0% | no | >40 | >40 | >40 |

### Sensitivity

| Assumption changed | Entrance fights won (of 58) |
|---|---|
| none | 32 |
| level 45 residual, scaled to level | 36 |
| Orange gear (S-rank switch) | 36 |
| monsters cast only one skill a turn | 33 |
| ATK, DEF, HP +25% | 37 |
| ATK, DEF, HP +50% | 48 |
| skill ranks +3 above each skill's lowest | 32 |
