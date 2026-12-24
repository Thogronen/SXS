# Fantomon (pet) tier list, investment and sources

Page: `notes\pet_app.html` (`python scripts\pet_model.py` then `python scripts\pet_page.py`; sources `web\pet\`, data `data\pet_model.json`). Facts PT001-PT015 in `facts.md`.

## Result (Mage, level 30 main slot, unupgraded; Sage in brackets)
S: Hexitty 31 (60), Nyxarchon 28, Zeioletus 24. A: Mumpkin (event), Terragon (43), Kels (41), Sylvaerie. B: Brave Duck (event), Falko, Chomusuke (event). Unscored (skill size unreadable): Aegiswing, Pandarial, Prismora, Luminarch Steed, Cabbage Dog. Terragon is the survival pet; Kels the cheapest good damage pet. Every class has the same order within a few places; the Sage and Warrior gain most.

## Order of investment
1. Any pet in the main slot (2 crystals buys an Epic one). 2. A Legendary damage pet: Kels (18 crystals or Arena shards), Terragon, Zeioletus. 3. Levels (treats; 30 -> 60 about +12 points for Kels). 4. Skill colour (Epic -> Legendary about +3 points; ranks inside a colour: no model effect). 5. Best-quality pets in the 3 sub slots (50% stats). 6. Aptitude tree last.

## Assumptions
Level 30 pet, skill level 38, bosses with a Resilience bar are "large", one fight skill per pet, no pet in the PvP opponent. Tiers are relative to the class's best modelled pet (S 75%, A 50%, B 25%).
Open: chest duplicate handling, daily summon limit, Prayer Points ladder, shop reset time, whether skill stars inside a colour matter, Mythic and stats-only skill sizes, pet level cap at your level.

## Update 2026-12-17
Level cap at Elite I is 50 (PT016), so the page scores level 50. Budget and doability table is in the page's "How to keep up" tab (Arena, Guild, pass 16: PT018-PT022). Unscored pets are not on any map: shop, pass or events only.

## Update 2026-12-17 (progression)
Chest and crystal shop need player level 50 plus Fruit Tree 2 (PT025); Arena shards are the only route before that. Page now has Region / Class / Show rows, icons and a Progress tab like the relic page. Scores exist only for Elite I; other regions show caps and stats, not new tiers.

## Update 2026-12-17 (lineup, no weights, feed)
Scores are unweighted (margin = kill speed and survival counted equally). Sub slots modelled: half stats, no skill, value by quality only (Mage: Epic 7.0, Legendary 9.5, Mythic 12.0). Page has a Lineup tab, availability dates for season-gated pets (PT031), and a "what your goals eat" table (type = farm family, PT029). Hexitty is not in the shop until about 2027-08-28 under our reading, so Nyxarchon (60 crystals, no season condition) or Kels is the realistic main for months.

## Update 2026-12-17 (Potential, PT033)
Extra shards go into Potential (levels 1-40, cumulative cost 25,680). It raises the slot share and so the displayed combat rating, through stats only. Merge a new pet as a sub first (0.10-0.23 points per shard); spare shards on Mythic Potential (about 0.02 per shard at level 1, 0.004 at level 5, 0.0005 at level 40). "My plan" tab has a Spare shards table (potential level, shards, slot per pet, points per shard against merging). Aptitude tree adds large flat stats per node and is cheap, but is not in the model (assumed unupgraded). Unlock condition of the Potential panel not resolved. Fruit Tree 2 now defaults to built.

## Update 2026-12-17 (aptitude, shards: PT034 corrects the Potential note above)
Extra shards beyond the merge count only buy skill colour steps (fixed totals: Epic pet 60/180/300/540, Legendary 120/240/480, Mythic 120/360). Potential is not bought: each level unlocks when the shards spent on skill colours reach 30 x level, so it tops out at level 18 / 16 / 12 (Epic / Legendary / Mythic). The Potential panel needs the story flag PetTongdiao and 100% of map 19 region 76 (level 178), so it is likely locked for months. Merge first is still right for shards.
The aptitude tree is now modelled (pages 1-2, 3,018 blue-wool equivalents): the first 250 on one pet add 28 points in the main slot (Epic) or 15 in a sub, far above most other steps; fully done a pet adds stats of your own size. It multiplies with slot share, so feed the pets in the lineup, main first. Planner "My plan" tab: per owned pet slot, aptitude spent, skill colour, Potential unlocked/activated. Not checked in game.

## Update 2026-12-17 (PT035): Potential gate is OR, PetTongdiao traced
The Potential panel opens on story PetTongdiao played once OR map 19 region 76 at 100% (OR read from the raw table, PT035). The story is a touch on the Cat Girl Doll NPC (map 19, inside region 76: Harpadia, Paragon III, level 178, needs level 180). Both routes need that region, so Potential stays worth nothing until then; skill colours still count toward it. Pet slots: slot 2 opens at level 40, 3 at 70, 4 at 100, 5 at 120 (PetJoinGroup). Gate list for all functions: data\unlock_gates.csv, notes\unlock_gates.md.

## Update 2026-12-18 (PT036, PT037)
Shards are pet-specific; Universal shards (Epic/Legendary, 1 and 6 Summon Crystals per 15 / 20) only pay skill colour steps of Epic and Legendary pets. Fantomon Chest odds in PT036. Pet level cap = rank's top player level (Elite I 50, +10 per rank). Aptitude: 3 layouts (Attacker wool, Tank egg, Assistance essence) x quality scale; page tab 'Feeding plan' lists the node order per Fantomon and class. Region chips now show pet level caps and the classes of that island (relic page names); dates are only in My plan as a quick fill. Scores are still the Elite I ones whatever the region.

## Update 2026-12-18 (PT038)
Tier list and Lineup are now per island (that island's bosses, pets at the island's last-rank level cap, relic-page stat scaling) and per skill colour (as obtained, Legendary, Mythic, Red, Rainbow). Invest, Feeding plan, My plan keep the Elite I baseline. What a pet eats is shown as an icon (wool, egg, essence). Universal shards: only skill colour steps are proven.

## Update 2026-12-18 (PT039)
CORRECTION: the assist skill starts one colour below the Fantomon (Epic pet Rare, Legendary pet Epic, Mythic pet Legendary), so the shard totals per colour step and Potential caps (19 / 18 / 16) changed; see PT039. Colours use game names Rare, Epic, Legendary, Mythic, Divine, Chroma. All planner tabs follow the chosen island; relic-page quality colours on cards.

## Update 2026-12-18 (PT040)
Pet skills and class kit: five pets (Aegiswing, Pandarial, Prismora, Luminarch Steed, Cabbage Dog) have no modelled skill value and some modelled pets miss extra effects; Mandragora never fires for a Sage (engine gap, not patched). Skill level axis added to the tier list (38, 50, 70, 100, island cap); by_region[island][class].res_lv[level][pet][colour] = [kill %, survive %, score]; table behind skill numbers ends at level 100. See PT040.

## PT041-PT044 (2026-12-18): skill level, Aegiswing buff, healing, Rust sweep
- Skill level = pet level (user): per region the cap (<=100, table ends there); other levels in `res_lv` (38/50/70/100 below the cap). Page chip row "Pet level (= skill level)".
- Lineup: main slot 1.0 and fires the skill, 3 subs 0.5 (stats only), every other owned pet 0.2 (game code PetUtils.GetPetPropChangeFactor).
- Aegiswing (Radiant Sanctuary): Power Unsealed read from tables = crit rate and accuracy 15% (rank 1-9), 19% / 23% / 27.5% at colours Gold / Red / Rainbow, plus a level-based rating part; scored from turn 1 (`on="buff"`). Guardian Angel (survive a lethal hit, then heal 50% of lost HP) is NOT scored yet.
- Survival now counts healing and in-fight shields (capped at damage taken): Sage Herbote 23 -> 56, Armopi 23 -> 42, Boaro 15.5 -> 21. Mandragora still scores as stats only in solo (the Sage loadout has no heal/ally skill); needs team mode.
- Not scored: Pandarial, Prismora, Luminarch Steed, Cabbage Dog skills; extras on Nyxarchon, Chomusuke, Brave Duck, Hexitty, Mumpkin.
- The sweep now runs on the Rust battle core (sim_port\rust battle_cli, op petrun; bit-identical to the Python run on 594 recorded runs and re-checked on 504 + a region case): a full `python scripts\pet_model.py` takes about 4 minutes (Python: about 1 h). `SXS_PET_PY=1` forces the Python model. After changing EXTRA/BUFF/STATS_ONLY re-run `python sim_port\export_pets.py`.

## PT045 (2026-12-18): flat skill parts scaled, tier list per skill colour
- Herbote text: "heals the caster once" with no cooldown/limit; other limited skills say so explicitly ("up to 5 times per battle", "only once per turn"), so "once" most likely means one heal per trigger, i.e. every turn below 80% HP. User thinks it may be once per battle: not testable in game, assumed per turn (unverified).
- Flat skill values (heal/shield/fixed hit) are NOT scaled by the region any more (PT047c, user: the region must not matter; was `_scaled_part`, GS). Since PT047d no GS at all: skill curves per sub-rank, your sheet grows (sheet_at). Rust matches Python.
- Tier list now has a card per Fantomon per reachable skill colour ("Every colour", default) so you see what upgrading the skill does.
- PT046 (replaced, PT047): Herbote (Emergency Aid) is NOT once per battle: it heals every turn while HP < 80% (user-confirmed, facts.md PT047). The `_herbote_once` limit is removed (pet_model.py; Rust battle.rs turn_start; pets.rs planner_patches no longer sets low_hp_once, the field is now unused). Heal = 0.63% max HP + flat 312 at skill level 70, times (1 + CureAddPercent) x heal_scale; flat part x region GS (see `_scaled_part`). Mage Cinder Ridge Herbote score 12.45 (once per battle) -> 42.91 (every turn); earlier 59 had no GS scaling of the flat part.

## PT047 (2026-12-18): the four skill-less pets and Guardian Angel (effects spec, Python reference = scripts\pet_model.py)
All values are read from the tables (TbEntityProp PropFactors x rank curve x level curve; same method as Power Unsealed). Hooks are planner-only run-time patches of battle_sim (`_herbote_once`, `_fix_sage_ally_heal`, `install` block "pet effect hooks").
| Pet | Status (entity) | Effect in the model |
|---|---|---|
| Pandarial | Ink Burst 24405: StatusDmgAddPer 1000 (rank curve 3013), FixedStatusDmgAdd 2500 (level curve) | battle-long stats; all Technique CDs -1 at the first turn (cd_cut) |
| Luminarch Steed | Yearward Cloud 24162: BlockPercent 1305, BlockPercentValue 1740 (rank curve 3012); 24163: StatusDmgReducePer 712, FixedStatusDmgReduce 3333 | block battle-long (stats); damage taken down for the first 3 of your turns (timed buff) |
| Cabbage Dog | Sleep 24421: DefenceScale 200, FixedDefence 1000 per stack; Pava 24422: AttackScale 1000, DefenceScale 1000, FixedAttack 4000, FixedDefence 4000 | +1 Sleep stack at each of your turn ends to 7 (7th turn end: all stacks off, Pava on for the rest of the battle) |
| Prismora | Prismatic Gleam 24138: StatusDmgReducePer 273, FixedStatusDmgReduce 1785 (rank curve 3013) | +1 stack per Technique that neither damages nor summons (self-buff cast, Sage heal), up to 4, permanent; at 4: Clear Heart = 20% of max HP counted as healing once (the lethal-hit save and 30% action advance are not modelled). Purity (one ailment immunity) not modelled |
| Aegiswing | Guardian Angel (25125) | at the end of your 3rd turn: restore 50% of the lost HP (counted as healing); the lethal-hit save itself not modelled; Power Unsealed as before |
- Battle formula (BattleFormulaHandler.Damage 142, 490-491): flat = DmgAdd + FixedStatusDmgAdd - DmgReduce - FixedStatusDmgReduce (times frac as DmgAdd); then n *= (1 + StatusDmgAddPer) / max(0.1, 1 + StatusDmgReducePer). Patched into battle_sim.hit_damage at run time.
- Fixed* parts are scaled by the region GS (like all flat skill values); Value and percent parts are not. AttackScale / DefenceScale = x the unit's current stat when applied; FixedAttack / FixedDefence = flat.
- Mage Elite I level 50 (kill %, survive %, score): Pandarial 30.5/19.2/44.1 (floor 15.0/19.2/31.5), Luminarch Steed 11.2/21.4/30.0 (floor 22.9), Cabbage Dog 34.4/23.2/50.4 (floor 22.9), Prismora = floor (a Mage has no non-damaging Technique), Aegiswing 29.5/31.2/53.1.
- Still not modelled: the extras on Nyxarchon (DEF reduction), Chomusuke (DEF -15%), Brave Duck (Quacked), Hexitty (DMG Boost at 4 stacks), Mumpkin (heals the character); team mode; Mandragora's trigger.

## PT048 (2026-12-18): event dates, Prismora, extra-effect values found (not yet in the model)
- Event pets are calendar events, not server-day events: TbActivityInfo has FixedStartDateGroupId (start) and StartTimeLimitGroupId (latest start) per region in TbRegionReleaseTimeInfo (US column). Duration 335 / 503 is read as hours (14 / 21 days), unverified.
  Cabbage Dog (VegetableDog1, activity 201): US 2026-07-06 to 07-19 start window, ended. Chomusuke (festival stage, activity 200): US 2026-06-02, ended (its shard also sits in shop row 71055, 450 of currency 29 x30). Mumpkin (Halloween26, 2262): US 2026-10-25, start window to 11-14, ended. Luminarch Steed (Spring26, 3003) and Brave Duck (MayDay, 2152): no US date in the tables yet (JP 2026-02-23 and 2026-04-30; US has lagged JP by 10 months for the earlier ones). Whether events return is not in the tables.
- Prismora is at the stats floor for EVERY class, not only Mage: the class loadouts (battle_sim.LOADOUT) hold four damaging skills each, so no non-damaging Technique is ever cast. Patched act() so amp / heal / shield casts also fire the Gleam hook; the loadouts still have none.
- Values found (TbEntityProp): Hexitty DMG Boost 24824 (StatusDmgAddPer 1643, FixedStatusDmgAdd 4107, rank 3013); Mumpkin heal 50235 (SkillCureByHp 239, SkillFixedCure 239, rank 2022, scale 3333); Mandragora heal 50020 (85/85, rank 2021, scale 3333). Text values: Nyxarchon DEF -10% per stack to 3 for 2 turns; Chomusuke 50% DEF -15% 1 turn; Terragon 50% ATK -25% 1 turn; Hexitty skill text says each Ghostfire stack adds 20% damage to 10 stacks (check whether Hexitty's hit grows). Quacked: status text not found yet.

## PT049 (2026-12-18): extra effects, lethal saves, support loadouts (Python reference done; Rust spec sent; page and regeneration pending)
- Pandarial text: "At the start of battle, reduces the CD of all Techniques by 1 turn for the character, and grants a DMG Boost for the entire battle." Luminarch Steed text: "At battle start, reduces DMG taken for 3 turns. Cannot be dispelled. Also increases the caster's Block Rate for the entire battle. Cannot be dispelled." The model follows both texts.
- Modelled in scripts\pet_model.py: Nyxarchon DEF -10% per stack (3 stacks, 2 turns, text), Chomusuke 50% DEF -15% 1 turn (text), Brave Duck Quacked = ATK and DEF -8% x rank curve 3001 for 1 turn (entity 24650), Hexitty +20% per Ghostfire stack to 10 and the 4-stack DMG Boost (24824), Mumpkin heals you each trigger (50235). DEF cuts are a per-enemy debuff list ticking at the enemy's own turn end.
- Lethal saves: Guardian Angel leaves 1 HP on a lethal hit during its 3 turns (assumed to absorb every one; tables give only the duration); Clear Heart (Prismora, armed at 4 Gleam stacks) leaves 1 HP once, restores 20% of lost HP, advances your action 30%.
- Prismora and Mandragora never fired because the relic-page class lines are four damaging skills. Sage (Healing Touch 10021) and Knight (shield 10046) are tried in place of each damaging skill; the pet is credited only with its gain over the same loadout without it (the skill alone is worth a lot once healing counts). Other classes have no non-damaging skill in battle_sim's kit.
- Mage, Elite I stages, skill 50 (kill %, survive %, score): Nyxarchon 57.1/19.2/62.7, Chomusuke 19.2/8.4/25.7, Brave Duck 25.2/21.6/42.1, Hexitty 132.9/19.2/102.1, Mumpkin 30.8/152.7/119.6. Sage Prismora 14.8/50.4/54.6, Mandragora 7.0/13.6/19.6. PT047 numbers unchanged. Not in pet_model.json yet.
- Spec for Rust: side-session-notes\local_befa20d3-...\pet_xfx_spec.md, reference runs pet_xfx_reference.json.
- PT049 update: Guardian Angel (in-game text, user): a lethal hit leaves 1 HP once and uses it up, else it ends after 3 turns; then 50% of lost HP back and Power Unsealed (no longer from turn 1). Support-loadout swaps switched off (SUPPORT = {} in pet_model.py): Prismora and Mandragora score the stats floor until team mode. Model and page regenerated with the Rust core (matches the Python reference 40/40); page shows skill modifier tables (data model.mods) and event dates (greyed gift once ended).
- PT047f (2026-12-21, ASSUMED): the per-region sheet assumes equipment keeps pace with player level (sheet_at); technique level (follows the region's level cap) and technique rank (stays 6) are NOT yet modelled per region in battle_sim/Rust. Whether skill and gear levels can actually keep up with player level is a question for the progression engine, later, after everything is deciphered.
