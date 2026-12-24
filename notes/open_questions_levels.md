# Open questions: levels, caps and upgrade costs (2026-12-21)

For whoever picks these up. Context: `notes\milestones_and_caps.md` (sections 1, 2, 8), data in `data\upgrade_costs.csv`, `data\upgrade_cap_cumulative.csv`, `data\system_level_caps.csv`.

## Resolved in code & docs (2026-12-21)
- **Relic slots & stamina illustrations:** Folded into `notes\milestones_and_caps.md` section 8 (4 slots per element = up to 20 slots across 5 elements; stamina-to-cap examples marked illustrative only).
- **Q2 Pet bless (`PetDataAgentForUI.cs`, `PetFeederPanel.cs`) [C]:** Pet bless uses a **separate `BlessExp` counter** (`curExp = BlessExp - exp2`), NOT added to base `Exp`. `PetFeederPanel` also enforces `IsBlessLevelGapLimit(DevelopType.Pet, data.Level + 1, mainPlayer.PetSharedLevel, ...)`.
- **Q3 Pet slot scaling [C]:** Pets are levelled per **pet slot** (`SlotIndex`, `GetMainSlotIndex()`), not per owned pet, so cost scales with slot count rather than pet collection size.
- **Q7 Map level mapping (`FormulaHandler.cs` `CalcActivityFestivalMonsterLevelAndSubRank`) [C]:** `GetMapLevel` scales **monster / stage level** when in the season/bless range (`PlayerRankUtils.IsSeasonLevel`), not player requirements.
- **Q5 Epic Chrono Sand & Pet Treats ledger (`data\chrono_sand_and_treats_ledger.csv` / `decoded_chrono_sand_and_treats_ledger`) [T]:**
  - **Epic Chrono Sand (`41402`):** `TbRandomRewardInfo` pools `50060–50065` are unreferenced by any `TbRewardRuleInfo` or `TbChestInfo`; the only live client source is **`TbItemMergeInfo` (`41401 x 5 -> 41402 x 1`)**, fed by **Rare Chrono Sand (`41401`)** from Battle Pass (`612` rows), Bingo (`30`), Rolla shop (`21`), and Moment Sand mine `931` (`2`).
  - **Pet Treats (`1500`/`1501`/`1502` = `50`/`400`/`2,000` EXP):** Basic (`1500`) drops across stages (`1,292`), Battle Pass (`612`), Rolla shop (`121`), chests (`76`), Bingo (`60`), Legion hangup (`18`), and Bed hangup (`11008`). Premium (`1501`) comes from paid packs (`62` + `62`), Advanced Battle Pass (`30`), and Bingo (`30`). Deluxe (`1502`) comes only from Bingo (`30`) and Limited-Time paid packs (`28`); rules `282` and `12000` are unreferenced by `TbChestInfo`.

## Still Open
1. **Bless EXP conversion (server-side).** How does EXP above the base cap become bless EXP, at what rate, and is it a share or all of it? Test: at the top level of a tier, gain a known amount of EXP and watch the bless bar. Also: does bless carry over or reset when the season/tier ends?
2. **Skill slot count & gap rule in-game:** Confirm active skill slot count and try raising one skill slot past 140 at Champion III while the others sit at 130 (expected blocked).
3. **Income per day** of Rolla, Raw Ore, Refined Ore, Battle Essence, Chrono Sand (all three grades) and pet treats from all sources (mop-up, events, shops, Legion, offline, free stamina), so cost becomes days to cap. Mop-up measurement needed; not in the tables.
