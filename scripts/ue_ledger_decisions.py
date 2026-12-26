"""Judgements behind notes/ue_ledger.md (read by scripts/ue_ledger.py). The items themselves come from the
game data; only the verdict on each one is written here. An item with no verdict here or from a table
rule is OPEN and fails scripts/test_ue_ledger.py.

  HANDLED[name]  = [(engine, file, regex), ...]  code that reads it; the generator prints the line, the
                                                test fails when the regex no longer matches
  LEFT_OUT[name] = reason it is deliberately not modelled
  OPEN[name]     = why it is not done yet (partial handling or a known gap); still counts as open

"Handled" means a code path reads it, not that every entity using it is right.
"""

XR = "sim_port/rules/extract_rules.py"
KIT = "sim_port/rules/kit.py"
MECH = "sim_port/rules/mechanics.py"
ROY = "scripts/royale_export.py"
STG = "sim_port/export_stage.py"
RS = "sim_port/rust/src/rules_engine.rs"


def arena(rx):
    return ("arena monsters (royale_export.py)", ROY, rx)


def grid(file, rx):
    return ("grid player", file, rx)


# ---------------------------------------------------------------- components
COMPONENT_HANDLED = {
    "FightComponent": [("grid stages", STG, r'"FightComponent"')],
    "FightGridGroundComponent": [("grid stages", STG, r"FightGridGroundComponent")],
    "GridTransformComponent": [("grid stages / arena bodies", ROY, r'"GridTransformComponent"')],
    "FightSkillComponent": [grid(XR, r"FightSkillComponent"), arena(r'"FightSkillComponent"')],
    "FightDamageComponent": [grid(MECH, r'"FightDamage"'), arena(r'"FightDamageComponent"')],
    "FightDamageLimitComponent": [("grid player (cap typed from it)", KIT, r"FightDamageLimit")],
    "FightHitFixedComponent": [grid(KIT, r"FightHitFixed"), arena(r'"FightHitFixedComponent"')],
    "FightHitRandomTargetComponent": [grid(KIT, r"FightHitRandomTarget"), arena(r'"FightHitRandomTargetComponent"')],
    "FightHitChainedComponent": [grid(XR, r"FightHitChained"), arena(r'"FightHitChainedComponent"')],
    "FightHitSummonComponent": [grid(MECH, r'"FightHitSummonComponent"'), arena(r'"FightHitSummonComponent"')],
    "FightHitExtHemophagiaComponent": [arena(r"FightHitExtHemophagiaComponent")],
    "FightHitTransientPropDiffComponent": [grid(KIT, r"FightHitTransientPropDiff")],
    "FightActionSkillMoveComponent": [grid(XR, r"FightActionSkillMove")],
    "FightSkillBehAttachOperateComponent": [arena(r'"FightSkillBehAttachOperateComponent"')],
    "FightSkillBehAutoRemoveComponent": [arena(r'"FightSkillBehAutoRemoveComponent"')],
    "FightRoleResilienceComponent": [("grid engine (values from tables)", RS, r"(?i)resil")],
    "FightStatusComponent": [grid(MECH, r'"FightStatusComponent"'), arena(r'"FightStatusComponent"')],
    "FightStatusPropComponent": [grid(MECH, r'"FightStatusPropComponent"'), arena(r'"FightStatusPropComponent"')],
    "FightStatusShieldPersistentComponent": [grid(KIT, r"FightStatusShieldPersistentComponent"), arena(r'"FightStatusShieldPersistentComponent"')],
    "FightStatusDamageSkillComponent": [grid(KIT, r"FightStatusDamageSkillComponent"), arena(r'"FightStatusDamageSkillComponent"')],
    "FightStatusDamageElementComponent": [grid(XR, r"FightStatusDamageElement"), arena(r'"FightStatusDamageElementComponent"')],
    "FightStatusDamageFalloffComponent": [grid(XR, r"FightStatusDamageFalloff"), arena(r'"FightStatusDamageFalloffComponent"')],
    "FightStatusHitDmgAddPerComponent": [grid(KIT, r"FightStatusHitDmgAddPerComponent"), arena(r'"FightStatusHitDmgAddPerComponent"')],
    "FightStatusHitSkillComponent": [grid(XR, r"FightStatusHitSkillComponent"), arena(r'"FightStatusHitSkillComponent"')],
    "FightStatusHpAccDecreaseComponent": [arena(r'"FightStatusHpAccDecreaseComponent"')],
    "FightStatusHpLessThanComponent": [grid(KIT, r"FightStatusHpLessThanComponent"), arena(r'"FightStatusHpLessThanComponent"')],
    "FightStatusHpDecreaseUnitComponent": [grid(KIT, r"FightStatusHpDecreaseUnitComponent")],
    "FightStatusMoveNearComponent": [arena(r'"FightStatusMoveNearComponent"')],
    "FightStatusMoveRangeComponent": [grid(KIT, r'\{"MoveRange"\}')],
    "FightStatusRoundStartComponent": [grid(MECH, r'"FightStatusRoundStartComponent"'), arena(r'"FightStatusRoundStartComponent"')],
    "FightStatusRoundEndComponent": [grid(KIT, r"FightStatusRoundEndComponent"), arena(r'"FightStatusRoundEndComponent"')],
    "FightStatusRoundIntervalComponent": [grid(XR, r"FightStatusRoundInterval"), arena(r'"FightStatusRoundIntervalComponent"')],
    "FightStatusSkillConditionComponent": [arena(r'"FightStatusSkillConditionComponent"')],
    "FightStatusSkillEndComponent": [arena(r'"FightStatusSkillEndComponent"')],
    "FightStatusSkillStopCdComponent": [grid(MECH, r'"FightStatusSkillStopCdComponent"')],
    "FightStatusActionExistComponent": [grid(KIT, r'\{"ActionExist"\}'), arena(r'"FightStatusActionExistComponent"')],
    "FightStatusActionEndComponent": [grid(KIT, r"FightStatusActionEndComponent")],
    "FightStatusKillSkillComponent": [grid(KIT, r"FightStatusKillSkillComponent")],
    "FightStatusStartComponent": [arena(r'"FightStatusStartComponent"')],
    "FightStatusItemTriggerComponent": [arena(r'"FightStatusItemTriggerComponent"')],
    "StatusEndComponent": [arena(r'"StatusEndComponent"')],
    "FightStatusHitScopeComponent": [grid(XR, r"FightStatusHitScopeComponent")],
    "StatusStackCountComponent": [grid(XR, r"StatusStackCount"), arena(r'"StatusStackCountComponent"')],
}

