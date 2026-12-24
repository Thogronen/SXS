# Arena (`TbArena*`) and Battle Royale (`TbBattleRoyale*`) Tables

Read-only decode of all 9 `TbArena*` and 9 `TbBattleRoyale*` tables in `data\sxs.db`, plus `TbGameSettings` (`ArenaSetting`, `BattleRoyaleSetting`) and `TbStageInfo` (2026-12-21). Arena stage buffs (`AR001`: Beauty of Balance I/II, Swift Resolution) are already in [HANDOFF_2026_12_21.md](file:///C:/Github/SXS/notes/HANDOFF_2026_12_21.md) §3B and are not repeated here. Every claim is tagged **[T]** (table-verified) or **[S/A]** (server-side / assumed).

---

## 1. Arena Tables (`TbArena*`, 9 tables)

Arena is a 1v1 asynchronous PvP mode (`TbStageInfo` `Id=9901`, `Type=Arena`, `Level=1.0`, `MaxRound=25`, `SupportTeam=0`, `SwitchSkillPlan=1`) **[T]**. Weekly seasons run Monday 08:00 for 7 days (`DaysPerSeason=7`, `SettleHours=1`, `SeasonEndRequireServerOpenDays=7`) **[T]**.

### Table Inventory & Links

| Table | Rows | Key | What it holds & how it links |
|---|---|---|---|
| `TbArenaGuardTemplateInfo` | 500 | `Id` | NPC guard/snapshot templates: `Profession` (Warrior `50` Lv 1–50, Mage `50` Lv 1–50, Duelist `100` Lv 1–100, Knight `100` Lv 1–100, Sorcerer `100` Lv 1–100, Sage `100` Lv 1–100), `SubRank`, `ActiveSkill`, `PassiveSkill`, `AppendAppearances`. **[T]** |
| `TbArenaRankTemplateInfo` | 34 | `LastRank` | Maps rank bracket (`LastRank` 1..5000+) to `TemplateWeight` JSON of `TbArenaGuardTemplateInfo.Id` (e.g. `LastRank=1` -> `3059/4059/5059/6059` weight 5 each; `LastRank=300` -> `1050/2050`). **[T]** |
| `TbArenaMatchStrategyInfo` | 7 | `Rank` | Maps player rank bracket (`Rank` `1, 2, 3, 50, 100, 4999, 5001`) to 4 opponent slot rules via `RuleInfo` -> `TbArenaMatchRuleInfo.Id` (e.g. `Rank=1`: `{"2":4}`; `Rank=100`: `{"3":1,"4":1,"5":1,"6":1}`; `Rank=5001`: `{"7":1,"8":2,"9":1}`). **[T]** |
| `TbArenaMatchRuleInfo` | 10 | `Id` | Opponent search windows: `Type=Range` (`[1,11]` to `[1,100]`) or `Percent` (`[5,10]`, `[10,20]`, `[20,25]`), and `IsAhead` (`1` = higher rank, `0` = lower rank). **[T]** |
| `TbArenaDailyAwardInfo` | 60 | `(PlanesCount, LastRank)` | Daily rank rewards by `PlanesCount` (`1, 2, 4, 8, 16`) × 12 `LastRank` tiers (`1` to `5000`): Dawnium (`2`) + Arena Token (`7`). **[T]** |
| `TbArenaSeasonMultiPlanesAwardInfo` | 60 | `(PlanesCount, SeasonInterval, LastRank)` | Season-end rewards by `PlanesCount` (`1..16`, `SeasonInterval=-1`) × 12 `LastRank` tiers (`1..5000`): `SlotCounts` for `LimitedTreasurePiece`, `CommonTreasurePiece`, `Morningstar` (Dawnium `2`), `ArenaCoin` (Arena Token `7`), `DishA/B/C`. **[T]** |
| `TbArenaSeasonLimitedTreasureInfo` | 6 | `SeasonInterval` | Maps `SeasonInterval` (`0, 2, 3, 4, 5, 6`) to `SlotItemIds` (e.g. `CommonTreasurePiece=63111` Quintessence Vial Shard, `LimitedTreasurePiece=63025/63118/63421`, `DishA/B/C` Mythic dishes). **[T]** |
| `TbArenaDestinyInfo` | 63 | `(Season, RankTop..RankBtm)` | 7 seasons × 9 rank bands (`1–5` down to `5001–1000000`) mapping rank to `DestinyScoreTop..DestinyScoreBtm` (`4500` in S1–S2, `5000` in S3–S7 down to lower tiers). **[T]** |
| `TbArenaScoreRatioInfo` | 20 | `LastRank` | Points-earning speed ratio (`ScoreRatio` `100` at `LastRank=1`, `80` at `10`, `60` at `500`, `33` at `5000`, `0` at `100000`). **[T]** |

### Match Rules, Costs & Rewards (`TbGameSettings.ArenaSetting` + tables)
- **Challenges & Refreshes:** `InitChallengeCount = 5`/day, `InitRefreshCount = 5`/day. Extra challenge tickets cost Dawnium (`2`): `[60, 80, 100, 120, 130, 140, 150]`. Opponent refresh costs `20` Dawnium (`BuyRefreshCountCost={"2":20}`), auto-refreshes every `600` s. **[T]**
- **Combat & Instant Win:** `MaxRound = 25`, `ArenaPrepareTimeoutDuration = 60` s, `GuardSkillCombatRatinScaleId = 401`, `ArenaCombatRatingDirectWinPercent = 200` (if player Power >= 200% of opponent's, instant win). **[T]**
- **Per-match Tokens (`CoinId=7`):** Attack win `100`, Attack loss `50`, Defend win `50` (daily defend cap `500`). **[T]**
- **Daily Rewards (`TbArenaDailyAwardInfo`):** At `PlanesCount=1`, `LastRank=1` gives `200` Dawnium + `1,600` Arena Tokens; `LastRank=100` gives `90` + `720`; `LastRank=5000` gives `40` + `320`. At `PlanesCount=16`, `LastRank=1` gives `300` + `2,400`; `LastRank=100` gives `160` + `1,280`; `LastRank=5000` gives `80` + `640`. **[T]**
- **Season Rewards (`TbArenaSeasonMultiPlanesAwardInfo`):** At `PlanesCount=1`, `LastRank=1` gives `500` Dawnium, `2,000` Arena Tokens, `20` Quintessence Vial Shards (`63111`), plus `DishA`; `LastRank=100` gives `225` Dawnium, `900` Tokens, `10` shards; `LastRank=5000` gives `100` Dawnium, `400` Tokens, `0` shards. **[T]**

---

## 2. Battle Royale Tables (`TbBattleRoyale*`, 9 tables)

Kanstein Brawl Time (`Type=BattleRoyale`, `TbStageInfo` `21000–21004`, `Level=100.0`, `MaxRound=40`, `SupportTeam=1`, `TeamMaxPlayer=30`, `SwitchSkillPlan=1`) **[T]**.

### Table Inventory & Links

| Table | Rows | Key | What it holds & how it links |
|---|---|---|---|
| `TbBattleRoyaleScheduleInfo` | 3 | `ScheduleNum` | 3 phase schedules (`StartRound` `1, 4, 7`) linking `ScheduleRuleIds` -> `TbBattleRoyaleScheduleRuleInfo.RuleId`: `[2,7,10]`, `[1,5,8]`, `[1,6,9]`. **[T]** |
| `TbBattleRoyaleScheduleRuleInfo` | 12 | `RuleId` | Rule types (`BattleRoyaleScheduleRuleType`): `AddBuff` (`1,2`), `VoteTime` (`3,4`), `MonsterGroup` (`5,6`), `FailureDownTimes` (`7,8,9`), `RecoverSeqSuccess` (`10`), `RecoverStaticRound` (`11`), `RecoverSuccessTimes` (`12`). **[T]** |
| `TbBattleRoyaleFightBuffInfo` | 88 | `ClassId` | Buff definitions linking `FightStatusId` -> status effects: `Equip` Lv 120 (`29`) & Lv 131 (`13`), `Normal` Lv 120 (`8`), `PassiveSkill` Lv 100 (`38`). **[T]** |
| `TbBattleRoyaleFightBuffGroupInfo` | 120 | `BuffGroupId` | Weighted buff draft pools (`BuffIds` -> `TbBattleRoyaleFightBuffInfo.ClassId`, `Weights` default `100` each). **[T]** |
| `TbBattleRoyaleMonsterGroup` | 391 | `Id` | Monster wave pool across `Level` `0, 1, 2` (`132 / 133 / 126` rows, `Type=0`, `Weight=100`). **[T]** |
| `TbBattleRoyaleStageMonsters` | 1 | `InfoDict` | Single JSON dictionary mapping `391` monster group IDs (`1000..3137`) to `[{Id, Pos:{X,Y}}, ...]` formations (1 to 87 monsters per group). **[T]** |
| `TbBattleRoyaleMonsterAdditionalLevelInfo` | 37 | `Id` | Monster IDs (`3281+`, -> `TbMonsterInfo.Id`) with `Level=0`, `GroupNo=-1` (`29`) or `8` (`8`). **[T]** |
| `TbBattleRoyaleMonsterTypeGroupInfo` | 3 | `GroupId` | `GroupId` `0, 1, 2` -> `TypeGroups=[0]`, `Weights=[100]`. **[T]** |
| `TbBattleRoyaleMonsterTypeAssignInfo` | 3 | `TypeGroup` | `TypeGroup` `0 -> [0]`, `1 -> [2]`, `2 -> [1]`. **[T]** |

### Match Rules (`TbGameSettings.BattleRoyaleSetting` + tables)
- **Structure:** `MaxRound = 10` outer rounds (`StartRound` 1, 4, 7 escalate rules), `DefalutVoteTime = 40` s (buff draft, `IsVoteEndAutoVote = true`), `EnterTime = 3` s, `FightReadyTime = 3` s, `FightSafeTime = 300` s, `MaxGameTime = 60` s, `FightSpeedIndex = 2`. **[T]**
- **Elimination & Buff Weights:** `DefalutFailureDownTimes = 1`, `PlayerMaxFailureTimes = 3` (3 strikes). Buff draft weights: `DefaultWeight = 100`, `SelectedBuffWeightRate = 0.5`, `NewBuffWeightRate = 2` (favors new buffs). **[T]**
- **Rewards:** `AwardId = 3` (Affection Token), `RoundBaseAwardCount = 5`, `BaseAwardCount = 5`, `ExtraAwardCount = 10`, `WeekExtraAwardTimes = 10`, `WeekAwardCount = 500`. **[T]**

---

## 3. Server-Side / Unknowns & Model Inputs

- **Not in tables (server-side) [S/A]:**
  - Tiebreak rule when Arena hits `MaxRound = 25` or Battle Royale hits `MaxGameTime = 60` s / `MaxRound = 40`.
  - Exact numeric parameters for `TbBattleRoyaleScheduleRuleInfo` (`1–12`) beyond their enum type names (e.g., exact vote time reduction or failure-down count per phase).
  - Live opponent selection/snapshot storage and exact `PlanesCount` merge schedule per server.
  - Battle Royale player-vs-player pairing and how `MonsterSelectedScale = 0.01` scales monster waves.
- **Model inputs needed:**
  - **Arena:** Player stat sheet + loadout (group `10`), opponent `TbArenaGuardTemplateInfo` (or player snapshot) + `GuardSkillCombatRatinScaleId` (`401`), `MaxRound = 25`, Arena stage buffs (`26004`, `26030`, `26005`/`26025`), and `ArenaCombatRatingDirectWinPercent = 200` check.
  - **Battle Royale:** Player stat sheet + loadout, active `TbBattleRoyaleFightBuffInfo` (`FightStatusId` stack), outer round `1..10` (`ScheduleNum` 1–3), `TbBattleRoyaleStageMonsters` formation, `MaxRound = 40`, and failure count (`PlayerMaxFailureTimes = 3`).
