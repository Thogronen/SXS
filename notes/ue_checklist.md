# Unified engine checklist (2026-12-25)

Short working list. Full detail: ue_ledger_ranked.md (about 450 open items), ue_formula.md,
ue_status_rules.md, ue_buff_rules.md, ue_mode_rules.md.

## First (user, 2026-12-26): how do I progress my own account? Team combat after that
- [x] P2a Upgrade list for today from the real account, exact Power per step: `python scripts\upgrade_list.py captures\X.pcapng` (captures\upgrade_list.md, private), with stats, stamina (--stamina N) and mop-up tools. Not in it: ranking by fights, hold-or-spend, buying/selling.
- [ ] P2b Goal = section 0 of planner_needs_from_engine.md (moments that matter). Next moment from tables: map 13 (Aqualis) level-74 region, recommended Power 431,000; can the account win it, by how much, cheapest way. Numbers must come from tables; say what does not.
- [x] P1 Your account becomes a fighter (Power and stats exact, solo Technique damage within 0.02%)
- [ ] P2 'What next' list: change one upgrade at a time, rebuild the fighter, compare Power and fights, rank by what it costs you
- [ ] P3 Check what that list relies on: Techniques, Charms and Fantomon you own but do not equip
- [ ] P4 Path to day 399 from your account: first version runs (scripts\plan_from_account.py, ~70 s). Carried: level, rank, class levels, lowest gear +, lowest slot level, bag, relics; Power 410,780 vs real 413,748
- [ ] P5 Rest of the account in the plan. Done 26 Dec: worn gear, main Fantomon XP, companion affinity, monthly pass (Power 419,208 vs real 413,748). Open: map progress, gear sets, owned Techniques and Charms, owned Fantomons and companions, carts, dishes
- [ ] P6 Plan fights and Power on the one engine with the account's loadout (G4a-G4f)
- [ ] P7 (user, 26 Dec) Judge choices by the whole 400-day run, not one day at a time: compare many full runs (~70 s each, 16 cores). Today a rule looks 2 seasons ahead; with the pass and real gear day 21 came out BEHIND the earlier run

## Gaps to close before commit and new baseline (2026-12-26, relayed by SXS Main)
Accepted: solo and party fights first, then PvP, then shared bosses; no minigames or story fights. Unchecked effects are built from the tables and flagged. Rankings use the planner's own character per island. Old engines frozen (delete only on a yes). Results must match exactly. The planner moves onto the engine once one-player fights work for every class. No commit until asked.

