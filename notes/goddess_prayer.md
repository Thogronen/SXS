# Goddess Prayer (skill gacha): what Stellatie buys, and when to stop

Script: `python scripts\goddess_prayer.py C:\Github\SXS\data [profession] [target_rank] [runs]` (default Fashi = mage Class I, rank 9). Shared loader `scripts\sxs_common.py`.
Labels: **V** = read from a client table or client code. **C** = my reading of client code. **I** = inference (the server rolls the prayer; its code is not in the client). **U** = unknown.

## 1. What one prayer is
- Standard Prayer = `TbGachaInfo` Skill, chest 6000, cost 1 Stellatie (110), reward rule 20000, +1 point of item 251 per prayer. Open counts 1/10/100. (V)
- Premium Prayer = SkillSenior, chest 6002, cost 1 Covenite (118), rule 21000 (same weights), +1 point of item 253. (V)
- Rule 20000 rolls one of four items: Legendary skill 1%, Epic skill 7%, Rare skill 22%, "Skill Shard x3" 70%. Pity index 70/30/10/0. (V)
- Published effective rates after pity (`TbGachaPityProbabilityInfo`, Skill and SkillSenior identical): Legendary 2.41%, Epic 7.90%, Rare 24.00%, shard drop 65.69%. (V)
- UI text: Rare-or-better guaranteed every 10 prayers, Epic-or-better every 30, Legendary every 70; counters are shared across classes, separate for Standard and Premium, and reset when you get that quality. (V)
- My own counter simulation gives 1.98 / 7.8 / 23.7 / 66.6%, close but not the table. I use the table as truth and treat the sim as a low case. (U why they differ)

## 2. A drop is just shards
- Duplicate conversion (UI text): Rare 10 shards, Epic 30, Legendary 90. These equal `TbSkillRankInfo.Piece` of the first rank of Blue / Purple / Orange, so a skill is a shard counter, and a new skill is the same as that many shards. (V)
- A "Skill Shard x3" drop is 3 pieces of one skill (piece item id = skill id + 2000, `Formula.GetPieceIdBySkillId`). (V code). Which skill it picks is uniform over the class pool: (I)
- **Expected value per prayer: 8.91 shard-equivalents** from the published rates (2.41%x90 + 7.90%x30 + 24%x10 + 65.69%x3). Low case 8.5. (V rates, I the shard equivalence)
- So **1 Stellatie = 100 Dawnium = about 8.9 shards = 11 Dawnium per shard**, or about 10 with the rebates below.

## 3. Ranks, shards, badges (`TbSkillRankInfo`, all V)
- `Piece` is cumulative: rank r to r+1 costs `Piece[r+1] - Piece[r]` shards (`SkillRankInfoParser.GetRankUpPiece`). No Rolla or other cost (`CostMoney` 0 at all 34 ranks).
- Quality is set by rank: Blue 1-2, Purple 3-5, Orange 6-9, Gold 10-15, Red 16-23, Rainbow 24-34. A skill's total shards = `Piece[rank]`.
- Cumulative shards: rank 6 (Orange start) 90, 9 (Orange top) 270, 10 (Gold start) 330, 15 780, 16 870, 23 1,710, 24 1,830, 34 3,630.
- `Badge` column = `Piece`/5 at every rank. Each rank earned on a skill of class X pays its Badge difference once into class X's badge item (Mage Badge 351 for Fashi), claimed when you open that class's panel (`ProfessionSkillBadgeRewarder`, C). So **every shard you rank up is worth 0.2 badges**, whether or not the skill is in your loadout.
- Badges buy class levels (`TbProfessionLevelCostInfo`): Fashi 405 badges to level 18, 480 to level 20, 685 to 25, 910 to 30, 1,425 to 40, 2,015 to 50; per-level cost 40-45 around level 21-30. One Stellatie = 1.78 badges, so about 22 Stellatie per class level at level 21+ if every shard is ranked. (V costs, C that badges are the only use)
- Class stat curves differ: at level 20, class prop 3061 (Fashi) gives 660 raw MaxHp, class prop 3064 (Shushi) 1,490, 3066 (Class III) 3,002 (`data\level_props.csv`). So a badge of a higher class buys more stats than a Fashi badge. (V)
- Loadout is 4 active + 4 passive slots (`TbGameSettings.SkillTypes`), 7 saved plans. (V)
- Skill slot levels (`TbSkillSlotUpgradeMaterialInfo`, `TbSkillSlotUpgradeBlessInfo`) cost Battle Essence (42200), are keyed by slot index not by skill (`GetSkillSlotLevel(skillType, slotIndex)`), and are capped by player level / season. They are independent of prayers and of class changes. (V costs, C keying)

