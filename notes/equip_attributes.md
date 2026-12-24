# Equipment Attributes, Bless Scaling & Gem Sockets

Full CSV: `data\equip_attributes.csv` (253 rows: 133 Equip + 120 Gem).

## Purify Costs (`TbEquipPurifyCostInfo`)
| Locked Affixes | Cost (item 41302) |
|---|---|
| 0 | Divinecraft Stone x100 |
| 1 | Divinecraft Stone x300 |
| 2 | Divinecraft Stone x1200 |
| 3 | Divinecraft Stone x3200 |

## Gem Inlay Sockets (`TbEquipInlaySiteInfo`, 25 slots)
| Slot | Socket # | Default Open | ConditionId | Unlock Cost |
|---|---|---|---|---|
| Boot | 0 | No | 722 | — |
| Boot | 1 | No | 723 | — |
| Boot | 2 | No | 724 | — |
| Boot | 3 | No | 725 | — |
| Boot | 4 | No | 770 | — |
| Clothes | 0 | No | 718 | — |
| Clothes | 1 | No | 719 | — |
| Clothes | 2 | No | 720 | — |
| Clothes | 3 | No | 721 | — |
| Clothes | 4 | No | 769 | — |
| Helmet | 0 | No | 714 | — |
| Helmet | 1 | No | 715 | — |
| Helmet | 2 | No | 716 | — |
| Helmet | 3 | No | 717 | — |
| Helmet | 4 | No | 768 | — |
| SecondWeapon | 0 | No | 710 | — |
| SecondWeapon | 1 | No | 711 | — |
| SecondWeapon | 2 | No | 712 | — |
| SecondWeapon | 3 | No | 713 | — |
| SecondWeapon | 4 | No | 767 | — |
| Weapon | 0 | No | 706 | — |
| Weapon | 1 | No | 707 | — |
| Weapon | 2 | No | 708 | — |
| Weapon | 3 | No | 709 | — |
| Weapon | 4 | No | 766 | — |

## Bless Scaling (`TbEquipAttributeBlessScaleInfo`)
| Scale Id | Rank | Level Range | Factor Range |
|---|---|---|---|
| 1001 | Blackiron | 0–1 | 1x – 1x |
| 1001 | Bronze | 0–1 | 1x – 1x |
| 1001 | Angel | 0–300 | 1x – 3x |
| 1001 | Godtouched1 | 0–300 | 1x – 3x |
| 1001 | Gold | 0–300 | 1x – 3x |
| 1001 | Legend | 0–300 | 1x – 3x |
| 1001 | Saint | 0–300 | 1x – 3x |
| 1001 | Silver | 0–243 | 1x – 3x |

