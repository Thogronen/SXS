# Handoff: relic tier page and battle model (written 2026-12-16)

Read with `notes\facts.md` (B019-B040) and `notes\damage_simple.md`. Project rules: `CLAUDE.md` (read-only analysis; no commits; do not edit `data\sxs.db`, `scripts\q.py`, `notes\relic_tracker.html`, `notes\relics_all.csv` or the design canvas). The user wants a clear, free-to-play friendly page and is near their usage quota: keep it lean.

## Files
- `scripts\battle_sim.py`: model. `LOADOUT`, `SHEET`/`ASSUMED` (user's stats), `monster()`, `skill_element()`, `ttk_ttd`.
- `scripts\tier_page.py` + template `scripts\tier_page.html` -> `notes\relic_tiers.html` (self-contained, not published; send with SendUserFile). Build: `python scripts\tier_page.py`, 30+ minutes now, run in background.
- `scripts\grid_sim.py`, `scripts\replay_page.py` -> `notes\battle_replay.html` (Mage Battle Test on a grid; matches the game closely).
- Preview server `tiers` (port 8765, `.claude\launch.json`); stop it only if you started it.

## In progress
Done (checked and sent 2026-12-16): the rebuild with boss elements, class-line skill sets, "vs X" tags, grid layout.  If `relic_tiers.html` is older than `tier_page.py` or its bosses line is missing, rerun the build. Then check in the browser (desktop 1100 px and mobile 375 px, no console errors): grid columns by boost type, `vs Dark` etc. tags (faded when bosses never use it), "Bosses here attack with" line.

## Settled with the user
- Page: Region / Class / PvE-PvP switches, element tabs, Sets as its own view, mark-what-I-own, stars up to N, tiers SSS-D, grid with tiers down and boost type across. A tier list is a guide: flag conditional pieces.
- Skills are limited to your class line (starting class + later classes of it). Tables show no lock (UnlockProfession None).
- Class switching only at level 100 (about 4 weeks from 2026-12-16). Recommendation: Sorcerer.
- Skills start on cooldown; turns = rounds x sqrt(SPD) / 50.
- Battles mix attack types; bosses have their own resistances and weaknesses.

## How the "best set" was found
Every 4 of the 8 modelled skills of the line (70 sets), against each region's bosses, user's current stats, score = kill speed + 0.35 x survival time. Sorcerer: Flame Jet, Wind's Delight, Light of Dawn, Fiery Star Trail. Sage: Blazing Fire Ring, Flame Jet, Wind's Delight, Dark Bullet. Sorcerer 28% less kill time, survival about equal. Simulation only; hit counts and areas are hand-specified.

## To do (user asked)
1. Model the later class tiers' skills (first find which skills each later class teaches; not in UnlockProfession).
2. Let the character grow per region. Use each region's recommended combat rating (`data\entities\region_requirements.csv` recommended_cr, `notes\rating_model.md`) to estimate stats; today the same stats are used everywhere, so "when does a class start struggling" cannot be answered.
3. Summons and healing: absorbing damage plus proxy damage. Today summons only deal damage (no soaking) and healing restores HP.
4. Cross out stat lines on a card that the class cannot use (e.g. Physical Mastery on a Mage line: its chosen skills are elemental; element damage of elements the set never uses). Derive from the skill set, not a fixed list; Sage summon/heal skills are "None" element and passives can proc other elements, so check before crossing out. Physical Resistance stays useful (defence).

## Known gaps in the model
- EffectRate IS modelled, but only raises control chance, so it is worth 0 for a set with no control skill.
- Monsters never apply control, so EffectDodge is worth 0 against monsters.
- Boss special mechanics and passives (e.g. Dimensional Golem "Dark Elemental") not simulated; skills without a table coefficient use a flat fallback hit.
- Companions excluded from the page; task-relic effects not ranked.
- Survival weight (0.35-0.8 by class) is an arbitrary choice. Offered, unanswered: judge HP/Defence/resistance columns by survival only and Damage/Speed by kill speed only.
- Stars 1-4 interpolated; island-to-rank pairing inferred; slot bonus applies to main and element stat in client code, not compared with the in-game stat screen.

## Whole project: where things stand (added by the main session, 2026-12-16)
Map of everything: `notes\overview.md` (start there). Tables: `data\sxs.db` via `python scripts\q.py`; facts in `notes\facts.md` (append-only).

**User state:** Global server, mage (Sage vs Sorcerer undecided; sims say Sorcerer), level 44-45, Elite I (Bronze1), ATK about 6.63K, SPD 3,690, power about 85,800, just cleared Cinder Ridge V. Skills Blazing Fire Ring, Flame Jet, Fireball, Wind's Delight. No pets. Companions (affinity): Killian 20, Hermes 20, Qin 20, Akane 17, Karlos 2, Chief 1. Bed Blessing 20, 38 statues, Monthly Pass. Free-to-play.

**Simulated player** (`scripts\battle_check.py`, `notes\skill_rating.md`, plan `notes\progression_bot_plan.md`): stopped on the usage limit mid-task.
- First run said the user loses the stage 102 story fight and the Geocrusher (stage 1293). Not trusted: its simulated level 45 account had about 2,700 ATK vs the real 6,660; a helper was rebuilding stats the power-table way and checking them against the real sheet. Check what state that rebuild left before continuing.
- User decisions to apply: gear = average of blue and purple until the gear dungeon is cleared at S grade; "legendaries" read as orange and above.
- Day-one power estimate about 21,100 (floor: no companions or pets). Unlock lookup (level, rank, day, region) was being built; the planner loop (unlocks, income, power, fights) is not built.
- Conflict to resolve: `battle_sim.py --checks` gives Geocrusher 100% win with Killian, Hermes, Qin at partner level 44 (35% at 30, never at 20); battle_check says 61% short. The partner level assumption is unverified.

**Companions** (`scripts\companions.py`, `notes\companions.md`, facts C001-C009): every met companion's affinity stats add to the player. Cheapest next gain: Akane 17 to 20 (+1% damage add) for 2,160 affinity; then Akane or Qin to 30.

**Equipment session** suggested levelling Imp's Statuette and Thunderbolt Halberd; 83 of 300 top-four relic lists changed in a rebuild without explanation, so hold off on acting on swaps until that is explained.

**Still waiting on the user (ask once, in one list):**
1. Battle Test result: Boss, difficulty 1, 10 rounds, unlimited monster HP, monster damage 1 (model expects about 14,400 per round).
2. Does Blazing Fire Ring fire every turn or every other turn? Screenshot of the Wind's Delight description (sim is well below the user's hits).
3. One recent hard fight: enemy, rounds taken, HP left.
4. Screenshots: full attribute page, power detail screen, skills with levels and ranks, worn and spare gear, partners, relics, Geocrusher team screen.
5. Unanswered: whether they asked for a "no publishing" rule to be removed from project notes (the equipment session reported removing one; `CLAUDE.md` has none now, the read-only, no-server, no-automation limits remain).

