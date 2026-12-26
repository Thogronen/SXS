# Rules for the open `FightStatus*`, pet energy filter and skill logic components

Written 2026-12-25 for the grid engine work. Read-only research; no engine code changed.

## How far this can be trusted

- **The client does not contain the behaviour.** Component classes in `decompiled\src_Console\Common` hold data only, and the `MyFightStatus*` classes are effects. So the *rules* below are **inferred, unconfirmed** unless marked **[code]**. Sources of inference: field names, the decoded values, and the in-game skill text.
- **[data]** = the values: decoded with `sim_port\rules\layout.py` from `data\entities\fight_entities_current.jsonl`, magnitudes from `TbEntityProp`. These are exact.
- Nothing here was checked against a real fight.
- A few nested class names were resolved by field count only (the `ForbiddenSetting` variants and the `RoundCountCfg` of 25286): treat those names as unconfirmed.
- "Used by" follows entity-id links, so it can include false positives (a shared helper entity links many skills).
- "Engine" = `sim_port/rules/engine_rules.mjs`. It reads no component by name: it runs hand-written ops (from `rules/kit.py`, `mechanics.py`) out of `rules/out/rules_surv.json` / `rules_all.json`. 'Handled from text' means a rules row for that skill has such an op; the op was **not** compared with the component rule. The Rust engine was not reviewed.

## Shared parameters

