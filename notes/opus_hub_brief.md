# SxS Unified Hub — Handoff Brief for Opus

**Date:** 2026-12-21  
**Project root:** `c:\Github\SXS`  
**Live local dev server:** `http://localhost:5173/` (`site/`, Vite + TypeScript, static deploy ready)

---

## 1. Current State (Already Built & Verified)

### Reusable Design System (`site/src/kit/`)
Zero extra npm dependencies; uses light/dark CSS variables and `ds-*` classes to avoid collisions with legacy `web/style.css`.
- `tokens.css` — surfaces, tier scale (`SSS`–`D`), quality borders (`Blue`–`Rainbow`), certainty badge colors (`T`/`M`/`A`), spacing & radii.
- `components.css` — mobile-responsive (`<640px`), `12px` minimum font, horizontal scroll on chips/tables.
- `index.ts` exports: `el`, `SURE`, `mark`, `chipRow`, `subViewTabs`, `sectionCard`, `infoPill`, `entityCard`, `tierBoard`, `lineupGrid`, `detailDrawer`, `dataTable`, `emptyState`, `contextBar`.

### Unified Site Shell (`site/`)
- **Top nav (`site/index.html` & `site/src/main.ts`):** `Relics` (`#/relics`), `Pets` (`#/pets`), `Techniques` (`#/build`), `My account` (`#/account`), `Skills` (`#/skills`) + hidden `#/inventory` + footer with `T`/`M`/`A` key.
- **Shared state (`site/src/profile/`):** `ProfileStore` (`localStorage`, JSON import/export) holds `character`, `stats`, `relics`, `gear`, `inventory`, `skills`, `charms`, `companions`, `pets`, `progress`.
- **Pets page (`#/pets`):** First reference page built completely on `site/src/kit/` (`site/src/pages/pets.ts`), fed by `scripts/site_pet_data.py` → `site/public/data/pets.8d1a7872eb.json` (`94.6 KB`: `20` pets, `224` scenario rows, `20` fallback rows). Syncs owned pets directly to `ProfileStore` (`profile.pets`).
- **Last verification:** `npm run typecheck` (0 errors), `npm test` (`profile: all checks pass`), `npm run build` (`vite build` succeeded in `13.23s`).

### Existing Data Ready in `data/` & `sim_port/data/`
- **Classes & targets:** `data/class_region_tiers.csv`, `data/stage_stat_targets.csv` (`40` rows), `data/stat_skill_thresholds.csv` (`61` rows), `sim_port/data/scenarios_config.json` (8 islands, 4 modes, 7 official class kits). Legacy standalone page: `notes/class_tier_app.html`.
- **Relics:** `site/public/data/relic_values.a8bb8ecaa3.json` (`1.72 MB`), `scripts/relic_values.py` (includes `lookahead_copy_values` and `score_to_stamina`).
- **Gear & sets:** `data/equip_suit_skills.csv` (`63` rows), `data/gear_resonance.csv` (`240` rows), `sim_port/data/gear_curves.json`, `sim_port/rust/src/gear.rs` (`calc_piece_stat`, `calc_resonance`, `upgrade_cost`).
- **Cooking / Dish tracker:** `data/dish_values.csv` (`66` Prop dishes), `data/recipe_sources.csv` (`96` recipes), `notes/recipes.md`. Verified (`WM002`, `CookingEffectInfoUIProp.cs`, `CookingPropEffectFullDialog.cs`):
  - Per-dish falloff (`TbCookingPropEffectFullInfo`): `1–10 = 100%`, `11–30 = 50%`, `31–50 = 20%`, `51+ = 5%` (no hard cap).
  - Applies to **base character stats only** (`BaseX%`), summed as the `dish` bucket in Stats → Details.
  - Exact eaten count appears in-game inside **Diminishing Boosts** → **Rules** line 3 (`Dish Used: {0}`).
- **Market & Auction Guide (plain-English worth-it rules + 330-row table):** `notes/market_guide.md`, `data/market_guide_table.csv` → `decoded_market_guide_table` (`scripts/export_market_guide_table.py`)
- **Hub tables (new, `scripts/export_hub_tables.py` → `sim_port/data/hub_tables.json`):**
  - `data/crucible_rotation.csv` (`87` rows) → `decoded_crucible_rotation`
  - `data/mopup_realms.csv` (`17` rows) → `decoded_mopup_realms`
  - `data/market_catalog.csv` (`267` non-obsolete Trading Post rows + 20-shard recycle net & `TbEquipInfo` roll weights) → `decoded_market_catalog`
  - `data/home_furniture.csv` (`13` Home furniture stations) → `decoded_home_furniture`
- **Wishes & Gachas:** `notes/wish_drop_tables.md`, plus `TbGachaPityProbabilityInfo` (see Section 3 below for Aeonic Gacha status).

---

## 2. Target Hub Navigation (Clean, Non-Duplicated)

