# SXS platform design (agreed with the user, 2026-12-16)

A website for the guild and any other player: plan your account in Sword x Staff from the game's own data.
Static site, hosted by the user. All calculation runs in the reader's browser. Never connects to the game or its servers.

## Decisions
| Topic | Decision |
|---|---|
| Audience | The user's guild and anyone else; must work on phones |
| Hosting | Static files, no server, no accounts. Profiles live in the browser (import/export) |
| Toolchain | Allowed: TypeScript + a standard bundler from npm (ask before installing anything else) |
| Art | Real extracted art as reference in the planning tools: icons for relics, gear, items, skills, classes and elements, companion and pet portraits, and a map picture for choosing areas. Not used to rebuild the game: no in-game scenes, character animations, effects or music |
| Engine | JavaScript/TypeScript now; Rust (WASM) once the numbers are settled. Every engine part is checked against the Python model, as `engine\test` does today |
| Look | Organised like the game (same menus and names, the game's numbers) so players find things where the game has them. The site's own visual style, not a copy of the game's screens |
| Simulation | Watch-only. The bot plays the game in simulation and the site can replay its plan (simplified map, resources ticking, upgrades). Not a playable copy of the game: no player controls in the replay |
| Honesty | Every figure carries its status: table (T), measured (M) or assumed (A), as in `notes\facts.md` |

## Layers
1. **Game data**: Python pipeline APK -> `data\sxs.db` -> one versioned data bundle per system (as `engine\data\game.json` is now). A new game patch = rerun, re-check, publish.
2. **Engine**: pure calculation, no page code. Fights (done: `engine\`), stats and power rating, income (Dawnium, stamina, XP, shops), unlocks (level, rank, story, region), the planner/simulator.
3. **Player profile**: one schema for a player's numbers (level, rank, class, stat screen, gear, inventory, skills, relics with stars, companions, pets, region progress). Every page reads it. Browser storage, import/export, screenshot import later (memory: screenshot-import-goal).
4. **Shared kit**: site shell and navigation, controls, cards, tooltips, worker pool, T/M/A labels.
5. **Pages** as modules on the above.

## Pages
- **My account** (the profile): overview (level, rank, class, stats, power); gear and inventory; skills (owned, ranks, best set per fight type); relics (owned, stars, tier list = today's `relic_app.html`, setup swapper); companions (affinity, gifts, cheapest next gain); pets.
- **Map** (the centre): world map of islands and regions, marked open / next / locked for your profile. Pick an area to get a solution: entry requirements and how far off you are; recommended rating vs yours and win chance per boss; what to bring (skills, relics, gear, companions, pets) from what you own; cost (stamina, days of income) and rewards; if not ready, the fastest way there. You follow the plan by hand in the game and tick it off. Solutions follow the simulator's best long-term plan (do not spend what next week needs; say when waiting beats pushing).
- **Today**: daily checklist (stamina use, dungeons, Bed, prayer, shop buys) from your profile.
- **Resources**: every currency and material: sources, uses, spend or keep, income per day, shop value, what to save for events and season end.
- **Simulator**: day-by-day bot run (unlocks -> income -> power -> fights -> push, upgrade or wait); compare strategies; check against the user's real progress; watch the plan replayed on the simplified map. Same engine as the Map solver, viewed over time.
- **Game database**: items (sources and uses), skills, monsters, stages; a "how sure" page from `facts.md`.

## Build order
1. Site shell + toolchain + profile schema; move the relic page in (keep its checks against the old page).
2. Map with area information (requirements, recommended rating, bosses) from `data\entities` and `region_requirements.csv`.
3. Game database pages.
4. Engine: power rating (`rating.py`), economy (`stamina_model.py`, `xp_model.py`, shop/Dawnium notes), unlocks (`unlocks.py`), each ported with a Python comparison test.
5. Area solver on the map; Today and Resources pages.
6. Simulator and its replay.

## Open
- The calibration data still owed by the user (HANDOFF.md section 5): Battle Test result, one hard fight, screenshots. The solver's win chances need them.
- Guild-specific features, events and arena PvP: not discussed yet.
- Profile import from screenshots: later, processed locally.
