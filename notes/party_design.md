# Party / team design for the Rust engine (DRAFT, nothing built)

Revision 2026-12-18: §13 folds in `sim_port\rules\out\party_content.md` (facts PC001-PC004). Where §13 and an earlier section disagree, §13 wins.

Status: draft for the user's answer. Written 2026-12-18 by the Rust-engine session. Every number below that comes from a table is marked
**T** (table/code-verified), **U** (user-stated), **A** (assumed/unverified). Model output is not checked against the real game.

## 1. What the user decided (U)
- The team is an **input**; the user cannot predict it. Allies come from a generated/preset list that depends on the player's own stats: own level, above, or below.
- Allies use the **same targeting and turn behaviour** as the player: "you, but different" = stat sheet + class/skill list on the same rules engine (`sim_port\rules`). No separate ally AI.
- In team fights **support value rises**: heals, shields, damage cuts are judged by deaths avoided or damage soaked for others. Sage-like classes get a damage list and a support list.
- Tier lists: a **solo column** plus **role-based stand-in teams** (damage dealer, tank, healer at a chosen strength). An exact lineup replaces the stand-ins once the player enters their real team. 4-player content has other players, so only stand-ins there.
- Also: pet team mode (partners in party, whether the player's own heal counts as an ally cast for Mandragora, Terragon's attack cut on allies).

## 2. What exists today (code-read, T)
- `battle.rs::run` already takes N units with a `side`. Each turn: `foes` = live units of other sides, `mates` = live same-side units except self. `pick`, `act` (Healing Touch picks the lowest-HP-fraction mate or self) and `pet_trigger` already receive `mates`. So friendly units need **no engine change** to exist.
- `Game::team()` builds `[you(+pet), partners...]`; partners are `Game::ally(name)` = `partner_base` + `partner_skills` (6 named partners: Killian, Hermes, Qin, Akane, Karlos, Chief). Slots come from the stage: `Spec::Pve.slots` (from `TbStageInfo.SupportTeam`). PvP: 0 allies.
- Fights report **ttk and ttd of unit 0 only** (you). Enemy hits are area hits on the first `area` foes by list order: **no threat/taunt, target = list order** (T, current model). A second friendly unit therefore soaks hits only by standing earlier in the list.
- The planner Python path (`battle_sim.py`) has the same behaviour; the Rust port is bit-identical to it, solo and with the party (the `team` Spec path is covered by the 270 game_parity fights; Geocrusher with the 3 fielded partners).
- `sim_port\rules` (rules engine) has **no party concept** (grep: no ally/team/party). It is a rule-by-rule engine for the grid fight; the party rules below must reach it only through its skill/rule tables, not a new AI.

## 3. What the tables say about partners and teams
| Fact | Status |
|---|---|
| Partner fighter stats = role curve (`PropGroupId`) at partner level × class factors + passives; **affinity is not an input** (facts C005) | T (code) |
| Partner fighting level: `NpcLevelCalcRate 0.5`, `NpcMinLevel 20`, `NpcMaxAddLevel 5`; the actual rule is server-side. Model uses player level | **A** (C006) |
| 6 partner classes in data (`model.partner_ids`); skills from `TbNpcProfessionDetailInfo`/`TbNpcLevelDetailInfo`; 8 partner skills modelled, others panic | T for table, A for AI |
| Which partners are fielded | U: unknown; user wants it as input |
| `TbStageInfo.SupportTeam`: 3,634 of 9,266 stages allow a team (flag); partners fill free slots up to the mode's `TeamMaxPlayer` | T |
| `TbGamePlayModeInfo.TeamMaxPlayer`: DailyDungeon 4, VoidFissure 4, DemonInvade 4, TeamChallenge4v4 4, TeamChallenge2v2 2, JointStrike 2, Roadblock 4, ExploreBossTeam 4, BattleStele 4, SecretArea 6, ActivityDomainBoss 8, FreeBattle 8, BattleRoyale 30. `NeedFull` = 1 means the team must be full before start | T |
| Whether a partner slot may be taken by a human vs an NPC partner, and how the server fills a party | **A** (server) |
| Which stages are 4-player human content vs partner-fillable | not separable from tables; needs the user's word | **A** |
| Boss target choice (who a boss hits in a team) | **A**: model = list order; game rule not in client |