**Unexplained / not in client data:** the 3,190 Battle Essence kill; sources of 8-9 idle treasures; where the interaction XP rule is applied; whether the shop's random discount is live. Only the damage formula is checked in game (two Fire Ring hits, now within about 1%).

**Tidy-up owed:** `notes\systems_map.md` is a first draft; `notes\shop_value.md` has superseded sections; many throwaway scripts in `scripts\`. About 17 side sessions are idle and could be archived once their notes are confirmed in the project folder.

## Added by the user later on 2026-12-16
- Every class has several modes; model them per map need (not one best set). Sage: Shadow (Dark damage), support (summon/heal), or plain Mage-line skills. Same for every class.
- Skill unlocks should follow wish income (`notes\goddess_prayer.md`), and later real accounts: the player ticks the skills they own and the sim says what to run where.
- Effect Rate must gain value when the chosen loadout applies control (check boss resilience: TbMonsterGroupInfo.ResilienceInfo).
- Model Effect Dodge (needs monster status/control effects) and boss abilities/passives.

## Asked 2026-12-16
- End goal for the page: a stage picker showing what this player needs to bring, from their own stats (per-boss solutions, see HANDOFF.md section 11).
- MonsterSpecialProp relics (+15% vs one god boss) are listed but not yet modelled in per-boss fights.

## Page state and open items, 2026-12-16 (evening)
- Page has: per-region boss icons and relic level on region buttons; fixed two-card columns; What to wear (per element, needs a class); idle/loot/single-boss section with sources; Sets view with its own "Sets from" filter and one full-set line (attack and HP icons); task relics ranked at finished value. Rebuild: `python scripts\tier_page.py` (30+ min), `... extras` (idle/boss/task only), `... html` (template only, seconds).
- TODO, user asked to note: one-tap marking (each tap steps owned/stars, no pop-up).
- Proposed, not started: mark owned relics from screenshots, locally (card task_14ffe73a; needs sample screenshots).
- TODO later: stage picker saying what this player should bring; model the four god-boss relics in per-boss fights.
- Task relics come from region chests (facts B044). Open: whether to put them in the tier rows (currently sets only).

## 2026-12-16 update
Task relics are now in the tier rows as well as Sets (ranked as if the task is finished; labelled "task"). This replaces the earlier "Open: whether to put them in the tier rows".