- A `Config*` value in a component is the info field, unless the status carries `StatusReplacePropertyValues` (`PropertyName`, `SpecialParamProp`): then the named field is replaced by that prop of the source (5001 / 5002 = EquipSpecialParam1 / 2, the gear skill's rolls) [code: `GetPropertyReplaceValue`; the prop lookup is inferred].
- Magnitudes: `TbEntityProp(status entity).PropFactors` x rank curve (and level curve for `Fixed*`), in 1/10000.
- Trigger targets (`ApplyTarget`, `Source`, `Target`): 1 TriggerSource, 2 Applicator (the unit that has the status), 3 Creator, 4 NearestFriendNotMe, 5 TriggerTarget, 6 Status, 8 Master [enum `StatusTriggerTarget`].
- `StatusTargetType`: 1 Creator, 2 Applicator, 3 CreatorMaster, 4 ApplicatorMaster.

## Contents (ledger rank order)

1. `FightStatusDamageRemoveComponent` (rank 3)
2. `FightStatusMoveScopeComponent` (rank 5)
3. `FightStatusLogicComponent` (rank 12)
4. `FightDamagePetTransferEnergyFilterComponent` (rank 13)
5. `FightStatusDamageProcessComponent` (rank 14)
6. `FightStatusActionStartComponent` (rank 15)
7. `FightStatusCureReduceComponent` (rank 16)
8. `FightStatusHitApplyDamageComponent` (rank 18)
9. `FightSkillLogicComponent` (rank 20)
10. `FightStatusHpLimitComponent` (rank 65)
11. `FightStatusDamageReduceBeforeFinalComponent` (rank 67)
12. `FightStatusSkillStartComponent` (rank 68)
13. `FightStatusDamageReducePerComponent` (rank 69)
14. `FightStatusAgentRateComponent` (rank 72)
15. `FightStatusActionInvisibleComponent` (rank 74)
16. `FightStatusDamageGetTypeComponent` (rank 75)
17. `FightStatusDamageReduceAbsoluteComponent` (rank 77)
18. `FightStatusGlobalRoundUpdateComponent` (rank 78)
19. `FightStatusHitSummonComponent` (rank 79)
20. `FightStatusRoleDieComponent` (rank 86)
21. `FightStatusSkillReplayComponent` (rank 87)
22. `FightStatusDoDamageHandleComponent` (rank 141)
23. `FightStatusHpIncreaseUnitComponent` (rank 142)
24. `FightStatusForbiddenComponent` (rank 143)
25. `FightStatusRoundBeforeEndComponent` (rank 144)
26. `FightStatusShareStackComponent` (rank 145)
27. `FightStatusHitCustomCureComponent` (rank 148)
28. `FightStatusPropBySkillComponent` (rank 149)
29. `FightStatusStackChangeComponent` (rank 150)
30. `FightStatusAccDmgAndCastCustomDamageComponent` (rank 152)
31. `FightStatusRoundCheckSkillComponent` (rank 153)
32. `FightStatusRoleSummonCountComponent` (rank 154)
33. `FightStatusAirComboComponent` (rank 161)
34. `FightStatusApplyToTargetsComponent` (rank 162)
35. `FightStatusBackToLifeComponent` (rank 163)
36. `FightStatusSelectByAnywayComponent` (rank 164)
37. `FightStatusSelectByHasEquipSkillComponent` (rank 165)
38. `FightStatusSelectorComponent` (rank 166)
39. `FightStatusSkillModifyCDComponent` (rank 167)
40. `FightStatusConsumeStackSkillDmgScaleComponent` (rank 193)
41. `FightStatusOnEndComponent` (rank 194)
42. `FightStatusPropByStatusComponent` (rank 195)
43. `FightStatusRoleDieToOtherByShieldProcessorComponent` (rank 196)
44. `FightStatusSkillPermanentReduceCdComponent` (rank 197)
45. `FightStatusTriggerSkillRateComponent` (rank 198)
46. `FightStatusOnStartComponent` (rank 208)
47. `FightStatusFollowTargetDieComponent` (rank 279)
48. `FightStatusDamageCustomComponent` (rank 290)
49. `FightStatusDamageProcessNoIndependentMultiplierComponent` (rank 308)
50. `FightStatusBattleFormulaDamageCustomPropsComponent` (rank 311)
51. `FightStatusConsumeStackCountComponent` (rank 312)
52. `FightStatusReduceStatusLifeComponent` (rank 313)
53. `FightStatusRoundTrackDamageComponent` (rank 314)
54. `FightStatusUnflinchingOnDamageComponent` (rank 315)
55. `FightStatusUpSpeedIfPVEAndRankSuppressionComponent` (rank 392)

## FightStatusDamageRemoveComponent (ledger rank 3)

**Behaviour.** Ends its own status once enough matching damage has happened to the holder (inferred). Only one entity exists, 24269: a generic status that about 50 hit entities apply (the knock-airborne hits, Cyclone among them). It also carries `FightStatusDamageSkillComponent` with `SkillId=0` and `DamageMove=2`. Count 1, matching Damage or Block (not Cure, not Crit-only). Nothing in its data changes a damage number. What 24269 means in play (most likely the airborne state) is unconfirmed.

**Parameters.** `StatusDamageTypeCfg{IsDamage, IsBlock}`, `StatusAutoRemoveCfg{MaxCount=1, Duration=-1, RemoveTarget=6 (Status, i.e. itself)}`. Status: DurationRound -1, MaxStackedCount 10.

**Entities** (1): 24269

**Used by.** skills: Cyclone, Doom Blade, Flora Summon, Heavy Impact, Howling Hurricane, Hunter's Judgment; monsters / stages: Akane - Shadow, Bear Warrior, Bovine Titan, Breaker Bear

**Engine.** Not handled. Safe to ignore for damage dealt (inferred).

## FightStatusMoveScopeComponent (ledger rank 5)

**Behaviour.** While the holder has the status, it paints ground effects on the cells in `Scopes` around the holder, each with its own chance, by placing grid item `ScopeGridItemId` with status `GridItemStatus`; also tried at start when `TryAtStart` (inferred). Cadence: the Flaming Path text says 'moves or turn starts'; 25027 also carries `FightStatusRoundStartComponent` for the turn start, so the component itself is the move half (inferred).

**Parameters.** 25027 (Flaming Path, monster Carol): grid item 3320, status 11632, 5 cells (own + 4 neighbours), 0.3 each, TryAtStart true, MaxCount -1. 60060 (gear skill Magma): grid item 3320, status 60063, 4 neighbours, `Rate` 0 in the info, replaced by `SpecialParamProp 5001` (EquipSpecialParam1, the gear's roll), TryAtStart false.

**Entities** (2): 25027, 60060

**Used by.** skills: Flaming Path; gear skills: Magma; monsters / stages: Carol

**Engine.** Flaming Path: handled from the skill text (`on` ops, move trigger). Magma and monster Carol: not handled.

## FightStatusLogicComponent (ledger rank 12)

**Behaviour.** A scripted status. `Triggers` is a list of (event, `Flow`); a `Flow` is `FilterCondition` (AND / OR / NOT tree) then `HandleCfgs` run in order, with a blackboard for variables (names with `$`). The classes and their fields decode exactly for every entity (no guessed opcodes in the current data) [data]. What each filter and action does is server code: only the names say it [inferred]. Every entity's script is in Appendix B.

**Parameters.** `FightStatusLogicComponentInfo.Triggers`; per-status numbers are usually constants inside the handle cfgs, damage percentages in `TbEntityProp(status)`.

**Entities** (124): 13943, 13985, 14273, 14422, 14426, 14457, 24182, 24230, 24378, 24542, 24660, 24669, 24679, 24680, 24681, 24693, 24698, 24701, 24722, 24723, 24724, 24727, 24745, 24751, 24757, 24771, 24772, 24773, 24774, 24785, 24791, 24792, 24809, 24817, 24822, 24823, 24825, 24826, 24827, 24831 ...

**Used by.** skills: Abyssal Shadowmark, Adamant Reprisal, Benevolent Aegis, Bladegale Conflux, Blazing Momentum, Cinder Dominion, Counter Blade, Counter Stance, Doom Spiral, Elixir Mastery, Fluidshift, Frostcast, Hexecho, Light Sword Array, Little Red Hood, Luminous Restoration, Nethercrown, Nightglow Pulse, Phantomcraft, Phoenix Rise and others; gear skills: Bloodburn, Counterblade, Keen Edge, Tidebreak, Unstoppable, 厄运诅咒; Fantomons: Fantomon Hexitty, Fantomon skill Materialization - Hexitty; monsters / stages: Aeralith, Arcuryx, Blazecyst, Freya - Shadow, Ironscarab, Lucille, Mayoi - Shadow, Ravenous Nihilith, Saucer-α, Scorino and others

**Engine.** No script interpreter. `kit.py` hand-maps some Charms from their item text (statuses marked '(in rules)' in Appendix B are only *referenced* by a rules row; that is not proof the script is matched).

## FightDamagePetTransferEnergyFilterComponent (ledger rank 13)

**Behaviour.** A marker with no fields (`GetOpCode` 6983; `Implement` class empty) [code]. It sits on two damage entities only, 10162 and 10172, next to `FightDamageComponent` and a gameplay tag. They are the damage of two shared helper skills: skill entity 10160 (cast by shield statuses 24239, 24330, 24344, 24435) and 10170 (cast by `SkillModifyCD` / `HpLessThan` statuses 24167, 60801, 24049, 24202, 25019, 60920). Reading: damage from these helper casts does not feed (or is filtered from) pet transfer energy [inferred, unconfirmed: no client code reads it].

**Parameters.** None. The long user list in the ledger comes from these shared helper skills being linked to many Charms, not from Charms of their own.

**Entities** (2): 10162, 10172

**Used by.** skills: Blade of Lament, Covenant Aegis, Crimson Harvest, Elixir Mastery, Fluidshift, Healing Shift, Holy Recuperation, Holy Restoration, Pure Protection, Surging Tide, Temporal Swiftness; gear skills: Tidebreak, 命元护甲; monsters / stages: Alice, Dusty Arbiter, Flamoenix, Galactic Mecha, King Aiur, Ming - Shadow

**Engine.** Not handled; the rules engine has no pet transfer energy gating at all. The rows that mention 10162 / 10172 are number collisions with skill class ids.

## FightStatusDamageProcessComponent (ledger rank 14)

**Behaviour.** A damage (or heal) modifier applied on the status holder's side: when a `DamageType` result (1 Damage, 2 Cure) is processed at `ProcessPhase`, the status' own prop named by `ReducePercentPropType` or `AddPercentPropType` is applied to it (inferred). `Target` 2 = Applicator, the holder. `SourceActionTypes [58]` = only from a source that is Ridiculed/taunted (ActionType 58) [data + enum]. Flags limit whose damage counts: only from the applicator of the status (`TriggerOnlyDamageFromApplicator`), or from its creator and that creator's summons.

**Parameters.** 24062 (Sinseal mark): add 231 StatusDmgAddPer 50% (+ fixed 3505 before curves), only from the status creator side (`TriggerOnlyDamageFromApplicator`, `UseHitEventToApplicator`). 25108 / 25367 / 25126: reduce 232 StatusDmgReducePer for damage from taunted attackers (Iron Will 29.16% + 4500; 25367 30% + 3000, monster Zero; 25126 10%, untraced). 25136 (Blade of Lament family): heal received, add 2000 = StatusAdd1 with `TbEntityProp` BeCureAddPercent 10% + 1469.

**Entities** (5): 24062, 25108, 25126, 25136, 25367

**Used by.** skills: Blade of Lament, Crimson Harvest, Elixir Mastery, Healing Shift, Holy Recuperation, Holy Restoration, Iron Will, Sinseal, 特征解析; monsters / stages: Alice, Flamoenix, Galactic Mecha, King Aiur, Ming - Shadow, Saucer-α, Zero, monster 4688, monster 4689

**Engine.** Sinseal (`hex`), Iron Will (`vs_taunt`), Healing Shift (`stat`) handled from text. Monster Zero's 25367: not handled.

## FightStatusActionStartComponent (ledger rank 15)

**Behaviour.** When the holder performs one of `ActionTypes`, with chance `Rate`, cast `Skills` (inferred). All entries use `[1, 6, 7, 8]` = Move, SkillMove, Knockback, Drag, so this fires on any displacement: it is how Laceration works. `StackedCountToDamageFactor` multiplies the damage by stacks. `CustomDamageInfo {TargetType 2, BaseCurrentHp, DamageProp 2000 (StatusAdd1), UpperLimit prop Attack x %}` on monster versions = damage from the holder's current HP, capped by the creator's Attack [inferred].

**Parameters.** 17 entities: player Laceration statuses 24148 (Gale Plume), 24376 (Wind Blade Spiral), 24488 (Cyclone Lament), 24692 (Wayward Gale), 24872; monster versions with 25% or 50% Attack caps; gear skills Assault 60070, Kinetic Strike 60630, Thornstrike 60690 (Assault and Kinetic Strike take `Rate` from the gear roll).

**Entities** (17): 24148, 24346, 24376, 24460, 24488, 24491, 24546, 24594, 24692, 24754, 24755, 24756, 24836, 24872, 60070, 60630, 60690

**Used by.** skills: Cyclone Lament, Gale Plume, Rupture Storm, Wayward Gale, Wind Blade Spiral, 风裂之痕; gear skills: Assault, Kinetic Strike, Thornstrike; monsters / stages: Aeralith, Elio, Galactic Mecha, Inferno Warden, Ruined Doll, Stitched Doll, Thunderhorn Beast, monster 3384

**Engine.** Laceration from Gale Plume / Wind Blade Spiral / Wayward Gale (`dots`), Cyclone Lament (`on`), Rupture Storm (`lac_boost`): handled from text. Monster Laceration and the three gear skills: not handled.

## FightStatusCureReduceComponent (ledger rank 16)

**Behaviour.** Reduces healing the holder receives by `ReduceCurePer` (1.0 = all of it) with chance `Rate`, only for heals whose source passes `FilterCondition`; `StatusCfgs` are applied to the holder when it fires, in order `ExcuteOrder` (inferred).

**Parameters.** 25136: ReduceCurePer 1.0, source tag filter (gameplay tag bit 256), applies status 24435 (the shield that casts helper skill 10160): together this reads as 'overheal or a tagged heal is turned into something else' (unconfirmed). 24223: ReduceCurePer 1.0 for 1 round (heal block), untraced.

**Entities** (2): 24223, 25136

**Used by.** skills: Blade of Lament, Crimson Harvest, Elixir Mastery, Healing Shift, Holy Recuperation, Holy Restoration; monsters / stages: Alice, Flamoenix, Galactic Mecha, King Aiur, Ming - Shadow, Saucer-α

**Engine.** Not handled as heal block. The Blade of Lament family is covered by `lifesteal` / `suck` ops from text.

## FightStatusHitApplyDamageComponent (ledger rank 18)

**Behaviour.** While the holder has the status, each of its hits that yields a `DamageType` result (1 Damage, 2 Cure) gets the status' prop added (`AddPercentPropType`) or subtracted (`ReducePercentPropType`). Optional limits: `TargetSkillEntityClassIds` (only those skills), `CharacterType` of the target (3 = Summon), `IsCheckTargertShield` (target must have a shield), `FilterCondition` on the source entity, `FightStatusConsumeStackCfg` (spends stacks of another status to apply), `ScaleByEntityCount`. With `ScaleByHpType=5` (TriggerTarget) the value scales with the target's lost HP: one step per `HpDecreaseUnit`, at most `MaxHpScale` steps (inferred; `Init` clamps `HpDecreaseUnit` to >= 0 [code]).

**Parameters.** Magnitude = `TbEntityProp(status)` under prop 231 StatusDmgAddPer, 245 StatusIgnoreDefence, 307 FinalCharacterDamageScale or 321 FinalCureScale. 45 entities: see Appendix A. 26004-26110 are stage rule statuses.

**Entities** (45): 24047, 24053, 24067, 24079, 24197, 24208, 24300, 24590, 24690, 25095, 25098, 25135, 25141, 25266, 25282, 26004, 26005, 26012, 26013, 26014, 26015, 26016, 26017, 26021, 26022, 26025, 26032, 26036, 26037, 26060, 26100, 26101, 26102, 26103, 26104, 26105, 26106, 26107, 26108, 26109 ...

**Used by.** skills: Arena stage rule, Counter Blade, Counter Stance, Divinity Guard, DomainTeamChallenge2V2 stage rule, DomainTeamChallenge4V4 stage rule, Fiery Rejuvenation, FreeBattle stage rule, Frost Protection, Hellblood Frenzy, Holy Bulwark, PlayerDuel stage rule, Prism Aegis, Pyre of Souls, Rebound, Riptide, Rupture Storm, Shadow Vengeance, Soul Breaker, Soul Corrosion and others; gear skills: Backlash, Gear Affixes; monsters / stages: BattleRoyale stage rule, DailyDungeon stage rule, Elio, LegionFight stage rule, LegionPlunder stage rule, Lillie, Mayoi - Shadow, PVPDebugTest stage rule, Ylgr, festival boss companion buff

**Engine.** Handled from text for: Veritas Pact, Riptide, Hellblood Frenzy, Radiant Spiritblade, Pyre of Souls, Shadow Vengeance, Soul Breaker, Windless Lord, Soul Corrosion, Holy Bulwark (`counter_boost`), Rupture Storm (`lac_boost`), Fiery Rejuvenation. Gear Affixes (60230 shield target, 60240 summon target, 60300 one skill) and stage rules 26004-26110: not checked against this component (stage rules are read by a separate stage-rule path).

## FightSkillLogicComponent (ledger rank 20)

**Behaviour.** The same Flow language as `FightStatusLogic`, attached to a skill entity instead of a status, with four fixed events: `OnSkillStart`, `OnDoHit` (when the hit happens), `OnDoHitTransient` (inside the hit, to change that hit's damage) and `OnHitFinish`. Event meaning is from the names [inferred]; contents are exact [data]. All 24 scripts are in Appendix C.

**Parameters.** `FightSkillLogicComponentInfo`: `OnDoHit`, `OnDoHitTransient`, `OnSkillStart`, `OnHitFinish`.

**Entities** (24): 13640, 13730, 13740, 13820, 13830, 13840, 13870, 13960, 13970, 14110, 14170, 14270, 14370, 14380, 14390, 14400, 14420, 50210, 50213, 50230, 54370, 54373, 64450, 65120

**Used by.** skills: Ashfall Inferno, Crimson Harvest, Dual Rejuvenation, Emberfall Inferno, Fatal Verdict, Lucent Edge, Lumen Nova, Vapor Bloom, Wraith Strike, 凛冬怒涛, 刻痕追猎, 叠势斩, 唤灵:炽焰猩, 圣印斩, 灼光聚焦, 盾卫列阵, 苦痛震颤, 霜冻之刺; Fantomons: Fantomon Hexitty, Fantomon skill Materialization - Hexitty; monsters / stages: Voltruptor

**Engine.** Not read as scripts. `kit.py` covers several of these skills by hand (Dual Rejuvenation `heal_boost`, Ashfall `fire_bonus`, Emberfall `fire_extra`, Lumen Nova `charge_all`, Lucent Edge `charge_hit`, Vapor Bloom `cold_hit_buff`, Fatal Verdict `execute`, Crimson Harvest `suck`, Wraith Strike `state_add`).

## FightStatusHpLimitComponent (ledger rank 65)

**Behaviour.** Keeps the holder's HP from dropping below `LowerLimit`. When the limit is hit: apply `StatusList`, cast `SkillList`, run `InvokeCfgs` (cooldown change), at most `MaxCount` times (-1 unlimited); `AutoRemove` ends the status. `ExcuteOrder` orders several. `ListenerSetting` says whose HP is watched (normally the holder's; 24139 watches all entities of the Player type) (inferred).

**Parameters.** Almost all `LowerLimit=1`; 25193 = 48,800,000 (monster Astrarex, story). Survive-once statuses: `MaxCount=1` + SkillList/StatusList (Indomitable Will 25013 -> skill 10990; Potential Rebirth 25064 -> 11770; Shadow Vengeance 25065 -> statuses 24300, 24301 and CD -2; Unbroken Resolve 25246 -> 24649, CD -4; Divinity Guard 25247 -> 24208, 24519).

**Entities** (21): 10153, 24080, 24139, 24301, 24477, 24519, 24555, 24649, 24767, 25013, 25064, 25065, 25125, 25164, 25190, 25191, 25193, 25246, 25247, 25330, 60050

**Used by.** skills: Divinity Guard, Fluidshift, Guardian Totem, Indomitable Will, Oath of Vigil, Potential Rebirth, Shadow Vengeance, Unbroken Resolve, Vital Rhythm, 乐队的统筹者, 般若波罗蜜！; gear skills: Urgent Protection; monsters / stages: Astrarex, Chaos Tyrant, Derrick, Galactic Mecha, Lillie, Lord of Breach, Lord of Cacophony, Lord of Decay, Mysterious Armament, Wuji and others

**Engine.** Indomitable Will (`lethal_buff`), Potential Rebirth (heal on lethal; the row's note calls the HP floor no effect), Vital Rhythm (`rhythm`), Shadow Vengeance (`shadow`), Guardian Totem, Oath of Vigil, Fluidshift: handled by skill from text. Gear skill Urgent Protection (60050): not handled. Monster HP floors (Wuji, Lord of Breach, Derrick, Chaos Tyrant, Astrarex, Galactic Mecha, Mysterious Armament): not handled; they change how long a fight lasts.

## FightStatusDamageReduceBeforeFinalComponent (ledger rank 67)

**Behaviour.** Before the final damage step, reduces damage the holder takes by the status' prop `ReduceDamagePropType` (240 FinalDamageReducePercent); may then cast `CustomDamageSkill` with damage built from the absorbed amount (`CustomDamagePropType`, default 233 DamageByDamage, or `UnitPropPercentCfg`) and apply `CustomStatus` (inferred).

**Parameters.** 24203: 100% (1 round; then skill 13280, status 24624). 24207: 50% (skill 61660, status 24623; Guardian Totem). 24304: 50%, casts 11780 with DamageByDamage 30% + 1200, scaled by the holder's Defence (PropType 2), UnitPercent 100 / ResultPercent -100.

**Entities** (3): 24203, 24207, 24304

**Used by.** skills: Blackflame Scorch, Covenant Aegis, Fluidshift, Guardian Totem, Meteoric Flames, Oath of Vigil, Prism Aegis, Scorching Meteor, Sinseal; monsters / stages: Astrarex, Ylgr, monster 4688, monster 4689

**Engine.** Oath of Vigil (`ally_vigil`) references 24304. 24203 / 24207 not referenced by any rules row (Covenant Aegis, Fluidshift, Guardian Totem are handled by their own hand ops; monsters Astrarex and Ylgr are not).

## FightStatusSkillStartComponent (ledger rank 68)

**Behaviour.** Listens for a cast by `SkillStartSource` (2 = the holder) meeting all `Settings` (element, action types 2 Skill / 6 SkillMove, skill type), then applies `Status`, casts `Skills`, runs `Cfgs`; `CD`, `MaxCount`, `ResetCDAtStart`, `RemoveWhenNotEnoughTimes` limit it (inferred).

**Parameters.** Element ids 100 Wind, 101 Water, 102 Fire, 103 Light, 104 Dark. See Appendix A (20 entities). 25068 (Summoning Pact) costs HP via `FightStatusCostHpInvokeCfg`. 24440 / 24476 watch casts and fire Thunder Strike / Void Chant (the text says enemy casts).

**Entities** (20): 24016, 24017, 24018, 24019, 24074, 24075, 24076, 24077, 24440, 24476, 24627, 24628, 24630, 25068, 25103, 25138, 25145, 25249, 25267, 25332

**Used by.** skills: Explosive Spirit, Glare Fusion, Holy Restoration, Omnirune Sigil, Scarlet Zeal, Sinseal, Summoning Pact, Thunder Judgment, Void Chant, 妖性激发; monsters / stages: Yoldra, monster 4688, monster 4689

**Engine.** Handled from text for Omnirune Sigil, Thunder Judgment, Void Chant, Summoning Pact, Explosive Spirit, Scarlet Zeal, Glare Fusion; Holy Restoration as a heal row; Sinseal as `hex`. Monster Yoldra (24627-24630): not handled.

## FightStatusDamageReducePerComponent (ledger rank 69)

**Behaviour.** Percentage reduction of damage taken (or dealt-to-holder), gated by conditions. Shared base fields: `Rate`, `Damage`/`Cure`/`Block`/`Crit` flags, `SkillTargetType`, `ConditionCount`, `MaxCount`, `IsMutexByBetter` (only the best of a kind applies). `StatusType`: count statuses of the listed types on `Target` (1 = the attacker, 2 = the holder, inferred from the skill texts), `Unit` per stack up to `MaxStatusCount`. `ScalePropByStatusTypeCount` counts types instead. `SkillType{ActiveSkillScale, NotActiveSkillScale}` weights Technique vs other damage.

**Parameters.** `TbEntityProp(status)` StatusDmgReducePer / FixedStatusDmgReduce. Ice Shackles 24033: 14.29%, +20% per Cold stack on the attacker (max 10). Protective Rune 24201: 20%, non-active damage x1.2. Aberrancy 25048: 21% if the attacker has a debuff/ailment. Blight Armor 25273: 7.14% per debuff type on the holder, max 5. 260xx: stage-rule statuses that only carry the component with neutral conditions.

**Entities** (34): 24033, 24201, 25048, 25273, 26004, 26005, 26006, 26008, 26009, 26012, 26013, 26014, 26015, 26016, 26017, 26021, 26022, 26025, 26032, 26035, 26036, 26037, 26038, 26100, 26101, 26102, 26103, 26104, 26105, 26106, 26107, 26108, 26109, 26110

**Used by.** skills: Aberrancy, Arena stage rule, Blight Armor, DomainTeamChallenge2V2 stage rule, DomainTeamChallenge4V4 stage rule, FreeBattle stage rule, Ice Shackles, PlayerDuel stage rule, Protective Rune; monsters / stages: BattleRoyale stage rule, DailyDungeon stage rule, LegionFight stage rule, LegionPlunder stage rule, Main stage rule, PVPDebugTest stage rule, StoryFight stage rule, festival boss companion buff

**Engine.** Ice Shackles (`vs_cold`), Protective Rune (`buffs`), Aberrancy and Blight Armor (`red`) handled from text.

## FightStatusAgentRateComponent (ledger rank 72)

**Behaviour.** Changes the chance that statuses are applied: adds prop `AddPropType` (2000 = StatusAdd1) to the roll for statuses matching `LimitActionTypes` / `LimitStatusTypes` (inferred). The list layout is [actions, status types, prop].

**Parameters.** 24012: Wet-like action types 57 (Frozen), 120; +30%, 2 rounds. 24013: status type 3 (abnormal debuff) -50%. 24014: action 63 (Blinding) -100% (Decoy Clone). 24015: action 54 (Confusion) -100% (monster Chaos Tyrant).

**Entities** (4): 24012, 24013, 24014, 24015

**Used by.** skills: Aqua Vortex, Decoy Clone, Frostsoul Ward, Thunder Judgment, Tideburst, 水幕天华, 水泡弹; monsters / stages: Ao Lie, Chaos Tyrant

**Engine.** Only as a `buffs` row on Aqua Vortex / Tideburst (not checked that the rate effect is what is modelled). Immunity versions: not handled.

## FightStatusActionInvisibleComponent (ledger rank 74)

**Behaviour.** Stealth marker, no fields [code]: the holder cannot be chosen as a target while it lasts (inferred from the texts 'Stealth').

**Parameters.** 24008 (summons start stealthed; monsters Killian, Alice), 24059 (Shadow Stealth, 2 rounds).

**Entities** (2): 24008, 24059

**Used by.** skills: Flame Wolf Summon, Flamewyrm Summon, Flora Summon, Frenzy Totem, Guardian Totem, Shadow Stealth, Shadowward, Treantling Summon; monsters / stages: Alice, Killian

**Engine.** Shadow Stealth / Shadowward handled from text (`on`, `red`). Summon stealth and monster stealth: not handled (targeting).

## FightStatusDamageGetTypeComponent (ledger rank 75)

**Behaviour.** When a damage result of `DamageType` (EDamageType: 1 Crit, 2 Block, 3 Dodge, 5 Immunity) happens on the holder, the status reacts with chance `Rate`, up to `MaxCount`; `ElementInfos` sets this per element; `FilterSkillIds` narrows it (inferred). Nine of the eleven use 5 (Immunity) with `Value=true`, mostly on survive / immune statuses: most likely it makes the incoming damage register as immune (unconfirmed).

**Parameters.** 25050: Fire -> Immunity, Water -> Crit (untraced). 60090 (gear): Dodge (3), `Rate` and `MaxCount` from the gear rolls. 24165: only skill 61660 (Guardian Totem).

**Entities** (11): 24007, 24080, 24081, 24165, 24301, 24510, 24519, 24649, 25050, 25190, 60090

**Used by.** skills: DNTwuliuqi_0525104, DNTxiaohei_1141, Divinity Guard, Fluidshift, Guardian Totem, Oath of Vigil, Shadow Vengeance, Unbroken Resolve; gear skills: Gear Affixes; monsters / stages: Chaos Tyrant, Lillie, Lord of Breach, Lord of Cacophony, Lord of Decay

**Engine.** Not read. The survival skills that carry it (Shadow Vengeance, Divinity Guard, Unbroken Resolve, Fluidshift, Guardian Totem) are handled by hand ops where listed under HpLimit.

## FightStatusDamageReduceAbsoluteComponent (ledger rank 77)

**Behaviour.** Reduces damage taken by the status' FinalDamageReducePercent with chance `Rate`; `Count` limits the number of hits (-1 = no limit), `DmgGreaterMaxHpPer` restricts it to hits above that share of max HP (-1 = all), `AutoRemove` ends it when the count runs out. The class keeps a trigger counter that the client only uses for effects [code].

**Parameters.** All 9 entities: Rate 1, no count, no threshold. Reductions: 90% (24082, 24083, 24734, 24828, 24936, 60054 gear), 99% (24691, Legion boss players), 100% (24557, monster Mysterious Armament), 10% (26090, stage).

**Entities** (9): 24082, 24083, 24557, 24691, 24734, 24828, 24936, 26090, 60054

**Used by.** skills: Indomitable Will, Resurrection, 应急力场, 般若波罗蜜！; gear skills: Urgent Protection; monsters / stages: Alice, Derrick, LegionBoss stage rule, Mysterious Armament, Wuji, Ylgr, Zero

**Engine.** 24082 (`lethal_buff`) and 24083 (`ally_revive`) handled. 24691, 24557, 24936, 26090, 24734, 24828, 60054: not handled.

## FightStatusGlobalRoundUpdateComponent (ledger rank 78)

**Behaviour.** On each change of the fight-wide round, if `Conditions` pass, run `InvokeList`, apply `StatusCfgs`, cast `Skills`, at most `MaxInvokeCount`; `TryAtStart` also checks at apply time (inferred).

**Parameters.** 24080 / 24081 / 24301: condition 'global round 4 counted over the status duration' (the 'up to 4 global turns' of Shadow Form). 24389 (Rapid Cast) / 24884: at start, change all skill cooldowns by -1. 25190 (monsters Lord of Breach, Chaos Tyrant): no conditions.

**Entities** (6): 24080, 24081, 24301, 24389, 24884, 25190

**Used by.** skills: Fluidshift, Guardian Totem, Oath of Vigil, Rapid Cast, Shadow Vengeance, 华山神龙; monsters / stages: Chaos Tyrant, Lillie, Lord of Breach, Lord of Cacophony, Lord of Decay, monster 4687

**Engine.** Rapid Cast (`precharge`), Shadow Vengeance (`shadow`), Guardian Totem, Oath of Vigil handled from text. 25190: not handled.

## FightStatusHitSummonComponent (ledger rank 79)

**Behaviour.** Named 'hit', used as a summon listener: `Create=true` applies `SummonStatusId` to each new summon of the holder; `Remove=true` casts `SkillId` when a summon leaves (inferred from texts). `FilterSubstitute`, `FilterCondition` (summon gameplay tags), `MaxCount`, `Rate`, `CheckSummonLifeDuration`.

**Parameters.** 25012 Summons Frenzy -> 24070; 25015 Soul Impact -> skill 11020 on removal; 25068 -> 24071; 25112 Soul Spark -> 24072; 25256 -> 24042; 25257 Pact Hex -> 24039; 25281 Soulbinder -> 24206 (first one only); 60250 / 60260 gear affixes.

**Entities** (9): 25012, 25015, 25068, 25112, 25256, 25257, 25281, 60250, 60260

**Used by.** skills: Eidolon Whisper, Pact Hex, Soul Impact, Soul Spark, Soulbinder, Summoning Pact, Summons Frenzy; gear skills: Gear Affixes; monsters / stages: Killian

**Engine.** Summon Charms handled from text (`sum`, `on`). Gear affixes 60250 / 60260: not handled.

## FightStatusRoleDieComponent (ledger rank 86)

**Behaviour.** When a unit of `CharacterTypes` (1 Player, 3 Summon) of the same faction (and, with `MasterType=2`, owned by the holder) dies (`TryAtRemove`: or expires), after `MeetCount` deaths cast `SkillCfgs` / apply `StatusCfgs`, at most `MaxCount` (inferred).

**Parameters.** 25014 Resurrection (skills 11470, 11490, once); 25105 Soulbond Restoration (12050); 25151 Soulweave (12480, MeetCount 3, once); 25280 Deathrattle; 60480 Soulbond Echo (status 60481, chance and count from the gear).

**Entities** (5): 25014, 25105, 25151, 25280, 60480

**Used by.** skills: Deathrattle, Resurrection, Soulbond Restoration, Soulweave; gear skills: Soulbond Echo; monsters / stages: Alice, Killian

**Engine.** Resurrection (`ally_revive`), Soulbond Restoration and Deathrattle (`on`), Soulweave (`fiend`) handled from text; Soulbond Echo not.

## FightStatusSkillReplayComponent (ledger rank 87)

**Behaviour.** After the holder casts a skill of the allowed kind, with chance `Rate` (+`AddRateWhenNotHit` after each miss), cast it again, at most `MaxCountEachRound` per round (-1 unlimited); `IsCheckSkillLimitedTimes`, `TriggerInGameStatusList [2]`, gameplay-tag `FilterCondition` (inferred).

**Parameters.** 24053 Riptide 30%, 2 per round; 25329 40% +20%, 1 per round; 24589 30% unlimited; 24596 60% once (monster Rockspiker); 60150 Gear Affixes (rate and count from gear rolls).

**Entities** (6): 24053, 24589, 24596, 25329, 26089, 60150

**Used by.** skills: Riptide, SNS大臣; gear skills: Gear Affixes; monsters / stages: Rockspiker

**Engine.** Riptide handled (`recast`). Monster Rockspiker, 25329 and gear affix: not handled.

## FightStatusDoDamageHandleComponent (ledger rank 141)

**Behaviour.** When the holder (or the units in `DoDamageSourceCfg`) deals damage matching `HitSkillElementTypes` (excluding `IgnoreHitSkills`, teammates if `IgnoreTeammate`), with chance `Rate`, apply `StatusCfgs` to the target / cast `SkillCfgs`, up to `MaxTriggerCount`, counted per `RoundCountCfg`; `AffectedByProp` = the chance goes through effect hit / resist (inferred).

**Parameters.** 25031 Shadow Erosion: Dark -> status 24222 on the target, 40%. 25099 Cyclone Lament: Wind -> 24488, 35%. 25250 Retributive Might: element 0 (Physical) -> 24267, 70% (the three match the skill texts). 25286 Flora Summon: counts damage of the holder's summons (character types 3, 7), max 16, reset every 2 rounds. The proc chance is `BasePercent` on each `StatusCfgs` entry (info `Rate` stays 1.0).

**Entities** (4): 25031, 25099, 25250, 25286

**Used by.** skills: Cyclone Lament, Flora Summon, Retributive Might, Shadow Erosion; monsters / stages: Lillie, Lucille

**Engine.** Shadow Erosion, Cyclone Lament (`on`), Retributive Might (`hit_buff`) handled from text; Flora Summon's reaction not.

## FightStatusHpIncreaseUnitComponent (ledger rank 142)

**Behaviour.** Subclass of `HpDecreaseUnit` with the same fields: per `UnitHpPer` of max HP (of `TargetType` 2 = holder) crossed, apply `StatusList`, at most `InvokeMaxCountOnHpChange` per change and `MaxCount` in total; `TryAtStart`. 'Increase' = removes / reverses as HP comes back (inferred from the name pair).

**Parameters.** Unit 5-15%, 5 per change: Desperate Valor, Frame of Battles, Potential Vitality, Fortified Shell, gear skills Emergency Triage, Bloodthirst.

**Entities** (8): 25034, 25063, 25094, 25213, 25255, 60680, 60760, 60980

**Used by.** skills: Desperate Valor, Fortified Shell, Frame of Battles, Potential Vitality, 玉总手段; gear skills: Bloodthirst, Emergency Triage

**Engine.** Companion Charms handled (`hp_lost_buff`); the gear skills not.

## FightStatusForbiddenComponent (ledger rank 143)

**Behaviour.** Decides whether another status may be applied. `EvaluationPhase` and a polymorphic `ForbiddenSetting` (class names resolved by field count only) (inferred).

**Parameters.** 24202: phase 0, 'same status exists' on itself, forbidden=true. 24203: phase 1, 'first apply of status 24202', forbidden=false. Both are once-only guards on the Covenant Aegis / Fluidshift / Sinseal chain.

**Entities** (2): 24202, 24203

**Used by.** skills: Covenant Aegis, Fluidshift, Sinseal; monsters / stages: Astrarex, monster 4688, monster 4689

**Engine.** Not read; the once-only limits are written into the hand ops.

## FightStatusRoundBeforeEndComponent (ledger rank 144)

**Behaviour.** Just before the holder's turn ends, casts `SkillCfg` entries, in stack order if `InvokeOrderByStack` (one per stack), with `InvokeInterval`, `AutoReduceStack` spending a stack per cast (inferred).

**Parameters.** 24166 / 24385 / 24720: up to 10 Wind Orb casts (skills 13390, 12030, 14000). 24843 (Nethercrown): skill 14260, max stack 8, spends stacks.

**Entities** (4): 24166, 24385, 24720, 24843

**Used by.** skills: Bladegale Conflux, Nethercrown, Sharp Feathers, Tempest Call, 死魂共鸣; monsters / stages: Wuji, Ylgr

**Engine.** Tempest Call (`orbs`), Sharp Feathers, Bladegale Conflux (`on`), Nethercrown (`crown`): handled from text.

## FightStatusShareStackComponent (ledger rank 145)

**Behaviour.** Holds one `StackCount` shared by all statuses with the same `ShareId` on a unit: `ChangeStackCount(delta)` adds and clamps at 0 [code]. Which component reads it for the cap is server side.

**Parameters.** ShareId 24029 = Wind Orb statuses (24166, 24385, 24720, max 10): one shared orb pool. ShareId 25300 = Omnirune Sigil runes (24022-24025, max 2 each).

**Entities** (7): 24022, 24023, 24024, 24025, 24166, 24385, 24720

**Used by.** skills: Bladegale Conflux, Omnirune Sigil, Sharp Feathers, Tempest Call; monsters / stages: Wuji, Ylgr

**Engine.** Not checked: whether `orbs` / the Sigil ops share one pool and cap across these three orb sources. Worth a test.

## FightStatusHitCustomCureComponent (ledger rank 148)

**Behaviour.** When the holder's hit (`HitSourceType` 2) passes the hit conditions, cast `SkillId` as a heal built from the damage done (SuckHpByDamage, FixedSuckHp), limited by `SuckHpLimitPercent` / a per-round reset (inferred).

**Parameters.** 24046 (Veritas Pact) 10%; 24132 0.5%, max stack 20; 25023 (Blade of Lament) 3.05% + 510, skill 10520; 26001 / 26007 stage (26007: 8%); 60711 (Spoils of War) 4%, 2 rounds, skill 60712.

**Entities** (6): 24046, 24132, 25023, 26001, 26007, 60711

**Used by.** skills: Blade of Lament, Veritas Pact; gear skills: Spoils of War; monsters / stages: Flamoenix, Ming - Shadow

**Engine.** Blade of Lament (`lifesteal`), Veritas Pact handled. Spoils of War and 24132: not handled (no rules row uses them).

## FightStatusPropBySkillComponent (ledger rank 149)

**Behaviour.** A stat bonus (the status' props) that counts only for listed skills: `SkillType` action types `[2, 6]` (cast Techniques) and `SkillIds` (inferred).

**Parameters.** 24052 Shattering Sigil: StatusDmgVulnerablePer 60%. 24147 Bloodlust Zeal: 21.4% + 2140. 24436 Punishment Sigil: 20% + 2000, skill 12000 only.

**Entities** (3): 24052, 24147, 24436

**Used by.** skills: Bloodlust Zeal, Punishment Sigil, Shattering Sigil; monsters / stages: Vigard - Shadow

**Engine.** Handled from text (`next_vul`, `on`, `sigil`).

## FightStatusStackChangeComponent (ledger rank 150)

**Behaviour.** When applied (or on its trigger), changes the stack count of the listed status by the listed delta, at most `MaxCount` times (inferred).

**Parameters.** 24036 (-1 on 24035, max 5), 24069, 24169 (-1 Blade Soul 24168), 24490 (-1 on 24477, Vital Rhythm, 1 round).

**Entities** (14): 24036, 24069, 24169, 24490, 24632, 25131, 25132, 25133, 25214, 60682, 60762, 60782, 60982, 60992

**Used by.** skills: Starfire Edge, Vital Rhythm; gear skills: Duskveil; monsters / stages: Ylgr

**Engine.** Starfire Edge (`on`), Vital Rhythm (`rhythm`) handled from text.

## FightStatusAccDmgAndCastCustomDamageComponent (ledger rank 152)

**Behaviour.** While on the target, adds up damage it takes; `AccumulationDamagePer` is the stored share (3000 = 30%); at status end casts `StatusTriggerSkillCfg` with that total as True damage (inferred; matches the Sinseal text).

**Parameters.** 24062: skill 13148, 30%, DamageType 1, hit types 1-7, `TriggerDamageAddToDamageSource`, 1 round.

**Entities** (1): 24062

**Used by.** skills: Sinseal; monsters / stages: monster 4688, monster 4689

**Engine.** Handled from text (`hex`).

## FightStatusRoundCheckSkillComponent (ledger rank 153)

**Behaviour.** At the end of the turn of `ListenTargetType` (2 = holder): if it used no Technique this turn, cast `TriggerSkillCfgs` / apply statuses. The 'no Technique' condition is from the skill texts; no field expresses it, so it is inside the component [inferred].

**Parameters.** 25114 Frost Guard: skill 12160. 25139 Holy Recuperation: skills 12500, 12640.

**Entities** (2): 25114, 25139

**Used by.** skills: Frost Guard, Holy Recuperation; monsters / stages: Vigard - Shadow

**Engine.** Handled from text (`frost`, `idle_buff`).

## FightStatusRoleSummonCountComponent (ledger rank 154)

**Behaviour.** While the holder has summons on the field, keeps `StatusCfg` applied; `UpdateStatusStack` sets its stacks to the number of summons up to `LimitCount` (inferred).

**Parameters.** 25104 Soul Pact Resonance -> 24133. 60560 Resonance -> 60561, up to 3.

**Entities** (2): 25104, 60560

**Used by.** skills: Soul Pact Resonance; gear skills: Resonance; monsters / stages: Killian

**Engine.** Soul Pact Resonance handled (`with_unit`); gear skill Resonance not.

## FightStatusAirComboComponent (ledger rank 161)

**Behaviour.** Listens for the holder's (or creator's, `TriggerByCreator`) Technique putting an enemy airborne (`SourceType` 1 Me); casts `Skills` / applies `StatusList`; `NotTriggerContinuously` = only on the change from not airborne; `TargetDistance`, `DistanceOrigin`, `FilterSkillTypes`, `MaxCount` (inferred; 'from a normal state' matches the text).

**Parameters.** 25266 Rupture Storm: casts 13180 (trigger one Laceration), no distance or count limit.

**Entities** (1): 25266

**Used by.** skills: Rupture Storm; monsters / stages: Elio

**Engine.** Not handled: `lac_boost` adds Laceration damage from text; whether the launch trigger is modelled was not checked in the row beyond that op. Elio uses it from stage level 240.

## FightStatusApplyToTargetsComponent (ledger rank 162)

**Behaviour.** Keeps `StatusList` applied to all units of `TargetType` (2 Friend) relative to `MeFaction` with `CharacterTypes` (1 Player, 4 Npc), including new ones; removed at end / when the creator dies (inferred).

**Parameters.** 25208 Born Leader -> 24676; 25211 -> 24850; 25333 -> 24738.

**Entities** (3): 25208, 25211, 25333

**Used by.** skills: Born Leader, 吉祥物, 啰里啰嗦

**Engine.** Not handled (team auras of companions).

## FightStatusBackToLifeComponent (ledger rank 163)

**Behaviour.** `Start()` sets the holder's HP to 1 and fires the back-to-life event [code]. The heal is a separate cast.

**Parameters.** 24233, 1 round, no fields.

**Entities** (1): 24233

**Used by.** skills: Resurrection; monsters / stages: Alice

**Engine.** `ally_revive` covers Resurrection.

## FightStatusSelectByAnywayComponent (ledger rank 164)

**Behaviour.** One branch of a selector: `Priority` 100 fallback; applies `StatusTriggerStatusCfgs` when picked (inferred).

**Parameters.** 25154 -> 24026; 25265 -> 24514.

**Entities** (2): 25154, 25265

**Used by.** skills: Omnirune Sigil, Rejuvenating Elixir

**Engine.** Not read; see SelectByHasEquipSkill.

## FightStatusSelectByHasEquipSkillComponent (ledger rank 165)

**Behaviour.** The other branch: if the holder has one of `PassiveSkills` / `ActiveSkills`, apply these statuses instead of the fallback (inferred).

**Parameters.** 25154: passive skill entity 25284 -> 24027. 25265: 25300 -> 24515.

**Entities** (2): 25154, 25265

**Used by.** skills: Omnirune Sigil, Rejuvenating Elixir

**Engine.** Not read. Matters only for a setup that equips both Charms (an upgrade variant).

## FightStatusSelectorComponent (ledger rank 166)

**Behaviour.** No fields [code]: marks a status that runs the Select* components beside it and takes the matching one (inferred).

**Parameters.** 25154 Rejuvenating Elixir, 25265 Omnirune Sigil.

**Entities** (2): 25154, 25265

**Used by.** skills: Omnirune Sigil, Rejuvenating Elixir

**Engine.** Not read.

## FightStatusSkillModifyCDComponent (ledger rank 167)

**Behaviour.** On invoke, changes the cooldown of `Count` skills (random if `IsRandom`) that are cooling down by `ModifyCD` turns; `CDOffset` and `StatusTriggerSkillCfgs` (helper 10170). The client part only fires a 'CDModify' effect event [code]; the change itself is inferred.

**Parameters.** All -1, 1 skill, random, 1 round (24167 Temporal Swiftness; 25183; 60481 Soulbond Echo; 60801 Tidebreak).

**Entities** (4): 24167, 25183, 60481, 60801

**Used by.** skills: Temporal Swiftness; gear skills: Soulbond Echo, Tidebreak

**Engine.** Temporal Swiftness handled (`on`). Gear skills Soulbond Echo, Tidebreak: not handled.

## FightStatusConsumeStackSkillDmgScaleComponent (ledger rank 193)

**Behaviour.** Spends stacks (`FightStatusConsumeStackCfg`) when the listed skill is cast and adds `ScaleValuePerStack` per stack to its damage; `IsRemoveStatusWhenSkillEnd` (inferred; unit of the value unconfirmed).

**Parameters.** 24768: 1000 per stack, its own stacks, skill 68270.

**Entities** (1): 24768

**Used by.** skills: 能吃的野草, 贝斯演奏

**Engine.** Not handled (two companion skills with Chinese placeholder names).

## FightStatusOnEndComponent (ledger rank 194)

**Behaviour.** When a status in `StatusClassIds` / `StatusTypes` that the holder applied ends, cast / apply, `MaxCount`, `DestoryOnTriggerMaxCount` (inferred).

**Parameters.** 24487 Shattering Ice: watches 24215, 24226, 24416 (Frozen), casts 11410 once.

**Entities** (1): 24487

**Used by.** skills: Shattering Ice

**Engine.** Handled from text (`on`).

## FightStatusPropByStatusComponent (ledger rank 195)

**Behaviour.** A stat bonus applied only to effects of certain statuses: `IncludeProptypes`, `IsShieldStatus`, `HitTargetType`, `MaxCount` (inferred).

**Parameters.** 25109 Holy Aegis: shield statuses scaling with 226 get StatusShieldAddPercent 35%.

**Entities** (1): 25109

**Used by.** skills: Holy Aegis

**Engine.** Handled from text (`stat`).

## FightStatusRoleDieToOtherByShieldProcessorComponent (ledger rank 196)

**Behaviour.** On a qualifying death, picks `ApplyCount` unit(s) of `TargetType` (7 = MySummon) passing `ApplyEntityFilterCondition` and applies `StatusCfgs` (inferred).

**Parameters.** 25280: status 24205 (shield), dying unit tag 32768, receiver tag 98304.

**Entities** (1): 25280

**Used by.** skills: Deathrattle

**Engine.** Deathrattle handled from text (`on`).

## FightStatusSkillPermanentReduceCdComponent (ledger rank 197)

**Behaviour.** Lowers a skill's base cooldown by `ReduceCd` for the rest of the fight (inferred; which skill is chosen is not in the data).

**Parameters.** 24852 (with a Logic script), 60160 (gear affix). ReduceCd 1.

**Entities** (2): 24852, 60160

**Used by.** skills: 玉总手段; gear skills: Gear Affixes

**Engine.** Not handled.

## FightStatusTriggerSkillRateComponent (ledger rank 198)

**Behaviour.** Raises the chance of a triggered skill (the Charm's proc) by prop `AddPropType` when the target has any of `HasAnyStatus` (inferred).

**Parameters.** 24440 Thunder Judgment: if the target has 24441 or 24012, +StatusAdd1 = 200% (50% -> 100% per text).

**Entities** (1): 24440

**Used by.** skills: Thunder Judgment

**Engine.** Handled from text (`on`).

## FightStatusOnStartComponent (ledger rank 208)

**Behaviour.** When a status of `StatusTypes` (2 Debuff, 3 Ailment) starts on the holder, from `StatusCreatorType` (2 = enemy), cast `StatusTriggerSkillCfgs` / apply statuses, `MaxCount` / `EachRoundMaxCount` (inferred).

**Parameters.** 60580 Backlash: casts 60581 at the source (trigger target); per-round limit and damage % from the gear rolls.

**Entities** (1): 60580

**Used by.** gear skills: Backlash

**Engine.** Not handled.

## FightStatusFollowTargetDieComponent (ledger rank 279)

**Behaviour.** Ends the status when its target unit dies: `FollowTargetType` 4 (ApplicatorMaster), `DieId` (inferred).

**Parameters.** 24001: FollowTargetType 4, DieId 24000. Boss stages only.

**Entities** (1): 24001

**Used by.** monsters / stages: Arcuryx, Astrarex, Chaos Cradle, Chaos Herald, Clockwork King, Ghost Pirate Ship

**Engine.** Not handled.

## FightStatusDamageCustomComponent (ledger rank 290)

**Behaviour.** Listens for damage / cure results (flags), optionally accumulating by element, and casts `SkillId` or the skills in `CustomDamageCfgs` with damage from the accumulated amount (inferred).

**Parameters.** 24218: casts 10120, DamageByDamage 9.2%, 3 rounds, 5 stacks, untraced. 24625 (monster Yoldra): accumulates 10% of Water/Fire damage and switches between skills 63050 / 63040.

**Entities** (2): 24218, 24625

**Used by.** monsters / stages: Yoldra

**Engine.** Not handled (Yoldra only).

## FightStatusDamageProcessNoIndependentMultiplierComponent (ledger rank 308)

**Behaviour.** Same fields as `DamageProcess`; the name says the bonus is added into the shared bonus bucket instead of multiplying on its own [inferred, unconfirmed].

**Parameters.** 24198 (Ravenous Curse mark): add 228 StatusDmgVulnerablePer 15%, `TriggerOnlyDamageFromCreatorAndSummons` true, 2 rounds.

**Entities** (1): 24198

**Used by.** skills: Ravenous Curse, 狂噬秘文·尘蟒蚀界

**Engine.** Ravenous Curse: handled as a debuff (`buffs`). Whether the engine multiplies it separately was not checked against this rule.

## FightStatusBattleFormulaDamageCustomPropsComponent (ledger rank 311)

**Behaviour.** Like `DamageReduceAbsolute` but inside the damage formula at `Phase` (1 = BeforeFixedDamageReduce): adds prop `DmgReducePer` for a qualifying hit.

**Parameters.** 24181 (Spirit Aegis mark): only hits above 4% of max HP, `Count` 1, AutoRemove, StatusDmgReducePer 21% + 4000.

**Entities** (1): 24181

**Used by.** skills: Spirit Aegis

**Engine.** Handled from text (`ward`).

## FightStatusConsumeStackCountComponent (ledger rank 312)

**Behaviour.** Each time `StackCount` stacks of `TargetStatusClassId` are spent, apply `StatusTriggerStatusCfgs` (inferred).

**Parameters.** 25278 Energy Flux: 2 Charge (24031) -> status 24187.

**Entities** (1): 25278

**Used by.** skills: Energy Flux

**Engine.** Handled from text (`charge`).

## FightStatusReduceStatusLifeComponent (ledger rank 313)

**Behaviour.** Shortens the duration of statuses whose source matches `FilterCondition` by `ReduceRoundCount` (inferred).

**Parameters.** 24072 Soul Spark: -2 rounds on summons (tag 33554432); status also gives AttackScale 45% + 6000.

**Entities** (1): 24072

**Used by.** skills: Soul Spark

**Engine.** Handled from text (`sum`).

## FightStatusRoundTrackDamageComponent (ledger rank 314)

**Behaviour.** Records damage taken per source over a round; at `RoundPhase` applies statuses / skills to the top source (the text: the enemy that dealt the most DMG) and resets; `IncludeShieldDamage`, `OnlyDamageType` (inferred).

**Parameters.** 25294: status 24147 on the trigger target (mark) and 24159 on the holder.

**Entities** (1): 25294

**Used by.** skills: Bloodlust Zeal

**Engine.** Bloodlust Zeal handled from text (`on`).

## FightStatusUnflinchingOnDamageComponent (ledger rank 315)

**Behaviour.** With chance `Rate`, the holder ignores the movement effect (knockback / pull); the client part only fires an 'Unflinching' effect event [code].

**Parameters.** 25275 Divine Bulwark: 0.5.

**Entities** (1): 25275

**Used by.** skills: Divine Bulwark

**Engine.** Handled from text (`push_immune`).

## FightStatusUpSpeedIfPVEAndRankSuppressionComponent (ledger rank 392)

**Behaviour.** A `FightStatusPropComponent` subclass with no fields [code]; by name, grants its Speed props only in PvE when a rank-suppression condition holds (unconfirmed).

**Parameters.** 26026. No user traced.

**Entities** (1): 26026

**Used by.** nothing traced

**Engine.** Not handled.

## Appendix A: decoded values per entity

Fields that are 0, false, empty or null are left out, as is `BasePercent` when it is 1.0. `dur` / `stk` = `DurationRound` / `MaxStackedCount` of the status. Scripted components are in B and C.


### DamageRemove
```
24269 dur=-1 stk=10 prop=None {"StatusDamageTypeCfg":{"IsDamage":true,"IsBlock":true},"StatusAutoRemoveCfg":{"Duration":-1.0,"MaxCount":1,"RemoveTarget":6}}
```

### MoveScope
```
25027 dur=-1 stk=0 prop=None {"Rate":1.0,"ScopeGridItemId":3320,"GridItemStatus":[11632],"Scopes":[{"Rate":0.3},{"Scope":{"X":1},"Rate":0.3},{"Scope":{"Y":1},"Rate":0.3},{"Scope":{"X":-1},"Rate":0.3},{"Scope":{"Y":-1},"Rate":0.3}],"TryAtStart":true,"MaxCount":-1}
60060 dur=-1 stk=0 prop=None {"StatusReplacePropertyValues":[{"PropertyName":"Rate","SpecialParamProp":5001}],"ScopeGridItemId":3320,"GridItemStatus":[60063],"Scopes":[{"Scope":{"X":1},"Rate":1.0},{"Scope":{"Y":1},"Rate":1.0},{"Scope":{"X":-1},"Rate":1.0},{"Scope":{"Y":-1},"Rate":1.0}],"MaxCount":-1}
```

### DamageProcess
```
24062 dur=1 stk=0 prop={"StatusDmgAddPer":5000,"FixedStatusDmgAdd":3505} [[],2,0,1,[],0,231,true,true,false,false]
25108 dur=-1 stk=0 prop={"StatusDmgReducePer":2916,"FixedStatusDmgReduce":4500} [[],2,0,1,[58],232,0,false,false,false,true]
25126 dur=-1 stk=0 prop={"StatusDmgReducePer":1000} [[],2,0,1,[58],232,0,false,false,false,false]
25136 dur=-1 stk=0 prop={"BeCureAddPercent":1000,"BeCureAdd":1469} [[],2,0,2,[],0,2000,false,false,false,false]
25367 dur=-1 stk=0 prop={"StatusDmgReducePer":3000,"FixedStatusDmgReduce":3000} [[],2,0,1,[58],232,0,false,false,false,true]
```

### ActionStart
```
24148 dur=1 stk=-1 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":13498,"Source":3,"Target":2,"TargetPos":1}]}
24346 dur=2 stk=10 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":58980,"Source":3,"Target":2,"TargetPos":1,"StackedCountToDamageFactor":true}]}
24376 dur=1 stk=-1 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":11950,"Source":3,"Target":2,"TargetPos":1}]}
24460 dur=2 stk=-1 prop={"StatusAdd1":250} {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":57880,"Source":3,"Target":2,"TargetPos":1,"CustomDamageInfo":{"TargetType":2,"BaseCurrentHp":true,"DamageProp":2000,"UpperLimitTarget":3,"UpperLimitPropType":1,"UpperLimitPercent":2500}}]}
24488 dur=1 stk=-1 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":12660,"Source":3,"Target":2,"TargetPos":1}]}
24491 dur=1 stk=-1 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":58420,"Source":3,"Target":2,"TargetPos":1,"CustomDamageInfo":{"TargetType":2,"BaseCurrentHp":true,"DamageProp":2000,"UpperLimitTarget":3,"UpperLimitPropType":1,"UpperLimitPercent":2500}}]}
24546 dur=1 stk=-1 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":59130,"Source":3,"Target":2,"TargetPos":1,"CustomDamageInfo":{"TargetType":2,"BaseCurrentHp":true,"DamageProp":2000,"UpperLimitTarget":3,"UpperLimitPropType":1,"UpperLimitPercent":2500}}]}
24594 dur=1 stk=-1 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":62040,"Source":3,"Target":2,"TargetPos":1,"CustomDamageInfo":{"TargetType":2,"BaseCurrentHp":true,"DamageProp":2000,"UpperLimitTarget":3,"UpperLimitPropType":1,"UpperLimitPercent":2500}}]}
24692 dur=1 stk=-1 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":13760,"Source":3,"Target":2,"TargetPos":1}]}
24754 dur=1 stk=-1 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":64310,"Source":3,"Target":2,"TargetPos":1,"CustomDamageInfo":{"TargetType":2,"BaseCurrentHp":true,"DamageProp":2000,"UpperLimitTarget":3,"UpperLimitPropType":1,"UpperLimitPercent":2500}}]}
24755 dur=1 stk=-1 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":64330,"Source":3,"Target":2,"TargetPos":1,"CustomDamageInfo":{"TargetType":2,"BaseCurrentHp":true,"DamageProp":2000,"UpperLimitTarget":3,"UpperLimitPropType":1,"UpperLimitPercent":2500}}]}
24756 dur=1 stk=-1 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":64350,"Source":3,"Target":2,"TargetPos":1,"CustomDamageInfo":{"TargetType":2,"BaseCurrentHp":true,"DamageProp":2000,"UpperLimitTarget":3,"UpperLimitPropType":1,"UpperLimitPercent":2500}}]}
24836 dur=2 stk=-1 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":65160,"Source":3,"Target":2,"TargetPos":1,"CustomDamageInfo":{"TargetType":2,"BaseCurrentHp":true,"DamageProp":2000,"UpperLimitTarget":3,"UpperLimitPropType":1,"UpperLimitPercent":2500}}]}
24872 dur=1 stk=-1 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":14350,"Source":3,"Target":2,"TargetPos":1}]}
60070 dur=-1 stk=0 prop=None {"StatusReplacePropertyValues":[{"PropertyName":"Rate","SpecialParamProp":5001}],"ActionTypes":[1,6,7,8],"Skills":[{"SkillId":60071,"Source":2,"Target":2,"TargetPos":1,"CustomDamageInfo":{"TargetType":2,"BaseCurrentHp":true,"DamageProp":2000,"UpperLimitTarget":3,"UpperLimitPropType":1,"UpperLimitPercent":5000}}]}
60630 dur=-1 stk=0 prop=None {"StatusReplacePropertyValues":[{"PropertyName":"Rate","SpecialParamProp":5001}],"ActionTypes":[1,6,7,8],"Skills":[{"SkillId":60631,"Source":2,"UseAI":true,"Target":2,"TargetPos":1}]}
60690 dur=-1 stk=0 prop=None {"ActionTypes":[1,6,7,8],"Rate":1.0,"Skills":[{"SkillId":60691,"Source":2,"UseAI":true,"Target":2,"TargetPos":1,"CustomDamageInfo":{"TargetType":2,"BaseCurrentHp":true,"DamageProp":2000,"UpperLimitTarget":3,"UpperLimitPropType":1,"UpperLimitPercent":5000}}]}
```

### CureReduce
```
24223 dur=1 stk=0 prop=None {"ReduceCurePer":1.0,"Rate":1.0}
25136 dur=-1 stk=0 prop={"BeCureAddPercent":1000,"BeCureAdd":1469} {"ReduceCurePer":1.0,"Rate":1.0,"IsCheckSkillTrigger":true,"StatusCfgs":[{"StatusId":24435,"ApplyTarget":2}],"ExcuteOrder":1001,"FilterCondition":["SourceEntityGameplayTagFilter",{"Query":{"Desc":{"V0":{"Tags":{"V0":256},"Type":2}},"Length":1}}]}
```

### HitApplyDamage
```
24047 dur=2 stk=0 prop={"StatusDmgAddPer":3571,"FixedStatusDmgAdd":1669} {"DamageType":1,"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true}
24053 dur=2 stk=0 prop={"StatusDmgAddPer":5000,"FixedStatusDmgAdd":3000} {"DamageType":1,"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true}
24067 dur=3 stk=0 prop={"StatusDmgAddPer":8000,"FixedStatusDmgAdd":1000} {"DamageType":1,"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true}
24079 dur=-1 stk=0 prop={"StatusDmgAddPer":5000} {"DamageType":1,"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true,"FightStatusConsumeStackCfg":{"ConsumeStackStatusEntityClassId":24031,"TriggerSkillEntityClassIds":[12860,14070],"TriggerApplyStackMinCount":5,"ConsumeStackCount":5},"IsRemoveFollowRootParent":true}
24197 dur=-1 stk=2 prop={"StatusDmgAddPer":2250,"FixedStatusDmgAdd":2086} {"DamageType":1,"TargetSkillEntityClassIds":[12822,12572,12832,12602],"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true}
24208 dur=-1 stk=0 prop={"StatusDmgAddPer":-9900} {"DamageType":1,"ReducePercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true}
24300 dur=-1 stk=0 prop={"StatusDmgAddPer":7500,"FixedStatusDmgAdd":1500} {"DamageType":1,"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true}
24590 dur=-1 stk=0 prop={"StatusIgnoreDefence":1000} {"DamageType":1,"AddPercentPropType":245,"ScaleByHpType":5,"HpDecreaseUnit":0.15,"MaxHpScale":5.0,"ApplyTargetCharacterTypeIfSubstitute":true}
24690 dur=1 stk=0 prop={"StatusIgnoreDefence":10000} {"DamageType":1,"TargetSkillEntityClassIds":[68010],"AddPercentPropType":245,"ApplyTargetCharacterTypeIfSubstitute":true}
25095 dur=-1 stk=0 prop={"StatusDmgAddPer":550,"FixedStatusDmgAdd":1100} {"DamageType":1,"AddPercentPropType":231,"ScaleByHpType":5,"HpDecreaseUnit":0.15,"MaxHpScale":5.0,"ApplyTargetCharacterTypeIfSubstitute":true}
25098 dur=-1 stk=0 prop={"FinalCureScale":1000} {"DamageType":2,"TargetSkillEntityClassIds":[12040],"AddPercentPropType":321,"ScaleByEntityCount":{"Range":[{},{"Y":1},{"X":-1},{"X":1},{"Y":-1},{"Y":2},{"X":-1,"Y":1},{"X":1,"Y":1},{"X":-2},{"X":2},{"X":-1,"Y":-1},{"X":1,"Y":-1},{"Y":-2}],"EntityClassId":3051,"MaxCount":6,"ResultOffset":-1},"ApplyTargetCharacterTypeIfSubstitute":true}
25135 dur=-1 stk=0 prop={"StatusDmgAddPer":2600,"FixedStatusDmgAdd":2600} {"DamageType":1,"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true,"FilterCondition":["SourceEntityGameplayTagFilter",{"Query":{"Desc":{"V0":{"Tags":{"V0":8192}}},"Length":1}}]}
25141 dur=-1 stk=0 prop={"StatusDmgAddPer":4500,"FixedStatusDmgAdd":4500} {"DamageType":1,"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true,"FilterCondition":["SourceEntityGameplayTagFilter",{"Query":{"Desc":{"V0":{"Tags":{"V0":4096}}},"Length":1}}]}
25266 dur=-1 stk=0 prop={"StatusDmgAddPer":4500,"FixedStatusDmgAdd":4173} {"DamageType":1,"TargetSkillEntityClassIds":[11950,12660,13498,13760],"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true}
25282 dur=-1 stk=0 prop={"StatusDmgAddPer":5000,"FixedStatusDmgAdd":5000} {"DamageType":1,"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true,"FilterCondition":["SourceEntityGameplayTagFilter",{"Query":{"Desc":{"V0":{"Tags":{"V0":2048}}},"Length":1}}]}
26004 dur=-1 stk=0 prop={"FinalCharacterDamageScale":-8000,"FinalSummonDamageScale":-4000,"AbnormalDebuffRateScale":-6666} {"DamageType":1,"TargetSkillEntityClassIds":[10100],"ReducePercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26005 dur=-1 stk=99 prop={"FinalCharacterDamageScale":1000,"FinalSummonDamageScale":1000} {"DamageType":1,"TargetSkillEntityClassIds":[10100],"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26012 dur=-1 stk=99 prop={"SpeedScale":1000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26013 dur=-1 stk=99 prop={"AttackScale":2000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26014 dur=-1 stk=99 prop={"DefenceScale":2000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26015 dur=-1 stk=99 prop={"FinalCharacterDamageScale":2000,"FinalSummonDamageScale":2000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26016 dur=-1 stk=99 prop={"AttackScale":1000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26017 dur=-1 stk=99 prop={"StatusDmgAddPer":2000} {"DamageType":1,"TargetSkillEntityClassIds":[10100],"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26021 dur=-1 stk=99 prop={"MaxHpScale":1000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26022 dur=-1 stk=99 prop={"DefenceScale":1000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26025 dur=-1 stk=4 prop={"FinalCureScale":-2000,"FinalShieldScale":-2000} {"DamageType":1,"TargetSkillEntityClassIds":[10100],"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26032 dur=-1 stk=99 prop={"StatusDmgAddPer":2500} {"DamageType":1,"TargetSkillEntityClassIds":[10100],"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26036 dur=-1 stk=99 prop={"FinalShieldScale":-2000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26037 dur=-1 stk=99 prop={"FinalCureScale":-2500,"FinalShieldScale":-5500} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26060 dur=-1 stk=0 prop={"StatusIgnoreDefence":1000} {"DamageType":1,"AddPercentPropType":245,"ScaleByHpType":5,"HpDecreaseUnit":0.15,"MaxHpScale":5.0,"ApplyTargetCharacterTypeIfSubstitute":true}
26100 dur=-1 stk=99 prop={"AttackScale":1500,"DefenceScale":1500,"MaxHpScale":1500,"SpeedScale":1500,"CureAddPercent":5000,"StatusDmgAddPer":4000,"StatusDmgReducePer":2000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26101 dur=-1 stk=99 prop={"AttackScale":2000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26102 dur=-1 stk=99 prop={"DefenceScale":2000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26103 dur=-1 stk=99 prop={"MaxHpScale":2000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26104 dur=-1 stk=99 prop={"SpeedScale":2000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26105 dur=-1 stk=99 prop={"StatusDmgAddPer":2000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26106 dur=-1 stk=99 prop={"AttackScale":1000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26107 dur=-1 stk=99 prop={"DefenceScale":1000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26108 dur=-1 stk=99 prop={"MaxHpScale":1000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26109 dur=-1 stk=99 prop={"SpeedScale":1000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
26110 dur=-1 stk=99 prop={"StatusDmgAddPer":1000} {"DamageType":1,"AddPercentPropType":307,"ApplyTargetCharacterTypeIfSubstitute":true}
60230 dur=-1 stk=0 prop={"StatusDmgAddPer":480} {"DamageType":1,"IsCheckTargertShield":true,"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true}
60240 dur=-1 stk=0 prop={"StatusDmgAddPer":480} {"DamageType":1,"CharacterType":3,"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true}
60270 dur=-1 stk=0 prop={"StatusDmgAddPer":420} {"DamageType":1,"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true,"FilterCondition":["SourceEntityGameplayTagFilter",{"Query":{"Desc":{"V0":{"Tags":{"V0":8192}}},"Length":1}}]}
60300 dur=-1 stk=0 prop={"StatusDmgAddPer":400} {"DamageType":1,"TargetSkillEntityClassIds":[10100],"AddPercentPropType":231,"ApplyTargetCharacterTypeIfSubstitute":true}
```

### HpLimit
```
10153 dur=-1 stk=0 prop={"MaxHpScale":100000000} {"LowerLimit":1,"MaxCount":-1,"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
24080 dur=0 stk=0 prop={} {"LowerLimit":1,"MaxCount":-1,"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
24139 dur=-1 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"SkillList":[{"SkillId":50170,"Source":2,"Target":5,"TargetPos":1},{"SkillId":50175,"Source":2,"Target":2,"TargetPos":1}],"AutoRemove":true,"ExcuteOrder":-9,"ListenerSetting":["FightStatusHpLimitListenerForAllEntitySetting",{"k0":1,"ListenAllEntityType":2,"TriggerCharacterTypes":[1]}],"PassTriggerTarget":true}
24301 dur=0 stk=0 prop=None {"LowerLimit":1,"MaxCount":-1,"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
24477 dur=-1 stk=5 prop=None {"LowerLimit":1,"MaxCount":-1,"StatusList":[{"StatusId":24490,"ApplyTarget":2}],"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
24519 dur=99 stk=0 prop=None {"LowerLimit":1,"MaxCount":-1,"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
24555 dur=-1 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
24649 dur=0 stk=0 prop=None {"LowerLimit":1,"MaxCount":-1,"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
24767 dur=-1 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"SkillList":[{"SkillId":68255,"Source":2,"Target":2,"TargetPos":1}],"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
25013 dur=-1 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"SkillList":[{"SkillId":10990,"Source":2,"Target":2,"TargetPos":1}],"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
25064 dur=-1 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"SkillList":[{"SkillId":11770,"Source":2,"Target":2,"TargetPos":1}],"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
25065 dur=-1 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"StatusList":[{"StatusId":24300,"ApplyTarget":2},{"StatusId":24301,"ApplyTarget":2}],"InvokeCfgs":[["FightStatusChangeSkillCDInvokeCfg",{"k0":1,"Target":2,"ChangeCD":-2}]],"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
25125 dur=3 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"StatusList":[{"StatusId":24413,"ApplyTarget":2}],"AutoRemove":true,"ExcuteOrder":-10,"AutoRemoveImmediately":true,"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
25164 dur=-1 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"SkillList":[{"SkillId":58970,"Source":2,"Target":2,"TargetPos":1}],"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
25190 dur=-1 stk=0 prop={} {"LowerLimit":1,"MaxCount":99}
25191 dur=-1 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"SkillList":[{"SkillId":58180,"Source":2,"Target":2,"TargetPos":1}],"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
25193 dur=-1 stk=0 prop=None {"LowerLimit":48800000,"MaxCount":-1,"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
25246 dur=-1 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"StatusList":[{"StatusId":24649,"ApplyTarget":2}],"InvokeCfgs":[["FightStatusChangeSkillCDInvokeCfg",{"k0":1,"Target":2,"ChangeCD":-4}]],"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
25247 dur=-1 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"StatusList":[{"StatusId":24208,"ApplyTarget":2},{"StatusId":24519,"ApplyTarget":2}],"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
25330 dur=-1 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"StatusList":[{"StatusId":24734,"ApplyTarget":2}],"SkillList":[{"SkillId":68400,"Source":2,"Target":2,"TargetPos":1}],"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
60050 dur=-1 stk=0 prop=None {"LowerLimit":1,"MaxCount":1,"SkillList":[{"SkillId":60051,"Source":2,"Target":2,"TargetPos":1}],"ExcuteOrder":-5,"ListenerSetting":["FightStatusHpLimitListenerForTargetSetting",{}]}
```

### DamageReduceBeforeFinal
```
24203 dur=1 stk=0 prop={"FinalDamageReducePercent":10000} {"ReduceDamagePropType":240,"CustomDamageSkill":{"SkillId":13280,"Source":1,"Target":3,"TargetPos":1},"CustomStatus":{"StatusId":24624,"ApplyTarget":2},"IsCheckSkillTrigger":true}
24207 dur=-1 stk=0 prop={"FinalDamageReducePercent":5000} {"ReduceDamagePropType":240,"CustomDamageSkill":{"SkillId":61660,"Source":1,"Target":3,"TargetPos":1},"CustomDamagePropType":233,"CustomStatus":{"StatusId":24623,"ApplyTarget":2}}
24304 dur=1 stk=0 prop={"FinalDamageReducePercent":5000,"DamageByDamage":3000,"FixedDamageByDamage":1200} {"ReduceDamagePropType":240,"CustomDamageSkill":{"SkillId":11780,"Source":1,"Target":3,"TargetPos":1},"CustomDamagePropType":233,"UnitPropPercentCfg":{"Source":3,"PropType":2,"Target":2,"UnitPercent":100,"ResultPercent":-100},"IsCheckSkillTrigger":true}
```

### SkillStart
```
24016 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":101}],["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24022,"ApplyTarget":2}]}
24017 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":102}],["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24023,"ApplyTarget":2}]}
24018 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":100}],["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24024,"ApplyTarget":2}]}
24019 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":103}],["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24025,"ApplyTarget":2}]}
24074 dur=-1 stk=0 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":101}],["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24054,"ApplyTarget":2}]}
24075 dur=-1 stk=0 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":102}],["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24055,"ApplyTarget":2}]}
24076 dur=-1 stk=0 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":100}],["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24056,"ApplyTarget":2}]}
24077 dur=-1 stk=0 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":103}],["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24057,"ApplyTarget":2}]}
24440 dur=-1 stk=0 prop={"StatusAdd1":20000} {"SkillStartSource":2,"Settings":[["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[6,2]}]],"MaxCount":-1,"Skills":[{"SkillId":12520,"BasePercent":0.5,"Source":3,"Target":2,"TargetPos":1}]}
24476 dur=-1 stk=0 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[6,2]}]],"MaxCount":-1,"Skills":[{"SkillId":12580,"Source":3,"Target":2,"TargetPos":1}]}
24627 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"MaxCount":-1,"Status":[{"StatusId":24628,"ApplyTarget":2},{"StatusId":24630,"ApplyTarget":2}]}
24628 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":102}]],"MaxCount":-1,"Status":[{"StatusId":24629,"ApplyTarget":2}]}
24630 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":101}]],"MaxCount":-1,"Status":[{"StatusId":24631,"ApplyTarget":2}]}
25068 dur=-1 stk=-1 prop={"SkillCostByMaxHp":200} {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillTypeSetting",{"k0":2,"TargetType":2,"SkillType":4}]],"MaxCount":-1,"Cfgs":[["FightStatusCostHpInvokeCfg",{"IsReturnCostHpToHp":true}]]}
25103 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":102}],["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24386,"ApplyTarget":2}]}
25138 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":103}]],"MaxCount":-1,"Status":[{"StatusId":24433,"ApplyTarget":2}]}
25145 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24438,"ApplyTarget":2}]}
25249 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":103}],["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24086,"ApplyTarget":2}]}
25267 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionSkillElementSetting",{"k0":8,"TargetType":2,"ElementType":103}],["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24058,"ApplyTarget":2},{"StatusId":24084,"ApplyTarget":2}]}
25332 dur=-1 stk=-1 prop=None {"SkillStartSource":2,"Settings":[["StatusSkillConditionActionTypeSetting",{"k0":7,"TargetType":2,"ActionTypes":[2,6]}]],"MaxCount":-1,"Status":[{"StatusId":24737,"ApplyTarget":2}]}
```

### DamageReducePer
```
24033 dur=-1 stk=1 prop={"StatusDmgReducePer":1429,"FixedStatusDmgReduce":668} {"Rate":1.0,"Damage":true,"SkillTargetType":1,"ConditionCount":1,"MaxCount":-1,"IsMutexByBetter":true,"StatusType":{"IsCondition":true,"Target":1,"CountType":1,"MaxStatusCount":10,"Unit":0.2,"IsAdditionCount":true,"IsOpenZeroCheckWhenCalcStatus":true,"IsCalculateStack":true,"AnyActionTypes":[64]},"ScalePropByStatusTypeCount":true,"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
24201 dur=3 stk=1 prop={"StatusDmgReducePer":2000,"FixedStatusDmgReduce":2500} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.2}}
25048 dur=-1 stk=0 prop={"StatusDmgReducePer":2100,"FixedStatusDmgReduce":3600} {"Rate":1.0,"Damage":true,"SkillTargetType":1,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"Target":1,"AnyStatusTypes":[2,3],"CountType":1,"MaxStatusCount":1,"Unit":1.0},"ScalePropByStatusTypeCount":true,"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
25273 dur=-1 stk=0 prop={"StatusDmgReducePer":714,"FixedStatusDmgReduce":417} {"Rate":1.0,"Damage":true,"SkillTargetType":1,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"Target":2,"AnyStatusTypes":[2,3],"CountType":1,"MaxStatusCount":5,"Unit":1.0},"ScalePropByStatusTypeCount":true,"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26004 dur=-1 stk=0 prop={"FinalCharacterDamageScale":-8000,"FinalSummonDamageScale":-4000,"AbnormalDebuffRateScale":-6666} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26005 dur=-1 stk=99 prop={"FinalCharacterDamageScale":1000,"FinalSummonDamageScale":1000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26006 dur=-1 stk=99 prop={"AttackScale":1500,"DefenceScale":1500,"MaxHpScale":1500,"SpeedScale":1500} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26008 dur=-1 stk=99 prop={"BlockPercent":3000,"CritRatePercent":3000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26009 dur=-1 stk=0 prop={"AttackScale":2500} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26012 dur=-1 stk=99 prop={"SpeedScale":1000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26013 dur=-1 stk=99 prop={"AttackScale":2000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26014 dur=-1 stk=99 prop={"DefenceScale":2000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26015 dur=-1 stk=99 prop={"FinalCharacterDamageScale":2000,"FinalSummonDamageScale":2000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26016 dur=-1 stk=99 prop={"AttackScale":1000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26017 dur=-1 stk=99 prop={"StatusDmgAddPer":2000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26021 dur=-1 stk=99 prop={"MaxHpScale":1000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26022 dur=-1 stk=99 prop={"DefenceScale":1000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26025 dur=-1 stk=4 prop={"FinalCureScale":-2000,"FinalShieldScale":-2000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26032 dur=-1 stk=99 prop={"StatusDmgAddPer":2500} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26035 dur=-1 stk=99 prop={"DefenceScale":1000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26036 dur=-1 stk=99 prop={"FinalShieldScale":-2000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26037 dur=-1 stk=99 prop={"FinalCureScale":-2500,"FinalShieldScale":-5500} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26038 dur=-1 stk=99 prop={"AttackScale":-1000,"DefenceScale":-1000,"MaxHpScale":-1000,"SpeedScale":-1000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26100 dur=-1 stk=99 prop={"AttackScale":1500,"DefenceScale":1500,"MaxHpScale":1500,"SpeedScale":1500,"CureAddPercent":5000,"StatusDmgAddPer":4000,"StatusDmgReducePer":2000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26101 dur=-1 stk=99 prop={"AttackScale":2000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26102 dur=-1 stk=99 prop={"DefenceScale":2000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26103 dur=-1 stk=99 prop={"MaxHpScale":2000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26104 dur=-1 stk=99 prop={"SpeedScale":2000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26105 dur=-1 stk=99 prop={"StatusDmgAddPer":2000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26106 dur=-1 stk=99 prop={"AttackScale":1000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26107 dur=-1 stk=99 prop={"DefenceScale":1000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26108 dur=-1 stk=99 prop={"MaxHpScale":1000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26109 dur=-1 stk=99 prop={"SpeedScale":1000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
26110 dur=-1 stk=99 prop={"StatusDmgAddPer":1000} {"Rate":1.0,"Damage":true,"SkillTargetType":4,"ConditionCount":1,"MaxCount":-1,"StatusType":{"IsCondition":true,"CountType":1,"MaxStatusCount":-1,"Unit":1.0},"SkillType":{"ActiveSkillScale":1.0,"NotActiveSkillScale":1.0}}
```

### AgentRate
```
24012 dur=2 stk=0 prop={"StatusAdd1":3000} [[],[57,120],[],2000]
24013 dur=1 stk=0 prop={"StatusAdd1":-5000} [[],[],[3],2000]
24014 dur=-1 stk=0 prop={"StatusAdd1":-10000} [[],[63],[],2000]
24015 dur=-1 stk=0 prop={"StatusAdd1":-10000} [[],[54],[],2000]
```

### ActionInvisible
```
24008 dur=-1 stk=0 prop=None no fields
24059 dur=2 stk=0 prop=None no fields
```

### DamageGetType
```
24007 dur=-1 stk=0 prop=None {"Rate":1.0,"DamageType":5,"Value":true,"MaxCount":-1}
24080 dur=0 stk=0 prop={} {"Rate":1.0,"DamageType":5,"Value":true,"MaxCount":-1}
24081 dur=2 stk=0 prop={} {"Rate":1.0,"DamageType":5,"Value":true,"MaxCount":-1}
24165 dur=-1 stk=0 prop=None {"Rate":1.0,"DamageType":5,"Value":true,"MaxCount":-1,"FilterSkillIds":[61660]}
24301 dur=0 stk=0 prop=None {"Rate":1.0,"DamageType":5,"Value":true,"MaxCount":-1}
24510 dur=1 stk=0 prop=None {"Rate":1.0,"DamageType":5,"Value":true,"MaxCount":1}
24519 dur=99 stk=0 prop=None {"Rate":1.0,"DamageType":5,"Value":true,"MaxCount":-1}
24649 dur=0 stk=0 prop=None {"Rate":1.0,"DamageType":5,"Value":true,"MaxCount":-1}
25050 dur=-1 stk=0 prop=None {"Rate":1.0,"ElementInfos":[{"ElementType":102,"EDamageType":5,"Value":true},{"ElementType":101,"EDamageType":1,"Value":true}],"MaxCount":-1}
25190 dur=-1 stk=0 prop={} {"Rate":1.0,"DamageType":5,"Value":true,"MaxCount":-1}
60090 dur=-1 stk=0 prop=None {"StatusReplacePropertyValues":[{"PropertyName":"Rate","SpecialParamProp":5001},{"PropertyName":"MaxCount","SpecialParamProp":5002}],"DamageType":3,"Value":true}
```

### DamageReduceAbsolute
```
24082 dur=2 stk=0 prop={"FinalDamageReducePercent":9000} {"Rate":1.0,"DmgGreaterMaxHpPer":-1.0,"Count":-1}
24083 dur=2 stk=0 prop={"FinalDamageReducePercent":9000} {"Rate":1.0,"DmgGreaterMaxHpPer":-1.0,"Count":-1}
24557 dur=-1 stk=-1 prop={"FinalDamageReducePercent":10000} {"Rate":1.0,"DmgGreaterMaxHpPer":-1.0,"Count":-1}
24691 dur=3 stk=0 prop={"FinalDamageReducePercent":9900} {"Rate":1.0,"DmgGreaterMaxHpPer":-1.0,"Count":-1}
24734 dur=2 stk=0 prop={"FinalDamageReducePercent":9000} {"Rate":1.0,"DmgGreaterMaxHpPer":-1.0,"Count":-1}
24828 dur=2 stk=0 prop={"FinalDamageReducePercent":9000} {"Rate":1.0,"DmgGreaterMaxHpPer":-1.0,"Count":-1}
24936 dur=1 stk=0 prop={"FinalDamageReducePercent":9000} {"Rate":1.0,"DmgGreaterMaxHpPer":-1.0,"Count":-1}
26090 dur=-1 stk=-1 prop={"FinalDamageReducePercent":1000,"FixedSpeed":3000} {"Rate":1.0,"DmgGreaterMaxHpPer":-1.0,"Count":-1,"IsCheckSkillTrigger":true}
60054 dur=0 stk=0 prop={"FinalDamageReducePercent":9000} {"Rate":1.0,"DmgGreaterMaxHpPer":-1.0,"Count":-1}
```

### GlobalRoundUpdate
```
24080 dur=0 stk=0 prop={} {"Conditions":[["StatusSkillConditionGlobalRoundSetting",{"k0":5,"GlobalRound":4,"DurationRound":true,"ContrastiveRelation":2}]],"MaxInvokeCount":1,"RemoveWhenNotEnoughTimes":true}
24081 dur=2 stk=0 prop={} {"Conditions":[["StatusSkillConditionGlobalRoundSetting",{"k0":5,"GlobalRound":4,"DurationRound":true,"ContrastiveRelation":2}]],"MaxInvokeCount":1,"RemoveWhenNotEnoughTimes":true}
24301 dur=0 stk=0 prop=None {"Conditions":[["StatusSkillConditionGlobalRoundSetting",{"k0":5,"GlobalRound":4,"DurationRound":true,"ContrastiveRelation":2}]],"MaxInvokeCount":1,"RemoveWhenNotEnoughTimes":true}
24389 dur=0 stk=0 prop=None {"MaxInvokeCount":1,"TryAtStart":true,"InvokeList":[["FightStatusChangeSkillCDInvokeCfg",{"k0":1,"Target":2,"ChangeCD":-1}]],"RemoveWhenNotEnoughTimes":true}
24884 dur=0 stk=0 prop=None {"MaxInvokeCount":1,"TryAtStart":true,"InvokeList":[["FightStatusChangeSkillCDInvokeCfg",{"k0":1,"Target":2,"ChangeCD":-1}]],"RemoveWhenNotEnoughTimes":true}
25190 dur=-1 stk=0 prop={} [[],[],1,false,[],[],[],true]
```

### HitSummon
```
25012 dur=-1 stk=0 prop={} {"Rate":1.0,"SummonStatusId":24070,"Create":true,"MaxCount":-1}
25015 dur=-1 stk=0 prop=None {"Rate":1.0,"SkillId":11020,"Remove":true,"MaxCount":-1,"FilterSubstitute":true}
25068 dur=-1 stk=-1 prop={"SkillCostByMaxHp":200} {"Rate":1.0,"SummonStatusId":24071,"Create":true,"MaxCount":-1,"FilterCondition":["SourceEntityGameplayTagFilter",{"Query":{"Desc":{"V0":{"Tags":{"V0":8388608}}},"Length":1}}]}
25112 dur=-1 stk=0 prop=None {"Rate":1.0,"SummonStatusId":24072,"Create":true,"MaxCount":-1,"FilterSubstitute":true,"FilterCondition":["SourceEntityGameplayTagFilter",{"Query":{"Desc":{"V0":{"Tags":{"V0":32768}}},"Length":1}}]}
25256 dur=-1 stk=0 prop=None {"Rate":1.0,"SummonStatusId":24042,"Create":true,"MaxCount":-1}
25257 dur=-1 stk=0 prop=None {"Rate":1.0,"SummonStatusId":24039,"Create":true,"MaxCount":-1,"FilterSubstitute":true}
25281 dur=-1 stk=0 prop=None {"Rate":1.0,"SummonStatusId":24206,"Create":true,"MaxCount":1,"FilterSubstitute":true,"FilterCondition":["SourceEntityGameplayTagFilter",{"Query":{"Desc":{"V0":{"Tags":{"V0":4295065600},"Type":2}},"Length":1}}]}
60250 dur=-1 stk=0 prop=None {"Rate":1.0,"SummonStatusId":60251,"Create":true,"MaxCount":-1,"FilterSubstitute":true}
60260 dur=-1 stk=0 prop=None {"Rate":1.0,"SummonStatusId":60261,"Create":true,"MaxCount":-1}
```

### RoleDie
```
25014 dur=-1 stk=0 prop=None {"CharacterTypes":[1],"TryHighestCombatRatingAtPlay":true,"SameFaction":true,"MaxCount":1,"SkillCfgs":[{"SkillId":11470,"Source":2,"Target":5,"TargetPos":1,"StackedCountToDamageFactor":true},{"SkillId":11490,"Source":2,"Target":5,"TargetPos":1,"StackedCountToDamageFactor":true}],"MeetCount":1}
25105 dur=-1 stk=0 prop=None {"CharacterTypes":[3],"TryAtRemove":true,"SameFaction":true,"MasterType":2,"UniqueRole":true,"MaxCount":-1,"SkillCfgs":[{"SkillId":12050,"Source":2,"Target":2,"TargetPos":1}],"MeetCount":1}
25151 dur=-1 stk=0 prop=None {"CharacterTypes":[3],"TryAtRemove":true,"SameFaction":true,"MasterType":2,"UniqueRole":true,"MaxCount":1,"SkillCfgs":[{"SkillId":12480,"Source":2,"Target":2,"TargetPos":1}],"MeetCount":3}
25280 dur=-1 stk=0 prop=None [[],[3],true,false,true,2,true,-1,[],[],1,false]
60480 dur=-1 stk=0 prop=None {"StatusReplacePropertyValues":[{"PropertyName":"MaxCount","SpecialParamProp":5002}],"CharacterTypes":[3],"TryAtRemove":true,"SameFaction":true,"MasterType":2,"UniqueRole":true,"StatusCfgs":[{"StatusId":60481,"ApplyTarget":2,"StatusReplacePropertyValues":[{"PropertyName":"BasePercent","SpecialParamProp":5001}]}],"MeetCount":1,"ResetTriggerCountEveryRound":true}
```

### SkillReplay
```
24053 dur=2 stk=0 prop={"StatusDmgAddPer":5000,"FixedStatusDmgAdd":3000} {"Rate":0.3,"MaxCountEachRound":2,"IsCheckSkillLimitedTimes":true,"FilterCondition":["EntityGameplayTagFilter",{"EntityKey":{"Id":1,"Name":"MainEntity"},"Query":{"Desc":{"V0":{"Tags":{"V0":536870912},"Type":2}},"Length":1}}]}
24589 dur=-1 stk=0 prop=None {"Rate":0.3,"MaxCountEachRound":-1,"IsCheckSkillLimitedTimes":true,"TriggerInGameStatusList":[2]}
24596 dur=-1 stk=0 prop=None {"Rate":0.6,"MaxCountEachRound":1,"IsCheckSkillLimitedTimes":true,"TriggerInGameStatusList":[2]}
25329 dur=-1 stk=0 prop=None {"Rate":0.4,"AddRateWhenNotHit":0.2,"MaxCountEachRound":1,"IsCheckSkillLimitedTimes":true}
26089 dur=-1 stk=0 prop=None {"Rate":0.3,"MaxCountEachRound":-1,"IsCheckSkillLimitedTimes":true,"TriggerInGameStatusList":[2]}
60150 dur=-1 stk=0 prop=None {"k0":[{"PropertyName":"Rate","SpecialParamProp":5001},{"PropertyName":"MaxCountEachRound","SpecialParamProp":5002}],"IsCheckSkillLimitedTimes":true,"TriggerInGameStatusList":[2],"FilterCondition":["EntityGameplayTagFilter",{"EntityKey":{"Id":1,"Name":"MainEntity"},"Query":{"Desc":{"V0":{"Tags":{"V0":536870912},"Type":2}},"Length":1}}]}
```

### DoDamageHandle
```
25031 dur=-1 stk=-1 prop=None {"DoDamageSourceCfg":{"_class":"FightStatusDoDamageStatusSourceCfg","HitSourceType":2},"Rate":1.0,"HitSkillElementTypes":[104],"IgnoreHitSkills":[11360],"IgnoreTeammate":true,"MaxTriggerCount":-1,"StatusCfgs":[{"StatusId":24222,"BasePercent":0.4,"AffectedByProp":true,"ApplyTarget":5}]}
25099 dur=-1 stk=-1 prop=None {"DoDamageSourceCfg":{"_class":"FightStatusDoDamageStatusSourceCfg","HitSourceType":2},"Rate":1.0,"HitSkillElementTypes":[100],"IgnoreTeammate":true,"MaxTriggerCount":-1,"StatusCfgs":[{"StatusId":24488,"BasePercent":0.35,"AffectedByProp":true,"ApplyTarget":5}]}
25250 dur=-1 stk=-1 prop=None {"DoDamageSourceCfg":{"_class":"FightStatusDoDamageStatusSourceCfg","HitSourceType":2},"Rate":1.0,"HitSkillElementTypes":[0],"IgnoreTeammate":true,"MaxTriggerCount":-1,"StatusCfgs":[{"StatusId":24267,"BasePercent":0.7,"AffectedByProp":true,"ApplyTarget":5}]}
25286 dur=-1 stk=0 prop=None {"DoDamageSourceCfg":{"_class":"FightStatusDoDamageSelfRelatedCfg","SelfType":2,"IsIncludeMaster":true,"CharacterTypes":[3,7]},"RoundCountCfg":{"_class":"FightStatusRoundCountByTargetCfg","RoundListener":2,"ResetRoundInterval":2,"RoundPhase":2},"Rate":1.0,"IgnoreTeammate":true,"MaxTriggerCount":16,"RequireDamageResult":true,"SkillCfgs":[{"SkillId":61610,"Source":2,"Target":5,"TargetPos":1}]}
```

### HpIncreaseUnit
```
25034 dur=-1 stk=-1 prop=None {"TargetType":2,"UnitHpPer":0.15,"MaxCount":-1,"StatusList":[{"StatusId":25131,"ApplyTarget":2}],"TryAtStart":true,"InvokeMaxCountOnHpChange":5}
25063 dur=-1 stk=0 prop=None {"TargetType":2,"UnitHpPer":0.15,"MaxCount":-1,"StatusList":[{"StatusId":25133,"ApplyTarget":2}],"TryAtStart":true,"InvokeMaxCountOnHpChange":5}
25094 dur=-1 stk=0 prop=None {"TargetType":2,"UnitHpPer":0.15,"MaxCount":-1,"StatusList":[{"StatusId":25132,"ApplyTarget":2}],"TryAtStart":true,"InvokeMaxCountOnHpChange":5}
25213 dur=-1 stk=0 prop=None {"TargetType":2,"UnitHpPer":0.05,"MaxCount":-1,"StatusList":[{"StatusId":25214,"ApplyTarget":2}],"TryAtStart":true,"InvokeMaxCountOnHpChange":-1}
25255 dur=-1 stk=0 prop=None {"TargetType":2,"UnitHpPer":0.1,"MaxCount":-1,"StatusList":[{"StatusId":24036,"ApplyTarget":2}],"TryAtStart":true,"InvokeMaxCountOnHpChange":5}
60680 dur=-1 stk=0 prop=None {"TargetType":2,"UnitHpPer":0.15,"MaxCount":-1,"StatusList":[{"StatusId":60682,"ApplyTarget":2}],"TryAtStart":true,"InvokeMaxCountOnHpChange":5}
60760 dur=-1 stk=0 prop=None {"TargetType":2,"UnitHpPer":0.15,"MaxCount":-1,"StatusList":[{"StatusId":60762,"ApplyTarget":2}],"TryAtStart":true,"InvokeMaxCountOnHpChange":5}
60980 dur=-1 stk=-1 prop=None {"TargetType":2,"UnitHpPer":0.15,"MaxCount":-1,"StatusList":[{"StatusId":60982,"ApplyTarget":2}],"TryAtStart":true,"InvokeMaxCountOnHpChange":5}
```

### Forbidden
```
24202 dur=-1 stk=0 prop=None {"ForbiddenSetting":{"_class":"SameStatusExsitForbiddenSelfSetting","ForbiddenType":8,"Forbidden":true}}
24203 dur=1 stk=0 prop={"FinalDamageReducePercent":10000} {"EvaluationPhase":1,"ForbiddenSetting":{"_class":"FirstApplyStatusForbiddenSetting","ForbiddenType":8,"StatusEntityClassId":24202}}
```

### RoundBeforeEnd
```
24166 dur=-1 stk=10 prop=None {"InvokeOrderByStack":true,"SkillCfg":[{"SkillId":13390,"Source":2,"UseAI":true},{"SkillId":13390,"Source":2,"UseAI":true},{"SkillId":13390,"Source":2,"UseAI":true},{"SkillId":13390,"Source":2,"UseAI":true},{"SkillId":13390,"Source":2,"UseAI":true},{"SkillId":13390,"Source":2,"UseAI":true},{"SkillId":13390,"Source":2,"UseAI":true},{"SkillId":13390,"Source":2,"UseAI":true},{"SkillId":13390,"Source":2,"UseAI":true},{"SkillId":13390,"Source":2,"UseAI":true}],"BlockOnInvokeFail":true,"InvokeInterval":0.1,"AutoReduceStack":true,"UseStackApplyAsSkillParent":true}
24385 dur=-1 stk=10 prop=None {"InvokeOrderByStack":true,"SkillCfg":[{"SkillId":12030,"Source":2,"UseAI":true},{"SkillId":12030,"Source":2,"UseAI":true},{"SkillId":12030,"Source":2,"UseAI":true},{"SkillId":12030,"Source":2,"UseAI":true},{"SkillId":12030,"Source":2,"UseAI":true},{"SkillId":12030,"Source":2,"UseAI":true},{"SkillId":12030,"Source":2,"UseAI":true},{"SkillId":12030,"Source":2,"UseAI":true},{"SkillId":12030,"Source":2,"UseAI":true},{"SkillId":12030,"Source":2,"UseAI":true}],"BlockOnInvokeFail":true,"InvokeInterval":0.1,"AutoReduceStack":true,"UseStackApplyAsSkillParent":true}
24720 dur=-1 stk=10 prop=None {"InvokeOrderByStack":true,"SkillCfg":[{"SkillId":14000,"Source":2,"UseAI":true},{"SkillId":14000,"Source":2,"UseAI":true},{"SkillId":14000,"Source":2,"UseAI":true},{"SkillId":14000,"Source":2,"UseAI":true},{"SkillId":14000,"Source":2,"UseAI":true},{"SkillId":14000,"Source":2,"UseAI":true},{"SkillId":14000,"Source":2,"UseAI":true},{"SkillId":14000,"Source":2,"UseAI":true},{"SkillId":14000,"Source":2,"UseAI":true},{"SkillId":14000,"Source":2,"UseAI":true}],"BlockOnInvokeFail":true,"InvokeInterval":0.1,"AutoReduceStack":true,"UseStackApplyAsSkillParent":true}
24843 dur=-1 stk=8 prop=None {"SkillCfg":[{"SkillId":14260,"Source":2,"UseAI":true}],"BlockOnInvokeFail":true,"InvokeInterval":0.1,"AutoReduceStack":true,"UseStackApplyAsSkillParent":true}
```

### ShareStack
```
24022 dur=-1 stk=2 prop={"ElementMaster":3008} [25300]
24023 dur=-1 stk=2 prop={"CritPowerPercent":2143,"CritPower":668} [25300]
24024 dur=-1 stk=2 prop={"EffectRate":5013} [25300]
24025 dur=-1 stk=2 prop={"BlockAvoidPercent":1000,"BlockAvoidPercentValue":1000} [25300]
24166 dur=-1 stk=10 prop=None [24029]
24385 dur=-1 stk=10 prop=None [24029]
24720 dur=-1 stk=10 prop=None [24029]
```

### HitCustomCure
```
24046 dur=2 stk=0 prop={"SuckHpByDamage":1000} {"HitSourceType":2,"Rate":1.0,"Damage":true,"ConditionCount":1,"MaxInvokeCount":-1,"RoundResetCount":-1,"SkillId":13020}
24132 dur=-1 stk=20 prop={"SuckHpByDamage":50} {"HitSourceType":2,"Rate":1.0,"Damage":true,"ConditionCount":1,"MaxInvokeCount":-1,"RoundResetCount":-1,"SkillId":10110,"ResetAtRoundStart":true}
25023 dur=-1 stk=0 prop={"SuckHpByDamage":305,"FixedSuckHp":510} {"HitSourceType":2,"Rate":1.0,"Damage":true,"ConditionCount":1,"MaxInvokeCount":-1,"RoundResetCount":-1,"SkillId":10520}
26001 dur=-1 stk=0 prop=None {"HitSourceType":2,"Rate":1.0,"Damage":true,"ConditionCount":1,"MaxInvokeCount":-1,"RoundResetCount":-1,"SkillId":10110,"ResetAtRoundStart":true}
26007 dur=-1 stk=0 prop={"SuckHpByDamage":800} {"HitSourceType":2,"Rate":1.0,"Damage":true,"ConditionCount":1,"MaxInvokeCount":-1,"RoundResetCount":-1,"SkillId":10110,"ResetAtRoundStart":true}
60711 dur=2 stk=0 prop={"SuckHpByDamage":400} {"HitSourceType":2,"Rate":1.0,"Damage":true,"ConditionCount":1,"MaxInvokeCount":-1,"RoundResetCount":-1,"SkillId":60712}
```

### PropBySkill
```
24052 dur=-1 stk=0 prop={"StatusDmgVulnerablePer":6000} [[],[],false,false,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,-1,[2,6],[]]
24147 dur=0 stk=0 prop={"StatusDmgVulnerablePer":2140,"FixedstatusDmgVulnerable":2140} [[],[],false,false,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,-1,[2,6],[]]
24436 dur=-1 stk=0 prop={"StatusDmgVulnerablePer":2000,"FixedstatusDmgVulnerable":2000} [[],[],false,false,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,-1,[2,6],[12000]]
```

### StackChange
```
24036 dur=0 stk=0 prop=None [[],[[24035,-1]],5]
24069 dur=0 stk=0 prop=None [[],[[24065,-1]],-1]
24169 dur=0 stk=0 prop=None [[],[[24168,-1]],-1]
24490 dur=1 stk=5 prop=None [[],[[24477,-1]],-1]
24632 dur=0 stk=0 prop=None [[],[[24633,-1]],-1]
25131 dur=0 stk=0 prop=None [[],[[24242,-1]],5]
25132 dur=0 stk=0 prop=None [[],[[24379,-1]],5]
25133 dur=0 stk=0 prop=None [[],[[24299,-1]],5]
25214 dur=0 stk=0 prop=None [[],[[24851,-1]],-1]
60682 dur=0 stk=0 prop=None [[],[[60681,-1]],5]
60762 dur=0 stk=0 prop=None [[],[[60761,-1]],5]
60782 dur=0 stk=0 prop=None [[],[[60781,-1]],5]
60982 dur=0 stk=0 prop=None [[],[[60981,-1]],5]
60992 dur=0 stk=0 prop=None [[],[[60991,-1]],5]
```

### AccDmgAndCastCustomDamage
```
24062 dur=1 stk=0 prop={"StatusDmgAddPer":5000,"FixedStatusDmgAdd":3505} {"StatusTriggerSkillCfg":{"SkillId":13148,"Source":3,"Target":2,"TargetPos":1},"AccumulationDamagePer":3000,"DamageType":1,"HitDamageTypes":[1,2,3,4,5,6,7],"TriggerDamageAddToDamageSource":true}
```

### RoundCheckSkill
```
25114 dur=-1 stk=0 prop=None {"ListenTargetType":2,"TriggerSkillCfgs":[{"SkillId":12160,"Source":2,"Target":2,"TargetPos":1}]}
25139 dur=-1 stk=0 prop=None {"ListenTargetType":2,"TriggerSkillCfgs":[{"SkillId":12500,"Source":2,"Target":2,"TargetPos":1},{"SkillId":12640,"Source":2,"Target":2,"TargetPos":1}]}
```

### RoleSummonCount
```
25104 dur=-1 stk=0 prop=None {"StatusCfg":{"StatusId":24133,"ApplyTarget":2}}
60560 dur=-1 stk=0 prop=None {"StatusCfg":{"StatusId":60561,"ApplyTarget":2},"UpdateStatusStack":true,"LimitCount":3}
```

### AirCombo
```
25266 dur=-1 stk=0 prop={"StatusDmgAddPer":4500,"FixedStatusDmgAdd":4173} {"TargetDistance":-1,"DistanceOrigin":2,"SourceType":1,"Skills":[{"SkillId":13180,"Source":2,"Target":5,"TargetPos":1}],"MaxCount":-1,"TriggerByCreator":true,"FilterSkillTypes":[0],"NotTriggerContinuously":true}
```

### ApplyToTargets
```
25208 dur=-1 stk=-1 prop=None {"TargetType":2,"MeFaction":2,"CharacterTypes":[1,4],"StatusList":[{"StatusId":24676,"ApplyTarget":5}],"TryAtStart":true,"ApplyToNewBattles":true,"RemoveAppliedOnCreatorDie":true}
25211 dur=-1 stk=-1 prop=None {"TargetType":2,"MeFaction":2,"CharacterTypes":[1,4],"StatusList":[{"StatusId":24850,"ApplyTarget":5}],"TryAtStart":true,"ApplyToNewBattles":true,"RemoveAppliedOnCreatorDie":true}
25333 dur=-1 stk=0 prop=None {"TargetType":2,"MeFaction":2,"CharacterTypes":[1,4],"StatusList":[{"StatusId":24738,"ApplyTarget":5}],"TryAtStart":true,"ApplyToNewBattles":true,"RemoveAppliedOnCreatorDie":true}
```

### BackToLife
```
24233 dur=1 stk=0 prop=None no fields
```

### SelectByAnyway
```
25154 dur=-1 stk=0 prop=None {"Priority":100,"StatusTriggerStatusCfgs":[{"StatusId":24026,"ApplyTarget":2}]}
25265 dur=-1 stk=-1 prop=None {"Priority":100,"StatusTriggerStatusCfgs":[{"StatusId":24514,"ApplyTarget":2}]}
```

### SelectByHasEquipSkill
```
25154 dur=-1 stk=0 prop=None {"StatusTriggerStatusCfgs":[{"StatusId":24027,"ApplyTarget":2}],"PassiveSkills":[25284]}
25265 dur=-1 stk=-1 prop=None {"StatusTriggerStatusCfgs":[{"StatusId":24515,"ApplyTarget":2}],"PassiveSkills":[25300]}
```

### Selector
```
25154 dur=-1 stk=0 prop=None no fields
25265 dur=-1 stk=-1 prop=None no fields
```

### SkillModifyCD
```
24167 dur=1 stk=20 prop=None {"ModifyCD":-1,"IsRandom":true,"Count":1,"NotifyCDModifyAction":true,"CDOffset":1,"StatusTriggerSkillCfgs":[{"SkillId":10170,"Source":2,"Target":2,"TargetPos":1}]}
25183 dur=1 stk=20 prop=None [[],-1,true,1,false,0,[]]
60481 dur=1 stk=20 prop=None [[],-1,true,1,true,0,[]]
60801 dur=1 stk=0 prop=None {"ModifyCD":-1,"IsRandom":true,"Count":1,"NotifyCDModifyAction":true,"CDOffset":1,"StatusTriggerSkillCfgs":[{"SkillId":10170,"Source":2,"Target":2,"TargetPos":1}]}
```

### ConsumeStackSkillDmgScale
```
24768 dur=-1 stk=99 prop={"StatusDmgAddPer":10} [[],1000,[null,24768,[68270],1,-1,false],true]
```

### OnEnd
```
24487 dur=-1 stk=-1 prop=None {"StatusClassIds":[24215,24226,24416],"MaxCount":1,"StatusTriggerSkillCfgs":[{"SkillId":11410,"Source":3,"Target":2,"TargetPos":1}],"DestoryOnTriggerMaxCount":true}
```

### PropByStatus
```
25109 dur=-1 stk=0 prop={"StatusShieldAddPercent":3500} [[],[],false,false,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null,-1,4,true,[226]]
```

### RoleDieToOtherByShieldProcessor
```
25280 dur=-1 stk=0 prop=None {"TargetType":7,"ApplyCount":1,"StatusCfgs":[{"StatusId":24205,"ApplyTarget":5}],"DieEntityFilterCondition":["SourceEntityGameplayTagFilter",{"Query":{"Desc":{"V0":{"Tags":{"V0":32768}}},"Length":1}}],"ApplyEntityFilterCondition":["SourceEntityGameplayTagFilter",{"Query":{"Desc":{"V0":{"Tags":{"V0":98304},"Type":2}},"Length":1}}]}
```

### SkillPermanentReduceCd
```
24852 dur=-1 stk=1 prop=None [[],1]
60160 dur=-1 stk=0 prop=None [[],1]
```

### TriggerSkillRate
```
24440 dur=-1 stk=0 prop={"StatusAdd1":20000} [[],[],[],[24441,24012],2000]
```

### OnStart
```
60580 dur=-1 stk=0 prop=None {"StatusReplacePropertyValues":[{"PropertyName":"EachRoundMaxCount","SpecialParamProp":5002}],"StatusTypes":[2,3],"StatusCreatorType":2,"MaxCount":-1,"StatusTriggerSkillCfgs":[{"SkillId":60581,"Source":2,"Target":5,"TargetPos":1,"StatusReplacePropertyValues":[{"PropertyName":"BasePercent","SpecialParamProp":5001}]}]}
```

### FollowTargetDie
```
24001 dur=-1 stk=0 prop=None [[],4,24000]
```

### DamageCustom
```
24218 dur=3 stk=5 prop={"DamageByDamage":920} {"Rate":1.0,"Damage":true,"Count":-1,"MeetTypeCount":-1,"SkillId":10120,"SkillSource":3,"SkillTarget":2,"CheckTriggerBySkill":true}
24625 dur=-1 stk=0 prop=None {"Rate":1.0,"Damage":true,"Count":-1,"MeetTypeCount":-1,"CustomDamageCfgs":[{"_class":"FightStatusDamageCustomCollectionElementDamageCfg","ElementTypes":[101,102],"AccumulateDamagePercent":1000,"AccumulateDamageProp":3,"SkillSwitchIndexs":[0,1],"ReleaseSkillOnSwitch":[{"SkillId":63050,"Source":2,"Target":2,"TargetPos":1},{"SkillId":63040,"Source":2,"Target":2,"TargetPos":1}],"NotTriggerSameStatus":true,"FilterCurrentElement":true}]}
```

### DamageProcessNoIndependentMultiplier
```
24198 dur=2 stk=0 prop={"StatusDmgVulnerablePer":1500} [[],2,0,1,[],0,228,false,false,true,false]
```

### BattleFormulaDamageCustomProps
```
24181 dur=-1 stk=0 prop={"StatusDmgReducePer":2100,"FixedStatusDmgReduce":4000} {"Rate":1.0,"DmgGreaterMaxHpPer":0.04,"Count":1,"AutoRemove":true,"DmgReducePer":232,"_key7":1}
```

### ConsumeStackCount
```
25278 dur=-1 stk=0 prop=None {"TargetStatusClassId":24031,"StackCount":2,"StatusTriggerStatusCfgs":[{"StatusId":24187,"ApplyTarget":2}]}
```

### ReduceStatusLife
```
24072 dur=-1 stk=0 prop={"AttackScale":4500,"FixedAttack":6000} {"ReduceRoundCount":2,"FilterCondition":["SourceEntityGameplayTagFilter",{"Query":{"Desc":{"V0":{"Tags":{"V0":33554432}}},"Length":1}}]}
```

### RoundTrackDamage
```
25294 dur=-1 stk=0 prop=None {"ListenTargetType":2,"TriggerStatusCfgs":[{"StatusId":24147,"ApplyTarget":5},{"StatusId":24159,"ApplyTarget":2}],"IncludeShieldDamage":true,"OnlyDamageType":true}
```

### UnflinchingOnDamage
```
25275 dur=-1 stk=0 prop=None {"Rate":0.5}
```

### UpSpeedIfPVEAndRankSuppression
```
26026 dur=-1 stk=0 prop=None no fields
```

## Appendix B: FightStatusLogic scripts

Format: `entity [users] dur: event: if condition do actions`. `$name` = blackboard variable. Class names are shortened (`FightHandleCfg`, `Filter`, `TriggerCfg` removed); argument lists are partial. Full tree: decode the entity with `layout.py` against the current entity file.

- 13943 [nothing traced] dur -1: **OnDoDamage**: if AND(CounterLess($Counter,2), PropTypeCompareByEcIdKey(4,2,$MainEntity,$DamageTarget), SkillClassIdByEcIdKey(13940,$DamageSkill), Rate(Rate=0.6), CounterEqual($InvokerThisSkill)) do CounterAdd($Counter); BBEcId2EcEntityAndStore($DamageSkill,$DamageSkillEntity); ReplaySkillBySlot($DamageSkillEntity,$MainEntity,ReplayType=2); CounterAdd($InvokerThisSkill) / **OnRoundStart**: do CounterReset($Counter); CounterReset($InvokerThisSkill) / **OnSkillEnd**: do CounterReset($InvokerThisSkill)
- 13985 [nothing traced] dur -1: **OnAISkillResolve**: if AND(EntityHasGameplayTagStatus($MainEntity), BBIntEqual($AISkillResolveDefaultEntityId,13986)) do SetAISkillResolveResult($AISkillResolveResultEntityId,OverrideEntityClassId=13980)
- 14273 [灼光聚焦] dur 0: **OnStatusSelfInit**: do NewLongInBB($DamageRate) / **OnDoDamageProcess**: if OR(SkillEntityIdClassId($DamageSkill,SkillClassId=14270), SkillEntityIdClassId($DamageSkill,SkillClassId=14274), SkillEntityIdClassId($DamageSkill,SkillClassId=14276)) do DamageScaleByScale($DamageProcessValue,$DamageRate,$DamageProcessValue,$DamageRateDelta,$ScaleCount)
- 14422 [盾卫列阵] dur 5: **OnStatusSelfInit**: do GetMasterEntityAndStore($MainEntity,$MasterEntity) / **OnRoundStart**: if NOT(Range($MasterEntity,$MainEntity)) do TriggerSkills(SkillId=14429,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 14426 [盾卫列阵] dur -1: **OnDamageProcess**: if BBLongLess($DamageProcessValue) do CollectionEntitiesByRoleRoot(AND(EntityClassId($MainEntity,ClassId=3951), CheckMasterEntity($SourceEntity,$MainEntity), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))),$MainEntity,$ShieldGuards); BlackboardReadEcIdArrayCountAndStorage($ShieldGuards,$GuardCount); BBCastIntToLongAndStore($GuardCount,$GuardCountLong); NewLongInBB($OneLong); BBClampLongAndStore($GuardCountLong,$OneLong,$MaxValue,$SafeCountLong); BBMultiConstLongAndStore($DamageProcessValue,5000,$Tmp); BBDivConstLongAndStore($Tmp,10000,$TransferTotal); BBDivLongAndStore($TransferTotal,$SafeCountLong,$PerGuard); BBMultiLongAndStore($PerGuard,$GuardCountLong,$ActualTransfer); BBSubLongAndStore($DamageProcessValue,$ActualTransfer,$DamageProcessValue); ForeachEntities(TriggerSkillWithCustomDamageByStatus(SkillId=14427,$SourceEntity,$MainEntity,$PerGuard),ReplicatedBlackboardsNotify($MainStatus,$MainEntity,DataType=7,$SourceEntity,DataType=7),$ShieldGuards,ForeachCount=-1) / **OnRoleDie**: if AND(EntityClassId($DieEntity,ClassId=3951), CheckMasterEntity($MainEntity,$DieEntity)) do CollectionEntitiesByRoleRoot(AND(EntityClassId($MainEntity,ClassId=3951), CheckMasterEntity($SourceEntity,$MainEntity), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))),$MainEntity,$ShieldGuards); BlackboardReadEcIdArrayCountAndStorage($ShieldGuards,$GuardCount); InvokeSubFlows(NOT(BBIntGreater($GuardCount)),RemoveSelfStatusCfg($MainStatus)) / **OnSummon**: if EntityClassId($SummonEntity,ClassId=3951) do TriggerStatuss(StatusId=144201,$MainEntity,$SummonEntity,$MainStatus); CollectionEntitiesByRoleRoot(AND(EntityClassId($MainEntity,ClassId=3951), CheckMasterEntity($SourceEntity,$MainEntity), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))),$MainEntity,$25367ShieldGuards); BlackboardReadEcIdArrayCountAndStorage($25367ShieldGuards,$25367GuardCount); ForeachEntities(GetStatusStackCount($MainEntity,$25367CurrentLayer,StatusId=144201),BBSubIntAndStore($25367GuardCount,$25367CurrentLayer,$25367Delta),ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=144201),CreateStatusClassId=144201,$25367Delta),$25367ShieldGuards,ForeachCount=-1) / **OnRoleDie**: do CollectionEntitiesByRoleRoot(AND(EntityClassId($MainEntity,ClassId=3951), CheckMasterEntity($SourceEntity,$MainEntity), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))),$MainEntity,$25367ShieldGuards); BlackboardReadEcIdArrayCountAndStorage($25367ShieldGuards,$25367GuardCount); ForeachEntities(GetStatusStackCount($MainEntity,$25367CurrentLayer,StatusId=144201),BBSubIntAndStore($25367GuardCount,$25367CurrentLayer,$25367Delta),ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=144201),CreateStatusClassId=144201,$25367Delta),$25367ShieldGuards,ForeachCount=-1)
- 14457 [守护圣徽] dur -1: **OnCustomDamageProps**: if AND(SkillEntityIsStatusParent($MainStatus,$HitDamageRootSkillEntity), BBBoolEqual($DamageIsSubstitute)) do MergePropsToCustomPropsCfg($MainEntity,$MainStatus,$DamageCustomProps,$ScaleCount) / **OnGlobalSkillEnd**: if SkillEntityIsStatusParent($MainStatus,$EndedSkill) do RemoveSelfStatusCfg($MainStatus)
- 24182 (in rules) [Counter Stance] dur 2: **OnAfterBeDamage**: if AND(DamageSkillCanTriggerStatus($MainStatus,$DamageSkill), NOT(SameFactionByEcIdKey($DamageSource,$MainEntity)), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3)), RandomJudge(Rate=0.3)) do BBEcId2EcEntityAndStore($DamageSource,$DamageSourceEntity); TriggerSkills(SkillId=13195,$DamageSourceEntity,$MainEntity,$DamageEntity,$DamageFactor); RemoveSelfStatusCfg($MainStatus)
- 24230 [浮光之护] dur 2: **OnGetDamageType**: if AND(EntityHasAnyStatusByEntityKey(24875,$MainEntity), NOT(OR(SkillOverrideParentActiveByEcId($DamageSkill), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill))), SkillHitsUseDamageFormulaByEcIdKey($DamageSkill), Rate(Rate=0.5)) do NewBoolInBB($DamageTypeIsDodge)
- 24378 (in rules) [Light Sword Array] dur -1: **OnAfterBeDamage**: if AND(DamageResultType($DamageEntity), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))) do BBEcId2EcEntityAndStore($DamageSource,$DamageSourceEntity); FireTriggerStatus($MainStatus); TriggerSkills(SkillId=12000,$DamageSourceEntity,$MainEntity,$DamageEntity,$DamageFactor); NewIntInBB($StackDelta); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24378),$StackDelta)
- 24542 (in rules) [Prism Aegis] dur 2: **OnAfterBeDamage**: if AND(DamageResultType($DamageEntity), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3)), NOT(SameFactionByEcIdKey($DamageSource,$MainEntity))) do BBEcId2EcEntityAndStore($DamageSource,$DamageSourceEntity); FireTriggerStatus($MainStatus); TriggerSkills(SkillId=12855,$DamageSourceEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 24660 [Blazecyst (Arrest), Blazecyst (BattleStele), Blazecyst (JointStrike), Blazecyst (VoidFissure)] dur 2: **OnDamageProcess**: if DamageSkillElementType(ElementType=102) do DamageProcess(AddPercentPropType=228)
- 24669 [Stoneward Prayer] dur -1: **OnDamageCheckFlinch**: if RateWithBlackboard($Rate) do NewBoolInBB($DamageHasNotFlinch); StatusInvokeModification($MainStatus); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24669),$AbsorbedCount) / **OnStatusSelfInit**: do NewIntInBB($AbsorbedCount,-1) / **OnStatusStackChange**: if EntityKeyEqualsEntity($ChangedStatusEntity,$MainStatus) do BBCastIntToDoubleAndStore($ChangedStatusStackCount,$StackCountDouble); BBMultiConstDoubleAndStore($StackCountDouble,0.1,$Rate)
- 24679 (in rules) [Starlight Descent] dur 8: **OnRoundStart**: if CounterLess($Counter,8) do BBPickFloatByIndex($Counter,Values=2.0,Values=2.0,Values=2.0,Values=2.0,$DamageFactor); TriggerSkills(SkillId=13625,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); CounterAdd($Counter) / **OnRoundStart**: if CounterGreaterEqual($Counter,8) do RemoveSelfStatusCfg($MainStatus)
- 24680 (in rules) [Shadow Undertow] dur 8: **OnRoundStart**: if CounterLess($Counter,8) do BBPickFloatByIndex($Counter,Values=2.0,Values=2.0,Values=2.0,Values=2.0,$DamageFactor); TriggerSkills(SkillId=13635,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); CounterAdd($Counter) / **OnRoundStart**: if CounterGreaterEqual($Counter,8) do RemoveSelfStatusCfg($MainStatus)
- 24681 (in rules) [Doom Spiral, 刻痕追猎] dur -1: **OnDamageProcess**: if SkillClassIdByEcIdKey(13650,$DamageSkill) do DamageProcess(AddPercentPropType=228)
- 24693 [Fluidshift] dur 3: **OnBeDamage**: if AND(SkillClassIdByEcIdKey(13780,$DamageSkill), IsDamageSkillParentIsSourceStatus) do PBBInvokeDamageReportDistributor($Distributor) / **OnRoundStart**: do BBDivConstLongAndStore($TotalDamage,3,$TempTotalDamage); BBClampLongAndStore($TempTotalDamage,$MinTotalDamageValue,$LongMaxValue,$TempTotalDamage); TriggerSkillWithCustomDamageByStatus(SkillId=13780,$MainEntity,$MainEntity,$TempTotalDamage) / **OnStatusSelfInit**: do NewLongInBB($MinTotalDamageValue)
- 24698 (in rules) [Frostcast] dur -1: **OnSkillWillStart**: if AND(SkillTypeByEntityKey($StartSkill), SkillActiveByEntityKey($StartSkill), CounterNotEqual($Consumed)) do SetSkillElementOverrideCfg($StartSkill,ElementType=101); NewIntInBB($Consumed); BBToBBEcEntityAndStore($StartSkill,$StartSkill) / **OnCustomHitProps**: if AND(CounterEqual($Consumed), SkillElementTypeByEcIdKey(101,$DamageSkill)) do MergePropsToCustomPropsCfg($MainEntity,$MainStatus,$HitCustomProps,$ScaleCount) / **OnSkillEnd**: if AND(CounterEqual($Consumed), SkillTypeByEntityKey($EndedSkill), SkillActiveByEntityKey($EndedSkill), EntityKeyEqualsEntity($EndedSkill,$StartSkill)) do RemoveSelfStatusCfg($MainStatus)
- 24701 [Ironscarab (Arrest), Ironscarab (BattleStele), Ironscarab (JointStrike), Ironscarab (VoidFissure)] dur -1: **OnRoundStart**: do CollectionEntitiesByFaction2Battle(NOT(SameFaction($SourceEntity,$MainEntity)),$MainEntity,$Entities); SortEntitiesByDistance($Entities,$SortedEntities,$MainEntity); ForeachEntities(TriggerStatuss(StatusId=24702,$SourceEntity,$MainEntity,$MainStatus),$SortedEntities)
- 24722 (in rules) [Abyssal Shadowmark] dur -1: **OnStatusStackChange**: if AND(BBIntGreaterEqual($ChangedStatusStackCount,2), StatusTransfer($ChangedStatusEntity,$AppliedStatusIsTransfer)) do NewIntInBB($TransferStackDelta,-2); TriggerSkills(SkillId=14020,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); ChangeStatusStack($MainEntity,AND(IteratingAgentStatusClassId(StatusClassId=24722), EntityKeyEqualsEntity($IteratingAgentStatusEntity,$MainStatus)),$TransferStackDelta)
- 24723 (in rules) [Soulrend Detonation] dur -1: **OnDamageProcess**: if AND(SkillClassIdByEcIdKey(14030,$DamageSkill), IsDamageSkillParentIsSourceStatus) do DamageScaleByScale($DamageProcessValue,$BurstDmgPer,$DamageProcessValue,$DeltaDamage,$ScaleCount); BBMultiLongAndStore($ConsumeStack,$DamageProcessValue,$DamageProcessValue); BBMultiConstIntAndStore($ConsumeStack,-1,$ConsumeStack); ChangeStatusStack($MainEntity,AND(IteratingAgentStatusClassId(StatusClassId=24723), EntityKeyEqualsEntity($IteratingAgentStatusEntity,$MainStatus)),$ConsumeStack); NewLongInBB($AddDmgPer); NewLongInBB($BurstDmgPer); NewIntInBB($ConsumeStack) / **OnStatusSelfInit**: do NewLongInBB($AddDmgPer); NewLongInBB($BurstDmgPer); NewIntInBB($ConsumeStack) / **OnStatusSelfInit**: if Rate(Rate=0.15) do NewIntInBB($ConsumeStack); NewLongInBB($BurstDmgPer); TriggerSkills(SkillId=14030,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor) / **OnStatusStackChange**: if AND(EntityKeyEqualsEntity($ChangedStatusEntity,$MainStatus), ChangedStatusClassId(StatusClassId=24723), BBIntGreaterEqual($ChangedStatusStackCount,6), BBIntLessEqual($ChangedStatusStackCount,10)) do NewLongInBB($AddDmgPer,10000) / **OnStatusStackChange**: if AND(EntityKeyEqualsEntity($ChangedStatusEntity,$MainStatus), ChangedStatusClassId(StatusClassId=24723), BBIntGreaterEqual($ChangedStatusStackCount,11), BBIntLessEqual($ChangedStatusStackCount,15)) do NewLongInBB($AddDmgPer,20000) / **OnStatusStackChange**: if AND(EntityKeyEqualsEntity($ChangedStatusEntity,$MainStatus), ChangedStatusClassId(StatusClassId=24723), BBIntGreaterEqual($ChangedStatusStackCount,16), BBIntLessEqual($ChangedStatusStackCount,20)) do NewLongInBB($AddDmgPer,40000) / **OnStatusStackChange**: if AND(EntityKeyEqualsEntity($ChangedStatusEntity,$MainStatus), ChangedStatusClassId(StatusClassId=24723), BBIntGreaterEqual($ChangedStatusStackCount,2), OR(BBIntGreaterEqual($ChangedStatusStackCount,20), Rate(Rate=0.15))) do BBToBBIntAndStore($ChangedStatusStackCount,$ConsumeStack); BBToBBLongAndStore($AddDmgPer,$BurstDmgPer); TriggerSkills(SkillId=14030,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 24724 (in rules) [Shadowward] dur -1: **OnStatusSelfInit**: do AddStatusPropCfg($MainEntity,$MainStatus) / **OnStatusEnd**: if EntityGameplayTag($ChangedStatusEntity) do RemoveStatusPropCfg($MainEntity,$MainStatus); RemoveSelfStatusCfg($MainStatus) / **OnRoundStart**: if EntityHasGameplayTagStatus($MainEntity) do DisperseStatusCfg($MainEntity,TargetTypes=2)
- 24727 (in rules) [Nethercrown] dur 3: **OnCustomHitProps**: if AND(SkillElementTypeByEcIdKey(104,$DamageSkill), SkillActiveByEcIdKey($DamageSkill)) do MergePropsToCustomPropsCfg($MainEntity,$MainStatus,$HitCustomProps,$ScaleCount)
- 24745 [Scorino (Arrest), Scorino (BattleStele), Scorino (MapExploreBoss), Scorino (ActivityFestivalBoss), Scorino (Jo] dur -1: **OnAgentStatusStackChange**: if AND(ChangedStatusClassId(StatusClassId=24748), BBIntLessEqual($ChangedStatusStackCount,39)) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24747)); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24783)) / **OnAgentStatusStackChange**: if AND(ChangedStatusClassId(StatusClassId=24748), BBIntLessEqual($ChangedStatusStackCount,39), NOT(EntityHasAnyStatusByEntityKey(24746,$MainEntity))) do TriggerStatuss(StatusId=24746,$MainEntity,$MainEntity,$MainStatus) / **OnAgentStatusStackChange**: if AND(ChangedStatusClassId(StatusClassId=24748), BBIntGreaterEqual($ChangedStatusStackCount,40), BBIntLessEqual($ChangedStatusStackCount,79)) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24746)); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24747)); TriggerStatuss(StatusId=24783,$MainEntity,$MainEntity,$MainStatus) / **OnAgentStatusStackChange**: if AND(ChangedStatusClassId(StatusClassId=24748), BBIntGreaterEqual($ChangedStatusStackCount,80), BBIntLessEqual($ChangedStatusStackCount,99)) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24746)); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24783)) / **OnAgentStatusStackChange**: if AND(ChangedStatusClassId(StatusClassId=24748), BBIntGreaterEqual($ChangedStatusStackCount,80), BBIntLessEqual($ChangedStatusStackCount,99), NOT(EntityHasAnyStatusByEntityKey(24747,$MainEntity))) do TriggerStatuss(StatusId=24747,$MainEntity,$MainEntity,$MainStatus) / **OnAgentStatusStackChange**: if AND(ChangedStatusClassId(StatusClassId=24748), BBIntGreaterEqual($ChangedStatusStackCount,100)) do TriggerSkills(SkillId=64240,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24746)); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24747)); BBSubConstIntAndStore($ChangedStatusStackCount,60,$Storage); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24748),$Storage) / **OnStatusSelfInit**: do NewIntInBB($Storage,60); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24748),CreateStatusClassId=24748,$Storage) / **OnDoDamage**: if AND(SkillActiveByEcIdKey($DamageSkill), NOT(SameFaction($DamageTarget,$MainEntity))) do NewIntInBB($Storage); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24748),CreateStatusClassId=24748,$Storage) / **OnBeDamage**: if SkillActiveByEcIdKey($DamageSkill) do CounterAdd($Counter) / **OnBeDamage**: if AND(SkillActiveByEcIdKey($DamageSkill), CounterGreaterEqual($Counter,5)) do NewIntInBB($Storage); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24748),$Storage); CounterReset($Counter) / **OnBeDamage**: if SkillElementTypeByEcIdKey(101,$DamageSkill) do NewIntInBB($Storage); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24748),$Storage)
- 24751 [Strata Tyrant (Arrest), Strata Tyrant (BattleStele), Strata Tyrant (MapExploreBoss), Strata Tyrant (ActivityFe] dur -1: **OnStatusStart**: if ChangedStatusClassId(StatusClassId=24752) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24753)) / **OnStatusEnd**: if ChangedStatusClassId(StatusClassId=24752) do TriggerStatuss(StatusId=24753,$MainStatus,$MainEntity,$MainStatus) / **OnBeDamage**: if SkillOverrideParentActiveByEcId($DamageSkill) do NewIntInBB($Storage); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24752),$Storage)
- 24757 [Aeralith (Arrest), Aeralith (DailyDungeon), Aeralith (ActivityRandomBoss), Aeralith (MapExploreBoss), Aeralith] dur -1: **OnRoundEnd**: do CounterAdd($RoundCounter) / **OnRoundEnd**: if AND(CounterEqual($RoundCounter,2), CounterEqual($WindToggle)) do TriggerSkills(SkillId=64360,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); TriggerStatuss(StatusId=24758,$MainEntity,$MainEntity,$MainStatus); CounterReset($WindToggle); CounterReset($RoundCounter) / **OnRoundEnd**: if AND(CounterEqual($RoundCounter,2), CounterEqual($WindToggle)) do TriggerSkills(SkillId=64370,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); TriggerStatuss(StatusId=24759,$MainEntity,$MainEntity,$MainStatus); CounterReset($WindToggle); CounterReset($RoundCounter)
- 24771 [Voltruptor (Arrest), Voltruptor (DailyDungeon), Voltruptor (ActivityRandomBoss), Voltruptor (MapExploreBoss), ] dur -1: **OnDoHit**: if AND(DamageSkillActive, NOT(DamageTargetStatusStackCount(StatusId=24773))) do TriggerStatuss(StatusId=24772,$MainEntity,$HitTargetEntity,$MainStatus)
- 24772 [Voltruptor (Arrest), Voltruptor (DailyDungeon), Voltruptor (ActivityRandomBoss), Voltruptor (MapExploreBoss), ] dur 1: **OnStatusStackChange**: if AND(ChangedStatusIsMainStatus, StatusStackCount(StatusId=24772,StackCount=10)) do TriggerStatuss(StatusId=24773,$MainEntity,$MainEntity,$MainStatus); RemoveStatusCfg($MainEntity,EntityClassId($IteratingAgentStatusEntity,ClassId=24772))
- 24773 [Voltruptor (Arrest), Voltruptor (DailyDungeon), Voltruptor (ActivityRandomBoss), Voltruptor (MapExploreBoss), ] dur 2: **OnBeDamage**: if DamageSkillActive do TriggerSkills(SkillId=64450,BasePercent=0.5,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 24774 [Strata Tyrant (Arrest), Strata Tyrant (BattleStele), Strata Tyrant (MapExploreBoss), Strata Tyrant (ActivityFe] dur -1: **OnDoDamage**: if SkillClassIdByEcIdKey(64280,$DamageSkill) do AbsorbStatusStack($DamageTarget,IteratingAgentStatusClassId(StatusClassId=24750),$AbsorbedCount); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24752),CreateStatusClassId=24752,$AbsorbedCount) / **OnStatusSelfInit**: do NewIntInBB($AbsorbedCount,100); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24752),CreateStatusClassId=24752,$AbsorbedCount)
- 24785 [Arcuryx (ActivityFestivalBoss), Arcuryx (SecretArea)] dur -1: **OnStatusSelfInit**: do NewIntInBB($RainbowCrystalRoundCount,3) / **OnRoundEnd**: if BBIntEqual($RainbowCrystalRoundCount) do TriggerRandomSkill(SkillId=64600,SkillId=64610,SkillId=64620,SkillId=64630,SkillId=64640,$MainEntity,$MainEntity); NewIntInBB($RainbowCrystalRoundCount,3) / **OnRoundEnd**: if BBIntGreater($RainbowCrystalRoundCount) do BBSubConstIntAndStore($RainbowCrystalRoundCount,$RainbowCrystalRoundCount)
- 24791 [Arcuryx (ActivityFestivalBoss), Arcuryx (SecretArea)] dur -1: **OnActionEnd**: do TriggerRandomSkill(SkillId=64650,SkillId=64660,SkillId=64670,SkillId=64680,SkillId=64690,$MainEntity,$MainEntity)
- 24792 [Waywarden (Arrest), Waywarden (BattleStele), Waywarden (JointStrike), Waywarden (VoidFissure)] dur -1: **OnStatusSelfInit**: do NewIntInBB($CurrentMode) / **OnStatusSelfInit**: if EntityHpPercent($MainEntity,0.6000000238418579) do TriggerStatuss(StatusId=24793,$MainEntity,$MainEntity,$MainStatus); NewIntInBB($CurrentMode,2) / **OnStatusSelfInit**: if EntityHpPercent($MainEntity,0.4000000059604645) do TriggerStatuss(StatusId=24794,$MainEntity,$MainEntity,$MainStatus); NewIntInBB($CurrentMode) / **OnBeDamage**: if AND(EntityHpPercent($MainEntity,0.6000000238418579), BBIntNotEqual($CurrentMode,2)) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24794)); TriggerStatuss(StatusId=24793,$MainEntity,$MainEntity,$MainStatus); NewIntInBB($CurrentMode,2) / **OnBeDamage**: if AND(EntityHpPercent($MainEntity,0.4000000059604645), BBIntNotEqual($CurrentMode)) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24793)); TriggerStatuss(StatusId=24794,$MainEntity,$MainEntity,$MainStatus); NewIntInBB($CurrentMode) / **OnBeDamage**: if AND(EntityHpPercent($MainEntity,0.4000000059604645), EntityHpPercent($MainEntity,0.6000000238418579), BBIntNotEqual($CurrentMode)) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24794)); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24793)); NewIntInBB($CurrentMode)
- 24809 [Thalanima (Arrest), Thalanima (DailyDungeon), Thalanima (MapExploreBoss), Thalanima (ActivityFestivalBoss), Th] dur -1: **OnStatusSelfInit**: do CounterReset($TideEnergy); CounterReset($TideRound); CounterReset($TideStackDelta); TriggerSkills(SkillId=64870,SkillId=64870,SkillId=64870,SkillId=64870,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); TriggerStatuss(StatusId=24810,StatusId=24810,StatusId=24810,StatusId=24810,$MainEntity,$MainEntity,$MainStatus) / **OnRoleDie**: if AND(EntityClassId($DieEntity,ClassId=3948)) do ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24810),$TideStackDelta) / **OnRoleDie**: if AND(EntityClassId($DieEntity,ClassId=3949)) do ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24811),$TideStackDelta) / **OnRoleDie**: if AND(EntityClassId($DieEntity,ClassId=3948), CounterLess($TideEnergy,4)) do CounterAdd($TideEnergy) / **OnRoleDie**: if AND(EntityClassId($DieEntity,ClassId=3949), CounterEqual($TideEnergy,3)) do CounterAdd($TideEnergy) / **OnRoleDie**: if AND(EntityClassId($DieEntity,ClassId=3949), CounterEqual($TideEnergy,2)) do CounterAdd($TideEnergy,DeltaValue=2) / **OnRoleDie**: if AND(EntityClassId($DieEntity,ClassId=3949), CounterLessEqual($TideEnergy)) do CounterAdd($TideEnergy,DeltaValue=3) / **FightRoundDriveUpdate**: do CounterAdd($TideRound) / **FightRoundDriveUpdate**: if AND(CounterGreaterEqual($TideRound,6), CounterEqual($TideEnergy,4)) do TriggerSkills(SkillId=64880,SkillId=64870,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); TriggerStatuss(StatusId=24810,$MainEntity,$MainEntity,$MainStatus); TriggerStatuss(StatusId=24811,$MainEntity,$MainEntity,$MainStatus); CounterReset($TideEnergy); CounterReset($TideRound) / **FightRoundDriveUpdate**: if AND(CounterGreaterEqual($TideRound,6), CounterEqual($TideEnergy,3)) do TriggerSkills(SkillId=64880,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); TriggerStatuss(StatusId=24811,$MainEntity,$MainEntity,$MainStatus); CounterReset($TideEnergy); CounterReset($TideRound) / **FightRoundDriveUpdate**: if AND(CounterGreaterEqual($TideRound,6), CounterEqual($TideEnergy,2)) do TriggerSkills(SkillId=64870,SkillId=64870,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); TriggerStatuss(StatusId=24810,StatusId=24810,$MainEntity,$MainEntity,$MainStatus); CounterReset($TideEnergy); CounterReset($TideRound) / **FightRoundDriveUpdate**: if AND(CounterGreaterEqual($TideRound,6), CounterEqual($TideEnergy)) do TriggerSkills(SkillId=64870,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); TriggerStatuss(StatusId=24810,$MainEntity,$MainEntity,$MainStatus); CounterReset($TideEnergy); CounterReset($TideRound) / **FightRoundDriveUpdate**: if AND(CounterGreaterEqual($TideRound,6), CounterEqual($TideEnergy)) do CounterReset($TideEnergy); CounterReset($TideRound)
- 24817 [Ravenous Nihilith (DailyDungeon), Ravenous Nihilith (Main), Ravenous Nihilith (MapExploreBoss), Ravenous Nihil] dur -1: **OnRoleDie**: if AND(Range($DieEntity,$MainEntity), SameFaction($DieEntity,$MainEntity), NOT(IsMainEntity($DieEntity))) do TriggerSkills(SkillId=65060,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); TriggerStatuss(StatusId=24820,$MainEntity,$MainEntity,$MainStatus); TriggerSkills(SkillId=65050,$MainEntity,$DieEntity,$DamageEntity,$DamageFactor) / **OnRoleDie**: if AND(Range($DieEntity,$MainEntity), NOT(SameFaction($DieEntity,$MainEntity))) do TriggerStatuss(StatusId=24821,$MainEntity,$MainEntity,$MainStatus); TriggerSkills(SkillId=65050,$MainEntity,$DieEntity,$DamageEntity,$DamageFactor)
- 24822 (in rules) [Skyknight's Might] dur 2: **OnCustomDamageProps**: if DamageSkillElementType do MergePropsToCustomPropsCfg($MainEntity,$MainStatus,$DamageCustomProps,$ScaleCount)
- 24823 [Fantomon Hexitty, Fantomon skill Materialization - Hexitty] dur -1: **OnStatusStackChange**: if BBIntEqual($ChangedStatusStackCount,4) do TriggerStatussByStatusWithSlotSkillSouceInfo(StatusId=24824,$MainEntity,$MainEntity,EntityClassId=50210)
- 24825 [Fantomon Hexitty, Fantomon skill Materialization - Hexitty] dur -1: **OnPetEntityStatusChange**: if AND(EntityClassId($PetEntity,ClassId=9320), BBBoolEqual($PetIsTransferToEntity)) do NewIntInBB($SelfGhostFireStack); NewIntInBB($EntityGhostFireStack); GetStatusStackCount($MainEntity,$SelfGhostFireStack,StatusId=24823); GetStatusStackCount($PetEntity,$EntityGhostFireStack,StatusId=24823); BBSubIntAndStore($SelfGhostFireStack,$EntityGhostFireStack,$GhostFireStackDelta); ChangeStatusStack($PetEntity,IteratingAgentStatusClassId(StatusClassId=24823),CreateStatusClassId=24823,$GhostFireStackDelta) / **OnPetEntityStatusChange**: if AND(EntityClassId($PetEntity,ClassId=9320), BBBoolEqual($PetIsTransferToEntity)) do NewIntInBB($PetGhostFireStack); GetStatusStackCount($MainEntity,$PetGhostFireStack,StatusId=24823); BBSubIntAndStore($GhostFireSnapshot,$PetGhostFireStack,$GhostFireSyncDelta); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24823),CreateStatusClassId=24823,$GhostFireSyncDelta) / **OnAnyAgentStatusChanged**: if AND(EntityClassId($ChangedStatusEntity,ClassId=24823), BBIntEqual($StatusChangeKind,3), NOT(EntityKeyEqualsEntity($ChangedStatusOwnerEntity,$MainEntity)), SameMaster($ChangedStatusOwnerEntity,$MainEntity)) do NewIntInBB($GhostFireZero); BBAddIntAndStore($GhostFireZero,$ChangedStatusStackCount,$GhostFireSnapshot)
- 24826 [Fantomon skill Materialization - Hexitty] dur -1: **OnStatusSelfInit**: do TriggerSkills(SkillId=50213,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 24827 [nothing traced] dur -1: **OnDamageProcess**: if AND(EntityIdGameplayTag($DamageTarget,Type=2), WillDamageBeFatal($DamageProcessValue,$DamageTarget), CounterLess($10706TriggerCount)) do PreventFatalDamage($DamageProcessValue,$DamageTarget,$DamageProcessValue); BBEcId2EcEntityAndStore($DamageTarget,$DamageTargetEntity); TriggerSkills(SkillId=14150,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); CounterAdd($10706TriggerCount)
- 24831 [启明祝福] dur -1: **OnStatusSelfInit**: do CollectionStatusEntities($MainEntity,AND(IteratingAgentStatusType, NOT(IteratingAgentStatusClassId(StatusClassId=24831))),$StatusEntities,MaxCount=-1); BlackboardReadEcIdArrayCountAndStorage($StatusEntities,$StatusCount); ScaleStatusPropsByCount($MainStatus,$StatusCount,MaxCount=5) / **OnStatusStart**: if ChangedStatusType do CollectionStatusEntities($MainEntity,AND(IteratingAgentStatusType, NOT(IteratingAgentStatusClassId(StatusClassId=24831))),$StatusEntities,MaxCount=-1); BlackboardReadEcIdArrayCountAndStorage($StatusEntities,$StatusCount); ScaleStatusPropsByCount($MainStatus,$StatusCount,MaxCount=5) / **OnStatusEnd**: if ChangedStatusType do CollectionStatusEntities($MainEntity,AND(IteratingAgentStatusType, NOT(IteratingAgentStatusClassId(StatusClassId=24831))),$StatusEntities,MaxCount=-1); BlackboardReadEcIdArrayCountAndStorage($StatusEntities,$StatusCount); ScaleStatusPropsByCount($MainStatus,$StatusCount,MaxCount=5)
- 24834 [极夜湮没] dur 8: **OnRoundStart**: if CounterLess($Counter,8) do BBPickFloatByIndex($Counter,Values=2.0,Values=2.0,Values=2.0,Values=2.0,$DamageFactor); TriggerSkills(SkillId=14145,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); CounterAdd($Counter) / **OnRoundStart**: if CounterGreaterEqual($Counter,8) do RemoveSelfStatusCfg($MainStatus)
- 24835 [灵契协同] dur -1: **OnRoundEnd**: if AND(EntityCharacterType(CharacterTypes=3)) do BBEcId2EcEntityAndStore($RoundEntityId,$RoundEntity); GetMasterEntityAndStore($MainEntity,$MasterEntity); CollectionEntitiesByFaction2Battle(AND(IsSkillTargetByClassId($SourceEntity,$MainEntity,SkillEntityClassId=14160), Range($SourceEntity,$MainEntity)),$RoundEntity,$10707Targets); SortEntitiesByHpPercent($10707Targets,$10707SortedTargets); ForeachEntities(TriggerSkills(SkillId=14160,$MasterEntity,$MainEntity,$DamageEntity,$DamageFactor),ReplicatedBlackboardsNotify($MainStatus,$SourceEntity,DataType=7,$MainEntity,DataType=7),$10707SortedTargets)
- 24837 [唤灵:炽焰猩] dur -1: **OnStatusSelfInit**: do NewIntInBB($ExtraQuota); NewIntInBB($InChain) / **OnRoundStart**: do NewIntInBB($ExtraQuota); NewIntInBB($InChain) / **OnAISkillExtraRelease**: if AND(OR(SkillEntityClassId($AISkillExtraReleaseSkill,SkillClassId=65120), SkillEntityClassId($AISkillExtraReleaseSkill,SkillClassId=65123), SkillEntityClassId($AISkillExtraReleaseSkill,SkillClassId=65124)), BBIntEqual($ExtraQuota), BBIntEqual($InChain)) do CollectionEntitiesByRoleRoot(AND(SameMaster($SourceEntity,$MainEntity), NOT(EntityKeyEqualsEntity($MainEntity,$SourceEntity))),CharacterType=3,$AISkillExtraReleaseAgent,$SummonList); BlackboardReadEcIdArrayCountAndStorage($SummonList,$SummonCount); NewIntInBB($QuotaMin); NewIntInBB($QuotaMax,5); BBClampIntAndStore($SummonCount,$QuotaMin,$QuotaMax,$ExtraQuota) / **OnAISkillExtraRelease**: if AND(OR(SkillEntityClassId($AISkillExtraReleaseSkill,SkillClassId=65120), SkillEntityClassId($AISkillExtraReleaseSkill,SkillClassId=65123), SkillEntityClassId($AISkillExtraReleaseSkill,SkillClassId=65124)), BBIntEqual($ExtraQuota), BBIntEqual($InChain)) do NewIntInBB($InChain) / **OnAISkillExtraRelease**: if AND(OR(SkillEntityClassId($AISkillExtraReleaseSkill,SkillClassId=65120), SkillEntityClassId($AISkillExtraReleaseSkill,SkillClassId=65123), SkillEntityClassId($AISkillExtraReleaseSkill,SkillClassId=65124)), BBIntGreater($ExtraQuota)) do BBSubConstIntAndStore($ExtraQuota,$ExtraQuota); ReplaySkillBySlot($AISkillExtraReleaseSkill,$AISkillExtraReleaseAgent,ReplayType=2); NewIntInBB($InChain)
- 24839 [monster 3385 (DailyDungeon), monster 3385 (Main), monster 3385 (None), monster 3385 (JointStrike), monster 338] dur -1: **OnRoundStart**: do CounterReset($MovedThisRound) / **OnActionEnd**: do CounterReset($MovedThisRound) / **OnRoundEnd**: if CounterEqual($MovedThisRound) do TriggerStatuss(StatusId=24840,$MainEntity,$MainEntity,$MainStatus)
- 24852 [玉总手段] dur -1: **OnDoDamage**: if SkillEntityIdClassId($DamageSkill,SkillClassId=68560) do BBEcId2EcEntityAndStore($DamageTarget,$DamageTargetEntity_24852); TriggerStatuss(StatusId=24267,BasePercent=0.3,$MainEntity,$DamageTargetEntity_24852,$MainStatus)
- 24860 [monster 3537 (Arrest), monster 3537 (BattleStele), monster 3537 (JointStrike), monster 3537 (VoidFissure)] dur -1: **OnActionEnd**: do TriggerSkills(SkillId=65270,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 24861 [monster 3538 (Arrest), monster 3538 (BattleStele), monster 3538 (JointStrike), monster 3538 (VoidFissure)] dur -1: **OnRoundEnd**: do TriggerSkills(SkillId=65300,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 24862 [monster 3540 (Arrest), monster 3540 (BattleStele), monster 3540 (JointStrike), monster 3540 (VoidFissure)] dur -1: **OnStatusSelfInit**: if AND(EntityHpPercentByEntityKey(0.5,4,$MainEntity), NOT(EntityHasAnyStatusByEntityKey(24864,$MainEntity))) do TriggerStatuss(StatusId=24864,$MainEntity,$MainEntity,$MainStatus) / **OnStatusSelfInit**: if AND(EntityHpPercentByEntityKey(0.5,2,$MainEntity), EntityHasAnyStatusByEntityKey(24864,$MainEntity)) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24864)) / **OnHpPercentChanged**: if AND(EntityHpPercentByEntityKey(0.5,4,$MainEntity), NOT(EntityHasAnyStatusByEntityKey(24864,$MainEntity))) do TriggerStatuss(StatusId=24864,$MainEntity,$MainEntity,$MainStatus) / **OnHpPercentChanged**: if AND(EntityHpPercentByEntityKey(0.5,2,$MainEntity), EntityHasAnyStatusByEntityKey(24864,$MainEntity)) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24864))
- 24865 [monster 3541 (Arrest), monster 3541 (BattleStele), monster 3541 (JointStrike), monster 3541 (VoidFissure)] dur -1: **OnRoundEnd**: do CounterAdd($SelfRoundEndCount) / **OnRoundEnd**: if CounterEqual($SelfRoundEndCount,3) do TriggerStatuss(StatusId=24866,$MainEntity,$MainEntity,$MainStatus)
- 24868 [风之力场] dur 2: **OnCustomDamageProps**: if AND(NOT(SameFactionByEcIdKey($DamageSource,$MainEntity)), RangeByEcIdKey($MainEntity,$DamageSource)) do GridDistanceAndStore($MainEntity,$DamageSource,$GridDistance); BBMultiConstIntAndStore($GridDistance,-1,$NegGridDistance); BBAddConstIntAndStore($NegGridDistance,4,$DistanceCloserStep); MergePropsToCustomPropsCfg($MainEntity,$MainStatus,$DamageCustomProps,$DistanceCloserStep,UnitScale=0.5)
- 24873 [时之枷锁] dur -1: **OnStatusStackChange**: if BBIntGreaterEqual($ChangedStatusStackCount,10) do TriggerStatuss(StatusId=24874,$ChangedStatusCreatorEntity,$MainEntity,$MainStatus); RemoveSelfStatusCfg($MainStatus)
- 24879 [圣印斩] dur -1: **OnDamageProcess**: if AND(SkillClassIdByEcIdKey(14370,$DamageSkill), DamageSourceIsMainStatusSource) do DamageProcess(AddPercentPropType=228); RemoveSelfStatusCfg($MainStatus)
- 24881 [Little Red Hood] dur -1: **OnStatusSelfInit**: do RemoveStatusCfg($MainEntity,OR(IteratingAgentStatusClassId(StatusClassId=24880)))
- 24882 [Little Red Hood] dur -1: **OnStatusSelfInit**: do RemoveStatusCfg($MainEntity,OR(IteratingAgentStatusClassId(StatusClassId=24880), IteratingAgentStatusClassId(StatusClassId=24881)))
- 24891 [monster 3542 (Arrest), monster 3542 (BattleStele), monster 3542 (JointStrike), monster 3542 (VoidFissure)] dur -1: **OnAfterBeDamage**: if AND(DamageResultType($DamageEntity), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3)), NOT(SameFactionByEcIdKey($DamageSource,$MainEntity)), RangeByEcIdKey($MainEntity,$DamageSource), RandomJudge(Rate=0.5)) do BBEcId2EcEntityAndStore($DamageSource,$DamageSourceEntity); TriggerSkills(SkillId=65480,$DamageSourceEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 24892 [monster 3536 (Arrest), monster 3536 (BattleStele), monster 3536 (JointStrike), monster 3536 (VoidFissure)] dur -1: **OnDoDamage**: if AND(NOT(SameFactionByEcIdKey($DamageTarget,$MainEntity)), EntityHpPercentByEcIdKey(0.30000001192092896,2,$DamageTarget), NOT(SkillEntityIdClassId($DamageSkill,SkillClassId=65510))) do BBEcId2EcEntityAndStore($DamageTarget,$DamageTargetEntity); TriggerSkills(SkillId=65510,$MainEntity,$DamageTargetEntity,$DamageEntity,$DamageFactor)
- 24895 [monster 3672 (Arrest), monster 3672 (BattleStele), monster 3672 (MapExploreBoss), monster 3672 (ActivityFestiv] dur -1: **OnStatusSelfInit**: do NewBoolInBB($HookRestraintMoving) / **OnSkillStart**: if SkillEntityClassId($StartSkill,SkillClassId=65540) do NewBoolInBB($HookRestraintMoving) / **OnEntityGridPosChanged**: if AND(BBBoolEqual($HookRestraintMoving), NOT(SameFaction($MovedEntity,$MainEntity))) do TriggerStatuss(StatusId=24896,$MainEntity,$MovedEntity,$MainStatus) / **OnSkillEnd**: if SkillEntityClassId($EndedSkill,SkillClassId=65540) do NewBoolInBB($HookRestraintMoving) / **OnCustomHitProps**: if AND(OR(SkillEntityIdClassId($DamageSkill,SkillClassId=65550), SkillEntityIdClassId($DamageSkill,SkillClassId=65560)), EntityHasAnyStatusByEcIdKey(24896,$DamageTarget)) do MergePropsToCustomPropsCfg($MainEntity,$MainStatus,$HitCustomProps,$ScaleCount)
- 24901 [monster 3674 (Arrest), monster 3674 (DailyDungeon), monster 3674 (MapExploreBoss), monster 3674 (ActivityFesti] dur -1: **OnSkillEnd**: if SkillEntityClassId($EndedSkill,SkillClassId=65630) do ApplyStatusWithStackBySkill(StatusId=24902,$MainEntity,$EndedSkill,$MainEntity); InvokeSubFlows(Rate(Rate=0.5),ApplyStatusWithStackBySkill(StatusId=24902,$MainEntity,$EndedSkill,$MainEntity)); InvokeSubFlows(EntityStatusStackCountByEntityKey(24902,6,$MainEntity),TriggerSkills(SkillId=65650,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24902))) / **OnSkillEnd**: if SkillEntityClassId($EndedSkill,SkillClassId=65640) do ApplyStatusWithStackBySkill(StatusId=24902,$MainEntity,$EndedSkill,$MainEntity,StackCount=2); InvokeSubFlows(Rate(Rate=0.5),ApplyStatusWithStackBySkill(StatusId=24902,$MainEntity,$EndedSkill,$MainEntity),Rate(Rate=0.5),ApplyStatusWithStackBySkill(StatusId=24902,$MainEntity,$EndedSkill,$MainEntity)); InvokeSubFlows(EntityStatusStackCountByEntityKey(24902,6,$MainEntity),TriggerSkills(SkillId=65650,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24902)))
- 24903 [叠势斩] dur -1: **OnDoDamageProcess**: if AND(SkillClassIdByEcIdKey(14400,$DamageSkill), EntityStatusStackCountByEntityKey(24903,$MainEntity)) do NewIntInBB($One); DamageScaleByScale($DamageProcessValue,$BaseScaleKey,10000,$DamageProcessValue,$DeltaDamage,$One) / **OnDoDamageProcess**: if AND(SkillClassIdByEcIdKey(14400,$DamageSkill), EntityStatusStackCountByEntityKey(24903,2,$MainEntity)) do NewIntInBB($One); DamageScaleByScale($DamageProcessValue,$BaseScaleKey,30000,$DamageProcessValue,$DeltaDamage,$One) / **OnDoDamageProcess**: if AND(SkillClassIdByEcIdKey(14400,$DamageSkill), EntityStatusStackCountByEntityKey(24903,3,$MainEntity)) do NewIntInBB($One); DamageScaleByScale($DamageProcessValue,$BaseScaleKey,70000,$DamageProcessValue,$DeltaDamage,$One)
- 24905 [寒水相济] dur 1: **OnCustomHitProps**: if AND(SkillElementTypeByEcIdKey(101,$DamageSkill), SkillActiveByEcIdKey($DamageSkill)) do MergePropsToCustomPropsCfg($MainEntity,$MainStatus,$HitCustomProps,$ScaleCount)
- 24907 [守护圣徽] dur -1: **OnStatusSelfInit**: do BBToBBEcEntityAndStore($MainStatus,$SubstituteClaimedSkill); NewBoolInBB($SubstituteClaimed) / **OnBeforeCreateDamage**: if AND(OR(SkillActiveByEntityKey($HitDamageRootSkillEntity), SkillOverrideParentActiveByEntityKey($HitDamageRootSkillEntity), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill)), SkillTypeByEntityKey($HitDamageRootSkillEntity), HitHasDamageByHitEntityIdKey($DamageHit), EntityKeyEqualsCustomEntityKey($HitDamageRootSkillEntity,$SubstituteClaimedSkill), BBBoolEqual($SubstituteClaimed)) do GetStatusSourceEntityAndStore($MainStatus,$StatusSourceEntity); SubstituteHitToStatusCreator($DamageHit); ReplicatedBlackboardsNotify($MainStatus,$MainEntity,DataType=7,$StatusSourceEntity,DataType=7); NewBoolInBB($HitDamageHandled) / **OnBeforeCreateDamage**: if AND(OR(SkillActiveByEntityKey($HitDamageRootSkillEntity), SkillOverrideParentActiveByEntityKey($HitDamageRootSkillEntity), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill)), SkillTypeByEntityKey($HitDamageRootSkillEntity), HitHasDamageByHitEntityIdKey($DamageHit), NOT(BBBoolEqual($SubstituteClaimed))) do BBToBBEcEntityAndStore($HitDamageRootSkillEntity,$SubstituteClaimedSkill); NewBoolInBB($SubstituteClaimed); GetStatusSourceEntityAndStore($MainStatus,$StatusSourceEntity); TriggerStatuss(StatusId=14457,$StatusSourceEntity,$MainEntity,$SubstituteClaimedSkill); SubstituteHitToStatusCreator($DamageHit); ReplicatedBlackboardsNotify($MainStatus,$MainEntity,DataType=7,$StatusSourceEntity,DataType=7); NewBoolInBB($HitDamageHandled) / **OnGlobalSkillEnd**: if EntityKeyEqualsCustomEntityKey($EndedSkill,$SubstituteClaimedSkill) do RemoveSelfStatusCfg($MainStatus) / **OnRoleDie**: if StatusSourceEqualsEntity($MainStatus,$DieEntity) do RemoveSelfStatusCfg($MainStatus) / **FightRoundDriveComplete**: if BBBoolEqual($SubstituteClaimed) do LogCfg; RemoveSelfStatusCfg($MainStatus)
- 24911 [monster 3543 (Arrest), monster 3543 (DailyDungeon), monster 3543 (JointStrike), monster 3543 (VoidFissure)] dur -1: **OnRoundEnd**: do TriggerSkills(SkillId=65720,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 24913 [monster 3535 (Arrest), monster 3535 (BattleStele), monster 3535 (JointStrike), monster 3535 (VoidFissure)] dur -1: **OnStatusSelfInit**: if AND(EntityHpPercentByEntityKey(0.10000000149011612,4,$MainEntity), NOT(BBIntEqual($SelfExplodeTriggered))) do NewIntInBB($SelfExplodeTriggered); TriggerSkills(SkillId=65750,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor) / **OnHpPercentChanged**: if AND(EntityHpPercentByEntityKey(0.10000000149011612,4,$MainEntity), NOT(BBIntEqual($SelfExplodeTriggered))) do NewIntInBB($SelfExplodeTriggered); TriggerSkills(SkillId=65750,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 24914 [monster 3394 (DailyDungeon), monster 3394 (Main), monster 3394 (None), monster 3394 (JointStrike), monster 339] dur 1: **OnRoundStart**: do TriggerSkills(SkillId=65790,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 24918 [monster 3669 (Arrest), monster 3669 (DailyDungeon), monster 3669 (MapExploreBoss), monster 3669 (ActivityFesti] dur -1: **OnStatusSelfInit**: do NewIntInBB($CounterattackCount) / **OnRoundEnd**: do NewIntInBB($CounterattackCount) / **OnAfterBeDamage**: if AND(EntityHasAnyStatusByEntityKey(24917,$MainEntity), BBBoolEqual($DamageTypeIsBlock), EntityHpPercentByEntityKey(2,$MainEntity), BBIntLess($CounterattackCount,5)) do BBAddConstIntAndStore($CounterattackCount,$CounterattackCount); TriggerSkills(SkillId=65840,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 24920 [monster 3671 (Arrest), monster 3671 (BattleStele), monster 3671 (MapExploreBoss), monster 3671 (ActivityFestiv] dur -1: **OnBeDamage**: if AND(SkillOverrideParentActiveByEcId($DamageSkill), EntityHasAnyStatusByEntityKey(24919,$MainEntity)) do CounterAdd($LavaPressureHitCount); InvokeSubFlows(AND(CounterGreaterEqual($LavaPressureHitCount,10), OR(NOT(EntityHasAnyStatusByEntityKey(24921,$MainEntity)), EntityStatusStackCountByEntityKey(24921,3,4,$MainEntity))),NewIntInBB($Storage),ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24921),CreateStatusClassId=24921,$Storage),CounterReset($LavaPressureHitCount)) / **OnBeDamage**: if AND(BBLongGreater($DamageShieldValue), NOT(EntityHasAnyStatusByEntityKey(24919,$MainEntity)), NOT(SameFactionByEcIdKey($DamageSource,$MainEntity))) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24921)); TriggerStatuss(StatusId=24922,$MainEntity,$MainEntity,$MainStatus); CounterReset($LavaPressureHitCount); CounterReset($LavaExtraReleaseRemain) / **OnSkillStart**: if SkillEntityClassId($StartSkill,SkillClassId=65870) do GetStatusStackCount($MainEntity,$LavaStackCount,StatusId=24921); RepeatHandles(TriggerSkills(SkillId=65880,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor),$LavaStackCount,MaxCount=3); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24921))
- 24924 [monster 3675 (Arrest), monster 3675 (DailyDungeon), monster 3675 (MapExploreBoss), monster 3675 (ActivityFesti] dur -1: **OnStatusSelfInit**: do NewIntInBB($Initialized); CollectionEntitiesByFaction2Battle(NOT(SameFaction($MainEntity,$SourceEntity)),$MainEntity,$Enemies); NewIntInBB($StackAdd,25); ForeachEntities(ChangeStatusStack($SourceEntity,IteratingAgentStatusClassId(StatusClassId=24925),CreateStatusClassId=24925,$StackAdd),$Enemies,ForeachCount=-1) / **OnRoundStart**: if BBIntEqual($Initialized) do NewIntInBB($Initialized); CollectionEntitiesByFaction2Battle(NOT(SameFaction($MainEntity,$SourceEntity)),$MainEntity,$Enemies); NewIntInBB($StackAdd,25); ForeachEntities(ChangeStatusStack($SourceEntity,IteratingAgentStatusClassId(StatusClassId=24925),CreateStatusClassId=24925,$StackAdd),$Enemies,ForeachCount=-1) / **OnDoHit**: if AND(SkillOverrideParentActiveByEcId($DamageSkill), Rate(Rate=0.5)) do NewIntInBB($StackAdd); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24925),CreateStatusClassId=24925,$StackAdd) / **OnBeDamage**: if AND(SkillOverrideParentActiveByEcId($DamageSkill), EntityStatusStackCountByEntityKey(24925,$MainEntity)) do NewIntInBB($StackAdd); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24925),$StackAdd); CounterAdd($LostCount); InvokeSubFlows(CounterGreaterEqual($LostCount,25),TriggerSkills(SkillId=66000,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor),CounterReset($LostCount)) / **OnAISkillResolve**: if AND(BBIntEqual($AISkillResolveDefaultEntityId,65980), NOT(EntityHasAnyStatusByEntityKey(24933,$MainEntity))) do SetAISkillResolveResult($AISkillResolveResultEntityId,OverrideEntityClassId=65990)
- 24930 [monster 3676 (ActivityFestivalBoss), monster 3676 (DailyDungeon), monster 3676 (StoryFight)] dur -1: **OnStatusSelfInit**: do TriggerSkills(SkillId=66010,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor) / **OnSummon**: if AND(EntityClassId($SummonEntity,ClassId=3952), CheckMasterEntity($MainEntity,$SummonEntity)) do NewIntInBB($Storage); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24933),CreateStatusClassId=24933,$Storage); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24932)); GetStatusStackCount($MainEntity,$CannonCount,StatusId=24933); CollectionEntitiesByFaction2Battle(AND(NOT(SameFaction($MainEntity,$SourceEntity)), Range($SourceEntity,$MainEntity), EntityHpPercentByEntityKey(9.999999747378752e-05,2,$MainEntity)),$MainEntity,$DomainEnemies); ForeachEntities(NewIntInBB($Storage,4),ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24931),$Storage),ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24931),CreateStatusClassId=24931,$CannonCount),$DomainEnemies,ForeachCount=-1) / **OnRoleDie**: if EntityClassId($DieEntity,ClassId=3952) do NewIntInBB($Storage); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24933),$Storage); InvokeSubFlows(OR(NOT(EntityHasAnyStatusByEntityKey(24933,$MainEntity)), EntityStatusStackCountByEntityKey(24933,4,$MainEntity)),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24933)),TriggerStatuss(StatusId=24932,$MainEntity,$MainEntity,$MainStatus)) / **OnStatusEnd**: if ChangedStatusClassId(StatusClassId=24933) do TriggerStatuss(StatusId=24932,$MainEntity,$MainEntity,$MainStatus); TriggerSkills(SkillId=65990,$MainEntity,$SourceEntity,$DamageEntity,$DamageFactor) / **OnAISkillResolve**: if AND(BBIntEqual($AISkillResolveDefaultEntityId,65980), NOT(EntityHasAnyStatusByEntityKey(24933,$MainEntity))) do SetAISkillResolveResult($AISkillResolveResultEntityId,OverrideEntityClassId=65990)
- 24933 [monster 3675 (Arrest), monster 3675 (DailyDungeon), monster 3675 (MapExploreBoss), monster 3675 (ActivityFesti] dur -1: **OnApplyStatus**: if AND(EntityClassId($AppliedStatusEntity,ClassId=24931), EntityKeyEqualsEntity($AppliedStatusSourceEntity,$MainStatus)) do GetStatusStackCount($MainEntity,$CannonCount,StatusId=24933); ScaleStatusPropsByCount($AppliedStatusEntity,$CannonCount,MaxCount=4) / **OnStatusSelfInit**: do GetStatusStackCount($MainEntity,$CannonCount,StatusId=24933); CollectionEntitiesByFaction2Battle(AND(NOT(SameFaction($MainEntity,$SourceEntity)), Range($SourceEntity,$MainEntity), EntityHpPercentByEntityKey(2,$MainEntity)),$MainEntity,$DomainEnemies); ForeachEntities(CollectionStatusEntities($MainEntity,AND(IteratingAgentStatusClassId(StatusClassId=24931), StatusSourceEqualsEntity($IteratingAgentStatusEntity,$SourceEntity)),$StatusEntities,MaxCount=-1),ForeachEntities(ScaleStatusPropsByCount($MainEntity,$CannonCount,MaxCount=4),$StatusEntities,ForeachCount=-1),$DomainEnemies,ForeachCount=-1) / **OnRoundStart**: do GetStatusStackCount($MainEntity,$CannonCount,StatusId=24933); CollectionEntitiesByFaction2Battle(AND(NOT(SameFaction($MainEntity,$SourceEntity)), Range($SourceEntity,$MainEntity), EntityHpPercentByEntityKey(2,$MainEntity)),$MainEntity,$DomainEnemies); ForeachEntities(CollectionStatusEntities($MainEntity,AND(IteratingAgentStatusClassId(StatusClassId=24931), StatusSourceEqualsEntity($IteratingAgentStatusEntity,$SourceEntity)),$StatusEntities,MaxCount=-1),ForeachEntities(ScaleStatusPropsByCount($MainEntity,$CannonCount,MaxCount=4),$StatusEntities,ForeachCount=-1),$DomainEnemies,ForeachCount=-1) / **OnEntityGridPosChanged**: if EntityMoveRangeAffected($MainEntity,$MovedEntity) do GetStatusStackCount($MainEntity,$CannonCount,StatusId=24933); CollectionEntitiesByFaction2Battle(AND(NOT(SameFaction($MainEntity,$SourceEntity)), Range($SourceEntity,$MainEntity), EntityHpPercentByEntityKey(2,$MainEntity)),$MainEntity,$DomainEnemies); ForeachEntities(CollectionStatusEntities($MainEntity,AND(IteratingAgentStatusClassId(StatusClassId=24931), StatusSourceEqualsEntity($IteratingAgentStatusEntity,$SourceEntity)),$StatusEntities,MaxCount=-1),ForeachEntities(ScaleStatusPropsByCount($MainEntity,$CannonCount,MaxCount=4),$StatusEntities,ForeachCount=-1),$DomainEnemies,ForeachCount=-1) / **OnStatusStackChange**: do GetStatusStackCount($MainEntity,$CannonCount,StatusId=24933); CollectionEntitiesByFaction2Battle(AND(NOT(SameFaction($MainEntity,$SourceEntity)), Range($SourceEntity,$MainEntity), EntityHpPercentByEntityKey(2,$MainEntity)),$MainEntity,$DomainEnemies); ForeachEntities(CollectionStatusEntities($MainEntity,AND(IteratingAgentStatusClassId(StatusClassId=24931), StatusSourceEqualsEntity($IteratingAgentStatusEntity,$SourceEntity)),$StatusEntities,MaxCount=-1),ForeachEntities(ScaleStatusPropsByCount($MainEntity,$CannonCount,MaxCount=4),$StatusEntities,ForeachCount=-1),$DomainEnemies,ForeachCount=-1)
- 24937 [雷击之枪] dur 2: **OnDamageProcess**: if SkillElementTypeByEcIdKey(103,$DamageSkill) do DamageProcess(AddPercentPropType=228)
- 24940 [Saucer-α (ActivityDifficultyChallenge)] dur -1: **OnSkillStart**: if SkillActiveByEntityKey($StartSkill) do TriggerStatuss(StatusId=24941,$MainEntity,$MainEntity,$MainStatus)
- 24941 [Saucer-α (ActivityDifficultyChallenge)] dur -1: **OnStatusStackChange**: if AND(EntityStatusStackCountByEntityKey(24941,20,$MainEntity), NOT(BBBoolEqual($GachaEggPicked)), NOT(EntityHasAnyStatusByEntityKey(26134,$MainEntity)), NOT(EntityHasAnyStatusByEntityKey(26135,$MainEntity)), RandomJudge(Rate=0.2)) do TriggerStatuss(StatusId=24942,$MainEntity,$MainEntity,$MainStatus); NewBoolInBB($GachaEggPicked); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24941)) / **OnStatusStackChange**: if AND(EntityStatusStackCountByEntityKey(24941,20,$MainEntity), NOT(BBBoolEqual($GachaEggPicked)), NOT(EntityHasAnyStatusByEntityKey(26134,$MainEntity)), EntityHasAnyStatusByEntityKey(26135,$MainEntity), RandomJudge(Rate=0.2)) do TriggerStatuss(StatusId=24942,$MainEntity,$MainEntity,$MainStatus); NewBoolInBB($GachaEggPicked); TriggerSkills(SkillId=59650,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24941)) / **OnStatusStackChange**: if AND(EntityStatusStackCountByEntityKey(24941,20,$MainEntity), NOT(BBBoolEqual($GachaEggPicked)), NOT(EntityHasAnyStatusByEntityKey(26134,$MainEntity)), NOT(EntityHasAnyStatusByEntityKey(26135,$MainEntity)), RandomJudge(Rate=0.375)) do TriggerStatuss(StatusId=24943,$MainEntity,$MainEntity,$MainStatus); NewBoolInBB($GachaEggPicked); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24941)) / **OnStatusStackChange**: if AND(EntityStatusStackCountByEntityKey(24941,20,$MainEntity), NOT(BBBoolEqual($GachaEggPicked)), NOT(EntityHasAnyStatusByEntityKey(26134,$MainEntity)), EntityHasAnyStatusByEntityKey(26135,$MainEntity), RandomJudge(Rate=0.375)) do TriggerStatuss(StatusId=24943,$MainEntity,$MainEntity,$MainStatus); NewBoolInBB($GachaEggPicked); TriggerSkills(SkillId=59640,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24941)) / **OnStatusStackChange**: if AND(EntityStatusStackCountByEntityKey(24941,20,$MainEntity), NOT(BBBoolEqual($GachaEggPicked)), NOT(EntityHasAnyStatusByEntityKey(26134,$MainEntity)), NOT(EntityHasAnyStatusByEntityKey(26135,$MainEntity))) do TriggerStatuss(StatusId=24944,$MainEntity,$MainEntity,$MainStatus); NewBoolInBB($GachaEggPicked); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24941)) / **OnStatusStackChange**: if AND(EntityStatusStackCountByEntityKey(24941,20,$MainEntity), NOT(BBBoolEqual($GachaEggPicked)), NOT(EntityHasAnyStatusByEntityKey(26134,$MainEntity)), EntityHasAnyStatusByEntityKey(26135,$MainEntity)) do TriggerStatuss(StatusId=24944,$MainEntity,$MainEntity,$MainStatus); NewBoolInBB($GachaEggPicked); TriggerSkills(SkillId=59630,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24941)) / **OnStatusStackChange**: if AND(EntityStatusStackCountByEntityKey(24941,10,$MainEntity), NOT(BBBoolEqual($GachaEggPicked)), EntityHasAnyStatusByEntityKey(26134,$MainEntity), NOT(EntityHasAnyStatusByEntityKey(26135,$MainEntity)), RandomJudge(Rate=0.2)) do TriggerStatuss(StatusId=24942,$MainEntity,$MainEntity,$MainStatus); NewBoolInBB($GachaEggPicked); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24941)) / **OnStatusStackChange**: if AND(EntityStatusStackCountByEntityKey(24941,10,$MainEntity), NOT(BBBoolEqual($GachaEggPicked)), EntityHasAnyStatusByEntityKey(26134,$MainEntity), EntityHasAnyStatusByEntityKey(26135,$MainEntity), RandomJudge(Rate=0.2)) do TriggerStatuss(StatusId=24942,$MainEntity,$MainEntity,$MainStatus); NewBoolInBB($GachaEggPicked); TriggerSkills(SkillId=59650,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24941)) / **OnStatusStackChange**: if AND(EntityStatusStackCountByEntityKey(24941,10,$MainEntity), NOT(BBBoolEqual($GachaEggPicked)), EntityHasAnyStatusByEntityKey(26134,$MainEntity), NOT(EntityHasAnyStatusByEntityKey(26135,$MainEntity)), RandomJudge(Rate=0.375)) do TriggerStatuss(StatusId=24943,$MainEntity,$MainEntity,$MainStatus); NewBoolInBB($GachaEggPicked); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24941)) / **OnStatusStackChange**: if AND(EntityStatusStackCountByEntityKey(24941,10,$MainEntity), NOT(BBBoolEqual($GachaEggPicked)), EntityHasAnyStatusByEntityKey(26134,$MainEntity), EntityHasAnyStatusByEntityKey(26135,$MainEntity), RandomJudge(Rate=0.375)) do TriggerStatuss(StatusId=24943,$MainEntity,$MainEntity,$MainStatus); NewBoolInBB($GachaEggPicked); TriggerSkills(SkillId=59640,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24941)) / **OnStatusStackChange**: if AND(EntityStatusStackCountByEntityKey(24941,10,$MainEntity), NOT(BBBoolEqual($GachaEggPicked)), EntityHasAnyStatusByEntityKey(26134,$MainEntity), NOT(EntityHasAnyStatusByEntityKey(26135,$MainEntity))) do TriggerStatuss(StatusId=24944,$MainEntity,$MainEntity,$MainStatus); NewBoolInBB($GachaEggPicked); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24941)) / **OnStatusStackChange**: if AND(EntityStatusStackCountByEntityKey(24941,10,$MainEntity), NOT(BBBoolEqual($GachaEggPicked)), EntityHasAnyStatusByEntityKey(26134,$MainEntity), EntityHasAnyStatusByEntityKey(26135,$MainEntity)) do TriggerStatuss(StatusId=24944,$MainEntity,$MainEntity,$MainStatus); NewBoolInBB($GachaEggPicked); TriggerSkills(SkillId=59630,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24941)) / **OnStatusSelfInit**: do NewBoolInBB($GachaEggPicked); NewBoolInBB($GachaChainLocked) / **OnStatusStackChange**: if AND(BBBoolEqual($GachaEggPicked), NOT(BBBoolEqual($GachaChainLocked)), EntityHasAnyStatusByEntityKey(26137,$MainEntity), RandomJudge(Rate=0.2)) do NewBoolInBB($GachaChainLocked); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=-1),CreateStatusClassId=24946,$ChangedStatusStackCount) / **OnStatusStackChange**: if AND(BBBoolEqual($GachaEggPicked), NOT(BBBoolEqual($GachaChainLocked)), EntityHasAnyStatusByEntityKey(26137,$MainEntity), RandomJudge(Rate=0.375)) do NewBoolInBB($GachaChainLocked); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=-1),CreateStatusClassId=24947,$ChangedStatusStackCount) / **OnStatusStackChange**: if AND(BBBoolEqual($GachaEggPicked), NOT(BBBoolEqual($GachaChainLocked)), EntityHasAnyStatusByEntityKey(26137,$MainEntity)) do NewBoolInBB($GachaChainLocked); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=-1),CreateStatusClassId=24948,$ChangedStatusStackCount)
- 25010 [Blazing Momentum] dur -1: **OnDoDamage**: if AND(DamageType, BBLongLess($DamageValue), SkillOverrideParentActiveByEcId($DamageSkill), NOT(SameFactionByEcIdKey($DamageTarget,$MainEntity))) do BBEcId2EcEntityAndStore($DamageTarget,$damageTargetEntity); TriggerSkills(SkillId=11150,$MainEntity,$damageTargetEntity,$DamageEntity,$DamageFactor)
- 25017 [Counter Blade] dur -1: **OnAfterBeDamage**: if AND(DamageResultType($DamageEntity), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3)), RangeByEcIdKey($MainEntity,$DamageSource), RandomJudge(Rate=0.5)) do BBEcId2EcEntityAndStore($DamageSource,$DamageSourceEntity); TriggerSkills(SkillId=11210,$DamageSourceEntity,$MainEntity,$DamageEntity,$DamageFactor); FireTriggerStatus($MainStatus)
- 25021 [Rebound] dur -1: **OnAfterBeDamage**: if AND(DamageType, DamageSkillCanTriggerStatus($MainStatus,$DamageSkill), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3)), NOT(SameFactionByEcIdKey($DamageSource,$MainEntity))) do BBEcId2EcEntityAndStore($DamageSource,$DamageSourceEntity); TriggerSkills(SkillId=11230,$DamageSourceEntity,$MainEntity,$DamageEntity,$DamageFactor); FireTriggerStatus($MainStatus)
- 25035 (in rules) [Reflective Armor] dur -1: **OnAfterBeDamage**: if AND(DamageResultType($DamageEntity), DamageShieldValueGreaterThanZero($DamageShieldValue), NOT(DamageResultValueTypeCompare($DamageEntity)), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))) do BBEcId2EcEntityAndStore($DamageSource,$DamageSourceEntity); StatusDamageByDamageResultValueAndStore($DamageEntity,$CustomDamage,DamagePropType=233,FixedDamagePropType=238,$MainStatus); TriggerSkillWithCustomDamageByStatus(SkillId=11480,$DamageSourceEntity,$MainEntity,$CustomDamage)
- 25254 [Tide Sigil] dur -1: **OnAfterBeDamage**: if AND(DamageResultType($DamageEntity), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3)), NOT(SameFactionByEcIdKey($DamageSource,$MainEntity))) do FireTriggerStatus($MainStatus); BBEcId2EcEntityAndStore($DamageSource,$DamageSourceEntity); TriggerStatuss(StatusId=24034,$DamageSourceEntity,$MainEntity,$MainStatus)
- 25284 [Elixir Mastery, Rejuvenating Elixir] dur -1: **OnStatusStart**: if ChangedStatusClassId(StatusClassId=24478) do NewIntInBB($BonusCount); GetStatusStackCount($MainEntity,$BonusCount,StatusId=24633); GetStatusStackCount($MainEntity,$PotionCount,StatusId=24478); BBSubIntAndStore($PotionCount,$BonusCount,$StackDelta); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24633),CreateStatusClassId=24633,$StackDelta) / **OnAgentStatusStackChange**: if ChangedStatusClassId(StatusClassId=24478) do NewIntInBB($BonusCount); GetStatusStackCount($MainEntity,$BonusCount,StatusId=24633); GetStatusStackCount($MainEntity,$PotionCount,StatusId=24478); BBSubIntAndStore($PotionCount,$BonusCount,$StackDelta); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24633),CreateStatusClassId=24633,$StackDelta) / **OnStatusSelfInit**: if EntityHasAnyStatusByEntityKey(24478,$MainEntity) do NewIntInBB($BonusCount); GetStatusStackCount($MainEntity,$BonusCount,StatusId=24633); GetStatusStackCount($MainEntity,$PotionCount,StatusId=24478); BBSubIntAndStore($PotionCount,$BonusCount,$StackDelta); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24633),CreateStatusClassId=24633,$StackDelta) / **OnStatusEnd**: if ChangedStatusClassId(StatusClassId=24478) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24633)) / **OnStatusEnd**: if ChangedStatusClassId(StatusClassId=25284) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24633)) / **OnCustomHitProps**: if AND(BBIntEqual($DamageProcessResultType,2), SkillEntityIdClassId($DamageSkill,SkillClassId=12620)) do MergePropsToCustomPropsCfg($MainEntity,$MainStatus,$HitCustomProps,$ScaleCount)
- 25296 [Phoenix Rise] dur -1: **OnStatusSelfInit**: do NewIntInBB($PhoenixLockState) / **OnDamageProcess**: if AND(WillDamageBeFatal($DamageProcessValue,$DamageTarget), BBIntLess($PhoenixLockState,2)) do NewIntInBB($PhoenixLockState); PreventFatalDamage($DamageProcessValue,$DamageTarget,$DamageProcessValue) / **OnBeDamage**: if AND(DamageResultType($DamageEntity), BBIntEqual($PhoenixLockState)) do NewIntInBB($PhoenixLockState,2); TriggerSkills(SkillId=13540,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); CollectionEntitiesByRoleRoot(AND(EntityClassId($MainEntity,ClassId=3051), Range($SourceEntity,$MainEntity), SameFaction($MainEntity,$SourceEntity)),CharacterType=6,$MainEntity,$PhoenixBurnCells); ForeachEntities(TriggerSkills(SkillId=13548,$SourceEntity,$MainEntity,$DamageEntity,$DamageFactor),$PhoenixBurnCells,ForeachCount=-1) / **OnRoundStart**: if BBIntEqual($PhoenixLockState) do NewIntInBB($PhoenixLockState,2)
- 25302 [Nightglow Pulse] dur -1: **OnDoDamage**: if AND(DamageSource, CounterLess($InvokeCounter,30), DamageSkillGameplayTag) do TriggerSkills(SkillId=13680,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); CounterAdd($InvokeCounter) / **OnRoundStart**: do CounterReset($InvokeCounter)
- 25303 [Hexecho] dur -1: **OnApplyStatus**: if AND(OR(AppliedStatusType(StatusType=2), AppliedStatusType(StatusType=3)), OR(AppliedStatusActionType(SourceActionType=6), AppliedStatusActionType(SourceActionType=2))) do TriggerStatuss(StatusId=24684,$MainEntity,$MainEntity,$MainStatus)
- 25304 [Benevolent Aegis] dur -1: **OnStatusSelfInit**: do CountEquipSkills(EquipSkillType(SkillType=3),$SkillCount,MaxCount=3); RepeatTriggerStatus($SkillCount,StatusId=24685)
- 25306 [Phantomcraft] dur -1: **OnRoleDie**: if AND(CheckMasterEntity($MainEntity,$KillerEntity), NOT(EntityKeyEqualsEntity($DieEntity,$KillerEntity))) do TriggerSkills(SkillId=13700,$MainEntity,$DieEntity,$DamageEntity,$DamageFactor)
- 25307 [Spiritune] dur -1: **OnSummon**: if AND(NOT(EntityCharacterTypeByEntityKey($SummonEntity,CharacterTypes=8)), NOT(AND(SummonEntityGameplayTag(Type=2), CounterLess($Counter)))) do TriggerStatuss(StatusId=24688,$MainEntity,$SummonEntity,$MainStatus) / **OnSummon**: if AND(NOT(EntityCharacterTypeByEntityKey($SummonEntity,CharacterTypes=8)), SummonEntityGameplayTag(Type=2), CounterLess($Counter)) do TriggerStatuss(StatusId=24689,$MainEntity,$SummonEntity,$MainStatus); CounterAdd($Counter)
- 25308 (in rules) [Fluidshift] dur -1: **OnStatusSelfInit**: do NewDamageReportCollector($Collector,$MainEntity,BattleReportCollectorCfgApplyStatusByStatus(1000,StatusId=24693,$TotalDamage,$Distributor)); NewLongInBB($TotalDamage); CountEquipSkills(EquipSkillElement(SkillElement=101),$WaterSkillCount,MaxCount=-1); NewLongInBB($BaseDamageScale,-1000) / **OnDamageProcess**: if SkillOverrideParentActiveByEcId($DamageSkill) do DamageScaleByScale($DamageProcessValue,$BaseDamageScale,-500,$DamageProcessValue,$DeltaDamage,$WaterSkillCount); BBAddLongAndStore($TotalDamage,$DeltaDamage,$TotalDamage) / **OnRoundStart**: if BBLongGreater($TotalDamage) do InvokePPBDamageReportCollector($Collector,$MainEntity,$MainEntity,$TotalDamage); NewLongInBB($TotalDamage) / **OnStatusEnd**: if EntityKeyEqualsEntity($ChangedStatusEntity,$MainStatus) do DelDamageReportCollector($Collector)
- 25310 [Cinder Dominion] dur -1: **OnSummon**: if EntityClassId($SummonEntity,ClassId=3051) do FindStatusByTag($SummonEntity,$FoundStatusEntity); AddStatusLife($FoundStatusEntity,AddRoundCount=2); TriggerStatuss(StatusId=24819,$SummonEntity,$SummonEntity,$MainStatus) / **OnEntityRemove**: if AND(EntityClassId($RemovedEntity,ClassId=3051), CheckMasterEntity($MainEntity,$RemovedEntity)) do TriggerSkills(SkillId=13790,$MainEntity,$RemovedEntity,$DamageEntity,$DamageFactor)
- 25314 (in rules) [Luminous Restoration] dur -1: **OnSkillEnd**: if AND(SkillElementTypeByEntityKey(103,$EndedSkill), SkillActiveByEntityKey($EndedSkill)) do CounterAdd($Counter) / **OnSkillEnd**: if AND(SkillElementTypeByEntityKey(103,$EndedSkill), SkillActiveByEntityKey($EndedSkill), CounterGreaterEqual($Counter,2)) do TriggerStatuss(StatusId=24031,$MainEntity,$MainEntity,$MainStatus); CounterReset($Counter) / **OnAgentStatusStackChange**: if AND(ChangedStatusClassId(StatusClassId=24031), CounterLessEqual($ChangedStatusStackDelta,-5)) do TriggerSkills(SkillId=13880,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 25316 (in rules) [Skyrider Rimefield] dur -1: **OnRoundEnd**: do CollectionEntitiesByFaction2Battle(AND(NOT(SameFaction($SourceEntity,$MainEntity)), Range($SourceEntity,$MainEntity), EntityHasAnyStatusByEntityKey(24266,$MainEntity)),$MainEntity,$Entities); TriggerSkills(SkillId=13900,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); ForeachEntities(TriggerStatuss(StatusId=24266,BasePercent=0.6,$SourceEntity,$MainEntity,$MainStatus),$Entities,ForeachCount=-1)
- 25318 [Adamant Reprisal] dur -1: **OnAfterBeDamage**: if AND(DamageResultType($DamageEntity), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))) do BBEcId2EcEntityAndStore($DamageSource,$DamageSourceEntity); FireTriggerStatus($MainStatus); TriggerSkills(SkillId=13910,$DamageSourceEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 25320 [Bladegale Conflux] dur -1: **OnDoHit**: if AND(DamageSource, SkillActiveByEcIdKey($DamageSkill), SkillElementTypeByEcIdKey(100,$DamageSkill), NOT(SameFaction($HitTargetEntity,$MainEntity)), Rate(Rate=0.5)) do TriggerStatuss(StatusId=24720,StatusId=24720,StatusId=24720,$MainEntity,$HitTargetEntity,$MainStatus)
- 25321 [Zephyr Cascade] dur -1: **OnDoDamage**: if AND(DamageSkillGameplayTag, NOT(SkillClassIdByEcIdKey(14010,$DamageSkill)), NOT(SkillClassIdByEcIdKey(14013,$DamageSkill))) do BBEcId2EcEntityAndStore($DamageHit,$DamageHitEntity); BBEcId2EcEntityAndStore($DamageTarget,$DamageTargetEntity); CollectionEntitiesByFaction2Battle(AND(NOT(SameFaction($SourceEntity,$MainEntity)), Range($DamageHitEntity,$MainEntity), NOT(EntityKeyEqualsEntity($DamageTargetEntity,$MainEntity)), IsSkillTargetByClassId($SourceEntity,$MainEntity,SkillEntityClassId=14010), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=71))),$MainEntity,$Entities); SortEntitiesByRandom($Entities,$Entities); ForeachEntities(BBEcId2EcEntityAndStore($DamageSkill,$DamageSkillEntity),TriggerSkillWithCustomDamageByStatusWithSourceInfoAndSkillProps(SkillId=14010,$SourceEntity,$MainEntity,$DamageEntity,$DamageRealValue,$DamageSkillEntity),TriggerSkills(SkillId=14013,$DamageTargetEntity,$MainEntity,$DamageEntity,$DamageFactor),$Entities)
- 25322 [Nethercrown] dur -1: **OnStatusSelfInit**: do NewIntInBB($RoundLeft,7); NewIntInBB($PreAdvanced) / **OnRoundStart**: if AND(BBIntEqual($PreAdvanced), EntityHasAnyStatusByEntityKey(25344,$MainEntity)) do BBSubConstIntAndStore($RoundLeft,3,$RoundLeft); NewIntInBB($PreAdvanced) / **OnRoundStart**: if AND(NOT(EntityHasAnyStatusByEntityKey(24721,$MainEntity)), BBIntGreater($RoundLeft)) do BBSubConstIntAndStore($RoundLeft,$RoundLeft) / **OnRoundStart**: if AND(NOT(EntityHasAnyStatusByEntityKey(24721,$MainEntity)), BBIntEqual($RoundLeft)) do TriggerStatuss(StatusId=24721,StatusId=24727,$MainEntity,$MainEntity,$MainStatus); NewIntInBB($RoundLeft,7) / **OnRoleDie**: if AND(NOT(EntityHasAnyStatusByEntityKey(24721,$MainEntity)), BBIntGreater($RoundLeft), EntityKeyEqualsEntity($MainEntity,$KillerEntity)) do BBSubConstIntAndStore($RoundLeft,$RoundLeft) / **OnRoleDie**: if AND(NOT(EntityHasAnyStatusByEntityKey(24721,$MainEntity)), BBIntEqual($RoundLeft), EntityKeyEqualsEntity($MainEntity,$KillerEntity)) do TriggerStatuss(StatusId=24721,StatusId=24727,$MainEntity,$MainEntity,$MainStatus); NewIntInBB($RoundLeft,7) / **OnStatusEnd**: if ChangedStatusClassId(StatusClassId=24721) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24727))
- 25323 [Abyssal Shadowmark] dur -1: **OnDoDamage**: if AND(SkillElementTypeByEcIdKey(104,$DamageSkill), RandomJudge(Rate=0.7), SkillActiveByEcIdKey($DamageSkill)) do BBEcId2EcEntityAndStore($DamageTarget,$damageTargetEntity); NewIntInBB($stackCount); ChangeStatusStack($damageTargetEntity,IteratingAgentStatusClassId(StatusClassId=24722),CreateStatusClassId=24722,$stackCount) / **OnDoDamage**: if EntityStatusStackCountByEcIdKey(24722,2,$DamageTarget) do BBEcId2EcEntityAndStore($DamageTarget,$damageTargetEntity); NewIntInBB($stackCount,-2); ChangeStatusStack($damageTargetEntity,IteratingAgentStatusClassId(StatusClassId=24722),$stackCount); TriggerSkills(SkillId=14020,$MainEntity,$damageTargetEntity,$DamageEntity,$DamageFactor)
- 25324 [Soulrend Detonation] dur -1: **OnStatusSelfInit**: do NewIntInBB($AbsorbedCount) / **OnDoDamageProcess**: if AND(SkillElementTypeByEcIdKey($DamageSkill), NOT(SkillClassIdByEcIdKey(14030,$DamageSkill)), SkillOverrideParentActiveByEcId($DamageSkill), NOT(SameFactionByEcIdKey($DamageTarget,$MainEntity)), BBLongLess($DamageProcessValue)) do BBEcId2EcEntityAndStore($DamageTarget,$DamageTargetEntity); TriggerStatuss(StatusId=24723,$MainEntity,$DamageTargetEntity,$MainStatus)
- 25336 [不灭契约] dur -1: **OnStatusSelfInit**: do NewIntInBB($HasTriggered) / **OnMySummonDamageProcess**: if AND(EntityIdGameplayTag($DamageTarget,Type=2), WillDamageBeFatal($DamageProcessValue,$DamageTarget), BBIntLess($HasTriggered), SameFactionByEcIdKey($DamageTarget,$MainEntity), EntityCharacterTypeByEcIdKey($DamageTarget,CharacterTypes=3)) do PreventFatalDamage($DamageProcessValue,$DamageTarget,$DamageProcessValue); BBEcId2EcEntityAndStore($DamageTarget,$DamageTargetEntity); TriggerSkills(SkillId=14150,$DamageTargetEntity,$DamageTargetEntity,$DamageEntity,$DamageFactor); NewIntInBB($HasTriggered) / **OnSummon**: if AND(CheckMasterEntity($MainEntity,$SummonEntity), EntityGameplayTag($SummonEntity,Type=2), EntityCharacterTypeByEntityKey($SummonEntity,CharacterTypes=3)) do TriggerStatuss(StatusId=24838,$MainEntity,$SummonEntity,$MainStatus)
- 25337 [灵契协同] dur -1: **OnSummon**: if AND(CheckMasterEntity($MainEntity,$SummonEntity)) do GetMasterEntityAndStore($SummonEntity,$MasterEntity); TriggerStatuss(StatusId=24835,$MasterEntity,$SummonEntity,$MainStatus)
- 25338 [苦痛震颤] dur -1: **OnDoDamage**: if AND(DamageSource, DamageResultType($DamageEntity), DamageResultValueTypeCompare($DamageEntity), SkillOverrideParentActiveByEcId($DamageSkill), SkillElementTypeByEcIdKey(104,$DamageSkill), NOT(SameFaction($HitTargetEntity,$MainEntity))) do TriggerSkills(SkillId=14170,$MainEntity,$HitTargetEntity,$DamageEntity,$DamageFactor)
- 25339 [衡转秘仪] dur -1: **OnDoDamage**: if AND(DamageResultType($DamageEntity), SkillInfoSortTypeByEcIdKey($DamageSkill), SkillActiveByEcIdKey($DamageSkill)) do NewIntInBB($One); BBEcId2EcEntityAndStore($DamageTarget,$DamageTargetEntity); ChangeStatusStack($DamageTargetEntity,StatusClassId(StatusClassId=24829),CreateStatusClassId=24829,$One); ChangeStatusStack($MainEntity,StatusClassId(StatusClassId=24830),CreateStatusClassId=24830,$One) / **OnCustomHitProps**: if AND(SkillInfoSortTypeByEcIdKey($DamageSkill), SkillActiveByEcIdKey($DamageSkill)) do MergePropsToCustomPropsCfg($MainEntity,$MainStatus,$HitCustomProps,$ScaleCount)
- 25341 [永夜枢机] dur -1: **OnStatusSelfInit**: do CounterReset($Mf6Threshold,ResetValue=15); CollectionEntitiesByFaction2Battle(AND(NOT(SameFaction($MainEntity,$SourceEntity)), Range($SourceEntity,$MainEntity), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))),$MainEntity,$Entities); CountStatusesInEntities($Entities,AND(EntityGameplayTag($IteratingAgentStatusEntity), StatusSourceEqualsEntity($IteratingAgentStatusEntity,$MainEntity)),$RangeStatusCount); BBSubIntAndStore($RangeStatusCount,$Mf6Threshold,$Mf6CountOver); InvokeSubFlows(BBIntEqual($RangeStatusCount),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24832)),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24833)),AND(BBIntGreaterEqual($RangeStatusCount), BBIntLessEqual($Mf6CountOver)),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24833)),AND(BBIntGreaterEqual($RangeStatusCount), BBIntLessEqual($Mf6CountOver), NOT(EntityHasAnyStatusByEntityKey(24832,$MainEntity))),TriggerStatuss(StatusId=24832,$MainEntity,$MainEntity,$MainStatus),BBIntGreater($Mf6CountOver),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24832)),AND(BBIntGreater($Mf6CountOver), NOT(EntityHasAnyStatusByEntityKey(24833,$MainEntity))),TriggerStatuss(StatusId=24833,$MainEntity,$MainEntity,$MainStatus)) / **OnAnyAgentStatusChanged**: if AND(NOT(SameFaction($ChangedStatusOwnerEntity,$MainEntity)), Range($MainEntity,$ChangedStatusOwnerEntity), EntityGameplayTag($ChangedStatusEntity), StatusSourceEqualsEntity($ChangedStatusEntity,$MainEntity), OR(BBIntEqual($StatusChangeKind), BBIntEqual($StatusChangeKind,2))) do CollectionEntitiesByFaction2Battle(AND(NOT(SameFaction($MainEntity,$SourceEntity)), Range($SourceEntity,$MainEntity), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))),$MainEntity,$Entities); CountStatusesInEntities($Entities,AND(EntityGameplayTag($IteratingAgentStatusEntity), StatusSourceEqualsEntity($IteratingAgentStatusEntity,$MainEntity)),$RangeStatusCount); BBSubIntAndStore($RangeStatusCount,$Mf6Threshold,$Mf6CountOver); InvokeSubFlows(BBIntEqual($RangeStatusCount),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24832)),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24833)),AND(BBIntGreaterEqual($RangeStatusCount), BBIntLessEqual($Mf6CountOver)),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24833)),AND(BBIntGreaterEqual($RangeStatusCount), BBIntLessEqual($Mf6CountOver), NOT(EntityHasAnyStatusByEntityKey(24832,$MainEntity))),TriggerStatuss(StatusId=24832,$MainEntity,$MainEntity,$MainStatus),BBIntGreater($Mf6CountOver),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24832)),TriggerStatuss(StatusId=24833,$MainEntity,$MainEntity,$MainStatus)) / **OnEntityGridPosChanged**: if OR(EntityKeyEqualsEntity($MovedEntity,$MainEntity), AND(NOT(SameFaction($MovedEntity,$MainEntity)), EntityMoveRangeAffected($MainEntity,$MovedEntity))) do CollectionEntitiesByFaction2Battle(AND(NOT(SameFaction($MainEntity,$SourceEntity)), Range($SourceEntity,$MainEntity), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))),$MainEntity,$Entities); CountStatusesInEntities($Entities,AND(EntityGameplayTag($IteratingAgentStatusEntity), StatusSourceEqualsEntity($IteratingAgentStatusEntity,$MainEntity)),$RangeStatusCount); BBSubIntAndStore($RangeStatusCount,$Mf6Threshold,$Mf6CountOver); InvokeSubFlows(BBIntEqual($RangeStatusCount),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24832)),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24833)),AND(BBIntGreaterEqual($RangeStatusCount), BBIntLessEqual($Mf6CountOver)),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24833)),AND(BBIntGreaterEqual($RangeStatusCount), BBIntLessEqual($Mf6CountOver), NOT(EntityHasAnyStatusByEntityKey(24832,$MainEntity))),TriggerStatuss(StatusId=24832,$MainEntity,$MainEntity,$MainStatus),BBIntGreater($Mf6CountOver),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24832)),AND(BBIntGreater($Mf6CountOver), NOT(EntityHasAnyStatusByEntityKey(24833,$MainEntity))),TriggerStatuss(StatusId=24833,$MainEntity,$MainEntity,$MainStatus)) / **OnRoleDie**: if NOT(SameFaction($DieEntity,$MainEntity)) do CollectionEntitiesByFaction2Battle(AND(NOT(SameFaction($MainEntity,$SourceEntity)), Range($SourceEntity,$MainEntity), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))),$MainEntity,$Entities); CountStatusesInEntities($Entities,AND(EntityGameplayTag($IteratingAgentStatusEntity), StatusSourceEqualsEntity($IteratingAgentStatusEntity,$MainEntity)),$RangeStatusCount); BBSubIntAndStore($RangeStatusCount,$Mf6Threshold,$Mf6CountOver); InvokeSubFlows(BBIntEqual($RangeStatusCount),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24832)),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24833)),AND(BBIntGreaterEqual($RangeStatusCount), BBIntLessEqual($Mf6CountOver)),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24833)),AND(BBIntGreaterEqual($RangeStatusCount), BBIntLessEqual($Mf6CountOver), NOT(EntityHasAnyStatusByEntityKey(24832,$MainEntity))),TriggerStatuss(StatusId=24832,$MainEntity,$MainEntity,$MainStatus),BBIntGreater($Mf6CountOver),RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24832)),AND(BBIntGreater($Mf6CountOver), NOT(EntityHasAnyStatusByEntityKey(24833,$MainEntity))),TriggerStatuss(StatusId=24833,$MainEntity,$MainEntity,$MainStatus))
- 25343 [驭风守势] dur -1: **OnAgentStatusStackChange**: if AND(BBIntLess($ChangedStatusStackDelta), EntityGameplayTag($ChangedStatusEntity)) do TriggerStatuss(StatusId=24842,$MainEntity,$MainEntity,$MainStatus)
- 25344 [Nethercrown, 死魂共鸣] dur -1: **OnStatusStart**: if ChangedStatusClassId(StatusClassId=24721) do NewIntInBB($StackDelta,4); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24843),CreateStatusClassId=24843,$StackDelta)
- 25345 [历战续行] dur -1: **OnStatusSelfInit**: do NewIntInBB($EffectiveDamageHitsIndex) / **OnRoundStart**: do BlackboardEcIdListGroupClear($EffectiveDamageHits) / **OnDoDamage**: if AND(DamageSource, SkillOverrideParentActiveByEcId($DamageSkill), NOT(SameFaction($HitTargetEntity,$MainEntity)), DamageResultType($DamageEntity), OR(BBLongLess($DamageRealValue), DamageShieldValueGreaterThanZero($DamageShieldValue)), NOT(BBEcIdListContainsAtIndex($EffectiveDamageHits,$EffectiveDamageHitsIndex,$DamageHit))) do BlackboardEcIdListAddUniqueAtIndex($EffectiveDamageHits,$EffectiveDamageHitsIndex,$DamageHit); TriggerSkills(SkillId=14250,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor); TriggerStatuss(StatusId=24863,$MainEntity,$MainEntity,$MainStatus)
- 25346 [砺刃淬火] dur -1: **OnDoDamage**: if AND(SkillOverrideParentInfoSortTypeByEcId($DamageSkill), SkillOverrideParentActiveByEcId($DamageSkill), SkillElementTypeByEcIdKey(102,$DamageSkill), NOT(SameFactionByEcIdKey($DamageTarget,$MainEntity))) do BBEcId2EcEntityAndStore($DamageTarget,$DamageTargetEntity); TriggerStatuss(StatusId=24234,BasePercent=0.3,$MainEntity,$DamageTargetEntity,$MainStatus)
- 25347 [剑势积蕴] dur -1: **OnSkillStart**: if AND(SkillActiveByEntityKey($StartSkill), NOT(EntityHasAnyStatusByEntityKey(24846,$MainEntity))) do TriggerStatuss(StatusId=24845,$MainEntity,$MainEntity,$MainStatus)
- 25348 [守御之甲] dur -1: **OnStatusStart**: if AND(ChangedStatusClassId(StatusClassId=24847), NOT(EntityHasAnyStatusByEntityKey(24848,$MainEntity))) do TriggerStatuss(StatusId=24848,$MainEntity,$MainEntity,$MainStatus) / **OnStatusEnd**: if ChangedStatusClassId(StatusClassId=24847) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24848)) / **OnStatusSelfInit**: do NewIntInBB($FirstRoundDone); NewIntInBB($Hp30Done); NewIntInBB($StackBefore); InvokeSubFlows(AND(BBIntEqual($Hp30Done), EntityHpPercentByEntityKey(0.5,4,$MainEntity), EntityHpPercentByEntityKey(2,$MainEntity), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))),NewIntInBB($StackDelta,4),ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24847),CreateStatusClassId=24847,$StackDelta),InvokeSubFlows(EntityHasAnyStatusByEntityKey(24847,$MainEntity),NewIntInBB($Hp30Done)),AND(EntityHasAnyStatusByEntityKey(24847,$MainEntity), NOT(EntityHasAnyStatusByEntityKey(24848,$MainEntity))),TriggerStatuss(StatusId=24848,$MainEntity,$MainEntity,$MainStatus)) / **OnDamageProcess**: do NewIntInBB($StackBefore); GetStatusStackCount($MainEntity,$StackBefore,StatusId=24847) / **OnRoundStart**: if BBIntEqual($FirstRoundDone) do NewIntInBB($FirstRoundDone); NewIntInBB($StackDelta,4); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24847),CreateStatusClassId=24847,$StackDelta) / **OnHpPercentChanged**: if AND(BBIntEqual($Hp30Done), EntityHpPercentByEntityKey(0.5,4,$MainEntity), EntityHpPercentByEntityKey(2,$MainEntity), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3))) do NewIntInBB($StackDelta,4); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24847),CreateStatusClassId=24847,$StackDelta); InvokeSubFlows(EntityHasAnyStatusByEntityKey(24847,$MainEntity),NewIntInBB($Hp30Done)) / **OnBeDamage**: if AND(BBIntGreater($StackBefore), SkillOverrideParentActiveByEcId($DamageSkill), DamageResultType($DamageEntity)) do NewIntInBB($StackDelta,-1); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24847),$StackDelta)
- 25352 [风裂之痕] dur -1: **OnDoDamage**: if AND(SkillOverrideParentActiveByEcId($DamageSkill), SkillElementTypeByEcIdKey(100,$DamageSkill), NOT(SkillOverrideParentInfoSortTypeByEcId($DamageSkill))) do BBEcId2EcEntityAndStore($DamageTarget,$TearTarget); TriggerStatuss(StatusId=24872,BasePercent=0.25,$MainEntity,$TearTarget,$MainStatus) / **OnDoDamage**: if AND(SkillOverrideParentActiveByEcId($DamageSkill), SkillElementTypeByEcIdKey(100,$DamageSkill), SkillOverrideParentInfoSortTypeByEcId($DamageSkill)) do BBEcId2EcEntityAndStore($DamageTarget,$TearTarget); TriggerStatuss(StatusId=24872,BasePercent=0.5,$MainEntity,$TearTarget,$MainStatus) / **OnApplyStatus**: if EntityGameplayTag($AppliedStatusEntity) do ActiveTriggerStatus($AppliedStatusEntity)
- 25354 [浮光之护] dur -1: **OnStatusSelfInit**: do NewLongInBB($25354LostHpAccum) / **OnBeDamage**: if BBLongLess($DamageRealValue) do BlackboardABSLongAndStore($DamageRealValue,$25354DamageAbs); BBAddLongAndStore($25354LostHpAccum,$25354DamageAbs,$25354LostHpAccum); GetEntityPropAndStore($MainEntity,PropType=3,ScalePercent=3000,$25354LostHpThreshold); NewLongInBB($25354OneLong); BBSubLongAndStore($25354LostHpAccum,$25354OneLong,$25354LostHpAccumMinusOne); BBDivLongAndStore($25354LostHpAccumMinusOne,$25354LostHpThreshold,$25354ShieldCountLong); BBCastLongToIntAndStore($25354ShieldCountLong,$25354ShieldCount); BBMultiLongAndStore($25354ShieldCountLong,$25354LostHpThreshold,$25354ShieldDeduct); InvokeSubFlows(BBIntGreater($25354ShieldCount),RepeatTriggerStatus($25354ShieldCount,StatusId=24875),TriggerStatuss(StatusId=24230,$MainEntity,$MainEntity,$MainStatus),BBSubLongAndStore($25354LostHpAccum,$25354ShieldDeduct,$25354LostHpAccum)) / **OnStatusEnd**: if AND(ChangedStatusClassId(StatusClassId=24875), NOT(EntityHasAnyStatusByEntityKey(24875,$MainEntity))) do RemoveStatusCfg($MainEntity,AND(IteratingAgentStatusClassId(StatusClassId=24230), SkillEntityIsStatusParent($IteratingAgentStatusEntity,$MainStatus)))
- 25355 [冰封之心] dur -1: **OnSkillStart**: if AND(SkillActiveByEntityKey($StartSkill), NOT(EntityHasAnyStatusByEntityKey(24877,$MainEntity))) do NewIntInBB($AddStackCount); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24876),CreateStatusClassId=24876,$AddStackCount) / **OnRoundEnd**: if AND(NOT(EntityHasAnyStatusByEntityKey(24877,$MainEntity)), EntityStatusStackCountByEntityKey(24876,12,$MainEntity)) do GetStatusStackCount($MainEntity,$ChangeStackCount,StatusId=24876); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24876),$ChangeStackCount); TriggerStatuss(StatusId=24877,$MainEntity,$MainEntity,$MainStatus) / **OnRoundStart**: if AND(EntityHasAnyStatusByEntityKey(24877,$MainEntity), ActiveSkillCdReadyByEntityKey($MainEntity)) do RemoveStatusCfg($MainEntity,IteratingAgentStatusClassId(StatusClassId=24877)) / **OnStatusEnd**: if ChangedStatusClassId(StatusClassId=24877) do TriggerSkills(SkillId=14360,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 25356 [圣光循环] dur -1: **OnAgentStatusStackChange**: if AND(ChangedStatusClassId(StatusClassId=24031), BBIntLess($ChangedStatusStackDelta), BBIntLessEqual($ChangedStatusStackCount,10)) do TriggerStatuss(StatusId=24031,StatusId=24031,$MainEntity,$MainEntity,$MainStatus)
- 25357 [凛冬回响] dur -1: **OnAfterBeDamage**: if AND(DamageResultType($DamageEntity), OR(SkillOverrideParentActiveByEcId($DamageSkill), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill)), NOT(EntityHasActionTypeByEntityKey($MainEntity,ActionType=3)), OR(AND(EntityHasAnyStatusByEcIdKey(24266,$DamageSource)), AND(NOT(EntityHasAnyStatusByEcIdKey(24266,$DamageSource)), Rate(Rate=0.25)))) do TriggerSkills(SkillId=14430,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 25358 [寒水相济] dur -1: **OnAfterBeDamage**: if AND(DamageResultType($DamageEntity), OR(SkillOverrideParentActiveByEcId($DamageSkill), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill)), EntityHasAnyStatusByEcIdKey(24266,$DamageSource)) do TriggerStatuss(StatusId=24905,BasePercent=0.7,$MainEntity,$MainEntity,$MainStatus) / **OnAfterBeDamage**: if AND(DamageResultType($DamageEntity), OR(SkillOverrideParentActiveByEcId($DamageSkill), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill)), NOT(EntityHasAnyStatusByEcIdKey(24266,$DamageSource))) do BBEcId2EcEntityAndStore($DamageSource,$DamageSourceEntity); TriggerStatuss(StatusId=24266,$MainEntity,$DamageSourceEntity,$MainStatus)
- 25359 [凝时之刃] dur -1: **OnStatusSelfInit**: do NewIntInBB($CdScaleValue,12000); NewIntInBB($MaxSlotIndex,3); BlackboardIntListSetAtIndex($SlotCd,$MaxSlotIndex) / **OnRoundStart**: do BlackboardIntListAddAllAndStore($SlotCd); BlackboardEcIdListGroupClear($HitTargetsPerSlot) / **OnSkillStart**: if AND(SkillActiveByEntityKey($StartSkill), EntityKeyEqualsEntity($SkillTriggerAgent,$MainEntity)) do GetSkillSlotAndStore($StartSkill,$CurSkillSlot); NewIntInBB($ZeroConst); GetSkillCDAndStore($StartSkill,$MainEntity,$MaxCD); BlackboardIntListGetAndStore($SlotCd,$CurSkillSlot,$RawCd); BBClampIntAndStore($RawCd,$ZeroConst,$MaxCD,$RawCd); BBSubConstIntAndStore($RawCd,$CdRounds); BBClampIntAndStore($CdRounds,$ZeroConst,$MaxCdRounds,$CdRounds); BlackboardIntListSetAtIndex($SlotCd,$CurSkillSlot); BBMultiIntAndStore($CdRounds,$CdScaleValue,$RawScale); NewIntInBB($MinRawScale,-10000); BBClampIntAndStore($RawScale,$MinRawScale,$MaxRawScale,$RawScale); BlackboardIntListSetAtIndexFromBB($SlotRawScale,$CurSkillSlot,$RawScale) / **OnDoDamage**: if AND(SkillOverrideParentActiveByEcId($DamageSkill), SkillElementTypeByEcIdKey($DamageSkill), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill), NOT(SameFactionByEcIdKey($DamageTarget,$MainEntity))) do NewIntInBB($CastSkillSlot,-1); BBEcId2EcEntityAndStore($DamageSkill,$DamageSkillEntity); GetSkillSlotAndStore($DamageSkillEntity,$CastSkillSlot) / **OnDoDamage**: if AND(SkillOverrideParentActiveByEcId($DamageSkill), SkillElementTypeByEcIdKey($DamageSkill), DamageSkillCanTriggerStatus($MainStatus,$DamageSkill), NOT(SameFactionByEcIdKey($DamageTarget,$MainEntity)), NOT(BBEcIdListContainsAtIndex($HitTargetsPerSlot,$CastSkillSlot,$DamageTarget)), BBIntGreaterEqual($CastSkillSlot)) do BlackboardEcIdListAddUniqueAtIndex($HitTargetsPerSlot,$CastSkillSlot,$DamageTarget); BBEcId2EcEntityAndStore($DamageTarget,$ExtraDamageTarget); TriggerSkills(SkillId=14440,$MainEntity,$ExtraDamageTarget,$DamageEntity,$DamageFactor) / **OnDoDamageProcess**: if SkillClassIdByEcIdKey(14440,$DamageSkill) do BlackboardIntListGetAndStore($SlotRawScale,$CastSkillSlot,$RawScaleRuntime) / **OnDoDamageProcess**: if SkillClassIdByEcIdKey(14440,$DamageSkill) do DamageScaleByScale($DamageProcessValue,$BaseScaleKey,$DamageProcessValue,$DeltaDamage,$RawScaleRuntime)
- 25360 [Little Red Hood] dur -1: **OnDamageProcess**: if AND(WillDamageBeFatalByHpPercent($DamageProcessValue,$DamageTarget,KeepHpPercent=6000), NOT(EntityHasAnyStatusByEntityKey(24880,$MainEntity)), CounterLessEqual($StageCounter)) do PreventFatalDamageByHpPercent($DamageProcessValue,$DamageTarget,$DamageProcessValue,KeepHpPercent=6000); TriggerStatuss(StatusId=24880,$MainEntity,$MainEntity,$MainStatus); CounterAdd($StageCounter); CollectionEntitiesByFaction2Battle(AND(EntityCharacterType(CharacterTypes=4), SameFaction($SourceEntity,$MainEntity)),$MainEntity,$HunterTargets); ForeachEntities(TriggerStatuss(StatusId=24883,$SourceEntity,$MainEntity,$MainStatus),$HunterTargets,ForeachCount=-1) / **OnDamageProcess**: if AND(WillDamageBeFatalByHpPercent($DamageProcessValue,$DamageTarget,KeepHpPercent=3000), NOT(EntityHasAnyStatusByEntityKey(24881,$MainEntity)), CounterLessEqual($StageCounter)) do PreventFatalDamageByHpPercent($DamageProcessValue,$DamageTarget,$DamageProcessValue,KeepHpPercent=3000); TriggerStatuss(StatusId=24881,$MainEntity,$MainEntity,$MainStatus); CounterAdd($StageCounter); CollectionEntitiesByFaction2Battle(AND(EntityCharacterType(CharacterTypes=4), SameFaction($SourceEntity,$MainEntity)),$MainEntity,$HunterTargets); ForeachEntities(TriggerStatuss(StatusId=24883,$SourceEntity,$MainEntity,$MainStatus),$HunterTargets,ForeachCount=-1) / **OnDamageProcess**: if AND(WillDamageBeFatal($DamageProcessValue,$DamageTarget), NOT(EntityHasAnyStatusByEntityKey(24882,$MainEntity)), CounterLessEqual($StageCounter,2)) do PreventFatalDamage($DamageProcessValue,$DamageTarget,$DamageProcessValue); NewBoolInBB($PendingFatalCure); TriggerStatuss(StatusId=24882,$MainEntity,$MainEntity,$MainStatus); CounterAdd($StageCounter); CollectionEntitiesByFaction2Battle(AND(EntityCharacterType(CharacterTypes=4), SameFaction($SourceEntity,$MainEntity)),$MainEntity,$HunterTargets); ForeachEntities(TriggerStatuss(StatusId=24883,$SourceEntity,$MainEntity,$MainStatus),$HunterTargets,ForeachCount=-1) / **OnBeDamage**: if BBBoolEqual($PendingFatalCure) do NewBoolInBB($PendingFatalCure); TriggerSkills(SkillId=68620,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 25366 [守护圣徽] dur -1: **OnRoundStart**: do TriggerSkills(SkillId=14450,$MainEntity,$MainEntity,$DamageEntity,$DamageFactor)
- 25370 [电击使] dur -1: **OnDoDamage**: if AND(SkillActiveByEcIdKey($DamageSkill), EntityHpPercentByEcIdKey(0.5,4,$DamageTarget), NOT(SkillEntityIdClassId($DamageSkill,SkillClassId=68830)), NOT(SameFactionByEcIdKey($DamageTarget,$MainEntity))) do BBEcId2EcEntityAndStore($DamageTarget,$DamageTargetEntity); TriggerSkills(SkillId=68830,$MainEntity,$DamageTargetEntity,$DamageEntity,$DamageFactor)
- 25371 [风纪委员] dur -1: **OnCustomDamageProps**: if AND(EntityHasAnyStatusByEcIdKey(24938,$DamageSource), NOT(SameFactionByEcIdKey($DamageSource,$MainEntity))) do MergePropsToCustomPropsCfg($MainEntity,$MainStatus,$DamageCustomProps,$ScaleCount)
- 60800 [gear skill Tidebreak] dur -1: **OnApplyTermStatusComplete**: if EntityKeyEqualsEntity($AppliedTermStatusEntity,$MainStatus) do BBNewDoubleByReplacePropAndStore($BaseRate,5001); BBToBBDoubleAndStore($BaseRate,$Rate); NewDoubleInBB($RateDelta); NewIntInBB($IsHpLow) / **OnBeDamage**: if AND(EntityHpPercentByEcIdKey(0.30000001192092896,3,$DamageTarget), BBIntEqual($IsHpLow)) do BBAddConstDoubleAndStore($RateDelta,$RateFactor); BBMultiDoubleAndStore($BaseRate,$RateFactor,$Rate); NewIntInBB($IsHpLow) / **OnBeDamage**: if AND(EntityHpPercentByEcIdKey(0.30000001192092896,2,$DamageTarget), BBIntEqual($IsHpLow)) do BBToBBDoubleAndStore($BaseRate,$Rate); NewIntInBB($IsHpLow) / **OnRoundEnd**: if RateWithBlackboard($Rate) do TriggerStatuss(StatusId=60801,$MainEntity,$MainEntity,$MainStatus)
- 60820 [gear skill Keen Edge] dur -1: **OnApplyTermStatusComplete**: if EntityKeyEqualsEntity($AppliedTermStatusEntity,$MainStatus) do BBNewDoubleByReplacePropAndStore($Rate,5001) / **OnAISkillExtraRelease**: if AND(SkillInfoTagByEntityKey(22,$AISkillExtraReleaseSkill), RateWithBlackboard($Rate)) do TriggerStatuss(StatusId=60821,$MainEntity,$MainEntity,$MainStatus)
- 60830 [gear skill Counterblade] dur -1: **OnApplyTermStatusComplete**: if EntityKeyEqualsEntity($AppliedTermStatusEntity,$MainStatus) do BBNewIntByReplacePropAndStore($MaxInvokeCount,5001); BBToBBIntAndStore($MaxInvokeCount,$InvokeCount); NewIntInBB($RoundCount,2) / **OnBeDamage**: if AND(DamageType, BBIntGreater($InvokeCount), SkillActiveByEcIdKey($DamageSkill)) do BBSubConstIntAndStore($InvokeCount,$InvokeCount); BBEcId2EcEntityAndStore($DamageSource,$DamageSourceEntity); TriggerSkills(SkillId=60831,$MainEntity,$DamageSourceEntity,$Position,$DamageFactor) / **OnRoundStart**: if BBIntEqual($RoundCount) do BBToBBIntAndStore($MaxInvokeCount,$InvokeCount); NewIntInBB($RoundCount,2) / **OnRoundStart**: if BBIntGreater($RoundCount) do BBSubConstIntAndStore($RoundCount,$RoundCount)
- 60850 [gear skill Unstoppable] dur -1: **OnKill**: if AND(StatusCanTrigger($MainStatus), NOT(EntityCharacterTypeByEntityKey($KillTarget,CharacterTypes=6,CharacterTypes=9)), NOT(SameFaction($KillTarget,$MainEntity))) do TriggerStatuss(StatusId=60851,$MainEntity,$MainEntity,$MainStatus)
- 60890 [gear skill Bloodburn] dur -1: **OnApplyTermStatusComplete**: if EntityKeyEqualsEntity($AppliedTermStatusEntity,$MainStatus) do BBNewDoubleByReplacePropAndStore($Rate,5001); BBNewIntByReplacePropAndStore($MaxInvokerCount,5002); BBToBBIntAndStore($MaxInvokerCount,$InvokerCount) / **OnDoDamage**: if AND(SkillActiveByEcIdKey($DamageSkill), EntityHpPercentByEcIdKey(0.5,4,$DamageTarget), RateWithBlackboard($Rate), BBIntGreater($InvokerCount), NOT(SkillClassIdByEcIdKey(60891,$DamageSkill))) do BBEcId2EcEntityAndStore($DamageTarget,$DamageTargetEntity); TriggerSkills(SkillId=60891,$MainEntity,$DamageTargetEntity,$DamageEntity,$DamageFactor); BBSubConstIntAndStore($InvokerCount,$InvokerCount) / **OnRoundStart**: do BBToBBIntAndStore($MaxInvokerCount,$InvokerCount)
- 60970 [gear skill 厄运诅咒] dur -1: **OnApplyTermStatusComplete**: if EntityKeyEqualsEntity($AppliedTermStatusEntity,$MainStatus) do BBNewDoubleByReplacePropAndStore($TriggerRate,5001) / **OnStatusStart**: if AND(NOT(ChangedStatusClassId(StatusClassId=60974)), OR(ChangedStatusType(StatusType=2), ChangedStatusType(StatusType=3)), RateWithBlackboard($TriggerRate)) do GetStatusSourceEntityAndStore($ChangedStatusEntity,$SourceActorEntity); TriggerStatuss(StatusId=60974,$MainEntity,$SourceActorEntity,$MainStatus) / **OnAgentStatusStackChange**: if AND(NOT(ChangedStatusClassId(StatusClassId=60974)), OR(ChangedStatusType(StatusType=2), ChangedStatusType(StatusType=3)), BBIntGreater($ChangedStatusStackFrom), BBIntGreater($ChangedStatusStackDelta), RateWithBlackboard($TriggerRate)) do GetStatusLastStackSourceEntityAndStore($ChangedStatusEntity,$SourceActorEntity); TriggerStatuss(StatusId=60974,$MainEntity,$SourceActorEntity,$MainStatus)
- 61000 [gear skill Unstoppable] dur -1: **OnKill**: if AND(StatusCanTrigger($MainStatus), NOT(EntityCharacterTypeByEntityKey($KillTarget,CharacterTypes=6,CharacterTypes=9)), NOT(SameFaction($KillTarget,$MainEntity))) do TriggerStatuss(StatusId=61001,$MainEntity,$MainEntity,$MainStatus)
- 144201 [盾卫列阵] dur -1: **OnStatusSelfInit**: do RemoveStatusPropCfg($MainEntity,$MainStatus); AddStatusPropCfg($MainEntity,$MainStatus) / **OnStatusStackChange**: do RemoveStatusPropCfg($MainEntity,$MainStatus); AddStatusPropCfg($MainEntity,$MainStatus) / **OnStatusEnd**: do RemoveStatusPropCfg($MainEntity,$ChangedStatusEntity)

## Appendix C: FightSkillLogic scripts

Format: `entity [users] dur: event: if condition do actions`. `$name` = blackboard variable. Class names are shortened (`FightHandleCfg`, `Filter`, `TriggerCfg` removed); argument lists are partial. Full tree: decode the entity with `layout.py` against the current entity file.

- 13640 (in rules) [Dual Rejuvenation] dur None: **OnDoHit**: do CollectionEntitiesByFaction2Battle(AND(Range($SourceEntity,$MainEntity), IsSkillTarget($SourceEntity,$MainEntity,$MainSkill)),$MainEntity,$Entities); SortEntitiesByHpPercent($Entities,$SortedEntities); ForeachEntities(TriggerSkillBySkill(SkillEntityClassId=13643,$SourceEntity,$MainEntity),$SortedEntities,ForeachCount=2)
- 13730 (in rules) [Ashfall Inferno] dur None: **OnDoHitTransient**: do CollectionEntitiesByRoleRoot(AND(EntityClassId($MainEntity,ClassId=3051), SameFaction($SourceEntity,$MainEntity), Range($HitTargetEntity,$MainEntity)),CharacterType=6,$MainEntity,$Entities); BlackboardReadEcIdArrayCountAndStorage($Entities,$DamageScaleCount); DamageScaleByScale($HitTransientDamage,$BaseScaleKey,500,$HitTransientDamage,$DeltaDamage,$DamageScaleCount)
- 13740 (in rules) [Emberfall Inferno] dur None: **OnDoHit**: do CollectionEntitiesByRoleRoot(AND(SameFaction($SourceEntity,$MainEntity), EntityClassId($MainEntity,ClassId=3051), Range($SkillHitEntity,$MainEntity)),CharacterType=6,$MainEntity,$Entities); ForeachEntities(TriggerSkillBySkill(SkillEntityClassId=13745,$SourceEntity,$MainEntity),$Entities,ForeachCount=-1)
- 13820 (in rules) [Lumen Nova] dur None: **OnDoHitTransient**: do DamageScaleByScale($HitTransientDamage,$BaseScaleKey,700,$HitTransientDamage,$DeltaDamage,$ChargeCount) / **OnSkillStart**: do NewIntInBB($ChargeCount); GetStatusStackCount($MainEntity,$ChargeCount,StatusId=24031); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24031),$ChargeCount)
- 13830 (in rules) [Lucent Edge] dur None: **OnDoHitTransient**: do NewIntInBB($ChargeAdd); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24031),CreateStatusClassId=24031,$ChargeAdd)
- 13840 (in rules) [Vapor Bloom] dur None: **OnDoHitTransient**: if EntityHasAnyStatusByEntityKey(24266,$HitTargetEntity) do NewIntInBB($Storage); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24697),CreateStatusClassId=24697,$Storage)
- 13870 (in rules) [Fatal Verdict] dur None: **OnDoHitTransient**: if EntityHpPercentByEntityKey(0.30000001192092896,4,$HitTargetEntity) do NewIntInBB($ScaleCount); DamageScaleByScale($HitTransientDamage,$BaseScaleKey,5000,$HitTransientDamage,$DeltaDamage,$ScaleCount)
- 13960 (in rules) [Crimson Harvest] dur None: **OnSkillStart**: if EntityHasAnyStatusByEntityKey(24721,$MainEntity) do CounterReset($Counter) / **OnHitFinish**: if CounterGreaterEqual($Counter) do TriggerHemophagiaSkill($MainEntity,$MainSkill,$SkillHitEntity,$DamageRealValue,ScaleValue=5000,SkillId=13965)
- 13970 (in rules) [Wraith Strike] dur None: **OnDoHitTransient**: if EntityHasAnyStatusByEntityKey(24721,$MainEntity) do NewIntInBB($ScaleCount); DamageScaleByScale($HitTransientDamage,$BaseScaleKey,5000,$HitTransientDamage,$DeltaDamage,$ScaleCount)
- 14110 [刻痕追猎] dur None: **OnDoHit**: if EntityHasAnyStatusByEntityKey(24681,$SkillTargetEntity) do ChangeSkillCD($MainSkill,$MainEntity,ChangeCD=-1)
- 14170 [苦痛震颤] dur None: **OnDoHitTransient**: do CountStatusTypes($HitTargetEntity,OR(IteratingAgentStatusType(StatusType=2), IteratingAgentStatusType(StatusType=3)),MaxCount=5,$NegativeStatusCount); DamageScaleByScale($HitTransientDamage,$BaseScaleKey,2000,$HitTransientDamage,$DeltaDamage,$NegativeStatusCount)
- 14270 [灼光聚焦] dur None: **OnSkillStart**: if NOT(EntityHasAnyStatusByEntityKey(25999,$MainEntity)) do ApplyStatussBySkill(StatusId=14273,$MainSkill,$MainEntity,$MainEntity)
- 14370 [圣印斩] dur None: **OnHitFinish**: if EntityStatusStackCountByEntityKey(24031,2,$MainEntity) do NewIntInBB($ConsumeChargeDelta,-2); ChangeStatusStack($MainEntity,IteratingAgentStatusClassId(StatusClassId=24031),$ConsumeChargeDelta); ApplyStatussBySkill(StatusId=24879,$MainSkill,$MainEntity,$SkillTargetEntity)
- 14380 [凛冬怒涛] dur None: **OnDoHitTransient**: do GetStatusStackCount($HitTargetEntity,$ChillStack,StatusId=24266); BBDivConstIntAndStore($ChillStack,$TriggerCount); RepeatHandles(TriggerSkillBySkill(SkillEntityClassId=14385,$MainEntity,$HitTargetEntity),$TriggerCount,MaxCount=10)
- 14390 [霜冻之刺] dur None: **OnDoHitTransient**: if EntityStatusStackCountByEntityKey(24266,$HitTargetEntity) do GetStatusStackCount($HitTargetEntity,$ColdStackCount,StatusId=24266); BBCastIntToDoubleAndStore($ColdStackCount,$ColdFreezeRate); BBMultiConstDoubleAndStore($ColdFreezeRate,0.075,$ColdFreezeRate); TriggerSkillByBasePercent(SkillEntityClassId=14395,$ColdFreezeRate,StatusId=24215,$MainSkill,$MainEntity,$HitTargetEntity)
- 14400 [叠势斩] dur None: **OnHitFinish**: if NOT(EntityStatusStackCountByEntityKey(24903,3,$MainEntity)) do NewIntInBB($One); ChangeSkillPermanentCD($MainSkill,$MainEntity); ChangeStatusStack($MainEntity,StatusClassId(StatusClassId=24903),CreateStatusClassId=24903,$One)
- 14420 [盾卫列阵] dur None: **OnSkillStart**: do TriggerSkillBySkill(SkillEntityClassId=14423,$MainEntity,$MainEntity)
- 50210 [Fantomon Hexitty, Fantomon skill Materialization - Hexitty] dur None: **OnDoHitTransient**: do GetStatusStackCount($MainEntity,$StackCount,StatusId=24823); DamageScaleByScale($HitTransientDamage,$BaseScaleKey,2000,$HitTransientDamage,$DeltaDamage,$StackCount)
- 50213 [Fantomon skill Materialization - Hexitty] dur None: **OnSkillStart**: do ApplyStatussBySkill(StatusId=24825,$MainSkill,$MainEntity,$SkillTargetEntity)
- 50230 [nothing traced] dur None: **OnDoHit**: do GetMasterEntityAndStore($MainEntity,$MasterEntity); TriggerSkillBySkill(SkillEntityClassId=50235,$MainEntity,$MasterEntity)
- 54370 [nothing traced] dur None: **OnSkillStart**: do GetMasterEntityAndStore($MainEntity,$MasterEntity); TriggerSkillBySkill(SkillEntityClassId=54373,$MainEntity,$MasterEntity)
- 54373 [nothing traced] dur None: **OnDoHit**: do TriggerSkillBySkill(SkillEntityClassId=54375,$MainEntity,$SkillTargetEntity)
- 64450 [Voltruptor (Arrest), Voltruptor (DailyDungeon), Voltruptor (ActivityRandomBoss), Voltruptor (MapExploreBoss), ] dur None: **OnDoHitTransient**: if NOT(EntityStatusStackCountByEntityKey(24773,$HitTargetEntity)) do ApplyStatussBySkill(StatusId=24772,BasePercent=0.5,$MainSkill,$MainEntity,$HitTargetEntity)
- 65120 [唤灵:炽焰猩] dur None: **OnSkillStart**: if NOT(EntityHasAnyStatusByEntityKey(24837,$MainEntity)) do ApplyStatussBySkill(StatusId=24837,$MainSkill,$MainEntity,$MainEntity)