Open table checks I have not done (will do first when building): the list of all partner skills with their `ally_heal`/shield/buff effects; `TbNpcInfo` roles (damage/tank/healer) for stand-in picking; whether any partner skill is an attack cut on allies (Terragon is a pet, not a partner: see §8).

## 4. Data model
```
Fight spec  : { foes: ..., mode: "solo" | "team", mode_id: "DailyDungeon"|..., slots: n }
Team input  : [ Ally, ... ]            // up to slots-1 allies, in order
Ally        : { kind: "partner"|"standin"|"player",
                name | role,            // partner name, or role = "damage"|"tank"|"healer"
                cls,                    // class whose skill list runs
                skills: "damage"|"support"|[ids],   // which of its lists
                stats: {...} | { from: "you", level_offset: -6..+6, strength: 0.6..1.4 } }
```
- Friendly units = `Unit { side: 0 }`, appended after you (index 0 stays you). Nothing else in `battle.rs` changes.
- **Stand-in stats**: build from the player's own sheet, so the list "depends on your stats": `ally_stats = character(cls, level + offset)` with the player's own relic/pet bonuses scaled by `strength` (1.0 = same gear quality as you). Level offset uses the existing level-prop curves (same path as `partner_base`). A weaker player to carry = negative offset/strength; stronger = positive. **A**: gear-quality scaling by one number is a simplification.
- **Entered lineup** = list of full stat sheets + class + skill list (from the profile: partners, other players' screenshots later). Replaces stand-ins with no code change: same `Ally` shape.

## 5. Ally behaviour (same rules as the player)
- Targeting and cast choice use the same `pick`/`act`; allies of a class use that class's loadout. No new AI. **Support lists**: a class with both damage and support Techniques gets two loadouts (damage list, support list) chosen by the ally's role. The player's own choice of list is the existing loadout input.
- Support value is **measured, not weighted**: the score of a fight is the team outcome plus per-unit accounting already in `Unit` (`dealt`, `healed`). New counters needed: `soaked` (damage absorbed by shields/heals on others), `saved` (an ally that would have died). Score = team win/loss and the player's ttk/ttd as today, plus for the support item: Δ(deaths avoided) and Δ(damage soaked) vs the same team without the item. This is the "judged by deaths avoided or damage soaked" the user asked for.
- Bosses hit by list order today. Team realism needs a **taunt/threat rule**: tank first in list = takes area hits first. Until the game's rule is known (**A**) the model lets the team order be an input (tank first), and reports sensitivity (tank first vs you first).

## 6. Stand-in roles and strengths
| Role | Class stand-in | Skill list | Notes |
|---|---|---|---|
| Damage | player's class or Sorcerer/Duelist | damage list | strength 1.0 default |
| Tank | Knight | tank line (shield/DR) | goes first in order |
| Healer | Sage | support list | heals lowest-HP-fraction ally (already how `ally_heal` picks) |
Default team in a tier list column: you + damage + tank + healer (4-player content), you + 2 partners (partner-fillable). Strength presets: weaker (level −3, 0.8), same, stronger (level +3, 1.2) as a first set; **A**, to be changed by the user.

## 7. Tier-list needs
- Relic page (`web\compute.js`): needs `ttkTtd(cls, stats, fightSpec, pvp)` with a `team` list on the fight spec; the page shows **Solo** and **Team (stand-ins)** columns; "Your team" column when the profile has a lineup. Gains are computed as today with `withRelics`, wearing the item on **you** only.
- Technique search (`tsearch.rs`): team score optional, same hook.
- Pets (`petrun`): add `party` to the fight spec; solo vs team = pet planner's modes. Spec agreed with the pet session (§8).
- Region checks (`region.rs`): team shows only for stages with `SupportTeam=1` and `slots > 1`.

## 8. Pet team mode (to settle with the pet session, not decided)
Questions the pet session owns: which partners are in the party; whether the player's own heal casts count as an ally cast for Mandragora (the current Rust patch `sage_pet_trigger` makes a **Sage's** ally heal fire `pet_trigger` for itself; this says nothing yet about *your* heal landing on a partner); Terragon's attack cut on allies (modelled how? the pet has no per-ally effect list in `PetCfg`). Rust side: Mandragora's trigger "ally" fires when any friendly unit casts (not only you) once partners exist; that is one extra call in `act` for each ally cast, and is expressible with the existing `mates` list. Needs the pet session's rules before any code.

