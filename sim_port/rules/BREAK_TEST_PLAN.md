# Break bar: what the code settles, what only the game can, and a test plan

## Settled by the game files
- Bar values are integers (CurrentResilience / MaxResilience are long; the bar never goes below 0).
- Per hit the bar loses `(int) max(1, rate x BreakResilience x (1 + BreakResiliencePercent) x skillFactor)` (BattleFormulaHandler.CalcResilienceChangeValue). `BreakResilience` is a plain number (TbPropCfgInfo: not a float prop), so the 50 on Ice Spike is 50, not 0.005. Now in the engine: truncation and BreakResiliencePercent.
- On a break: damage = min(MaxHp x SkillMaxHpPercent, breaker ATK x SkillAtkPercent) (ResilienceBrokenDamage); the monster gets status 24278 (ATK -10%, 1 turn) and casts skill 10130 on itself; the bar refills after ResetRound (2) of its own turns (ResilienceInfo + tooltips of FightRoleResilienceInfo).
- Only one thing raises the player's break: passive Pursuit of Victory (BreakResiliencePercent 2500 = +25%). Its stat row in rules_all currently comes out 0 (to check).

## NOT in the game files
The system that calls these functions is not in the client dump (MyFightRoleResilience is an empty stub). So these are open:
1. `rate` and `skillFactor` in the drain formula.
2. Order inside one strike: damage, then drain, then control? (the engine: damage -> drain -> control; you think damage comes before control: consistent)
3. Whether the breaking strike's control lands (engine: yes, because drain comes before the control roll).
4. Whether a broken monster loses its turn (you: no; engine: no).
5. What the self-cast skill 10130 hits and for how much (3x2 area in front of the monster, 5 physical hits).

## Test setup (Battle Test, unlimited monster HP, monster damage 1)
Bars: Golem 160, Cyclopean Geocrusher 160, Polyhedral Sun 160, Sylvanwolf Rider 120 (farm rider pack). Take the Golem.
Cast ONE break skill at a time and read the bar after each cast (fill % x 160).

| test | what you do | what it tells us |
|---|---|---|
| T1 drain of a single-hit skill | One cast of Ice Spike (break 50, 1 hit). Note the bar % afterwards. | Engine guess: 50 of 160 = 31.25% lost. If it is about 14% (23/160) the skill factor multiplies it. |
| T2 is it the factor? | Same with Rime Shackle (break 30) and a high-factor skill (Frostfall Assault or Chaos Rune). | Drain ratio 50:30 means factor-free; if the ratio follows the skills' damage factors, skillFactor = the skill factor. |
| T3 per hit | Frost Thorn (2 hits, break 50): one cast. | 2 x 50 = 100 of 160 if each hit counts; 50 if per cast. |
| T4 break damage | Keep casting until the bar breaks; read the break damage (and 'ATK down' on the Golem). | Expect min(5% of max HP, your ATK). |
| T5 refill | After the break count the Golem's own turns until the bar is full again. | Expect 2. |
| T6 order | Bring the bar to just under one cast (check %), then cast a skill with a control chance (Ice Spike 40%, Frosty Nova 30%) 10 or more times (reset by waiting for refills). Does the freeze ever land on the breaking cast? | Yes = drain happens before control (engine). Never, over 10+ trials = control is checked before the drain. |
| T7 self-cast | At the break, watch where the Golem's self-cast lands (3x2 in front of it). Stand in front vs beside. | Whether it can hit you and for how much (with monster damage 1 it will show 1 per hit). |
| T8 turn loss | At the break, does the Golem skip its next action? | You say no; this confirms it. |

## What the engine predicts for T1-T3 (Golem 160)
Iron Thorn 30 -> 18.75%; Ice Spike 50 -> 31.25%; Frosty Nova 50 -> 31.25%; Chaos Rune 60 -> 37.5%; Frost Thorn 2 x 50 -> 62.5%; Frigid Spike 50 -> 31.25%; Rime Shackle 30 -> 18.75%; Frostfall Assault 50 -> 31.25%.
If skillFactor = the skill's damage factor at your skill rank, the numbers are multiplied by it (rank matters); report your skill ranks with the results.

