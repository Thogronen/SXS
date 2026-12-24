# Autoplayer: Tables, Mechanics, Odds, and Saving vs. Spending

Read-only analysis of `data\sxs.db` and `decompiled\` (2026-12-21). Every claim is tagged **[T]** (table-verified), **[C]** (code-verified), **[M]** (user-measured, from `stamina_budget.md`), or **[S/A]** (server-side / assumed). Home Carts (`TbHangUpInfo` 3–9) are already covered in [cart_priority.md](file:///C:/Github/SXS/notes/cart_priority.md) and are not repeated here.

---

## 1. Tables Found and Decoded

There is **no dedicated autoplayer odds or AI table** in `data\sxs.db`. Autoplay reuses the standard stage, entity, and idle tables:

| Table | Rows | What it actually holds | Link / Role |
|---|---|---|---|
| `TbAutoRecycleItemInfo` | 24 | **Not** an auto-melt filter. Lists 24 Purple `MonsterProduct` items (`43002` Slime Core … `43071` Blighted Mass), all with `IsRepeatRecycle=0`, `RecycleItemIds=[Id]`, `MailClassId=1302`. **[T]** | `MailClassId=1302` (`TbMailInfo`) = *"Item Removal Compensation"* from Temporal Nexus: system cleanup/compensation for deprecated/removed monster drops, not player auto-salvage. **[T]** |
| `TbFastHangUpInfo` | 1 | Bed fast-idle config (`FastHangUpId=1`, `BindFurniture=Bed`). `HangUpIdList=[1..9]`, `ExtraHangUpRewardList=[100,101,102]`. `FastHangUpFreeTimes=1`, `FreeFastHangUpHour=2`, `FastHangUpItemDic={"120":2}`, `MaxUseItemCount=100`, `AutoReceive=0`. **[T]** | 1 free 2-hour speed-up/day; Temporal Crystal (`120`) grants 2 hours each, up to 100 per use. **[T]** |
| `TbHangUpInfo` | 12 | Non-Cart rows: `1` Bed EXP (`LevelRuleId=2`, `50/h` base), `2` Cart Equipment (`LevelRuleId=1`, `2/h` via rule `11100`), `100` Fruit Tree Primal Destiny Fruit (`0.25/h`), `101` Bed Stamina (`5/h`), `102` Bed Treatment (`RewardType=Treatment`). **[T]** | Storage cap: `MaxStoreTimeThread = 36` hours in `TbFurnitureLevelRuleInfo` (`Id=1, 2`). **[T]** |
| `TbHangUpRewardInfo` | 11 | Base hourly outputs for `TbHangUpInfo` (`11000`..`11100`). **[T]** | Multiplied by `TbFurnitureLevelRuleInfo.LevelNum` (`Id=2` Bed starts at `1.0` Lv 1, `10.0` Lv 2, `+0.4–0.5/lv`). **[T]** |
| `TbLegionMapHangUpInfo` (+ `Material`, `Tool`, `Life`) | 10 / 9 / 30 / 3 | Guild map idle tasks (`BuildingBuild`, `BuildingUpgrade`, `Study`, `SteelGather`, `EnergyGather`, etc.): 4–6 member slots, boost `+3000` (`+30%`) at `HangUpBoostConsumeRate=30`. **[T]** | Guild idle/construction system, separate from personal autoplayer. **[T]** |

---

## 2. Autoplay Logic in Client Code (`decompiled\`)

### A. Combat Auto-Play (`HostingManager`, `HostSetting`, `GameHostingDialog`)
- In-combat auto-play ("Auto-Play" / 托管) is stored per `GamePlayModeType` and synced to the server via `OperPlayerSetFightHostSetting` **[C]**:
  - `IsHosting`: toggles auto-combat (`bool`).
  - `AutoReadyFlag`: default `true` (`HostSetting.cs:5`) — automatically readies up for battle.
  - `AutoCureFlag`: default `false` — auto-restores HP before battle.
  - `AutoCureHpThreshold`: default `0.9f` (90% HP slider in `GameHostingDialog.cs`).
  - `AutoBuyMedicineFlag`: default `false` — automatically buys recovery medicine if out of stock when `AutoCureFlag` is on.
- **What it consumes:** Recovery dishes/medicine (and Rolla if `AutoBuyMedicineFlag` buys seasonings/dishes). The exact medicine item selection and purchase order when multiple tiers exist are executed **server-side** **[S/A]**.

### B. Map Auto-Interaction / Auto-Farm (`MapAutoInteractionHandler`, `PlayerWorldMapAutoInteractionModule`)
- Used for auto-killing monsters (`AutoInteractionKillMonsterSupporter`), auto-tapping ore/nodes (`AutoInteractionTouchSupporter`), and auto-farming monster drops (`AutoInteractionMonsterDropItemSupporter`) **[C]**:
  - **Target selection:** Sorts valid entities by `Pos2d.Distance` from the player (`DistanceComp`), preferring `PriorityArea` if set **[C]**.
  - **Cost check & spending:** Reads exact per-entity costs via `MapAutoInteractionUtils.GetCosts` (`TbEntityExtendParameterInfo.CostItems`) and verifies `MeManager.MainPlayer.HasItems(costs)` before each interaction **[C]**. Stops immediately with `autoInteraction_lack_of_tili` if Stamina (`57`) or required keys/items run out **[C]**. **No extra auto-play fee** is charged **[C]**.
  - **Free-touch cap:** When `TiliCost == 0` (e.g., rank flowers or free nodes), `AutoInteractionDialog.mMaxNotCostTouchTimes` caps a single auto-run at `100` touches **[C]**.

### C. Pet Auto-Pickup (`PlayerMapAutoPickDataModule`, `MapPetPickUpState`)
- On private world maps where `MapEntityCanAutoInteraction` is true, the companion pet automatically collects pickupable `WorldStageComponent` entities **[C]**:
  - Range: `PrivateWorldAutoPickupRangeForPet = 3`, distance limit `PrivateWorldAutoPickupRealDistanceLimit = 4` (`TbGameSettings`), buffer `0.1f`, scan interval `0.05s` **[T/C]**.

### D. Fantasia Ascent Auto-Challenge (`FightDemonBattlefieldMainPanel`)
- Unlocks after clearing Moonveil Woods F3 (`FunctionType.DemonBattlefieldAutoPush`) **[T/C]**. Automatically chains floors until defeat or cap and reports `Auto-Challenge Results` **[C]**.

### E. Recycle and Gear Melting Rules (`BagualuPanel`, `EquipSplit*`)
- **No auto-melt exists in client code.** Gear melting (`BagualuFunctionType.EquipDecompose`) is a manual UI with quick-select buttons (`SplitType`: `WhiteEquip`, `BlueEquip`, `PurpleEquip`, `OrangeEquip`, `GoldEquip`, `RedEquip`, `RainbowEquip`, `PetPiece`, `TreasurePiece`, `PetAbilityFood`) **[C]**.
- **Melt yields by quality (`TbItemInfo.RecycleReward`):**
  - `White` / `Blue` gear → Raw Ore (`41300`) **[T]**.
  - `Purple` / `Orange` gear → Raw Ore (`41300`) + Refined Ore (`41301`) **[T]**.
  - `Gold` / `Red` gear → Shard items (`620` / `601`, `CommonEquipPiece`), which dismantle into Divinecraft Stones (`41302`) **[T]**.

---

## 3. Odds & Drop Tables (Same as Manual Play)

Because `AutoInteractionMonsterDropItemSupporter` and `AutoInteractionTouchSupporter` interact with the exact same `WorldStageComponent` / `TbStageInfo` entities as manual clicks **[C]**, the autoplayer's odds and drops are identical to manual map actions (detailed in [stamina_budget.md](file:///C:/Github/SXS/notes/stamina_budget.md)):

| Action | Cost | Drop / Yield Table |
|---|---|---|
| Public Monster (`5011`) | 5 Stamina (`57`) **[T]** | `150 × TbLevelNumber[6][subrank]` Battle Essence (`42200`) (`502` at Elite I **[T/M]**) + `0.35` chance of `MonsterProduct` (`0.301` tier-1 / `0.049` tier-2, e.g. Depleted Core) **[T]**. |
| Gold Tap (`8011`) | 5 Stamina **[T]** | `12 × avg(80..120) × TbLevelNumber[6][subrank]` Rolla (`1`) (`4,020` table / `4,050` measured at Elite I) **[T/M]**. |
| Iron Tap (`8021`) | 5 Stamina **[T]** | `12 × avg(8..12) × TbLevelNumber[6][subrank]` Raw Ore (`41300`) (`402` table / `407` measured at Elite I) **[T/M]**. |
| Sand Tap (`8026`) | 5 Stamina **[T]** | `10 × avg(8..12) × TbLevelNumber[6][subrank]` Chrono Sand (`41400`) (`335` at Elite I) **[T]**. |
| Consuming Events (`TbMapConsumingEventInfo`) | Per stamina spent **[T]** | Grand Mine (`101–103`): `1%`/stamina, pity `75` (tied to tap type); Slime/other (`100`, `226`, `204`, `205`): `0.4%` / `0.8%` / `0.4%` / `0.1%` **[T]**. |

---

## 4. Saving vs. Spending Behaviour

- **What it spends:**
  - **Stamina (`57`):** Spent at `5` per monster kill or ore tap until `0` (or target count reached); never overspends or auto-buys stamina with Dawnium **[C]**.
  - **Keys / Entry items:** Spent if `TbEntityExtendParameterInfo.CostItems` requires them **[C]**.
  - **Medicine & Rolla (optional):** Only if `AutoCureFlag = true` (triggers below `AutoCureHpThreshold`, default `90%`) and `AutoBuyMedicineFlag = true` **[C]**.
  - **Mop-up tools (`100–103`):** **Not** spent by map auto-interaction (Material Realms are separate).
- **What it saves / leaves untouched:**
  - **Dawnium (`2`), Luminium (`15`), Temporal Crystals (`120`), Stellatie (`110`):** Never spent automatically **[C]**.
  - **Gear & Shards:** Never auto-melted or auto-sold **[C]**.
  - **Offline Stamina Overflow:** `CalcOverflow = true` on Bed settlement allows offline stamina to exceed the `300` passive regen cap (up to `1,200` hold limit) rather than wasting it **[C]**.

---

## 5. Server-Side / Unknown & Engine Model Inputs

- **Server-side / Unknown [S/A]:**
  - Which exact recovery dish tier `AutoBuyMedicineFlag` purchases when multiple are unlocked.
  - Whether `MapAutoInteractionHandler` automatically routes to or triggers Grand Mine (`101–103`) popups when they spawn mid-auto-farm.
  - Server-side `TbMapConsumingEventInfo` slime/event payouts and `TbStageInfo` EXP per object/kill.
  - Offline Bed EXP rate per hour (`TbHangUpRewardInfo` `11000` base `50/h × LevelNum` vs. Goddess statue multipliers).
- **What an engine must model (inputs & decisions):**
  - **Inputs:** Current Stamina (`57`), Stamina cap (`300` regen / `1,200` hold), player sub-rank (`TbLevelNumber[6]`), target entity type (`5011` vs `8011`/`8021`/`8026`), `requireCount`, `AutoCureFlag`, `AutoCureHpThreshold`, `AutoBuyMedicineFlag`, current Rolla (`1`) & medicine stock, Bed level & statue count.
  - **Decisions:** (1) Whether to stop before `300` stamina or burn down to `0` before offline period; (2) which single ore/monster target to farm (to concentrate Grand Mine pity `75`); (3) whether `AutoCureHpThreshold` should be lowered (e.g. `50%` vs `90%`) to save medicine Rolla on easy trash mobs.

---

## 6. In-Game Tests to Settle Unknowns (List Only)

1. Enable `AutoCureFlag` + `AutoBuyMedicineFlag` with empty medicine bag and fight a monster while below `90%` HP; check which dish is bought and its Rolla cost.
2. Run a 20-tap auto-interaction on Iron Ore (`8021`) and observe whether a spawned Grand Mine (`102`) pauses auto-interaction, is tapped automatically, or waits for manual click.
3. Check Bed UI before and after claiming offline rewards to verify `EXP/h` against `50 × LevelNum` (`TbFurnitureLevelRuleInfo` `Id=2`) + statue bonuses.
4. Confirm whether `TbAutoRecycleItemInfo` items (`43002`, etc.) still drop or are converted by mail (`1302`) on kill.