_MARKER = "marker with no data read here; the engine creates and places units itself"
_SPAWNER = "spawner or container on the battle entity; the engine builds the board from the stage row"
_HOLDER = "holder on a unit for its skills, statuses or hits; the entries themselves are listed separately"
_UI = "view, debug, report or result plumbing; no effect on the fight"

COMPONENT_LEFT_OUT = {
    "TransformComponent": "3D position and visuals; grid squares come from GridTransformComponent",
    "GridTransformFollowerComponent": "a pet's picture following its owner",
    "ActionComponent": "action bookkeeping on every skill and status entity",
    "ActionAgentComponent": _HOLDER, "FightSkillAgentComponent": _HOLDER, "FightPassiveSkillAgentComponent": _HOLDER,
    "FightStatusAgentComponent": _HOLDER, "FightHitManagerComponent": _HOLDER,
    "FightPropComponent": "stat holder; engines take stat values from the tables",
    "LevelComponent": "level holder; levels come from the stage or the caller",
    "CharacterComponent": "account character holder; account stats enter through the account-to-unit builder (task A5)",
    "EquipAgentComponent": "account gear holder; gear stats enter through the account-to-unit builder (task A5)",
    "FightRoundComponent": "turn counter holder; engines keep their own turn loop",
    "FightTeamComponent": "side membership; engines take sides from the stage",
    "FightRoleGridComponent": _MARKER, "FightRoleFightComponent": _MARKER, "FightRoleMonsterComponent": _MARKER,
    "FightRoleMonsterNormalComponent": _MARKER, "FightRoleSummonComponent": _MARKER,
    "FightRolePlayerComponent": _MARKER, "FightGridMoverComponent": "movement holder; reach comes from the MoveDist stat",
    "FightAIComponent": "AI holder; behaviour priorities come from the settings tables",
    "FightAIPlayStartComponent": "AI start-of-battle hook with no data",
    "FightAIBattleTransitionComponent": "map-to-battle transition",
    "FightRoundDriverComponent": "engines drive turns themselves (speed rule from the formula code)",
    "FightCombatRootComponent": _SPAWNER, "FightRoleRootComponent": _SPAWNER, "FightSkillRootComponent": _SPAWNER,
    "FightStatusRootComponent": _SPAWNER, "FightRootStatusComponent": _SPAWNER, "FightResilienceRootComponent": _SPAWNER,
    "FightRoleMonsterSpawnerComponent": _SPAWNER, "FightRolePlayerSpawnerComponent": _SPAWNER,
    "FightRoleNpcSpawnerComponent": _SPAWNER, "FightRolePetSpawnerComponent": _SPAWNER,
    "FightRoleAppendEntitySpawnerComponent": _SPAWNER, "FightRoleGridItemSpawnerComponent": _SPAWNER,
    "FightRoleSmartGridItemSpawnerComponent": _SPAWNER, "FightRoleGuardSpawnerComponent": _SPAWNER,
    "FightRoleVoodooDollSpawnerComponent": _SPAWNER, "FightRoleGuardNormalComponent": _SPAWNER,
    "FightRoleNpcNormalComponent": _SPAWNER,
    "FightRoleViewGroupComponent": _UI, "FightDebugCenterComponent": _UI, "FightDebugCharacterControllerComponent": _UI,
    "FightReportComponent": _UI, "FightResultComponent": _UI, "FightResultEndListenerComponent": _UI,
    "FightLegionBossMonstersHpProgressComponent": "progress bar for boss health",
    "FightActionChestOpenComponent": "opening a chest on the map, not a fight",
    "ActionInteractionComponent": "map interaction, not a fight",
    "FightActionSkillComponent": "action marker without data on the one entity that has it",
    "FightGameplayTagComponent": "tag labels; they matter only through filters inside other listed components",
    "FightRoleCharacterGuardComponent": "no data; a marker on your own character",
    "FightRolePlayerPartEndComponent": "no data; a marker for several players, which the stage-type items cover",
    "FightPetComponent": "no data; the owner's link to its pet, and the pet itself is listed separately",
    "FightStatusDieComponent": "the dead-state status; engines remove dead units",
    "FightHitExtDelayInfoOverriderByStatusStackComponent": "only animation delays and offsets (decoded)",
    "FightSkillHitCfgOverrideByStatusStackComponent": "only hit animation delays (decoded)",
}