## Sorcerer version (the tester is a Sorcerer)
Frosty Nova (break 50, 30% freeze) is the Sorcerer's own break skill and is enough for every test; Ice Spike and Iron Thorn are in the Sorcerer pool only if you own them (Mage skills). Other break skills belong to other classes (Magister, Dominator, Arcanarch, Entropist, Knight, Justicar).
- T1: one Frosty Nova on the Golem: engine says 31.25% of the bar (50 of 160).
- T2 (is the skill factor in the formula?): no second skill needed. Frosty Nova's break stays 50 at every rank but its damage factor grows with rank. Compare the drain at two ranks (or after a rank-up): same drain = factor-free; different = the skill factor multiplies it.
- T3 (per hit): Frosty Nova is one hit per target, so use a Mage skill with 2 hits if you own one (Frost Thorn is Magister's): otherwise skip.
- T6 (order): Frosty Nova 30% freeze: bring the bar to under 50 left, then cast repeatedly (wait for the refills): count how often the freeze lands on the breaking cast (expect 30% if drain comes first, 0 if control is checked first). About 10 trials.
- T4, T5, T7, T8 work with Frosty Nova as written.

## The user's standing test targets: Shielded Sylvanwolf Warrior and Sylvanwolf Shaman, level 40
Both are Elite with a resilience bar (ResilienceInfo: break damage 5% of max HP, cap 100% of ATK, refill after 2 of its turns, ATK -10% status 24278, self-cast 10130, same as the Golem). Bar size at level 40 (TbMonsterGroupInfo factor x level curve, battle_sim.monster):
| monster | group 0 | group 1 (what the sim uses) |
|---|---|---|
| Shielded Sylvanwolf Warrior | bar 60, HP 31,258 | bar 120, HP 62,516 |
| Sylvanwolf Shaman | bar 60, HP 20,747 | bar 120, HP 41,493 |
Which group you meet is read off the bar after one cast. Frosty Nova (50) predictions: bar 120 -> 41.7% per cast (breaks on the 3rd cast); bar 60 -> 83.3% per cast (breaks on the 2nd).
Break damage on break is min(5% of max HP, your ATK): 3,126 (Warrior, group 1) / 2,075 (Shaman, group 1) if your ATK is higher.

## First in-game result: 7 Frosty Nova hits on a Shielded Sylvanwolf Warrior / Shaman (level 40): the bar did NOT break
The model (drain 50 per hit, bar 60 or 120) would have broken it in 2 to 3 hits, so the model is wrong or incomplete for this case. Candidates, from what the files say:
1. **No strike is flagged as a break strike.** FightHitBaseComponentInfo.IsBreakResilience ("is this a break-resilience skill strike") is false on every one of the 2,097 decodable hits, including the hits of all the skills that carry a BreakResilience number (Frosty Nova's hit 10931 included). If the flag gates the drain, nothing ever breaks a bar in this data. Fits the result, predicts the bar never moves at all.
2. **The drain is tiny** (rate or skillFactor far below 1). Predicts a small but visible movement per hit.
3. **Blocked hits don't drain.** The Warrior casts Shield Bastion (big Block Rate for 1 turn). Predicts the Shaman (no block stance) behaves differently.
4. **Something refills the bar.** Settings: RefreshResilienceStatusTypes = [AbnormalDebuff]: the bar is refreshed when an abnormal status (control) is applied. Predicts the bar drops and then jumps back after a control lands or is tried.
5. Break needs a skill property we do not see (the game's runtime is not in the dump).

Engine consequence: the bar model is now OFF by default (rules_all.json / rules_db.json carry monster_resil = {} so control on bar monsters is blocked for the whole fight as before). The model stays in `out/rules_break.json` (BREAK_MODEL=on python extract_rules.py writes it into rules_all too) and has its own parity variant: `node test_rust_parity.mjs break`, `node test_rules_wasm.mjs break` (60 fights, bit-identical).

What to look at on the next try (one cast at a time, Shaman and Warrior):
- Does the bar move AT ALL after a Frosty Nova hit (even 1 pixel)? Write down the fill after hit 1, 2, 3.
- Same on the Shaman (no Shield Bastion).
- Any other break-listed skill you have (Ice Spike, Iron Thorn)? Does anything move the bar?
- Does the bar ever refill by itself (watch the turn a control lands or is blocked)?
- Also useful: does the number "Break" show in the fight report after the battle (FightReport has a BreakResilience total)? If it reads 0 after 7 Frosty Novas, candidate 1 is confirmed.

## Second in-game result (supersedes the candidates above): the bar DOES drain
Frosty Nova: 3 hits ~ 45-50% of the bar, the 7th hit broke it, the debuff (ATK down) was applied, the monsters still moved (no turn loss).
- The IsBreakResilience flag is NOT the gate (it is false in the data and the bar drains anyway). Candidates 1, 3, 4 are out; candidate 2 (drain smaller than the table value) is it.
- Drain per hit: if the bar is 120: 17.2 to 19.9 (= 50 x 0.34 to 0.40); if the bar is 60: 8.6 to 10 (= 50 x 0.17 to 0.20). Rank 1 Frosty Nova factor x 50 would be 24 (breaks on hit 5): does not fit.
- Engine now: break value = table 50 x BREAK_SCALE 0.375 = 18.75 -> 18 per hit (the game truncates): 3 hits = 45%, breaks on hit 7. Source tag 'user-measured' (one observation, bar 120 assumed, same scale for every skill assumed). monster_resil is back ON by default; BREAK_MODEL=off turns it off. Parity JS/Rust/WASM green (break variant 60 fights).
- To pin it down: the bar's fill after each of hits 1-3 (rough %), the monster's group (bar 60 or 120), your Frosty Nova rank, then the same with a different rank or a second break skill: if the drain changes with rank the skill factor is in the formula.
- Confirmed by this test: the ATK-down debuff on break, and no lost turn. Still open: the self-cast area skill (did something hit in front of the monster?).

## Third observation: skill grades (user, Sorcerer)
Frosty Nova: Legendary, no stars = skill rank 6 (TbSkillRankInfo: Orange rank 6 + 0 stars). Iron Thorn and Ice Spike: Legendary, 1 star = rank 7. Ice Spike "looks to do about twice as much break" as Frosty Nova (eyeballed).
- The table gives Ice Spike and Frosty Nova the SAME break (50). Rank curve 2010 from rank 6 to 7: SkillAttack1 .70 -> .70 (same), SkillFixedAttack1 15000 -> 18000 (x1.2). So neither the break number nor the rank curve explains 2x.
- Candidates: (a) `rate` of the formula depends on the strike (Ice Spike is single target, Frosty Nova an area: perhaps the drain shares over the targets hit, or Frosty Nova hit two monsters at once); (b) the star adds something we do not see; (c) eyeballing.
- NB: the sim data holds placeholder ranks (Frosty Nova, Ice Spike, Iron Thorn all rank 1 in 'state' defaults); the real ranks arrive with the screenshot import.
- Engine today: one uniform scale (0.375): Frosty Nova 18, Ice Spike 18 per hit. If Ice Spike really is 2x, the engine undercounts it (about 36 per hit: breaks a 120 bar on hit 4 instead of 7).
- Predictions to test (bar 120, if Ice Spike = 2 x Frosty Nova = 37 per hit): Ice Spike breaks on hit 4 (3 hits = 92%); Iron Thorn (table 30) = 22 per hit, breaks on hit 6; if instead Iron Thorn = Ice Spike per hit, the table value is not what matters.
- Cleanest next measurements: (1) Ice Spike alone on ONE monster: hits to break, fill after hit 1. (2) Iron Thorn alone: same. (3) Frosty Nova on ONE monster only (one in range) vs two in range: does the drain per monster change?

## Fourth note: bar size confirmed, crit hypothesis, and everything the files hold about resilience
- Bar 120 confirmed by the monster stat screen (group 1, as the sim assumes). So Frosty Nova rank 6: about 17.2 to 19.9 per hit if every hit drains the same.
- Everything in the game files that mentions resilience: skill prop BreakResilience (17 entity rows, 11 player skills), BreakResiliencePercent (only Pursuit of Victory +25%), monster stat Resilience and ResilienceInfo, the hit flag IsBreakResilience (false on all hits), the damage-event flag DamageTypeData.IsBreakResilience (a display/report flag next to IsCrit, IsDodge, IsImmunity), the fight-report 'BreakResilience' counters, DailyDungeon BreakResilienceScoreFactor, Battle.RefreshResilienceStatusTypes = [AbnormalDebuff], status flag ApplyIgnoreResilience. Nothing else. Frosty Nova and Ice Spike are structurally identical in the tables (same components; differences: 9 vs 5 target cells, freeze chance 30% vs 40%, timings). The code that computes the drain (rate, skillFactor, order) is not in the dump, so no data is left undecoded that could answer it.
- User's idea: the drain may depend on the hit's crit (the damage-event record carries IsCrit next to IsBreakResilience, so `rate` could well be a crit/block factor). It would explain uneven drains and 'Ice Spike about twice' (a crit or two among few hits). Engine today: deterministic drain, no crit.
- How to test: per hit write down (a) did the damage number show a crit, (b) bar fill after the hit. If crit hits drain about 2x (or more) the non-crit ones, `rate` carries crit. Same for a blocked hit (smaller?). Ten hits on the Shaman would show it.

## Fifth note: the APK was checked (base.apk metadata + split_config.arm64_v8a libil2cpp.so present in apk_pull)
- global-metadata.dat holds the same class list as our decompiled folder: 70 resilience-related names, all already read. There is NO class for the code that applies a hit, drains the bar or breaks it (no hit/damage/skill/status 'System' or 'Handler' type exists in the client; only the formula library BattleFormulaHandler and the data components).
- The client receives results: FightRoleResilienceModification sets CurrentResilience directly (value computed elsewhere). So the fight is resolved server-side (or in code not shipped) and the client replays it. libil2cpp.so can only contain methods of types listed in the metadata, so the caller of CalcResilienceChangeValue is not in the APK.
- Consequence: rate and skillFactor can only be measured in game. A replay/fight-report capture of the per-hit CurrentResilience values would give them exactly.
