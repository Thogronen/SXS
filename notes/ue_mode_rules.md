# Open stage types, status sets and statuses: what each does (2026-12-25)

Research only; no code changed. Sources: `data\sxs.db`, client localisation, `decompiled\`, `sim_port\rules\out\rules_all.json`,
and the open rows in [ue_ledger_ranked.md](ue_ledger_ranked.md). Companion to [ue_stage_rules.md](ue_stage_rules.md).
Tags: [table] value from tables, [text] in-game text, [code] read in client code, [inferred] my reading,
[unconfirmed] not checked anywhere. Nothing here was checked in game.

## Short ranking: what to do first
| # | Work | Unlocks | Size |
|---|---|---|---|
| 0 | Fix the ledger: `scripts\ue_ledger.py` line 236 lists every set that is not "left out" as unread, **including built ones** (`!= LEFT` should also skip handled) | Main, Daily Dungeon, Ruin, Monster Conquest (Arrest) rows are stale: their sets 6, 26-28, 31-33, 37 are already built | one line |
| 1 | Fantasia Ascent extra rank offset (not a status set, see below) | 585 stages, a free-income mode | small: compute it from the two ranks (14-row table), both directions |
| 2 | `extract_rules.stage_sets`: allow `Status` (everyone), and accept statuses with no props | sets 112, 113 (complete at once); base for 8, 1, 2, 34 | small |
| 3 | Set 36: ally `FinalDamageReducePercent` with a 3-turn duration | Guild Conquest, 510 stages | small: one prop plus duration |
| 4 | Festival companion boost sets 9-13, 16, 17, 101-109 as a "companion picked" input | 71 Festival boss stages, event only | small: plain stat scales |
| 5 | Split Mirage wave loop (level and round offsets) | 1349 stages | medium, needs waves; a 2-player mode |
| 6 | PvP ramp and damage scales in the grid engine | PvP types | medium; arena/royale already type these; 26030 needs server data |
| 7 | Shared HP, several players, join midway, companion fights, story one-shots | the rest | large or low value |

## Stage status sets and statuses

### Built already (ledger still mentions them)
Sets 6, 26, 27, 28, 30, 31, 32, 33, 37, 111 have no `unsupported` entry in `rules_all.json`. No work needed. Status 26116 itself
(monster healing and shields -100%, [table], [code]) is applied by set 37; it is open only because sets 30/36 rows share it.

### Still unsupported in extract_rules.py
| Set | Mode | Statuses and exact rule [table] | Why rejected | Engine needs |
|---|---|---|---|---|
| 1 | Duel, Free Battle, Tournament 2v2/4v4, Nexus Tournament | All units: 26004 (damage taken from characters -80%, summons -40%, ailment chance -66.66%) and 26030. From turn 12: 26005 (+10% damage per stack, max 99), 26025 (healing and shields -20% per stack, max 4) | `Status (everyone)`; round props other than `StatusDmgAddPer` | everyone-status; `FinalCharacterDamageScale`, `FinalSummonDamageScale`, `AbnormalDebuffRateScale`; round heal/shield fade. Arena rules already hold these numbers |
| 2 | Arena, Guild Clash | same as set 1 | same | same |
| 34 | Guild plunder (`LegionPlunder`, 25 own turns) | same statuses as set 1 | same | same |
| 8 | Savage Epoch (Battle Royale) | All: 26011 (max HP -60%, healing -60%, shields -40%). From turn 4: 26017 (+20% damage per stack) | `Status (everyone)` | allow `MaxHpScale`, `FinalCureScale`, `FinalShieldScale` on both sides. `royale.rs` types the same numbers |
| 14 | Bond Odyssey (companion dispatch fights) | Companions only: 26018, `DmgAddPercent` +10% | only companions | companion units; no engine fights with them |
| 15 | Story Battles (2 stages) | Knight: 26020, Mage: 26019 = crit rate +100%, `DmgReducePercent` +100%, flat ATK +250,000,000 (scripted one-shot) | props not in `STAGE_ALLY` | add the three props, or leave out as scripted |
| 36 | Guild Conquest | Players: 24691, `FinalDamageReducePercent` 9900 for 3 turns (component: rate 100%, no HP threshold, unlimited count) | prop not in `STAGE_ALLY` | the prop and a duration. Monsters also carry 26116 |
| 112 | Event random boss (5 stages) | Mage: 26141, damage taken -10%. All: 26144, **no props and no components beyond the status itself** | `Status (everyone)` | ignore 26144 [inferred: it is only the on-screen marker] |
| 113 | Event random boss (5 stages) | Warrior: 26142, damage dealt +10%. All: 26145, same kind of marker | same | same |

26030 ("Beauty of Balance II") scales skills by the server's average skill rank and by damage per hit [code, see ue_stage_rules.md].
The server-day average is in `TbAvgSkillRankInfo`, so an engine could take the server day as input [unconfirmed].

### Festival boss companion boosts (given by the chosen companion, not by the stage)
`TbActivityFestivalBossNpcInfo.BuffId` is the set id [table; code for the lookup]. All allies (player, summons, companions), permanent.
| Boost | Sets (older / newer) | Prop |
|---|---|---|
| ATK +20% / +10% | 10, 101 / 13, 106 | `AttackScale` |
| DEF +20% / +10% | 11, 102 / 17, 107 | `DefenceScale` |
| HP +20% / +10% | 103 / 16, 108 | `MaxHpScale` |
| SPD +20% / +10% | 104 / 9, 109 | `SpeedScale` |
| damage +20% | 105 | `StatusDmgAddPer` |
| damage +20% (does nothing against monsters) | 12 (status 26015) | `FinalCharacterDamageScale`, which the formula only applies to player-type targets [code]; suspected game bug, untested |

Engine: all props but the last are already in `STAGE_ALLY`. `stage_sets()` only loops over sets used by `TbStageInfo.Status`, so
it must also read these from the NPC table and take the companion choice as input.

## Stage types

Turn limits (`MaxRound`, or own turns `PlayerRoundLimit`) are already read by `export_stage.py`. "Team" below means `SupportTeam`
or `MaxPlayerAmount` > 1 [table]; no engine plays several players. `UsePlayerHp` = 1 presumably means the fight starts from your current HP [unconfirmed].

### Everyday solo modes
| Type | In-game name | Rules [table] | Still missing |
|---|---|---|---|
| Main (2644) | map fights | sets 6, 32, 33; 3 stages for 6 players; 124 allow a team | nothing rule-wise; 3 monster stages lack stats |
| DailyDungeon (1940) | Daily Dungeon | 30 turns; sets 26, 27, 28; team | nothing rule-wise (team play aside) |
| Ruin (104) | Temple Ruins [text] | sets 32, 33; 15-25 turns | 1 monster stage lacks stats |
| NormalMaterial (120) | name unconfirmed (stage e.g. "Dread Hollow") | 68 have up to 3 waves | waves in the grid engine |
| BattleStele (74) | name unconfirmed | 20/25 turns; 39 allow a team | 8 monster stages lack stats |
| StoneCastle (50) | name unconfirmed (stage e.g. "Ancient Fortress") | 15/20 turns | 9 monster stages lack stats |
| StoryFight (116), ChallengeStory (1) | Story Battles | sets 15, 31; scripted | proposed to leave out, not agreed |

### Shared bosses
| Type | In-game name | Rules | Engine needs |
|---|---|---|---|
| Arrest (164) | Monster Conquest [text] | up to 10 players, join midway, 10 own turns each, set 37 (monsters cannot heal or shield) [table] | shared boss HP (`GameMonsterShareComponent`; server keeps `ShareValue`/`ValueMax` [code]). A solo damage-share estimate needs nothing new |
| LegionBoss (510) | Guild Conquest [text] | join midway, 50 own turns, set 36; 2 attempts a day; you are out when defeated or out of turns [text]. After each floor the guild picks one of three random boosts that stack until the weekly reset [text] | set 36; shared HP; floor boosts as input (boost values not looked up) |
| JointStrike (1349) | Split Mirage [text] | team up with a player of another class branch [text], 15 turns; waves get stronger and the turn limit shrinks [text]. `TbJointStrikeInfo`: `LevelOffset` per wave band (up to +5), `RoundOffset` e.g. -2 at wave 13, -3 at 25, -5 at 37 or 49; endless mode [table] | wave loop applying both offsets; partner. Whether offsets add up or replace each other is [unconfirmed] |
| DemonBattlefield (585) | Fantasia Ascent [inferred from the "DemonBattle" score text] | 15-25 turns, no team. **Extra rank offset on top of the normal one** [code, `BattleFormulaHandler` ~527]: factor `1 + abs(scale(src) - scale(tgt)) / 10000`, multiplied if the attacker's rank is higher, else divided; `scale` = 0 up to Bronze, 0.4 Silver, 1.0 Gold and up [table `TbDemonBattlefieldFightRankOffsetDamageInfo`]. It applies both ways | this term computed from the two ranks. `battle.rs` has a `fantasia_rank_scale` input that multiplies only the player's damage, but I found nothing in the repo that sets it; `export_stage.py` does not produce it. See also [fantasia_ascent.md](fantasia_ascent.md) |
| VoidFissure (225) | Void Rift [text] | 30 turns, team, 5 layers. `TbStagePartInfoVoidFissure` `Percent` 0.6, 0.5, 0.4, 0.3, 0 with `NextStage`; `TbVoidFissureLayerMininumInfo` layer 2/3/4 at 3/6/15 | each layer is a normal stage. `Percent` reads as **the chance the next layer opens**, with a guarantee [inferred], not a boss health layer as the ledger says |
| ActivityFestivalBoss (71) | Monster Conquest F1... [text] | 15 turns, set 30 (built); layers with `LevelOffset` -14 to +7, repeat layers [table]; companion boost above | companion boost input |
| MapDemonBattle (4) | probably Demonbind Tower [unconfirmed] | 20 turns, extra entities on the stage | nothing found beyond the stage itself |
| DemonKing (1) | Raid: Chaos Tyrant [text] | 25 turns, team | several players |

### PvP (no monsters in the table)
| Type | In-game name | Rules |
|---|---|---|
| Arena | Arena | set 2, 25 turns |
| LegionFight | Guild Clash [inferred] | set 2, 25 turns |
| LegionPlunder | guild plunder, name unconfirmed | set 34, 25 own turns |
| PlayerDuel, FreeBattle | Duel [unconfirmed], Free Battle | set 1, 100 turns |
| TeamChallenge2V2/4V4 | Tournament (Saturdays, elimination) [text] | set 1, 100 turns |
| DomainTeamChallenge2V2/4V4 | Nexus Tournament (every two weeks) [text] | set 1, 100 turns |

Engine needs: an opponent build instead of a stage, set 1/2/34 rules, and team play for 2v2/4v4.

### Events, companions and other
| Type | In-game name | Rules [table] | Engine needs |
|---|---|---|---|
| None (953) | rows with no type, use unknown | 6 with waves; 182 allow a team | unknown |
| NpcAdventure (880) | Bond Odyssey | companions fight, set 14, 15 turns | companion units |
| ActivityRandomBoss (23) | event boss | 10 turns, sets 111-113, team | item 2 above |
| ActivityDomainBoss (4) | event boss (stage "Whimsical Mimic") | 10 turns, team; difficulty 0-13 scales boss HP/ATK/DEF/SPD by about 1.05 per step (2.61x at 13); `TbActivityDomainBossPropCorrectionInfo` adds props by rank and level | difficulty and correction as inputs |
| ActivityFunnyBoss (1) | "Smack the Dev!" | 15 turns, set 30, team; `OuterBossHpScale` 200000 | nothing for a solo estimate [unconfirmed what the HP scale does] |
| BattleRoyale (5) | Savage Epoch | 40 turns, set 8, team; own buff list (`TbBattleRoyaleFightBuffInfo`, not covered) | runs in `royale.rs` with typed scales |
| SecretArea (7) | Crucible of Hieromon [text] | 10 turns, team; rewards by damage dealt [text] | damage total only. The engine's Crucible boss stats are reported wrong in [crucible_compare.md](crucible_compare.md) section 3 |
| DemonInvade (8) | Chaos Invasion [text] | 15-25 turns, team | several players |
| KoNoSuBaCommonStage (5) | collab story battles | 30 turns, team | several players |

Not in the open list but event-only and unread: `ActivityDifficultyChallenge` picks from 90 buffs in `TbActivityDifficultyChallengeBuffInfo`.

## Skills extract_rules.py flags (56, `meta.flagged`)
These are skills, not mode rules.
| Ids | Reason |
|---|---|
| 10216-10239, 10270-10273 (28) | entity has no decoded component; unnamed |
| 10706-10729 (24) | status has no component; unnamed |
| 10133 Blast Spirit: Lava Bomber | summon placed as a grid item |
| 10134 Ember Flare: Scorching Flint | status 25149 `KillSkill+Prop` (partial) |
| 10185 Flickering Blade - Pyre Monarch | `FightSkillExtSkill` |
| 10187 Hexed Blast - Eclipse Wraith | `FightSkillBehAttachOperate` |

Whether any player can have the unnamed ids was not checked.
