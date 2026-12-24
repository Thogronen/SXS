# Rules engine: remaining work

Every new op needs: Python decode, `engine_rules.mjs` case, the same case in `rules_engine.rs`, `test_rust_parity.mjs` and `test_rules_wasm.mjs` green, a row in the support report. Mark each value table-verified or description-stated.

## A. Decode (layout.py / mechanics.py)
- [~] A1. `FightStatusLogic` scripted flow. FINDING: 61 statuses; the flow language's handle/filter opcodes are not in the client and field-count guessing fails on most, so the flow is NOT executed. Done: recognised patterns only (mechanics.logic_pattern): next-cast bonus (Frostcast) and counterattack reactions (Light Sword Array, Prism Aegis, Counter Stance, recorded no-ops). Still flagged: Starlight Descent, Shadow Undertow, Doom Spiral (Evernight/Etch flows), equip passives 17080/17082/17083/17089, all monster ones. See out\logic_flows.md.
- [ ] A2. `FightSkillBehAttachOperate` (7 skills)
- [ ] A3. `FightSkillLogic` (9 skills)
- [ ] A4. `FightStatusStart` setting
- [ ] A5. `StatusApplyTargetHandle`
- [ ] A6. `FightStatusHpLimit`
- [ ] A7. `FightStatusSkillStart`
- [ ] A8. `FightStatusMoveRange`
- [ ] A9. `FightHitCustomTarget`
- [ ] A10. `FightStatusHpIncreaseUnit`, `FightStatusDamageGetType` (no layout class found: infer from data)
- [ ] A11. Opcodes not in the decompiled client (~100): list the ones that sit on fields we READ; resolve those by meaning, not by field count
- [ ] A12. Flat-point `Fixed*` props (FixedCritPower, ElementMaster, BlockPercent) to percent stats

## B. Build (engine_rules.mjs + rules_engine.rs)
- [ ] B1. Summons (~44 skills, 14 hits decoded in out\summons.md): unit AI, unit skills, stat inheritance, lifetime, grid placement
- [ ] B2. Conditional timed-buff skills (14)
- [ ] B3. Passives that apply stack-mark statuses
- [ ] B4. HP-conditional statuses (currently flagged on purpose)
- [ ] B5. Shields and damage reactions, only if monster damage becomes modelled

## C. Hand-written values to replace or confirm
- [ ] C1. 17 Mage rows in hand.json: cross-check each against the tables
- [ ] C2. 14 hand-listed charms
- [ ] C3. Lightning Chain reach 4 (text only)
- [ ] C4. Wind's Delight falloff .35 (text only)
- [ ] C5. Proc order default 100
- [ ] C6. Pet what-if
- [ ] C7. New passives default to rank 3 (needs player state)
- [ ] C8. Modelled-prop whitelists (SELF_PROPS, FOE_PROPS)
- [ ] C9. Unstable Aura .45 (table) vs .40 (Python sim): settle in play

## D. Game-code assumptions to read or test in play
- [ ] D1. Which hits count as technique hits
- [ ] D2. When the wind-hit counter resets
- [ ] D3. Status timing, stacking, refresh
- [ ] D4. Effect-rate combination with status chance
- [ ] D5. On-action ticks: once per round?

## E. Close-out after each item
- [ ] Parity green (JS vs Rust, JS vs WASM), test_mech, test_all smoke
- [ ] Regenerate support_report and class_work
- [ ] Update README and shared notes

