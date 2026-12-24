# Two read-only tasks for another agent (2026-12-21)

Both are table and code reading only. They touch no file that the running sessions use, so they can run in parallel with them and with each other. Do each in order or as two separate runs.

## Rules for both
- Project: `C:\Github\SXS`. Read `CLAUDE.md` first. The game is read-only: never modify the game, touch servers or automate play.
- Query data with `python scripts\q.py ...` against `data\sxs.db`. Do NOT open `data\json\*.json` or `data\exports\*.csv` (huge). `notes\*.md` and `README.md` are fine to read. In `decompiled\` use search, never read whole files.
- Use in-game names, not file names (`data\game_names.csv`).
- Mark every claim: table-verified, code-verified, user-measured or assumed. Do not guess numbers.
- Do NOT edit or rebuild: `data\sxs.db`, `scripts\build_db.py`, `scripts\strategy_tables.py`, anything in `sim_port\`, `engine\`, `web\`, `site\`, `scripts\region_characters.py`, `data\region_*.json`, `data\entities\world_map.html`, `notes\hub_plan.md`. Other sessions are working there.
- Only write your own new note, append to `notes\facts.md` (append-only, never rewrite its lines), and put any helper script in a new file under `scripts\` with a new name.
- Do not ask the user for personal progression numbers (coins, levels, prices); list what an engine would need as inputs instead.
- No commits, no branch switches.
- Reply format: first line `**TL;DR:**` (1-3 plain sentences, under 60 words, no code or paths); end with one short question.

## Task 1: Autoplayer (user request 5)
Goal: write `notes\autoplayer.md` covering the autoplayer's odds and drop tables and its saving-versus-spending behaviour.
1. Find every autoplayer-related table: `python scripts\q.py find auto`, `python scripts\q.py tables "Auto|Recycle|Hang|Idle|Offline|AFK"`. The decipher audit (`notes\decipher_status.md`) says there is a 24-row auto-recycle table nobody has read, and no dedicated autoplayer table. Decode what each table does.
2. Search `decompiled\` for the autoplay logic: what it consumes (stamina, tools, potions), what it picks up, recycle and melt rules by quality, thresholds and defaults, offline/idle rewards and caps. Home carts (`TbHangUp*`) are already covered in `notes\cart_priority.md`: do not redo.
3. Context to read first: `notes\requests_2026-12-20.md` (item 5), `notes\decipher_status.md`, `notes\stamina_budget.md`, `notes\farming.md`, `notes\flow_web_data.json` only through its note `notes\flow_web.html` description (do not open huge data files).
4. In the note: rules found, drop/odds tables per stage or map where in tables, what it spends versus saves, what is server-side or unknown, what an engine must model (inputs and decisions), and a list of in-game tests that would settle the unknowns (list only).
5. Append findings to `notes\facts.md` as new entries (prefix AP001, AP002, ...).

## Task 2: Arena and Battle Royale tables (open task from the 2026-12-21 handoff)
Goal: write `notes\arena_tables.md` decoding the tables nobody has analysed yet.
1. Tables: `TbBattleRoyale*` (9 tables) and `TbArena*` (5 tables: guard templates, match rules, match strategy, rank templates). List them with `python scripts\q.py tables "BattleRoyale|Arena"` and use `python scripts\q.py table <name>` for columns, sample rows and links.
2. Context to read first: `notes\HANDOFF_2026_12_21.md` section 3B (arena stage buffs AR001: Beauty of Balance, Swift Resolution; already decoded, do not redo) and `notes\party_design.md` / `sim_port\rules\out\party_content.md` for what is known about PvP and party modes.
3. In the note, per table: what it holds, key columns, row counts, how the tables link, rank/reward templates, match rules (rounds, time limits, tiebreak), guard (NPC opponent) templates, rewards per rank, and what a model of Arena or Battle Royale would need as inputs. Say what is not in the tables (server-side).
4. Append findings to `notes\facts.md` as new entries (prefix AB001, AB002, ...).
