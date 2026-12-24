r"""Decoder for the new fight mechanics of the rules engine: timed stat buffs / debuffs, round-start damage ticks (DoT), summons,
and the defensive statuses that have no effect while monster damage is ignored.

    analyze_active(sid) -> dict(buffs, dots, summons, noop, unsupported)   (every value {v, src, ref}; src db / db-entity / desc)

Read-only. The classification of a status entity is by its component set (layout-decoded, layout.py). Anything that is not in one of the
known sets is reported in `unsupported` with the component names, never dropped silently.
"""
import os, sys, json, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import graph as g, layout as LY, desc as DS

def P(v, src, ref=None):
    d = {"v": v, "src": src}
    if ref: d["ref"] = ref
    return d

STRUCT = {"ActionComponent", "FightStatusComponent", "FightGameplayTagComponent", "StatusEndComponent", "StatusAutoRemoveComponent",
          "FightStatusDieComponent", "StatusStackCountComponent", "FightStatusShareStackComponent", "GridTransformComponent", "TransformComponent",
          "FightStatusDamageFalloffComponent"}
# components that only matter when monsters hurt the player (the model ignores incoming damage) or heal: no effect on dealt damage
DEFENSIVE = {"FightStatusShieldPersistentComponent": "shield", "FightStatusDamageSkillComponent": "reaction when damaged",
             "FightStatusDamageRemoveComponent": "damage reaction", "FightStatusDamageProcessComponent": "incoming damage rule",
             "FightStatusDamageProcessNoIndependentMultiplierComponent": "incoming damage rule", "FightStatusHitApplyDamageComponent": "damage reaction",
             "FightStatusCureReduceComponent": "heal modifier", "FightStatusDamageReducePerComponent": "incoming damage reduction",
             "FightStatusDamageReduceBeforeFinalComponent": "incoming damage reduction", "FightStatusHpLimitComponent": "HP floor (survival)",   # HP-conditional statuses (HpLessThan ...) are NOT here: they may grant damage buffs
              
              
             "FightStatusHitCustomCureComponent": "heal", "FightStatusRoleDieComponent": "on death (survival)"}
# modelled stat props. Scale props multiply the base stat (1 + v); additive percent props add to the stat; Status*Per are damage multipliers.
SELF_PROPS = {"MaxHp", "MaxHpScale", "AttackScale", "SpeedScale", "DefenceScale", "StatusDmgAddPer", "StatusDmgReducePer", "SuckHpByDamage", "CritRatePercent", "CritPowerPercent", "BlockPercent", "BlockAvoidPercent", "DmgAddPercent", "Attack", "Defence", "Speed", "DmgAdd", "DmgReduce", "BlockFlat", "CritPower", "MoveDist", "BeCureAdd", "BeCureAddPercent", "CureAdd", "CureAddPercent", "FinalDamageReducePercent", "ElementMaster", "EffectRate", "BlockAvoidPercentValue"}
FOE_PROPS = {"AttackScale", "DefenceScale", "SpeedScale", "StatusDmgVulnerablePer", "DmgReducePercent", "CritAvoidPercent", "BlockPercent", "CookFinalWaterDmgReducePercent", "Attack", "Defence", "Speed", "DmgAdd", "DmgReduce", "MoveDistPercent", "EffectDodge"}
# fixed status props = points: factor x rank curve x level curve 1801 at the slot level, then added to the stat (BattleFormulaHandler.HandleFixedProps; FixedStatusDmgAdd and co sit next to DmgAdd / DmgReduce in Damage()).
# ASSUMED: level curve 1801 for every status, the simplification the engine already makes for SkillFixedAttack1 (TbEntityPropGroupLevelInfo gives higher-quality items other curves with larger values).
FIXED_PROPS = {"FixedAttack": ("Attack", 1), "FixedDefence": ("Defence", 1), "FixedSpeed": ("Speed", 1), "FixedStatusDmgAdd": ("DmgAdd", 1), "FixedStatusDmgReduce": ("DmgReduce", 1), "FixedstatusDmgVulnerable": ("DmgReduce", -1), "FixedBlockValue": ("BlockFlat", 1), "FixedCritPower": ("CritPower", 1), "FixedMoveDist": ("MoveDist", 1), "FixedMaxHp": ("MaxHp", 1)}
POINT_PROPS = {"CritPower", "BeCureAdd", "CureAdd", "ElementMaster", "EffectRate", "EffectDodge", "BlockAvoidPercentValue", "CritRatePercentValue", "WindDamageAdd", "WaterDamageAdd", "FireDamageAdd", "LightDamageAdd", "DarkDamageAdd"}          # points without "Fixed" in the name: on the level curve too
ADD_PROPS = {3: ("MaxHpScale", "MaxHp"), 1: ("AttackScale", "Attack"), 2: ("DefenceScale", "Defence"), 4: ("SpeedScale", "Speed")}      # FightStatusPropCfg: target stat += StatusAdd x the same stat + StatusFixedAdd
SLOT_LV = "38"
def scaled(pr, prop, rank, curves):
    """TbEntityProp factor x rank curve (x level curve 1801 for the fixed props)"""
    if prop not in pr["f"]: return 0.0
    v = pr["f"][prop] * (curves.get(str(pr["rank_curve"]), {}).get(str(rank), {}).get(prop, 10000) / 10000)
    if prop == "FixedMoveDist": return v * 10000          # grids, not a share
    if "Fixed" in prop or prop in POINT_PROPS: v *= curves["1801"][SLOT_LV][prop]
    return v

