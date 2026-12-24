# Equipment Sets (`64` Suits) — Class & Build Guide

Complete breakdown of all `64` equipment sets from [equip_suits.json](file:///C:/Github/SXS/sim_port/data/equip_suits.json) and [equip_suit_skills.csv](file:///C:/Github/SXS/data/equip_suit_skills.csv) (`decoded_equip_suits` and `decoded_equip_suit_skills` in [sxs.db](file:///C:/Github/SXS/data/sxs.db)). All `2pc` stat bonuses are wired into `Game::apply_equip_suits` in [game.rs](file:///C:/Github/SXS/sim_port/rust/src/game.rs).

---

## 1. Which Class Wants Which Sets

- **Knight Line (Tank / Block / Counter):**
  - **2pc priorities:** `Block%` (`+8%` Gold / `+10%` Saint+) + `Base DEF%` / `Base HP%` / `DMG-`.
  - **4pc priorities:** Block-triggered procs & heals (`21` *Bulwark*, `75` *Counterblade*, `68` *Purify* Angel), proximity/on-hit counters (`65` *Patronus* `120%`, `42` *Thorn Lash* `100%`, `4` *Heartsear* `19.8%`, `11` *Assimilation* `5%` HP shield, `18` *Cold* `16%` Freeze), or defensive DR/shields (`1` *Repulsion*, `2` *Barrier* `9.5%` HP shield, `70` *Duskveil* `-4%` DMG taken, `78` *Steel Scales* `-10%`/`-15%` DR).
- **Duelist Line (Crit / Speed / Tempo):**
  - **2pc priorities:** `Crit Rate%` (`+8%` Silver–Gold / `+10%` Saint+) + `Crit DMG%` + `Base ATK%` / `Base SPD%`.
  - **4pc priorities:** Crit/hit/cast tempo procs (`16` *Masterful* `23%` skill replay, `19` *Chanting Prelude* CD reduction, `61` *Phantom Blaze* `50%` on crit, `74` *Keen Edge* `+20%` DMG on single-hit, `76` *Mania* `+2%` DMG stack, `77` *Unstoppable* `+5%` ATK/DEF/SPD on kill, `43` *Insight* `+15%` Block Pen, `67` *Energy Surge* `+5%` Crit, `66` *Spoils of War* `4%` lifesteal, `26` *Divine Step* `+2` MoveDist).
- **Sorcerer Line (Burst / Anti-Block / Control-Followup):**
  - **2pc priorities:** `Block Pen%` (`+8%` Gold / `+10%` Saint+) + `Base ATK%` / `Base SPD%` / `DMG+`.
  - **4pc priorities:** `3` *Repression* (`+22%` DMG vs Frozen/Stunned), `15` *Pursuit* (`16.5%` proc on hit), `33` *Rampage* (`80%` proc + HP-scaling bonus), `41` *Divination* (`+15%` DMG+ & `-15%` DMG-), `50` *Scorch* (`48%` turn-start), `64` *Thornstrike* (`50%` on land), `71` *Windstride* (`+4` MoveDist), `79` *Umbral Chain* (`120%` vs Crit).
- **Sage Line (Healing / Summon / Survival):**
  - **2pc priorities:** `Crit Resist%` (`+10%` Legend+) + `Base HP%` / `Base SPD%` / `DMG-`.
  - **4pc priorities:**
    - **Summoners:** `22` *Eidolon* (*Voltjaw Beast*), `60` *Shielder* (*Sylvanwolf Shielder*), `80` *Sentinel* (*Sylvanwolf Sentinel*), `32` *DNT* (*Scarecrow*), `45` *Resonance* (`+20%` ATK while summon active), `30` *Echo* (`75%` trigger on summon death).
    - **Healers / Support:** `63` *Emergency Triage* (`+6%` CureAdd, `-2%` DR per 15% HP lost), `69` *Benediction* (`+10%` BeCureAdd, `5%` HP heal), `27` *Fervor* (`30%` on ally heal), `25` *Purify* (Saint), `12` *Indomitable* / `51` *Battle Zeal Surge* (lethal survive), `53` *Immunity* (block first 3 debuffs).

---

## 2. All 64 Equipment Sets by Rank

### Silver (`5` sets) & Unranked (`1` set)
| ID | Name | 2pc Stats | 4pc Effect & Decoded Value | Best Fit |
|---|---|---|---|---|
| `1` | **Repulsion** | `Base ATK% +20%, Base DEF% +20%` | DMG Reduction when Shielded (`17037`, `SpecialProp`) | Knight / Shield |
| `2` | **Barrier** | `Base HP% +20%, Base SPD% +20%` | Pre-battle `9.5%` HP shield (`60191: ShieldByTargetHp 950`) | Knight / Sage |
| `3` | **Repression** | `DMG+ +4%, Base ATK% +20%` | `+22%` DMG vs Frozen/Stunned (`StatusDmgAddPer 2200`) | Sorcerer / CC |
| `4` | **Heartsear** | `Crit Rate% +8%, Base ATK% +20%` | `15%` on hit taken: `19.8%` ATK Fire Ring (`SkillAttack1 1980`) | Duelist / Bruiser |
| `5` | **Thunder Wrath** | `Crit Rate% +8%, Crit DMG% +12%` | `34%` on enemy move within 3 grids: `50.77%` ATK (`SkillAttack1 5077`) | Duelist |
| `6` | **Balanced** | `Base ATK% +20%, Base DEF% +20%` | `Crit Rate% +8%, Block% +8%` (generic stats) | Hybrid / Early |

### Gold (`9` sets)
| ID | Name | 2pc Stats | 4pc Effect & Decoded Value | Best Fit |
|---|---|---|---|---|
| `11` | **Assimilation** | `DMG- +4%, Base DEF% +20%` | `25%` on hit taken: `5%` HP shield (`ShieldByTargetHp 500`) | Knight |
| `12` | **Indomitable** | `DMG+ +4%, Base ATK% +20%` | First lethal hit survive + `2%` HP heal (`SkillCureByHp 200`, `+10%` BeCureAdd) | Survival / PvP |
| `13` | **Cratering** | `Base ATK% +20%, Base SPD% +20%` | `45%` on landing: `31.35%` ATK (`SkillAttack1 3135`) | Duelist / Sorcerer |
| `14` | **Ephemeral** | `Base DEF% +20%, Base HP% +20%` | `12%` on hit taken trigger (`60080`) | Knight / Sage |
| `15` | **Pursuit** | `Block Pen% +8%, Base SPD% +20%` | `22.5%` on Technique DMG: `16.5%` ATK (`SkillAttack1 1650`) | Sorcerer |
| `16` | **Masterful** | `Crit Rate% +8%, Base SPD% +20%` | `23%` chance to replay Technique after cast (`60150`) | Duelist / Sorcerer |
| `17` | **Immolation** | `Block% +8%, Base SPD% +20%` | `45%` after moving: `33%` ATK Magma (`SkillAttack1 3300`) | Knight / Bruiser |
| `18` | **Cold** | `Block% +8%, Base HP% +20%` | `16%` on hit taken: Freeze (`24215`) | Knight |
| `19` | **Chanting Prelude** | `Crit Rate% +8%, Crit DMG% +12%` | Permanently reduces longest-CD Technique (`60160`) | Duelist / Burst |

### Saint (`10` sets, plus cross-tier `26`, `27`, `29`)
| ID | Name | 2pc Stats | 4pc Effect & Decoded Value | Best Fit |
|---|---|---|---|---|
| `21` | **Bulwark** | `Block% +10%, Base DEF% +25%` | `30%` on block: `2%` HP heal (`SkillCureByHp 200`, `+10%` BeCureAdd) | Knight |
| `22` | **Eidolon** | `Base HP% +25%, Base SPD% +25%` | Pre-battle **Voltjaw Beast** summon (`17040`) | Sage (Summon) |
| `23` | **Ferocity** | `Crit Rate% +10%, Base ATK% +25%` | On lethal DMG: `40%` ATK Obsession (`SkillAttack1 4000`) | Duelist |
| `24` | **Anchor** | `Base ATK% +25%, Base DEF% +25%` | `100%` turn-start Unstoppable (`60420`) | Anti-CC |
| `25` | **Purify** | `Block Pen% +10%, Base HP% +25%` | `40%` turn-start dispel (`60430`) | Sorcerer / Sage |
| `26` | **Divine Step** *(Angel, Saint)* | `Crit Rate% +10%, Base SPD% +25%` | Pre-battle `+2` MoveDist (`FixedMoveDist 2`) | Duelist |
| `27` | **Fervor** *(Godtouched, Saint)* | `Base HP% +25%, Base SPD% +25%` | `30%` when healing an ally (`60450`) | Sage (Healer) |
| `28` | **Soul Devour** | `Crit Rate% +10%, Base ATK% +25%` | On kill (up to 2x): `5%` HP heal (`SkillCureByHp 500`) | Duelist |
| `29` | **Antecedent** *(Angel, Saint)* | `Base DEF% +25%, Base SPD% +25%` | `30%` turn-start Lifemanship (`60470`) | Tempo / Support |
| `30` | **Echo** | `DMG- +5%, Base HP% +25%` | `75%` when summon dies/expires (`60480`) | Sage (Summon) |
| `31` | **DNT** | `Base ATK% +25%, Base SPD% +25%` | `30%` turn-start Water proc `180%` ATK (`SkillAttack1 18000`) | Sorcerer / Duelist |
| `32` | **DNT** | `Block% +10%, Base HP% +25%` | Pre-battle **Scarecrow** summon (`17050`) | Knight / Sage |
| `33` | **Rampage** | `DMG+ +5%, DMG- +5%` | `60%` on hit: `80%` ATK Frenzy + up to `+50%` scaling (`SkillAttack1 8000`) | Sorcerer / Duelist |

### Legend (`13` sets)
| ID | Name | 2pc Stats | 4pc Effect & Decoded Value | Best Fit |
|---|---|---|---|---|
| `41` | **Divination** | `Base ATK% +25%, Base SPD% +25%` | Pre-battle `+15%` DMG+ and `-15%` DMG taken (`60521`/`60522`) | Universal DPS |
| `42` | **Thorn Lash** | `Block% +10%, Base DEF% +25%` | End of enemy turn within 1 grid: `100%` ATK (`SkillAttack1 10000`) | Knight |
| `43` | **Insight** | `Crit Rate% +10%, Base ATK% +25%` | `80%` when enemy blocks: `+15%` Block Pen (`BlockAvoidPercent 1500`) | Duelist |
| `44` | **Fortitude** | `Block% +10%, Base HP% +25%` | `80%` when taking Crit: `+15%` Crit RES (`CritAvoidPercent 1500`) | Knight / Tank |
| `45` | **Resonance** | `Base HP% +25%, Base SPD% +25%` | While summon is active: `+20%` ATK (`AttackScale 2000`) | Sage (Summon) |
| `46` | **Wind Slash** | `Block Pen% +10%, Base DEF% +25%` | `40%` on hit taken: `48%` ATK (`SkillAttack1 4800`, `+4.2%` DMG+) | Sorcerer / Bruiser |
| `47` | **Backlash** | `Crit Resist% +10%, Base SPD% +25%` | `80%` when debuffed: `55%` ATK (`SkillAttack1 5500`, `+4.2%` DMG+) | Sage / Anti-CC |
| `48` | **Fervor** | `Base HP% +25%, Base SPD% +25%` | On kill (1x/turn): CD/trigger (`17059`) | Tempo / Farming |
| `49` | **Ghostfire Bloom** | `Crit Rate% +10%, Base ATK% +25%` | First lethal DMG: `400%` ATK counter-burst (`SkillAttack1 40000`) | Duelist / PvP |
| `50` | **Scorch** | `Block Pen% +10%, Base SPD% +25%` | Turn-start Scorch form: `48%` ATK (`SkillAttack1 4800`) | Sorcerer |
| `51` | **Battle Zeal Surge** | `Base ATK% +25%, Base DEF% +25%` | First lethal DMG survive (`17062`) | Survival / PvP |
| `52` | **Kinetic Strike** | `Crit Resist% +10%, Base SPD% +25%` | `100%` on landing: `140%` ATK (`SkillAttack1 14000`) | Sage / Mobile |
| `53` | **Immunity** | `DMG+ +5%, DMG- +5%` | Immune to first `3` ailments/debuffs (`17064`) | Universal / PvP |

### Angel (`11` sets, plus `26`, `29` above)
| ID | Name | 2pc Stats | 4pc Effect & Decoded Value | Best Fit |
|---|---|---|---|---|
| `59` | **Ferocity** | `Crit Rate% +10%, Base ATK% +25%` | On lethal DMG: `60%` ATK Obsession (`SkillAttack1 6000`) | Duelist |
| `60` | **Shielder** | `Block% +10%, Base HP% +25%` | Pre-battle **Sylvanwolf Shielder** summon (`17065`) | Knight / Sage |
| `61` | **Phantom Blaze** | `Crit Rate% +10%, Base ATK% +25%` | `20%` on Crit: `50%` ATK (`SkillAttack1 5000`) | Duelist |
| `62` | **Umbral Blaze** | `Base ATK% +25%, Base SPD% +25%` | `80%` when enemy ends turn within 2 grids (`17067`) | Melee / Bruiser |
| `63` | **Emergency Triage** | `Crit Resist% +10%, Base SPD% +25%` | Per 15% HP lost: `+6%` CureAdd & `-2%` DMG taken (`60681`) | Sage (Healer) |
| `64` | **Thornstrike** | `Block Pen% +10%, Base SPD% +25%` | `100%` on landing: `50%` ATK (`SkillAttack1 5000`) | Sorcerer |
| `65` | **Patronus** | `Block% +10%, Base DEF% +25%` | On hit within 2 grids: `120%` ATK (`SkillAttack1 12000`) | Knight |
| `66` | **Spoils of War** | `Crit Rate% +10%, Base ATK% +25%` | First drop <50% HP: `+4%` lifesteal (`SuckHpByDamage 400`) | Duelist |
| `67` | **Energy Surge** | `Block Pen% +10%, Base ATK% +25%` | On hit taken: `+5%` Crit Rate (`CritRatePercent 500`) | Sorcerer |
| `68` | **Purify** | `Crit Resist% +10%, Base HP% +25%` | `50%` on block: dispel (`17073`) | Sage / Knight |
| `69` | **Benediction** | `DMG+ +5%, DMG- +5%` | Turn-start: `5%` HP heal + `+10%` BeCureAdd (`60461`, `25136`) | Sage / Tank |

### Godtouched (`12` sets, plus `27` above)
| ID | Name | 2pc Stats | 4pc Effect & Decoded Value | Best Fit |
|---|---|---|---|---|
| `70` | **Duskveil** | `Block% +10%, Base HP% +25%` | Pre-battle `-4%` DMG taken (`StatusDmgReducePer 400`) | Knight |
| `71` | **Windstride** | `Block Pen% +10%, Base SPD% +25%` | `50%` turn-start `+4` MoveDist (`FixedMoveDist 4`) | Sorcerer / Mobile |
| `72` | **Tidebreak** | `Base ATK% +25%, Base SPD% +25%` | Logic flow (`17080`, refs `999, 1022, 10170, 60801`) | DPS |
| `73` | **Magmaheart** | `Crit Rate% +10%, Base ATK% +25%` | `100%` turn-end trigger (`17081`) | Duelist |
| `74` | **Keen Edge** | `Crit Resist% +10%, Base SPD% +25%` | `30%` after Single-Hit Technique: `+20%` DMG+ (`StatusDmgAddPer 2000`) | Sage / Single-Hit |
| `75` | **Counterblade** | `Block% +10%, Base DEF% +25%` | On block: `30%` ATK counter + `+4.2%` DMG+ (`60831`, `60270`) | Knight |
| `76` | **Mania** | `Crit Rate% +10%, Base ATK% +25%` | After casting Technique: `+2%` DMG+ stack (`StatusDmgAddPer 200`) | Duelist |
| `77` | **Unstoppable** | `Crit Rate% +10%, Base ATK% +25%` | On kill: `+5%` ATK/DEF/SPD (`AttackScale`/`DefenceScale`/`SpeedScale 500`) | Duelist |
| `78` | **Steel Scales** | `Crit Resist% +10%, Base HP% +25%` | Pre-battle `-10%` / `-15%` DMG taken (`60861`, `60862`) | Sage / Tank |
| `79` | **Umbral Chain** | `Block Pen% +10%, Base ATK% +25%` | `100%` on Crit taken: `120%` ATK (`SkillAttack1 12000`) | Sorcerer |
| `80` | **Sentinel** | `DMG+ +5%, DMG- +5%` | Pre-battle **Sylvanwolf Sentinel** summon (`17088`) | Sage (Summon) |
| `81` | **Bloodburn** | `DMG+ +5%, DMG- +5%` | Logic flow `200%` ATK (`SkillAttack1 20000`) | Universal DPS |
