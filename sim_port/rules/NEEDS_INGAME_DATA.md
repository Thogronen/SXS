# Things the model cannot know from the tables: they need in-game data

Rule: anything listed here is NOT modelled (or is modelled with a stand-in) until someone reads the number in the game and says how it was obtained (user-measured, or description-stated when the in-game text gives it). The model is not verified against the real game at all.

| What | Why it is missing | What to read in game | Status |
|---|---|---|---|
| Counter damage of Light Sword Array, Prism Aegis, Counter Stance | scripted flows; the item text says when and who but gives no factor | the damage the counter does (or a factor on the skill screen), at a known rank | not modelled |
| Frost Protection: Cold on the attacker | text: 50% base chance, 1 stack, 2 turns; the reaction skill (11500) has no factor row. Cold itself only counts stacks: the damage cut comes from the Chill Blitz aptitude (20% per stack, game text) | what Cold does to a monster on its own | chance and stacks description-stated, effect not modelled |
| Night Curse: Blood Source | game text: when the target takes Technique DMG, 3% of the DMG dealt is converted to the attacker's HP (up to 50% of max HP; shield-absorbed damage does not count), 80% base chance, 1 turn | check the 3% and the 50% cap in game | description-stated, not yet modelled (needs heal) |
| Heal sizes of status heals (Indomitable Will, Potential Rebirth, Source of Vitality, Soulbond Restoration, Elixir Mastery potions) | CORRECTION: heal sizes ARE in the tables (97 entities carry SkillCureByHp / SkillFixedCure; client formula BattleFormulaHandler.Cure). Direct heal skills are modelled (heal v1: Healing Touch, Radiant Restoration, Healing Radiance, one more). Heal-over-time and trigger heals still need their status hooks | the level scaling of the fixed part (assumed like SkillFixedAttack1), real heal numbers to check v1 | partly modelled |
| HP floors / revives (lethal hit survives at 1 HP, Shadow Form, Immolation) | HpLimit status does not decode; behaviour is clear from the text | heal size, Shadow Form duration check | not modelled |
| Damage reductions (Aberrancy, Blight Armor, Stone Skin, Iron Will) | values are in the tables (StatusDmgReducePer, FixedStatusDmgReduce on curve 3000) but they need statuses on the player / attacker and Technique-hit counts, which the monsters do not create yet | the actual % taken at a known stack count | blocked on monster statuses |
| Fixed part of a shield (SkillFixedShield) | the client adds the prop, how the table value is scaled is not in the client; modelled as level-1801 base x factor x rank curve (like SkillFixedAttack1): ~25% of the shield at rank 3 | shield size at a known DEF and rank | assumed |
| Skill ranks of the player's skills and charms | tables hold the curve per rank; the player's real ranks come from the screenshot import (the sim uses placeholders, 3 for most) | rank / stars of each equipped skill and charm | placeholder |
| Monster skill rank (flat part of monster hits, 5-8% of a hit) | not in any decoded table | one monster hit at a known DEF / HP | assumed rank 3 |
| Resilience bar drain (rate x skillFactor) | the caller of the drain formula runs on the server | hits to break per skill on a lone monster | one observation (Frosty Nova 18 per hit) |
| Monster-to-player damage formula | mirror of the player formula; the forward direction matched 2 in-game hits, this one 0 | damage a known monster hit does to a known DEF | unverified |
| Order in which monsters pick skills | not in the tables; model: first ready skill with a target | watch which skill a monster uses first | assumed |
| Player effect resistance vs monster statuses | monster status chances are applied as the table says; the player's resistance is not modelled | the chance of Hornbreaker's Defence debuff landing in game | assumed |
| Abyss-element damage | treated as non-elemental | damage of a Chaos Hound hit vs the element table | assumed |