def dec_loose(eid, comp):
    """decode; when a polymorphic FILTER class of the data is ambiguous (opcode not in the decompiled client, several classes with that field count), retry with the
    first clean decode. Only fields we do not read (filter conditions) can differ between the candidates, so the values we use (StatusList, HitList ...) are unaffected."""
    try: return LY.decode(eid, comp)
    except Exception:
        old = LY.GUESS_MODE; LY.GUESS_MODE = "all"
        try: return LY.decode(eid, comp)
        finally: LY.GUESS_MODE = old

def prop_row(eid):
    r = g.q("select RankPropId, PropFactors from TbEntityProp where EntityId=?", eid)
    if not r: return None
    return dict(rank_curve=r[0][0], f={k: v / 10000 for k, v in json.loads(r[0][1] or "{}").items()})

ELEM = {0: "None", 100: "Wind", 101: "Water", 102: "Fire", 103: "Light", 104: "Dark", 200: "Abyss"}
def skill_element(ec):
    try: return ELEM.get(LY.decode(ec, "FightSkillComponent")["ElementType"], "None")
    except Exception: return "None"

def status_core(sid):
    """(component names minus structure, decoded FightStatusComponent or None)"""
    cs = [c for c in g.comps(sid) if c not in STRUCT]
    try: fs = LY.decode(sid, "FightStatusComponent")
    except Exception: fs = None
    return cs, fs

def desc_turns(skill_id):
    return DS.num(DS.func(skill_id), r"for (\d+) turns?", conv=int)

def tick_skill_kind(sk_ent):
    """what a round-start / on-action trigger skill without damage factor does: ('noop', text) for heal / dispel / nothing with a modelled effect,
    ('unsupported', text) when it applies stat buffs, ticks or anything undecoded (never assumed harmless)"""
    try: a = analyze_active(sk_ent, sk_ent, 3, CURVES_FOR_TICKS)
    except Exception as e: return "unsupported", "trigger skill %s not analysable: %s" % (sk_ent, str(e)[:50])
    if a["buffs"] or a["dots"]: return "unsupported", "trigger skill %s applies %s" % (sk_ent, "a stat buff/debuff" if a["buffs"] else "a damage tick")
    if a["unsupported"]: return "unsupported", "trigger skill %s: %s" % (sk_ent, "; ".join(a["unsupported"])[:100])
    return "noop", "heal / dispel / no modelled effect"
CURVES_FOR_TICKS = {}