## 9. Content differences
| Content | Party | Notes |
|---|---|---|
| Solo PvE (Golem, region bosses) | 0 allies | today's model, unchanged |
| Partner-fillable team stages (`SupportTeam=1`) | partners or stand-ins | allies are NPC partners; user lineup applies |
| 4-player human content (DailyDungeon, VoidFissure, ...) | stand-ins only | other humans unknown: stand-in roles with strength presets |
| Crucible / Fantasia-type survival | **A**: needs mode rules (waves, no revive) from the rules session | design after the first two work |
| PvP 1v1 (Arena) | none | `slots = 0` already |
| TeamChallenge 2v2/4v4 | player team **vs enemy team** both unknown | needs both sides as inputs: the same `Ally` list on `side 1` (engine supports it) |

## 10. Rust / JS / WASM parity plan
1. **Python reference first**: extend `battle_sim.py` only through the existing `team` path (no new Python behaviour); stand-in generation is **new** and lives in Rust only. Parity for what already exists: record Python team fights (3 partners, Geocrusher) → Rust must match bit for bit (already part of `game_parity`).
2. For new behaviour (stand-ins, `soaked`/`saved` counters, threat order) there is no Python twin. Checks instead: (a) invariants (adding a no-op ally changes nothing; reordering allies only changes hit order), (b) the JS/WASM shim `RustGame` returns bit-identical results to native Rust (`compare_rust_game.mjs` extended with a team spec), (c) golden recordings of the new Rust output, checked into `sim_port\data\battle_rec`.
3. `RustGame` (`engine\rust_game.js`) gets `stage(sid, {team: [...] })`; `compute.js` passes it; `compare_valuer.mjs` extended with a team column.
4. New mechanics also go into `test_rust_parity.mjs` per the standing rule when they touch the rules engine.
5. Python/JS reference code stays until the user confirms.

## 11. Decisions needed from the user
1. Default stand-in strengths: levels −3/0/+3 and gear ×0.8/1.0/1.2: OK, or other?
2. (answered by PC006: table-driven lists 7/8, see §14)
3. Which content gets a team column first: partner-fillable stages (Geocrusher etc.), or the 4-player stand-in view?
4. Is the **player's** score in a team fight still ttk/ttd of you, plus the support metrics above, or should the team's time-to-kill/time-to-wipe be the headline?
5. Pet team mode: wait for the pet session's rules (they asked me to hold) before building Mandragora/Terragon.

