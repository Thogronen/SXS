# Handoff: the year-long progression planner (2026-12-26)

Read first: `CLAUDE.md`, `notes\year_plan.md` (the agreed plan, milestones at the top), then
`notes\planner_needs_from_engine.md` section 0 (the goal). Other background only when needed.

## Goal
From the user's own account, say what to upgrade, buy, sell, spend or save, today and up to server day 400, so that the
account is as strong as possible at day 400. This handoff covers **milestone 1: the planner starts from the whole account.**

## State
- Branch `main`, commit `52ece8a`. **Everything since is uncommitted**, from several sessions in this one folder. Work
  in this folder, not in a fresh clone or worktree: they would lack the work.
- Milestone 1 is started: measured, not fixed. Milestones 2 to 6 are not started.
- The planner (`sim_port\rust\src\planner\`) plays the account to day 399 in 72 s. It has no search: one fixed way of
  spending. `scripts\plan_from_account.py` turns a capture into its input; `planner\guide.rs` applies it.
- The builder (`sim_port\builder\src\fighter.rs`) already rebuilds the user's Power exactly from the same capture.
- `cargo test --release` in `sim_port\rust`: 39 passed, 0 failed, 2 ignored in the main suite (today, before the last
  small change: `guide.rs` now prints a Power split, `start.parts`; it builds and runs). WASM not rebuilt.

**The finding that matters.** Total Power looks close (planner 419,208, game 413,748), but only because big errors cancel:

| Source | Game (builder) | Planner | Cause |
|---|---|---|---|
| Level, rank, classes | 60,954 | 60,803 | not traced |
| Gear, without sets | 130,119 | 126,958 | lowest "+" used for every piece; expected instead of real extra lines |
| Gear sets | 0 | 10,590 | planner assumes the two best sets; the worn gear has none |
| Resonance | 3,087 | 3,087 | matches |
| Skills | 107,216 | 100,276 | expected ranks and the lowest slot level, not the owned skills |
| Fantomons | 50,098 | 24,218 | expected ownership, not the five owned |
| Companions | 26,678 | 39,469 | **tested:** the entered affinity is ignored (0 gives the same). Gifts the standard account gave (`gift_fp`) outweigh it |
| Relics and relic sets | 26,928 | 53,410 | **tested:** with no relics entered it still has 38,036, from the standard account's pulls (`relic_pulls`). The real relics go on top, one copy each (`HitCount` ignored) |
| Dishes, Visage, extra stats | 8,668 | 386 | not carried over |

The causes marked tested, and the gear sets row, are confirmed; the others come from reading the code.

**The user hoards** relic badges and gifts (said 26 December; the bag shows about 1,400 badges and 98 gifts). The
standard account has spent its own, so the planner counts those pulls and gifts and also still holds the user's to spend.
Reset the standard account's pulls, gifts and other spending before applying the real account. When to spend the hoard
is a question for the search; today the planner always spends badges and gifts at once.

**Income is not proven complete.** `ASSUMPTIONS` in `walk.rs` lists things left out: extra Daily Dungeon runs, guild
donations, booths, mop-up break rewards and free chests. For milestone 2, check it against `item_flows` in the database, and
against what the 23 and 26 December captures show was gained.

## Next steps
1. Give the planner a real account state next to its expected one: each gear piece, skill and slot, relic, Fantomon,
   companion, dish, Visage and extra stat. All of it is already in `captures\live_1226_stats_account.json`.
2. Rate Power with the builder's rules, so that there is one Power calculation, not two.
3. Let the days ahead change that real state. Open design question: how expected future drops and pulls join it.
4. Carry over map progress, cart levels and home level too. Power does not show these, so check them separately.

## Decided, do not reopen
- Plan the full year. Regions, rank-ups and season ends are checkpoints, never the goal.
- Compare paths by: strength at day 400 (fights won and by how much; Power is only a stand-in), then how early targets
  are reached, then season scores. Count what is still held at the end.
- No hand-written rules or weights. Every number comes from tables, game code or a capture; anything else is marked assumed.
- Milestones are never forced. Forcing one in a test run is only a way to measure its price.
- Unknowns: average pulls from their odds, fairly low auction prices, future events left out and the plan rerun later.
- The account: top 100 in the arena daily, monthly pass, all dailies done, plays a Sorcerer.
- Search idea: an exact solver proposes, the simulator checks, and the solver's ceiling shows how far off we are. Untried.

## Tried and failed
- Do not add a correction that makes the total equal 413,748. It hides the errors above.
- Greedy "best Power per Dawnium today" is what exists now. The user rejected planning one day at a time.
- Selling advice without the rank check was wrong. Use the trade rule: Lavaborn Shards cannot be sold at Expert.
- Season 1 ends on 27 January; it does not start then.
- `captures\my_path.md` comes from the old method. Do not use it as advice.

## Limits
- No commit, push, stash, reset or branch switch unless the user asks. Other sessions share this folder.
- `captures\` is private: never print ids or account data, never publish it. Never touch the game or its servers.
- Query tables with `python scripts\q.py`; never open the raw exports. Add findings to `notes\facts.md`, append only.
- Player-facing text uses in-game names. Start each final reply with a spoken `**TL;DR:**` line.

## Check for milestone 1
1. `cargo build --release --bin guide` in `sim_port\rust` (about 3 minutes).
2. From the project folder: `python scripts\check_start_power.py captures\live_1226_stats` (seconds). It prints the table
   above and exits 0 only when **every source** and the total match. Today it fails, as expected.
3. `cargo test --release` in `sim_port\rust` still passes.
4. Repeat on the 23 December capture, so that it is not fitted to one account state. It has an account file but no
   plan input yet; `scripts\plan_from_account.py` makes one. That script decodes the whole recording: it was still
   running after 2 minutes on the 26 December one, so run it in the background. It also overwrites `_plan.json`.

Report: start with `STATUS: DONE`, `BLOCKED (reason)` or `IN PROGRESS`, then what changed, what was checked, what is left.


## Income sources (added 26 Dec)
- `python scripts\income_check.py` lists every paying table the planner does not read, with a reason; it exits 1 when a new one has none. 133 paying tables, 48 named in planner code (not proof all of each is counted).
- Not counted yet: guild (map hang-up, fight rank and result, guild boss), team challenge awards, bounties, rankings and mail, map extras, one-time awards. Also in read tables but left out: extra Daily Dungeon runs, guild donations, booths, Material Realm node break bonus (about +17%, MU002), free chests.
- Still to work out: 27 event tables (which run, and when) and 5 map-loot tables (maybe already in entity_rewards.csv).
- Home animals and leaf piles are now counted (`home_rewards`). WASM not rebuilt.
- Companion visits fixed (26 Dec, AF022): two a day, and incoming gifts now raise affinity (they were dropped in the bag). Companion Power on the start check rose to 44,288 against 26,678 in game; the gap is the standard account problem above, now larger.

## Real account start (26 Dec, AF023) - supersedes the double-counting and source table above
- Done: companions, relics, Fantomon counts, dishes, Visage, extra stats and gear sets come from the capture. 41 tests pass; full plan runs in 80 s.
- Left, by size (`python scripts\\check_start_power.py captures\\live_1226_stats`): Fantomons -24,763 (one level and curve per quality; real skill ranks ignored), skills -6,989 (aggregate model, not the held skills), relics -5,834 (relic sets and hit counts not carried), gear -3,744 (extra lines are pool averages), level -151. The builder's fighter.rs has the exact rules for each.
- WASM not rebuilt; nothing committed.
- Fantomons fixed (26 Dec, AF024): start gap +76, total now 397,402 of 413,748. Left: skills -6,989, relics -5,834, gear -3,744, companions +285, level -151. Ability-tree growth (PetAbilityFood) is not modelled.
- OPEN (26 Dec): day-400 Power went 72.7M (assumed Fantomons) to 110.5M (real Fantomons) although the Fantomon part itself is lower at the end (1.49M vs 3.06M); relics went 30.3M to 57.1M, level 210 to 220, slot 210 to 220. Cause not found: check before trusting any long-range figure. Also: slots 2-4 stay at their start levels (50/50/51) for the whole run, which is wrong. guide.rs now prints `parts` on the last day too.

## Trees, slot levels and the relic jump (2026-12-26, supersedes the OPEN day-400 jump item)
- Jump solved: a units bug (tree percent stats x10,000 in fights). Day 399 is now 73.6M (held Fantomons) vs 73.7M (standard).
- Ability trees are bought (builder `sources` writes the steps; walk.rs `feed_trees`), all four slots level (`feed_slots`), guild seeds count as their harvest (`crops` in planner_model.json).
- Not modelled: guild tokens beyond the free donation, plot tool levels, saving tokens across weeks for the T3 chest, trees of Fantomons gained later.
- Open: Ignis I wins 0% from day 316 to 399 (no island or relic set opens after it); Harpadia I walls days 216-255. Check the fight model there before trusting long-range figures.
- check_start_power.py: start 397,348 vs game 413,748 (skills -6,989, relics -5,834, gear -3,744).

## Guild income (2026-12-26)
- In: guild work, guild war lowest award, paid donations and tool rental as choices (walk.rs `donate`), Shop goods by building level (`real.guild_shop_level`, default 4), glyph bonus (`real.guild_token_bonus`, plan_from_account.py --guild-glyph/--guild-shop).
- Not in: guild war result awards, guild boss, gather bonus drops (Chrono Sand), plot tool levels, shop discounts, guild buildings levelling up over the year.
