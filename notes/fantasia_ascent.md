# Fantasia Ascent (`DemonBattlefield`)

Read-only decode of `TbDemonBattleViewInfo` (`4`), `TbStagePartInfoDemonBattlefield` (`589`), `TbDemonBattlefieldDestinyInfo` (`50`), `TbDemonBattlefieldFightRankOffsetDamageInfo` (`14`), `TbStageInfo`, and `TbGameSettings.DemonBattlefield` (2026-12-21). Every claim is **[T]** (table-verified).

---

## 1. Structure & Entries (`TbDemonBattleViewInfo` + `TbStagePartInfoDemonBattlefield`) **[T]**

Fantasia Ascent is a **solo** (`SupportTeam = 0`) floor-climbing mode with per-floor HP reset (`UsePlayerHp = 0`) across `4` rank-themed entries (`589` total floors):

| Entry | In-Game Rank Tier | Floors (`Layer`) | Monster Level Range | Combat Rounds (`MaxRound`) |
|---|---|---|---|---|
| `1` | **Apprentice** (`Blackiron`) | `0–110` (`111` rows) | `13` -> `50+` | `15–25` |
| `2` | **Elite** (`Bronze`) | `0–115` (`116` rows) | `38` -> `95+` | `15–25` |
| `3` | **Expert** (`Silver`) | `0–160` (`161` rows) | `68` -> `195+` | `15–25` |
| `4` | **Champion** (`Gold`) | `0–200` (`201` rows) | `100` -> `315` | `15–25` |

- **Auto-Challenge:** Unlocks after clearing Moonveil Woods F3 (`AutoPushCountdown = 5` s).
- **Rank Offset Damage (`TbDemonBattlefieldFightRankOffsetDamageInfo`):** `No Rank / Apprentice / Elite = 0%`, `Expert = +40%` (`4,000`), `Champion..Ascendant III = +100%` (`10,000`).
- **Destiny Score (`TbDemonBattlefieldDestinyInfo`):** `50` rows mapping `EntryIndex` + `LayerMin..LayerMax` (`10`-floor bands) to `DestinyScoreMin..Max` (e.g. Entry `3` **Expert**: `0–100` at F0–10 up to `910–1,000` at F91–100).

---

## 2. Floor Rewards (`TbStageInfo.Awards` -> `TbRewardRuleInfo`) **[T]**

Floors pay combinations of:
- **Raw Ore (`41300`)** (`80` per drop, rule `2201`) & **Refined Ore (`41301`)** (`15`, rule `2206`)
- **Rolla (`1`)** (`400`, rules `2221`/`2261`) & **Worn Knuckles (`102`)** (`1`, rules `2202`/`2242`)
- **Stellatie (`110`)** (`2`, rule `2212`)
- **Basic Treats (`1500`)** (`10`, rules `2222`/`2241`/`2262`) & **Essence (`1530`)** (`2`, rules `2223`/`2263`)

---

## 3. Exported Tables & DB Tables

- [fantasia_floors.csv](file:///C:/Github/SXS/data/fantasia_floors.csv) -> `decoded_fantasia_floors` (`589` rows)
- [fantasia_rank_scale.csv](file:///C:/Github/SXS/data/fantasia_rank_scale.csv) -> `decoded_fantasia_rank_scale` (`14` rows)
