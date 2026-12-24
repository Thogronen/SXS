# The site (platform design step 1)

Static site, TypeScript + Vite. Design: `notes\platform_design.md`. It holds game data and art: keep `public\data` and
`dist` local until the user publishes it.

```
cd site
npm install         # once
npm run data        # write public\data from the tables and engine\data (about 10 s)
npm run dev         # local development
npm run build       # type check, then static files in dist\
npm run preview     # serve dist\
npm test            # profile export/import round-trip
```

`dist\` must be served by a web server (any static host). Opening `index.html` from disk does not work.

| Where | What |
|---|---|
| `src\main.ts` | Shell: loads data and profile, switches pages by address (`#/relics`, `#/account`) |
| `src\profile\` | The player profile: `schema.ts` (versioned, checked on import), `store.ts` (browser storage) |
| `src\pages\` | `account.ts` (overview, stat screen, export/import), `relics.ts` (hooks `web\view.js` to the profile), `build.ts` (Technique sets: region and fight picker, runs the search) |
| `src\search.worker.ts` | Worker for the search: `engine\searchpool.js` `serve()`; the page runs one worker per core (at most 6) |
| `src\kit\` | Shared helpers, the T/M/A marks |
| `..\web\` | The relic page's rules, drawing and workers, shared with the single-file page |
| `..\engine\` | Fight engine and Technique-set search (`search.js`, `searchpool.js`) |
| `test\compare_pages.js` | Console script: fingerprints both relic pages over 15 setups (checked identical at 1280 and 375 px, 2026-12-16) |

Limits: the model reads the stat screen as a Mage's and uses the recorded level, rank and skill levels for everyone;
the profile's level, rank and class are stored but not used yet. Gear, inventory, skills, companions, pets and region
progress are in the schema with no page yet; the gear shape is provisional.

## Technique sets page (`#/build`)
Picks a Cinder Ridge region and fight (63 regions, 182 fights from `engine\data\search.json`), takes level, Power and the four stats from the profile
(Power is stored as `stats.Power`), runs the 1,820-set search (19 Techniques in the pool, 16 owned; summon, heal and blessing included) in worker threads and shows 0/1/2-swap sets, the best set, win chance with
enemies bunched and spread out, and a damage breakdown. Page settings (owned Techniques and ranks, equipped four, Technique and Charm level, harsh) are kept
in browser storage under `sxs-build-settings`. Refresh the data after changing the Python model:
`python scripts\search_export.py`, then `python scripts\public_build.py --site` (release gate: the site only gets released data, `notes\release_gate.md`). Search results equal `scripts\build_search.py` (checked: `node engine\test\compare_search.mjs`).
About 2 s on a desktop (15 workers); not timed on a phone. Sorcerer line only; known weak spots are listed on the page.

**Charms (second stage).** The page has an equipped-four picker and owned ticks with ranks for Charms (defaults: the Charms in `profile.skills` if a Skill page was read, else all). Equipped four and owned set are read from the Charm tab on Apply and kept in `sxs-build-settings` (`charmsHave`, `charmsOwned`). After the Technique search, the Technique sets at 0, 1, 2 swaps and the best are checked for Charm swaps (up to 2); a swap is shown only if it adds 5 win-chance points or more (`charm_min_gain` in the bundle), with the swap count counted separately from Technique swaps. Flaming Path and Curse Resonance are listed as not modelled and never suggested. The bundle has no personal Charm sets (`charms_now` is a neutral default). Details: `notes\facts.md` B-CH1..3.

The Techniques page can also read screenshots (Skill page up to 3 tabs, profile card): `engine\importer.js` decodes them on the device through a canvas, shows what it read in an editable form and, on Apply, writes level, Power and the four stats to the profile, Technique ranks and levels to `profile.skills`, and the equipped four, ranks and Technique/Charm level to the page settings. Rank = border colour + star count, stars found as pale blobs on the rim (robust to JPEG/PNG and resizing; see `engine\README.md`); the rank column stays editable. Needs 9:20 phone screenshots (tested on 1080x2400 only; 3-star stacks and blue frames unverified). Refresh its data with `python scripts\import_screens.py --export`, then `python scripts\public_build.py --site`.
