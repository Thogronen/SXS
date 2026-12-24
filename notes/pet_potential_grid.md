# Pet Potential & Ability Grid

CSVs: `data\pet_potential.csv`, `data\pet_ability_summary.csv`.

## Pet Potential (`TbPetPotentialInfo`, 127 rows)
| Quality | Max Lv | Total Shards | Max PropValue |
|---|---|---|---|
| Blue | 7 | 8500 | 70 |
| Purple | 40 | 25680 | 4000 |
| Orange | 40 | 25680 | 5600 |
| Gold | 40 | 25680 | 12000 |

## Pet Ability Grid Scale Factors (`TbPetAbilityPropScaleFactorInfo`)
- `PropScaleFactorId = 1`: `+0%` across all combat stats
- `PropScaleFactorId = 2`: `+10%` across all combat stats
- `PropScaleFactorId = 3`: `+20%` across all combat stats

## Pet Ability Grid Totals by Tree (`ClassId` 1–9, 10 pages each)
| Tree (`ClassId`) | Nodes | Total Magic Wool (1540) |
|---|---|---|
| 1 | 325 | 9122 |
| 2 | 325 | 9122 |
| 3 | 325 | 9122 |
| 4 | 325 | 9122 |
| 5 | 325 | 9122 |
| 6 | 325 | 9122 |
| 7 | 325 | 9122 |
| 8 | 325 | 9122 |
| 9 | 325 | 9122 |