G1. Account to fighter (ue_account.md, sources B1-B24, in-fight C1-C11)
- [x] 1a Read every source from the capture: scripts\capture_account.py -> captures\<name>_account.json (private). Not found yet: Legion library levels (not in the game-start data read so far); Armory and companion talents are empty on this account
- [x] 1b Build the unit in Rust from the profile: `sxs-builder fighter . captures\<name>_account.json captures\<name>_unit.json` (sim_port\builder\src\fighter.rs): every Power source, Charm passive stats, the game's final assembly, the plan-0 Techniques and Charms. Not exercised on this account (listed in the output if present): gear blessing, sets, gems, special skill lines (special stat lines are built and checked), relic blessing, Astral Pact, Armory, companion talents, Legion library. Friendship bonus from relics is not coded (no owned relic has one)
- [x] 1b2 The grid engine fights the built character: `python sim_port\rules\use_fighter.py captures\X_unit.json` -> captures\fight\data.json + rules_surv.json (ranks, slot level per slot, sub rank, stats). JS and Rust identical on it (80/80: `node test_rust_parity.mjs fighter`, see its header); all other parity suites identical after the slot-level change.
- [x] 1b3 Technique damage against two recorded solo fights: 73 hits, formula matches within 0.02% (AF008). Charm and Fantomon hits not compared
- [x] 1b4 Power-gap rule in both engines, both directions; region given by hand with use_fighter.py --region (AF012). Planner and rankings do not pass it yet
- [x] 1b5 Stage export takes a half level (`207@75.5`): monster stats on the line between the two levels; matches the recorded Tidewolves within 1 (AF014)
- [x] 1b6 Charm stats were missing from every built fighter; fixed (AF012)
- [x] 1b7 Charm and Fantomon hits against a recording (AF013)
- [x] 1b8 The account's Fantomon (Zeioletus) in both engines, with its own level (AF014). Only damage-assist Fantomon; airborne effect and Fantomon Abilities not modelled
- [x] 1b9 Blocked knockback damage: 10% of max HP, at most 0.6 x ATK (AF014). Player side only
- [x] 1b10 Level difference truncated (AF014)
- [x] 1b11a Heals match recordings exactly (AF017)
- [ ] 1b11 Shields against a recording (same fraction-dropping rule likely, not checked); Charm trigger chances
- [x] 1b11b Source of the mid-fight max HP gain: Void Blessing cast on the team, exact (AF018)
- [ ] 1b15 LATER, with team combat: team buffs reach teammates (8 Techniques give only the caster; AF018)
- [x] 1b16 Buff flat parts of a built fighter use the sub rank and each slot's level (Void Blessing 12,272, exact; no effect on the current loadout)
- [x] 1b12 Monsters in exported stages DO attack, via the guest engine (`rules_stage --data --rules` for a built character). The 0-damage runs never switched it on; monster skill rows for those stages now extracted (AF015)
- [ ] 1b14 LATER (user, 26 Dec): all the other Fantomon paths. 3 damage ones (Falko, Terragon, Kels: same code, table-built, unchecked); 5 with other triggers (Boaro, Mandragora, Sylvaerie, Armopi, Herbote) after 1b11; Fantomon Abilities and the airborne effect too
- [ ] 1b13 Rebuild the rule files so the monster flat-damage fix reaches rankings and planner; then rerun what depends on them
- [x] 1c Power equals the server's number exactly (342,105). Stats checked 2026-12-26 against a stat screen (AF005): every line and Power (413,748) match, gear special stat lines included. Newest account: captures\live_1226_stats_account.json (level 75).
- [ ] 1d The same builder takes the planner's character per island, for rankings
G2. What the character brings that the grid engine lacks
- [x] Relic effects (C5): none exist in fights (AF006)
- [ ] Gear set 4-piece effects (C3, today typed); gear skills and rolls (C4, with Magma and the gear statuses); Fantomon assist and abilities (C6, this account: Zeioletus); fight-only dish and potion terms (C9). Gear sets and gear skills are not on this account, so nothing of them can be checked against it
G3. Movement (details under 5b below)
- [ ] Dashes, charges, teleports, Last Stand, Phantom Assault; Gale Dance +2 to allies; knockback checked against recordings
- [ ] 138 of 1,805 recorded casts start inside an enemy footprint; 11% of real squares unreachable (HM010)
- [ ] 43 turns with a skill ready but no cast; last-cast squares (45% match)
G4. Planner fights on the engine
- [ ] Replace the four typed Mage skills; dish and statue choice; only dishes you can cook and statues you can reach
From the planner (notes\planner_needs_from_engine.md, 26 Dec):
- [ ] G4a One assembly for Power and fights (planner's power() and account() differ); any class of the four lines, all held class levels
- [ ] G4b Loadout choice: best 4 Techniques + 4 Charms from what the account owns (or will after N prayers); what an unlock or rank-up adds
- [ ] G4c Effects, not only stats: relic, gear set, gear, Fantomon and companion procs
- [ ] G4d Stage answer: can this unit win, by how much, and the cheapest missing stat
- [ ] G4e Speed and deterministic: a 214-day plan asks ~450,000 Power checks and ~1,900 fights (38 s today); cache fights by build, keep Power cheap
- [ ] G4f Builder/WASM route with no hand-set numbers (that note's section 2 lists them)

G5. Every class, one-player fights (needed before the planner moves)
- [ ] All Technique and Charm ids of the released classes have a rules row (only 3 skins and unexplained 102xx/107xx ids lack one); having a row is not the same as correct: per-class check
- [ ] Monsters that dodge; air-combo flag; Power of Blight thunder damage (not in the client)
G6. Before the baseline
- [ ] (cargo test suite passed 26 Dec) re-export sxs_sim.json; rebuild web planner and wasm; rerun rankings

Later: team fights, companions, PvP modes, shared bosses, other modes.

## Working state (builder, 2026-12-26; read this after a summary)
- Run: `python scripts\capture_account.py captures\PCAPdroid_23_Dec_04_56_21.pcap` -> `..._account.json` (private, names resolved). Then `cd sim_port\builder; cargo build --release` and `sim_port\builder\target\release\sxs-builder.exe fighter . captures\PCAPdroid_23_Dec_04_56_21_account.json`.
- Game code: decompiled\src_Console\Common\*PropChunck.cs, BattleFormulaHandler.cs (CalcCombatRating*), ..\CombatRatingCalculateIntent.cs. Power of a chunk = CalcCombatRatingCommon(its props) unless the chunk overrides CustomUpdateCombatRating (Equip, Skill, Pet, Treasure do). Target Power 342,105 (23 Dec), 413,748 (26 Dec); both match.
- After the builder: feed it to the grid engine (stats + Techniques + Charms), then G2-G6. No commit without the user's go-ahead.

## Done
- [x] Completeness ledger built and ranked
- [x] Everyday stage rules (monster stats, class bonuses), applied automatically
- [x] Summons get the stage cuts and the damage increase
- [x] Arena numbers read from the tables (one balancing effect still missing, below)
- [x] Missing flat damage terms; element reductions were already there
- [x] Rules read for statuses, carry-in buffs and other modes

## To build, in order
1. Wrong damage formulas (ue_formula.md)
   - [x] Damage bonus and vulnerability added, not multiplied
   - [x] Monsters' self-buffs work
   - [x] Hellblood Frenzy second stage
   - [x] Lifesteal uses the healing bonus
   - [x] PvP skill scaling: each Technique's own scale, skill-rank catch-up by server day, survival cap, balance value (in one-on-one; see 5a)
   - [x] Smaller audit differences (ue_formula.md rows 5-9: HP-lost bonus, one monster cut, block/crit divisor, level gap over 20, turn speed by rank)
2. - [x] Carry-in buffs in both engines: 159 of 160 (Power of Blight only gets its stats)
   - [x] Fight tool picks the best dish and statue for a stage: rules_stage <stage> <build> --buffs
   - [ ] Planner picks them too: it still runs its own fight code, so this waits for the one engine
   - [ ] Only offer dishes you can cook and statues you can reach (account data); farm test stages have no stage type
3. Sorcerer gaps (your own Techniques are covered; what is left waits on other work)
   - [x] Cyclone's status removal: changes no damage
   - [ ] Monsters that dodge (Charming Glance): when the grid engine casts that skill
   - [ ] Gear skill Magma: when gear skills and their rolls are modelled
   - [ ] Air-combo flag, other users' removal conditions: with their own items
   - [ ] Power of Blight thunder: 70% on moving; damage amount is not in the client
   - [ ] Per map: monsters, rule set and the statues found there, in one place
4. Statuses (your own Techniques and Charms: all built from their text)
   - [x] Ember Flare: Scorching Flint (the one Charm effect still missing; same Blast Spirit assumed)
   - [ ] Gear skills (Laceration, survival, healing): gear skills are not modelled yet
   - [ ] Companion skills: with step 5
   - [ ] Monster statuses (Laceration, survival, healing blocks, pet energy): the monsters in built stages run
         through the arena monster code (royale.rs, rules_engine\guest.rs), which another session owns
5. Team fights (dungeons, events, Battle Stele, any shared content)
   - Rule (yours): teammates are real players at about your level or a bit below; Companions do not replace people
   Build order (grid engine; design draft: party_design.md)
   - [x] 5a One against one: rules_duel "<Techniques A>" "<Techniques B>" (both engines identical, rules\test_duel.mjs). Not checked in game
         Assumed: the two start 4 grids apart; when the game applies the whole-damage scales; reflected damage does not bounce twice
         Not yet: summons and ground effects are seen by their own side only; the PvP scale of triggered (Charm) hits and of heals and shields;
         balance value needs the rank number as an input; a different character (other stats) for side B in the command
   - [ ] 5b Up to 4 against monsters: Daily Dungeon, Void Fissure, Demon Invasion, Battle Stele, Overworld bosses, events
         Built: rules_party <stage> "<build 1>" ... up to 4 (Rust only; a team of one equals the solo fight on 16 stages). Not checked in game
         Teammate heals and shields built: each Technique reaches who its text says, with the Charms that act on the healed one, Resurrection and Rejuvenating Elixir. The caster counts as an ally (user confirmed 2026-12-25). Chain: 5 heals in all (table; the text says up to 5 jumps). The chain does not bounce straight back (table Back = false, read from the field's name and tooltip; not seen in game). Hallowed Aegis on a teammate lasts the table's 1 turn. Healers now move by the heal priority lists (facts HM001); shields for others now walk by their own lists, and the nearest-teammate tie-breaker applies to heals and attacks (facts HM002; neither seen in game). Base data sxs_sim.json not re-exported, so only stage files carry the lists. In traced 3-player fights the players often stand 13-19 grids apart, out of heal range. Overhealing rolls once per ally healed (assumed). Not yet: Void Blessing on allies; the debuff dispel of Healing Touch and Healing Radiance (missing alone too); summons as heal targets; teammates with their own stats; monsters cannot tell which player is hurt
   - [ ] Movement skills: only the leaps move the caster. Dashes and charges (Flash Dash, Forceful Charge), teleports beside an enemy (Flash Fire, Ignition Strike, Shadow End), Last Stand and Phantom Assault's step back leave the caster where they cast from (found 2026-12-25 from the code). Gale Dance +2 Movement reaches only the caster, not allies.
   - [x] First score of player walking against recordings (HM003): corrected replay (HM010): square 62% (last cast of a turn 45%; solo 61%), 90% hit as many as possible.
   - [x] Turns with no cast (HM006): stay when nothing is ready, walk closer when out of reach; no walk after support-only turns.
   - [ ] 43 recorded turns had a skill that could hit but no cast (stun or rebuild errors?).
   - [x] Skills that do not keep distance, and skills that prefer bigger enemies, are in both engines (HM005).
   - [x] Darkness Descends fires (HM006).
   - [ ] Last cast of a turn: players step back, but the exact square is often missed (45% match, HM010). Also 11% of recorded squares are unreachable on the rebuilt board, mostly because the replay still puts enemies on wrong squares (knockbacks, skill dashes).
   - [x] Monster summons of Technique creatures (Waterling, Flame Wolf, Treantling, Rock Rex, Crystalgnaw) get their stats from the summoner
         (the game's own formula). The summoning skill's rank is its item's, as are all monster skill ranks (1, 3 or 6). Other stage files exported before today need exporting again
   - [ ] 5c 2v2 and 4v4 PvP; Joint Strike (2)
   - [ ] 5d Bigger: Secret Area (6), Free Battle and domain bosses (8); Battle Royale (30) last
   - [ ] Companions, only where a slot is free: stats from their level and rank (monster formula), skills from a list per level band,
         Affinity changes nothing in a fight. The level they fight at is decided by the server (unconfirmed)
6. Modes
   - [ ] Event boss rule sets 112 and 113
   - [ ] Arena and Battle Royale sets, including the second balancing effect
   - [ ] Shared bosses, then the rest
7. - [ ] Items with no known user

## After building
- [ ] Rerun all rankings with real monster stats

## Yours
- [ ] Witch's Curse "DMG taken +50%": unconfirmed (formula says three times); not testing it for now
- [ ] Add your new items to this list

## Housekeeping
- [ ] Commit, once the other sessions have finished (only when you ask)
