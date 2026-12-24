# Progression engine: plan (2026-12-21)

The engine that drives the hub. It answers one question at every moment: **what is the next step, and how do I do it?**
Everything the player sees on the home screen comes from it: the airship banner, Today, Goals, the ledger and the bot.
The fight engine (`engine\`, `battle_sim.py`) only answers "can I win this fight"; this engine calls it.

Written for the user to execute. Nothing here is built yet. Status marks: **T** table-verified, **C** game code, **A** assumed.

---

## 1. What it must output (the contract)

One JSON document per player per moment (`plan.json`), recomputed when the player ticks something or edits their profile. All values below are illustrative (A).

```json
{
  "at": "server day 27, 21:00",
  "today": "Push into Cinder Ridge",
  "today_by": "about 18:00",
  "steps": [
    {"n": 1, "do": "Gear to +30", "how": "Buy 700 Refined Ore at the Vault (about 700 Dawnium), upgrade all five pieces",
     "why": "Cinder Ridge II needs about 4,000 more Power", "cost": {"Dawnium": 700, "Rolla": 52000}, "time": "now", "tone": "yellow"},
    {"n": 2, "do": "Clear Cinder Ridge II", "how": "Spend 120 Stamina on the route; 18th Goddess Statue is in region 3", "by": "18:00", "tone": "blue"},
    {"n": 3, "do": "Claim Bed XP", "how": "After the 18th Goddess: Bed XP rate x3", "tone": "blue"}
  ],
  "today_list": [ {"do": "Daily dungeon", "lost_if_skipped": true}, ... ],
  "notices": [ {"tone": "red", "text": "Lucky Scratch ends at 07:00", "how": "Use your Scratch Cards", "ends": "day 28 07:00", "source": "event_schedule"} ],
  "goals": [ {"name": "Elite III", "next_step": 1, "eta": "day 30"} ],
  "bot": {"day": 27, "you_level": 72, "bot_level": 70, "gap": "+2", "bot_did_differently": ["claimed the cart twice a day"]},
  "season": {"projected_score": 31000, "grade": "B", "primostars": "A", "next_grade_needs": "..."}
}
```

Rules the output must obey (from the user):
- **Always actionable.** A step is never just a status ("gear at +29"). It says what to do and how ("buy 700 Refined Ore at the Vault").
- **Today in a few words** comes first, with a time you can make it by.
- **Notices** only for things not already on Today, unless they must be done now. Tone: blue info, yellow holds the plan back, red lost if skipped today.
- **Today's list** holds only what is lost if skipped today (dailies, check-in, weekly tasks on their last day, season-end claims).
- **Season score never drives priorities.** Overall progression comes first; the season target is optional.
- In-game names only (`data\game_names.csv`). Mark every assumed figure.

---

## 2. Inputs

| Input | Where | Status |
|---|---|---|
| Server start date | entered once by the player | needed for the event schedule and the bot |
| Player profile: class, level, rank, gear "+", slot levels, stats, skills, pets, relics, companions, currencies, Goddess statues | hub profile (`site\src\profile\schema.ts`, hub-foundation owns it); screenshot import later (`engine\importer.js`) | partly built |
| Game tables | `data\sxs.db` via `scripts\q.py` | T |
| Event schedule by server day | `data\event_schedule.csv` (DaysSinceServerStart, DurationHours) | T |
| Season tables | `season_primostar_config.csv`, `season_score_grades.csv`, `season_ranking_awards.csv`, `astral_pact_levels.csv` | T, not in sxs.db yet |
| Region data, fights, income per object | `data\planner_regions.json`, `notes\day1_plan.md`, `notes\entrance_fights.md` | A (one measurement) |
| Fight outcomes | `battle_sim.py` / `engine\` | uncalibrated |

---

## 3. Design

### 3a. State
One `State` object: time (server day, hour), level/XP, rank, Power, gear and slot levels, inventory (Rolla, Dawnium, Raw Ore, Refined Ore, Battle Essence, Stamina, Stellatie, ...), Bed store, cart store, Goddess statues, cleared regions, event progress, season score parts.
Start from `Planner.__init__` in `scripts\planner.py` (it already holds most of this) and move it into its own module.

### 3b. Action catalog
Every thing a player can do is one `Action` with: preconditions, time cost, resource costs, gains, and a source note.
Examples: spend Stamina on region X, fight stage Y, upgrade gear piece to +N, upgrade slot, claim Bed, claim cart, buy shop item Z, claim daily, promote rank, wish, dismantle gear, cook a dish.
Today these are methods on `Planner` (`work`, `spend_upgrades`, `bed_collect`, `vault`, `claim_dailies`, `try_promote`). Pull them out as data plus small functions.

### 3c. Shortfall resolver (the "how")
When a step needs something the player lacks, the resolver lists every way to get it and ranks them:
1. Free and already owed (unclaimed Bed, cart, tasks, achievements).
2. Free on the way (route pickups, mop-up, dismantling).
3. Shops with spare currency (Vault, General Store, event shops), cheapest per unit first, within purchase limits.
   - **Shop refresh & surplus-Rolla rule (`decoded_shop_by_rank`, T+M):** Never sit on huge spare Rolla (e.g., 200k+). Roll General Store (`Shop 1`) refreshes up to the rank threshold (`0` Apprentice, `1` Elite, `2` Expert, `3` Champion, `5` Master, `6` Paragon, `7` Saint, `9` Ethereal) whenever spare Rolla covers both the refresh and discounted bundles—and allow extra rolls when a core shortfall blocks progression.
   - **Market & Luminium arbitrage (`decoded_market_guide_table`, T+M):** Sell rank-locked gear shards at ceiling (`300/10` Mythic, `500/10` Divine) before promoting out of an era; junk auction gear recycled into 20 shards beats 1:1 Luminium→Dawnium when `bid < 1.8 × shard_price_per_10` (`10%` tax).
4. Waiting (regen, daily resets): how many hours or days.
5. Paid options only if the player has turned them on.

Data: `item_flows` (sources and sinks per item), `TbShopGoodsInfo` (price, currency, limits, refresh), `notes\shop_value.md` (buy-always list).
Example, Refined Ore (41301): achievements, tasks, Battle Pass, stages, mop-up, dismantling (RecycleReward), Vault 20401-20405 for Dawnium (T).
Output: the chosen option becomes the step's `how`, with cost and time.

### 3d. Planner (what next)
- Goal stack: the next region gate, next rank, next level cap, gear tier, pet slot, and so on. Each goal knows what it needs (Power, level, items).
- Each hour: pick the action with the best progress per hour towards the nearest goal, using the resolver for missing inputs. Keep the current greedy rule from `planner.py`, then add a short lookahead (one day) so it does not spend Dawnium today that a red event needs tomorrow.
- **Bottleneck detection**: when the same goal stalls for more than N hours, name the bottleneck (Refined Ore at +29 in the current run) and make resolving it step 1.
- Reserves: hold back what upcoming events and season-end claims need (from the event schedule).

### 3e. Step plan and "today"
From the planner's next 24 hours: group actions into 3 to 5 steps, name the main push ("Push into Cinder Ridge"), and estimate when it is done ("by about 18:00") from the simulated clock.

### 3f. Notices
Generated from: event schedule (start, last day, last hours), season calendar, Bed and cart thresholds (game rule: Bed tip when stored XP ≥ share of level-up XP, C), planner bottlenecks, resolver shortfalls.
Filter: drop anything already on Today or in the steps, unless it is red.

### 3g. The bot and the ledger
- Run the same planner from server day 0 with default assumptions: that is the bot. Store its state per day.
- The player's ledger: income and spending per day by resource and by sink, from profile snapshots plus ticked actions.
- Comparison: level, Power, rank and key resources per day, you vs bot, plus "what the bot did differently" (first difference in action counts per day).

### 3h. Season layer (telescope)
- Season score from the five parts (player level, gear, relics, skills, pets) with the per-season weights in `season_primostar_config.csv` (T).
- Grade thresholds per season from `season_score_grades.csv` (T): season 1 runs 0 to 43,000; season 6 up to 82,000.
- Season end: Season Levels reset and convert into Primostars from the final score; unclaimed Bed EXP and Stamina are cleared (game text, T).
- Primostars buy Astral Pact levels (`astral_pact_levels.csv`, T): 520 levels, 221,080 Primostars in all.
- **Scaling across seasons:** `BaseBlessAwardCount` rises 10, 45, 65, 120, 150, 200, 200 by season, and `SourceStarRateMatrial` falls 100,000 to 2,600 (T). That supports the user's point: the same effort pays much more in later seasons. The exact formula is **unverified**: decode `destiny_score_*_RuleDesc` (`AstrologicalDestinyRuleDialog.cs`, C) to confirm.
- Season advice is a balance: show the projected grade, Primostars, which Astral Pact levels they buy, what extra a chosen grade or title needs, and whether you can afford it without slowing your main progression. Never push it up the step list.

---

## 4. Milestones (do in order; each has a check)

| # | What | Done when |
|---|---|---|
| M0 | **DONE** — Imported as `decoded_season_primostar_config`, `decoded_season_ranking_awards`, `decoded_season_score_grades`, `decoded_astral_pact_levels`, `decoded_event_schedule` (do NOT rebuild `sxs.db` just for these) | verified in `data\sxs.db` |
| M1 | **DONE** — Decoded `destiny_score_Bless_RuleDesc` (`AstrologicalDestinyRuleDialog.cs:102`): `Primostars = BaseBlessAwardCount + floor(TotalProgressionScore / SourceStarRateMatrialValue)`; divisor scale of `SourceStarRateMatrial` (`100,000`→`2,600`) noted `A` until observed in game | recorded in `notes\facts.md` (`AP001`) |
| M2 | **DONE** — Modular package under `scripts/progression/` (`state.py`, `actions.py`, `resolver.py`, `notices.py`, `season.py`, `plan.py`, `bot.py`); `scripts/planner.py` untouched | `State.from_planner` & `State.from_profile` verified |
| M3 | **DONE** — Dynamic `ShortfallResolver` (`scripts/progression/resolver.py`), zero hardcoded refresh counts (compares `spare` & `exp_saving_per_refresh_R` vs `refresh_cost[k]`, plus Vault/mop-up/melt/market arbitrage) | verified: `300k` Rolla recommends refresh, `2k` does not |
| M4 | **DONE** — `plan.json` contract builder (`scripts/progression/plan.py`) | sample saved at `data/sample_plan.json` |
| M4b | **DONE** (2026-12-22) — `forecast.py` + `run_plans(days)`: the plan names the push, promotion, Bed claim, upgrades and hours from the planner run; state handoff fixed (level, rank, Bed); events end at the right hour; dailies gated by `unlocks.py`; all player text in `words.py` | `python scripts\test_progression.py` (19 checks); lines in `notes\plan_lines.md`. Open: a player's own profile has no cleared regions, so it gets no forecast yet |
| M5 | **DONE** — `generate_notices` (`scripts/progression/notices.py`) reading `event_schedule.csv`, Era countdowns, Bed/Dungeon thresholds, dedup filter | verified: `red` Day-12 Expert Era notice on Day 11 |
| M6 | **DONE** — `run_bot` & `compare_with_bot` (`scripts/progression/bot.py`) wrapping `planner.Planner` | wired cleanly; ready for full multi-day UI feed |
| M7 | **DONE** — `SeasonEvaluator` (`scripts/progression/season.py`) using verified `AP001` formula + `decoded_season_*` & `decoded_astral_pact_levels` | verified on `Megane` Lv. `66` (`17` PS est., `3` Pact lvs) |
| M8 | **IN PROGRESS** — Unlocked maps `10–23` (`836` regions), removed `Bronze3` cap, extended `rating.py`/`entrance_sim.py` curves to `1016/1066`, added Refined Ore melts + Kingdom-shop ore (`Expert I` Day 14, Day 20 `162.9K / +39`). Remaining: wire all 6 classes + missing Day-8 power/XP systems below | planner reaches Day 8 `~Lv. 66 / ~244K / Cinder Ridge XV` & runs to Day 60 |
| M9 | Calibrate on the user's measured numbers; mark every assumption | `planner_run.md` assumptions list updated |
| M10 | **DONE for the planner model** (2026-12-23, see section 4e); `plan.json` steps and notices are still Python | `cargo run --release --bin planner_parity`: 93 of 93 identical |

---

## 4b. Minimal-Spend Push Rule & Missing Day-8 Systems (M8b Checklist)

**Objective:** Push as far as possible **every day** while spending **only what is needed** to clear the next gate — never burning end-of-season reserve currencies unless the marginal gain beats saving them for Season End (`Primostars`) / next Era.

**How the engine decides spend vs. save (zero hardcoding):**
1. **Find the active blocker:** Identify the next gate holding back XP/hr or rank (entrance fight win `<50%`, level cap, promotion item, or `+5` Refined Ore wall).
2. **Value every action in common units:** Score each candidate action by **`Δ(progress or XP/hr) / opportunity_cost`** — where `opportunity_cost` of a reserve currency (Dawnium, Chrono Sand, Stellatie, Badges, Kingdom currency) equals the **better of**:
   - next-era / next-region EV per unit (e.g. fresh Aeonic pool EV vs. current pool duplicate EV), or
   - Season-End `Primostar` value per unit (`decoded_season_primostar_config` + `decoded_season_score_grades`).
3. **Minimal-spend gate:** Execute non-reserve actions first (farmable mats, gear melts, free pulls, free daily dungeons). Only spend a **reserve** currency when **(a)** it breaks the active blocker **and (b)** `Δprogress / cost > reserve_shadow_price`. Otherwise, **hold it**.

**Ordered checklist to close the Day-8 gap (`Lv. 56 / 78.7K / Cinder Ridge VI` → `Lv. 66 / 244K / Cinder Ridge XV`):**
1. **Add missing XP sources:** daily/weekly task XP, first-clear region bonuses, and kill XP (plus confirm Bed/Blessing `34` Goddess + `78` Lost Statues reaches `~143` effective XP factor).
2. **Add Pets / Fantomon:** wire main + 3 support pets into both `rating.py` Power and `sim_account()` combat.
3. **Add 4+4 Skills, Charms & Skill Gacha:** replace the 3-skill starter Mage loadout with the class's real 4+4 kit + pulls/shards using marginal-EV stopping rules.
4. **Add Relics & Aeonic Gacha:** pull fresh country pools until marginal new-relic/set EV falls below saving badges for the next unlocked island.
5. **Add Companion Power & Gifting Optimizer:** include companions in `rating.py` Power; spend gifts strictly respecting `2.0×` exclusive / `1.25×` preferred-type multipliers and **Lv. 20 breakpoints** (`+1% DMG` + `+3% TravelNpcBaseRewardAddPercent`).
6. **Dynamic Shop Trade-offs:** let the bot choose between **Kingdom shop** `Stellatie` vs. `Refined Ore` vs. `keys/potions` (and extra commission days) via the marginal-value rule instead of fixed buy order.
7. **Extend to all 6 classes & Day 60:** verify Mage/Sorcerer/Sage/Duelist/Knight/Warrior past Champion (`Loong Haven`, Day 47).

---

---

## 4c. Remaining Unused Systems (M8c Checklist)

Ordered queue to wire purely from `data/sxs.db` + `data/level_props.csv` (zero hardcoding):

1. **DONE — Destiny Fruits (`115`) & Traveling Merchants A–F:** sources `FruitTree` + `WorldStageAward` (relic `62407`); hold **`60–80` fruits** for Day 14 Bingo (`60` min / `80` safe; `TbTaskInfo 11601` is `20`/round) and flexible Dawnium buffer before popping fruits (`T`, `decoded_shop_value`).

| Merchant | Items | Currency | Best Verified Value Buys | Verdict |
|---|---|---|---|---|
| **A (General)** | `7` | Dawnium | `Stellatie ×3` (`300 → 150 D`), `Stellatie ×5` (`500 → 250 D`, `50 D` ea.) | **`BUY ALWAYS`** (`50%` off) / `BUY IF` (`20%` off) |
| **B (Badges)** | `5` | Dawnium | Auroral Badges | Mostly `SKIP` at list |
| **C (Gifts)** | `24` | Dawnium | Companion gifts (`2.0×` excl. / `1.25×` pref.) | `SKIP` unless unlocking a key companion |
| **D (Relics / Fantomon)** | `8` | Dawnium | Relics / Fantomon items | Mostly `SKIP` at list |
| **E (Skills)** | `254` | Dawnium | Core class skills (`1,350 → 405 D` best, `70%` off) | **`BUY IF`** (missing core skill) |
| **F (Cooking)** | `76` | Dawnium | Recipes (`64/96` shop-buyable, `47/96` commission drops) | `SKIP` unless Auction-free unlock needed |

2. **DONE — Cooking & Self-Found Recipes (`recipe_sources`):** `96` recipes total (`64` shop-buyable, `47` commission drops with exact `%`, `1` fixed reward `Wonder Skewers`). Diminishing Boosts (`1–10: 100%`, `11–30: 50%`, `31–50: 20%`, `51+: 5%`) favor breadth over depth.
3. **Companions & Real Gifting (`TbNpcInfo.CanMeetCondition`):** gate Verdantglade (`7`) + Cinder Ridge (`5`) companions by real unlock requirements (`1×` exclusive gift Common, `Lv. 38+` Killian/Qin, `3×` exclusive gift Special); optimize gifting using `2.0×` exclusive / `1.25×` preferred-type multipliers and **Lv. 20 breakpoints** (`+1% DMG` + `+3% TravelNpcBaseRewardAddPercent`).
4. **Guild, Arena, Crucible & Raid / Trading Post Runs:** pull recurring daily/weekly rewards (`crucible_rotation.csv`, Arena daily/season rewards, Guild tokens, Raid drops, and Trading Post ingredient-run F2P Dawnium).
5. **Pet Assist Skills (Combat Only):** wire active pet assist triggers (`pet_model.py` / `battle_sim`) into `sim_account()` for win/loss accuracy (no Power inflation—just real combat clears).
6. **Live Calendar / Festival Events:** clean hook for the `426` `FixedStartDateGroupId` rows (e.g., Christmas `209`, using `Starfrost Crest` event currency—not Dawnium).
7. **Multi-day Validation:** extend to **Day 60+ (`--s-rank`)** across all 6 classes (testing `Aqualis` Expert and `Loong Haven` Champion Day 47+).

---

## 4d. Live Account Checkpoint (Entering Phase 2 — Aqualis Tomorrow) & Rust Port Queue

**Player state snapshot (note for backpack/planner import later):**
- **Era transition:** **Phase 1 done**, **`Aqualis` (`Expert`, Day 12) opens tomorrow**.
- **Phase 1 checklist completed:** extra Daily Dungeon attempts, gear buys, 2h Bed speedup, `2.0×`/`1.25×` companion gifts toward Lv. 20 breakpoints, mixed Auroral Badges spent.
- **Relics owned:** **`25` Sylvan Relics** (Verdantglade) + **`8` Machina Trove Relics** (Cinder Ridge). *(Relic tier guide may need a rethink given multiplicative stacking across fresh pools.)*
- **Current lag to catch up:** Gear at **Lv. `55`** (vs. player Lv. `66`), Skills at **Lv. `53`**.
- **Destiny Fruits (`115`):** **`~170` held** (well above the `20`-fruit **Bingo** reserve for Day 14!).

**Immediate action list for tomorrow (`Aqualis` opening):**
1. **Bank mop-up tools / stamina** to push `Aqualis I` right at reset (`Silver1` income multiplier jumps!).
2. **Pull fresh `Ukiyo Tales` (Aqualis) pool** with new/saved Auroral Badges (avoid chasing duplicates in `Sylvan Relics` where you already hold `25`).
3. **Hold at least `20` of your `170` Destiny Fruits** for Day 14 **Bingo** (`TbTaskInfo 11601`); pop surplus only when keeping a flexible Dawnium buffer for `Merchant A` (`50%`-off Stellatie) or `Merchant E` (`70%`-off missing core skill).
4. **Catch up Gear (`55 → 66+`) & Skill slots (`53 → 66+`)** using **Aqualis drops / melts / Kingdom shop** (don't waste Dawnium on Vault ore or skill slots).

**Captured TODOs before / during Rust Optimizer Port (`M10`):**
- Add **Backpack / inventory import** so the planner spends the player's *actual* held resources (`170` fruits, badges, ore, Sand, Stellatie).
- Add **ROI comparison table + chart** (`scaling_roi.py` → site hub visualization).
- Add **"Fix Your Account" blunt callouts** (e.g., flagging lagging Cart 7 `Basic Treats` Lv. `5` vs `Stone` `32`, gear/skill slot lag, unspent `Stellatie` / `Auroral Badges`, keeping **Wood/Stone** balanced since *every* cart eats them).
- Verify **exact per-level scaling** of `Dawnium` buys (e.g., `8 D` packs), **Pet / Guild shop** optimal spend (e.g., `Stellatie 3×500` first vs. `Hopeful Bud / Cotton Sheep / Dawn Chicken`).
- Revisit **relic tier list** with multiplicative stacking (`4030–4033` + `4100–4104`).
- **Next build step:** inspect `sim_port/rust/Cargo.toml` and build the **rule-free single-objective Rust/WASM optimizer** (Beam Search / A\*).

### Recurring Event Cycle & Bingo Math (`T`, `decoded_event_schedule` + `TbBingoActivity*`)
- **7-day cycle:** `ActivePay` + `ActivePayShop` (Days `7, 14, 21, 28...`).
- **14-day cycle:** `BattlePass` (Days `14, 28, 42...`, `335h`).
- **21-day minigame cycle:** `BingoActivity` (Days `14, 35...`) → `ScratchCard` (Days `21, 42...`) → `Puzzle` (Days `28, 49...`).
- **Bingo (`4×4` = `16` tiles/board):** `4` free daily tickets (`11400+11401+11402` = **`28` tickets / `1.75` boards** free over 7 days). Task `11601` trades **`20` Destiny Fruits → `1` ticket**, capped at **`30` times (`600` fruits max)**.
- **Round bonuses (`RoundAwardDict`):** odd rounds = **`1× Lucky Ticket (112)`**; even rounds = **Orange Cooking dish** (`Classic Takoyaki`, `Lucky Sashimi`, `Victory Feast`, `Crispy Gold`...).
- **Why Board 2 (`80` fruits = `4` tickets) stands out:** finishes the last `4` tiles + final line bonuses (`Stellatie`, `Dawnium ×50`, **`Lucky Ticket`**, **`Covenite`**, `Epic Badges ×5`, `Random Legendary Relic Shard ×5`, `Inspiration Essence`) + Round 2 dish (`Classic Takoyaki`) at ¼ of a board's normal price.

---

## 4e. One planner, in Rust (2026-12-23)

`sim_port\rust\src\planner.rs` is the one progression planner. `planner\walk.rs` plays the map hour by hour (ported from `scripts\planner.py`), `planner\combat.rs` gives Power, relics and fights, `planner\model.rs` loads `sim_port\data\planner_model.json`, written by `scripts\export_planner_model.py`. The top file searches the daily Dawnium choices and keeps the Home Cart optimizer. Result: `planner_run.md`.

**Changed against the Python model:** pet, gear "+" and level caps by rank; five gear slots from Apprentice; promotion items from `TbPlayerSubRankInfo`; off-hand and higher-tier gear on their real curves; ten badges a relic draw; boss gates replaced by the fight model; XP per object from the measured points; commissions, kingdom-coin ore and appearance levels added. The old planner's hand-set Power, income multipliers and stamina yields are gone.

**Resources (added 2026-12-23):** Cart income and upgrades, island kingdom shops, treats, relic levels with sand merging, sand-spending achievements. Still missing: selling, a full shop read, gems, cooking, pet shards, class badges, daily-dungeon grade achievements.

**Parity** (`planner_parity`) uses `legacy_gear` to reproduce the Python gear, and ten times the badges. It covers Power, sheet stats, skills, 67 fights and the relic estimate; the day-by-day walk has no Python twin to compare with.

**Still to do**
- `plan.json` (steps, "how", notices, today list) from the Rust state; `scripts\progression\` still wraps `planner.py`.
- Start from a player's own profile and backpack (the old personal preset was removed).
- The hub's `site\public\wasm\sxs_sim.wasm` is not rebuilt yet. The new build is 5.9 MB (1.1 MB gzipped).
- Gear sets (added 2026-12-23): from Expert the two 2-piece sets with the most Power; a 4-piece set with a modelled effect is tried on fights the pairs do not win. Getting the pieces is assumed.
- Class bonuses (added 2026-12-23): every held class's level stats stack, the current class's percentages apply; Sorcerer features in fights from Elite I. `Build.classes` takes a player's other class levels, but nothing fills it yet.
- Not modelled: gems, titles, Astral Pact, cooking ingredients, playing another class (no fight loadouts for Warrior, Knight, Duelist or Sage lines in the planner).

**Retire once the above is done** (nothing deleted yet): `scripts\planner.py`, `scripts\progression\`, `scripts\test_progression.py`, `scripts\scaling_roi.py` (imports the planner). `export_planner_model.py` still imports `planner.py` for the region data, companion curves and fight schedules, so those move into the exporter first. No JavaScript holds planner logic; the hub's planner page only calls the WASM.

---

## 5. Known gaps and assumptions to carry
- Loot per object and objects per hour: one measurement (A).
- Fight sim uncalibrated; Day-8 power gap (`78.7K` vs `244K`) traced to missing Pets, Relics, 4+4 Skills/Charms, Companion Power, and Quest/Task XP.
- Event dates are by server day from the tables (`116` server-day, `426` fixed-date group); live servers may shift them (A until checked against a real server).
- Primostar formula decoded (`AP001`); divisor scale (`100,000`→`2,600`) to confirm once observed in game.
- Player data comes from the profile; never ask the user for their own progression numbers in chat.

Update 2026-12-23: the day-by-day beam search is replaced by a spending policy searched over 100 days (sim_port/data/planner_policy.json, `plan_opt -- 100 1 search`). Next: give gifts to the companion whose stats matter most for the class.

## Direction agreed 2026-12-23: a milestone plan, not a beam search
Goal (user): be as strong as possible for your level as early as possible, keep a lead over other players (not necessarily at every moment), and prepare for the end of season.
Method: list each unlock day and what it needs; work backwards to what must be saved or bought; spend whatever keeps the lead; compare alternatives only where there is a real choice.
The milestone plan itself is `milestone_plan.md` (2026-12-23).
