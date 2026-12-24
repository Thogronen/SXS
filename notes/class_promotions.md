# Class Promotions, Badge Costs, and Class-Change Gear Awards

Read-only decode of `TbProfessionBaseInfo.PromoteConditon`, `TbProfessionLevelCostInfo` (`3,622` rows), and `TbFreedomProfessionAwardInfo` (`24` rows) (2026-12-21). Every claim is **[T]** (table-verified). All classes use in-game names.

---

## 1. Promotion Gates & Badge Costs (Identical Across All 4 Lines) **[T]**

| Rank | Classes | Req. Pre-Class Lv | Req. Total Class Lv | Max Class Lv | Badges to Next Promo | Badges to Max Lv |
|---|---|---|---|---|---|---|
| **1** | Warrior, Mage | — | — | `182` | `405` (at Lv `18`) | `18,876` |
| **2** | Knight, Duelist, Sorcerer, Sage | `18` | `20` | `114` | `335` (at Lv `16`) | `7,986` |
| **3** | Paladin, Berserker, Archmage, Arcanist | `16` | `48` | `108` | `440` (at Lv `19`) | `7,260` |
| **4** | Guardian, Conqueror, Destroyer, Dominator | `19` | `89` | `120` | `1,425` (at Lv `40`) | `8,712` |
| **5** | Templar, Ravager, Magister, Prophet | `40` | `180` | `120` | `2,015` (at Lv `50`) | `8,712` |
| **6** | Justicar, Marauder, Arcanarch, Hierarch | `50` | `280` | `120` | `2,340` (at Lv `55`) | `8,712` |
| **7** | Vindicator, Doomreaver, Thaumaturge, Demiurge | `55` | `380` | `120` | `2,340` (at Lv `55`) | `8,712` |
| **8** | Caelifer, Infernifer, Entropist, Omnifex | `55` | `480` | `120` | — | `8,712` |

---

## 2. Class-Change Gear Awards (`TbFreedomProfessionAwardInfo`, `24` rows) **[T]**

When changing class (requires Player Lv 100 and Class II+), `TbFreedomProfessionAwardInfo` grants **1 Main Weapon + 1 Off-Hand** matching the target class line (`Knight`, `Duelist`, `Sorcerer`, `Sage`) across `Silver`, `Gold`, `Saint`, `Legend`, `Angel`, and `Godtouched1`.

---

## 3. Exported Tables & DB Tables

- [class_promotions.csv](file:///C:/Github/SXS/data/class_promotions.csv) -> `decoded_class_promotions` (`30` rows)
- [class_change_awards.csv](file:///C:/Github/SXS/data/class_change_awards.csv) -> `decoded_class_change_awards` (`24` rows)