_DEF = "incoming-damage or heal rule: extract_rules' mechanics.py files it as 'no effect' because it assumed no monster damage"
COMPONENT_OPEN = {
    "FightStatusLogicComponent": "scripted statuses; kit.py hand-maps a few Charms from their item text, the rest are unread",
    "FightStatusActionStartComponent": "partial: arena reads it only for Thundercloud; grid only for the decoded tick pattern",
    "FightStatusDamageReducePerComponent": _DEF + "; conditions on the reduction are not read",
    "FightStatusDamageReduceBeforeFinalComponent": _DEF,
    "FightStatusDamageProcessComponent": "partial: kit.py handles one Charm (10592); " + _DEF,
    "FightStatusDamageProcessNoIndependentMultiplierComponent": _DEF,
    "FightStatusDamageRemoveComponent": _DEF + "; arena skips it",
    "FightStatusHitApplyDamageComponent": "partial: kit.py handles one Charm (10612)",
    "FightStatusCureReduceComponent": "partial: kit.py handles one Charm (10613); heal block is not read",
    "FightStatusHitCustomCureComponent": "partial: kit.py reads it only as lifesteal",
    "FightStatusHpLimitComponent": "survive-at-1-HP effects; " + _DEF,
    "FightStatusRoleDieComponent": "on-death effects; " + _DEF,
    "FightStatusHpIncreaseUnitComponent": "partial: kit.py accepts it beside HpDecreaseUnit but does not use it",
    "StatusAutoRemoveComponent": "partial: both exporters skip it; its removal conditions are not read",
    "FightStatusShareStackComponent": "partial: skipped as structure; shared stack counts not checked",
    "FightStatusFollowTargetDieComponent": "status should end when its target dies",
    "FightStatusAccDmgAndCastCustomDamageComponent": "stored-damage burst (Sinseal)",
    "FightStatusAirComboComponent": "extra hits on airborne targets",
    "FightStatusBackToLifeComponent": "revive",
    "FightStatusBattleFormulaDamageCustomPropsComponent": "changes formula props under a condition (Spirit Mark)",
    "FightStatusDamageCustomComponent": "custom damage trigger",
    "FightStatusDamageReduceAbsoluteComponent": "includes 24691 on Legion boss players (99% damage cut)",
    "FightStatusDamageGetTypeComponent": "reaction to the element of damage taken",
    "FightRoleSegmentDamageComponent": "boss health segments",
    "FightRoleVoodooDollComponent": "damage-sharing doll units",
    "FightFormSwitcherComponent": "boss form changes",
    "GameMonsterShareComponent": "shared monsters (several players against one boss)",
    "FightDailyDungeonComponent": "daily dungeon mode rules, not decoded",
    "FightDailyDungeonConfigComponent": "daily dungeon mode settings, not decoded",
    "FightRuinConfigComponent": "ruin mode settings, not decoded",
    "GameStoneCastleConfigComponent": "stone castle mode settings, not decoded",
    "FightTransferComponent": "teleport squares on battle maps",
    "FightTransferConfigComponent": "teleport settings of a battle map",
    "FightRoleAppendEntityComponent": "extra objects on a stage",
    "FightRoleNpcComponent": "companion units (AutoCure, preparation type); grid has only a pretend teammate",
    "FightRoleCharacterComponent": "move skill ids and the CanAirCombo flag",
    "FightRolePetComponent": "pet unit; the timeline engine has its own pet model, not from this component",
    "FightRolePetEntityComponent": "pet on the board",
    "FightRolePetTransferEntityComponent": "pet energy transfer",
    "FightAIFollowMasterComponent": "pet and summon follow rules",
    "FightDamagePetTransferEnergyFilterComponent": "which damage feeds pet energy",
}

