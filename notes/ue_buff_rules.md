# Temporary effects (TbStatusEffectInfo): how they become fight statuses

Written 2026-12-25. Read-only analysis; no engine file was changed. 175 rows: **160 give a fight status** (the ledger's list), 15 are map or minigame only.
Evidence tags: **[table]** read from `data\sxs.db` / decoded entities, **[code]** client C# in `decompiled\`, **[inferred]**, **[unconfirmed]**.
Effect names are the game's `entry_<id>_name` strings; stat names come from `data\game_names.csv`. Values are `TbEntityProp.PropFactors` / 100 (10000 = 100%). Builds on [ue_stage_rules.md](ue_stage_rules.md) and facts RC014.

## Common rules (all groups)

1. **Status:** each id in `FightStatusIds` is a fight status on the owner; its stats are `TbEntityProp.PropFactors` of that id, evaluated at skill level 1, rank 1, no sub rank [code: `CookingExtraInfoBuff`, the client's preview]. The rows also point at level tables (`GroupLevelPropId`, `RankPropId`); that the server applies them flat like the preview does is [inferred].
2. **Which fights** [code: `StatusEffectInfoParser.IsStatusEffectActiveForStage`]: map the stage type through `TbStatusEffectScopeInfo.StageTypes` to a scope id. `All` = every stage; `ActivateOnly` = stage type is in one of `Scopes`; `DeactivateOnly` = stage type is in none of `Scopes`.
   - Scope 1 (Arena) covers the player duel, Arena, team challenges and Free Battle. Scope 98 is a long "other battles" list (Raid, Domain and event bosses, map monsters, Guild fights, mop-ups ...). So `[1,98]` + `DeactivateOnly` leaves: scopes 2-10 stage types plus any stage type in no scope [table]. Take the list from the table, not from this summary.
3. **Length inside a fight:** the status has `RoundTarget` Applicator, `DurationRound` -1: the whole battle [table].
4. **Stacking:** `MaxStackedCount` 1, one stack per status [table]. Gaining the same effect again resets its uses; it does not add [code: `PlayerStatusEffectManager.GainStatusEffect` + `Reset`].
5. **Uses:** `MaxActivateTimes` = number of battles it survives in stages where it works (`-1` = no limit). `IsReduceOncePerPlay` true = one use per whole run, not per battle. `TbStageInfo.IsReduceStatusEffect` = 0 marks stages that consume nothing (426 of 1,940 Daily Dungeon stages, 20 Story fights) [table]. The counting itself is server side [unconfirmed]; the client only holds `ActivedTimes` and `OccupiedFightIds`.
6. **How many at once** (`TbGameSettings.SameHaveStatusEffectTypeMaxCountDic`): from dishes 1 Buff (Debuff unlimited); from the map 1 Buff and 3 Debuffs [table]. For dishes the client counts across all fight types: a second dish replaces the running one even if it works elsewhere [code: `PlayerOperUtils.UseCookingWithBuffLimitCheck`]. So at most one dish effect and one statue effect coexist. The map-side replacement rule is enforced by the server [unconfirmed].
7. **Owner:** the effect is stored per player and travels in `PlayerSnapshotData.StatusEffectDatas` [code]. Whether it also applies to your Companions, Fantomons or summons is **[unconfirmed]**; apply to the player unit only until measured. Whether a defender's snapshot brings it into PvP does not matter for dishes and statues: none works in scope 1.
8. **Combining** [code: `BattleFormulaHandler`]: the stats add to the unit's status props like any other fight status. `Dish DMG Boost` / `Dish DMG RES` are a separate factor: `damage * (1 + boost) / (1 + RES)` (lines 418-443).

## Engine derivation (the one rule that covers all 160)

```
for each active effect e of the player unit, in a stage of type T:
    if not active_for_stage(e, T): skip            # rule 2
    for s in e.FightStatusIds: add status s, 1 stack, whole battle, props = PropFactors(s)
    after the battle, if TbStageInfo.IsReduceStatusEffect: uses += 1   (per run if IsReduceOncePerPlay)
    drop e when MaxActivateTimes >= 0 and uses >= MaxActivateTimes
input: which e are active (account state); legal sets follow rule 6
```
Only one status needs a component besides stats (effect 20). The other 159 are a plain `FightStatusPropComponent` [table].

## Group A: dish effects (114, ids 7520-7961), source = eating the dish
Source: `TbCookingInfo` with `Type`=Buff, `EffectInfos.Buff.StatusEffectId` (equal to the dish's item id) [table]. All `ActivateOnly`, Buff. Dishes may also carry a permanent `Prop` stat; that is not a temporary effect. Ids 7950-7961 (12 dishes) have no English name, shown below in Chinese: they account exactly for facts.md RC014's 102 against 114 rows (group by group), so likely unreleased [inferred]. 7525 also has only a Chinese name. **Check the release gate before showing these.**
Rule: `active dish d -> effect d; scope = effect.Scopes; uses = effect.MaxActivateTimes (per run for Daily Dungeon)`.

#### F2: Terrain Quest, 1 battle(s) (52 dishes)

Stir-Fried Cabbage (7520): ATK Boost +20%; Adventurer's Special Platter (7521): ATK Boost +30%; 梦幻一周年 (7525): Dish DMG Boost +50%, Dish DMG RES +50%; Imperial Green Zongzi (7526): HP Boost +40%; Gilded Mooncake (7527): ATK Boost +30%, Accuracy +15%; Jelly Bean Pals (7550): DEF Boost +10%; Meat & Veggie Pot (7553): SPD Boost +10%; Honeyed Roast (7554): ATK Boost +20%; Kanstein Burger (7555): DEF Boost +20%; Sweet 'n' Sour Meat (7556): SPD Boost +20%; Sunshine Scramble (7558): Block Rate +30%; Rounberry Cake (7559): Healing Boost +30%; Royal Meat Pizza (7560): Dish DMG Boost +40%; Truffle Cake (7561): Crit Rate +40%, Crit DMG +60%; Mushroom & Meat Skewers (7600): SPD Boost +10%; Prickly Refresher (7602): ATK Boost +10%; Fruit-Glazed Stew (7604): Crit DMG +20%; Tagine Pot Stew (7605): Dish DMG RES +20%; Roast Meat with Chestnuts (7606): DEF Boost +20%; Toasted Sweet Nut (7607): Block Rate +20%; Curry Feast (7609): SPD Boost +30%; Dance of Transcendence (7610): Healing Boost +40%; Moonlight Delight (7611): HP Boost +40%, Dish DMG RES +40%; Ocean Greens (7650): SPD Boost +10%; Classic Ramen Bowl (7654): Healing Boost +20%; Fish Tempura (7656): Dish DMG Boost +20%; Classic Takoyaki (7658): Crit Rate +30%; Lucky Sashimi (7659): Dish DMG Boost +30%; Ocean Gem Sashimi (7660): Crit Rate +40%; Buttery Lobster Bake (7661): DEF Boost +40%, Block Rate +40%; Grilled Flatbread (7700): HP Boost +10%; Victory Feast (7708): DEF Boost +30%; Surf & Turf Hotpot (7710): Dish DMG RES +40%; Golden Dumplings (7711): ATK Boost +40%, Dish DMG Boost +40%; Starlit Greens (7750): SPD Boost +10%; Fruit Soup (7752): ATK Boost +10%; Legion Roast (7754): Crit Rate +20%; Floral Meat Roll (7755): SPD Boost +20%; Caramelized Radiance (7759): ATK Boost +30%; Radiant Parfait (7760): HP Boost +40%; Ocean Jelly Delight (7800): SPD Boost +10%; Golden Pumpkin Pie (7802): DEF Boost +10%; Chocolate Lava Bites (7804): Healing Boost +20%; Pop Soda (7805): SPD Boost +20%; Sizzling Fruit Jam (7853): Block Rate +10%; Dragonfire Grilled Shrimp (7857): Dish DMG Boost +20%; Apple Tart (7900): HP Boost +10%; Amber Jam Cake (7904): HP Boost +20%; Prismo Medley (7911): DEF Boost +40%, Dish DMG RES +40%; 干硬黑面包 (7950): DEF Boost +10%; 压缩餐饼 (7951): DEF Boost +10%; 战斧肉排套餐 (7961): HP Boost +40%, Healing Boost +40%.

#### F3-8: Fantasia Ascent and Bond Odyssey, 2 battle(s) (22 dishes)

Wonder Skewers (7522): Dish DMG Boost +25%; Wonder Hotpot (7523): Dish DMG RES +35%; Skyreach Jelly (7524): SPD Boost +20%; Stewed Meat and Potatoes (7552): DEF Boost +10%; Mushroom Soup (7601): ATK Boost +10%; Verdant Sushi (7651): SPD Boost +10%; Braised Meat and Beans (7701): HP Boost +10%; Soy-Braised Meat (7705): HP Boost +20%; Braised Meatballs (7707): ATK Boost +20%; Pineapple Hot Dog (7809): Block Rate +30%; Starry Mousse (7811): ATK Boost +40%, Dish DMG Boost +40%; Dragon Fruit Bisque (7851): HP Boost +10%; Vanilla Ice Cream (7852): SPD Boost +10%; Spicy Prawns (7854): Crit Rate +20%; Crystal Fruit Roll (7859): DEF Boost +30%; Frostflame Dance (7860): Dish DMG RES +40%; Prismo Platter (7901): ATK Boost +10%; Amber Cucumber Soup (7905): HP Boost +20%; Pink Diamond Pork (7908): HP Boost +30%; 苔味营养膏 (7952): HP Boost +10%; 膨化薯味棒 (7955): Block Rate +20%; 辣味风干肉条 (7960): ATK Boost +40%.

#### F4: Daily Dungeon, 1 dungeon run(s) (22 dishes)

Cheerful Greens (7551): DEF Boost +10%; Rounberry Wine (7557): SPD Boost +20%; Classic Steak (7603): ATK Boost +10%; Solar Halo (7608): Healing Boost +30%; Ocean's Bounty Platter (7655): Block Rate +20%; Brined Tofu (7702): HP Boost +10%; Honeyed Bean Cake (7704): Dish DMG Boost +20%; Braised Meat & Tender Bamboo (7706): ATK Boost +20%; Crispy Gold (7709): Crit Rate +30%; Cloud Sauté (7751): Crit DMG +10%; Cloudfruit Tart (7757): SPD Boost +20%; Dream Cake (7761): ATK Boost +40%, Dish DMG Boost +40%; Sweet Sandwich Cookie (7801): Block Rate +10%; Snowcap Float (7807): Healing Boost +20%; Volcano Broth (7855): Crit Rate +20%; Arctic Shrimp Medley (7858): ATK Boost +30%; Diced Fruit Pilaf (7902): ATK Boost +10%; Amber Cheese Casserole (7907): Block Rate +20%; Moon Amid Stars (7910): Crit Rate +40%; 芥菜面饼 (7953): DEF Boost +10%; 肉丁什锦炒饭 (7956): HP Boost +20%; 果芯巧克力 (7958): Dish DMG Boost +30%.

#### F6: Raid: Chaos Tyrant, 1 battle(s) (15 dishes)

Oden (7652): SPD Boost +10%; Sunny Stew (7758): Crit Rate +30%; Plush Pudding (7803): ATK Boost +10%; Pumpkin Honey Jelly (7806): Crit Rate +20%; Crystal Milkshake (7808): Dish DMG Boost +30%; Meteor Splash (7810): ATK Boost +40%; Dragon Fruit Salad (7850): Dish DMG Boost +10%; Golden Shrimp Balls (7856): Dish DMG Boost +20%; Frostflame Fusion (7861): SPD Boost +40%, Accuracy +40%; Azurite Riceball (7903): ATK Boost +10%; Blue Crystal Drops (7906): ATK Boost +20%; Pink Diamond Cucumber (7909): SPD Boost +30%; 双果特饮 (7954): Dish DMG Boost +20%; 莓果软糖 (7957): Crit DMG +20%; 全料三明治 (7959): ATK Boost +30%.

#### F5: Crucible of Hieromon, 1 battle(s) (1 dish)

Emerald Noodles (7703): SPD Boost +10%.

#### F7: Split Mirage, 6 battle(s) (2 dishes)

Sky Roll (7753): Healing Boost +10%; Runic Conch Slices (7756): Dish DMG RES +20%.

## Group B: statue blessings (33, ids 100-138), source = praying at a statue
Source: map entity component `StageResultAwardStatusEffectComponent` (list of effects), rolled by `StageResultPeriodicityRandomAwardComponent` through `TbMapPeriodicityRandomAwardInteractionInfo` (group 1, award group 2: list index 0/1/2, weights 5/25/70) [table]. All Buff, 1 battle, `DeactivateOnly [1,98]`.
Rule: `statue -> one of its first three effects, weights from TbMapPeriodicityRandomAwardInteractionInfo`.

| Statue | Divine Descent (+40%, weight 5) | Divine Blessing (+20%, weight 25) | Divine Gaze (+10%, weight 70) | Stat |
|---|---|---|---|---|
| Statue of Lunar Sage (entity 6570) | 100 | 110 | 120 | HP Boost |
| Statue of Wise Mage (entity 6571) | 101 | 111 | 121 | ATK Boost |
| Statue of Nameless Warrior (entity 6572) | 102 | 112 | 122 | DMG Bonus |
| Statue of Rock Brawler (entity 6573) | 103 | 113 | 123 | Crit Rate |
| Statue of Armored Knight (entity 6574) | 104 | 114 | 124 | DEF Boost |
| Statue of Skyhawk (entity 6575) | 105 | 115 | 125 | SPD Boost |
| Statue of Veggie Hero (entity 6579) | 106 | 116 | 126 | DEF Boost |
| Frost Saintess Statue (entity 6580) | 127 | 128 | 129 | ATK Boost |
| Frost Champion Statue (entity 6581) | 130 | 131 | 132 | Crit Rate |
| Ember Saintess Statue (entity 6582) | 133 | 134 | 135 | DMG Bonus |
| Flameplume Champion Statue (entity 6583) | 136 | 137 | 138 | SPD Boost |

- Lunar Sage .. Skyhawk statues (6570-6575) stand on maps 11-17 and some 420xx sub-maps; the Monoliths (6560-6564) have the component with an empty list and grant nothing; the four Saintess / Champion statues only on map 21 (Ignis); Veggie Hero (6579) is in no map instance found [table].
- Veggie Hero uses groups 3 and 1: group 3 rows are loot, group 1 the blessing.
- Ignis statues list a fourth entry (31 or 32, group C below) that no periodicity row selects. How it is granted is [unconfirmed].

| Id | In-game name | Fight values |
|---|---|---|
| 100 | Divine Descent - Lunar Sage | HP Boost +40% |
| 101 | Divine Descent - Wise Mage | ATK Boost +40% |
| 102 | Divine Descent - Nameless Warrior | DMG Bonus +40% |
| 103 | Divine Descent - Rock Brawler | Crit Rate +40% |
| 104 | Divine Descent - Armored Knight | DEF Boost +40% |
| 105 | Divine Descent - Skyhawk | SPD Boost +40% |
| 106 | Divine Descent - Veggie Hero | DEF Boost +40% |
| 110 | Divine Blessing - Lunar Sage | HP Boost +20% |
| 111 | Divine Blessing - Wise Mage | ATK Boost +20% |
| 112 | Divine Blessing - Nameless Warrior | DMG Bonus +20% |
| 113 | Divine Blessing - Rock Brawler | Crit Rate +20% |
| 114 | Divine Blessing - Armored Knight | DEF Boost +20% |
| 115 | Divine Blessing - Skyhawk | SPD Boost +20% |
| 116 | Divine Blessing - Veggie Hero | DEF Boost +20% |
| 120 | Divine Gaze - Lunar Sage | HP Boost +10% |
| 121 | Divine Gaze - Wise Mage | ATK Boost +10% |
| 122 | Divine Gaze - Nameless Warrior | DMG Bonus +10% |
| 123 | Divine Gaze - Rock Brawler | Crit Rate +10% |
| 124 | Divine Gaze - Armored Knight | DEF Boost +10% |
| 125 | Divine Gaze - Skyhawk | SPD Boost +10% |
| 126 | Divine Gaze - Veggie Hero | DEF Boost +10% |
| 127 | Divine Descent - Frost | ATK Boost +40% |
| 128 | Divine Blessing - Frost | ATK Boost +20% |
| 129 | Divine Gaze - Frost | ATK Boost +10% |
| 130 | Divine Descent - Glacial | Crit Rate +40% |
| 131 | Divine Blessing - Glacial | Crit Rate +20% |
| 132 | Divine Gaze - Glacial | Crit Rate +10% |
| 133 | Divine Descent - Ember | DMG Bonus +40% |
| 134 | Divine Blessing - Ember | DMG Bonus +20% |
| 135 | Divine Gaze - Ember | DMG Bonus +10% |
| 136 | Divine Descent - Flameplume | SPD Boost +40% |
| 137 | Divine Blessing - Flameplume | SPD Boost +20% |
| 138 | Divine Gaze - Flameplume | SPD Boost +10% |

## Group C: Statue of Witch curses (11 ids 0-6, 10-13) and Power of Blight (20)
Source: Statue of Witch (entity 6620, maps 11-14) [table]. Two ways: the daily cursed-statue roll (`TbMapPeriodicityRandomAwardInteractionInfo` group 1, award group 1, weights out of 100: Adversity Ahead I-IV 16 each, Power of Blight 14, loot 22) and the story progression `TbWitchInfo` (grants Witch's Curse 0-6, chosen by how many times the witch has been activated) [table; the link index -> effect is consistent on both sides]. All Debuff, 1 battle. 0-13: `DeactivateOnly [1,98]`. Map limit: 3 debuffs.

| Id | In-game name | Fight values |
|---|---|---|
| 0 | Witch's Curse | ATK Boost -50% |
| 1 | Witch's Curse | ATK Boost -50%, DEF Boost -50% |
| 2 | Witch's Curse | Bonus DMG Reduction -50%, Increased DMG Taken +50% |
| 3 | Witch's Curse | DEF Boost -30% |
| 4 | Witch's Curse | ATK Boost -50%, DEF Boost -50%, SPD Boost -50% |
| 5 | Witch's Curse | SPD Boost -50% |
| 6 | Witch's Curse | ATK Boost -50% |
| 10 | Adversity Ahead I | ATK Boost -50% |
| 11 | Adversity Ahead II | DEF Boost -50% |
| 12 | Adversity Ahead III | SPD Boost -50% |
| 13 | Adversity Ahead IV | HP Boost -50% |
| 20 | Power of Blight | ATK Boost -50%, DEF Boost -50%, HP Boost -50%, SPD Boost -50% |

- **Witch's Curse (id 2), "DMG taken +50%"** carries both Bonus DMG Reduction -50% and Increased DMG Taken +50%. Lines 490-491 give `(1 + bonus + taken) / max(1 + reduction, 0.1)`, so alone this is **x3 damage taken**, not x1.5. Text and formula disagree: [unconfirmed], measure in game before trusting either.
- **Power of Blight (20):** Debuff, `ActivateOnly [2,3,4,7,8]` (Terrain Quest, Fantasia Ascent, Daily Dungeon, Split Mirage, Bond Odyssey), 1 battle. Its only fight status also has `FightStatusMoveNearComponent`: rate 70%, on a move casts skill 11840 (thunder) with BasePercent 1.0 around the bearer, hitting friend or foe within 1 grid. Skill 11840 has no `PropFactors` of its own: its damage comes from level and rank scaling (GroupLevelPropId 3, RankPropId 2010) [table; damage amount unconfirmed]. Its `NotifyStatusUpdateType` is CharacterDie [unconfirmed meaning]. Besides the thunder, its props give ATK, DEF, HP and SPD -50%.

## Group D: Chaos Corruption (23)

| Id | In-game name | Fight values |
|---|---|---|
| 23 | Chaos Corruption | HP Boost -10% |

Debuff, `ActivateOnly [2]` (Terrain Quest), no use limit. **No granter found** in tables or entity data: probably server or event code [unconfirmed]. Engine: apply only as a manual input.

## Outside the 160 (no fight status; no fight engine needs them)
- **Map zones** 30 Heat Alert, 33 Scorching Heat, 34 Freezing Cold: `TbMapAreaInfo.AreaStatusEffect` (Cinder Ridge lava; Ignis fire and ice areas). `LimitCondition` blocks them: 30 with at least one of item 61928, 33 while Divine Frost (32) is held, 34 with 4456 or 4459 [table; what those ids are was not traced].
- **Divine Flame / Frost** 31, 35, 32 (36 s, map only) and **Cold** 36: 31/32 are listed on the Ignis statues; 35 and 36 have no granter found. All are removed on leaving the map (`Params` LeaveMap).
- **Hide-and-seek** 1101-1108: `TbHideAndSeekItemInfo` grants 1101, 1103, 1104, 1108; 1102, 1105-1107 have no granter. Minigame map statuses, `All`.

## Open / unconfirmed
- Server-side use counting and replacement (rules 5, 6); owner units (rule 7); Curse id 2 multiplier; Ignis statue fourth entry; granter of 23, 35, 36; Veggie Hero placement.
- "No granter found" comes from a table and entity scan, so it is not proof of absence.
- Stage types that are in no scope would accept `DeactivateOnly` effects; this follows the code but was not checked in game.
