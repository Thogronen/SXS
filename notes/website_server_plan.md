# Hub website on the home server (plan, 31 Dec 2026; step 1 built, runs on this PC only)

## Goal
A visitor gets what they are looking at, never the tables behind it.

## Today
Every page carries its data inside it. `wiki.html` holds all 5,261 things with their level curves (about 1.7 MB); recipes and map hold all islands; `me.js` works out stats in the browser. Saving a few pages copies nearly everything.

## Shape
One small service (Python, grown from `serve_site.py`) serves the pages, the pictures and a few questions:

| Question | Answer |
|---|---|
| a list (one category, one island) | names and picture names, one screenful at a time |
| one thing | its finished numbers, only the levels on screen; no curves or formulas |
| search | first 20 matches, at least 2 letters |
| my character | you send what you own and your level, you get stats and Power back |

What a visitor owns stays in their browser, as now. Nothing about them is stored on the server.

## Holding it back
- No question returns everything.
- A limit per visitor per minute and per day; past it the answers stop for a while.
- Pages ask in normal use far less than the limit; pick the limit from a measured walk through the site.
- Honest limit: a patient person can still copy looked-up values slowly. Formulas and curves never leave.

## Who serves what (changed 31 Dec: not all of it on the home server)
| Part | Where | Why |
|---|---|---|
| pages and pictures (nearly all the traffic) | a free static host, e.g. Cloudflare Pages | costs nothing, fast anywhere, home upload not used |
| one-thing questions and calculations | home server, in Docker | the tables stay at home; answers are a few KB |

- Server reached through a tunnel: no open ports, home address hidden.
- It gets only a released bundle. Never `sxs.db`, game-file scripts, unreleased content or private parts.
- If the server is off, pages and pictures still load; only the answers are missing.
- Fast calculations: the Rust engine runs natively on the server; common answers are worked out ahead at each update and only looked up.
- Server `thrysta` (`ssh thomas@thrysta`): Debian, Ryzen 7 5825U (16 threads), 27 GB RAM, 44 GB free, Docker 29; already runs caddy and a cloudflared tunnel.
- `update_hub.py` builds both parts and checks them; releasing stays a manual yes.

## Worked out ahead or on request
- Ahead, at each update (same for everyone): a thing's page, lists, an island, tier lists, best sets per class and island, ratings, usual prices.
- On request (depends on the visitor): stats and Power, next upgrade, best set from what they own, week plan. Remember answers, so the same question is only worked out once. None of the planner ones is timed on the server yet.

## Order
1. Service, limits and the wiki (the largest give-away).
2. Recipes and map.
3. Skills, gear, relics, pets, wardrobe.
4. Home and profile: stats worked out on the server.
5. Planner, later: its runs are heavy, so first measure what the home server can do.

Each step ends with the existing page check plus a new one: no page or file may contain a whole table.

## Not changed
Pictures (visible anyway, served as files), the design canvas, the look of the pages.

## Step 1 as built (31 Dec)
- `scripts\hub_server\`: `bundle.py` (splits the built wiki; run after build_site.py), `trace.mjs`, `serve.py [port]`, `check.mjs`.
- Output in `work\server_bundle\` (thin pages + wiki.json, private). Wiki page 1764 KB -> 101 KB.
- `check.mjs`: 915 views and 10,522 cards draw the same as the full page. Limit 150 a minute, 2000 a day per visitor.
- A page may hold names of islands, classes and filters, and bare item numbers. A category list is still sent whole, not a screenful at a time.
- Not done: update_hub.py does not run it yet; out_site still has the full wiki pages (never copy those to a host); phone screens not tried; nothing on the server.

## Decided (31 Dec)
- Address: swordandstats.thogronen.me.
- This PC is never the lookup source; it goes on thrysta (pages on a free static host). Nothing deployed yet.
- Only what a player can see in the game is shown. `notes\wiki_no_source.md` is a gap in source finding, not a hide list (user, 31 Dec). Done 31 Dec: scripts\hub_design\game_sources.py follows the game's own rules.
- Relic tables show the relic's own numbers (a slot adds 20%, facts LM015); they were 1.2x before. Canvas wiki board not updated.

## Every page in parts (1 Jan 2027; replaces the order above)
- User: every page protected before anything goes online. Done with parts, not with calculations on the server: see `scripts\hub_design\PLAN.md`, "Pages hold no whole tables". The formulas are still in the pages.
- `serve.py` counts parts and wiki questions together: 300 a minute, 1,500 a day per visitor (5 small ones asked together = 1). Over it: a short line on the page, the pages themselves stay open. Measured: 30 clicks on a page ask 3 to 75 parts.
- `python scripts\hub_server\package.py` after `update_hub.py`: `work\hub_package` = pages, parts, server, Dockerfile, compose.yaml (reachable only on the server itself, the tunnel is the way in).
- Changed idea: pages and parts come from one address, so the whole site runs on the home server with Cloudflare keeping the pictures, instead of a separate host for pages. Not decided by the user yet.
- Honest limit: what a page shows can be copied; the ratings of all relics for one island, class and fight are one part, because the page sorts them.
- Not done: nothing on the server, no login, Docker image not built, update to the server not written.

## Test version on thrysta (1 Jan 2027)
- User: whole site on the home server, one address, behind a login first; test version now, final version after the planner run.
- Runs in `/data/apps/stacks/swordandstats` (`docker compose up -d --build`), reachable only on the server itself: 127.0.0.1:8798 (8791 is ebbline's). Starts again with the server.
- Look at it from this PC: `ssh -N -L 8797:127.0.0.1:8798 thomas@thrysta`, then http://127.0.0.1:8797.
- Each address has its own tunnel service there (`cloudflared-<name>`, `/etc/cloudflared/<name>.yml`). Ours: `cloudflared-swordandstats`, made 1 Jan after the login (Cloudflare Access, the user's own rule, 24 h). Checked without signing in: every page, part and picture goes to the login. Take it offline: `sudo systemctl stop cloudflared-swordandstats`.
- The server was away 12-21 Dec and 24-26 Nov 2026, with no normal shutdown at the end of its log. Cause unknown; check "power on after power loss" in the BIOS (Beelink EQ).

- 1 Jan 2027: test version on thrysta updated (timers, areas by Power, server time, light/dark on every page), still behind the login. Previous image kept as swordandstats-swordandstats:previous.