# No engine reads these. What each does is read from its name and fields, NOT checked in the game code.
COMPONENT_OPEN.update({
    "FightHitCustomTargetComponent": "no engine reads it: a hit that picks its targets by its own list of areas (from its name)",
    "FightHitExtApplyDamageComponent": "no engine reads it: extra damage applied as part of a hit (from its name)",
    "FightHitRandomPickComponent": "no engine reads it: a hit that picks at random among several outcomes (from its name)",
    "FightHitTransientPropUpByCharacterTypeComponent": "no engine reads it: a stat bonus for one hit that depends on the kind of target (from its name)",
    "FightHitTriggerSkillComponent": "no engine reads it: a hit that casts another skill (from its name)",
    "FightRoleDieOnNoTeammateComponent": "no engine reads it: the unit dies when it has no teammate left (from its name)",
    "FightRoleGridItemComponent": "no engine reads it: an object placed on a square, tied to an owner (from its name)",
    "FightRoleHitCheckFilterComponent": "no engine reads it: limits what can hit this unit (from its name)",
    "FightRolePotatoMinesComponent": "no engine reads it: mines that go off when triggered (from its name)",
    "FightRoleSmartGridItemComponent": "no engine reads it: an object on a square with its own behaviour, tied to an owner (from its name)",
    "FightSkillAIInPlaceRetargetSpawnerComponent": "no engine reads it: a skill picks a new target without the caster moving (from its name)",
    "FightSkillAIRandomTargetFallbackSpawnerComponent": "no engine reads it: a skill falls back to a random target (from its name)",
    "FightSkillAsyncFirstPlayerComponent": "no engine reads it: copies the skills of a first target player onto this unit (from its name)",
    "FightSkillComboComponent": "no engine reads it: a skill that chains into a combo (from its name)",
    "FightSkillExtSkillComponent": "no engine reads it: extra behaviour attached to a skill (from its name)",
    "FightSkillLogicComponent": "no engine reads it: scripted skill behaviour: conditions and actions on hit (from its name)",
    "FightSkillReplayComponent": "no engine reads it: a skill is cast again (from its name)",
    "FightStatusActionInvisibleComponent": "no engine reads it: the unit cannot be targeted or seen while the status lasts (from its name)",
    "FightStatusAgentRateComponent": "no engine reads it: changes the chance that statuses are applied (from its name)",
    "FightStatusApplyToTargetsComponent": "no engine reads it: the status hands another status to chosen targets (from its name)",
    "FightStatusConsumeStackCountComponent": "no engine reads it: spends stacks of a status (from its name)",
    "FightStatusConsumeStackSkillDmgScaleComponent": "no engine reads it: spends stacks to strengthen a skill's damage (from its name)",
    "FightStatusDoDamageHandleComponent": "no engine reads it: does something when the holder deals damage (from its name)",
    "FightStatusForbiddenComponent": "no engine reads it: blocks other statuses or actions (from its name)",
    "FightStatusGlobalRoundUpdateComponent": "no engine reads it: acts on the fight-wide round count, not the unit's own turn (from its name)",
    "FightStatusHitSummonComponent": "no engine reads it: a hit while the status lasts summons something (from its name)",
    "FightStatusMoveScopeComponent": "no engine reads it: changes the squares the holder can move to (from its name)",
    "FightStatusOnEndComponent": "no engine reads it: does something when the status ends (from its name)",
    "FightStatusOnStartComponent": "no engine reads it: does something when the status starts (from its name)",
    "FightStatusPropBySkillComponent": "no engine reads it: a stat bonus that applies to certain skills (from its name)",
    "FightStatusPropByStatusComponent": "no engine reads it: a stat bonus that depends on other statuses (from its name)",
    "FightStatusReduceStatusLifeComponent": "no engine reads it: shortens another status (from its name)",
    "FightStatusRoleDieToOtherByShieldProcessorComponent": "no engine reads it: acts when a unit dies, using a shield (from its name)",
    "FightStatusRoleSummonCountComponent": "no engine reads it: depends on how many summons are out (from its name)",
    "FightStatusRoundBeforeEndComponent": "no engine reads it: does something just before the turn ends (from its name)",
    "FightStatusRoundCheckSkillComponent": "no engine reads it: casts a skill when a per-turn check passes (from its name)",
    "FightStatusRoundTrackDamageComponent": "no engine reads it: counts the damage done over a turn (from its name)",
    "FightStatusSelectByAnywayComponent": "no engine reads it: a target rule that always selects (from its name)",
    "FightStatusSelectByHasEquipSkillComponent": "no engine reads it: a target rule based on an equipped skill (from its name)",
    "FightStatusSelectorComponent": "no engine reads it: chooses which units a status reaches (from its name)",
    "FightStatusSkillModifyCDComponent": "no engine reads it: changes skill cooldowns (from its name)",
    "FightStatusSkillPermanentReduceCdComponent": "no engine reads it: lowers a skill's cooldown for the rest of the fight (from its name)",
    "FightStatusSkillReplayComponent": "no engine reads it: makes a skill cast again while the status lasts (from its name)",
    "FightStatusSkillStartComponent": "no engine reads it: does something when the holder casts a skill (from its name)",
    "FightStatusStackChangeComponent": "no engine reads it: does something when a status gains or loses stacks (from its name)",
    "FightStatusTriggerSkillRateComponent": "no engine reads it: a chance to cast another skill (from its name)",
    "FightStatusUnflinchingOnDamageComponent": "no engine reads it: the holder is not interrupted or knocked about when hit (from its name)",
    "FightStatusUpSpeedIfPVEAndRankSuppressionComponent": "no engine reads it: raises Speed in PvE under rank suppression (from its name)",
    "StatusApplyTargetHandleComponent": "no engine reads it: decides which unit receives a status being applied (from its name)",
    "StatusStatusApplyConditionComponent": "no engine reads it: a condition a status needs before it applies (from its name)",
})

