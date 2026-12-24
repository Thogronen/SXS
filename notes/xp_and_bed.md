# EXP per Object/Kill and Bed Rate

Read-only analysis of `data\sxs.db` (`TbLevelExp`, `TbHangUpRewardInfo`, `TbFurnitureLevelRuleInfo`, `TbPlayerSubRankInfo`, `TbRewardRuleInfo`) and `scripts\xp_model.py` (2026-12-21). Every claim is tagged **[T]** (table-verified), **[C]** (code-verified), **[M]** (user-measured), or **[S/A]** (server-side / assumed).

---

## 1. Player Level Thresholds & Rank Caps (`TbLevelExp` `Id=1`, `TbPlayerSubRankInfo`)

- EXP (`item 50`) is one cumulative counter: Lv 1 = `0`, Lv 50 = `307,894`, Lv 100 = `16,108,066`, Lv 200 = `45,175,645,022`, Lv 251 = `501,057,147,748` **[T]**.
- Rank promotion lifts the level cap in steps of `+10` (`Novice 10`, `Blackiron I–III 20/30/40`, `Elite I–III 50/60/70`, `Silver I–III 80/90/100`, up to `Demigod 3-3: 400`) **[T]**. You cannot bank EXP past the current rank cap (`xp_model.py`).

---

## 2. Bed Rate (`TbHangUpInfo` `Id=1`, `TbHangUpRewardInfo` `11000`, `TbFurnitureLevelRuleInfo` `Id=2`)

- **Formula (verified against user's Bed UI in `scripts\xp_model.py`):** **[T/C/M]**
  `hourly_EXP = 50 × LevelNum(rule 2, blessing_level) × (1 + 0.01 × Lost_Goddess_Statues) × (1 + Monthly_Pass_0.05 + relic + astral)`
- **Blessing level:** `Goddesses_activated + 1` (`GetBlessingLevel` in `FurnitureBedDialog.cs`) **[C]**.
- **Scaling (`TbFurnitureLevelRuleInfo` `Id=2`, levels `1–162`):** **[T]**
  - Lv 1: `1.0` (`50/h`), Lv 2: `10.0` (`500/h`), Lv 15: `15.3` (`765/h`), Lv 20: `53.1` (`2,655/h`), Lv 30: `71.3` (`3,565/h`), Lv 40: `287.6` (`14,380/h`), Lv 50: `386.5` (`19,325/h`), Lv 100: `76,244.3` (`3,812,215/h`).
- **Storage cap:** `MaxStoreTimeThread = 36` hours **[T]**.

---

## 3. EXP per Object and per Kill

- **Monster kills (`5011`) & ore/flower taps:** Stage/entity reward rules `80`, `81`, `82` carry item `50` (EXP) with `CountList = [0]` **[T]**. The actual EXP payout is **server-side** (`AwardUsePlayerLevelAndSubRank` on `2,822` stages) **[S/A]**.
- **User measurement (`flow_web.html`):** Stamina monster kills give **no EXP**, while interacting with uncleared map objects gives EXP **[M]** (`11 EXP` at Lv 17 / Apprentice 1; `50 EXP` at Lv 66 / Elite 3).
- **Explore feature entities:** EXP factor is forced to `0` (`FilterAwardByEntitySource` for `EcEntitySourceType.Explore`) **[C]**.
- **Small fixed table grants:** `TbTaskInfo` (`11` rows, `10–100` EXP), `TbOptionMapPeriodicityInteractionInfo` (`7` rows, `10` EXP), and `TbRewardRuleInfo` `Id=1` (`10 × TbLevelNumber[2][subrank]`, unreferenced) **[T]**.

---

## 4. Exported Tables & DB Tables

- [xp_thresholds.csv](file:///C:/Github/SXS/data/xp_thresholds.csv) -> `decoded_xp_thresholds` (`251` rows)
- [bed_exp_curve.csv](file:///C:/Github/SXS/data/bed_exp_curve.csv) -> `decoded_bed_exp_curve` (`162` rows)
- [subrank_level_caps.csv](file:///C:/Github/SXS/data/subrank_level_caps.csv) -> `decoded_subrank_level_caps` (`40` rows)