## Equipment Stat & Passive Attributes (`TbEquipAttributeInfo`)
| Id | System | Type | Slots | Ranks | Weight | Effect |
|---|---|---|---|---|---|---|
| 20000 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | Crit Rate% +3.2%, Crit DMG% +4.8%, Crit Rate% +4.16%, Crit DMG% +6.24%, Crit Rate% +5.12%, Crit DMG% +7.68% (bless #1001) |
| 20001 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | Block% +3.2%, BlockValuePercent +4.8%, Block% +4.16%, BlockValuePercent +6.24%, Block% +5.12%, BlockValuePercent +7.68% (bless #1001) |
| 20002 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | Crit Rate% +3.2%, Block Pen% +3.2%, Crit Rate% +4.16%, Block Pen% +4.16%, Crit Rate% +5.12%, Block Pen% +5.12% (bless #1001) |
| 20003 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | Crit Resist% +3.2%, Block% +3.2%, Crit Resist% +4.16%, Block% +4.16%, Crit Resist% +5.12%, Block% +5.12% (bless #1001) |
| 20004 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DMG- +1.6%, CureAddPercent +6.4%, DMG- +2.08%, CureAddPercent +8.32%, DMG- +2.56%, CureAddPercent +10.24% (bless #1001) |
| 20005 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | PlayerDmgAddScale +3.2%, PlayerDmgReduceScale +3.2%, PlayerDmgAddScale +4.16%, PlayerDmgReduceScale +4.16%, PlayerDmgAddScale +5.12%, PlayerDmgReduceScale +5.12% (bless #1001) |
| 20006 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | MonsterDmgAddScale +3.2%, MonsterDmgReduceScale +3.2%, MonsterDmgAddScale +4.16%, MonsterDmgReduceScale +4.16%, MonsterDmgAddScale +5.12%, MonsterDmgReduceScale +5.12% (bless #1001) |
| 20007 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp +10%, DailyDungeonDropAwardProp +10%, DailyDungeonDropAwardProp +10% |
| 20008 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp +5%, DailyDungeonFinalyAwardProp +5%, DailyDungeonFinalyAwardProp +5% |
| 20009 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp1 +10%, DailyDungeonDropAwardProp1 +10%, DailyDungeonDropAwardProp1 +10% |
| 20010 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp1 +5%, DailyDungeonFinalyAwardProp1 +5%, DailyDungeonFinalyAwardProp1 +5% |
| 20011 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp2 +10%, DailyDungeonDropAwardProp2 +10%, DailyDungeonDropAwardProp2 +10% |
| 20012 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp2 +5%, DailyDungeonFinalyAwardProp2 +5%, DailyDungeonFinalyAwardProp2 +5% |
| 20013 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp3 +10%, DailyDungeonDropAwardProp3 +10%, DailyDungeonDropAwardProp3 +10% |
| 20014 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp3 +5%, DailyDungeonFinalyAwardProp3 +5%, DailyDungeonFinalyAwardProp3 +5% |
| 20015 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp4 +10%, DailyDungeonDropAwardProp4 +10%, DailyDungeonDropAwardProp4 +10% |
| 20016 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp4 +5%, DailyDungeonFinalyAwardProp4 +5%, DailyDungeonFinalyAwardProp4 +5% |
| 20017 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp5 +10%, DailyDungeonDropAwardProp5 +10%, DailyDungeonDropAwardProp5 +10% |
| 20018 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp5 +5%, DailyDungeonFinalyAwardProp5 +5%, DailyDungeonFinalyAwardProp5 +5% |
| 20019 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp1 +10%, DailyDungeonDropAwardProp1 +10%, DailyDungeonDropAwardProp1 +10% |
| 20020 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp1 +5%, DailyDungeonFinalyAwardProp1 +5%, DailyDungeonFinalyAwardProp1 +5% |
| 20021 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp2 +10%, DailyDungeonDropAwardProp2 +10%, DailyDungeonDropAwardProp2 +10% |
| 20022 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp2 +5%, DailyDungeonFinalyAwardProp2 +5%, DailyDungeonFinalyAwardProp2 +5% |
| 20023 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp3 +10%, DailyDungeonDropAwardProp3 +10%, DailyDungeonDropAwardProp3 +10% |
| 20024 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp3 +5%, DailyDungeonFinalyAwardProp3 +5%, DailyDungeonFinalyAwardProp3 +5% |
| 20025 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp4 +20%, DailyDungeonDropAwardProp4 +20%, DailyDungeonDropAwardProp4 +20% |
| 20026 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp4 +10%, DailyDungeonFinalyAwardProp4 +10%, DailyDungeonFinalyAwardProp4 +10% |
| 20027 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp5 +20%, DailyDungeonDropAwardProp5 +20%, DailyDungeonDropAwardProp5 +20% |
| 20028 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp5 +10%, DailyDungeonFinalyAwardProp5 +10%, DailyDungeonFinalyAwardProp5 +10% |
| 20029 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp6 +20%, DailyDungeonDropAwardProp6 +20%, DailyDungeonDropAwardProp6 +20% |
| 20030 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp6 +10%, DailyDungeonFinalyAwardProp6 +10%, DailyDungeonFinalyAwardProp6 +10% |
| 20031 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp7 +20%, DailyDungeonDropAwardProp7 +20%, DailyDungeonDropAwardProp7 +20% |
| 20032 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp7 +10%, DailyDungeonFinalyAwardProp7 +10%, DailyDungeonFinalyAwardProp7 +10% |
| 20033 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonDropAwardProp8 +20%, DailyDungeonDropAwardProp8 +20%, DailyDungeonDropAwardProp8 +20% |
| 20034 | Equip | MultipleProp | All | Blackiron–Godtouched1 | 100 | DailyDungeonFinalyAwardProp8 +10%, DailyDungeonFinalyAwardProp8 +10%, DailyDungeonFinalyAwardProp8 +10% |
| 40000 | Equip | PassiveSkill | ["Helmet","Clothes"] | Blackiron–Godtouched1 | 100 | Fire Ring (17000) [Purple:1x/Orange:1.3x/Gold:1.6x] — When taking Technique DMG, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40001 | Equip | PassiveSkill | [] | Blackiron–Godtouched1 | 0 | Gear Affixes (17001) [Gold:1x] — When taking Technique DMG, the wearer has a {PropValue1} chance to inflict Frozen on the attacker for 1 turn. |
| 40002 | Equip | PassiveSkill | ["Clothes"] | Blackiron–Godtouched1 | 100 | Electric Arc (17002) [Purple:1x/Orange:1.3x/Gold:1.6x] — When taking Technique Crit DMG, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40003 | Equip | PassiveSkill | ["Helmet"] | Blackiron–Godtouched1 | 100 | Auto Protection (17003) [Gold:1x] — When taking Technique DMG, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40004 | Equip | PassiveSkill | ["Clothes"] | Blackiron–Godtouched1 | 100 | Shock Blast (17004) [Purple:1x/Orange:1.3x/Gold:1.6x] — When blocking a Technique attack, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40005 | Equip | PassiveSkill | [] | Blackiron–Godtouched1 | 0 | Urgent Protection (17005) [Gold:1x] — Triggers {Skill} the first time the wearer takes lethal DMG. |
| 40006 | Equip | PassiveSkill | ["Boot"] | Blackiron–Godtouched1 | 100 | Magma (17006) [Gold:1x] — After moving, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40007 | Equip | PassiveSkill | ["Boot"] | Blackiron–Godtouched1 | 100 | Assault (17007) [Gold:1x] — When landing, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40008 | Equip | PassiveSkill | [] | Blackiron–Godtouched1 | 100 | Gear Affixes (17008) [Gold:1x] — When taking Technique DMG, the wearer has a {PropValue1} chance to teleport to any empty grid within 2 grids. |
| 40009 | Equip | PassiveSkill | ["Boot"] | Blackiron–Godtouched1 | 100 | Gear Affixes (17009) [Gold:1x] — When taking DMG, the wearer has a {PropValue1} chance to dodge this attack. Can trigger up to {PropValue2} times per battle. |
| 40010 | Equip | PassiveSkill | ["Sword","Wand"] | Blackiron–Godtouched1 | 100 | Dodge Chain (17010) [Purple:1x/Orange:1.3x/Gold:1.6x] — When dealing DMG with a single-target Technique, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40011 | Equip | PassiveSkill | ["Sword","Wand"] | Blackiron–Godtouched1 | 100 | Chi Explosion (17011) [Gold:1x] — When dealing DMG with a Technique, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40012 | Equip | PassiveSkill | ["Sword","Wand"] | Blackiron–Godtouched1 | 100 | Blazing Burst (17012) [Purple:1x/Orange:1.3x/Gold:1.6x] — When dealing Crit DMG with a Technique, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40013 | Equip | PassiveSkill | ["Sword","Wand"] | Blackiron–Godtouched1 | 100 | Surging Blast (17013) [Purple:1x/Orange:1.3x/Gold:1.6x] — When killing an enemy, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40014 | Equip | PassiveSkill | ["Wand","Ball","Book"] | Blackiron–Godtouched1 | 100 | Extra Protection (17014) [Purple:1x/Orange:1.3x/Gold:1.6x] — When healing an ally with a Technique, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40015 | Equip | PassiveSkill | [] | Blackiron–Godtouched1 | 100 | Gear Affixes (17015) [Gold:1x] — After casting a Technique, the wearer has a {PropValue1} chance to reset its CD and cast again. Can trigger up to {PropValue2} times per turn. |
| 40016 | Equip | PassiveSkill | [] | Blackiron–Godtouched1 | 0 | Gear Affixes (17016) [Gold:1x] — Reduces the CD of the first Technique with the longest CD in the current loadout by 1 turn. |
| 40017 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 100 | Meteor Strike (17017) [Purple:1x/Orange:1.3x/Gold:1.6x] — At the start of the wearer's turn, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40018 | Equip | PassiveSkill | ["Shield","Glove","Book","Ball"] | Blackiron–Godtouched1 | 100 | Thunder Strike (17018) [Purple:1x/Orange:1.3x/Gold:1.6x] — When an enemy within 3 grids of the wearer moves, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40019 | Equip | PassiveSkill | [] | Blackiron–Godtouched1 | 100 | Wind Shield (17019) [Purple:1.7x/Orange:2.6x/Gold:3.5x] — Triggers {Skill} before battle starts. |
| 40020 | Equip | PassiveSkill | [] | Blackiron–Godtouched1 | 100 | Summon: Gnoll Bruiser (17020) [Purple:1.7x/Orange:2.6x/Gold:3.5x] — Triggers {Skill} before battle starts. |
| 40021 | Equip | PassiveSkill | [] | Blackiron–Godtouched1 | 100 | Summon: Gnoll Flinger (17021) [Purple:1.7x/Orange:2.6x/Gold:3.5x] — Triggers {Skill} before battle starts. |
| 40022 | Equip | PassiveSkill | [] | Blackiron–Godtouched1 | 100 | Summon: Gnoll Bruiser (17020) [Purple:1.7x/Orange:2.6x/Gold:3.5x] — Triggers {Skill} before battle starts. |
| 40023 | Equip | PassiveSkill | [] | Blackiron–Godtouched1 | 100 | Summon: Gnoll Flinger (17021) [Purple:1.7x/Orange:2.6x/Gold:3.5x] — Triggers {Skill} before battle starts. |
| 40024 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Energy Absorption (17039) [Purple:1x/Orange:1.3x/Gold:1.6x] — When blocking a Technique attack, the wearer has a {PropValue1} chance to trigger {Skill}, up to {PropValue2} time(s) per turn. |
| 40025 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Voltjaw Beast Summon (17040) [Purple:1.7x/Orange:2.6x/Gold:3.5x] — Triggers {Skill} before battle starts. |
| 40026 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Obsession (17041) [Purple:1x/Orange:1.3x/Gold:1.6x] — Triggers {Skill} each time lethal DMG is taken. |
| 40027 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Unshakable (17042) [Gold:7.2x] — At the start of the wearer's turn, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40028 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 100 | Purify (17043) [Gold:1.6x] — At the start of the wearer's turn, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40029 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Divine Step (17044) [Gold:7.2x] — Triggers {Skill} before battle starts. |
| 40030 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Gear Affixes (17045) [Gold:7.2x] — When healing an ally with a Technique, the wearer has a {PropValue1} chance to advance the ally's action bar by 20%. |
| 40031 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 100 | Soul Devour (17046) [Purple:1x/Orange:1.3x/Gold:1.6x] — When killing an enemy, the wearer has a {PropValue2} chance to trigger {Skill}, up to {PropValue1} times per turn. |
| 40032 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Lifemanship (17047) [Purple:1x/Orange:1.3x/Gold:1.6x] — At the start of the wearer's turn, the wearer has a {PropValue1} chance to trigger {Skill}, up to {PropValue2} time(s) per battle. |
| 40033 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Soulbond Echo (17048) [Gold:7.2x] — When the wearer's summon dies or expires, the wearer has a {PropValue1} chance to trigger {Skill}, up to {PropValue2} time(s) per turn. |
| 40034 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 100 | Water Blast (17049) [Purple:1x/Orange:1.3x/Gold:1.6x] — At the start of the wearer's turn, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40035 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Scarecrow (17050) [Purple:1.7x/Orange:2.6x/Gold:3.5x] — Triggers {Skill} before battle starts. |
| 40036 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Frenzy Shark (17051) [Purple:1x/Orange:1.3x/Gold:1.6x] — When dealing DMG with a Technique, the wearer has a {PropValue1} chance to trigger {Skill}. Can trigger only twice every 2 turns. |
| 40037 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Divination (17052) [Purple:1x/Orange:1.3x/Gold:1.6x] — Triggers {Skill} before battle starts. |
| 40038 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Thorn Lash (17053) [Purple:1x/Orange:1.3x/Gold:1.6x] — At the end of enemy turns within a 1-grid square area of the wearer, there is a {PropValue1} chance to trigger {Skill}. |
| 40039 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 100 | Insight (17054) [Purple:1x/Orange:1.3x/Gold:1.6x] — When an enemy blocks Technique DMG dealt, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40040 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 100 | Fortitude (17055) [Purple:1x/Orange:1.3x/Gold:1.6x] — When taking Technique Crit DMG, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40041 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Resonance (17056) [Purple:1x/Orange:1.3x/Gold:1.6x] — Triggers {Skill} when the wearer has a summon on the battlefield. |
| 40042 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 100 | Wind Slash (17057) [Purple:1x/Orange:1.3x/Gold:1.6x] — When taking Technique DMG, the wearer has a {PropValue1} chance to trigger {Skill}, up to {PropValue2} times per turn. |
| 40043 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Backlash (17058) [Purple:1x/Orange:1.3x/Gold:1.6x] — Whenever inflicted with Ailments or Debuffs, the wear has a {PropValue1} chance to trigger {Skill}, up to {PropValue2} times per turn. |
| 40044 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Fervor (17059) [Purple:1x/Orange:1.3x/Gold:1.6x] — When killing an enemy, the wearer triggers {Skill}, up to 1 time per turn. |
| 40045 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Ghostfire Bloom (17060) [Purple:1x/Orange:1.3x/Gold:1.6x] — Triggers {Skill} the first time the wearer takes lethal DMG. |
| 40046 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Scorch (17061) [Purple:1x/Orange:1.3x/Gold:1.6x] — Before each battle turn starts, the wearer enters {Skill} form. |
| 40047 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Battle Zeal Surge (17062) [Purple:1x/Orange:1.3x/Gold:1.6x] — Triggers {Skill} the first time the wearer takes lethal DMG. |
| 40048 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Kinetic Strike (17063) [Purple:1x/Orange:1.3x/Gold:1.6x] — When landing, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40049 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Gear Affixes (17064) [Purple:1x/Orange:1.3x/Gold:1.6x] — Immune to the first {PropValue1} Ailments or Debuffs inflicted by enemies. |
| 40050 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 100 | Sylvanwolf Shielder Summon (17065) [Purple:1x/Orange:1.3x/Gold:1.6x] — Triggers {Skill} before battle starts. |
| 40051 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Phantom Blaze (17066) [Purple:1x/Orange:1.3x/Gold:1.6x] — When dealing Crit DMG with a Technique, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40052 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Umbral Blaze (17067) [Purple:1x/Orange:1.3x/Gold:1.6x] — When an enemy ends their turn within 2 grids of the wearer, there is a {PropValue1} chance to trigger {Skill}. |
| 40053 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Emergency Triage (17068) [Purple:1x/Orange:1.3x/Gold:1.6x] — For every 15% HP the wearer loses, triggers {Skill}. |
| 40054 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Thornstrike (17069) [Purple:1x/Orange:1.3x/Gold:1.6x] — When landing, triggers {Skill}. |
| 40055 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Patronus (17070) [Purple:1x/Orange:1.3x/Gold:1.6x] — When taking Technique DMG from an enemy within 2 grids of the wearer, there is a {PropValue1} chance to trigger {Skill}. |
| 40056 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Spoils of War (17071) [Purple:1x/Orange:1.3x/Gold:1.6x] — When the wearer's HP drops below 50% for the first time, triggers {Skill}. |
| 40057 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Energy Surge (17072) [Purple:1x/Orange:1.3x/Gold:1.6x] — When taking Technique DMG, triggers {Skill}. |
| 40058 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Purify (17073) [Purple:1x/Orange:1.3x/Gold:1.6x] — When blocking a Technique attack, the wearer has a {PropValue1} chance to trigger {Skill}, up to {PropValue2} time(s) per turn. |
| 40059 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Benediction (17074) [Purple:1x/Orange:1.3x/Gold:1.6x] — At the start of the wearer's turn, triggers {Skill}. |
| 40060 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Obsession (17075) [Purple:1x/Orange:1.3x/Gold:1.6x] — Triggers {Skill} each time lethal DMG is taken. |
| 40061 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 100 | Emergency Triage (17076) [Purple:1x/Orange:1.3x/Gold:1.6x] — For every 15% HP the wearer loses, triggers {Skill}. |
| 40062 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 100 | Frenzy Shark (17077) [Purple:1x/Orange:1.3x/Gold:1.6x] — When dealing DMG with a Technique, the wearer has a {PropValue1} chance to trigger {Skill}. Can trigger only twice every 2 turns. |
| 40063 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Duskveil (17078) [Purple:1x/Orange:1.3x/Gold:1.6x] — Triggers {Skill} before battle starts. |
| 40064 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Windstride (17079) [Purple:1x/Orange:1.3x/Gold:1.6x] — At the start of the wearer's turn, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40065 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Tidebreak (17080) [Purple:1x/Orange:1.3x/Gold:1.6x] |
| 40066 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Magmaheart (17081) [Purple:1x/Orange:1.3x/Gold:1.6x] — At the end of the wearer's turn, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40067 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Keen Edge (17082) [Purple:1x/Orange:1.3x/Gold:1.6x] — After casting a Single-Hit Technique, the wearer has a {PropValue1} chance to trigger {Skill}. |
| 40068 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Counterblade (17083) [Purple:1x/Orange:1.3x/Gold:1.6x] — When blocking a Technique attack, the wearer triggers {Skill}, up to {PropValue1} times every 2 turns. |
| 40069 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Mania (17084) [Purple:1x/Orange:1.3x/Gold:1.6x] — After casting a Technique, the wearer triggers {Skill}. |
| 40070 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Unstoppable (17085) [Purple:1x/Orange:1.3x/Gold:1.6x] — After killing an enemy, the wearer triggers {Skill}. |
| 40071 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Steel Scales (17086) [Purple:1x/Orange:1.3x/Gold:1.6x] — Triggers {Skill} before battle starts. |
| 40072 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Umbral Chain (17087) [Purple:1x/Orange:1.3x/Gold:1.6x] — When taking Crit DMG from a Technique, the wearer has a {PropValue1} chance to trigger {Skill}, up to {PropValue2} times per turn. |
| 40073 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Sylvanwolf Sentinel Summon (17088) [Purple:1x/Orange:1.3x/Gold:1.6x] — Triggers {Skill} before battle starts. |
| 40074 | Equip | PassiveSkill | All | Blackiron–Godtouched1 | 0 | Bloodburn (17089) [Purple:1x/Orange:1.3x/Gold:1.6x] |
| 10000 | Equip | SingleProp | All | Blackiron–Godtouched1 | 100 | Base ATK% +15%, Base ATK% +30%, Base ATK% +40% (bless #1001) |
| 10001 | Equip | SingleProp | All | Blackiron–Godtouched1 | 100 | Base DEF% +20%, Base DEF% +30%, Base DEF% +40% (bless #1001) |
| 10002 | Equip | SingleProp | All | Blackiron–Godtouched1 | 100 | Base HP% +20%, Base HP% +30%, Base HP% +40% (bless #1001) |
| 10003 | Equip | SingleProp | All | Blackiron–Godtouched1 | 100 | Base SPD% +20%, Base SPD% +30%, Base SPD% +40% (bless #1001) |
| 10004 | Equip | SingleProp | All | Blackiron–Godtouched1 | 100 | Crit Rate% +8%, Crit Rate% +12%, Crit Rate% +16% (bless #1001) |
| 10005 | Equip | SingleProp | All | Blackiron–Godtouched1 | 100 | Block% +8%, Block% +12%, Block% +16% (bless #1001) |
| 10006 | Equip | SingleProp | All | Blackiron–Godtouched1 | 100 | Crit Resist% +8%, Crit Resist% +12%, Crit Resist% +16% (bless #1001) |
| 10007 | Equip | SingleProp | All | Blackiron–Godtouched1 | 100 | Block Pen% +8%, Block Pen% +12%, Block Pen% +16% (bless #1001) |
| 30000 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | Gear Affixes (17022) [Purple:1x/Orange:1.2x/Gold:1.5x] — The wearer takes {PropValue1} less Technique DMG when shielded. |
| 30001 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | Gear Affixes (17023) [Purple:1x/Orange:1.2x/Gold:1.5x] — The wearer deals {PropValue1} more Technique DMG to shielded enemies. |
| 30002 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | Gear Affixes (17024) [Purple:1x/Orange:1.2x/Gold:1.5x] — The wearer deals {PropValue1} more DMG to enemy summons. |
| 30003 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | Gear Affixes (17025) [Purple:1x/Orange:1.2x/Gold:1.5x] — Summons take {PropValue1} less DMG. |
| 30004 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | Gear Affixes (17026) [Purple:1x/Orange:1.2x/Gold:1.5x] — Summons deal {PropValue1} more DMG. |
| 30005 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | Gear Affixes (17027) [Purple:1x/Orange:1.2x/Gold:1.5x] — Counterattack skills deal {PropValue1} more DMG. |
| 30006 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | Gear Affixes (17028) [Purple:1x/Orange:1.2x/Gold:1.5x] — The wearer deals {PropValue1} more Technique DMG to frozen and stunned enemies. |
| 30007 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | Gear Affixes (17029) [Purple:1x/Orange:1.2x/Gold:1.5x] — Technique DMG Dealt to Enemies with Debuffs +{PropValue1} |
| 30008 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | Gear Affixes (17030) [Purple:1x/Orange:1.2x/Gold:1.5x] — Increases collision DMG by {PropValue1}. |
| 30009 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | Gear Affixes (17031) [Purple:1x/Orange:1.2x/Gold:1.5x] — The wearer deals {PropValue1} more Technique DMG to airborne enemies. |
| 30010 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | DEF Conversion to ATK (17032) [Purple:1x/Orange:1.2x/Gold:1.5x] — Gains {PropValue1} of DEF as ATK. |
| 30011 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | SPD Conversion to ATK (17033) [Purple:1x/Orange:1.2x/Gold:1.5x] — Gains {PropValue1} of SPD as ATK. |
| 30012 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | HP Conversion to ATK (17034) [Purple:1x/Orange:1.2x/Gold:1.5x] — Gains {PropValue1} of HP as ATK. |
| 30013 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | Effect Hit Rate Conversion to ATK (17035) [Purple:1x/Orange:1.2x/Gold:1.5x] — Gains {PropValue1} of Effect Hit as ATK. |
| 30014 | Equip | SpecialProp | All | Blackiron–Godtouched1 | 100 | Effect RES Conversion to ATK (17036) [Purple:1x/Orange:1.2x/Gold:1.5x] — Gains {PropValue1} of Effect RES as DEF. |
| 60081 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +1%, DMG+ +0.1% |
| 60082 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +2%, DMG+ +0.2% |
| 60083 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +4.5%, DMG+ +0.3% |
| 60084 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +10%, DMG+ +0.4% |
| 60085 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +15.5%, DMG+ +0.5% |
| 60086 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +24%, DMG+ +0.6% |
| 60087 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +37%, DMG+ +0.7% |
| 60088 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +56.75%, DMG+ +0.8% |
| 60089 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +86.62%, DMG+ +0.9% |
| 60090 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +131.68%, DMG+ +1% |
| 60091 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +199.53%, DMG+ +1.1% |
| 60092 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +301.54%, DMG+ +1.2% |
| 60093 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +454.82%, DMG+ +1.3% |
| 60094 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +684.98%, DMG+ +1.4% |
| 60095 | Gem | MultipleProp | [] | None–None | 0 | Base ATK% +1030.47%, DMG+ +1.5% |
| 60101 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +1%, DMG- +0.1% |
| 60102 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +2%, DMG- +0.2% |
| 60103 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +4.5%, DMG- +0.3% |
| 60104 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +10%, DMG- +0.4% |
| 60105 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +15.5%, DMG- +0.5% |
| 60106 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +24%, DMG- +0.6% |
| 60107 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +37%, DMG- +0.7% |
| 60108 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +56.75%, DMG- +0.8% |
| 60109 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +86.62%, DMG- +0.9% |
| 60110 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +131.68%, DMG- +1% |
| 60111 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +199.53%, DMG- +1.1% |
| 60112 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +301.54%, DMG- +1.2% |
| 60113 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +454.82%, DMG- +1.3% |
| 60114 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +684.98%, DMG- +1.4% |
| 60115 | Gem | MultipleProp | [] | None–None | 0 | Base DEF% +1030.47%, DMG- +1.5% |
| 60121 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +1%, CureAddPercent +0.4% |
| 60122 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +2%, CureAddPercent +0.8% |
| 60123 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +4.5%, CureAddPercent +1.2% |
| 60124 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +10%, CureAddPercent +1.6% |
| 60125 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +15.5%, CureAddPercent +2% |
| 60126 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +24%, CureAddPercent +2.4% |
| 60127 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +37%, CureAddPercent +2.8% |
| 60128 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +56.75%, CureAddPercent +3.2% |
| 60129 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +86.62%, CureAddPercent +3.6% |
| 60130 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +131.68%, CureAddPercent +4% |
| 60131 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +199.53%, CureAddPercent +4.4% |
| 60132 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +301.54%, CureAddPercent +4.8% |
| 60133 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +454.82%, CureAddPercent +5.2% |
| 60134 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +684.98%, CureAddPercent +5.6% |
| 60135 | Gem | MultipleProp | [] | None–None | 0 | Base HP% +1030.47%, CureAddPercent +6% |
| 60141 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +1%, Crit Rate% +0.2% |
| 60142 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +2%, Crit Rate% +0.4% |
| 60143 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +4.5%, Crit Rate% +0.6% |
| 60144 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +10%, Crit Rate% +0.8% |
| 60145 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +15.5%, Crit Rate% +1% |
| 60146 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +24%, Crit Rate% +1.2% |
| 60147 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +37%, Crit Rate% +1.4% |
| 60148 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +56.75%, Crit Rate% +1.6% |
| 60149 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +86.62%, Crit Rate% +1.8% |
| 60150 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +131.68%, Crit Rate% +2% |
| 60151 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +199.53%, Crit Rate% +2.2% |
| 60152 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +301.54%, Crit Rate% +2.4% |
| 60153 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +454.82%, Crit Rate% +2.6% |
| 60154 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +684.98%, Crit Rate% +2.8% |
| 60155 | Gem | MultipleProp | [] | None–None | 0 | Base SPD% +1030.47%, Crit Rate% +3% |
| 60001 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +1.5% |
| 60002 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +3% |
| 60003 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +6% |
| 60004 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +12% |
| 60005 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +18% |
| 60006 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +27% |
| 60007 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +40.5% |
| 60008 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +60.75% |
| 60009 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +91.12% |
| 60010 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +136.68% |
| 60011 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +205.03% |
| 60012 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +307.54% |
| 60013 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +461.32% |
| 60014 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +691.98% |
| 60015 | Gem | SingleProp | [] | None–None | 0 | Base ATK% +1037.97% |
| 60021 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +1.5% |
| 60022 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +3% |
| 60023 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +6% |
| 60024 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +12% |
| 60025 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +18% |
| 60026 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +27% |
| 60027 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +40.5% |
| 60028 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +60.75% |
| 60029 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +91.12% |
| 60030 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +136.68% |
| 60031 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +205.03% |
| 60032 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +307.54% |
| 60033 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +461.32% |
| 60034 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +691.98% |
| 60035 | Gem | SingleProp | [] | None–None | 0 | Base DEF% +1037.97% |
| 60041 | Gem | SingleProp | [] | None–None | 0 | Base HP% +1.5% |
| 60042 | Gem | SingleProp | [] | None–None | 0 | Base HP% +3% |
| 60043 | Gem | SingleProp | [] | None–None | 0 | Base HP% +6% |
| 60044 | Gem | SingleProp | [] | None–None | 0 | Base HP% +12% |
| 60045 | Gem | SingleProp | [] | None–None | 0 | Base HP% +18% |
| 60046 | Gem | SingleProp | [] | None–None | 0 | Base HP% +27% |
| 60047 | Gem | SingleProp | [] | None–None | 0 | Base HP% +40.5% |
| 60048 | Gem | SingleProp | [] | None–None | 0 | Base HP% +60.75% |
| 60049 | Gem | SingleProp | [] | None–None | 0 | Base HP% +91.12% |
| 60050 | Gem | SingleProp | [] | None–None | 0 | Base HP% +136.68% |
| 60051 | Gem | SingleProp | [] | None–None | 0 | Base HP% +205.03% |
| 60052 | Gem | SingleProp | [] | None–None | 0 | Base HP% +307.54% |
| 60053 | Gem | SingleProp | [] | None–None | 0 | Base HP% +461.32% |
| 60054 | Gem | SingleProp | [] | None–None | 0 | Base HP% +691.98% |
| 60055 | Gem | SingleProp | [] | None–None | 0 | Base HP% +1037.97% |
| 60061 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +1.5% |
| 60062 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +3% |
| 60063 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +6% |
| 60064 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +12% |
| 60065 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +18% |
| 60066 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +27% |
| 60067 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +40.5% |
| 60068 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +60.75% |
| 60069 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +91.12% |
| 60070 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +136.68% |
| 60071 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +205.03% |
| 60072 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +307.54% |
| 60073 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +461.32% |
| 60074 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +691.98% |
| 60075 | Gem | SingleProp | [] | None–None | 0 | Base SPD% +1037.97% |
