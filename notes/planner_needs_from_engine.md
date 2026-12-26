# What the planner needs from the unified engine, and what is still typed by hand (2026-12-26)

From the spend-decisions session. Goal (user): from their own account, an effective path to day 400.
Read from code today, not tested in game. Paths are under `sim_port\`.
`ue_planner_character.md` is older: class lines, mop-up use and third classes have changed since.

## 0. What the user wants from planner and engine
Stated 2026-12-26: "what do we need to get the strongest at every point in the game where it really matters?"
The wording below is this session's reading of it, built on the user's earlier rulings; not yet confirmed by them.

**Aim:** from their own account, free play first, be as strong as possible whenever strength decides something, and
never pay for today with a weaker later.

**The moments that matter** (engine finds them from tables, with their dates and what they ask):
next region and its bosses; rank-up; next class (levels and tutor) and its new skills; season end (score);
events, arena and team content while their rewards are open (teammates: real players at about the user's level).

**At each moment:** can we win, by how much, and if not the cheapest way and the earliest day. Judged by
thresholds (survive one more hit, kill one turn sooner), not average stat gain; surplus is nearly worthless.

**Between moments:** grow fastest for the class played; use what would go to waste; keep what has a better use
later; do not put into season-only power more than score and the season's fights need; prepare the next season.

**How it answers:** what to do today and why, what is being saved for which moment, and a few roughly equal
play styles with what each gives up. Within about a minute. Nothing hand-set; anything assumed is marked.
Fights must match the game exactly where the data allows.

**Where today's planner falls short of this:** it averages Power over every day of the long run, so it does not
aim at any moment; it judges by Power, not thresholds; it offers one path.

## 1. What the engine must give the planner
1. **Account to unit**, any class of the four lines, from: class and every held class level, level/rank,
   gear pieces and "+" level, sets, gems, all 20 relics, skills with ranks and slot levels, Fantomons (stats and skills),
   companions, dishes, statue, appearance, Astral Pact, season levels. One assembly, used by both Power and fights
   (today `combat::power()` and `combat::account()` differ).
2. **Loadout choice**: best 4 active + 4 passive from the skills the account owns (or is expected to own after N prayers).
3. **Skill value**: what an unlock or rank-up adds, so prayers are judged by skills as well as class badges.
4. **Effects, not only stats**: relic, set, gear, Fantomon and companion procs, or Power-only scoring stays wrong for them.
5. **Stage answer**: can this unit win this stage (rule set, monsters, teammates), and by how much; the cheapest
   missing stat if not.
6. **Speed**: a 214-day plan asks about 450,000 Power checks and 1,900 fights (38 s, 400 days 66 s). A slower fight
   needs caching by build, and Power must stay cheap. Deterministic for a fixed seed.
7. Runs in the builder/WASM route without hand-set numbers.

## 2. Hand-set in the planner or builder (should come from tables or the engine)
| What | Where | Replace with |
|---|---|---|
| Four Mage skills as everyone's kit | builder `account.rs` `KIT` | engine loadout per class |
| Skill slot ElementMaster x "charms by rank" | `combat.rs` `account()` | engine unit stats |
| Gem socket weights | `walk.rs` `gem_weight` | engine marginal value |
| Chest pick of a relic without fight value (HP/Defence worth 0) | `walk.rs` `relic_use` | same |
| Fantomon team by rank | `combat.rs` `pet_team` | owned Fantomons |
| Gear sets: the best two pairs are simply owned | `combat.rs` | sets owned from drops |
| Gear quality Blue/Purple average; item level = player level | `combat.rs` | gear drop tables, account |
| Companion affinity and class level schedules (fallback) | builder `world.rs` | account |
| "Chest/event class = Mage" | builder `chests.rs`, `events.rs` | per class (effect negligible) |
| Season skill/gear lookahead: walk runs 2 seasons ahead, chosen by test | `decide.rs` `plan_seasons` | judge over the whole dated run; user dislikes this |
| Server start 2026-12-12, region US | builder `events.rs` | the player's server |

## 3. Assumed because the client may not hold it (keep, but show as assumed)
Play hours per day; map XP per object; tap yields; stamina at start; one home visit, one blessing card a day;
merchant visit odds (`planner.rs` `MERCH_VISIT`); vault discount odds; auction buyers; Daily Dungeon teammates
equal to you, grade S; all dailies, events and boards always finished; lower-class pity trigger.
The list the planner prints (`walk.rs` `ASSUMPTIONS`) is partly out of date and needs a pass.

## 4. Gaps in the planner itself (not the engine's job)
- Not a full search: one day at a time, each purchase priced over later time. Nothing proves the path is the best;
  compare rival strategies as whole runs (16 cores, one run each).
- Not counted: premium prayers paid back by standard prayer score (about +10%), skill value from prayers,
  holding prayers for a new class's skills.
- Not read: extra Daily Dungeon runs, guild donations, booths.
- Starting from the user's real account: `guide.rs` replays a standard account to the server day, then applies what
  is entered. A true path needs their gear, skills, relics and companions (screenshot import, later).
- Uncommitted.