## 4. Skill pool per class (V, `TbProfessionBaseInfo.Skills` x item quality)
| Class | Skills | Rare / Epic / Legendary |
|---|---|---|
| Fashi (mage, Class I) | 26 | 9 / 9 / 8 (4 active + 4 passive Legendary) |
| Zhanshi (warrior, Class I) | 26 | same counts |
| Shushi, Xianzhe (mage Class II) | 11 each | 3 / 4 / 4 |
| Class III | 10 | about 3 / 3 / 4 |
| Class IV | 12 | 4 / 4 / 4 |
Class I mage has exactly 8 Legendary skills, the same as the 8 loadout slots.

## 5. Which pool a prayer draws from
- Standard: "your chosen class and its prerequisite classes". Premium: "exclusively your chosen class". (V UI text) You pick the class in the panel (`SelectedProfession`), so you can pull for any class you have unlocked.
- Rule family per class (V table, I meaning): every class has `GachaPityRewardInfo`, e.g. Fashi Standard = rules [20002, 20020, 20022] up to cumulative counts [10, 30, no limit]; Shushi Standard = [20005, 20025] [10, no limit]. Rule 20002 (first 10 for Fashi): Legendary slot is the fixed list {10003, 10031} (Fashi Legendaries), Epic slot the fixed list {10001, 10006, 10013}, pity [70,10,10,0]. Rule 20020 (to 30): Legendary again from {10003, 10031}, pity [30,30,10,0]. Rule 20022 (rest): all four slots filtered to Fashi only. Class II rules 20005/20025: first 10 prayers Legendary slot = Shushi only, the rest generic; then a Shushi-only rule. I read these as a per-class beginner ramp and a "class pity" rule; the client has no reader of this, so the counters are server side. (I)
- Class pity (V UI text and `TbGameSettings.RankSkillGachaSettings`): above Class I, after you receive N skills (or shards) of the same quality from lower classes, the next one is guaranteed from your highest class. Classes up to IV: shards every 8, Rare 8, Epic 8, Legendary 4. Class V and up (default settings): all every 4. Class I prayers do not accumulate it. (V settings, I for exact trigger)
- Wishlist: at Class VIII you can pick 4 preferred classes (`SkillGachaCustomSelectionSettings`). Not relevant now. (V)

## 6. Rebates (all V from `TbAchievementRawInfo`)
- Standard score: 200 points once gives chest 6800 (pick one of 16 Class I skills, the item shows 10003 and 10031 among them); from 250 up every 50 points (50 prayers) pays 5 Covenite = 5 Premium prayers. **+10% prayers.**
- Standard prayer-count rewards: 3 each of Iron Hammer, Gold Pickaxe, Worn Knuckles at 10/20/30, then 2 Rare/Epic/Legendary Auroral Badges per 10 prayers in a repeating pattern: about 3% of spend at Vault prices (C).
- Premium points (253): every 50 points 1 Skill Shard Voucher (item 4, shown "Money"; converts through chests 6810-6820, a pick-your-shard chest by class, details U).
- Net: about 13% back; use **about 10 Dawnium per shard** at steady state.

## 7. Class change and promotion: what carries over
- **Promotion (Class I to Class II):** needs Fashi level 18 and total class level 20. (V) Skills of lower classes stay in the pool of the higher class ("prerequisite classes", V text) and `TryGetRandomSkillMap` walks the `PrePro` chain, so they stay yours. (V)
- **Class change** (`FreedomProfession`, from Class II on; `IsMetFreedomChangeCondition` needs rank >1): V.
  - Moves you to another class of the same rank or another line. Free once per 168 h (`FreeRefreshTime`), otherwise 1 Class Shifter (item 121). After a change there is an 8 h cooling-off window to undo it (`CancleTime`). (V)
  - **Skills are not lost.** The game builds 3 random skill maps (`GeneratPlansCount` 3), comparing the top-class lines of both classes, matching skills by (active/passive, quality) in equal-size groups, and walking down the class chain. Your ranks move onto the mapped skill. You choose one of the 3 plans. (V code). Between two classes of the same line (e.g. Shushi to Xianzhe) the shared Class I group maps to itself, so Class I skills stay put; only the branch classes are shuffled. Between lines (mage to warrior) even Class I skills are shuffled. (C)
  - So a rank on a *specific* skill is not guaranteed to survive as that skill, but its quality, type and rank survive. Concentrating on one favourite skill is the only thing a class change can spoil.