## 12. Build order (after approval)
1. Table checks (partner skill list, roles) → facts entries.
2. `Ally` input + stand-in generator in `game.rs`; `team` on fight specs in `api.rs`; recordings.
3. Counters `soaked`/`saved`; team score in `game.rs`.
4. WASM/JS: `RustGame`, `compute.js` team column, parity scripts.
5. Pet party (after the pet session's spec). Crucible/Fantasia after the rules session's mode rules.

## 13. Revisions from the party-content research (party_content.md; T table, D in-game text, A assumed)
1. **Roles are our construct.** The game has no tank/healer/damage roles (T). Allies in team content are other **players** (D); the only role-like table data is the Daily Dungeon contribution weights (Knight damage-taken 0.65; every class values cure only 0.1-0.2). So stand-in roles (§6) stay as presets but are labelled "model stand-in, not a game role", and the **tank-first order is an input, not a rule**.
2. **Stage chain with HP carry-over (NEW, biggest change).** One stage = one wave (only 74 stages have more). Daily Dungeon, Void Fissure, Demon Invasion, Battle Stele, Joint Strike chain stages; HP, shields and **deaths persist** (`UsePlayerHp`=1), a Bonfire room heals/revives (size unknown, A); auto-route goes to the Bonfire at team HP <= 75% (T). Engine input: `chain: [stage...]`, a `carry` state of allies' (hp, shield, dead) between runs of `battle::run`. `run` itself stays one wave; the chain lives in `game.rs`. Fantasia Ascent is solo with per-floor HP reset (no allies).
3. **Party sizes (T)**: 4 Daily Dungeon / Void Fissure / Demon Invasion / Battle Stele / Hieromon trial, 2 Joint Strike (Warrior + Mage only), 6 Secret Area, 8 Free Battle. Replaces the loose list in §3.
4. **Strength presets** (§6): add **0.85 "carried"** (in-game Eligible Carry: teammate at <= 85% of your Power, max one per team, D), 1.0, 1.2. Replaces my earlier -3/0/+3 level guess; level offsets then follow from the strength via the Power curve (A).
5. **Counterfactual helper**: a paired-run helper (same seed, item off vs on) and counters `soaked`, `saved`, deaths per run, rooms cleared. Sage comparison = two separate lists (damage list, support list), each on its own axes; never a blended number (the game itself weights cure 0.1).
6. **Heals depend on the target**: `BeCureAdd`, max HP and the cure soft cap apply to the receiving ally, so stand-ins need real stat sheets (already in §4). Check: Rust `Unit` heal path uses caster's CureAddPercent only; the target's `BeCureAdd` term is a gap to verify before allies receive heals.
7. **Plan per stage-type group** (17 groups, T): a Sage keeps a separate saved loadout per mode; no in-fight switching in the tournament. The fight spec carries `loadout_group`.
8. **PvP (only after PvE team works)**: `pvp` flag already drops the level/rank gap in the Rust core (checked by parity); still missing per the research: always-on Power-gap suppression, PvP prop scale applied to **heals and shields** (and damage), two full teams as inputs (side 0 / side 1 `Ally` lists), 100 rounds, unknown tie rule, optional round-12 status preset (A). 4v4/2v2 is server-played from locked stats (D): inputs only, no brackets/betting.
9. **Not found, stay as flagged inputs (A)**: enemy target rule (threat/taunt), enemy scaling by party size, Hieromon boss scripts, Bonfire heal size, partner fill rule for `SupportTeam=1`, Crucible-of-Hieromon table link.

### 14. Update from PC006 (main session, 2026-12-18)
1. **Enemy targeting is table-driven, not list order** (order of rules T, weighting A). Most monsters use `TbAiPriorityInfo` list 7 (most targets with a status first, then most targets hit, then shortest distance, then shortest move); close-range monsters list 8 (least movement to a near target); about 80 of 1,860 skills override via `TbSkillInfo.AiPriorityId`. Taunted enemies target only the caster and cannot use ally-targeting skills; "Prioritized as Attack Target" (some Hex skills) and decoy clones attract hits.
   Consequence: this **answers question 2** (no need to hunt for a threat rule) but the party model now needs **real grid positions** and a `taunt` flag per unit. The Rust core today has no positions: a hit takes the first `area` foes by list order. Needed: unit position (x, y), distance/move cost, list-7/8 rule order as a comparator, and per-skill override. The rules-engine session already reads these lists for the player, so the position and AI-priority code should be shared or ported from there (coordinate; I do not touch `sim_port\rules`). Until positions exist, tank-first order stays a labelled input.
2. **4v4/2v2 tiebreak (D)**: ends when a team is wiped; at the round limit (100) or 12 minutes, more survivors wins, then higher total remaining HP percent. Replaces "tie rule unknown" in §13.8.
3. **Revives**: Resurrection revives a dead ally once per battle; dead allies stay dead between rooms; the campfire revives and heals everyone (replaces "size unknown" for revive, heal size still A).

### Updated build order (after the user's answers)
1. Table checks (partner skill list; BeCureAdd path in heals) -> facts.
2. `Ally` input + stand-ins (0.85/1.0/1.2) in `game.rs`; `team` on fight specs in `api.rs`.
3. Counters + paired-run helper; team score.
4. Stage chain with carry-over (Daily Dungeon first via room tables).
5. WASM/JS (`RustGame`, `compute.js` team column) + parity (§10).
6. Pet party after the pet session's spec; PvP team branch last.

### Decisions still open (relay to the user)
The five questions in §11 stand, with two changes: Q1 now asks about the 0.85/1.0/1.2 presets; and a new Q6: first team content to model: Daily Dungeon chain (4 players, most data) or a single-stage team boss (Hieromon trial)?
