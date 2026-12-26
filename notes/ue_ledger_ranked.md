# Open ledger items ranked by the fights that reach them (scripts\ue_ledger_rank.py, do not edit)

Rank is the first group below that reaches the item; inside a group, more users rank higher. Every item stays on the to-do list: the rank is the order, not a cut.

Limits: "bring" means it exists in the game, not that you own it. Links between entities are read as any entity id inside a component, so a reach can be a false positive. Relic effects coded outside the fight entities are only seen through their stats. Props are traced by name. Where a reason says (from its name), what the component does was not checked in the game code.

| Rank group | component | prop | stage type | stage status set | stage status | temporary effect | All |
|---|---|---|---|---|---|---|---|
| 1. Your Sorcerer Techniques and your own unit | 3 | 1 | 0 | 0 | 0 | 0 | 4 |
| 2. Things you can equip or bring (gear, relics, Fantomons, companions, food, account stats) | 58 | 37 | 0 | 0 | 0 | 1 | 96 |
| 3. Everyday map fights (Main, dungeon, material and other solo stages) | 13 | 1 | 9 | 1 | 3 | 0 | 27 |
| 4. Other players (other classes' skills, PvP and team modes) | 8 | 3 | 7 | 2 | 4 | 0 | 24 |
| 5. Shared bosses | 0 | 0 | 6 | 17 | 17 | 0 | 40 |
| 6. Other modes (events, story, companion adventure, minigames) | 0 | 0 | 11 | 5 | 7 | 0 | 23 |
| 7. Nothing traced | 8 | 64 | 0 | 0 | 0 | 0 | 72 |

## Crossed off (8)

- ~~component FightStatusDamageRemoveComponent~~: left out: ends a status, changes no damage number (inferred)
- ~~prop FixedStatusDmgAdd~~: built: Curse Resonance now adds its flat damage per status, in Rust and JS (level scaling assumed, like other flat skill values)
- ~~component FightStatusHitScopeComponent~~: was already built (Raging Wildfire's Burn chance); the ledger had missed it
- ~~component FightRoleCharacterGuardComponent~~: left out: a marker with no data
- ~~component FightRolePlayerPartEndComponent~~: left out: a marker with no data
- ~~component FightPetComponent~~: left out: a marker with no data
- ~~stage status set 6, 28, 30, 32, 33, 37~~: built: stage rules read from the tables (monster stats, class bonuses), in Rust and JS; not checked in game
- ~~stage status set 26, 27, 31~~: built: your summoned units get the stage status too (pets have no heal or shield to cut; companions are not fought by the engines)

## 1. Your Sorcerer Techniques and your own unit (4)

| # | Kind | Item | Why it ranks here | Why it is open |
|---|---|---|---|---|
| 1 | component | FightRoleCharacterComponent | Sorcerer: Flaming Path, Raging Wildfire and 2 more; bring: Fantomon Aegiswing, Fantomon Armopi and 65 more; everyday: Aeralith (Arrest), Aeralith (Main) and 1325 more | move skill ids are not needed (reach comes from MoveDist); the CanAirCombo flag is not read and goes with the air-combo component |
| 2 | component | StatusAutoRemoveComponent | Sorcerer: Cyclone, Flaming Path and 1 more; bring: companion skill Blackflame Scorch, companion skill Cyclone and 29 more; everyday: Akane - Shadow (Main), Bear Warrior (Arrest) and 225 more | partial: on your skills it is a 0.8 s animation timer and 'Burn ends with its caster'; other users' removal conditions are not read |
| 3 | prop | DodgePercent | Sorcerer: the damage formula reads it; Void Bubble; bring: companion skill Divine Aegis, companion skill Void Bubble; everyday: Nine-Tailed Fox (Arrest), Nine-Tailed Fox (BattleStele) and 2 more | your side is done (Void Bubble, companion skill); monsters that dodge you (Nine-Tailed Fox) are not, and that sits in monster AI code another session is editing |
| 4 | component | FightStatusMoveScopeComponent | Sorcerer: Flaming Path; bring: companion skill Flaming Path, gear skill Magma; everyday: Carol (Main) | done for Flaming Path by hand from its text (move trigger); not read for gear skill Magma or monster Carol |

## 2. Things you can equip or bring (gear, relics, Fantomons, companions, food, account stats) (96)

| # | Kind | Item | Why it ranks here | Why it is open |
|---|---|---|---|---|
| 5 | component | FightStatusLogicComponent | bring: Fantomon Hexitty, Fantomon skill Materialization - Hexitty and 31 more; everyday: Aeralith (Arrest), Aeralith (Main) and 103 more; other players: Abyssal Shadowmark, Adamant Reprisal and 60 more | scripted statuses; kit.py hand-maps a few Charms from their item text, the rest are unread |
| 6 | component | FightDamagePetTransferEnergyFilterComponent | bring: companion skill Blade of Lament, companion skill Elixir Mastery and 23 more; everyday: Dusty Arbiter (Main), King Aiur (BattleStele) and 16 more; other players: Blade of Lament, Covenant Aegis and 21 more | which damage feeds pet energy |
| 7 | component | FightStatusDamageProcessComponent | bring: companion skill Blade of Lament, companion skill Elixir Mastery and 21 more; everyday: King Aiur (BattleStele), King Aiur (Main) and 12 more; other players: Blade of Lament, Crimson Harvest and 17 more | partial: kit.py handles one Charm (10592); incoming-damage or heal rule: extract_rules' mechanics.py files it as 'no effect' because it assumed no monster damage |
| 8 | component | FightStatusActionStartComponent | bring: companion skill Cyclone Lament, companion skill Gale Plume and 6 more; everyday: Aeralith (Arrest), Aeralith (Main) and 22 more; other players: Cyclone Lament, Gale Plume and 4 more | partial: arena reads it only for Thundercloud; grid only for the decoded tick pattern |
| 9 | component | FightStatusCureReduceComponent | bring: companion skill Blade of Lament, companion skill Elixir Mastery and 18 more; everyday: King Aiur (BattleStele), King Aiur (Main) and 9 more; other players: Blade of Lament, Crimson Harvest and 15 more | partial: kit.py handles one Charm (10613); heal block is not read |
| 10 | component | FightStatusHitApplyDamageComponent | bring: companion skill Counter Blade, companion skill Divinity Guard and 14 more; everyday: Mayoi - Shadow (Main), DailyDungeon stage rule and 3 more; other players: Counter Blade, Counter Stance and 22 more | partial: kit.py handles one Charm (10612) |
| 11 | component | FightAIFollowMasterComponent | bring: Fantomon Aegiswing, Fantomon Armopi and 38 more | pet and summon follow rules |
| 12 | component | FightSkillLogicComponent | bring: Fantomon Hexitty, Fantomon skill Materialization - Hexitty and 3 more; everyday: Voltruptor (Arrest), Voltruptor (Main) and 1 more; other players: Ashfall Inferno, Crimson Harvest and 16 more | no engine reads it: scripted skill behaviour: conditions and actions on hit (from its name) |
| 13 | component | FightStatusHpLimitComponent | bring: companion skill Divinity Guard, companion skill Indomitable Will and 8 more; everyday: Wuji (Main), Lord of Breach (Main) and 10 more; other players: Fluidshift, Guardian Totem and 5 more | survive-at-1-HP effects; incoming-damage or heal rule: extract_rules' mechanics.py files it as 'no effect' because it assumed no monster damage |
| 14 | prop | BlindingPercent | bring: the damage formula reads it; companion skill Radiant Sear, companion skill Starlight Burst and 1 more; everyday: Oathbound Guard (Arrest), Oathbound Guard (Main) and 9 more; other players: Eclipse Pursuit, Lumen Pulse and 3 more | ue_formula.md: term missing from the grid engine |
| 15 | component | FightStatusDamageReduceBeforeFinalComponent | bring: companion skill Blackflame Scorch, companion skill Meteoric Flames and 6 more; everyday: monster 4688 (Main), monster 4689 (Main) and 4 more; other players: Blackflame Scorch, Covenant Aegis and 9 more | incoming-damage or heal rule: extract_rules' mechanics.py files it as 'no effect' because it assumed no monster damage |
| 16 | component | FightStatusSkillStartComponent | bring: companion skill Explosive Spirit, companion skill Holy Restoration and 6 more; everyday: Yoldra (Main), monster 4688 (Main) and 2 more; other players: Explosive Spirit, Glare Fusion and 7 more | no engine reads it: does something when the holder casts a skill (from its name) |
| 17 | component | FightStatusDamageReducePerComponent | bring: companion skill Aberrancy, companion skill Ice Shackles and 1 more; everyday: Main stage rule, DailyDungeon stage rule and 1 more; other players: Aberrancy, Blight Armor and 9 more | incoming-damage or heal rule: extract_rules' mechanics.py files it as 'no effect' because it assumed no monster damage; conditions on the reduction are not read |
| 18 | component | FightRolePetComponent | bring: Fantomon Aegiswing, Fantomon Armopi and 19 more | pet unit; the timeline engine has its own pet model, not from this component |
| 19 | component | FightRolePetTransferEntityComponent | bring: Fantomon Aegiswing, Fantomon Armopi and 19 more | pet energy transfer |
| 20 | component | FightStatusAgentRateComponent | bring: companion skill Aqua Vortex, companion skill Decoy Clone and 4 more; everyday: Ao Lie (Main), Chaos Tyrant (Main) and 2 more; other players: Aqua Vortex, Decoy Clone and 4 more | no engine reads it: changes the chance that statuses are applied (from its name) |
| 21 | component | FightRolePetEntityComponent | bring: Fantomon skill DNTwuliuqi_0525118, Fantomon skill Manifestation - Pandarial and 17 more | pet on the board |
| 22 | component | FightStatusActionInvisibleComponent | bring: companion skill Flame Wolf Summon, companion skill Flamewyrm Summon and 5 more; everyday: Killian (Main), Alice (Main); other players: Flame Wolf Summon, Flamewyrm Summon and 8 more | no engine reads it: the unit cannot be targeted or seen while the status lasts (from its name) |
| 23 | component | FightStatusDamageGetTypeComponent | bring: companion skill DNTwuliuqi_0525104, companion skill DNTxiaohei_1141 and 5 more; everyday: Lord of Breach (Main), Lord of Decay (Main) and 3 more (from stage level 135); other players: Fluidshift, Guardian Totem and 2 more | reaction to the element of damage taken |
| 24 | temporary effect | 20 | bring: a buff you can carry into everyday maps, shared bosses, other modes | no engine reads TbStatusEffectInfo; fight statuses [28520] |
| 25 | component | FightStatusDamageReduceAbsoluteComponent | bring: companion skill Indomitable Will, companion skill Resurrection and 3 more; everyday: Wuji (Main), Mysterious Armament (Main) and 5 more; other players: Indomitable Will, Resurrection | includes 24691 on Legion boss players (99% damage cut) |
| 26 | component | FightStatusGlobalRoundUpdateComponent | bring: companion skill Oath of Vigil, companion skill Rapid Cast and 2 more; everyday: Lord of Breach (Main), Lord of Decay (Main) and 3 more (from stage level 135); other players: Fluidshift, Guardian Totem and 3 more | no engine reads it: acts on the fight-wide round count, not the unit's own turn (from its name) |
| 27 | component | FightStatusHitSummonComponent | bring: companion skill Eidolon Whisper, companion skill Soul Impact and 4 more; everyday: Killian (Main); other players: Eidolon Whisper, Pact Hex and 5 more | no engine reads it: a hit while the status lasts summons something (from its name) |
| 28 | component | StatusApplyTargetHandleComponent | bring: companion skill Hex Edict, companion skill Linked Misfortune and 3 more; everyday: Lillie (Main), Ylgr (Main) (from stage level 180); other players: Cursed Link, Hex Edict and 5 more | no engine reads it: decides which unit receives a status being applied (from its name) |
| 29 | prop | BaseAttackPercent | bring: the damage formula reads it; from Fantomons, TbAppearancePropInfo, TbAstrologicalLevelInfo, TbLegionMapSkillStudyLevelInfo, account stat total, companions, cooking, decoded_astral_pact_levels, decoded_market_guide_table, dish_values, gear, gear sets, gear_resonance, relics | account stat sum: needs the account-to-unit builder (task A5) |
| 30 | prop | BaseDefencePercent | bring: the damage formula reads it; from Fantomons, TbAppearancePropInfo, TbAstrologicalLevelInfo, TbLegionMapSkillStudyLevelInfo, account stat total, companions, cooking, decoded_astral_pact_levels, decoded_market_guide_table, dish_values, gear, gear sets, gear_resonance, relics | account stat sum: needs the account-to-unit builder (task A5) |
| 31 | prop | BaseMaxHpPercent | bring: the damage formula reads it; from Fantomons, TbAppearancePropInfo, TbAstrologicalLevelInfo, TbLegionMapSkillStudyLevelInfo, account stat total, companions, cooking, decoded_astral_pact_levels, decoded_market_guide_table, dish_values, gear, gear sets, gear_resonance, relics | account stat sum: needs the account-to-unit builder (task A5) |
| 32 | prop | BaseSpeedPercent | bring: the damage formula reads it; from Fantomons, TbAppearancePropInfo, TbAstrologicalLevelInfo, TbLegionMapSkillStudyLevelInfo, account stat total, companions, cooking, decoded_astral_pact_levels, decoded_market_guide_table, dish_values, gear, gear sets, gear_resonance, relics | account stat sum: needs the account-to-unit builder (task A5) |
| 33 | prop | SkillFixedAttack2 | bring: the damage formula reads it; companion skill Dawnburst, companion skill Eclipse Slash and 3 more; everyday: Vigard - Shadow (StoryFight) (from stage level 160); other players: Dawnburst, Eclipse Slash and 3 more | read by the battle formula, named by no engine |
| 34 | component | FightStatusRoleDieComponent | bring: companion skill Deathrattle, companion skill Resurrection and 3 more; everyday: Killian (Main), Alice (Main); other players: Deathrattle, Resurrection and 2 more | on-death effects; incoming-damage or heal rule: extract_rules' mechanics.py files it as 'no effect' because it assumed no monster damage |
| 35 | component | FightStatusSkillReplayComponent | bring: companion skill Riptide, companion skill SNS大臣 and 1 more; everyday: Rockspiker (Arrest), Rockspiker (BattleStele) and 3 more; other players: Riptide | no engine reads it: makes a skill cast again while the status lasts (from its name) |
| 36 | component | FightStatusDoDamageHandleComponent | bring: companion skill Cyclone Lament, companion skill Flora Summon and 2 more; everyday: Lillie (Main), Lucille (StoryFight) (from stage level 180); other players: Cyclone Lament, Flora Summon and 2 more | no engine reads it: does something when the holder deals damage (from its name) |
| 37 | component | FightStatusHpIncreaseUnitComponent | bring: companion skill Desperate Valor, companion skill Fortified Shell and 4 more; other players: Desperate Valor, Fortified Shell and 2 more | partial: kit.py accepts it beside HpDecreaseUnit but does not use it |
| 38 | component | FightStatusForbiddenComponent | bring: companion skill Sinseal; everyday: monster 4688 (Main), monster 4689 (Main) and 3 more; other players: Covenant Aegis, Fluidshift and 1 more | no engine reads it: blocks other statuses or actions (from its name) |
| 39 | component | FightStatusRoundBeforeEndComponent | bring: companion skill Sharp Feathers, companion skill Tempest Call; everyday: Wuji (Main), Ylgr (Main); other players: Bladegale Conflux, Nethercrown and 3 more | no engine reads it: does something just before the turn ends (from its name) |
| 40 | component | FightStatusShareStackComponent | bring: companion skill Sharp Feathers, companion skill Tempest Call; everyday: Wuji (Main), Ylgr (Main); other players: Bladegale Conflux, Omnirune Sigil and 2 more | partial: skipped as structure; shared stack counts not checked |
| 41 | component | FightSkillExtSkillComponent | bring: companion skill DNTwuliuqi_0525100, companion skill Flickering Blade and 2 more; everyday: Wuji (Main); other players: Flickering Blade, Flickering Blade - Pyre Monarch | no engine reads it: extra behaviour attached to a skill (from its name) |
| 42 | component | FightStatusHitCustomCureComponent | bring: companion skill Blade of Lament, gear skill Spoils of War; other players: Blade of Lament, Veritas Pact; shared boss: Ming - Shadow (MapDemonBattle) | partial: kit.py reads it only as lifesteal |
| 43 | component | FightStatusPropBySkillComponent | bring: companion skill Punishment Sigil, companion skill Shattering Sigil; everyday: Vigard - Shadow (StoryFight) (from stage level 160); other players: Bloodlust Zeal, Punishment Sigil and 1 more | no engine reads it: a stat bonus that applies to certain skills (from its name) |
| 44 | component | FightStatusStackChangeComponent | bring: companion skill Starfire Edge, companion skill Vital Rhythm and 1 more; everyday: Ylgr (Main) (from stage level 204); other players: Starfire Edge, Vital Rhythm | no engine reads it: does something when a status gains or loses stacks (from its name) |
| 45 | component | FightHitCustomTargetComponent | bring: companion skill Frenzy Totem, companion skill Wraithguard Summon; other players: Frenzy Totem, Tideguard Summon and 1 more | no engine reads it: a hit that picks its targets by its own list of areas (from its name) |
| 46 | component | FightStatusAccDmgAndCastCustomDamageComponent | bring: companion skill Sinseal; everyday: monster 4688 (Main), monster 4689 (Main) and 1 more; other players: Sinseal | stored-damage burst (Sinseal) |
| 47 | component | FightStatusRoundCheckSkillComponent | bring: companion skill Frost Guard, companion skill Holy Recuperation; everyday: Vigard - Shadow (StoryFight) (from stage level 160); other players: Frost Guard, Holy Recuperation | no engine reads it: casts a skill when a per-turn check passes (from its name) |
| 48 | component | FightStatusRoleSummonCountComponent | bring: companion skill Soul Pact Resonance, gear skill Resonance; everyday: Killian (Main); other players: Soul Pact Resonance | no engine reads it: depends on how many summons are out (from its name) |
| 49 | prop | SkillCostByCurHp | bring: the damage formula reads it; companion skill Soulfire Protection, companion skill 七梅剑·梅花壁 and 1 more; other players: Soulfire Protection | read by the battle formula, named by no engine |
| 50 | prop | SkillDmgAddPerByLargeTarget | bring: the damage formula reads it; companion skill DNTxiaohei_1133, companion skill Mint Miracle and 1 more; other modes: Zeus (ActivityDifficultyChallenge) | ue_formula.md: term missing from the grid engine |
| 51 | component | FightHitExtApplyDamageComponent | bring: companion skill Rejuvenating Rain; everyday: Alice (Main) (from stage level 166); other players: Rejuvenating Rain | no engine reads it: extra damage applied as part of a hit (from its name) |
| 52 | component | FightHitTransientPropUpByCharacterTypeComponent | bring: companion skill Flare Eruption; other players: Flare Eruption, Phoenix Rise | no engine reads it: a stat bonus for one hit that depends on the kind of target (from its name) |
| 53 | component | FightHitTriggerSkillComponent | bring: companion skill Lightning Grid; other players: Lightning Grid, 惊雷电网·贯星神羽 | no engine reads it: a hit that casts another skill (from its name) |
| 54 | component | FightSkillComboComponent | bring: companion skill 灼光聚焦; other players: Shadowflash Dance, 灼光聚焦 | no engine reads it: a skill that chains into a combo (from its name) |
| 55 | component | FightStatusAirComboComponent | bring: companion skill Rupture Storm; everyday: Elio (Main) (from stage level 240); other players: Rupture Storm | extra hits on airborne targets |
| 56 | component | FightStatusApplyToTargetsComponent | bring: companion skill Born Leader, companion skill 吉祥物 and 1 more | no engine reads it: the status hands another status to chosen targets (from its name) |
| 57 | component | FightStatusBackToLifeComponent | bring: companion skill Resurrection; everyday: Alice (Main) (from stage level 166); other players: Resurrection | revive |
| 58 | component | FightStatusSelectByAnywayComponent | bring: companion skill Rejuvenating Elixir; other players: Omnirune Sigil, Rejuvenating Elixir | no engine reads it: a target rule that always selects (from its name) |
| 59 | component | FightStatusSelectByHasEquipSkillComponent | bring: companion skill Rejuvenating Elixir; other players: Omnirune Sigil, Rejuvenating Elixir | no engine reads it: a target rule based on an equipped skill (from its name) |
| 60 | component | FightStatusSelectorComponent | bring: companion skill Rejuvenating Elixir; other players: Omnirune Sigil, Rejuvenating Elixir | no engine reads it: chooses which units a status reaches (from its name) |
| 61 | component | FightStatusSkillModifyCDComponent | bring: gear skill Soulbond Echo, gear skill Tidebreak; other players: Temporal Swiftness | no engine reads it: changes skill cooldowns (from its name) |
| 62 | component | StatusStatusApplyConditionComponent | bring: companion skill Pitch Cheer, companion skill Unmarred Eternity and 1 more | no engine reads it: a condition a status needs before it applies (from its name) |
| 63 | component | FightHitRandomPickComponent | bring: companion skill 幻光棱镜; other players: 幻光棱镜 | no engine reads it: a hit that picks at random among several outcomes (from its name) |
| 64 | component | FightSkillAIInPlaceRetargetSpawnerComponent | bring: companion skill 灼光聚焦; other players: 灼光聚焦 | no engine reads it: a skill picks a new target without the caster moving (from its name) |
| 65 | component | FightStatusConsumeStackSkillDmgScaleComponent | bring: companion skill 能吃的野草, companion skill 贝斯演奏 | no engine reads it: spends stacks to strengthen a skill's damage (from its name) |
| 66 | component | FightStatusOnEndComponent | bring: companion skill Shattering Ice; other players: Shattering Ice | no engine reads it: does something when the status ends (from its name) |
| 67 | component | FightStatusPropByStatusComponent | bring: companion skill Holy Aegis; other players: Holy Aegis | no engine reads it: a stat bonus that depends on other statuses (from its name) |
| 68 | component | FightStatusRoleDieToOtherByShieldProcessorComponent | bring: companion skill Deathrattle; other players: Deathrattle | no engine reads it: acts when a unit dies, using a shield (from its name) |
| 69 | component | FightStatusSkillPermanentReduceCdComponent | bring: companion skill 玉总手段, gear skill Gear Affixes | no engine reads it: lowers a skill's cooldown for the rest of the fight (from its name) |
| 70 | component | FightStatusTriggerSkillRateComponent | bring: companion skill Thunder Judgment; other players: Thunder Judgment | no engine reads it: a chance to cast another skill (from its name) |
| 71 | prop | BaseAttackRate | bring: the damage formula reads it; from account stat total, class levels | account stat sum: needs the account-to-unit builder (task A5) |
| 72 | prop | BaseDefenceRate | bring: the damage formula reads it; from account stat total, class levels | account stat sum: needs the account-to-unit builder (task A5) |
| 73 | prop | BaseMaxHpRate | bring: the damage formula reads it; from account stat total, class levels | account stat sum: needs the account-to-unit builder (task A5) |
| 74 | prop | BaseSpeedRate | bring: the damage formula reads it; from account stat total, class levels | account stat sum: needs the account-to-unit builder (task A5) |
| 75 | prop | SkillCostByMaxHp | bring: the damage formula reads it; companion skill Summoning Pact; other players: Summoning Pact | read by the battle formula, named by no engine |
| 76 | prop | SystemAttackPercent | bring: the damage formula reads it; from Fantomons, account stat total | account stat sum: needs the account-to-unit builder (task A5) |
| 77 | prop | SystemDefencePercent | bring: the damage formula reads it; from Fantomons, account stat total | account stat sum: needs the account-to-unit builder (task A5) |
| 78 | prop | SystemMaxHpPercent | bring: the damage formula reads it; from Fantomons, account stat total | account stat sum: needs the account-to-unit builder (task A5) |
| 79 | prop | SystemSpeedPercent | bring: the damage formula reads it; from Fantomons, account stat total | account stat sum: needs the account-to-unit builder (task A5) |
| 80 | component | FightStatusOnStartComponent | bring: gear skill Backlash | no engine reads it: does something when the status starts (from its name) |
| 81 | prop | AttackPercent | bring: the damage formula reads it; from Fantomons | read by the battle formula, named by no engine |
| 82 | prop | BaseAttack | bring: the damage formula reads it; from account stat total | account stat sum: needs the account-to-unit builder (task A5) |
| 83 | prop | BaseDefence | bring: the damage formula reads it; from account stat total | account stat sum: needs the account-to-unit builder (task A5) |
| 84 | prop | BaseMaxHp | bring: the damage formula reads it; from account stat total | account stat sum: needs the account-to-unit builder (task A5) |
| 85 | prop | BaseSpeed | bring: the damage formula reads it; from account stat total | account stat sum: needs the account-to-unit builder (task A5) |
| 86 | prop | DarkDamageAddPercent | bring: from Fantomons | battle prop used by TbGameSettings, TbPetBattleInfo, named by no engine |
| 87 | prop | DarkDamageReducePercent | bring: from Fantomons | battle prop used by TbGameSettings, TbPetBattleInfo, named by no engine |
| 88 | prop | DefencePercent | bring: the damage formula reads it; from Fantomons | read by the battle formula, named by no engine |
| 89 | prop | EquipSpecialParam1 | bring: from gear | per-item placeholder that status settings point at; no engine names it |
| 90 | prop | EquipSpecialParam2 | bring: from gear | per-item placeholder that status settings point at; no engine names it |
| 91 | prop | FireDamageAddPercent | bring: from Fantomons | battle prop used by TbGameSettings, TbPetBattleInfo, named by no engine |
| 92 | prop | FireDamageReducePercent | bring: from Fantomons | battle prop used by TbGameSettings, TbPetBattleInfo, named by no engine |
| 93 | prop | LightDamageAddPercent | bring: from Fantomons | battle prop used by TbGameSettings, TbPetBattleInfo, named by no engine |
| 94 | prop | LightDamageReducePercent | bring: from Fantomons | battle prop used by TbGameSettings, TbPetBattleInfo, named by no engine |
| 95 | prop | MaxHpPercent | bring: the damage formula reads it; from Fantomons | read by the battle formula, named by no engine |
| 96 | prop | SpeedPercent | bring: the damage formula reads it; from Fantomons | read by the battle formula, named by no engine |
| 97 | prop | WaterDamageAddPercent | bring: from Fantomons | battle prop used by TbGameSettings, TbPetBattleInfo, named by no engine |
| 98 | prop | WaterDamageReducePercent | bring: from Fantomons | battle prop used by TbGameSettings, TbPetBattleInfo, named by no engine |
| 99 | prop | WindDamageAddPercent | bring: from Fantomons | battle prop used by TbGameSettings, TbPetBattleInfo, named by no engine |
| 100 | prop | WindDamageReducePercent | bring: from Fantomons | battle prop used by TbGameSettings, TbPetBattleInfo, named by no engine |

## 3. Everyday map fights (Main, dungeon, material and other solo stages) (27)

| # | Kind | Item | Why it ranks here | Why it is open |
|---|---|---|---|---|
| 101 | stage type | Main | everyday: 2644 stages | 2640 of 2643 monster stages have stats to build; 3 for more than one player; 124 let a team in (no engine plays several players) |
| 102 | stage type | DailyDungeon | everyday: 1940 stages | 1940 let a team in (no engine plays several players) |
| 103 | component | GameMonsterShareComponent | everyday: Aeralith (Arrest), Aeralith (Main) and 711 more; shared boss: Aeralith (JointStrike), Aeralith (VoidFissure) and 408 more; other modes: Aeralith (ActivityRandomBoss), Aeralith (MapExploreBoss) and 214 more | shared monsters (several players against one boss) |
| 104 | stage status | 26116 | everyday: set on Arrest 159; shared boss: set on LegionBoss 510, ActivityFestivalBoss 55; other modes: set on ActivityFunnyBoss 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 105 | stage type | Arrest | everyday: 164 stages | 164 for more than one player; 164 allow joining midway; 164 let a team in (no engine plays several players) |
| 106 | stage type | NormalMaterial | everyday: 120 stages | 68 with several waves (grid engine has none); 1 let a team in (no engine plays several players) |
| 107 | stage type | StoryFight | everyday: 116 stages | status sets 15 unread; 96 let a team in (no engine plays several players); scripted fight; leaving it out is proposed (scout decision C1), not yet agreed |
| 108 | stage type | Ruin | everyday: 104 stages | 77 of 78 monster stages have stats to build |
| 109 | component | FightStatusFollowTargetDieComponent | everyday: Chaos Herald (Arrest), Chaos Herald (Main) and 30 more; shared boss: Chaos Herald (VoidFissure), Clockwork King (JointStrike) and 27 more; other modes: Chaos Herald (MapExploreBoss), Clockwork King (MapExploreBoss) and 18 more | status should end when its target dies |
| 110 | stage type | BattleStele | everyday: 74 stages | 66 of 74 monster stages have stats to build; 39 let a team in (no engine plays several players) |
| 111 | stage type | StoneCastle | everyday: 50 stages | 41 of 50 monster stages have stats to build |
| 112 | component | FightSkillReplayComponent | everyday: monster 3675 (Arrest), monster 3675 (Main) and 5 more; other players: Radiant Roar, Tideguard Summon and 2 more; shared boss: monster 3675 (JointStrike), monster 3675 (VoidFissure) and 4 more | no engine reads it: a skill is cast again (from its name) |
| 113 | component | FightFormSwitcherComponent | everyday: Primordial Loong (Main), Swordlion (Arrest) and 5 more; shared boss: Swordlion (JointStrike), Swordlion (VoidFissure) and 3 more; other modes: Swordlion (MapExploreBoss), Galactic Mecha (SecretArea) and 3 more | boss form changes |
| 114 | component | FightTransferConfigComponent | everyday: Arrest map, BattleStele map and 4 more; shared boss: JointStrike map, ActivityFestivalBoss map; other modes: ActivityDifficultyChallenge map, ActivityDomainBoss map and 6 more | teleport settings of a battle map |
| 115 | component | FightRuinConfigComponent | everyday: Main map, MapTreasureBattle map and 3 more; other modes: None map, NpcAdventure map (from stage level 50) | ruin mode settings, not decoded |
| 116 | component | GameStoneCastleConfigComponent | everyday: Main map, MapTreasureBattle map and 2 more; other modes: None map, NpcAdventure map (from stage level 50) | stone castle mode settings, not decoded |
| 117 | component | FightRoleSegmentDamageComponent | everyday: Mini Lemon Whale (Emergency), Pumpkin Ghost (Emergency) and 2 more; other modes: monster 3289 (ActivityFunnyBoss) (from stage level 100) | boss health segments |
| 118 | component | FightDailyDungeonComponent | everyday: BattleStele map, DailyDungeon map and 1 more; other modes: None map (from stage level 50) | daily dungeon mode rules, not decoded |
| 119 | component | FightDailyDungeonConfigComponent | everyday: DailyDungeon map, StoryFight map (from stage level 15); other modes: None map (from stage level 50) | daily dungeon mode settings, not decoded |
| 120 | component | FightStatusDamageCustomComponent | everyday: Yoldra (Main); shared boss: Yoldra (ActivityFestivalBoss) (from stage level 375); other modes: Yoldra (SecretArea) (from stage level 40) | custom damage trigger |
| 121 | prop | SkillAttack3 | everyday: the damage formula reads it; Ruin King (StoryFight), Ruin King (DailyDungeon) (from stage level 220); shared boss: Ruin King (ActivityFestivalBoss) (from stage level 380) | read by the battle formula, named by no engine |
| 122 | component | FightRoleVoodooDollComponent | everyday: Astrarex (StoryFight), Astrarex (DailyDungeon) (from stage level 186) | damage-sharing doll units |
| 123 | stage status | 26019 | everyday: set on StoryFight 2 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 124 | stage status | 26020 | everyday: set on StoryFight 2 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 125 | stage status set | 15 | everyday: set on StoryFight 2 | not built by the engines: class Zhanshi 26020 CritRatePercent; class Zhanshi 26020 DmgReducePercent; class Zhanshi 26020 FixedAttack; class Fashi 26019 CritRatePercent; class Fashi 26019 DmgReducePercent; class Fashi 26019 FixedAttack |
| 126 | component | FightSkillAsyncFirstPlayerComponent | everyday: Morphid (Main) | no engine reads it: copies the skills of a first target player onto this unit (from its name) |
| 127 | stage type | ChallengeStory | everyday: 1 stages | 1 let a team in (no engine plays several players); scripted fight; leaving it out is proposed (scout decision C1), not yet agreed |

## 4. Other players (other classes' skills, PvP and team modes) (24)

| # | Kind | Item | Why it ranks here | Why it is open |
|---|---|---|---|---|
| 128 | stage status | 26004 | other players: set on FreeBattle 29, DomainTeamChallenge2V2 1, DomainTeamChallenge4V4 1; other modes: set on PVPDebugTest 3, LegionFight 1, LegionPlunder 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 129 | stage status | 26005 | other players: set on FreeBattle 29, DomainTeamChallenge2V2 1, DomainTeamChallenge4V4 1; other modes: set on PVPDebugTest 3, LegionFight 1, LegionPlunder 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 130 | stage status | 26025 | other players: set on FreeBattle 29, DomainTeamChallenge2V2 1, DomainTeamChallenge4V4 1; other modes: set on PVPDebugTest 3, LegionFight 1, LegionPlunder 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 131 | stage status | 26030 | other players: set on FreeBattle 29, DomainTeamChallenge2V2 1, DomainTeamChallenge4V4 1; other modes: set on PVPDebugTest 3, LegionFight 1, LegionPlunder 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 132 | stage status set | 1 | other players: set on FreeBattle 29, DomainTeamChallenge2V2 1, DomainTeamChallenge4V4 1; other modes: set on PVPDebugTest 2 | not built by the engines: Status (everyone) [26004, 26030]; round 26005 FinalCharacterDamageScale; round 26005 FinalSummonDamageScale; round 26025 FinalCureScale; round 26025 FinalShieldScale |
| 133 | stage type | FreeBattle | other players: 29 stages | no monsters placed by the table (players or server fill it); status sets 1 unread |
| 134 | prop | FinalCharacterDamageScale | other players: the damage formula reads it; Arena stage rule, DomainTeamChallenge2V2 stage rule and 5 more; shared boss: festival boss companion buff; other modes: LegionFight stage rule, PVPDebugTest stage rule and 1 more | ue_formula.md: term missing from the grid engine |
| 135 | prop | FinalSummonDamageScale | other players: the damage formula reads it; Arena stage rule, DomainTeamChallenge2V2 stage rule and 5 more; shared boss: festival boss companion buff; other modes: LegionFight stage rule, PVPDebugTest stage rule and 1 more | ue_formula.md: term missing from the grid engine |
| 136 | prop | AbnormalDebuffRateScale | other players: the damage formula reads it; Arena stage rule, DomainTeamChallenge2V2 stage rule and 5 more; other modes: LegionFight stage rule, PVPDebugTest stage rule and 1 more | ue_formula.md: term missing from the grid engine |
| 137 | stage status set | 2 | other players: set on Arena 1; other modes: set on LegionFight 1, PVPDebugTest 1 | not built by the engines: Status (everyone) [26004, 26030]; round 26005 FinalCharacterDamageScale; round 26005 FinalSummonDamageScale; round 26025 FinalCureScale; round 26025 FinalShieldScale |
| 138 | component | FightStatusDamageProcessNoIndependentMultiplierComponent | other players: Ravenous Curse, 狂噬秘文·尘蟒蚀界 | incoming-damage or heal rule: extract_rules' mechanics.py files it as 'no effect' because it assumed no monster damage |
| 139 | component | FightRoleHitCheckFilterComponent | other players: Guardian Totem | no engine reads it: limits what can hit this unit (from its name) |
| 140 | component | FightSkillAIRandomTargetFallbackSpawnerComponent | other players: Shadowflash Dance | no engine reads it: a skill falls back to a random target (from its name) |
| 141 | component | FightStatusBattleFormulaDamageCustomPropsComponent | other players: Spirit Aegis | changes formula props under a condition (Spirit Mark) |
| 142 | component | FightStatusConsumeStackCountComponent | other players: Energy Flux | no engine reads it: spends stacks of a status (from its name) |
| 143 | component | FightStatusReduceStatusLifeComponent | other players: Soul Spark | no engine reads it: shortens another status (from its name) |
| 144 | component | FightStatusRoundTrackDamageComponent | other players: Bloodlust Zeal | no engine reads it: counts the damage done over a turn (from its name) |
| 145 | component | FightStatusUnflinchingOnDamageComponent | other players: Divine Bulwark | no engine reads it: the holder is not interrupted or knocked about when hit (from its name) |
| 146 | stage type | Arena | other players: 1 stages | no monsters placed by the table (players or server fill it); status sets 2 unread |
| 147 | stage type | DomainTeamChallenge2V2 | other players: 1 stages | no monsters placed by the table (players or server fill it); status sets 1 unread |
| 148 | stage type | DomainTeamChallenge4V4 | other players: 1 stages | no monsters placed by the table (players or server fill it); status sets 1 unread |
| 149 | stage type | PlayerDuel | other players: 1 stages | no monsters placed by the table (players or server fill it); status sets 1 unread |
| 150 | stage type | TeamChallenge2V2 | other players: 1 stages | no monsters placed by the table (players or server fill it); status sets 1 unread |
| 151 | stage type | TeamChallenge4V4 | other players: 1 stages | no monsters placed by the table (players or server fill it); status sets 1 unread |

## 5. Shared bosses (40)

| # | Kind | Item | Why it ranks here | Why it is open |
|---|---|---|---|---|
| 152 | stage type | JointStrike | shared boss: 1349 stages | 1349 let a team in (no engine plays several players); several players against one boss |
| 153 | stage type | DemonBattlefield | shared boss: 585 stages | shared boss with rank offsets |
| 154 | stage status | 24691 | shared boss: set on LegionBoss 510 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 155 | stage status set | 36 | shared boss: set on LegionBoss 510 | not built by the engines: player 24691 FinalDamageReducePercent |
| 156 | stage type | LegionBoss | shared boss: 510 stages | status sets 36 unread; 510 allow joining midway; shared boss, join midway |
| 157 | stage type | VoidFissure | shared boss: 225 stages | 225 let a team in (no engine plays several players); shared boss with health layers |
| 158 | stage type | MapDemonBattle | shared boss: 4 stages | 1 let a team in (no engine plays several players) |
| 159 | stage status | 26012 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 160 | stage status | 26013 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 161 | stage status | 26014 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 162 | stage status | 26015 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 163 | stage status | 26016 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 164 | stage status | 26021 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 165 | stage status | 26022 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 166 | stage status | 26101 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 167 | stage status | 26102 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 168 | stage status | 26103 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 169 | stage status | 26104 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 170 | stage status | 26105 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 171 | stage status | 26106 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 172 | stage status | 26107 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 173 | stage status | 26108 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 174 | stage status | 26109 | shared boss: set on festival boss buff 1 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 175 | stage status set | 10 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26013 |
| 176 | stage status set | 101 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26101 |
| 177 | stage status set | 102 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26102 |
| 178 | stage status set | 103 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26103 |
| 179 | stage status set | 104 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26104 |
| 180 | stage status set | 105 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26105 |
| 181 | stage status set | 106 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26106 |
| 182 | stage status set | 107 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26107 |
| 183 | stage status set | 108 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26108 |
| 184 | stage status set | 109 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26109 |
| 185 | stage status set | 11 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26014 |
| 186 | stage status set | 12 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26015 |
| 187 | stage status set | 13 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26016 |
| 188 | stage status set | 16 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26021 |
| 189 | stage status set | 17 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26022 |
| 190 | stage status set | 9 | shared boss: set on festival boss buff 1 | no engine reads it; statuses 26012 |
| 191 | stage type | DemonKing | shared boss: 1 stages | 1 let a team in (no engine plays several players) |

## 6. Other modes (events, story, companion adventure, minigames) (23)

| # | Kind | Item | Why it ranks here | Why it is open |
|---|---|---|---|---|
| 192 | stage type | None | other modes: 953 stages | 944 of 945 monster stages have stats to build; 6 with several waves (grid engine has none); 182 let a team in (no engine plays several players); stage rows with no type; what uses them was not looked up |
| 193 | stage status | 26018 | other modes: set on NpcAdventure 880 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 194 | stage status set | 14 | other modes: set on NpcAdventure 880 | not built by the engines: only companions |
| 195 | stage type | NpcAdventure | other modes: 880 stages | status sets 14 unread; companion adventure; leaving it out is not yet agreed |
| 196 | stage type | ActivityRandomBoss | other modes: 23 stages | status sets 112, 113 unread; 23 let a team in (no engine plays several players) |
| 197 | stage type | DemonInvade | other modes: 8 stages | 8 let a team in (no engine plays several players) |
| 198 | stage type | SecretArea | other modes: 7 stages | 7 let a team in (no engine plays several players) |
| 199 | stage status | 26011 | other modes: set on BattleRoyale 5 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 200 | stage status | 26017 | other modes: set on BattleRoyale 5 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 201 | stage status | 26141 | other modes: set on ActivityRandomBoss 5 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 202 | stage status | 26142 | other modes: set on ActivityRandomBoss 5 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 203 | stage status | 26144 | other modes: set on ActivityRandomBoss 5 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 204 | stage status | 26145 | other modes: set on ActivityRandomBoss 5 | a set that gives it is not fully built (arena and Battle Royale type some of these numbers by hand) |
| 205 | stage status set | 112 | other modes: set on ActivityRandomBoss 5 | not built by the engines: Status (everyone) [26144] |
| 206 | stage status set | 113 | other modes: set on ActivityRandomBoss 5 | not built by the engines: Status (everyone) [26145] |
| 207 | stage status set | 8 | other modes: set on BattleRoyale 5 | not built by the engines: Status (everyone) [26011] |
| 208 | stage type | BattleRoyale | other modes: 5 stages | no monsters placed by the table (players or server fill it); status sets 8 unread; 5 let a team in (no engine plays several players); runs in royale.rs with typed scales `sim_port/rust/src/royale.rs:22` |
| 209 | stage type | KoNoSuBaCommonStage | other modes: 5 stages | 5 let a team in (no engine plays several players) |
| 210 | stage type | ActivityDomainBoss | other modes: 4 stages | 4 let a team in (no engine plays several players) |
| 211 | stage status set | 34 | other modes: set on LegionPlunder 1 | not built by the engines: Status (everyone) [26004, 26030]; round 26005 FinalCharacterDamageScale; round 26005 FinalSummonDamageScale; round 26025 FinalCureScale; round 26025 FinalShieldScale |
| 212 | stage type | ActivityFunnyBoss | other modes: 1 stages | 1 let a team in (no engine plays several players) |
| 213 | stage type | LegionFight | other modes: 1 stages | no monsters placed by the table (players or server fill it); status sets 2 unread |
| 214 | stage type | LegionPlunder | other modes: 1 stages | no monsters placed by the table (players or server fill it); status sets 34 unread |

## 7. Nothing traced (72)

| # | Kind | Item | Why it ranks here | Why it is open |
|---|---|---|---|---|
| 215 | component | FightRoleAppendEntityComponent | no skill, monster, stage, effect or account table traced to it | extra objects on a stage |
| 216 | component | FightRoleDieOnNoTeammateComponent | no skill, monster, stage, effect or account table traced to it | no engine reads it: the unit dies when it has no teammate left (from its name) |
| 217 | component | FightRoleGridItemComponent | no skill, monster, stage, effect or account table traced to it | no engine reads it: an object placed on a square, tied to an owner (from its name) |
| 218 | component | FightRoleNpcComponent | no skill, monster, stage, effect or account table traced to it | companion units (AutoCure, preparation type); grid has only a pretend teammate |
| 219 | component | FightRolePotatoMinesComponent | no skill, monster, stage, effect or account table traced to it | no engine reads it: mines that go off when triggered (from its name) |
| 220 | component | FightRoleSmartGridItemComponent | no skill, monster, stage, effect or account table traced to it | no engine reads it: an object on a square with its own behaviour, tied to an owner (from its name) |
| 221 | component | FightStatusUpSpeedIfPVEAndRankSuppressionComponent | no skill, monster, stage, effect or account table traced to it | no engine reads it: raises Speed in PvE under rank suppression (from its name) |
| 222 | component | FightTransferComponent | no skill, monster, stage, effect or account table traced to it | teleport squares on battle maps |
| 223 | prop | AttackByAttack | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 224 | prop | ConvertedCurHpShield | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 225 | prop | CookFinalDarkDmgAddPercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 226 | prop | CookFinalDarkDmgReducePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 227 | prop | CookFinalDarkDmgVulnerablePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 228 | prop | CookFinalFireDmgAddPercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 229 | prop | CookFinalFireDmgReducePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 230 | prop | CookFinalFireDmgVulnerablePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 231 | prop | CookFinalLightDmgAddPercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 232 | prop | CookFinalLightDmgReducePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 233 | prop | CookFinalLightDmgVulnerablePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 234 | prop | CookFinalWaterDmgAddPercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 235 | prop | CookFinalWaterDmgVulnerablePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 236 | prop | CookFinalWindDmgAddPercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 237 | prop | CookFinalWindDmgReducePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 238 | prop | CookFinalWindDmgVulnerablePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 239 | prop | DamageByMaxHp | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 240 | prop | DebuffRateScale | no skill, monster, stage, effect or account table traced to it | ue_formula.md: term missing from the grid engine; no skill, monster or account table gives it to anyone |
| 241 | prop | DistanceAddDmg | no skill, monster, stage, effect or account table traced to it | ue_formula.md: term missing from the grid engine; no skill, monster or account table gives it to anyone |
| 242 | prop | DistanceAddDmgPercent | no skill, monster, stage, effect or account table traced to it | ue_formula.md: term missing from the grid engine; no skill, monster or account table gives it to anyone |
| 243 | prop | DmgVulnerable | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 244 | prop | DoushiDmgAddScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 245 | prop | DoushiDmgReduceScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 246 | prop | EffectDodgePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 247 | prop | EffectDodgeScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 248 | prop | EffectDodgeValue | no skill, monster, stage, effect or account table traced to it | ue_formula.md: term missing from the grid engine; no skill, monster or account table gives it to anyone |
| 249 | prop | EffectRatePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 250 | prop | EffectRateScale | no skill, monster, stage, effect or account table traced to it | battle prop used by TbLevelPropDefaultValue, named by no engine |
| 251 | prop | EffectRateValue | no skill, monster, stage, effect or account table traced to it | ue_formula.md: term missing from the grid engine; no skill, monster or account table gives it to anyone |
| 252 | prop | ElementMasterPercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 253 | prop | ElementResistancePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 254 | prop | FashiDmgAddScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 255 | prop | FashiDmgReduceScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 256 | prop | FinalDamageScale | no skill, monster, stage, effect or account table traced to it | ue_formula.md: term missing from the grid engine; no skill, monster or account table gives it to anyone |
| 257 | prop | FinalHpScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 258 | prop | FinalPetEntityDamageScale | no skill, monster, stage, effect or account table traced to it | ue_formula.md: term missing from the grid engine; no skill, monster or account table gives it to anyone |
| 259 | prop | FixedDamageByMaxHp | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 260 | prop | FixedDmgAdd | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 261 | prop | FixedDmgReduce | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 262 | prop | FixedFinalDamageReduce | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 263 | prop | FixedStatusTypeDmgAdd | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 264 | prop | HuweiDmgAddScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 265 | prop | HuweiDmgReduceScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 266 | prop | KongFuMasterPercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 267 | prop | KongFuResistancePercent | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 268 | prop | ShieldByAttack | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 269 | prop | ShieldByHp | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 270 | prop | ShushiDmgAddScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 271 | prop | ShushiDmgReduceScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 272 | prop | SkillAttack4 | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 273 | prop | SkillCureByAttack | no skill, monster, stage, effect or account table traced to it | ue_formula.md: term missing from the grid engine; no skill, monster or account table gives it to anyone |
| 274 | prop | SkillCureByTargetHp | no skill, monster, stage, effect or account table traced to it | ue_formula.md: term missing from the grid engine; no skill, monster or account table gives it to anyone |
| 275 | prop | SkillDmgAddPerByTargetHp | no skill, monster, stage, effect or account table traced to it | ue_formula.md: term missing from the grid engine; no skill, monster or account table gives it to anyone |
| 276 | prop | SkillFixedAttack3 | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 277 | prop | SkillFixedAttack4 | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 278 | prop | StatusAdd3 | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 279 | prop | StatusAdd4 | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 280 | prop | StatusFixedAdd3 | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 281 | prop | StatusFixedAdd4 | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 282 | prop | StatusTypeDmgAddPer | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 283 | prop | XianzheDmgAddScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 284 | prop | XianzheDmgReduceScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 285 | prop | ZhanshiDmgAddScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
| 286 | prop | ZhanshiDmgReduceScale | no skill, monster, stage, effect or account table traced to it | read by the battle formula, named by no engine; no skill, monster or account table gives it to anyone |