## F. Survival: monsters attack the player (user decision: survival belongs in the model)
Already in the export (data\sxs_sim.json): monster stats (MaxHp, Attack, Defence, Speed, mastery, resistance), move distance, AI priority, per-monster skill list (id, cd, near flag). Player has MaxHp and defence stats. The damage formula is checked against 2 in-game hits (player to monster); monster to player is the same formula with roles swapped, unchecked.
- [~] F1. Monster skill rows: decode each monster skill entity like a player skill (factor, element, shape, hits, cd, status applied). Table-verified where decoded; flows flagged.
- [ ] F2. Defender-side damage tables: monster Attack vs player Defence, element, block/crit avoid, level gap, player buffs (shields, DmgReduce, defence scale).
- [~] F3. Monster turn in engine_rules.mjs: move (move dist, near flag), target the player, skill choice by cd/order, shapes; the existing per-round tick order stays.
- [~] F4. Player HP and death: outcome = win/lose, rounds survived, HP left. Keep damage dealt as a second metric.
- [~] F5. Hook the recorded no-ops to real effects. DONE for the Knight line on 2026-12-24 (JS = Rust; `kit.py`, `test_kit.mjs`, parity variants `kit` and `arena`): counterattacks, block and damage-taken reactions, shields and what hangs on them, taunt, Charge, Cold, HP-lost bonuses, lifesteal, auras. OPEN: the skills marked missing for Duelist, Sage and Sorcerer in notes\skill_coverage.md. Not checked in game.
- [ ] F6. Evernight (tick 0.7168 / 0.6826, 8 turns, stackable, x2 in the last 4 turns) and Etch (+10% per stack on Doom Spiral hits, max 5). Table + text values; the flow timing is description-stated.
- [~] F7. Rust and WASM ports of F2-F5, parity green.
- [ ] F8. Check in game: Battle Test with monster damage normal; compare rounds survived / damage taken per round. Until then: not verified.