| Top Nav Tab | Status | Contents |
|---|---|---|
| **Classes** (`#/classes`) | Next | Sub-view 1: **7 promoted class kits** (across 4 promoted classes: Sorcerer ×2, Sage ×3, Duelist, Knight) × 4 modes · Sub-view 2: Stage-by-stage stat breakpoints & "when to drop stat skills" |
| **Relics** (`#/relics`) | Live *(legacy `web/view.js`)* | Relic tier list, set bonuses, best-in-slot per element (**not on `site/src/kit/` yet** — migrate styling later) |
| **Pets** (`#/pets`) | **Live on `kit/`** | Sub-view 1: Tier list & 4-slot lineup · Sub-view 2: Unlocks, Mythic rotation (`S2/S3/S4 D45`) & investment |
| **Gear** (`#/gear`) | Planned | Sub-view 1: 64 equipment sets (2pc/4pc) · Sub-view 2: Upgrade priority & "Keep up with EXP level" ROI calculator |
| **Skills** (`#/skills`) | Merge `#/build` | Sub-view 1: Owned skills & ranks · Sub-view 2: Technique + Charm loadout optimizer & screenshot importer |
| **Map & Dishes** (`#/map`) | Planned | World/island map progress + Dish tracker (`UseTimes` per dish, `100/50/20/5%` bracket, best next dish per `+1%` base cost) |
| **Wishes & Gachas** (`#/gacha`) | Planned | Skill wish sims (`Stellatie` / `Covenite`), Friendship/other gachas, and **Aeonic Gacha** (odds + pull-vs-save strategy) |
| **Account** (`#/account`) | Merge `#/inventory` | Stats, level, inventory, JSON import/export, reset local data |

### Shared Context Rule
Lift **Island (`1–8`), Class (all 6), Mode (`Packs`, `Bosses`, `Events_DPS`, `PvP_Arena`)**, and **Owned items** into one shared state in `site/src/main.ts` / `ProfileStore` so switching tabs never resets the user's setup.

### Baseline vs. Personalized Tier List Rule (Verified Finding)
- Real accounts skew heavily on random stats (e.g., `Megane` Lv. 66: `Wind 952`, `Fire 864`, `Elemental Mastery 2,000`, `Crit Rate 1.6%`), and **4+4 Technique × Charm synergy** dramatically shifts rankings vs. solo skill tests (e.g., dropping `Stonechief Summon` from `#2` solo to `#6` inside a full Charm-synergy loadout, and splitting `1v1` ST vs. `1v2` AoE cleave).
- **UI pattern for every tier page:** Default to a **neutral baseline** with a clear banner: *"Baseline estimate — enter your stats (or import screenshots) in My Account to personalize."* Use **20+ RNG seeds** whenever proc Charms (`Raging Wildfire`, etc.) are simulated.

---

## 3. Aeonic Gacha Odds Status (Table-Verified)

**What IS already in `data/sxs.db` (`TbGachaPityProbabilityInfo`, divide `PityProbability` by `10000` for %):**

| GachaType | Whole Treasure Odds | Shard Odds |
|---|---|---|
| `BlueTreasure` *(item 301)* | Blue `12.46%` · Purple `1.00%` · Orange `0.12%` | Blue `73.55%` · Purple `11.03%` · Orange `1.84%` |
| `PurpleTreasure` *(item 302)* | Purple `12.46%` · Orange `1.00%` · Gold `0.12%` | Purple `69.87%` · Orange `13.79%` · Gold `2.76%` |
| `OrangeTreasure` *(item 303)* | Orange `16.63%` · Gold `1.09%` | Orange `68.09%` · Gold `14.19%` |
| `GoldTreasure` *(item 304)* | Gold `18.68%` | Gold `81.32%` |
| `Fire/Water/Wind/Light/DarkTreasure` *(item 311)* | Purple `79.11%` · Orange `16.63%` · Gold `4.26%` | — |

- Pools: `TbTreasureGachaInfo` (`17` country pools across 8 islands).
- Set bonuses: `TbTreasureSuitInfo` (`4`-relic sets with `FullCollected` / `FullThreeStar` / `FullMaxStar` bonuses).

**What IS now built for Opus (ready to wire into `#/gacha`):**
- Pure-math EV engine: `scripts/aeonic_gacha_engine.py`
- `data/aeonic_gacha_pools.csv` + `decoded_aeonic_gacha_pools` (`17` pools: Islands 1–3 have `70` relics / `15` sets / `0` Gold sets; Loong Haven `41` has `80` / `17` / `2` Gold; Pools `42`–`83` have `80` relics / `20` sets / `5` Gold sets each)
- `data/aeonic_gacha_strategy.csv` + `decoded_aeonic_gacha_strategy` (`204` rows: pool × badge tier × `0%`/`50%`/`75%` owned)
- `sim_port/data/aeonic_gacha.json` — clean JSON bundle containing `badge_probs`, all 17 pools, relic IDs, set counts, and avg/total set scores for `#/gacha` UI.
- Key pull-vs-save finding: `BlueTreasure` / `PurpleTreasure` yield `0.1358` new whole relics/pull at `0%` owned, `0.0679` at `50%`, and `0.034` at `75%` (`2×–4×` better in a fresh next-region pool once core sets are done).