def prop_buff(sid, rank, curves, self_side, skill_id, st_entry):
    """buff / debuff row of a status with a TbEntityProp row: mods = [(stat, value)] already scaled by rank (and level for the fixed parts)"""
    fs = LY.decode(sid, "FightStatusComponent"); pr = prop_row(sid) or dict(rank_curve=0, f={}); dur = fs["DurationRound"] or -1
    mods, unmod = [], []; ok = SELF_PROPS if self_side else FOE_PROPS; cv = pr["rank_curve"]
    cfgs = (g.ENT.get(sid, {}).get("FightStatusPropComponent") or [[], []])
    cfgs = cfgs[1] if isinstance(cfgs, list) and len(cfgs) > 1 else []
    own = {}                                                    # StatusAdd1 / StatusFixedAdd2 of a status that raises a stat by a share of the same stat of its caster
    for prop_id, target, src, add, fix in cfgs or []:
        if self_side and target == 1 and prop_id == src and prop_id in ADD_PROPS:
            for num, nm, to in ((add, {2000: "StatusAdd1", 2001: "StatusAdd2"}, 0), (fix, {2010: "StatusFixedAdd1", 2011: "StatusFixedAdd2"}, 1)):
                if num in nm: own[nm[num]] = ADD_PROPS[prop_id][to]
    for prop, f in sorted(pr["f"].items(), key=lambda kv: "Fixed" in kv[0]):
        cvv = curves.get(str(cv), {}).get(str(rank), {}).get(prop); v = scaled(pr, prop, rank, curves) if "Fixed" not in prop or prop == "FixedMoveDist" or prop in curves["1801"][SLOT_LV] else f
        to, sign = (own[prop], 1) if prop in own else FIXED_PROPS.get(prop, (prop, 1)); v *= sign
        if to in ok: mods.append(dict(prop=to, val=P(v, "assumed" if "Fixed" in prop else "db", "TbEntityProp(%d).%s = %s x rank curve %s rank %d (%s)%s" % (sid, prop, f, cv, rank, "table" if cvv is not None else "curve value missing: 1.0", " x level curve 1801 (level curve assumed)" if "Fixed" in prop else ""))))
        else: unmod.append(dict(prop=prop, v=round(v, 6)))
    mx = fs["MaxStackedCount"]
    b = dict(id=sid, target="self" if self_side else "enemy", rounds=P(dur, "db-entity", "FightStatusComponent.DurationRound of status %d (-1 = until fight end)" % sid),
             max_stacks=P(mx if mx > 0 else (99 if mx < 0 and fs["AddStackedCount"] else 1), "db-entity", "FightStatusComponent.MaxStackedCount of status %d (-1 = unbounded: capped at 99)" % sid),
             add=P(max(1, fs["AddStackedCount"]), "db-entity", "AddStackedCount"), mods=mods, unmodelled=unmod,
             chance=P(st_entry.get("BasePercent", 1.0), "db-entity", "FightDamage.StatusList BasePercent of status %d" % sid), effect_rate=bool(st_entry.get("AffectedByProp")))
    if fs["StatusType"] in (2, 3): b["debuff"] = True
    if fs["StatusType"] == 1: b["pos"] = True
    if fs["StatusType"] == 3: b["ail"] = True
    dt = desc_turns(skill_id)
    if dt is not None: b["rounds"]["ref"] += "; text says %d turns (%s)" % (dt, "agrees" if dt == dur else "DIFFERS")
    return b

