# A6: hand-set and assumed engine rows (2026-12-25)

Scope: `sim_port\rules\hand.json`, `patched_rows.json`, and every value marked `hand`, `assumed`, `user-measured` or `desc+hand` in the built `rules\out\rules_surv.json` (393 values: 186 assumed, 195 hand, 11 user-measured, 1 desc+hand). Notes only; no engine code changed.
Not covered: constants typed inside `kit.py` / `kit_lines.py` / `mechanics.py` / the engines that carry no mark, and values marked `desc` (read from item text).
Marks: **[table]** game tables, **[code]** decompiled client code (the server resolves fights, so client code is strong evidence, not proof), **[built]** read in the built rows, **[inferred]**.

## One real fault found
**Flat stat, shield and summon values are still baked on curve 1801**, while damage and heals follow the curve of the skill's group and the character's sub rank (SL003, SL004). 118 values; 50 Techniques and Charms sit in groups 2-6.
- [code] All of a skill's flat values go through one path: `CalcSkillProps` with the level curve from `TbEntityPropGroupLevelInfo(GroupLevelPropId, SubRank)` (`BattleFormulaHandler`, `SkillEntityData`, `FightStatusUtilsHandler`). Charm passives use `PassiveGroupLevelPropId` the same way. Summon flat stats use `TbSummonMonsterFix.GroupLevelPropId` [table: all 54 rows have one].
- [table] At slot level 38, default sub rank Elite I, the right curve is larger than 1801 by about 1.9x (group 2), 4.7x (group 3), 13.6x (group 4), 32x (group 5) and more (group 6).
- Elite characters are offered groups 1-3, so 31 of the 50 affect current rankings. From Expert up group 1 changes curve too.
- Measured proof exists for damage only (SL003); for these values it is code reading.
- Fix: keep the factor x rank value in the row and multiply by the group curve at run time, as heals already do.

| Group | Kind | Rows with baked values |
|---|---|---|
| 2 | Charms | Eye for an Eye, Pursuit of Victory, Defensive Assault, Void Bubble, Blazing Clash, Frame of Battles, Soul Spark, Deathrattle, Soulbinder, Soul Corrosion, Starfire Edge, Ironclad, Shadow Shatter, Bloodlust Zeal, Phoenix Rise, Benevolent Aegis, Brink Benediction |
| 2 | Techniques | Guardian Ring, Valor Surge |
| 3 | Charms | Summons Frenzy, Stone Skin, Soul Splash, Desperate Valor, Reflective Armor, Shadow Vengeance, Soulfire Protection, Frost Guard |
| 3 | Techniques | Desperate Protection, Asura's Grasp, Spirit Aegis, Frostcast |
| 4 | Charms | Piercing Assault, Overload Protection, Soul Protection, Aberrancy, Soul Pact Resonance, Iron Will, Soul Breaker, Spirit in Fire, Tactical Adaptation, Mantra of Blessings, Falling Dark Star |
| 4 | Techniques | Gale Dance, Formation Breaker, Decoy Clone, Protective Rune, Merciful Wish |
| 5 | Techniques | Sanctified Soul |
| 6 | Techniques | Radiant Twinshield, Sinseal |

## Marked values, by family
| Family | Values | Mark now | Can a table or game code replace it? | With what |
|---|---|---|---|---|
| Flat stat / shield / status / summon values (`Fixed*`, `StatusFixedAdd*`, `SkillFixedShield`) | 118 | assumed ("level curve assumed") | **Yes** [code + table] | group curve x sub rank at the slot level (above). The path is no longer an assumption; the baked number is wrong for groups 2+ |
| Heal flat factors (`heal.fixed`) | 26 | assumed | **Already done** [built] | row holds the table factor; the engine multiplies the group curve (SL004). Only the mark and `ref` text are stale. Heal use of that curve is by code analogy, not measured |
| Monster skill rank | 20 | assumed = 3 | **Yes** [code, inferred for spawn] | `TbItemInfo.Rank` of the skill: `FightSkillItemFactory.CreateFightSkillItems(ids, level)`. Used monster skills have ranks 1, 3 and 6, so 3 is wrong for most |
| Monster skill level for the flat part | 20 | assumed | **Yes** [code] | the monster's own level (same function). The engine already reads it per stage; the row field is redundant. Which curve group and sub rank a monster uses: **not checked** |
| Charm proc order (`order`) | 188 | hand (100, or 10/20/30) | **Not a table value** [code, inferred] | `FightPassiveSkillAgentComponent` initialises passives by walking `SlotPassiveSkillDatas`, so order is the player's slot order. Make order an input of the loadout |
| Pet assist (`on`, `el`, `limit`, `radius`, `rank`) | 5 | hand (pet Kels) | **Mostly yes** [table, not traced] | pet skill lists are in `TbPetInfo` / related tables, element and radius in the skill entity, rank from the account. Skill 16006 was not found in `TbPetInfo` skill lists, so the owning table still has to be traced. Only used when a run passes `pet` (tests) |
| Break (resilience) amount | 11 | user-measured 0.375 scale | **No** | [code] `CalcResilienceChangeValue = rate x BreakResilience x (1+%) x skillFactor`; no caller in the client, so `rate` and `skillFactor` are server-side or not found. Keep, or measure more |
| Wording-derived numbers (10637 per-stack 0.2; 10677 heal 0.5) | 2 | assumed | **Unknown** | read from item text; the status tables were not checked |
| Skill 10030 shape | 1 | hand | **No table found** | the skill has no hit entity; range is from the item text. Mark as `desc` |
| Skill 10036 typed factor | 1 | hand | **Already replaced** [built] | the row uses the child skill's `SkillAttack1`; the typed value feeds only the baseline variant |
| Summon 10019 stats | 1 | desc+hand | **Yes, already overridden** [table + built] | `TbSummonMonsterAdditive(3181)` holds exactly 70/80/70/18%. The row also has table-built `units`, which the engine uses instead |