## Ability Node Stat Tiers (Sample: `ClassId = 1`)
| PropId | Nodes | Max Lv | Total Wool | Stats at Max Lv (`level_props.csv`) |
|---|---|---|---|---|
| 6002 | 5 | 10 | 110 | MaxHp+260, Attack+104, Defence+52, Speed+40, SystemAttackPercent+500 |
| 6003 | 9 | 9 | 360 | MaxHp+300, Attack+90, Defence+60, Speed+48, SystemAttackPercent+200 |
| 6003 | 9 | 10 | 72 | MaxHp+300, Attack+120, Defence+60, Speed+48, SystemAttackPercent+500 |
| 6004 | 6 | 9 | 144 | MaxHp+360, Attack+108, Defence+72, Speed+56, SystemAttackPercent+200 |
| 6004 | 6 | 10 | 72 | MaxHp+360, Attack+144, Defence+72, Speed+56, SystemAttackPercent+500 |
| 6005 | 9 | 10 | 90 | MaxHp+420, Attack+168, Defence+84, Speed+66, SystemAttackPercent+500 |
| 6005 | 9 | 10 | 270 | MaxHp+420, Attack+168, Defence+84, Speed+66, SystemAttackPercent+500 |
| 6006 | 33 | 9 | 672 | MaxHp+480, Attack+144, Defence+96, Speed+76, SystemAttackPercent+200 |
| 6006 | 17 | 10 | 302 | MaxHp+480, Attack+192, Defence+96, Speed+76, SystemAttackPercent+500 |
| 6006 | 25 | 10 | 150 | MaxHp+480, Attack+192, Defence+96, Speed+76, SystemAttackPercent+500 |
| 6102 | 4 | 10 | 88 | MaxHp+520, Attack+52, Defence+52, Speed+40, SystemMaxHpPercent+500 |
| 6103 | 7 | 9 | 280 | MaxHp+450, Attack+60, Defence+60, Speed+48, SystemMaxHpPercent+200 |
| 6103 | 7 | 10 | 56 | MaxHp+600, Attack+60, Defence+60, Speed+48, SystemMaxHpPercent+500 |
| 6104 | 9 | 9 | 216 | MaxHp+540, Attack+72, Defence+72, Speed+56, SystemMaxHpPercent+200 |
| 6104 | 9 | 10 | 108 | MaxHp+720, Attack+72, Defence+72, Speed+56, SystemMaxHpPercent+500 |
| 6105 | 8 | 10 | 80 | MaxHp+840, Attack+84, Defence+84, Speed+66, SystemMaxHpPercent+500 |
| 6105 | 8 | 10 | 240 | MaxHp+840, Attack+84, Defence+84, Speed+66, SystemMaxHpPercent+500 |
| 6106 | 31 | 9 | 608 | MaxHp+720, Attack+96, Defence+96, Speed+76, SystemMaxHpPercent+200 |
| 6106 | 18 | 10 | 306 | MaxHp+960, Attack+96, Defence+96, Speed+76, SystemMaxHpPercent+500 |
| 6106 | 22 | 10 | 132 | MaxHp+960, Attack+96, Defence+96, Speed+76, SystemMaxHpPercent+500 |
| 6202 | 5 | 10 | 110 | MaxHp+260, Attack+52, Defence+104, Speed+40, SystemDefencePercent+500 |
| 6203 | 8 | 9 | 320 | MaxHp+300, Attack+60, Defence+90, Speed+48, SystemDefencePercent+200 |
| 6203 | 8 | 10 | 64 | MaxHp+300, Attack+60, Defence+120, Speed+48, SystemDefencePercent+500 |
| 6204 | 9 | 9 | 216 | MaxHp+360, Attack+72, Defence+108, Speed+56, SystemDefencePercent+200 |
| 6204 | 9 | 10 | 108 | MaxHp+360, Attack+72, Defence+144, Speed+56, SystemDefencePercent+500 |
| 6205 | 8 | 10 | 80 | MaxHp+420, Attack+84, Defence+168, Speed+66, SystemDefencePercent+500 |
| 6205 | 8 | 10 | 240 | MaxHp+420, Attack+84, Defence+168, Speed+66, SystemDefencePercent+500 |
| 6206 | 33 | 9 | 648 | MaxHp+480, Attack+96, Defence+144, Speed+76, SystemDefencePercent+200 |
| 6206 | 14 | 10 | 212 | MaxHp+480, Attack+96, Defence+192, Speed+76, SystemDefencePercent+500 |
| 6206 | 25 | 10 | 150 | MaxHp+480, Attack+96, Defence+192, Speed+76, SystemDefencePercent+500 |
| 6302 | 4 | 10 | 88 | MaxHp+260, Attack+52, Defence+52, Speed+80, SystemSpeedPercent+500 |
| 6303 | 8 | 9 | 320 | MaxHp+300, Attack+60, Defence+60, Speed+72, SystemSpeedPercent+200 |
| 6303 | 8 | 10 | 64 | MaxHp+300, Attack+60, Defence+60, Speed+96, SystemSpeedPercent+500 |
| 6304 | 8 | 9 | 192 | MaxHp+360, Attack+72, Defence+72, Speed+84, SystemSpeedPercent+200 |
| 6304 | 8 | 10 | 96 | MaxHp+360, Attack+72, Defence+72, Speed+112, SystemSpeedPercent+500 |
| 6305 | 7 | 10 | 70 | MaxHp+420, Attack+84, Defence+84, Speed+132, SystemSpeedPercent+500 |
| 6305 | 7 | 10 | 210 | MaxHp+420, Attack+84, Defence+84, Speed+132, SystemSpeedPercent+500 |
| 6306 | 31 | 9 | 632 | MaxHp+480, Attack+96, Defence+96, Speed+114, SystemSpeedPercent+200 |
| 6306 | 15 | 10 | 268 | MaxHp+480, Attack+96, Defence+96, Speed+152, SystemSpeedPercent+500 |
| 6306 | 24 | 10 | 144 | MaxHp+480, Attack+96, Defence+96, Speed+152, SystemSpeedPercent+500 |
| 6403 | 1 | 9 | 40 | MaxHp+300, Attack+60, Defence+60, Speed+48, CritRatePercent+60 |
| 6403 | 1 | 10 | 8 | MaxHp+300, Attack+60, Defence+60, Speed+48, CritRatePercent+200 |
| 6404 | 1 | 9 | 24 | MaxHp+360, Attack+72, Defence+72, Speed+56, CritRatePercent+60 |
| 6404 | 1 | 10 | 12 | MaxHp+360, Attack+72, Defence+72, Speed+56, CritRatePercent+200 |
| 6405 | 1 | 10 | 10 | MaxHp+420, Attack+84, Defence+84, Speed+66, CritRatePercent+200 |
| 6405 | 1 | 10 | 30 | MaxHp+420, Attack+84, Defence+84, Speed+66, CritRatePercent+200 |
| 6406 | 4 | 9 | 80 | MaxHp+480, Attack+96, Defence+96, Speed+76, CritRatePercent+60 |
| 6406 | 2 | 10 | 34 | MaxHp+480, Attack+96, Defence+96, Speed+76, CritRatePercent+200 |
| 6406 | 3 | 10 | 18 | MaxHp+480, Attack+96, Defence+96, Speed+76, CritRatePercent+200 |
| 6603 | 1 | 9 | 40 | MaxHp+300, Attack+60, Defence+60, Speed+48, BlockAvoidPercent+60 |
| 6603 | 1 | 10 | 8 | MaxHp+300, Attack+60, Defence+60, Speed+48, BlockAvoidPercent+200 |
| 6604 | 1 | 9 | 24 | MaxHp+360, Attack+72, Defence+72, Speed+56, BlockAvoidPercent+60 |
| 6604 | 1 | 10 | 12 | MaxHp+360, Attack+72, Defence+72, Speed+56, BlockAvoidPercent+200 |
| 6605 | 1 | 10 | 10 | MaxHp+420, Attack+84, Defence+84, Speed+66, BlockAvoidPercent+200 |
| 6605 | 1 | 10 | 30 | MaxHp+420, Attack+84, Defence+84, Speed+66, BlockAvoidPercent+200 |
| 6606 | 4 | 9 | 80 | MaxHp+480, Attack+96, Defence+96, Speed+76, BlockAvoidPercent+60 |
| 6606 | 2 | 10 | 34 | MaxHp+480, Attack+96, Defence+96, Speed+76, BlockAvoidPercent+200 |
| 6606 | 3 | 10 | 18 | MaxHp+480, Attack+96, Defence+96, Speed+76, BlockAvoidPercent+200 |
| 6902 | 1 | 10 | 22 | MaxHp+260, Attack+52, Defence+52, Speed+40, DmgAddPercent+100 |
