# Home Carts Priority & Payback (`TbHangUpInfo` 3–9)

Full level-by-level CSV: `data\cart_priority.csv` (Levels 2–433).

## Key Mechanics
- **Upgrade materials (all 3,024 rows):** ONLY **Wood (`42001`)**, **Stone (`42000`)**, and **Rolla (`1`)**.
- **Scaling (`TbFurnitureLevelRuleInfo`, `Id=1`):** `LevelNum` starts at `1.0` (Lv 1) and increases by `+0.1` per level up to Lv 400+ (`53.38` at Lv 433), with `36h` max storage.
- **Hourly outputs (`TbHangUpRewardInfo`):** Wood `50`, Stone `50`, Rolla `1,000`, Raw Ore `100`, Chrono Sand `80`, Enlightenment `125`, Basic Treats `10` (all × `LevelNum`).

## Self-Payback for Resource-Generating Carts (Wood, Stone, Rolla)
| Target Lv | Wood/Stone Cost | Rolla Cost | +Wood/Stone per day | Self-Payback (Wood/Stone) | +Rolla per day | Self-Payback (Rolla) |
|---|---|---|---|---|---|---|
| 2 | 25 W / 60 S | 245 | +120.0 | **0.21d** | +2,400 | **0.1d** |
| 10 | 120 W / 285 S | 1,220 | +120.0 | **1.0d** | +2,400 | **0.51d** |
| 20 | 350 W / 795 S | 3,215 | +120.0 | **2.92d** | +2,400 | **1.34d** |
| 30 | 455 W / 1,100 S | 4,705 | +120.0 | **3.79d** | +2,400 | **1.96d** |
| 50 | 965 W / 2,250 S | 9,505 | +120.0 | **8.04d** | +2,400 | **3.96d** |
| 75 | 2,365 W / 5,590 S | 21,130 | +120.0 | **19.71d** | +2,400 | **8.8d** |
| 100 | 4,120 W / 9,615 S | 33,005 | +120.0 | **34.33d** | +2,400 | **13.75d** |
| 150 | 5,000 W / 12,000 S | 64,095 | +120.0 | **41.67d** | +2,400 | **26.71d** |
| 200 | 5,000 W / 12,000 S | 132,035 | +120.0 | **41.67d** | +2,400 | **55.01d** |

## Output Carts Cost per +1 Daily Output (Ore, Chrono Sand, Enlightenment, Basic Treats)
| Target Lv | Wood + Stone (each) | Rolla | +Ore/day | +Sand/day | +Enlight/day | +Treats/day |
|---|---|---|---|---|---|---|
| 2 | 30 | 210 | +240.0 | +192.0 | +300.0 | +24.0 |
| 10 | 140 | 1,060 | +240.0 | +192.0 | +300.0 | +24.0 |
| 20 | 405 | 2,785 | +240.0 | +192.0 | +300.0 | +24.0 |
| 30 | 530 | 4,075 | +240.0 | +192.0 | +300.0 | +24.0 |
| 50 | 1,125 | 8,235 | +240.0 | +192.0 | +300.0 | +24.0 |
| 75 | 2,760 | 18,310 | +240.0 | +192.0 | +300.0 | +24.0 |
| 100 | 4,805 | 28,605 | +240.0 | +192.0 | +300.0 | +24.0 |
| 150 | 12,400 | 55,550 | +240.0 | +192.0 | +300.0 | +24.0 |
| 200 | 22,105 | 114,430 | +240.0 | +192.0 | +300.0 | +24.0 |
