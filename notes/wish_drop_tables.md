# Wish Drop Tables & Wishes Needed per Class Promotion

Read-only decode of all `13` Wish/Gacha types in `data\sxs.db` (`TbGachaInfo`, `TbGachaPityProbabilityInfo`, `TbRewardRuleInfo`, `TbGameSettings.RankSkillGachaSettings`, and `decoded_class_promotions`), 2026-12-21. Builds on [goddess_prayer.md](file:///C:/Github/SXS/notes/goddess_prayer.md). Every claim is **[T]** (table-verified) or **[S]** (server-side).

---

## 1. Goddess Prayer: Skill Wishes (`Stellatie` & `Covenite`) **[T]**

Both **Standard Prayer** (`1` **Stellatie**, ID `110`) and **Premium Prayer** (`1` **Covenite**, ID `118`) have the exact same effective drop rates after pity (`TbGachaPityProbabilityInfo`). When you pull a duplicate skill, it converts into shards (`90` / `30` / `10`), and every `5` shards spent ranking up a skill gives `1` Class Badge (`TbSkillRankInfo`):

| Drop | Effective Chance | Shards (if duplicate / raw) | Class Badges (`Shards ÷ 5`) |
|---|---|---|---|
| **Legendary Skill** (`Orange`) | `2.41%` | `90` shards | `18` badges |
| **Epic Skill** (`Purple`) | `7.90%` | `30` shards | `6` badges |
| **Rare Skill** (`Blue`) | `24.00%` | `10` shards | `2` badges |
| **Skill Shard ×3** (`White`) | `65.69%` | `3` shards | `0.6` badges |
| **Average per Wish** | `100%` | **`8.91` shards** | **`1.78` badges** |

- **Standard Rebate (`TbAchievementRawInfo`):** Every `50` Standard prayers gives **`5` Covenite** (`+10%` free Premium prayers), plus `2` Auroral Badges every `10` prayers **[T]**.
- **Pool Difference:** **Standard (`Stellatie`)** draws from your chosen class **plus all earlier classes in its line**; **Premium (`Covenite`)** draws **exclusively** from your chosen class (`100%` of badges go to your current class) **[T]**.

---

## 2. Friend Wish (`Affection Token`, ID `3`) **[T]**

From `TbChestInfo` `6001` -> `TbRewardRuleInfo` `20080` (`1` **Affection Token** per wish):

| Reward | Quantity | Chance |
|---|---|---|
| **Random Rare Gift** (`53000`) | `1` | `21.6%` |
| **Rolla** (`1`) / **Raw Ore** (`41300`) / **Chrono Sand** (`41400`) / **Battle Essence** (`42200`) | `2,000` / `250` / `200` / `300` | `12.0%` each |
| **Refined Ore** (`41301`) | `200` | `10.4%` |
| **Destiny Fruit** (`115`) / **Random Epic Gift** (`53001`) | `1` | `8.0%` each |
| **Stellatie** (`110`) (`1.6%` ×1, `0.6%` ×5, `0.2%` ×10) | `1` / `5` / `10` | **`2.4%` total** (`0.066` Stellatie/token avg) |
| **Lucky Ticket** (`112`) / **Random Legendary Gift** (`53002`) | `1` | `0.8%` each |

### What Is Inside the Random Gift Chests (`53000–53002`) **[T]**
Each chest rolls uniformly (`12.5%` each) across `8` companion gifts of that rarity:
- **Random Rare Gift (`53000`):** *Jungle Fables* (`1104`), *Rolla Management Made Easy* (`1105`), *Silver Goblet* (`1114`), *Golden Leaf* (`1115`), *Teacup* (`1124`), *Towel* (`1125`), *Sunflower* (`1134`), *Iris* (`1135`).
- **Random Epic Gift (`53001`):** *Blazing Legends* (`1102`), *Flavors of Kanstein* (`1103`), *Golden Ingot* (`1112`), *Luminous Jade* (`1113`), *Silken Dreams* (`1122`), *Feather Quill* (`1123`), *Mandrake* (`1132`), *Sakura* (`1133`).
- **Random Legendary Gift (`53002`):** *Goddess Chronicles* (`1100`), *Path to Immortality* (`1101`), *Glittering Diamond* (`1110`), *Golden Crown* (`1111`), *Jade Mirage* (`1120`), *Fine Pocket Watch* (`1121`), *Violet* (`1130`), *Crimson Rose* (`1131`).

---

## 3. Other Wishes: Fantomon (`Pet`) & Treasure Chests **[T]**

- **Fantomon Wish (`Bond Trinket`, ID `107`):** `44.24%` Blue Pet Ability Food, `14.16%` Purple Pet Ability Food, `13.27%` Orange Pet Shard, `12.04%` Orange Other, `7.96%` Purple Pet Shard, `6.37%` Purple Fantomon, `1.96%` Orange Fantomon.
- **Treasure Chests (`Blue/Purple/Orange/GoldTreasure` & `Fire/Water/Wind/Light/DarkTreasure`):** Full per-rarity drop tables are exported in `decoded_wish_drop_tables`.

---

## 4. Wishes Needed per Class Promotion Gate **[T/S]**

Computed from `TbProfessionBaseInfo.Skills` (Rank 1 `8` Orange / `9` Purple / `9` Blue; Rank 2 `4/4/3`; Rank 3 `4/3/3`; Ranks 4–8 `4/4/4`), `TbSkillRankInfo` (`1` badge per `5` shards), `TbGachaPityProbabilityInfo`, and Class Pity (`TbGameSettings.RankSkillGachaSettings`: guarantees a current-class drop after `3` lower-class Orange or `7` lower-class Purple/Blue/Shard drops), plus the `+10%` Covenite rebate:

| Promotion | Promo Class Lv | Badges Needed | Current / Total Skills | Effective Share (Std + Pity) | Covenite Only (Prem) | Stellatie (Std + Pity) | Stellatie (Std + Pity + 10% rebate) |
|---|---|---|---|---|---|---|---|
| **Rank 1 -> 2** | `18` | `405` | `26 / 26` | `100.0%` | `228` | `228` | **`207`** |
| **Rank 2 -> 3** | `16` | `335` | `11 / 37` | `33.2%` | `188` | `566` | **`435`** |
| **Rank 3 -> 4** | `19` | `440` | `10 / 47` | `27.1%` | `247` | `913` | **`667`** |
| **Rank 4 -> 5** | `40` | `1,425` | `12 / 59` | `26.7%` | `800` | `2,997` | **`2,180`** |
| **Rank 5 -> 6** | `50` | `2,015` | `12 / 71` | `24.4%` | `1,131` | `4,628` | **`3,284`** |
| **Rank 6 -> 7** | `55` | `2,340` | `12 / 83` | `22.9%` | `1,314` | `5,729` | **`3,989`** |
| **Rank 7 -> 8** | `55` | `2,340` | `12 / 95` | `21.8%` | `1,314` | `6,012` | **`4,124`** |

- **Server-side unknowns [S]:** (1) Whether `SkillPiece` (`White`) picks uniformly over all skills in the pool or weights by quality; (2) the exact beginner-ramp RNG for the first `10–20` pulls (`GachaPityRewardInfo`); (3) whether Ranks 5–8 reuse `RankSkillGachaSettings` key `"4"`.

---

## 5. Simulator & Exported Tables

- **Wish Simulator:** [wish_sim.py](file:///C:/Github/SXS/scripts/wish_sim.py) — simulates `Skill` (Stellatie), `SkillSenior` (Covenite), `Friend` (Affection Token), `Pet` (Bond Trinket), and `Treasure` wishes.
- [wish_drop_tables.csv](file:///C:/Github/SXS/data/wish_drop_tables.csv) -> `decoded_wish_drop_tables` (`64` rows)
- [wishes_per_promotion.csv](file:///C:/Github/SXS/data/wishes_per_promotion.csv) -> `decoded_wishes_per_promotion` (`7` rows)
