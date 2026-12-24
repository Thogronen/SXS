# Python inventory (stream D, 2026-12-23)

446 Python files, 49295 lines in the project (`data\`, `apk_pull\`, build folders not scanned).

| Class | Files | Lines |
|---|---|---|
| Live | 143 | 24827 |
| Reference | 34 | 1293 |
| Design, extraction, capture (user decides) | 111 | 11231 |
| One-off | 158 | 11944 |

How it was judged: imports, file-name mentions, the build entry points and READMEs, read statically. Nothing was run, so "live" for a manual script means its output is used, not that it still works.

## Update 2026-12-23: the planner model is built by Rust

`sim_port\builder` now writes `planner_model.json` in `public_build` and `update_game` (3 to 4 s against about 80 s).
The planner step still needs Python for:

| Need | Script |
|---|---|
| Parity reference `planner_ref.json` and the region cache the release mirror reads | `export_planner_model.py --ref-only` (imports `planner`, `unlocks`, `rating`, `entrance_sim`, `battle_sim`) |
| Inputs the builder reads | `level_props.csv`, game names and strings, `affinity_partners.csv`, `kingdom_offers.csv`, `data\entities\*`, map files (the decode table below) |
| Other planner data | `export_planner_tables`, `export_equip_suits_json`, `export_relic_pulls` |
| Release step itself | `public_build`, `release_gate`, `build_db`, wiki and paid shop exporters |

## Findings that change the plan

| Finding | Effect |
|---|---|
| `update_game` does not rebuild `level_props.csv`, `resolved_keys.json`, `data\entities\*`, `kingdom_offers.csv`, `cart_priority.csv` | "An old and a new patch both build" (Phase 2) fails until the builder makes these itself |
| `level_props.csv` comes from `levelprop.py`, which reads an extracted file whose name is hard-coded | Port it early and locate the asset by name, not by hash |
| Scripts such as `levelprop`, `keys`, `final_text` look like scratch but built core files | Do not bulk-delete short-named scripts |
| `tsearch.rs` exists but the WASM API has no search op | The site still runs `engine\search.js` |
| No writer found for `site\public\data\market_guide.json`, `recipe_values.json`, `notes\relics_all.csv` | Hand-made or lost generator; give them a source |
| `.claude\launch.json` serves folders with `python -m http.server` | Replace with a small server before Python goes |

## Port order

| # | Step | Why here |
|---|---|---|
| 1 | Planner model builder (stream A) with its imports, `export_planner_tables`, `export_equip_suits_json` | Running now |
| 2 | Its hidden inputs: `levelprop`, text keys, entity decode, shop chain, `cart_priority`, `dump_equip_suits` | Without them step 1 still needs Python |
| 3 | `build_db` chain, `game_names`, `q`, `diff_db`; CSV exports as SQL | Everything else reads `sxs.db`; needs the SQLite decision |
| 4 | `update_game` (manifest, bundle text assets, AES) | Then a patch needs no Python |
| 5 | `release_gate`, `public_build`, wiki, paid shop, site data writers | Run both gates side by side until identical |
| 6 | Engine and page data: `engine_export`, `search_export`, `relic_values` chain, pet chain, rules extractor, grid model data | Largest block; parity recordings become Rust tests here |
| 7 | Add `search` to the WASM API, point the site at it, then remove the duplicated JS | Needs step 6 data |
| 8 | Screenshot reader in Rust/WASM | Independent; do when the screen reader work resumes |
| 9 | Delete reference and one-off scripts (user's yes) | Last |

## Blockers: what does not easily become Rust/WASM

| Part | Problem | Options |
|---|---|---|
| SQLite (`build_db`, exporters, `q`) | The crate has no dependencies; Rust has no built-in SQLite | a) approve `rusqlite` (download) b) call Windows' `winsqlite3.dll` directly, no download c) replace the db with own files and lose ad-hoc SQL. **User decides** |
| Update chain: Unity bundles, LZ4, msgpack, xxhash, AES | Python uses packages | Text assets, LZ4, msgpack, xxhash are small to write; AES via a crate (download) or the Windows crypto API |
| Image and asset extraction (UnityPy, PIL, numpy, scipy) | Texture formats, meshes, typetrees: a large job in Rust | a) keep as a separate optional Python tool b) save the extracted assets once and drop the scripts c) use a .NET extractor, since dotnet is already needed. Recommended: b, then a until then |
| Screenshot reader | Matching is plain pixel code; template building draws the game's fonts | Port matching to Rust/WASM (browser decodes the image); templates need a font crate (download) or a one-time saved set |
| Video frames (`cv2`) | No video decoder in std Rust | ffmpeg for frames, or drop |
| `htprotect` (capstone), capture readers | Outside the product; capture conflicts with the no-traffic decision | Do not port |
| Table dumper, `ilspycmd` | C# and needs the game DLLs; not Python | Stays as is |

Python packages in use: PIL, UnityPy, numpy, msgpack, xxhash, scipy, Crypto, cv2, capstone, lz4, plus `cryptography` in `apk_pull\dumper_deps\decrypt_dlls.py` (19 lines, called by `update_game`; outside the scan, so not in the counts).

## JavaScript duplicated by Rust

| JS | Lines | Rust | State |
|---|---|---|---|
| `engine\core.js`, `engine\pyrandom.js` | 485 | `battle.rs` | Removable once `build.js` and `search.js` go |
| `engine\build.js` | 432 | `game.rs` | `web\compute.js` still imports it (fallback and `Valuer.player`); `page_build`, `hub_design\relics_eff.mjs`, compare tests |
| `engine\search.js` | 348 | `tsearch.rs` | **Live** on the site; not in the WASM API yet. `searchpool.js` (113) is worker glue |
| `sim_port\js\engine.mjs`, `search.mjs` | 698 | `lib.rs`, `search.rs` | Not used by the site; `sim_port\web\*.html` and `rules` parity tests import them |
| `sim_port\js\pool.mjs`, `worker.mjs`, `wasm_worker.mjs` | 77 | native threads | Go with the above; `wasm_runtime.mjs` stays while WASM is called from JS |
| `sim_port\rules\engine_rules.mjs`, `search_rules.mjs` | 1144 | `rules_engine.rs`, `rules_search.rs` | Still imported by `tier_list.mjs`, `tier_report.mjs`, `hub_design\sets_search.mjs`, `crucible_pick.mjs`, `build_pvp_skill_tiers.mjs`, `sim_class_kits.mjs` |

Not duplicated (no Rust version): `engine\importer.js`, `web\compute.js` valuing, `web\rules.js` tiers, `web\view.js`, `web\pet\*.js`, `engine\relic_values.mjs`, the site TypeScript.

## Live

Port size: S small and mechanical, M needs care, L large or bit-exact parity, XL research-sized. "manual" = a person or session runs it; nothing calls it.

### Build chain

| Script (scripts\ unless a path) | Lines | Needs | In → out | Run by | Port |
|---|---|---|---|---|---|
| `update_game`, `yoo_manifest` | 273 | UnityPy | phone (adb) → DLLs, tables, `sxs.db`, planner files | manual, after a patch | L |
| `diff_db` | 155 | - | old db + new db → patch notes md | `update_game` | S |
| `build_db`, `ledger`, `ledger_report`, `gen_schema` | 598 | - | `data\json`, strings → `sxs.db`, `schema.md`, `ledger_report.md` | `update_game`, `public_build` | M (needs SQLite, see Blockers) |
| `extra_tables`, `add_decoded_to_db`, `strategy_tables` | 462 | - | every `data\*.csv`, 3 json, `shop_wiki.db` → tables in `sxs.db` | `build_db` | M |
| `game_names` | 69 | - | db, `resolved_keys.json` → `game_names.csv` | `update_game` | S |
| `q` | 155 | - | db → console | every session (CLAUDE.md) | S |

### Planner model (stream A)

| Script (scripts\ unless a path) | Lines | Needs | In → out | Run by | Port |
|---|---|---|---|---|---|
| `export_planner_model` | 1118 | - | db, `game_names` / `kingdom_offers` / `entity_*` csv, `rules.json` → `planner_model.json`, `planner_ref.json` | `update_game`, `public_build`, parity | L |
| `planner`, `unlocks`, `rating`, `entrance_sim`, `progression/relics` | 2704 | msgpack | db, `level_props.csv`, entity files; imported by the exporter | `export_planner_model` | L; `planner\*.rs` covers much of it |
| `battle_sim`, `companions` | 1129 | - | db, `level_props.csv`, `relics_all.csv` → fight model | imported by 30+ scripts | done in `battle.rs`, `game.rs`; data loading M |
| `export_planner_tables`, `export_equip_suits_json` | 189 | - | db, `cart_priority.csv`, `equip_suits.csv` → json | `update_game`, `public_build` | S |
| `cart_priority`, `dump_equip_suits` | 267 | - | db → `cart_priority.csv`, `equip_suits.csv` (inputs of the line above) | manual | S |
| `shop_value`, `shop_rank_table`, `shop_wiki`, `shop_q` | 864 | - | db → `shop_wiki.db`, `kingdom_offers.csv` (planner input) | manual | M |
| `export_relic_pulls` | 131 | - | db → `relic_pulls.json` (read by `badges.rs`) | manual | S |

### Game-file decode that feeds the above (nothing re-runs these after a patch)

| Script (scripts\ unless a path) | Lines | Needs | In → out | Run by | Port |
|---|---|---|---|---|---|
| `levelprop` | 38 | - | raw asset → `level_props.csv` (113 MB, dated 12-15) | manual | S |
| `text`, `harvest1`, `harvest2`, `harvest3`, `keys`, `rowkeys`, `family`, `family2`, `final_text`, `show` | 435 | xxhash | text bundles → text packs, `resolved_keys.json`, strings and items csv (passes; order not recorded) | manual | M |
| `entity_decode`, `entity_maps`, `entity_fight`, `entity_rewards`, `entity_caps`, `entity_db` | 212 | UnityPy, msgpack | `apk_pull` Config bundles → `data\entities\*` | manual (README) | M |
| `entity_regions`, `region_requirements`, `region_names`, `condition_raw`, `region_unlock_export`, `unlock_gates` | 513 | UnityPy, msgpack | db, bundles → region, unlock and condition files | manual | M |
| `entity_map_html` | 173 | PIL, msgpack | entity files → `world_map.html` | manual (README) | S |

### Public build, release gate, site, wiki

| Script (scripts\ unless a path) | Lines | Needs | In → out | Run by | Port |
|---|---|---|---|---|---|
| `public_build`, `release_gate` | 421 | - | `data\releases\<ver>` + code → mirror, leak check, public files | `update_game`, `npm run data` | M; leak results must match exactly |
| `wiki_export`, `wiki_diff` | 411 | - | public db → `data\wiki\` | `public_build` | S |
| `export_paid_shop` | 104 | - | db → `paid_shop.json` | `public_build` | S |
| `site_data`, `site_profile_data`, `site_pet_data` | 352 | - | engine json, db, pet files → `site\public\data\*` | `public_build --site` / `--run` | S |
| `relic_values`, `gran_hunt`, `region_characters`, `region_gear`, `rating_stats_per_class` | 1286 | - | page data, region characters → `relic_values.<hash>.json` (drives `relic_values.mjs`) | `public_build --run` | L |

### Data the site, relic page and engine load

| Script (scripts\ unless a path) | Lines | Needs | In → out | Run by | Port |
|---|---|---|---|---|---|
| `engine_data`, `engine_export` | 301 | - | sim → `engine\data\game.json`, `rules.json`, test recordings | manual | M |
| `search_export`, `build_search`, `region_sim` | 895 | msgpack | sim → `search.json`, recordings | manual; `site_data` ships output | M (`tsearch.rs`, `region.rs` exist) |
| `page_data`, `page_build`, `tier_list`, `tier_page` | 731 | PIL | db, `web\`, `engine\` → `relic_app.html`; lookups and icons | manual; imported by exporters | M |
| `pet_model`, `pet_page`, `pet_scenarios` | 1077 | PIL | sim → `pet_model.json`, `pet_app.html`, `pet_scenarios.csv` | manual; `site_pet_data` ships output | L (`pets.rs` has only `run()`) |
| `export_pet_stats` | 160 | - | db → `pet_stats.json` (site pets input) | manual | S |
| `sim_port/export_pets.py` | 58 | - | pet model → `sim_port\data\pets.json` | manual | S |
| `import_screens`, `import_skills` | 444 | PIL, numpy | screenshots; game fonts and icons → `import.json` | manual; site ships `import.json` | M (see Blockers) |
| `grid_sim` | 423 | - | fight entities → grid fight; imported by the rules exporter | `rules/graph.py` | M |

### Grid-fight model and rules data

| Script (scripts\ unless a path) | Lines | Needs | In → out | Run by | Port |
|---|---|---|---|---|---|
| `sim_port/export_data.py`, `sim_fast/engine.py`, `sim_fast/fastchoose.py`, `sim_fast/search.py`, `sim_fast/ref/grid4.py`, `sim_fast/ref/mine.py`, `sim_fast/ref/cls_sim.py`, `sim_fast/ref/grp.py`, `sim_fast/ref/ex.py`, `sim_fast/ref/rel.py` | 1629 | numpy | typed character + db → `sxs_sim*.json`, `reference.json` | manual | M: move data into the builder; fights already in `lib.rs`, `search.rs` |
| `sim_port/rules/extract_rules.py`, `sim_port/rules/layout.py`, `sim_port/rules/graph.py`, `sim_port/rules/mechanics.py`, `sim_port/rules/desc.py`, `sim_port/rules/report_support.py`, `sim_port/rules/rank_tabs.py` | 1362 | - | fight entity blobs, db → `rules*.json` | manual; `rules_engine.rs` reads output | L |
| `monster_resist` | 52 | - | entities, db → `monster_resistances.csv` | manual; hub setup page | S |

### Data exports loaded into `sxs.db` (live because `extra_tables` loads any `data\*.csv`; almost no code reads the tables)

| Lines | Needs | Scripts | Port |
|---|---|---|---|
| 4079 (27 files) | - | `export_arena_br_auto` `export_battle_engine_todos` `export_chrono_sand_and_treats_ledger` `export_class_promotions` `export_class_stats` `export_companion_adventures` `export_counter_skills` `export_equip_suit_skills` `export_fantasia_ascent` `export_gear_curves` `export_hub_tables` `export_market_guide_table` `export_monster_and_status_passives` `export_region_pets_companions` `export_stage_stat_targets` `export_treasure_sources` `export_wishes` `export_xp_bed` `dump_equip_attributes` `dump_pet_potential_grid` `milestones_caps` `upgrade_costs` `gear_supply` `gran_hunt_relics` `cook_values` `recipe_sources` `affinity` | S each. Most can become SQL views or one Rust table-dump tool; `gear_curves` and `stage_stat_targets` also feed `region_characters` |

### Project checks and notes pages

| Script (scripts\ unless a path) | Lines | Needs | In → out | Run by | Port |
|---|---|---|---|---|---|
| `coverage_audit`, `flow_web_data`, `flow_web_build` | 362 | - | db → `coverage_audit.md`, `flow_web.html` | manual | S |
| `test_progression`, `progression/__init__.py`, `progression/actions`, `progression/bot`, `progression/forecast`, `progression/notices`, `progression/plan`, `progression/resolver`, `progression/season`, `progression/state`, `progression/words`, `progression_preview` | 1195 | - | planner run → `plan.json`, `plan_lines.md`; hub banner text | `engine_cards` (hub), manual | M; only after the Rust planner reports reasons |

## Reference (keep until Rust or WASM matches)

Also reference, but listed as live because something still needs them: `battle_sim`, `companions`, `planner`, `region_sim`, `build_search`, `pet_model`, `sim_fast`.

### Parity recorders and checks

| What | Files | Lines | Needs | Scripts |
|---|---|---|---|---|
| Records fights for the `*_parity` binaries (`check_battle.ps1`) | 5 | 127 | - | `sim_port/record_battle/rec_ent.py` `sim_port/record_battle/rec_pets.py` `sim_port/record_battle/rec_region.py` `sim_port/record_battle/rec_tier.py` `sim_port/js/check_xfx.py` |
| Slow exhaustive tables and checks behind `lib.rs` / `search.rs` | 9 | 213 | numpy | `sim_fast/ref_full.py` `sim_fast/fast_full.py` `sim_fast/ref/grid5.py` `sim_fast/check_choose.py` `sim_fast/compare_tables.py` `sim_fast/bench.py` `sim_fast/test_character.py` `sim_fast/test_exact2.py` `sim_fast/serve.py` |
| Badge prototype and examples | 4 | 155 | - | `hub_design/relic_pulls` `hub_design/relic_pulls2` `sim_port/badge_check/compare_prototype.py` `sim_port/badge_check/examples.py` |
| Compare / test tools | 5 | 326 | PIL | `test_rank_robust` `test_monster_passives_scenario` `relic_values_compare` `battle_check` `verify_class_stats_2026-12-21` |
| Rules coverage reports | 11 | 472 | - | `sim_port/rules/break_survey.py` `sim_port/rules/check_desc.py` `sim_port/rules/class_work.py` `sim_port/rules/coverage_layout.py` `sim_port/rules/decode_five.py` `sim_port/rules/diff_rules.py` `sim_port/rules/logic_report.py` `sim_port/rules/monster_survey.py` `sim_port/rules/snapshot.py` `sim_port/rules/summon_report.py` `sim_port/rules/survey.py` |

## Do not port without the user's say

### Design work, traffic capture, asset extraction

| What | Files | Lines | Needs | Scripts |
|---|---|---|---|---|
| **Hub design boards** (draws the canvas boards; live until the hub pages exist in code, then drop) | 75 | 6508 | PIL, UnityPy, numpy, scipy | `hub_design/bar.py` `hub_design/chardraw.py` `hub_design/charframes.py` `hub_design/charsheet.py` `hub_design/core.py` `hub_design/cosmetics.py` `hub_design/crucible_fights.py` `hub_design/ds.py` `hub_design/engine_cards.py` `hub_design/event_art.py` `hub_design/front.py` `hub_design/gen.py` `hub_design/hill.py` `hub_design/home_life.py` `hub_design/kit.py` `hub_design/looktry.py` `hub_design/make_canvas.py` `hub_design/map_data.py` `hub_design/mapart.py` `hub_design/meadow.py` `hub_design/p_airship.py` `hub_design/p_cabinet.py` `hub_design/p_cards.py` `hub_design/p_case.py` `hub_design/p_classes.py` `hub_design/p_event.py` `hub_design/p_gear.py` `hub_design/p_home.py` `hub_design/p_life.py` `hub_design/p_map.py` `hub_design/p_meadow.py` `hub_design/p_one.py` `hub_design/p_onebar.py` `hub_design/p_petcase.py` `hub_design/p_pets.py` `hub_design/p_pets2.py` `hub_design/p_pets3.py` `hub_design/p_phone.py` `hub_design/p_profile.py` `hub_design/p_relics.py` `hub_design/p_relics3.py` `hub_design/p_scene.py` `hub_design/p_setup.py` `hub_design/p_shelf.py` `hub_design/p_skills.py` `hub_design/p_tree.py` `hub_design/p_vault.py` `hub_design/p_wardrobe.py` `hub_design/p_wish.py` `hub_design/pages.py` `hub_design/pets_data.py` `hub_design/pets_events.py` `hub_design/pets_modes.py` `hub_design/pets_stats.py` `hub_design/pets_swap.py` `hub_design/pets_words.py` `hub_design/relics_cab.py` `hub_design/relics_data.py` `hub_design/relics_modes.py` `hub_design/relics_pull.py` `hub_design/sets_search.py` `hub_design/setup_details.py` `hub_design/setup_ideas.py` `hub_design/ship_moor.py` `hub_design/tiers.py` `hub_design/walkchk.py` `hub_design/wall_still.py` `hub_design/wardrobe_check.py` `hub_design/wardrobe_data.py` `hub_design/weapchk.py` `hub_design/weapons_home.py` `hub_design/weaptry.py` `hub_design/wings.py` `hub_design/wings_back.py` `hub_design/wood.py` |
| **Asset extraction** (Unity bundles to pictures; `data\icons` is used by the wiki and site, so save the output before dropping) | 25 | 2261 | PIL, UnityPy, lz4, msgpack, numpy | `extract_icons` `extract_item_icons` `extract_monster_icons` `extract_class_icons` `extract_minimap_icons` `extract_terrain` `extract_ui_colors` `extract_home_art` `extract_home_scene` `entity_icons` `entity_node_icons` `yoo_cab_index` `hub_design/extract_event_art` `hub_design/extract_land` `hub_design/extract_npc_art` `hub_design/extract_pet_ui` `hub_design/extract_profile_art` `hub_design/extract_quality_art` `hub_design/extract_ready_fx` `hub_design/extract_role_art` `hub_design/extract_ship` `hub_design/extract_wardrobe_art` `hub_design/spine` `hub_design/charlib` `hub_design/rig_export` |
| **Traffic capture readers.** HANDOVER: no reading of game traffic (decided 2026-12-22). Do not port; delete only with a yes | 9 | 1903 | PIL, msgpack | `sxs_decode` `sxs_stream` `pcap_probe` `live_tail` `map_scan` `capture_profile` `places` `spawn_watch` `spawn_page` |
| **Anti-cheat study** (offline, one purpose served) | 1 | 447 | capstone | `htprotect` |
| **Video frames** (OpenCV) | 1 | 112 | PIL, cv2, numpy | `extract_video_frames` |

## One-off (safe to drop later, with the user's yes)

Most are still named in `notes\table_coverage.md` or other notes as the source of a finding. Dropping them loses that trail; no live script imports any of them. Some (`wish_sim`, `scaling_roi`, `aeonic_gacha_engine`, `goddess_prayer`) are calculators that may still be run by hand.

### Groups

| What | Files | Lines | Needs | Scripts |
|---|---|---|---|---|
| Early numbered probes and unpack experiments (first day, hard-coded paths) | 55 | 1008 | Crypto, UnityPy, xxhash | `a1.py` `a2.py` `a3.py` `a4.py` `a5.py` `a6.py` `a7.py` `bonus.py` `d1.py` `d2.py` `d3.py` `d4.py` `dec.py` `dump.py` `dumpdll.py` `e1.py` `e2.py` `e3.py` `e4.py` `e5.py` `e6.py` `export.py` `fam.py` `fbpl.py` `idle_model.py` `m1.py` `m2.py` `m3.py` `m4.py` `m5.py` `peek.py` `probe.py` `rawtry.py` `reg.py` `scan.py` `t1.py` `t2.py` `t3.py` `t4.py` `t5.py` `t6.py` `t7.py` `t8.py` `t9.py` `unres.py` `v1.py` `v2.py` `v3.py` `v4.py` `v5.py` `v6.py` `v7.py` `v8.py` `v9.py` `zhmap.py` |
| Story graph digging (README lists it for `region_requirements`) | 5 | 126 | UnityPy | `story_dump` `story_extract` `story_key_nodes` `story_key_refs` `story_key_triggers` |
| Older analyses; answer now in notes or the planner | 20 | 1791 | msgpack | `class_skills_dump` `companion_priority` `entity_awards` `entity_dump` `entity_node_sheet` `goddess_prayer` `mining_model` `rank_sources` `shops` `skill_costs` `stamina_model` `stamina_model_tablecounts_old` `sxs_common` `tap_yields` `task_names` `xp_model` `scaling_roi` `wish_sim` `aeonic_gacha_engine` `save_gear_analysis` |
| Older pages and patchers | 8 | 776 | - | `build_class_tier_html` `build_class_tier_list` `add_modes_to_pet_app` `build_relic_tracker` `replay_page` `tier_stability` `tier_stars` `bake_monster_passives` |
| Old rating inverters (only `rating_stats_per_class` is used) | 2 | 512 | - | `rating_gen_stats` `rating_invert` |
| Rust code generator (output is now kept as source) | 1 | 238 | - | `sim_port/rules/rust_gen/gen_rules_engine.py` |
| sim_fast scratch | 28 | 550 | numpy | `sim_fast/cmp_modes.py` `sim_fast/exp_cache.py` `sim_fast/exp_surrogate.py` `sim_fast/prof2.py` `sim_fast/prof3.py` `sim_fast/ref/add.py` `sim_fast/ref/chk.py` `sim_fast/ref/cr.py` `sim_fast/ref/dbg.py` `sim_fast/ref/f.py` `sim_fast/ref/fine.py` `sim_fast/ref/grid2.py` `sim_fast/ref/grid3.py` `sim_fast/ref/grp2.py` `sim_fast/ref/grp3.py` `sim_fast/ref/grpall.py` `sim_fast/ref/mine2.py` `sim_fast/ref/mine3.py` `sim_fast/ref/mortal.py` `sim_fast/ref/opp.py` `sim_fast/ref/pl.py` `sim_fast/ref/prof1.py` `sim_fast/ref/s.py` `sim_fast/ref/s2.py` `sim_fast/ref/t4.py` `sim_fast/ref/up.py` `sim_fast/thr.py` `sim_fast/time_fight.py` |
| Design scratch (old board generators, sprite experiments) | 35 | 6486 | PIL, UnityPy, msgpack, numpy | `design_board/char_v2.py` `design_board/gen.py` `design_board/gen_v1.py` `design_board/gen_v2.py` `design_board/gen_v3.py` `design_board/gen_v4pre.py` `design_board/gen_v5pre.py` `design_board/gen_v6pre.py` `design_board/gen_v7pre.py` `design_board/gen_v8pre.py` `design_board/inv_v3.py` `design_board/map/extract.py` `design_board/map/reg_ents.py` `design_board/map/reg_rew.py` `design_board/map/reg_yield.py` `design_board/map_v2.py` `design_board/map_v3.py` `design_board/map_v4.py` `design_board/preview.py` `scripts/hub_design/kick/ex.py` `scripts/hub_design/kick/leaf.py` `scripts/hub_design/kick/orb.py` `scripts/hub_design/kick/sc.py` `scripts/hub_design/kick/sc1.py` `scripts/hub_design/kick/sc2.py` `scripts/hub_design/kick/sc3.py` `scripts/hub_design/kick/sc4.py` `scripts/hub_design/kick/sheet.py` `scripts/hub_design/kick/stage.py` `scripts/hub_design/kick/tex.py` `scripts/hub_design/out/mapref/build.py` `scripts/hub_design/out/onback.py` `scripts/hub_design/out/onback2.py` `scripts/hub_design/out/onback3.py` `scripts/hub_design/out/patch1.py` |
| Root dashboard and hand-over copies | 4 | 457 | - | `compile_dashboard_data.py` `make_dashboard.py` `work/handover/session_notes/local_51e6a5d3-8853-4167-9dff-dad25e91c44d/shops.py` `work/handover/session_notes/local_51e6a5d3-8853-4167-9dff-dad25e91c44d/skill_costs.py` |
