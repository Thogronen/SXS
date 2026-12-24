# Coordinator handoff, 2026-12-21

Role: coordinator keeps the overview and delegates all work to child sessions (user's rule). Read first: `CLAUDE.md`, `notes\todo_2026-12-20.md` (master list, section G = status), `notes\requests_2026-12-20.md`, `notes\decipher_status.md`, `notes\hub_plan.md`. Rules from the user: never ask for the user's personal progression numbers (they will enter them on a progression page; engines take them as inputs); engine makes calculated decisions, not assumptions; every final reply starts with a `**TL;DR:**` line (read aloud, no code or paths) and ends with one short question; facts go to `notes\facts.md` (append-only; table-verified / measured / assumed); game art stays local; no commits.

## A. Sessions live now (not archived)
| Session (id) | State | What it waits for |
|---|---|---|
| relic-values (local_083bb726-d32a-4235-baab-af85b9431b04) | idle, asked | go-ahead: put monster + player level curves (per rank) into the engine export and make JS and Rust engines pick the player's curve by rank; then wire per-region characters into the relic value build; then skill growth per region. Status: `notes\region_scaling_status.md` |
| ingredient-gather-nodes (local_e78ff94f-6e05-4b0e-9c7f-19b7ce3ac041) | asked | go-ahead to redraw the map canvas as one board (Explore / Gather / Unlock), nearest-spare stop per route stop |
| hub-architecture (local_072a97d9-b320-496c-8caf-6187445733da) | idle, asked | user answer: on phone, does Today sit above or below the character; plan in `notes\hub_plan.md` sections 9-10 |
| live-data-study (local_62c8e798-3e7f-4995-a2ea-c5de8eee58bb) | working | writes `notes\live_data.md` (desk study only; user approved scope incl. network capture and memory reading as options; nothing captured; CLAUDE.md rule changes only when the user picks a method) |
| handoff-0121-check (local_63b91a37-0a2c-47ea-a3ac-1aed42ce2758) | working | writes `notes\handoff_0121_review.md` (verifies `notes\HANDOFF_2026_12_21.md`, lists what is left) |
| sim-player (local_2b1e538e-e98a-4457-8763-6be8417abba7) | not ours | planner + 14-day run into `notes\planner_run.md`; ask the user before messaging |
| stamina-rank-items, decode-equipment-and-rel | idle, not ours | ask the user before messaging |
Archived (findings saved): Herbote fix, resource flow web, recipes + items, region shop + commissions, Hunt + Auction, decipher audit.

## B. To do, not started
1. User request 1: class stats, base stats, stat breakpoints (relic-values session is building per-region characters per class line: reuse).
2. Request 2: compare function + level caps on every tier list (skill, charm, relic, pet, gear).
3. Request 5: autoplayer odds, drop tables, saving vs spending (only a 24-row auto-recycle table exists, nobody has read it).
4. Request 6: progression per class at different stat levels. Request 7: stat breakdown and priority per class.
5. Tier list rerun with real skill ranks (placeholders = 3 now; import `data\skills_import_2026-12-17.json` is local only), plus Sage, Warrior, later classes, per region. First run: `sim_port\rules\out\tier_list.md` (Sorcerer + Mage).
6. Fight-model check against the real game (never verified; needs the Battle Test and one hard fight from the user, or screenshots) and monster element passives applied to damage (Golem, Light Slime: Light overstated).
7. Decipher next, in order (from `notes\decipher_status.md`): EXP per object/kill + Bed rate, gear set bonuses + Refined Ore (see `notes\HANDOFF_2026_12_21.md`), treasure sources, class stats and promotions, Fantasia Ascent (about 15%), companion adventures, autoplayer; 402 of 620 tables unread.
8. Commission pool contents per category as CSV for the engine (rules 3150-3157, categories 5101/5201/5301/5401/5601, `notes\ingredient_sources.md`).
9. Hub: nine decisions in `notes\hub_plan.md` (first: whether game art is published). Design pass only after everything is deciphered.
10. Engine (last): progression/planner engine; wire `scripts\gran_hunt.decide` (inputs server start date, remaining need per material, per-relic copy value); question whether skill and gear levels can keep up with player level (assumed to keep up everywhere until then).
11. Other: map side panel overflows in narrow windows; Harpadia 1,742 Dawnium/day in `notes\ingredient_sources.md` is unsupported; expected commissions for the four Purple recipes per region; Auction: dish sell prices and bid payout need in-game tests (server-side); stale notes and throwaway scripts (`notes\todo_2026-12-20.md` section D).

## C. Known caveats
Everything simulated is unverified in game. Assumed: gear and technique level keep pace with player level; technique rank 6; pet model values simulated. Rust build was fixed on 2026-12-21; full WASM tests were not all run. The first GitHub commit still holds raw dumps (history rewrite only if the user says).