- **Badges** are per class (item 351 Fashi, 354 Shushi, ...). CORRECTED 2026-12-25 (user-measured): lower classes can still be levelled after promotion; a skill's ranks level the class the skill belongs to, so after becoming Sorcerer, Mage skills still level Mage. The client message name `MsgPlayerUpgradeCurrentProfessionLevel` had suggested otherwise. Every unlocked class's level counts toward total class level and its stat bonus (`CalcTotalProfessionLevelProps`). Old-class badges stay in the bag unspent. (C) So after you promote, ranking up Fashi skills still earns Fashi badges (when the Fashi panel is opened) that you can no longer spend. **This is the one real waste.** (I)
- UI warning `ui_freedom_change_profession_low_level_tip`: changing to a class whose skills are of a higher level than the current class lowers those skills' levels. I did not decode which "level"; I suspect the slot level cap. (U)

## 8. Expected Stellatie to build a loadout (Monte Carlo, model I: published rates iid, uniform skill within quality, uniform pool for shards)
Eight Legendary Fashi skills to the same rank R, Standard prayers only, from zero shards:
| Target rank R | shards each | mean prayers (= Stellatie) | Dawnium | days of all-in income at 370/day |
|---|---|---|---|---|
| 6 (all 8 owned) | 90 | 849 | 85k | 230 |
| 9 (Orange top) | 270 | about 1,550 | 155k | 420 |
| 12 | 510 | 2,430 | 243k | 660 |
| 15 (Gold top) | 780 | 3,355 | 336k | 910 |
Only about 31% of shards land on the 8 loadout skills (the pool is 26 skills; the loadout skills get all Legendary drops, 8/26 of shard drops). The rest ranks up other skills, which are worth 0.2 badges per shard but nothing in battle. Premium prayers do not help in Class I, since the pool is the same class. After promotion Premium is better, since the pool is only the chosen class's skills (Class II: 11 skills, 4 Legendary, 2 active + 2 passive).
So **no pool can be "finished"** with Dawnium alone in any reasonable time; the real question is marginal value, not a cap.

## 9. Decision rule for the planner
Inputs: Stellatie in bag S, Dawnium D, class, class level, promotion eligibility.
1. **Prayers have no cap and no expiry.** Do not wait for pity (pity is per prayer, batch size does not matter; V text). Pull in batches of 10 when you pull (cosmetic, same odds).
2. **Do not hold Stellatie for a class change.** Ranks survive a change (7). Hold only for a promotion that is eligible now. If your class level 20 is the Fashi level, you meet the gate of Fashi 18 / total 20 (V gate, your level unverified). Class pity and the Class II beginner rules only start after promotion (I), and Class I prayers can never trigger class pity (V text). Rule: **promote first, then spend Stellatie.** Prayers you did before promotion stay valuable.
3. **Spend the Stellatie, but not Dawnium beyond a budget.** One Stellatie is worth 1.78 class badges plus a 13% rebate. At about 56 Dawnium per badge (100 / 1.78), or 50 after rebates, compare against other sinks. If the planner's value for 1 badge is under that, do not buy Stellatie with Dawnium; use only free Stellatie (daily login 1, task 7004 gives 2, Monthly Pass, 7-day card).
4. **Stop buying Stellatie** when all of these hold: the 8 loadout skills are at your chosen target rank (default Orange top, rank 9), class level has reached the next promotion gate, and nothing else needs Dawnium. Until then continue with free Stellatie only.
5. **Pre-promotion value of Fashi prayers:** still positive (Fashi skills carry over), but their badges are Fashi badges (Class I stat curve, 2.3x weaker per level than Shushi). Prefer to get the first few skills now, but do not buy extra Stellatie with Dawnium for badge value before promotion.
6. **After promotion**, Standard prayers get class pity (a Class II skill at least every 4th Legendary, every 8th Rare/Epic/shard drop). Premium is cleaner for a Class II loadout: use Covenite from the rebate on Class II.
7. **Rank-up rule:** rank skills when you have shards (no cost). It is a 5:1 shard-to-badge conversion; do it for the current class only after promotion, because old-class badges are dead stock. Rank the 8 loadout skills first (highest power), the rest only to gain badges.

## 10. Unverified (needs your in-game check)
- Actual pull odds of "Skill Shard x3" going to uniform skills. Check by looking at your shard counts after 100 prayers.
- Whether Premium prayers share the Class II ramp rules; whether the beginner ramp counts per class or per account (the count of prayers you have already done, if above 30, means you are past the ramp).
- Exactly how much skill power one rank gives (`PassiveRankFactorId` 2050, `TbSkillInfo`); I did not convert it to damage. For the planner, treat rank power as increasing and use the shard table above.
- Whether old-class badges can be spent later; I read no such path.