### F: survival pass 1 (rules_surv.json, test_surv.mjs, parity variant `surv`: JS = Rust = WASM, 160 fights)
- [x] F1 (partly): 20 monster skills of the 5 sim stages + the break self-cast (10130) decoded like player skills (extract_rules.monster_skill_rows: factor, element, mode, hits, falloff, shape, self-buffs). The Shielded Sylvanwolf Warrior / Shaman are NOT in the sim export yet (not in these 5 stages).
- [x] F2/F3/F4 (first cut): `inTables` = the player formula with attacker and defender swapped (monster ATK vs the player's Defence, element, crit / block, level gap, rank scale); monster turn casts the FIRST ready skill that has a target in reach, hits the player with expected values; player HP = MaxHp with charms; the fight ends at HP 0. Fights return [dealt, early, missed, HP left, death turn (0 = alive), damage taken] in this variant only; every other variant keeps 3 numbers and is bit-identical to before. Dead monsters no longer act (they still count as targets: damage dealt is unchanged).
- [x] Break: the broken monster takes ATK -10% (status 24278, table value x1.0) for its next turn and casts 10130 on the player at once if the player is in its 3x2 area (timing assumed; `rate`/`skillFactor` still unknown).
- ASSUMED / NOT verified: monster skill rank = 3 (only the fixed part of a hit, 5-8%, depends on it); fixed-damage base read at the stage's monster level; skill choice order; monster formula = the player formula mirrored (the forward direction matched 2 in-game hits, this one 0); PlayerDmgAddScale / MonsterDmgReduceScale used by name symmetry.
- [x] F5 pass 1, SHIELDS (Guardian Ring, Desperate Protection, Frost Protection; JS = Rust = WASM, parity `surv` 240 fights): shield = (int)(Defence x ShieldByDefence) + (int)fixed, then x(1+StatusShieldAddPercent)+StatusFixedShieldAdd, x(1+FinalShieldScale) (client formula HandleAndAdditionStatusProps, table-verified); ShieldByDefence = status prop x rank curve 3000 (table). The FIXED part (SkillFixedShield x level-1801 base) is ASSUMED to scale like SkillFixedAttack1: about 25% of the shield at rank 3. Duration = DurationRound (2-3), counted down at the end of the player's turn; a re-cast replaces the shield; damage hits the shield first. Rank 3 = what-if default until the screenshot import.
- Superseded 2026-12-24: the counterattacks (their damage IS in tables: skill entities 12000, 12855, 13195) and Frost Protection's Cold on the attacker now work. Still NOT done in F5 (and why): the damage of Frost Protection's reaction (skill 11500 has no factor row), Night Curse reaction, charm HP floors / on-death / reductions (HpLimit does not decode; DamageReducePer depends on how many statuses the enemy carries, which monsters do not apply yet), heal modifiers. Survival is still too pessimistic for builds that rely on those.
- Everything not modelled and needing a reading from the game is collected in NEEDS_INGAME_DATA.md.
- [ ] H1 (idea, user asked): ONE combined tier list of skills AND charms (marginal value of each in the best builds). Needs: real ranks (screenshot import), survival trusted, the build search from sim_fast / the rules engine.
- NOT done: F5 for the other three class lines, F6 (Evernight / Etch), monster status effects on the player (154 skills), monster summons, knock-up / counter-state reactions, F8 (in-game check). Numbers from this variant are what-ifs: a sorcerer with the equipped charms dies in about half of the 16-turn test fights.

### F0. Monster survey (done, out\monsters.md for the 5 sim stages, out\monsters_all.md/csv for all 471; script monster_survey.py)
Source: TbMonsterGroupInfo (ActiveSkills, PassiveSkills, DeactivePassiveSkills, ResilienceInfo, HpPliesId, ExtraProps).
- [ ] F0a. Monster element passives (FightStatusDamageElement: Golem -20% Light taken / +20% Dark, Light Slime immune to Light / +30% Dark): decode FAILS (ElementType layout mismatch), values only in the text. Affects the CURRENT damage-dealt numbers too (not modelled in the engine).
- [ ] F0b. Classifier marks counterattack-state monster skills (Upward Thrust, Momentum Backlash) as fits_db: they also carry a reaction. Fix before F1.
- [ ] F0c. Resilience bar (ResilienceInfo: DisappearStatusIds, DisappearSkillId, SkillMaxHpPercent...) and HP phases (HpPliesId) are not decoded.
- [ ] F0d. Monster status-on-hit (154 skills), monster summons (199), unit AI movement (95), FightSkillBehAttachOperate (36), scripted status logic (26), HpLimit (6), FightSkillLogic (2).

### Done this pass / new findings
- [x] F0a decode: layout.parse leaked Key fields between a class and its nested classes in one file (FightStatusDamageElement). Fixed in layout.py (_own_body); rules unchanged (129 rows, 201 flagged), parity green. Golem: Light -20% taken, Dark +20%. Light Slime: Light immune, Dark +30%. NOT yet applied to the damage-dealt numbers: do next (JS + Rust).
- [x] F0b survey now separates needs_survival_model (reaction / shield on the skill) and decodes monster self-buffs (Energy Focus: crit +0.5, 5 turns; the monster skill rank curve is unknown, value 1.0).
- [ ] Energy Burst is half modelled: +50% next cast (status 24219, table) yes; +25% BlockAvoidPercent "Accuracy" (status 24191) NOT applied. Needs buff_next_cast to carry stat mods (JS + Rust).
- [ ] Resilience bar (BattleFormulaHandler): each hit flagged IsBreakResilience removes max(1, rate x BreakResilience x (1+BreakResiliencePercent) x skill factor) from the bar; while the bar > 0 no ailment lands. On break: monster gets DisappearStatusIds (24278 = ATK -10% for 1 turn), casts DisappearSkillId on itself (10130), and takes min(SkillMaxHpPercent of its max HP, SkillAtkPercent of the breaker's ATK) damage (500/10000 = 5%, cap 100% of ATK); the bar refills after ResetRound (2) own rounds. Needs the player's BreakResilience stat (not in the export) and which hits break.

### G. Break (resilience bar) findings (break_survey.py, out\break_hits.md)
- The hit flag IsBreakResilience (FightHitBaseComponentInfo Key17) is false on all 2097 decodable hits: it is NOT how break is assigned here.
- Break is a SKILL prop: TbEntityProp.PropFactors.BreakResilience (raw 30-60, not /10000) on 11 player skills: Iron Thorn 30, Stunning Strike 50, Ice Spike 50, Frosty Nova 50, Ricocheting Shield 50, Chaos Rune 60, Frost Thorn 50, Aether Rush 50, Frigid Spike 50, Rime Shackle 30, Frostfall Assault 50 (+ monster skills Riptide, Panflow Streak). They are the control skills.
- Formula (BattleFormulaHandler): per hit, bar -= max(1, rate x BreakResilience x (1 + BreakResiliencePercent) x skillFactor). No table gives the player a BreakResilience stat or percent (only these skill rows), so the player part is 0 unless the skill sets it.
- Engine today: control never lands on a monster with a bar (Golem 160, Geocrusher 160, Polyhedral Sun 160, Rider 120). Wrong once the bar is broken: freeze/stun skills should work after ~3-4 hits, and the break itself hurts the monster.
- [ ] G1. Model the bar: per-hit drain, block ailments while > 0, on break: apply ATK-10% to the monster, break damage min(5% max HP, 100% breaker ATK), refill after 2 monster turns. Unknown: `rate` and `skillFactor` arguments (assume 1 / hit share), what the monster's self-cast skill 10130 hits.
- [ ] G2. Check in game: Battle Test on Golem with a freeze skill, count hits until the freeze lands.

### H. Half-done audit (what is modelled in part)
- Energy Burst: +50% yes, +25% BlockAvoid (Accuracy) no.
- Frostcast: +18% yes, flat FixedStatusDmgAdd 0.3 and Water conversion no.
- Buff props kept but not applied: BlockPercent (Luminous Shield, Shattering Dance), FixedBlockValue, FixedCritPower (Boiling Bloodlust), FixedStatusDmgAdd (Valor Surge), StatusAdd1 / StatusFixedAdd1/2 (Void Blessing, Gale Dance), FixedMoveDist, StatusDmgReducePer / FixedStatusDmgReduce (Merciful Wish), enemy AttackScale (irrelevant until monsters attack).
- Whole-skill no-ops (7): Desperate Protection, Guardian Ring, Hellfire Requiem, Light Sword Array, Prism Aegis, Counter Stance, Frost Protection. They need monster attacks or healing.
- 22 charms are partial (a trigger or a status is unsupported): Ember Flare family (KillSkill+Prop), Pursuit of Victory, Holy Aegis, Cyclone Lament, Retributive Might, Skyglow, Surging Tide, Glare Fusion, Divine Bulwark, Frost Domain, Temporal Swiftness, Void Gale, Sigil Resonance, Hexecho, Zephyr Cascade, Rapid Cast, and four stack-mark triggers (Phantom Light, Frigid Glint, Razor Momentum, Frostflow Pact).
- 216 values are 'state' (skill ranks and similar defaults), 88 are 'hand', 4 'desc'.
- 174 class skills flagged new_mechanic, 22 partial, 5 shape_not_decoded.
- Monster element passives (Golem, Light Slime) not applied to damage dealt.

### Done: monster element passives (F0a applied)
- extract_rules.monster_elem() -> rules.monster_elem (36 monsters: the five slime families immune to their own element and +30% from the next, Golem, spiders, mantises ...), db-entity values (x(1-Value)), not in the baseline variant. JS kind.elm and Rust Kind.elm multiply the per-element damage table; WASM rebuilt.
- Assumption (description-stated, not game-verified): the multiplier applies to the final per-hit damage, multiplied with everything else.
- Tests: test_elem.mjs (Golem Light ratio exactly 0.8, Fire unchanged, slime pack), parity JS/Rust/WASM all green. effect_elem.mjs: default charms, Fireball+Light of Dawn+Wind's Delight: slime boss pack -39.9%, Golem -10.2%, others 0.

### Done: break bar (G1)
- rules: skill row `break` (8 rows: Iron Thorn 30, Ice Spike 50, Frosty Nova 50, Chaos Rune 60, Frost Thorn 50, Frigid Spike 50, Rime Shackle 30, Frostfall Assault 50; Stunning Strike, Ricocheting Shield, Aether Rush are still flagged skills) and `monster_resil` (184 monsters: reset_round, hp_pct, atk_pct), both absent from the baseline variant. JS breakHit / Rust break_hit mirror; WASM rebuilt; parity green.
- Model: each strike of a break skill removes max(1, value) from the bar (assumed rate 1, skillFactor 1, no BreakResiliencePercent); while the bar > 0 control/delay/knockback/pull are skipped; the bar drains BEFORE the same strike's control roll; at 0 the monster takes min(5% max HP, 100% of the player's ATK) and the bar refills after 2 of its own turns.
- Not modelled: the monster's ATK -10% (status 24278, irrelevant until monsters attack), its self-cast skill 10130 (3x2 area in front), whether a broken monster loses its turn.
- Effect (test_break.mjs): Ice Spike / Frosty Nova builds +2 to +4% on Golem and Geocrusher, ~0% on the rider pack. Not verified in game (G2).

### Break: what the game files settle (BREAK_TEST_PLAN.md)
- Settled: bar integers; drain = (int) max(1, rate x BreakResilience x (1 + BreakResiliencePercent) x skillFactor); BreakResilience is a plain number; break damage formula; refill after ResetRound. Engine now truncates and applies BreakResiliencePercent (JS, Rust, WASM, parity green).
- Not in the dump: the system that calls them (rate, skillFactor, order, turn loss). User says: damage before control; a broken monster does not lose its turn. In-game tests T1-T8 written up.
- [ ] Pursuit of Victory's BreakResiliencePercent stat row is 0 at every rank (curve has no value?): check.
- [ ] Survival (F): the monster's break recoil: ATK -10% for 1 turn (status 24278) and the self-cast area skill 10130 (physical x5, 3x2 in front) are part of the monster turn model; the user wants both modelled.

### Break bar: first in-game result contradicts the model
- 7 Frosty Nova hits on Shielded Sylvanwolf Warrior/Shaman lv 40: no break. Model switched OFF by default (rules_all/rules_db: monster_resil {}); kept in rules_break.json with its own parity variant (60 fights bit-identical JS/Rust/WASM). Candidates and what to observe: BREAK_TEST_PLAN.md (IsBreakResilience false on all 2,097 hits; Shield Bastion block; RefreshResilienceStatusTypes = AbnormalDebuff).
- [ ] After the next observation: either keep control blocked for the whole fight (no break exists for players), or fix the drain rule and flip BREAK_MODEL on.

### Break bar, second observation (supersedes the 'OFF' note)
- Frosty Nova on lv 40 Shielded Warrior/Shaman: 3 hits ~45-50%, 7th hit broke it, ATK-down debuff applied, no lost turn. Model back ON with BREAK_SCALE 0.375 (user-measured, one observation). Open: bar size (60 or 120), whether the scale is the same for all skills / depends on rank, the self-cast area skill 10130.

### Heals v1 (done) and next
- Direct heal skills (the skill's own entity carries SkillCureByHp / SkillFixedCure): Healing Touch 3% of max HP x rank curve, Radiant Restoration 4.6%, Healing Radiance 1.86%, plus one more. Heal = (MaxHp x by_hp + fixed) x (1 + CureAdd, soft-capped at 5.0) x (1 + FinalCureScale); CureAdd from the character's CureAddPercent (0.234 now). Cast only when HP < max (item text). Table-verified: factors, curves, formula, soft cap. ASSUMED: the fixed part's level scaling (level-1801 SkillFixedCure at level 38, like the shield) and the cast order (the loadout order). JS + Rust + WASM, parity 320/320 (surv), tests in test_surv.mjs.
- Next heals: 23 more class skills carry heal factors in status / view entities (heal-over-time Rejuvenation, Overhealing, Frost Guard, Fiery Rejuvenation, Rejuvenating Rain, Holy Restoration ...), trigger heals (Indomitable Will, Potential Rebirth, Soulbond Restoration, Source of Vitality), Soul Protection, Blood Source lifesteal. Then monster statuses on the player, then the tier list (H1).
- Scenario groups for the tier list (from TbStageInfo, levels 30-60): 'pack' = 2-3 normal monsters (+1 elite) in one wave; 'multi-wave' = 3 waves, 1 elite + 5-6 normals (NormalMaterial); 'boss' = one NormalBoss (LegionBoss, festival boss, map boss); 'elite escort' = Elite + normals. Shielded wolves / break-bar targets as a fifth scenario.

### Heals v2 (done): passive heals
- Modelled (survival variant, JS + Rust + WASM, parity 800/800): Source of Vitality (turn start), Frost Guard and Holy Recuperation (end of an idle turn: no Technique cast), Shadow Stealth (end of turn, every 3rd turn), Holy Restoration (every 6th Light cast), Indomitable Will and Potential Rebirth (first lethal hit: 1 HP, then one heal), Rejuvenating Elixir (3 potions, +1 per 3 turns, max 5, used below 50% HP) with Elixir Mastery (+1 per 2 turns, heals +50%). WHEN = item text (description-stated); HOW MUCH = table (heal entity factor x rank curve x the heal formula); fixed-part level scaling ASSUMED. Each row lists what it skips (Icebound reduction, Stealth, Indomitable status, +50% next-turn damage, the per-Potion bonus of Elixir Mastery).
- Not modelled yet: Blade Siphon (heal on crit), Hellfire Requiem (2 turns of heal + dispel after a cast), Fiery Rejuvenation (burning grounds), Luminous Restoration (Charge stacks), Nightglow Pulse (Evernight), Soulbond Restoration (summons), Resurrection (allies only), Soul Protection, and the ally heals Rejuvenating Rain / Dual Rejuvenation / Radiant Rhythm / Healing Shift (no interpreter row for them yet). Their heal factors are in the tables; they need a row first.

### Scenario stages and monster statuses on the player (done)
- `python sim_port\export_data.py --scen` writes `data\sxs_sim_scen.json` ONLY (sxs_sim.json and reference.json are untouched, so the other ports and the web pages keep their 5 stages). It adds 14 real stage rows from TbStageInfo (wave 1 only, monster level 44 like the other five): packs (Feywolf riders / pair, Rockwolf shield pair, Frogmon + Fox Spirit, Steam Lobster + Mech Eagle, Mineborn Scorpion + Mechosaurus, Scorpion + Fire Gem Bull), bosses (Dimensional Golem, Sylvanwolf Chieftain, Spider Queen, Fallen Hero, Chaos Hound), your shielded test targets (Stone Castle stages 171 / 172: Shielded Sylvanwolf Warrior + Sylvanwolf Shielder; Sylvanwolf Shaman + Sylvanwolf Sentinel).
- Rules for it: `set SXS_SIM_DATA=..\data\sxs_sim_scen.json` and `RULES_OUT=out_scen`, then `python extract_rules.py` -> `out_scen\rules_surv.json` (70 monster skills decoded, 0 errors). Tests: `node test_rust_parity.mjs scen`, `node test_rules_wasm.mjs scen` (1520 fights bit-identical), `node test_scen.mjs`.
- NOT built (grid_sim cannot decode their monster skills): Water Slime + King pack (56100, the 2nd most common pack), Mechosaurus minion pack (71030), Rockwolf pair (204), Yamata no Orochi (7002), Lord of Decay (4757). Multi-wave stages (NormalMaterial: 3 waves) only fight wave 1. Fix needs grid_sim hit components (outside this scope).
- Monster statuses on the player: a monster skill's non-self statuses are applied when the skill strikes (chance from the table; the player's effect resistance is NOT modelled = assumed). Only ONE of the 70 skills puts a status on the player: Hornbreaker (Fire Gem Bull) with a Defence debuff (status 24115): +8% damage taken in that stage. Two monster skills carry self statuses the decoder cannot read ("Prop": Shield Bastion 24246, Momentum Backlash 24265): not modelled.
- Abyss-element monster skills (Chaos Hound) are treated like non-elemental damage (assumed; the game excludes Abyss from the normal element list).

### Skipped stages fixed; pet assist on Rust (done)
- `export_data.py --scen` now builds 24 stages (19 scenario). It uses a tolerant copy of grid_sim.monsters: GroupNo 1 falls back to 0 (the Mechosaurus minion pack; ASSUMED to be the same stat rows as the normal ones: their damage taken looks low, check in game), a monster skill whose hit entities grid_sim cannot read is DROPPED and listed in `scen_dropped` of the data file: Water Slime King's random-target skill 14064, Yamata no Orochi's summon 14276, Lord of Decay's summon 14653 (summons are not simulated by any engine yet). Rockwolf pair uses stage 206 (stage 204's monster array does not match its wave list). 92 monster skills decoded, 0 errors. Parity scen: 1920 / 1920 (Rust and WASM).
- Pet assist (Kels, what-if, off by default) was JS-only: now in Rust (`run_fight_pet`, case flag `pet` in rules_parity, bit 0x10000 of the WASM job's turns). Parity `pet`: 120 / 120 (Rust and WASM).
- Still JS-only or not in any engine: summons (Stonechief Summon etc. count as unsupported casts), the chooser state test hook (`chooser_case` only exists for the old Rust engine, lib.rs), the build search / recommender (search.rs drives the OLD engine; the tier list will drive the rules engine through WASM jobs instead), and the Python readers (extract_rules, export_data, grid_sim).