def analyze_status(sid, ent, rank, rank_curve_levels, self_side, skill_id, st_entry):
    """classify one status entity applied by a damage hit. Returns (kind, payload) or (None, reasons list)."""
    cs, fs = status_core(sid)
    if fs is None: return None, ["FightStatusComponent of %d not decodable" % sid]
    names = set(cs)
    dur = fs["DurationRound"]
    if sid == 24216:              # Taunt: monsters already attack only the player, so it is just a debuff the other mechanics can ask for
        b = prop_buff(sid, rank, rank_curve_levels, False, skill_id, st_entry); b["taunt"] = True
        ov = {o["OverrideRate"] for o in st_entry.get("OverrideRateByCharacterTypes") or [] if o["CharacterType"] == 2}
        if ov: b["chance"] = P(ov.pop(), "db-entity", "OverrideRateByCharacterTypes of status %d for monsters" % sid)
        return "buff", b
    if not names:
        return "none", {}
    if names == {"FightStatusSkillStopCdComponent"}:        # Stun: the unit loses its turn
        return "control", dict(status=sid, base=P(st_entry.get("BasePercent", 1.0), "db-entity", "FightDamage.StatusList BasePercent of status %d (Stun)" % sid))
    if names <= {"FightStatusPropComponent"}:
        if not prop_row(sid): return None, ["status %d has FightStatusProp but no TbEntityProp row" % sid]
        b = prop_buff(sid, rank, rank_curve_levels, self_side, skill_id, st_entry)
        return "buff", b
    if names == {"FightStatusRoundStartComponent"}:
        try: rs = LY.decode(sid, "FightStatusRoundStartComponent")
        except Exception as e: return None, ["FightStatusRoundStart of %d: %s" % (sid, str(e)[:60])]
        cfg = (rs.get("StatusTriggerSkillCfgs") or [{}])[0]
        sk_ent = cfg.get("SkillId")
        pr = prop_row(sk_ent) if sk_ent else None
        if not pr or "SkillAttack1" not in pr["f"]:
            k2, why2 = tick_skill_kind(sk_ent) if sk_ent else ("noop", "empty tick")
            if k2 == "unsupported": return None, ["round-start status %d: %s" % (sid, why2)]
            return "noop", dict(reason="round-start tick without damage (%s): no effect on dealt damage" % why2, status=sid)
        mx = rs.get("MaxCount", -1)
        ticks = mx if mx and mx > 0 else dur
        return "dot", dict(id=sid, skill=sk_ent, rounds=P(dur, "db-entity", "FightStatusComponent.DurationRound of status %d" % sid),
                           ticks=P(ticks, "db-entity", "FightStatusRoundStart.MaxCount of status %d (one tick at the start of each round of the afflicted unit)" % sid),
                           el=P(skill_element(sk_ent) if sk_ent else "None", "db-entity", "ElementType of tick skill entity %d" % sk_ent),
                           factor=P(pr["f"]["SkillAttack1"], "db", "TbEntityProp(%d).SkillAttack1 of the tick skill" % sk_ent), rank_curve=pr["rank_curve"],
                           effect_rate=bool(st_entry.get("AffectedByProp")), chance=P(st_entry.get("BasePercent", 1.0), "db-entity", "FightDamage.StatusList BasePercent of status %d" % sid))
    if names == {"FightStatusActionStartComponent"}:
        # fires when the afflicted unit starts an action: modelled as one tick per round of that unit (same as a round-start tick)
        try: ac = LY.decode(sid, "FightStatusActionStartComponent")
        except Exception as e: return None, ["FightStatusActionStart of %d: %s" % (sid, str(e)[:60])]
        cfg = (ac.get("Skills") or [{}])[0]; sk_ent = cfg.get("SkillId"); pr = prop_row(sk_ent) if sk_ent else None
        if not pr or "SkillAttack1" not in pr["f"]:
            return "noop", dict(reason="on-action trigger without damage factor: no modelled effect", status=sid)
        return "dot", dict(id=sid, skill=sk_ent, trigger="action", rounds=P(dur, "db-entity", "FightStatusComponent.DurationRound of status %d" % sid),
                           ticks=P(dur, "derived", "one tick per action of the afflicted unit = one per round while it acts (stunned turns are not special-cased)"),
                           el=P(skill_element(sk_ent), "db-entity", "ElementType of trigger skill entity %d" % sk_ent),
                           factor=P(pr["f"]["SkillAttack1"], "db", "TbEntityProp(%d).SkillAttack1 of the trigger skill" % sk_ent), rank_curve=pr["rank_curve"],
                           effect_rate=bool(st_entry.get("AffectedByProp")), chance=P(st_entry.get("BasePercent", 1.0), "db-entity", "FightDamage.StatusList BasePercent of status %d" % sid))
    if "FightStatusShieldPersistentComponent" in names and names <= {"FightStatusShieldPersistentComponent", "FightStatusDamageSkillComponent"}:
        # shield: BattleFormulaHandler.HandleAndAdditionStatusProps: Shield = (int)(source Defence x ShieldByDefence) + SkillFixedShield, then x (1 + StatusShieldAddPercent) + StatusFixedShieldAdd, then x (1 + FinalShieldScale)
        pr = prop_row(sid)
        if not pr or not ({"ShieldByDefence", "SkillFixedShield"} & set(pr["f"])): return None, ["shield status %d: no ShieldByDefence / SkillFixedShield prop" % sid]
        cv = pr["rank_curve"]; lv = rank_curve_levels.get(str(cv), {}).get(str(rank), {}); base = rank_curve_levels.get("1801", {}).get("38", {}).get("SkillFixedShield")
        def sc(prop): return pr["f"].get(prop, 0.0) * (lv.get(prop, 10000) / 10000)
        ref = "TbEntityProp(%d) x rank curve %s rank %d" % (sid, cv, rank)
        out = dict(id=sid, rounds=P(dur, "db-entity", "FightStatusComponent.DurationRound of status %d" % sid),
                   by_def=P(sc("ShieldByDefence"), "db", ref + ".ShieldByDefence (shield = Defence x this, BattleFormulaHandler.HandleAndAdditionStatusProps)"),
                   fixed=P(sc("SkillFixedShield") * (base or 0), "assumed", ref + ".SkillFixedShield x level-1801 base %s (same pattern as SkillFixedAttack1; the client formula only adds the prop, how it is scaled is not in the client)" % base))
        if "FightStatusDamageSkillComponent" in names: out["reaction"] = "reaction when damaged (skill entity %s): factor not in the tables, not modelled" % (LY.decode(sid, "FightStatusDamageSkill").get("SkillId") or "?")
        return "shield", out
    if names <= set(DEFENSIVE):
        return "noop", dict(reason="; ".join(sorted(DEFENSIVE[n] for n in names)) + ": only matters when monsters deal damage (ignored in the model)", status=sid)
    return None, ["status %d: %s" % (sid, "+".join(sorted(n.replace("Component", "").replace("FightStatus", "") for n in names - set(DEFENSIVE))))]