**Still needed on the UI side (for Opus):**
- Wire `sim_port/data/aeonic_gacha.json` into `#/gacha` so players see live pull-vs-save guidance against their owned relics in `ProfileStore` (`profile.relics`).

---

## 4. Prioritized Work Order for Opus
1. **Shared global context state** (`Island / Class / Mode`) in `site/src/main.ts` so all tabs stay in sync.
2. **Build `#/classes` (`site/src/pages/classes.ts`)** on `site/src/kit/` using `class_region_tiers.csv`, `stage_stat_targets.csv`, and `stat_skill_thresholds.csv`.
3. **Merge `#/build` → `#/skills` and `#/inventory` → `#/account`** to streamline the top nav.
4. **Build `#/gear`** (64 equipment sets + `gear.rs` upgrade-vs-EXP ROI calculator).
5. **Build `#/map` (Map + Dish Tracker)** using `dish_values.csv`, `recipe_sources.csv`, and `localStorage` per-dish `UseTimes`.
6. **Build `#/gacha` (Wishes & Gachas)** including **Aeonic Gacha** odds, pool browser (`TbTreasureGachaInfo`), and pull-vs-save simulator.
7. **Archive redundant standalone HTMLs** in `notes/` (`relic_tiers.html`, `relic_tracker.html`, `relic_app.html`, and eventually `pet_app.html` / `class_tier_app.html`).

---

## 5. Airship Market & Luminium Arbitrage Rules (Table-Verified + 1:1 Convert)
- **Auction timer (user-corrected 2026-12-21):** **5 hours flat — does NOT refresh on bids.** Reminders should prompt checking every 5 hours.
- **Universal 1:1 Luminium → Dawnium baseline (user-confirmed):** Buying junk auction gear to recycle (`20` shards) beats converting 1:1 **only when** `bid < 1.8 × shard_price_per_10` (at `10%` tax; `1.6 ×` at `20%`). At minimum `100` Lum bid, shards must sell for `≥ 56 / 10`.
- **Example break-evens (`10%` tax):** `100/10` → `180` Lum max · `250/10` → `450` Lum max · `300/10` (Mythic cap) → `540` Lum max · `500/10` (Divine cap) → `900` Lum max.
- **Must sell before ranking up:** All `CommonEquipPiece` shard rows carry `RankLimitOp = "="`.
- **Gear roll odds (`TbEquipInfo.AttributeTypeWeights`, sum `1,000`):** Mythic `Normal 95.5% / MultipleProp 2.2% / SpecialProp 1.6% / PassiveSkill 0.7%`; Divine `Normal 95.0% / MultipleProp 2.4% / SpecialProp 1.8% / PassiveSkill 0.8%`.

---

## 6. Repo Constraints to Respect
- Read DB via `python scripts/q.py ...`; export any new decoded tables to `data/*.csv` **and** `decoded_*` tables in `data/sxs.db`.
- Do not modify `build_db.py`, `strategy_tables.py`, or existing Luban tables/views.
- Use in-game English names (`Verdantglade`..`Aeperis`, `Apprentice`..`Ethereal`, `Rare`..`Chroma`).
- Keep user profiles 100% browser-local (no server/auth) and mark every figure `T` (table), `M` (model/measured), or `A` (assumed).
- Windows PowerShell 5.1 shell (use `;`, never `&&` or `||`).
- Keep `site/public/data/` local until extracted art publishing is approved.

---

## 7. Extracted Assets & Live Manifest Inventory (Verified on Disk)
- **`site/public/data/manifest.json`:** `relics.e830c05913.json`, `sxs_sim.01eae00f2a.wasm`, `search.ff9ab5fdba.json`, `import.2b8423b7c6.json`, `profile.848dae9489.json`, `relic_values.a8bb8ecaa3.json`, `pets.8d1a7872eb.json`.
- **Icons (`data/icons/`):** `classes` (`30`), `companions` (`158`), `elements` (`7`), `equipment` (`1,223`), `items` (`12,243`), `minimap` (`204`), `monsters` (`440`), `relics` (`1,399`), **`home` (`470` — Airship, Gashapon, Phone, Cart, Trees, Furniture Atlas, Home UI, seasonal themes)**.
- **Sample real profile ready for testing:** `data/megane_lv66_profile.json` (`Megane`, Lv. `66`, `244K` Power, Sorcerer `Shushi`, full General + Affinity/Aegis stats).
- **Rules JSON (`sim_port/rules/out/rules_all.json`):** `142` skills (all `11` player summons included) and `91` Charms (including `10561 Flaming Path` — all `18/18` Sorcerer Charms covered).
- **World / Entities (`data/entities/`):** `icons` (`1,621`), `node_icons` (`36`), `terrain` (`21`).
- **Still in `apk_pull/split_UnityDataAssetPack.apk` (only if adding literal animated scenes):** Home scene backdrop layout & character walk/idle animation frames.
- **Note for Opus:** All Home furniture sprites (`470` files!), Map icons, terrain, minimaps, items, gear, relics, pets, companions, and monsters are **already extracted and ready to use**.