# ---------------------------------------------------------------- props: gaps a name search would miss
# from notes/ue_formula.md (task A2): the name may appear in an engine file, but the formula term is missing
PROP_OPEN = {n: "ue_formula.md: term missing from the grid engine" for n in (
    "DodgePercent", "BlindingPercent", "FinalDamageScale",
    "SkillDmgAddPerByTargetHp", "DistanceAddDmgPercent", "DistanceAddDmg", "SkillDmgAddPerByLargeTarget",
    "FinalCharacterDamageScale", "FinalSummonDamageScale", "FinalPetEntityDamageScale",
    "EffectRateValue", "EffectDodgeValue", "DebuffRateScale", "AbnormalDebuffRateScale",
    "SkillCureByAttack", "SkillCureByTargetHp")}

# why an item that is partly done still counts as open
COMPONENT_OPEN.update({
    "FightStatusMoveScopeComponent": "done for Flaming Path by hand from its text (move trigger); not read for gear skill Magma or monster Carol",
    "StatusAutoRemoveComponent": "partial: on your skills it is a 0.8 s animation timer and 'Burn ends with its caster'; other users' removal conditions are not read",
    "FightRoleCharacterComponent": "move skill ids are not needed (reach comes from MoveDist); the CanAirCombo flag is not read and goes with the air-combo component",
})
COMPONENT_OPEN.pop("FightStatusDamageRemoveComponent", None)
COMPONENT_LEFT_OUT["FightStatusDamageRemoveComponent"] = "ends a generic hit status (24269) after one hit; nothing in its data changes a damage number (inferred: the behaviour is not in the client)"
PROP_REASON = {"DodgePercent": "your side is done (Void Bubble, companion skill); monsters that dodge you (Nine-Tailed Fox) are not, "
                               "and that sits in monster AI code another session is editing"}
