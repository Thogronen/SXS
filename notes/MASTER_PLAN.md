# Unified Engine & Long-Horizon Progression Plan (2026-12-26)

Single source of truth replacing the archived `handoff_*.md` and early `*_plan.md` drafts (moved to `_archive/notes/`).
All rules in `CLAUDE.md` hold: read-only analysis, query tables via `python scripts\q.py` against `data\sxs.db`, never open `data\json` or `data\exports` directly, in-game names in player-facing text, `captures\` is private, and no commit/push/delete without the user's explicit go-ahead.

---

## 1. Goal & Objective

From either **Day 1 with nothing** or **the user's captured live account** (currently Server Day 15, US start `2026-12-12 08:00`), project the optimal progression path as far forward as client tables have hard data (**currently Day 618 — end of Ethereal II / Nova, Level 280**, auto-extending whenever future patches add `TbLevelExp` rows).

- **Zero hand-written buying or saving rules.** Every gate, date, cap, cost, discount distribution, tax bracket, and yield comes directly from `sxs.db` / Luban tables and `decompiled/` C# (`BattleFormulaHandler.cs`). `.md` notes are never trusted without table verification.
- **Closed feedback loops (why intermediate days & Season Score need no arbitrary magic weights):**
  1. **Combat gates income:** Clearing a region, Daily Dungeon tier, Fantasia Ascent floor, Monolith, or rank promotion earlier compounds daily XP, Cart multipliers, gear sets/shards, and tap/tool multipliers.
  2. **Season Score & Destiny Score convert into permanent strength (`TbAstrologicalSeasonConfig` -> `TbAstrologicalLevelInfo`, `TbDestinyScoreAwardInfo`):** Temporary season (`Bless`) levels reset at season end while converting their score into permanent **Astral Pact** levels (`TbAstrologicalLevelInfo`, 520 levels), and personal `Gameplay` Destiny Score thresholds pay Stellatie, badges, and Bond Trinkets directly. Overspending on resetting season levels naturally penalizes next-season start and long-run snowball; underspending misses profitable gates and Astral Pact steps.
- **Lexicographic objective:**
  1. **Primary:** Maximize permanent combat strength at the furthest table-supported season boundary (**Day 618 / Nova** today), including all Season -> Astral Pact conversions and the marginal terminal value of unspent inventory. Strength is evaluated via **real grid combat output (`EHP`, `DPS`, PvE stage clears/margins, and 1v1 PvP Arena duel margins against benchmark peers)** alongside exact Server CP (`fighter.rs`, needed for CP-gap suppression and dungeon entry gates).
  2. **Secondary (tie-breaker):** Small daily preference across the trajectory ("always as strong today as our long-run snowball allows" — never hoard when waiting produces zero future gain).
  3. **Optional user overrides:** Baseline relative-ranking bracket (`rank = 100` default for Arena / Team Challenge / Guild War / Demon King), optional minimum Season Score target, market clearing band (`low / standard / high` + any prices observed in captures), and (later) optional real-money / Luminium budget.

---

## 2. Architecture: Three Layers in One Rust Engine (`sim_port`)

1. **Layer 1 — Canonical Account & Table World (`sim_port/builder` + `sim_port/rust`):**
   - Single `Account -> Fighter` assembly (`fighter.rs`, integer `1/10000` prop rules matching server CP to the exact integer: `342,105` / `413,748`). Retires the duplicate stat/Power builder in `planner/combat.rs`.
   - Initializes cleanly from either Day 1 or a real capture (`captures/*_account.json`, including monthly trade tax counter from `PLAYER_CONNECT_TRADE_DATAS`) with zero phantom standard-account history.
   - Automated `item_flows` coverage test across all 133 paying tables so zero currencies are silently dropped or double-counted against `entity_rewards` / `events`.
2. **Layer 2 — Unified Multi-Unit Grid Combat Engine (`rules_engine`):**
   - General `Team A (Vec<Unit>) vs Team B (Vec<Unit>)` grid board supporting **1vE solo PvE**, **1v1 Arena PvP** (`duel.rs`), **up to 4vE party PvE** (`party.rs`), and **4v4 PvP**.
   - Freezes `battle.rs` (retired from progression decisions once solo PvE + 1v1 PvP grid gates are wired).
3. **Layer 3 — Global Trajectory Optimizer (LP) <-> Exact Integer Playback Loop:**
   - One Rust world model emits the multi-period resource/gate LP (no duplicated Python game rules) and plays schedules forward day-by-day in whole integers (`play()` + `check()`), calling the **grid combat engine** at every fight gate and updating combat stat frontiers over 2–4 outer rounds until convergence.
   - Outputs both the full multi-season roadmap and **today's action card** (exact upgrades, **Optimal Target Buy Price** vs. **Maximum Walk-Away Price** per item, **Sell-Above** thresholds net of progressive monthly tax, and which upcoming gate/era each held resource is waiting for — feeding both CLI reports and the hub design's *Storage Chest* and *Vendor Booth: Ledger* boards).

---

## 3. Regeneration Checklist (Stale Files Predating Patch `173_157356` / Nova)

| File / Group | Current State | Action Needed |
|---|---|---|
| `data/level_props.csv` (Dec 15) | 24 outdated rows; predates Nova Level 251–280 high-rank curves | Regenerate from current `173_157356` assets / move extraction into `sxs-builder` |
| `data/entities/*`, `data/planner_regions.json`, `region_unlock_graph.csv` | Dec 20; check Map 23 (Aeperis) & Map 25 (Nova) + side maps 15..26 | Re-extract / verify all regions and `entity_rewards` through Map 25 & 26 |
| `data/kingdom_offers.csv`, `shop_value.csv`, `equip_suits.csv`, `affinity_partners.csv` | Dec 15–20; predates newer island shops & suits | Read directly from `sxs.db` / Luban tables in `sxs-builder` (eliminate stale intermediate CSVs) |
| `sim_port/data/planner_model.json`, `planner_tables.json`, `equip_suits.json`, `relic_pulls.json` | Truncated at `MAXLV = 250` (`world.rs`, `model.rs`); Dec 23–26 | Remove `MAXLV = 250` cap; derive horizon dynamically from `TbLevelExp` (Level 280 / Day 618); rebuild |
| `sim_port/data/sxs_sim*.json`, `sim_port/rules/out*`, `sim_region_*.json` | Dec 20–25; missing monster flat-damage rule re-export (`1b13`) & Map 25 stages | Re-export stage & skill rules from current tables |

---

## 4. Build Phases & Critical Bug Fixes

### Step 0 — Data Refresh & Determinism Fixes *(Done, verified)*
- Removed hardcoded `MAXLV = 250` (`world.rs`), `MAX_LV` (`model.rs`), and `GOAL_DAY = 399` (`year.py`) — horizon now derived dynamically from `TbLevelExp` (**Level 280 / Day 618 / Nova**).
- Rebuilt `sim_port/data/planner_model.json` (941 regions, 1,131 stages, 334 monster groups, 60 commission groups, 281 level rows, 29 ranks through `Godtouched2_3`).
- Fixed `walk::fight_win` missing `worn_key()` cache key and guarded grid `Scratch::ctx_cache` with `model_ptr`.
- Verified: `sxs-builder` (`1 passed`), `sxs_sim` lib & `round_rule` (`2 passed`).

### Step 1 — Critical-Path Unified Grid Combat (`PvE + 1v1/NvN PvP`) *(Hooks wired, verified; minor cleanup deferred to Step 3)*
- Wired `mon_suppression`, `fantasia_mult`, `special_mult`, `run_fight_full`, `dash`/`step_back`/`tp_adj` displacement, `waves` spawning, and `suit4_stats` in `rules_engine.rs`; fixed opponent `RankScale` in `duel.rs`; synced `swap_state` in `party.rs`; extended `leap` + displacement parsing in `extract_rules.py`.
- Confirmed `rules_engine.rs` already carries additive `StatusDmgAddPer + StatusDmgVulnerablePer`, `PvpRules`, `PvpPropScale`, `StageRules`, and `party.rs`.
- **Deferred to Step 3:** re-run `extract_rules.py` for `out_all/rules_surv.json` to pick up new displacement tags + run parity tests; populate `waves` for the 68 multi-wave stages; share `sxs-builder/src/fighter.rs` to retire `planner/combat.rs`; boss footprint edge cases & team buff propagation (*Void Blessing*, *Gale Dance* in `party.rs`).

### Step 2 — Unified Table Economy & Permanent Power Systems *(Exported & core loop wired, verified)*
- **Exported in `sim_port/data/planner_model.json` (`main.rs` + new `extras.rs`):**
  - Core economy tables: `trade_tax` (9 brackets, `TbTradeTaxRateInfo`), `destiny_fruit` (`6.0/day`, 40h cap, `last_map_only_groups`, relic pools for maps `11..=25`), `destiny_score` (49 personal `Gameplay` rows), `season_config` (8 seasons).
  - Permanent/progression tables (`extras.rs`, 12 exports ready for Step 3 LP): `legion_library` (849), `companion_talents` (336), `plot_tools` (30), `guild_boss` (`2` fights/day, join + kill rules), `guild_war_results` (9), `bounties` (`163` rows, `7` rules), `team_challenges` (`377` regular, `299` domain), `side_islands` (7), `timed_mail` (21), `season_sign` (56), `seven_day_scores` (266), `demon_king` (10).
- **Wired live in `sim_port/rust/src/planner/`:**
  - `market.rs`: piecewise progressive monthly tax (`tax_rate`, `net_sale`) from `trade_tax`.
  - `walk.rs`: `monthly_gross` counter (resets every 30 days) applied across `sell_gems`, `sale`, `sell_surplus`, and `buy_recipes`; `fruit_daily` (`6.0/day` at Lv 31, zero double-count with relic bonus); `guild_boss_daily` (`Lv 15`, verified zero double-count with `tokens_a_day`/`work_a_day`/`war_a_week`); `Fatum Sigil (31)` 100→1 `Stellatie` (`TbShopGoodsInfo 7013`). `timed_mail` is exported only (its sole positive-day row, `Id=2` day 5, is CN pioneer beta mail `MailClassId=1111`, so not auto-paid).
  - `model.rs`: skips `timed_mail` rows with `SendServerStartDay <= 0`.
- **Audit (`scripts/income_check.py`):** 133 paying tables — **60 read by planner, 73 with a reason, 0 with neither**.
- **Deferred to Step 3 LP:** initialize `monthly_gross` and Membership Badge (`330`) privilege flag from live captures (`PLAYER_CONNECT_TRADE_DATAS`); consume the remaining `extras.rs` exports (`legion_library`, `companion_talents`, `plot_tools`, `destiny_score`, `season_config` → `astral_ladder`, per-map Destiny Fruit `Use` + Bingo `11601`, `hunt` carryover, resetting shop caps/discount tiers, configurable daily bounty count / plot help count / market price band / rank bracket).

### Step 3 — Close Global Solver <-> Playback + Grid Combat Loop *(Done, verified)*
- **Combat cleanup & in-memory grid gate (`rules_engine.rs`, `party.rs`, `rules_parity.rs`, `grid_gate.rs`):**
  - Re-exported `sim_port/rules/out_all/rules_surv.json` (7 displacement skills populated: `10016`, `10054`, `10067`, `10073`, `10101`, `10113`, `10176`); verified **825/825** monster skills used in `planner_model.json` are present (`0` missing).
  - Added `Model.displacement` (default `true`; `false` in `rules_parity` for frozen JS), `party.rs::team_buff` propagation, 4 new `step3_tests`, and `planner/grid_gate.rs` (in-memory `rules_engine::run_fight_full` + `duel::run_duel` + `ensure_required_stats` + binary-search `required_power_mult`).
- **Capture trade state & `Real` alignment (`capture_account.py`, `walk.rs`, `guide.rs`):**
  - Extracted `monthly_gross` (`MontylyIncomeCount` from `PLAYER_CONNECT_TRADE_DATAS`) and `trade_privilege` (Membership Badge `330`); wired into `walk.rs`, `guide.rs`, and `economy.py`.
  - Cross-checked `guide.exe` vs `sxs-builder fighter` on `captures/live_1226_stats_plan_input.json`: **`398,174` vs `413,748` (`-3.76%`)**.
- **Global LP <-> exact integer playback + grid combat (`strength.rs`, `year_calc/`, `year.py`):**
  - Extended `strength.exe` with `P2` (12 permanent strength dimensions + O(1) prefix tables for Astral Pact & Legion Library) and `C` (real grid combat eval returning `power, ehp, dps, win_rate, req_mult, pvp_win`).
  - Added resetting caps (`daily/weekly/monthly/season/once/group_cap`), `season_bounds()` across all 7 seasons (Days 12–618), `prayer` & 5 `badge_*` `strength=True` ladders, exact unscaled LP dual shadow prices, rank-promotion reserve protection in `play()`, and `--price-guide` outputting Optimal Buy / Max Walk-Away / Sell-Above net of progressive monthly tax.
  - Wired `economy.py` (aggregated daily/visit/island shops, monthly tax brackets, Arborisfatum Destiny Fruit `6.0/day` + per-island throws, Fatum Sigil `100:1`), `season.py` (Season Score -> Primostars -> Astral Pact + personal Gameplay Destiny Score), `power_systems.py` (Fantomons, Companions/Vista Dispatch, Classes, Gems, Cooking, Guild Boss/Work/War/Donations, Legion Library), and `events_modes.py` (deduplicated events, `season_sign`, Grand Treasure Hunt carryover, Daily Dungeons, Demon Battlefield, Crucible/Split Mirage, Arena daily, side islands, configurable bounties/plot helps).
- **Verification:**
  - `sxs-builder`: `1 passed, 0 failed`; `sxs_sim --lib`: **`43 passed, 0 failed, 2 ignored`**; `round_rule`: `2 passed, 0 failed`.
  - Rust/JS grid parity (`RULES_OUT=out_all`): **`6,460 / 6,460` bit-identical (`0.00e+0`)** — `baseline` 540, `surv` 800, `kit` 1,190, `stage` 3,500, `effects` 430.
  - **Day-1 -> Day-618 (`captures/day1_618_run1.md`):** converged in 2 rounds (`stretch 0.0%`, `lin err max 2.9% / 7.0%`), **`157,912,702` CP** (**+40.2%** over spree `112.6M`), **Ethereal II (III) lv 270**, **Astral Pact 295**; `run1` and `run2` **byte-identical SHA256**.
  - **Live Day-15 -> Day-618 (`captures/live_1226_618_plan.md`):** converged in 2 rounds (`stretch 0.0%`, `lin err max 3.4% / 6.5%`), **`156,691,687` CP** (**+42.5%** over spree `110.0M`), **Ethereal II (III) lv 270**, **Astral Pact 295**.
### Step 4 — Calendar, Missing Sinks & Exact Speedups *(In progress)*
- **4.1 Done:** Pure table-driven [event_calendar.py](file:///c:/Github/SXS/scripts/event_calendar.py) (normal mode + account JSON mode, zero capture code) + [COMMANDS.md](file:///c:/Github/SXS/notes/COMMANDS.md). Verified `AssistFriendCoinDailyLimit = 3`, `FriendCoinWeeklyLimit = 1000`, `HangUpBoostMaxCount = 2`.
- **4.2 Done (core):**
  - Linked `Covenite` (118) into `prayer` via exact `walk.rs:956` Premium Prayer equivalence (`shadow = 100.00 D` lower bound; `619.6/634.3` deployed by Day 120).
  - Wired all 460 HP-layer first-pass rewards of `TbStagePartInfoLegionBoss` (`139` Stellatie, `1,390` Rare Badges, `46` Skill Shard Vouchers, `136` Bond Trinkets) into `events_modes.py` straight from `sxs.db`.
  - Verified `lp: 507` (`Godtouched2_1`, Map 25 Nova) is missing from `data/level_props.csv` (`506` exists, `507` absent).
  - **4.3 Done (classified all 33 remaining tables):**
    - *Free US-checkable bonuses (wire next):* `TbActivityAppearanceGiftMapperInfo` (172), `TbActivityAdvertInfo` (17), `TbFreeRewardInfo` (66), `TbActivityRandomBossAwardInfo` (42), `TbActivityFestivalBossLayerInfo` (68).
    - *Region-dated festival/minigame tracks (15 tables):* Jump/Quiz/Match3/MiniGame/Jigsaw/DoubleKitchen/DreamDance/MusicLive/FestivalCollect/PhotoAlbum/LinkagePuzzle/AnniversaryMapBuild/GameReward/PreviewActivity.
    - *Paid/Gacha/Shop (6 tables):* `GachaTimesAward`, `DigSandSpecialGacha`, `LuckySpecialGacha`, `WheelReward`, `GeneralActivityShop`, `FixedReward`.
    - *One-offs/Community (6 tables):* `Community` (29), `Questionnaire` (26), `OnceReward` (5), `RedeemCodeGift` (3), `QAGameReward` (1), `ActivitySpecialAward` (1).
  - **4.4 Done (exact speedup):** Switched `frame.py` from `highs-ipm` (`7.92s`, `dawn_sh=1.6102e-06`) to **`highs-ds` (`5.66s`, `dawn_sh=1.6102e-06`, 28.5% faster with identical shadow prices)**.
  - **Remaining:** `Bond Trinket` (107) gacha EV ladder in `strength.exe`, full `Destiny Fruit` island drop expectation (currently floor `4.75 D`), overworld popup/map extras (`TbMonsterSegmentRewardInfo`, `TbAppendEntityAwardInfo`, `TbMonsterRewardInfo`, `Void Rift`, `Monolith`), side-island room loot, and refreshing `data/level_props.csv` for Nova curve `lp: 507`.

---

## 5. Active UI Designs Reference (Kept Intact)
- **Planned New Page (TODO):** **Guild & Building Upgrade Priorities + Currency Spend Order** (`Hall → Energy/Mine → Steel → Storage → Library → Shop → Farms`, plus Dawnium / Guild Token / Arena Token / Island Coin spending order).
- **Claude Design Canvas ("SxS hub design"):** `https://claude.ai/artifact/5SyBdw2BCX8gLHubF3dr7A`
- **Generators & Boards:** `scripts/hub_design/` (`gen.py`, `pages.py`, `make_canvas.py`, `serve.py` on port `8767`)
  - Canvas export (`/_blob/` URLs): `scripts/hub_design/out_canvas/project/*.dc.html` (`canvas.json`)
  - Local preview: `scripts/hub_design/out/project/*.dc.html`
  - Key progression/economy boards: `You_Home_L/D.dc.html`, `Home_Phone_L/D.dc.html`, `Home_AirshipPosters_L/D.dc.html`, `Chest_L/D.dc.html` (*Storage Chest* = personal plan), `Market_L/D.dc.html` (*Vendor Booth: Ledger* = Dawnium/Luminium buy/sell/tax/pack guide).
