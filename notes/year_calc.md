# The year calculator

`python scripts\year.py <input.json> --plan <plan.json>` makes, keeps and updates one saved day-by-day plan (rewritten 2026-12-29).
Needs both programs: `cargo build --release --bin strength --bin year_plan` in `sim_port\rust`.

- **No plan file (or `--new`)**: the running season first, a decision on every day, then on through each later season,
  each replanned from inside the season before so that something is saved for it (FG087). The file is
  saved after every season and usable from the first one; the same command later takes an unfinished plan further.
- **Plan file there**: the plan is replayed to the day given, with every earlier update on its own day, and what the input reports is
  laid on top. Nothing differs: the plan stays as it is, byte for byte. Otherwise a search of `--refresh-seconds` (15) to the end of
  the next season edits only what the changed items pay for; the new plan is taken only when it plays better. About a minute.
- What an update may say: `day`, `inventory`, levels that differ from a new account's, `inventory_exact` (what is not listed is not held).
  Items not named are taken as the plan expected them.
- The checklist (user's rule, 2026-12-29: checked = bought, unchecked = not bought, both can be changed later). `--json` gives `todo` {day: {what: times}}:
  limited purchases and runs in whole ones, upgrades in levels. An update may carry `done` in the same form, always the whole list from day 1 on; what is
  missing there was not done (today: only what is checked counts). `marks` compares it with what was taken as done, `remark` gives the price back, takes the goods
  and frees the limit, `due` wants it again. A reported `inventory` or level wins. Without `done` everything planned counts as done.
- The plan looks one season past the tables: season 7 is played a second time on days 619 to 719 (`stand_in.py`, FG178). Those days count when a plan is judged and are never shown (`REAL_LAST`).
- A new plan (`--new`): `draft` plans all seasons one by one with the solver; `by_season` then works out every season with the next one behind it, `SEASON_STEPS` steps each, plays the whole plan with every fight won and keeps what is better so (saved after every season; the first season that does not gain ends this part); then all days are worked out together (`planner/yplay/lp.rs`, `year_plan.exe whole`), step by step: pieces that
  move up to 14, 7 and 3 days side by side, the best one kept, every fight fought, then the next step (facts FG163). Saved after each step (`stage` 0 until it is
  done); the same command without `--new` goes on where it was cut off. `--start-from <plan>` begins with a saved plan instead of a draft. `--seconds`: no new step after that.
- Fights are played on `--threads` engines side by side (`Strength.side_by_side`); the answers are those of one engine.

## How it works

1. Each file in `scripts\year_calc\systems\` declares its system as costs, gains, gates and income, read from the tables.
2. `frame.py` `play()` is the judge: it carries a plan out day by day in whole levels, buying only with what has arrived, with the exact
   Power of each evening. Score = average log Power over all days (0.01 is about 1%).
3. `frame.py` `solve()` (a linear program, interior point) only makes the starting plan for a season. Its numbers are never shown.
4. `sim_port\rust\src\bin\year_plan.rs` improves the plan by edits, each judged by `planner\yplay.rs`, a copy of `play()` in Rust.
   `python scripts\year_parity.py [plan.json]` shows the two are equal: **run it after any change to `play()` or `yplay.rs`.**
5. `year_calc\search.py` holds the plan file format, the hand-over to Rust and the step from one season to the next.

6. `year_calc\slots.py` `by_slot()` cuts every level of gear (5), skill (8), relic (20) and their Season Levels into one step a slot, after the
   account is built. Such a ladder counts slots: level 12 with 2 of 5 pieces at 13 is 62. The engines are asked `12.2` for that. The slots ahead are those
   that add the most Power. Saved plans without `slots` are converted by `search.read()`; always load a plan with it.

A name in `c.uses` must not depend on how many days are planned, or saved plans lose the entry (the Guild Shop did, FG086).

## Adding a system

Write `scripts\year_calc\systems\<name>.py` with `add(c, start)`, put it in `INSIDE` in `systems\__init__.py` (after any
system whose ladder it names) and take its line out of `OUTSIDE`. Use only these:

| It is | Declare |
|---|---|
| Something with levels | `c.ladders["name"] = Ladder("name", start_level, steps, block=...)`; `steps[i]` takes level i to i + 1 |
| A level's cost | `Step(cost={item: n})` |
| What it pays once / every day after | `Step(gives={item: n})` / `Step(flow={item: n})` |
| A gate | `Step(needs=[("rank", 5), ("level", 60)], day=47, power=...)`; `within="level"`: never above the player's level (same blocks) |
| Nothing to decide, take it when it can be had | `free=True` |
| Daily income | `c.income(item, a_day, ("level", 20))`, or without a gate |
| Income on one date (an event) | `c.once[day, item] += n` |
| Trading one stock for another (a shop line, a tool) | `c.uses["name"] = Use("name", cost={item: n}, flat={item: n}, needs=[...])`; `scaled=` for yields the rank multiplies |
| Most that can be held | `c.hold[item] = n` |
| Where a limit comes from | `c.limit("what", "TbTable")`, one for every gate and cap |

Items not in `FOLLOWED` (`tables.py`) are dropped as having no use: add a new currency there first.
If its levels change Power: give the ladder `strength=True`, add its name to `LADDERS` in `strength.py`, and read it in the `P` line of
`sim_port\rust\src\planner\strength.rs`.

Power from Season Levels is in since 2026-12-28 (`strength.py` sends them to the engine as an `S:` word, FG020), and so are the Daily Dungeon tiers behind a Power gate (`Calc.tiers`, FG021).

Check of a new system: the run ends without an error, its limits are in the printed list with their tables, and two runs print the same.

## What is still open

- With `--region-power` the solver may take part of a region block with part of its Power, so its plan runs ahead of the playback.
- Rank materials that no monster drops (40500-40503) count as picked up once a region with them is reached.
- 150 Stamina on day 1 is assumed, as in the old planner. The Vault's 30 Stamina a day is user-measured.
- An account that is not new: region progress is guessed from its level. Only the day-1 input was run.

## Result for the day-1 input (2026-12-26)

- Two runs print the same. A separate check from the raw tables found no cap, date or stock broken on any of the 399 days.
- Saint III on day 338 (old planner: 399). On day 399: level, gear and skill slots 220, relics 22 (old: 210 / 220 / 210 / 22).
- The old planner's account with these levels has 80,427,896 Power at the end of day 399, against 75,341,966.
- Early on it is behind (day 12: about 10% less Power than the old plan on the same relics), as shops and events are not inside.
- Even a run that buys everything at once reaches every cap by day 399, and 76M Rolla is left over. Without fights, dates
  decide day 399, so the fight check comes first.

## Full list of what is still to add (checked against every paying table, 2026-12-26)

Method: every table in `item_flows` that pays Rolla, Dawnium, Stellatie, Stamina, tools or sand, against what is inside or in `OUTSIDE`.
The scan cannot see rewards that only the server knows. Totals are table sums over all rows, not what one player gets.

Not on the first list, found by this check:

| Source | Table | What it pays |
|---|---|---|
| Main quests | TbTaskInfo, TaskType Main | in the planner for the maps it walks: 3,030 Dawnium, 239 Stellatie (FG016) |
| Side quests | TbTaskInfo, Branch | 489 Stellatie |
| Seven-day tasks | TbTaskInfo, TbSevenDayTaskScoreRewardInfo | 10,390 Dawnium, 868 Stellatie, badges, Bond Trinkets (check overlap with `events`) |
| Side islands (maps 15, 16, 18, 20, 22, 24, 26) | TbMapWorldAloneInfo | 1.98M Rolla and 2,000 Dawnium for finishing; map 16 alone has 43 regions. Opens 14 days after its server rank |
| Monolith Challenge | TbStageInfo BattleStele | 4,200 Dawnium, 117 Stellatie, Battle Essence chests |
| Big map bosses | TbStageInfo MapExploreBoss, TbMonsterSegmentRewardInfo | 11,000 Dawnium, 61 Stellatie, chests; 1,100 Dawnium by health share |
| Void Rift | TbStageInfo VoidFissure | 400 Rolla a stage, Auroral Badges; how often it pays is open |
| Bounties | TbArrestMonsterInfo | Rolla and Affection Token each |
| Team Challenge | TbTeamChallengeAwardInfo and Domain tables | Rolla, Stellatie, badges, Covenite, by rank |
| Destiny score | TbDestinyScoreAwardInfo | Stellatie, badges, Bond Trinket |
| Chaos Invasion (Demon King) | TbDemonKingTopInfo, TbShopInfo 102 | in the planner (`systems/chaos.py`, FG024) |
| Mail by server day, surveys, community links, fireworks | TbMailSendTimerInfo, TbQuestionnaireInfo, TbCommunityInfo, TbMapFireworkInfo | small; US availability to check |

Check before adding quests: whether region `loot` in the model already holds any of them.
Paid-only tables (gift packs, top-ups) stay out, except the monthly pass.

## The guild, classes and what was bought (2026-12-28)

- `guild.rs` runs the guild's buildings and Library by day; `classes.rs` turns prayers into class levels. Both only give dates and levels, `strength.exe` answers them (`G`, `PP`, the `<classes>` word).
- `--json` also writes `used`: how often the plan used each option, by day. It shows what the solver chose to buy.

## Changes of 2026-12-29/30 (after the outside review; details and checks in `planner_review_checklist.md`)

- **Areas** open in the order of `region.py` (neighbours, entry conditions, main path), each at the least Power that wins the fights in its way (`open_areas` and `settle` in `year.py`, facts FG125 to FG128). The recommended Power (`--region-power`, default 1) is only the first guess; barrier doors keep their own Power.
- **Fights**: `verify_fights` in `year.py` plays every fight of every opened area with the arena engine (`planner/grid_gate.rs`, pack `sim_port/data/planner_fights`). A lost fight on the way in raises the area's Power; any other is put off with its loot. After a game update the pack must be exported again (`sim_port/export_planner_fights.py`); not yet part of `update_game.py`.
- **Income**: side islands (`side_areas`), hunts tier by tier, chests opened where they are paid (`tables.chest`, choices in `systems/boxes.py`), relics and Technique shards under other names (`worth`), commissions' Affection to their own Companion, Mysterious Merchant relics, event conditions by region and release.
- **Update**: same look-ahead as a new plan; marks are booked together, so nothing comes back for free.
- **Solver**: dates at least 4 days apart (`frame.py STEP`); it only starts the search.
- Changing `planner_model.json` needs both engines rebuilt (`strength`, `year_plan`) and new plans.
