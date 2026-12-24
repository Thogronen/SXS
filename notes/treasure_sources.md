# Treasure (Relic) and Shard Sources

Read-only trace of all `359` core treasures (`61xxx–62xxx`) and their unlock shards (`63xxx`, `TbTreasureInfo.TreasurePieceId`) across `item_flows`, `TbChestInfo.OptionalRewards`, and `TbArenaSeasonLimitedTreasureInfo` (2026-12-21). Every claim is **[T]** (table-verified) or **[S/A]** (server-side / no table source).

---

## 1. Coverage Summary (`359` Core Treasures `61xxx–62xxx`) **[T]**

| Quality | Known Table Source | No Table Source | Total |
|---|---|---|---|
| **Gold** (`61xxx`) | `82` | `14` | `96` |
| **Orange** (`61xxx`) | `95` | `4` | `99` |
| **Purple** (`61xxx` / `62xxx`) | `6` | `78` | `84` |
| **Blue** (`62xxx`) | `0` | `80` | `80` |
| **Total** | **`183`** | **`176`** | **`359`** |

*(Note: `TbTreasureInfo` also has `1,040` `71xxx–74xxx` entries, `260` per quality, excluded from the core `61xxx–62xxx` count.)*

---

## 2. Main Table Sources (`9,212` Links) **[T]**

- **Chests & Selection Chests:** `TbChestInfo` (`FixedRewardId` + `OptionalRewards` JSON, e.g., Gran's Treasure Hunt Mythic/Special selection chests) and `TbRandomAwardGuaranteeInfo` (pity/guarantee pools).
- **Arena Season Rewards:** `TbArenaSeasonLimitedTreasureInfo` + `TbArenaSeasonMultiPlanesAwardInfo` grant `CommonTreasurePiece` `63111` (**Quintessence Vial Shard** -> unlocks `61111` **Quintessence Vial**, `5–20` shards/season for Ranks `1–2000`) plus `LimitedTreasurePiece` (`63025`, `63118`, `63421`).
- **Shops & Events:** `TbShopGoodsInfo` (`5` items), `TbGeneralActivityShopInfo` (`5`), `TbActivitySpecialGachaInfo` / `TbSpecialGachaAwardGroupInfo`, `TbAccumulatedPayAwardInfo` (`10`), `TbBattlePassLevelInfo` (`5`), `TbNpcAdventureTravelInfo` (`20`).

---

## 3. Status of the 9 Previously Unverified Gold Treasures (`CLAUDE.md`)

| Treasure ID | Name | Shard ID | Status |
|---|---|---|---|
| `61111` | **Quintessence Vial** | `63111` | **Found [T]:** Arena Season Rewards (`TbArenaSeasonLimitedTreasureInfo`, `5–20` shards/season). |
| `61021`, `61119`, `61218` (Eonwood Remnant), `61220`, `61221`, `61311` (Vitality Elixir), `61411` (Godsmith Anvil), `61418` (Leyline Rock) | — | `63021`..`63418` | **No table source [S/A]:** Absent from all client reward/shop/chest tables (likely server-side events or paid/milestone grants). |

---

## 4. Exported Tables & DB Tables

- [treasure_sources.csv](file:///C:/Github/SXS/data/treasure_sources.csv) -> `decoded_treasure_sources` (`359` rows)
- [treasure_source_links.csv](file:///C:/Github/SXS/data/treasure_source_links.csv) -> `decoded_treasure_source_links` (`9,212` rows)
