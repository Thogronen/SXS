# Companion Adventures & Talent Trees

Read-only decode of `TbNpcAdventureInfo` (`880`), `TbNpcAdventureTravelInfo` (`1,728`), `TbNpcTalentItemInfo` (`3`), `TbNpcTalentTreeNpcMapInfo` (`252`), `TbNpcTalentTreeMapPropInfo` (`252`), `TbGameSettings.NpcAdventureSettings`, and `TbGameSettings.NpcTalentTreeSetting` (2026-12-21). Every claim is **[T]** (table-verified).

---

## 1. Daily Limits & Travel Tiers (`NpcAdventureSettings`) **[T]**

- **Daily Caps:** `4` trips started/day (`DailyStartTravelMaxCount`), `10` adventure battles/day (`DailyBattleMaxCount`), `1` trip per partner/day (`NpcDailyTravelCount`).
- **Manual Refresh:** `100` **Dawnium (`2`)** per refresh (`RefreshCostCountList`: up to `6` refreshes).
- **Base Reward:** `160` **Premium Treats (`1501`)** per trip, scaled by travel tier bonus + node bonus (`TravelNodeBaseRewardAddCount`).

| Tier | Refresh Chance | Pity | Duration | Partners / Conditions | Base Premium Treats (`1501`) | Extra Reward Pool (`TbRewardRuleInfo`) |
|---|---|---|---|---|---|---|
| **Blue** | `70.0%` | — | `2h` (`120` min) | `2` / `2` | `160` (`+0%`) | Rule `3511`: `50%` `5` Blue Treasure Keys (`301`), `50%` `1` Random Rare Gift (`53000`) |
| **Purple** | `26.0%` | `5` | `4h` (`240` min) | `3` / `3` | `192` (`+20%`) | Rule `3521`: `5` Purple Keys (`302`), `1` Random Epic Gift (`53001`), `1` Destiny Fruit (`115`), or `60` Dawnium (`2`) |
| **Orange** | `3.5%` | `30` | `6h` (`360` min) | `4` / `4` | `240` (`+50%`) | Rule `3531`: `5` Orange Keys (`303`), `1` Random Legendary Gift (`53002`), `1–2` **Stellatie (`110`)**, `1–2` **Covenite (`118`)**, or `1` **Bond Trinket (`107`)** |
| **Gold** | `0.5%` | `100` | `8h` (`480` min) | `5` / `5` | `280` (`+75%`) | Rule `3541`: `5` Gold Keys (`304`) or `10` Gold Treasure Shards (`63002–63408`) |

---

## 2. Companion Talent Trees (`TbNpcTalentTreeNpcMapInfo`, `252` nodes) **[T]**

- **3 Talent Partners (`84` nodes each):** **Dorra** (`10608`, *Jester Masque* `42300`), **Ymir** (`10708`, *Equilibrium Reign* `42301`), and **Zenith** (`10801`, item `42302`).
- **Talent EXP Conversion (`NpcTalentTreeSetting`):** `9,600` Talent EXP = `1` Talent Point. Companion gifts convert to Talent EXP by quality: `White 40`, `Blue 160`, `Purple 800`, `Orange 2,400`, `Gold 3,600`, `Red 4,800`, `Rainbow 6,000`.

---

## 3. Exported Tables & DB Tables

- [companion_adventure_tiers.csv](file:///C:/Github/SXS/data/companion_adventure_tiers.csv) -> `decoded_companion_adventure_tiers` (`4` rows)
- [companion_adventure_nodes.csv](file:///C:/Github/SXS/data/companion_adventure_nodes.csv) -> `decoded_companion_adventure_nodes` (`880` rows)
- [companion_talent_trees.csv](file:///C:/Github/SXS/data/companion_talent_trees.csv) -> `decoded_companion_talent_trees` (`252` rows)
