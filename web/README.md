# Relic page

These modules serve two builds: the site (`site\README.md`, marks and stats in the shared profile) and the older
single file below (its own browser storage). `index.html` here is the single file's only; the site has its own markup.

`python scripts\page_build.py` (about 10 s) writes `notes\relic_app.html`, one self-contained file. It works out the
fights in the reader's browser on `engine\`. It holds game data and art: keep it local.

| File | What |
|---|---|
| `scripts\page_data.py` | Looked-up data: relic texts and icons, islands, bosses, sets, class skill lines (uses `tier_page.py` helpers) |
| `compute.js` | What a relic or set is worth: fights with and without it |
| `pool.js` | Background workers and result store |
| `rules.js` | Tiers, card order, "what to wear", columns. No page code |
| `view.js` | Drawing and the reader's choices |
| `index.html`, `style.css`, `icons.js` | Page shell, styles, small icons |

After changing `battle_sim.py`: `python scripts\engine_export.py`, both compare scripts in `engine\test`, then the page build.

Checked 2026-12-16 against the old `relic_tiers.html`: cards, tiers, order, "what to wear" and set tables identical in
eight setups (regions 1-5, all class lines sampled, PvE and PvP), apart from two stat names the old page showed by
their internal names (`EffectRate`, `EffectDodge`). On a 16-core PC: first cards 0.7 s, star upgrades 2 s (region 2,
any class); the heaviest view (region 8 size lists, all elements, any class) about 20 s. Phone speed not measured.

The old pipeline (`tier_page.py`, `tier_page.html`, `relic_tiers.html`) is kept until the user has seen the new page.

## Fights in Rust (WASM)
`page_build.py` embeds `sim_port\web\sxs_sim.wasm` (base64) and the workers run the fights in the Rust engine through `engine\rust_game.js`
(`SXS_PAGE_JS=1` keeps the older `build.js` fights). The site gets the same file from `site_data.py` (manifest key `wasm`).
`node engine\test\compare_valuer.mjs <page.json>` checks `Valuer` on build.js vs Rust: 198/198 identical (relic and set gains, regions 1-3, PvE and PvP).