PROP_OPEN.update(PROP_REASON)

# handled although no engine spells the name (the engines join the element's name to the suffix)
PROP_HANDLED = {e + "DamageReduce": "both engines, built as element name + \"DamageReduce\" (the ledger's name search missed it)"
                for e in ("Wind", "Water", "Fire", "Light", "Dark")}
PROP_LEFT_OUT = {"PetSkillDmgReduceScale": "no level curve gives it a non-zero value, so it never changes a hit"}

# ---------------------------------------------------------------- crossed off since the ranking was made: (kind, name, how)
DONE = [
    ("component", "FightStatusDamageRemoveComponent", "left out: ends a status, changes no damage number (inferred)"),
    ("prop", "FixedStatusDmgAdd", "built: Curse Resonance now adds its flat damage per status, in Rust and JS (level scaling assumed, like other flat skill values)"),
    ("component", "FightStatusHitScopeComponent", "was already built (Raging Wildfire's Burn chance); the ledger had missed it"),
    ("component", "FightRoleCharacterGuardComponent", "left out: a marker with no data"),
    ("component", "FightRolePlayerPartEndComponent", "left out: a marker with no data"),
    ("component", "FightPetComponent", "left out: a marker with no data"),
    ("stage status set", "6, 28, 30, 32, 33, 37", "built: stage rules read from the tables (monster stats, class bonuses), in Rust and JS; not checked in game"),
    ("stage status set", "26, 27, 31", "built: your summoned units get the stage status too (pets have no heal or shield to cut; companions are not fought by the engines)"),
]

# ---------------------------------------------------------------- stage types
_DEBUG = "developer test stage, never played"
STAGE_TYPE_LEFT_OUT = {t: _DEBUG for t in ("BattleDebug", "PVPDebugTest", "DamageTest", "Test", "RecordFight")}
STAGE_TYPE_NOTE = {
    "None": "stage rows with no type; what uses them was not looked up",
    "StoryFight": "scripted fight; leaving it out is proposed (scout decision C1), not yet agreed",
    "ChallengeStory": "scripted fight; leaving it out is proposed (scout decision C1), not yet agreed",
    "NpcAdventure": "companion adventure; leaving it out is not yet agreed",
}
# types whose fights need something TbStageInfo alone does not show
STAGE_TYPE_NEEDS = {
    "JointStrike": "several players against one boss",
    "DemonBattlefield": "shared boss with rank offsets",
    "VoidFissure": "shared boss with health layers",
    "LegionBoss": "shared boss, join midway",
}