def analyze_active(sid, ec, rank, curves):
    out = dict(buffs=[], dots=[], summons=[], noop=[], unsupported=[], shields=[], controls=[])
    try: sk = dec_loose(ec, "FightSkillComponent")
    except Exception as e:
        out["unsupported"].append("skill component not decodable: " + str(e)[:80]); return out
    self_side = sk["SkillType"] == 2
    for h in sk["HitList"]:
        hid = h["ClassId"]
        hc = g.hit_comp(hid)
        if hc == "FightHitSummonComponent":
            try:
                v = dec_loose(hid, "FightHitSummonComponent"); cfg = v["SummonCfg"] or {}
                out["summons"].append(dict(hit=hid, unit=cfg.get("SummonId"), status=cfg.get("SummonStatus"), cfg=cfg.get("_class"), guess=cfg.get("_guess"), rate=v.get("Rate")))
            except Exception as e: out["unsupported"].append("summon hit %d: %s" % (hid, str(e)[:60]))
            continue
        if hc not in (None, "FightHitFixedComponent", "FightHitRandomTargetComponent", "FightHitChainedComponent"):
            out["unsupported"].append("hit type " + hc.replace("Component", "")); continue
        dmg = g.damage_id(hid)
        if not dmg: continue
        try: d = dec_loose(dmg, "FightDamage")
        except Exception as e: out["unsupported"].append("damage %d: %s" % (dmg, str(e)[:60])); continue
        for st in d["StatusList"]:
            kind, pay = analyze_status(st["StatusId"], dmg, rank, curves, self_side, sid, st)
            if kind is None: out["unsupported"] += pay
            elif kind == "buff": out["buffs"].append(pay)
            elif kind == "control": out["controls"].append(pay)
            elif kind == "dot": out["dots"].append(pay)
            elif kind == "shield":
                out["shields"].append(pay)
                if pay.get("reaction"): out["noop"].append(pay["reaction"])
            elif kind == "noop": out["noop"].append(pay["reason"])
    return out

def classify_passive_status(stid, cs):
    """status of a passive that is not a hit trigger: ('noop', reason) when it only matters for incoming damage / healing, else ('unsupported', text)"""
    names = set(cs)
    if names and names <= set(DEFENSIVE):
        return "noop", "; ".join(sorted(DEFENSIVE[n] for n in names)) + ": no effect on dealt damage (monster damage ignored)"
    if names == {"FightStatusRoundStartComponent"}:
        try: rs = LY.decode(stid, "FightStatusRoundStartComponent")
        except Exception as e: return "unsupported", "round-start status %d: %s" % (stid, str(e)[:50])
        cfg = (rs.get("StatusTriggerSkillCfgs") or [{}])[0]; pr = prop_row(cfg.get("SkillId")) if cfg.get("SkillId") else None
        if pr and "SkillAttack1" in pr["f"]: return "unsupported", "round-start damage tick on a passive (status %d)" % stid
        k2, why2 = tick_skill_kind(cfg.get("SkillId")) if cfg.get("SkillId") else ("noop", "empty tick")
        if k2 == "unsupported": return "unsupported", "passive round-start status %d: %s" % (stid, why2)
        return "noop", "round-start tick without damage (%s): no effect on dealt damage" % why2
    return "unsupported", "status %d: %s" % (stid, "+".join(sorted(n.replace("Component", "").replace("FightStatus", "") for n in names)) or "no component")

# mechanics of the older support report that are now ops of the interpreter (checked per skill by analyze_active)
COVERED_NAMES = {"timed or conditional stat buff/debuff", "tick every round (DoT/HoT/regen)", "shield", "reaction when damaged", "damage reaction", "incoming damage rule", "heal modifier"}

