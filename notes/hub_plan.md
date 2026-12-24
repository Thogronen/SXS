# Hub plan: the one site where every SXS tool and finding meets

Written 2026-12-20 (session started by the coordinator). Architecture and information design only. No pages built, no visual design (that waits until everything is deciphered).
Marks on every claim: **[E]** existing (seen in the tree today), **[P]** proposed (this plan), **[U]** unknown (not checked or not decided).
Sources read: `CLAUDE.md`, `notes\platform_design.md`, `site\README.md`, `notes\todo_2026-12-20.md`, `notes\requests_2026-12-20.md`, `notes\handoff_2026-12-19.md`, head of `notes\planner_run.md`, sibling hand-overs (flow web, pets), heads of `commissions.md`, `auction_hall.md`, `gran_treasure_hunt.md`, `sim_port\rules\out\tier_list.md`. Not read in full: the big HTML pages (sizes and art use only), `party_design.md`, `region_shop_strategy.md`, `recipes.md`, `item_categories.md`, `progression.md` (existence only).

## 0. Summary
- **[E]** The hub already has a skeleton: `site\` (TypeScript + Vite, static, hash routes, versioned browser profile, worker pool, T/M/A marks) with pages `account`, `relics`, `build` (Technique sets), `inventory`, `skills`. `notes\platform_design.md` fixed audience, hosting, art policy and layers on 2026-12-16.
- **[E]** Around it sit about ten standalone outputs, each built by its own script with its own data embedding: relic page (7.8 MB single file, art inlined), pet page (0.9 MB), world map (0.77 MB), flow web, tier list markdown/JSON, and CSV/markdown analyses for the economy (dishes, Gran's hunt, commissions, auction, shops).
- **[P]** The hub is not a new site. It is `site\` grown into sections, fed by **one data build** (`bundle`) and **one profile**. Standalone pages are folded in one by one; each keeps working until its replacement matches it (the existing `compare_pages.js` pattern).
- **[P]** Economy and analysis findings (markdown + CSV today) become **data-driven "guide" pages** that read the same bundle, not hand-written HTML.

## 1. Inventory

Columns: data in, profile needed, art. "Art" = uses extracted game art (stays local; the hub publishes data and layouts only).

| # | Thing | State | Data inputs | Profile state needed | Game art |
|---|---|---|---|---|---|
| 1 | `site\` shell: `main.ts`, `profile\schema.ts`+`store.ts`, `kit\`, `shell.css` | **[E]** works; phone/Safari/Firefox untested (todo D) | `public\data\manifest.json` pointing at hashed files (relics, search, import, profile, wasm) | owns the profile | icons dir `public\data\icons` **[E]**; keep local |
| 2 | Account page `#/account` | **[E]** overview, stat screen, export/import | profile | level, rank, class, stats | none known **[U]** |
| 3 | Relics `#/relics` (hooks `web\view.js`); also `notes\relic_app.html` single file | **[E]** both exist, compared identical at 15 setups; use old Python/JS fight model, not Rust/WASM (todo D) | `relics.*.json`, relic tiers | relics + stars, level, rank, class stats | **[E]** icons; the single file inlines 1,395 webp images |
| 4 | Technique sets `#/build` | **[E]** Sorcerer line only; 1,820-set search in workers; charm second stage | `search.json` (182 fights, 63 regions) | level, Power, 4 stats, skills, charms | icons only **[U]** |
| 5 | Skills page, inventory page, screenshot importer (`engine\importer.js`) | **[E]** Techniques tab only, 1080x2400 only; other screens need samples | `import.*.json` | writes skills, stats | none; reads user screenshots locally (stay local) |
| 6 | Pet page `notes\pet_app.html` + `web\pet\`, `data\pet_model.json`, `pet_bundle.json` | **[E]** standalone; placement in site undecided; old Herbote numbers until herbote-heal-fix lands | pet model on Rust path | pets (+level), skill set, class stats, region | **[E]** 47 webp inlined |
| 7 | World map `data\entities\world_map.html` (+ ingredient gather node layer) | **[E]** standalone, 0.77 MB, no inlined images found; `data\entities\terrain`, `node_icons`, `icons` hold art | `entities.jsonl`, `map_instances.jsonl`, `region_requirements.csv`, `region_supply.csv`, `ingredient_gather_rules.csv`, `region_win_*.csv` | region progress, rank, level (for open/locked) | map terrain and node icons: art, **[U]** whether embedded or fetched |
| 8 | Resource flow web `notes\flow_web.html` + `flow_web_data.json` | **[E]** 57 nodes, 119+ edges, T/M/A tags; user corrections applied | `scripts\flow_web_data.py` (hand-edited data) | none | none **[E]** |
| 9 | Skill + charm tier list `sim_port\rules\out\tier_list.md/.json` | **[E]** Sorcerer + Mage only, placeholder ranks (3), no compare, no caps (requests 2) | rules engine (Rust/WASM) | skill/charm ranks, class stats, region | none |
| 10 | Rules engine / Rust / WASM (`sim_port`, `sxs_sim.wasm`) | **[E]** wasm in site bundle; Rust build reported broken (`api.rs` vs `game.rs`) by todo A; parity checks exist | tables | n/a | none |
| 11 | Planner (`scripts\planner.py`, `notes\planner_run.md`, `data\planner_regions.json`) | **[E]** 14-day Mage run; sim-player session owns it, still open; uncalibrated | `unlocks.py`, `rating.py`, `entrance_sim.py`, income notes | start state; later the real profile | none |
| 12 | Dishes `data\dish_values.csv` | **[E]** 11+ rows: stat %, ingredient value, value per percent | `shop_value`, recipes | inventory (ingredients) optional | none |
| 13 | Gran's/Grand Treasure Hunt: `scripts\gran_hunt.py`, `gran_hunt_relics.py`, `data\gran_hunt_*.csv` (4 files), `notes\gran_treasure_hunt.md` | **[E]** weekly schedule, chests, relic pick lists; value of rewards in progress (session running) | `TbActivePayInfo` family | relics owned (pick-list value), week | none |
| 14 | Commissions: `data\commission_targets.csv`, `notes\commissions.md`, tables via `q.py` (table name search for "Commission" found nothing; they are `TbTaskInfo` rows with TaskType Delegate) | **[E]** rules, series weights, region gates; strategy open (request 11) | `TbTaskInfo`, `TbGameSettings`, partner tables | partner friendship, regions open | none |
| 15 | Auction Hall / Trading Post `notes\auction_hall.md` | **[E]** map of sections, fees; strategy open (request 8) | `TbAuctionGoodsInfo` (720), `TbTradingPostItemInfo` (313) | inventory, Luminium/Dawnium | none |
| 16 | Shops: `shop_value.md`, `shop_buy_guide.md`, `region_shop_strategy.md`, `shop_wiki.py`, `shop_q.py`, `data\kingdom_offers.csv` | **[E]** notes + scripts; strategy open | `TbShopGoodsInfo` (4,993 rows) etc. | currencies, partner/region state | none |
| 17 | Recipes `notes\recipes.md`, `data\merge_values.csv` | **[E]** "how good" being answered (session running) | `TbItemMergeInfo` etc. | inventory optional | none |
| 18 | Items: `item_categories.md`, `item_flows`, `item_sources/sinks` views, `q.py item` | **[E]** DB views; sorting study (request 9) | `sxs.db` | inventory | icons if shown |
| 19 | Class/stat material: `class_choice.md`, `gear_scaling.md`, `equip_attributes.md`, `equip_suits.md`, `party_design.md` | **[E]** notes; requests 1, 6, 7 not started | tables | stats, gear | none |
| 20 | Battle replay `notes\battle_replay.html`, `sim_port\web` demo | **[E]** standalone | simulator output | none | **[U]** |
| 21 | Unlock gates `data\unlock_gates.csv`, `story_triggers.csv`, `notes\unlock_gates.md` | **[E]** feeds map and planner | tables | level, rank, story/region | none |

Orphans to decide on: `relic_tiers.html` (9.7 MB), `relic_tracker.html`, `shop_value_chart*.svg` **[E]**; whether they fold into relics/shops or retire **[U]**.

**Pattern seen [E]:** every output embeds its own copy of data, has its own build script and its own idea of "the player". Result: five different player inputs (relic page controls, pet page controls, build page settings, planner start state, none for the flow web). This is the main thing the hub fixes.

## 2. Sections and navigation [P]

Navigation is by **what you want to decide**, with the game's own menu names where the game has them (platform_design "Look"). Top level, seven entries (phone: bottom bar or one menu):

1. **Home / Today** [P] - profile summary, upgrade-order top 3, daily checklist (stamina, commissions, dungeons, shop buys, hunt tasks), notices (event ends, week rolls over). Reads everything; owns nothing.
2. **My account** [E partially] - progression page (profile editor), importer, export/backup. Sub-tabs: Overview (level, rank, class, stats, Power) [E], Gear [P], Inventory [E stub], Skills/Charms [E], Relics owned [E], Companions [P], Pets [P], Region progress [P]. The **progression page is the only place numbers are typed**; every other page links "set this on My account" instead of asking.
3. **Map** [P, base E] - world map with region state (open / next / locked), layers: ingredient nodes [E], shops, commission regions, hunt, bosses. Click a region: requirements and gap [E data], recommended Power vs yours, best Technique set for it (from Tier lists), supply and rewards. The platform design's "centre".
4. **Tier lists** [P, base E] - one component, many lists: Skills+charms, Relics, Pets, Gear, Companions, Classes. Shared features requested (request 2): **compare** (pick 2-4 setups side by side), **cap** (show the value at the progression or level cap), why-line per entry, status tag per number. Per-region and per-scenario (packs / bosses / shielded) selectors.
5. **Economy** [P, base E notes] - sub-pages: Resource flow (flow web) [E], Shops and commissions (region shop strategy, partner affinity, series weights) [E notes], Gran's hunt + Auction + Trading Post [E notes], Recipes and dishes [E], Items (sort/browse, sources and sinks) [E views]. Each ends with a "do this" box tied to the profile.
6. **Plan** [P, later] - Planner (day-by-day, strategy compare, watch-only replay) [E script], general upgrade order [U not built], team mode [U blocked on 6 user decisions], optimizer/autoplay last (roadmap).
7. **Data and honesty** [P, base E] - game database (items, skills, monsters, stages), "how sure" page from `facts.md` (T/M/A), changelog per game patch, about.

Why this shape: it keeps the platform_design pages (My account, Map, Today, Resources, Simulator, Database) **[E decision]**, adds Tier lists as its own top level because six lists share one compare/cap component **[P]**, and groups the six economy studies under one entry because they all answer "what do I spend and what do I keep" **[P]**.

Request mapping [P]: 1,6,7 -> Tier lists/Classes + My account; 2 -> Tier lists; 3 -> Economy/Recipes; 4 -> Economy/Hunt; 5 -> Plan (autoplayer, last) ; 8 -> Economy/Auction; 9 -> Economy/Items; 10 -> Tier lists/Pets; 11 -> Economy/Shops and commissions.

## 3. Shared profile schema [P, extends E]

Existing (`site\src\profile\schema.ts`, version checked on import) **[E]**: `character{level,rank,cls}`, `stats`, `relics{id:stars}`, `gear[{item,level}]` (provisional), `inventory{id:count}`, `skills{id:{rank,level}}`, `charms`, `companions{id:n}`, `pets{id:{level}}`, `progress{region}`.

Gaps found against the inventory [P]. Each is a new field or a stricter shape; the schema stays versioned with a migration per bump:
| Needed by | Field | Note |
|---|---|---|
| Map, planner, unlocks | `progress.regionsCleared`, `story` flags, `maps open`, `classLevels` (promotion gates), `blessing/Goddess statues` | planner uses statue count and Bed rate |
| Commissions, shops | `partners{id:{friendship, journals}}`, `shops{rank, bought}` | gates in `commissions.md` need friendship >= 1 |
| Gear tier list | gear per slot with `item`, `+level`, `quality`, `setPieces` | shape provisional today; set bonuses unknown **[U]** |
| Economy pages | `currencies{Rolla,Dawnium,Luminium,...}` (could live in `inventory` by item id 1, 2, 15), `stamina`, `daily state` | prefer reusing `inventory` by item id **[P]** |
| Hunt, auction | `hunt{week, energyBought}`, `auction{booths}` | low priority, optional |
| Pets, companions | `pets{level, skillSetId, aptitude}`, `companions{affinity, gifts}` | pet page's own settings must move here |
| Per-page settings | `settings.<page>` (harsh mode, loadout swap, scenario) | today `sxs-build-settings` is a separate key **[E]**; fold in |
| Provenance | every field gets `source: typed | import | assumed` and an optional `asOf` date | drives T/M/A display and "you haven't set this" |

Rules [P]:
- A page declares the profile fields it reads (a `needs` list). The shell shows "missing: partners, shops" instead of silently using a default, and offers neutral defaults labelled **assumed** so every page still works for a visitor with no profile.
- The user never gets asked for numbers in chat or in a one-off form; every page links to the progression page (memory: no-personal-progression-asks).
- Multiple profiles (main account, alt, "what-if") are one local list; "what-if" copies a profile and changes one field. **[P]** Not in the design today **[U]**.
- Export stays JSON (versioned) with local backup; account stats and screenshots are never committed (CLAUDE.md, handoff 1) **[E rule]**.

## 4. Shared data layer [P]

**Today [E]:** `site_data.py` writes hashed files into `site\public\data` for relics, search, import, profile, wasm; `engine\data\game.json` and `search.json` for the engine; `web\`/`notes\*.html` scripts embed their own data; CSVs under `data\` are read by scripts only.

**Proposal: one build command, one manifest, many slices.**
1. `python scripts\build_db.py` (DB, existing) -> **hub build** `python scripts\hub_data.py` [P, an extension of `site_data.py`] which reads only `sxs.db` and the existing analysis CSVs and writes `site\public\data\` slices with content hashes plus `manifest.json` [E mechanism].
2. Slices (each versioned, each carries `game_version`, `built_at`, T/M/A tag per figure) [P]:
   - `names` (in-game names, from `game_names.csv`; ids -> English) and `items` (id, name, quality, icon key)
   - `regions` (map, requirements, supply, gates, win tables, node layers)
   - `economy` (shops, offers, commissions series, hunt schedule, auction/trading rules, dish/recipe values, flow graph)
   - `tiers` (skills/charms, relics, pets, gear; per scenario and region; with rank tables so the page can compute the cap)
   - `engine` (wasm + `search.json` and fight data)
   - `facts` (parsed `facts.md` index with status)
   - `planner` (planner regions, income constants)
3. **Contract:** a slice is plain JSON with a `schema` number; pages never read `data\*.csv` or the DB; scripts that today write CSVs keep doing so, and `hub_data.py` is the only reader of them. A CSV becomes part of the hub by being added to `hub_data.py`'s list, not by a page reading it.
4. **Art rule [P, from handoff 1 and platform design]:** art is referenced by key (`icon:relic/123`) and resolved by a local asset folder, never embedded in slices or in committed files. The published site contains data and layouts only; a local build merges the art folder. Pages must render a neutral placeholder when art is missing. Today `relic_app.html` and `pet_app.html` inline webp, so they cannot be published as-is **[E, consequence]**. Whether the user publishes art at all is a decision (section 7, D4).
5. **Parity checks:** each page ported into the hub gets a compare script to its standalone version (existing `compare_pages.js` pattern) and the engine keeps `compare_search.mjs`/Rust parity **[E]**. New table => Rust engine too (memory: rust-engine-new-tables).
6. **Freshness [P]:** manifest records game patch and build date; hub shows "data from patch X". A game update runs rebuild -> `update_diff` (sim_port\rules\out\update_diff.md exists **[E]**) -> publish.

## 5. Build order [P]

Order follows the user's roadmap (tier lists first, optimizer last) and the dependency of everything on profile + data.

1. **Foundation (shared)**: freeze profile schema v2 (section 3 gaps), write `hub_data.py` manifest and slice contract, add `needs` declarations and the missing-field notice, fold per-page settings into the profile. Smallest useful: no new page.
2. **Progression page** (My account): the one place numbers are typed. Needed before any "for you" result is real. Reuses the importer for what it can read.
3. **Tier lists as one component**: port Skills+charms (placeholder ranks flagged), then Relics (already in site), Pets, Gear; add compare, cap and per-region/scenario selectors. Skills list waits on the checks in todo C1 (complete? real ranks, Sage/Warrior, per-region).
4. **Map** with layers: take `world_map.html`, move its data into slices, add profile state (open/next/locked), link regions to Tier list results.
5. **Economy pages**, in this order by how done the data is: Resource flow, Shops and commissions, Hunt/Auction, Recipes/Dishes, Items. Each page is mostly a table/chart over a slice; low engine cost.
6. **Today + Home**: composed from sections already built.
7. **Plan**: planner, upgrade order, then team mode (blocked on user decisions), optimizer/autoplay last.
8. **Design pass**: visual identity, phone layout, accessibility, after everything is deciphered (as the user said). Kit already neutral enough to restyle **[U]**.

Parallelism [P]: step 3 sub-lists and step 5 pages are independent once step 1 is done; each page is a module plus a slice, so sessions do not touch the same files (rule: two writers never touch the same files). Step 1 is the only serial gate.

## 6. Risks and unknowns
- **[E]** Old Python/JS fight model still behind relics page and site; Rust/WASM build reported broken (`api.rs` vs `game.rs`). Hub tier lists must come from one engine; switching is gated on parity and the user's chat confirmation (handoff 1).
- **[E]** Fight model unverified against the real game; every simulated number carries a "simulated, not verified" tag in the hub.
- **[E]** Importer: 1080x2400 only, Techniques tab only; pets, companions, inventory, gear screens need sample screenshots from the user.
- **[U]** Real size of the final site: the relic page alone is 7.8 MB with art; without art unknown. Mobile performance of 8-16 workers: not timed on a phone.
- **[U]** Whether `world_map.html` terrain/node art is embedded or loaded (grep found no inline images) - check before publishing.
- **[U]** Team mode, Fantasia Ascent and companions/affection models do not exist yet; their sections are placeholders.
- **[E]** Git: first commit still holds raw dumps; canopy auto-commits. Hub publishing must come from a clean export (see D4).
- **[E]** Hand-written notes (flow web data, shop notes) contain user-measured numbers; the hub must keep their tags and not restate them as table facts.

## 7. Decisions for the user (short; recommendation first)

**D1. How are existing standalone pages handled?**
 a. Fold each into the hub, keep the old file until a compare check passes, then retire it **(recommended)**.
 b. Keep standalone files as they are and link to them from the hub.
 c. Rebuild everything from scratch after deciphering.

**D2. Top-level navigation (section 2).**
 a. Seven entries: Home, My account, Map, Tier lists, Economy, Plan, Data **(recommended)**.
 b. Follow the game's own menus only (Bag, Skills, Map, Shop...), with analysis nested inside.
 c. Flat list of tools (one page per tool).

**D3. Profile shape.**
 a. Single versioned profile in the browser plus named "what-if" copies, export/import JSON **(recommended)**.
 b. Single profile only.
 c. Optional account/server sync (breaks "no server, no accounts" in platform_design).

**D4. Publishing and art (the main gating decision).**
 a. Publish data and layouts only; art stays local; the public site shows names and neutral placeholders **(recommended, matches handoff 1)**.
 b. Publish with art, as decided for the planning tools in platform_design (icons, portraits, map). Needs the user's explicit confirmation and a repo check, since handoff 1 says nothing from the game itself goes in git (icons allowed there).
 c. Local-only hub, never published.

**D5. When do the economy pages (recipes, hunt, auction, shops, commissions) become hub pages?**
 a. After the tier-list component and progression page (build order 3 -> 5), so they can use the profile **(recommended)**.
 b. Now, as static read-only pages, retrofit the profile later.

**D6. Tier list skills before or after the real skill import?** (open since 2026-12-19)
 a. Import first, so ranks are real; ship the tier list with placeholders clearly marked until then **(recommended)**.
 b. Ship tier list with placeholders (rank 3) and no import dependency.

**D7. Where do pets sit?**
 a. Inside Tier lists (as the Pets list), with pet settings in My account **(recommended)**.
 b. Own top-level page, as the pet session suggested.

**D8. Planner/autoplayer exposure.**
 a. Watch-only plan and replay, no controls, never connects to the game **(recommended, platform_design)**.
 b. Hide until verified against real progress.

**D9. Orphan files** (`relic_tiers.html`, `relic_tracker.html`, `shop_value_chart*.svg`, `battle_replay.html`): fold into relics/shops/plan or retire, or keep? Recommended: fold what has unique content, ask before deleting anything.

## 8. What I did not do
No pages, no data builds, no code or schema edits. Inventory is from file listings and note heads; I did not run the pages or the compare scripts, so "works" statements are copied from `site\README.md` and the handoff notes. Table names for commissions were not located as `Commission*` tables (they are `TbTaskInfo` Delegate rows per `commissions.md`); `q.py tables` has no case-insensitive flag.

## 9. Home page: the character screen as the hub (added after the user's screenshot, 2026-12-20)
Direction from the user: the main page mirrors the game's Character screen with the profile as the centre; other things are links; each tier list gets its own layout; the page also shows a short checklist for today and the status. Open to a different design. **[P]** unless marked.

**What the game screen has [E, from the user's screenshot, kept local, not committed]:** name, level, Power at top left; two currencies top right; class emblem; the character with five equipped pieces around it (each shows its "+" level); the pet; three buttons under it (Skill, Class, Fantomon); level bar with XP and the rank badge (Level 57/60, Elite II); a four-stat strip (ATK, DEF, HP, SPD); a five-tab bottom bar.

**Mapping to the hub [P]**
| Game element | Hub element | Reads |
|---|---|---|
| Name, level, Power, currencies | Header strip | `character`, `stats.Power`, currencies |
| Character + five slots with "+" | Gear ring: five slots, each links to the gear list and shows "next upgrade cost and gain" | `gear` |
| Pet beside the character | Pet chip, links to the pet list | `pets` |
| Skill / Class / Fantomon buttons | Links to skill+charm list, class page, pet list | `skills`, `charms`, `cls` |
| Level bar and rank badge | Level bar with "days to cap" from the planner | `character`, planner |
| Four stats | Stat strip with breakpoint marks (request 1, 7) | `stats` |
| Bottom tab bar | Section bar (see below) | none |
| (not in game) | Today checklist and "do next" card | everything |

**Layout ideas (three, pick or mix)**
- **A. Game-faithful:** character in the middle, gear ring, stat strip below, Today checklist as a card under the stats, section bar at the bottom. Phone first. Closest to what players know. Risk: little room for the checklist.
- **B. Two zones:** top half is the character panel (as A, smaller); bottom half is "Today" (checklist) with a second card "Next upgrade" (top item of the general upgrade order). On desktop the zones sit side by side.
- **C. Dashboard of chips:** the character is a small header; below it a grid of status chips (stamina, commissions waiting, hunt energy, shop refresh, event ends in N days), each one a link. Best for the checklist, least like the game.
Recommended: **B**, because the checklist is the daily reason to open the page and the character panel is the identity.

**Today checklist ideas [P] (items need the data named; the user never types numbers in chat)**
1. Stamina: spend it down before it caps (300 cap, 5 an hour, T) and say how many hours until full.
2. Commissions: orders waiting (4 a day, hold 10, T); take them before the 10 cap wastes new ones.
3. Daily dungeon, bed/prayer, free shop buys.
4. Gran's hunt: this week's tasks done (240 energy a day, T) and days left in the week.
5. Auction/Trading Post: nothing unless there is a deliberate reason (from the strategy page).
6. "Next upgrade" and "wait or push" from the planner.
7. Events ending soon (from the data's schedule).
Each item can be ticked; ticks reset at the server's daily reset (time zone **[U]**). Checklist state lives in the profile as `today{date, done[]}`.

**Bottom section bar ideas** (the game uses five tabs; the hub has seven sections, so)
- Five tabs on phones: Home, Map, Tier lists, Economy, More (Plan, Data, My account). Desktop shows all seven.
- Or tabs per game menu: Character, Skills, Map, Shop, Guide.

**Each tier list gets its own layout [P]:** the shared parts are only the shell, compare, cap and status tags; the list body is per type. Starting points: skills/charms = loadout rows with four slots per scenario; relics = grid by tier with star count; pets = cards with skill numbers; gear = slot ring with upgrade steps; companions = affinity ladder per partner. Design them when each list's data is final.

**Decisions this adds**
- **H1. Layout:** A, B (recommended) or C.
- **H2. Bottom bar:** five tabs with a "More" tab (recommended) or all seven.
- **H3. Does the home page show the character art?** The game's character and gear icons are art, which stays local (D4). Recommended: the character figure is an optional local-only layer; the published page shows a neutral emblem and slot frames with the "+" numbers, so the layout works either way.
- **H4. Which checklist items first?** Recommended: stamina, commissions, hunt, next upgrade (the four with table-backed numbers), others later.

## 10. Home page, second pass (2026-12-21, after the user's reply)
**User decisions recorded:** (1) game sprites (character figure, gear icons) are public and may be used on the hub; this replaces the "art stays local" assumption in D4 and H3 for sprites, so the published site may carry them. Keep it to the sprites the hub shows, not raw dumps or binaries (handoff rule: no raw game dumps in git). (2) The checklist comes from the engine; visual design waits until the engine is done, a rough draft now. (3) Event tasks that overlap daily tasks are merged into one row (take the larger count, show both sources as small tags). (4) Checklist is either collapsible or open with ticks; both offered below.

**Commission count, corrected [E, `notes\commissions.md`]:** 4 new orders a day, handed out at 08:00, 12:00, 16:00 and 20:00 server time. 10 is the most orders you can hold unfinished at once; at 10, new ones are not accepted, so unfinished orders can make you miss new ones. It is not a daily limit. My earlier "10 orders waiting" wording was imprecise. Whether each refresh time gives exactly one order is **[U]**.

**Stat breakpoints [P, not started]:** yes, still needed (requests 1, 6, 7). The stat strip shows each stat with its next breakpoint once the class/stat study exists; until then the strip shows plain numbers. Placeholder only.

**Is a one-to-one copy good UX? [P]** Not wholly. What works: the character with five slots (instantly readable, doubles as the edit surface), level bar, stat strip, three shortcut buttons. What does not: the bottom tab bar (the hub has more sections and desktop width), the empty sky and ground, and a checklist that has to fit under the stats. Recommendation: keep the character-and-slots panel as the identity block, add the checklist beside it (desktop) or directly under it (phone), and use a section bar that scales (5 tabs plus More on phone).

**Entering your own data [P]**
1. **Edit where you see it.** Tap level, rank, a gear slot's "+", a stat, the pet on the home page to change it. The game screen shows exactly the fields most pages need, so the home page doubles as the quick-entry form.
2. **Progression page** for everything the game screen does not show: skills and charms with ranks, relics with stars, companions, partners' friendship, region progress, inventory, currencies. Sections mirror the game's menus.
3. **Screenshot import** fills the same fields (already works for the Skill tab at 1080x2400; gear, pets, partners, inventory need sample screenshots). Imported values show a "read from screenshot" tag and stay editable.
4. Every field carries `typed / imported / assumed` and a date. Fields never set show as "assumed (default)" in grey, and a small "N fields not set" badge links to the progression page. Pages work with defaults.
5. Everything stays in the browser, with export/import and backup. Nothing is sent anywhere.

**Checklist presentation [P]**
- Default: open, grouped (Daily, Event, Weekly), done items drop to a folded "Done" line. A header collapses the whole card for people who do not want it.
- Merged rows: "Spend 1 wish: daily 1, event needs 3 -> shown once as 3, tags Daily Event". Same for any overlapping task.
- Events get their own group only while an event runs, with days left.
- Each row: what to do, how many, why now (from the engine), and a link to the page that explains it. Rows the engine ranks as pointless ("skip today: wait is better") are shown, not hidden.
- Ticks and the day's engine result are stored in `profile.today{date, done[]}`. Day rollover uses server time [U: time zone].

**Rough draft of the home page (wireframe, not a design) [P]**
```
+--------------------------------------------------------------+
| [portrait] Name  Lv 57   Power 187K        Rolla  Dawnium     |
+----------------------------------+---------------------------+
|  Sorcerer                        |  TODAY            [fold]  |
|        [staff +55]   [helm +50]  |  Daily                    |
|        [book  +51]   [body +50]  |   [ ] Spend stamina 240   |
|          (character)  [boots+50] |   [ ] Commissions  4 open |
|            + pet                 |   [ ] Daily dungeon       |
|  [Skill] [Class] [Fantomon]      |  Event: <name> 4d left    |
|                                  |   [ ] Wishes x3 (Daily+Ev)|
|  Level 57/60  Elite II  8.5K/38K |  Weekly                   |
|  ATK 12.6K DEF 8.51K HP 50.6K    |   [ ] Hunt tasks 3/7      |
|  SPD 9.65K  (breakpoints: later) |  Done (3)  v              |
+----------------------------------+---------------------------+
|  NEXT UPGRADE: <engine's top pick>   cost / gain / wait?      |
+--------------------------------------------------------------+
|  Home | Map | Tier lists | Economy | More                     |
+--------------------------------------------------------------+
```
Phone: the two columns stack, Today first or second (open question H5).

**Open items for the user (short)**
- H1 layout: B was my pick; the wireframe above is B.
- H5: on phone, Today above the character (recommended: yes, it is the daily reason to open the page) or below.
- H6: checklist open with fold-away Done (recommended) vs fully collapsed by default.
- D4 art: update to "publish sprites the hub shows; no raw dumps" (the user's call, recorded above).