## `hand.json`
| Key | State | Action |
|---|---|---|
| `actives.*.el` | only an assert against the entity's element | delete |
| `actives.*.mode`, `why_mode` | fallback if decoding fails; no built row uses it [built] | delete, fail loudly instead |
| `actives.*.post` (10003 none, 10005 pull, 10030 chain, 10041 next cast) | pull and chain length are overwritten from entities, next-cast size from `TbEntityProp`; chain reach comes from text | derive for all, delete |
| `control` (10035, 10038) | flag only; chance already from the entity, and the automatic path finds controls itself | delete after a parity run |
| `doom` (10034, 10075) | no reader found in the extractor or engine | delete |
| `falloff` (10003, 10036) | the text rule overrides it | delete |
| `shape` (10030) | used | keep as `desc` |
| `factor_expr` (10036), `baseline_overrides` | baseline variant only (parity with the old Python engine) | delete when the baseline retires |
| `summon` (10019) | superseded by `units` | delete |
| `charms.*.order` | used | move to loadout input |
| `charms.*.el`, `burn`, `counter`, `delay`, `knockback`, `max_*`, `statuses`, `mult_is_chance` | `el` is an assert; `burn` is read for 10576 (factor and turns already from tables); the rest are decoded from entities now | delete after a parity run |
| `pet` | used when `pet` is on | replace once the pet table is traced |

Deleting `hand.json` entries needs one change first: the extractor takes its list of base actives from `hand.json`'s keys.

## `patched_rows.json` (10 Sage summons, Charm 10561)
**No longer used** [built]: the current rows for all 11 carry fields the patch rows do not have (generator output, plus `units` from tables), and the build only fills a row when the extractor made none. Its guessed `hit_factor` 0.45 and stat shares survive only in the old `summon` field, which `units` overrides. Action: delete the file and the copy step in `extract_rules.py`, then run the parity tests. `coverage.py` also reads it.

## Related, without a mark
- `SLOT = 38` (slot level) is a per-character input, not a rule.
- `summons.py` bakes summon flat stats on curve 1801 (part of the fault above).
- `FixedMoveDist` on rank curve 3001 is missing its value, and 1.x is used (row 10086).

## Suggested order
1. Group curve for baked flat values (changes results).
2. Monster skill rank from `TbItemInfo` (changes results, small: the flat part is a few percent of a hit).
3. Delete dead hand data and `patched_rows.json` (should change nothing; parity proves it).
4. Charm order as loadout input; trace the pet table.

## Added row: Hellblood Frenzy (Charm 10656) is coded wrong (checked 2026-12-25; from the A2 session, EA003)
- [table] Status 24068 ("Exhausted") carries only `StatusDmgVulnerablePer` 10000 = +100% damage taken.
- [built] `kit_lines.py` `overdrive()` writes it as `StatusDmgReducePer` -1. It carries no `hand` or `assumed` mark (`src` is `db`), so the marked-value list above did not catch it.
- [code] Both engines divide incoming damage by `max(0.1, 1 + reduction)` (`engine_rules.mjs` around line 1520, `rules_engine.rs` around 1320). With no other reduction that is 1 / 0.1 = **10x damage instead of 2x** in turns 4-6. Other reductions change the factor but it stays wrong (30% reduction: 3.3x instead of about 1.5x). Not run in a fight.
- Affected: Duelist line from Marauder up (class rank 6). The stored sets for islands 5, 6 and 7 Duelist use it (4 entries in `sets.json`, old ones not rerun); islands 0-2 cannot offer it.
- Fix (for an engine session): carry it as a vulnerability on the player, added to the attacker's damage-bonus sum as the game does (EA003). The engines have `vuln` on units but monster hits do not read the player's (`ue_formula.md`), so both parts are needed. `StatusDmgVulnerablePer` also has to stop being turned into a reduction.