# ---------------------------------------------------------------- scripted status logic (FightStatusLogic): recognised patterns only
# The flow script of a FightStatusLogic status is a small language whose handle/filter opcodes are not in the decompiled client (see out/logic_flows.md),
# so it is NOT executed. Instead a status is recognised by what it carries and says, and anything else stays flagged.
_LOGIC_CACHE = {}
def logic_strings(eid):
    import re as _re
    b = g.raw(eid, "FightStatusLogicComponent") or b""
    return set(s.decode() for s in _re.findall(rb"[A-Za-z]{5,}", b))

def logic_pattern(sid, rank, curves):
    """None, or one of
       ('next_cast', {mult:P, status, fixed}, why)  : a Logic status that is consumed by the caster's next damaging cast and carries a StatusDmgAddPer prop
       ('reaction',  reason, why)                   : counterattack on being hit: needs the monster's attacks, which are not simulated -> recorded no-op
    for every other scripted status: None (stays flagged)."""
    key = (sid, rank)
    if key in _LOGIC_CACHE: return _LOGIC_CACHE[key]
    res = None
    try: w = g.walk(sid, 4)
    except Exception: w = None
    if w:
        logic = [e for e, c in w[1].items() if "FightStatusLogicComponent" in c]
        text = (DS.func(sid) or DS.entry(sid) or "")
        pats = []
        for e in logic:
            st = logic_strings(e); pr = prop_row(e)
            if pr and "StatusDmgAddPer" in pr["f"] and {"Consumed", "StartSkill"} <= st and "HitCustomProps" in st:
                cv = curves.get(str(pr["rank_curve"]), {}).get(str(rank), {}).get("StatusDmgAddPer")
                m = pr["f"]["StatusDmgAddPer"] * (cv / 10000 if cv is not None else 1.0)
                pats.append(("next_cast", dict(mult=P(m, "db", "TbEntityProp(%d).StatusDmgAddPer = %s x rank curve %s rank %d (%s); status %d is consumed by the next cast (Logic flow strings: StartSkill, Consumed, HitCustomProps)" % (e, pr["f"]["StatusDmgAddPer"], pr["rank_curve"], rank, "table" if cv is not None else "curve value missing: 1.0", e)), status=e,
                              fixed=pr["f"].get("FixedStatusDmgAdd")), "table value; 'next damaging Technique' from item text; element conversion (Water) not modelled"))
            elif re.search(r"counter", text, re.I) and st & {"DamageFactor", "DamageSource", "DamageSourceEntity", "DamageTargetEntity", "DamageEntity"}:
                ce_info = None
                for ce in sorted(g.refs(e)):
                    cpr = prop_row(ce)
                    if cpr and "SkillAttack1" in cpr["f"]:
                        try: fs = LY.decode(e, "FightStatusComponent")
                        except Exception: fs = {}
                        dur = fs.get("DurationRound", -1)
                        turns = dur if dur > 0 else 99
                        charges = fs.get("InitStackCount", 1) if fs.get("IsOpenStack") else (1 if "ends after triggering" in text.lower() else 99)
                        cm = re.search(r"(\d+)%\s*chance\s*to\s*counter", text, re.I)
                        chance = int(cm.group(1)) / 100.0 if cm else 1.0
                        by_def = bool(re.search(r"based on (?:the caster's )?DEF", text, re.I))
                        text2 = DS.func(sid) or ""
                        ce_info = {
                            "entity": ce,
                            "factor": cpr["f"]["SkillAttack1"],
                            "fixed": cpr["f"].get("SkillFixedAttack1", cpr["f"]["SkillAttack1"]),
                            "rank_curve": cpr["rank_curve"],
                            "by_def": by_def,
                            "chance": chance,
                            "charges": charges,
                            "area_r": int(DS.num(text2, r"all enemies within (\d+) grids? of the attacker", conv=int) or 0),
                            "stun": (DS.num(text2, r"(\d+)% [Bb]ase [Cc]hance to inflict Stun") or 0) / 100,
                            "turns": turns,
                        }
                        break
                if ce_info:
                    pats.append(("reaction", ce_info, "counterattack entity %d from status %d (SkillAttack1=%s, rank_curve=%s)" % (ce_info["entity"], e, ce_info["factor"], ce_info["rank_curve"])))
                else:
                    pats.append(("reaction", "counterattack when hit (status %d): monster attacks are not simulated" % e, "item text says counterattack; flow not decoded"))
        if len(pats) == 1 and len(pats) == len(logic): res = pats[0]
    _LOGIC_CACHE[key] = res
    return res
