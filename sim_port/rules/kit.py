r"""Conditional mechanics of Charms and Techniques ("kit" ops): counterattacks, block and damage-taken reactions, shield conditions, lifesteal, on-hit statuses, auras, Charge.

    charm_kit(pid, stid, cs, rank, curves) -> (ops, notes) or None      one passive status (None = not one of the known patterns: the caller keeps its own verdict)
    active_kit(sid, ec, row, rank, curves)                              adds the ops of a Technique to its row; returns the texts of mech_unsupported it accounts for

Where a number comes from: factors, chances, stack caps and durations are TbEntityProp values and decoded entity fields (src db / db-entity). WHEN something fires is the
decoded component (FightStatusDamageSkill = when damaged, ActionExist = while shielded ...). Some Charms are scripted statuses (FightStatusLogic) whose script the client
does not explain: for those the trigger, chance and range are the item text (src desc), the damage is the table's. Nothing here was checked against a real fight.
"""
import os, sys, re, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import graph as g, layout as LY, desc as DS, mechanics as MC, kit_lines as KL, summons as SU
P = MC.P
COLD, CHARGE, TAUNT, STUN = 24266, 24031, 24216, 24010

def plain(eid, comp):
    v = g.ENT.get(eid, {}).get(comp)
    return v if isinstance(v, list) else None

def hit_of(ent, by_def=None):
    """damage of a triggered skill entity: factor, fixed factor, rank curve, element, and whether it scales with DEF (DamageBasicProp 2 of its hit)"""
    pr = MC.prop_row(ent)
    if not pr or "SkillAttack1" not in pr["f"]: return None
    hs = g.skill_hits(ent); hd = LY.decode(hs[0], next((c for c in g.comps(hs[0]) if c.startswith("FightHit")), "FightHitFixedComponent")) if hs else {}; hd = hd or {}          # a chained hit (Electro) has its own component
    return dict(entity=ent, factor=P(pr["f"]["SkillAttack1"], "db", "TbEntityProp(%d).SkillAttack1" % ent), fixed=P(pr["f"].get("SkillFixedAttack1", 0), "db", "TbEntityProp(%d).SkillFixedAttack1" % ent),
                rank_curve=pr["rank_curve"], el=P(MC.skill_element(ent), "db-entity", "ElementType of skill entity %d" % ent), by_def=P(hd.get("DamageBasicProp") == 2, "db-entity", "DamageBasicProp of its hit (1 ATK, 2 DEF)"))

def hit_statuses(ent):
    out = []
    for h in g.skill_hits(ent):
        d = g.damage_id(h)
        if d: out += MC.dec_loose(d, "FightDamage")["StatusList"]
    return out

def buff_of(stid, rank, curves, self_side, entry, pid):
    """status -> buff row, or None when it is not a plain stat status"""
    names = set(MC.status_core(stid)[0])
    if not names & {"FightStatusPropComponent", "FightStatusHitDmgAddPerComponent"}: return None
    return MC.prop_buff(stid, rank, curves, self_side, pid, entry)

def scaled(pr, prop, rank, curves): return MC.scaled(pr, prop, rank, curves)

def damage_mods(pr, rank, curves):
    """(additive multiplier, flat points) of a StatusDmgAddPer / FixedStatusDmgAdd status"""
    return P(scaled(pr, "StatusDmgAddPer", rank, curves), "db", "StatusDmgAddPer x rank curve"), P(scaled(pr, "FixedStatusDmgAdd", rank, curves), "assumed", "FixedStatusDmgAdd x rank curve x level-1801 value (level curve as for SkillFixedAttack1)")

# scripted Charms (FightStatusLogic): trigger from the item text
LOGIC = {10537: dict(when="hurt", ent=11210, chance=.5, near=2, why="item_10537 text"), 10541: dict(when="block", ent=11230, chance=1.0, near=0, why="item_10541 text"),
         10698: dict(when="hurt", ent=13910, chance=1.0, near=0, why="item_10698 text"),
         10638: dict(when="hurt", ent=12910, chance=1.0, near=0, every=15, area="me", r=2, why="item_10638 text; 15 stacks and the hit are decoded (StatusStackCount of status 24034)")}

def shield_of(stid, rank, curves):
    pr = MC.prop_row(stid)
    if not pr or not {"ShieldByDefence", "SkillFixedShield"} & set(pr["f"]): return None
    fs = LY.decode(stid, "FightStatusComponent")
    return dict(id=stid, rounds=P(fs["DurationRound"] or -1, "db-entity", "DurationRound of status %d (-1 = until used up)" % stid), by_def=P(scaled(pr, "ShieldByDefence", rank, curves), "db", "TbEntityProp(%d).ShieldByDefence x rank curve" % stid),
                fixed=P(scaled(pr, "SkillFixedShield", rank, curves), "assumed", "TbEntityProp(%d).SkillFixedShield x rank curve x level-1801 value" % stid))

def charm_kit(pid, stid, cs, rank, curves):
    names = {c.replace("Component", "").replace("FightStatus", "") for c in cs}; ops, notes = [], []; txt = DS.func(pid) or ""
    if pid in KL.CHARM:
        first = json.loads(g.q("select PassiveStatusIdList from TbSkillInfo where ClassId=?", pid)[0][0])[0]
        return (KL.CHARM[pid](KL.C(pid, rank, curves)) if stid == first else []), notes
    def self_buff(st, **kw):
        b = buff_of(st, rank, curves, True, kw.pop("entry", {}), pid)
        return b
    if pid in LOGIC and names == {"Logic"}:
        L = LOGIC[pid]
        return [dict(op="counter", when=L["when"], chance=P(L["chance"], "desc", L["why"]), near=P(L["near"], "desc", L["why"] + " (0 = any distance)"), every=L.get("every", 0), area=L.get("area", "attacker"), r=L.get("r", 0), hit=hit_of(L["ent"]), **({"buffs": bs} if (bs := [buff_of(s["StatusId"], rank, curves, False, s, pid) for s in hit_statuses(L["ent"])]) else {}))], notes
    if pid == 10694 and names == {"Logic"}: return [dict(op="charge_el", el="Light", n=2, gain=1, cap=20, why="script of status 25314: element 103 (Light), counter 2, one stack of status 24031; its heal (5 stacks or more used at once) is a heals row")], notes
    if pid == 10695 and names == {"HpLessThan"}:
        v = LY.decode(stid, "FightStatusHpLessThanComponent"); stun = next(s for s in hit_statuses(13890) if s["StatusId"] == STUN)
        return [dict(op="low_hp_shield", below=P(v["HpLessThanPercentage"], "db-entity", "HpLessThanPercentage of status %d" % stid), once=v.get("MaxCount") == 1, shields=[shield_of(24699, rank, curves)],
                     burst=dict(id=24699, r=P(2, "desc", "item_10695 text"), hit=hit_of(13890), stun=P(stun["BasePercent"], "db-entity", "StatusList of damage 13892: Stun, x effect rate")))], notes
    if pid == 10696 and names == {"Logic"}:
        return [dict(op="own_turn_end", r=P(2, "desc", "item_10696 text"), hit=hit_of(13900), need=COLD, buff=buff_of(COLD, rank, curves, False, dict(BasePercent=.6), pid), why="script of status 25316: rate 0.6; the moment inside the turn's end is assumed (before own statuses count down)")], notes
    if pid == 10699 and names == {"RoundStart"}:
        res, vul = MC.prop_row(24158), MC.prop_row(24822)
        b1 = MC.prop_buff(24158, rank, curves, False, pid, dict(BasePercent=1.0)); b2 = MC.prop_buff(24822, rank, curves, False, pid, dict(BasePercent=1.0, AffectedByProp=True))
        b1["mods"] = [dict(prop="KongFuResistance", val=P(scaled(res, "KongFuResistance", rank, curves) * curves["1801"][MC.SLOT_LV]["KongFuResistance"], "assumed", "TbEntityProp(24158).KongFuResistance x rank curve x level-1801 value (Physical RES; monsters without it lose nothing)"))]
        b2["mods"] = [dict(prop="StatusDmgVulnerablePerPhysical", val=P(scaled(vul, "StatusDmgVulnerablePer", rank, curves), "db", "TbEntityProp(24822).StatusDmgVulnerablePer x rank curve; entry_24822_desc: Physical damage only"))]
        b1["unmodelled"] = b2["unmodelled"] = []
        return [dict(op="own_turn_start", r=P(5, "desc", "item_10699 text"), buffs=[b1, b2])], notes
    if pid == 10567 and names == {"Logic"}:
        pr = MC.prop_row(stid)
        return [dict(op="reflect", el="Light", frac=P(scaled(pr, "DamageByDamage", rank, curves), "db", "TbEntityProp(%d).DamageByDamage x rank curve" % stid), fixed=P(scaled(pr, "FixedDamageByDamage", rank, curves), "assumed", "FixedDamageByDamage x rank curve x level-1801 value"),
                     why="item_10567 text: while shielded, a share of the damage taken goes back as Light damage; the client runs it through ATK / (ATK + DEF)")], notes
    if pid == 10612 and names == {"HitApplyDamage"}:
        a, f = damage_mods(MC.prop_row(stid), rank, curves); return [dict(op="counter_boost", add=a, flat=f)], notes
    if pid == 10592 and names == {"DamageProcess"}:
        pr = MC.prop_row(stid)
        return [dict(op="vs_taunt", reduce=P(scaled(pr, "StatusDmgReducePer", rank, curves), "db", "TbEntityProp(%d).StatusDmgReducePer x rank curve; attacker must have action 58 (Taunt)" % stid), flat=P(scaled(pr, "FixedStatusDmgReduce", rank, curves), "assumed", "FixedStatusDmgReduce x rank curve x level-1801 value"))], notes
    if pid == 10614 and names == {"DamageSkill"}:
        pr = MC.prop_row(24436)
        return [dict(op="sigil", chance=P(1.0, "db-entity", "BasePercent of status 24436"), add=P(scaled(pr, "StatusDmgVulnerablePer", rank, curves), "db", "TbEntityProp(24436).StatusDmgVulnerablePer x rank curve"), flat=P(scaled(pr, "FixedstatusDmgVulnerable", rank, curves), "assumed", "FixedstatusDmgVulnerable x rank curve x level-1801 value"),
                     why="on a block the attacker is marked; its next damage taken from a Technique is raised once (status 24436: MaxCount 1, AutoDestory)")], notes
    if names == {"DamageSkill"}:          # when the wearer is damaged
        d = LY.decode(stid, "FightStatusDamageSkillComponent")
        if not d.get("Damage") or d.get("Crit") or d.get("Cure") or d.get("ConditionCount", 1) > 1 or d.get("SkillId") or d.get("SkillCfgs"): return None
        ents = [dict(StatusId=d["StatusId"], BasePercent=1.0, ApplyTarget=2)] if d.get("StatusId") else []
        for e in ents + (d.get("StatusCfgs") or []):
            me = e.get("ApplyTarget") == 2; b = buff_of(e["StatusId"], rank, curves, me, e, pid)
            if not b: return None
            b["chance"]["v"] = round(b["chance"]["v"] * (d.get("Rate") or 1.0), 6)
            if g.raw(e["StatusId"], "FightStatusHitDmgAddPerComponent") and LY.decode(e["StatusId"], "FightStatusHitDmgAddPerComponent").get("DurationSkillCount") == 1: b["next_cast"] = True      # used up by the next Technique
            ops.append(dict(op="hurt_buff", when="block" if d.get("Block") else "hurt", buff=b))
        return ops, notes
    if names == {"ActionExist"}:
        v = plain(stid, "FightStatusActionExistComponent")
        if not v or v[2] != [60]: return None
        b = self_buff(v[1]); return ([dict(op="shield_buff", buff=b)], notes) if b else None
    if names == {"ActionEnd"}:
        v = LY.decode(stid, "FightStatusActionEndComponent")
        if v["ActionTypes"] != [60] or not v.get("IsTargetTypeAllEnd") or len(v["Skills"]) != 1: return None
        ent = v["Skills"][0]["SkillId"]; h = hit_of(ent); m = re.search(r"within (\d+) grids", txt)
        if not h or not m: return None
        bs = [buff_of(s["StatusId"], rank, curves, False, s, pid) for s in hit_statuses(ent)]
        if None in bs: return None
        return [dict(op="shield_break", r=P(int(m.group(1)), "desc", "item_%d text" % pid), hit=h, buffs=bs)], notes
    if names == {"HpLessThan"}:
        v = LY.decode(stid, "FightStatusHpLessThanComponent"); sh = [shield_of(s, rank, curves) for s in v.get("StatusList") or []]
        if not sh or None in sh: return None
        return [dict(op="low_hp_shield", below=P(v["HpLessThanPercentage"], "db-entity", "HpLessThanPercentage of status %d; again each time HP falls through it" % stid), shields=sh)], notes
    if names == {"HitCustomCure", "Prop"}:
        pr = MC.prop_row(stid)
        if "SuckHpByDamage" not in pr["f"]: return None
        return [dict(op="lifesteal", by_dmg=P(scaled(pr, "SuckHpByDamage", rank, curves), "db", "TbEntityProp(%d).SuckHpByDamage x rank curve" % stid), fixed=P(scaled(pr, "FixedSuckHp", rank, curves), "assumed", "FixedSuckHp x rank curve x level-1801 value, x the hit's skill factor"), cap=P(.5, "db-entity", "FightDamageLimit 5000: at most 50% of max HP per hit"))], notes
    if names == {"KillSkill"}:
        v = LY.decode(stid, "FightStatusKillSkillComponent")
        if v.get("SkillEntId") or not v.get("StatusEntClassId") or v.get("Rate") != 1.0: return None
        b = self_buff(v["StatusEntClassId"]); return ([dict(op="kill_buff", buff=b)], notes) if b else None
    if names == {"HitDmgAddPer"}:
        v = LY.decode(stid, "FightStatusHitDmgAddPerComponent"); t = v.get("StatusType") or {}
        if t.get("Target") != 5 or t.get("AnyStatusTypes") != [2, 3] or t.get("MaxStatusCount", -1) > 0 or t.get("Unit") != 1.0 or v.get("DurationSkillCount", 0) > 0 or v.get("HitSkillElementTypes") or v.get("HitSkillEntityClassIds"): return None
        a, f = damage_mods(MC.prop_row(stid), rank, curves); return [dict(op="vs_debuff", add=a, flat=f, why="AnyStatusTypes [2,3] of status %d: target has a debuff or an ailment" % stid)], notes
    if names == {"PropByStatus"}:
        pr = MC.prop_row(stid)
        if set(pr["f"]) != {"StatusShieldAddPercent"}: return None
        return [dict(op="stat", prop="StatusShieldAddPercent", v=P(scaled(pr, "StatusShieldAddPercent", rank, curves), "db", "TbEntityProp(%d).StatusShieldAddPercent x rank curve (shields that scale with DEF)" % stid))], notes
    if names in ({"HitSkill"}, {"DoDamageHandle"}):      # the wearer's Technique hits put a status on the enemy
        v = LY.decode(stid, "FightStatus%sComponent" % next(iter(names)))
        if v.get("Cure") or not v.get("Damage", True) or v.get("SkillCfgs") or not v.get("StatusCfgs") or v.get("ConditionCount", 1) > 1 or v.get("Crit") or v.get("Block") or v.get("MaxInvokeCount", -1) not in (-1, 0) or v.get("MaxTriggerCount", -1) not in (-1, 0) or v.get("TargetActionTypes") or v.get("HitSkillEntityClassIds"): return None
        els = v.get("HitSkillElementTypes") or []
        if len(els) > 1: return None
        for e in v["StatusCfgs"]:
            if e.get("ApplyTarget") != 5: return None
            b = buff_of(e["StatusId"], rank, curves, False, e, pid)
            if not b: return None
            b["chance"]["v"] = round(b["chance"]["v"] * v.get("Rate", 1.0), 6); o = dict(op="hit_buff", buff=b)
            if els: o["el"] = MC.ELEM[els[0]]
            ops.append(o)
        return ops, notes
    if names == {"MoveRange"}:           # aura: enemies that end their turn near the wearer
        inner = [e for e in g.refs(stid) if "FightStatusRoundEndComponent" in g.comps(e)]; m = re.search(r"within (\d+) grids", txt)
        if len(inner) != 1 or not m or "end" not in txt: return None
        v = LY.decode(inner[0], "FightStatusRoundEndComponent"); cf = v.get("TriggerSkillCfgs") or []
        if len(cf) != 1: return None
        ent = cf[0]["SkillId"]; sts = hit_statuses(ent); bs = {s["StatusId"]: buff_of(s["StatusId"], rank, curves, False, s, pid) for s in sts}
        if None in bs.values(): return None
        rnd = re.search(r"(\d+) to (\d+) random stacks", txt)
        return [dict(op="foe_turn_end", r=P(int(m.group(1)), "desc", "item_%d text" % pid), hit=hit_of(ent), buffs=list(bs.values()), times=[int(rnd.group(1)), int(rnd.group(2))] if rnd else [1, 1])], notes
    if "HpDecreaseUnit" in names and names <= {"HpDecreaseUnit", "HpIncreaseUnit"}:
        v = LY.decode(stid, "FightStatusHpDecreaseUnitComponent")
        if v.get("Skills") or len(v.get("StatusList") or []) != 1 or v.get("TargetType") != 2: return None
        b = self_buff(v["StatusList"][0]["StatusId"]); return ([dict(op="hp_lost_buff", unit=P(v["UnitHpPer"], "db-entity", "UnitHpPer of status %d" % stid), buff=b)], notes) if b else None
    if pid == 10636 and names == {"Start"}:
        b = self_buff(24032); return [dict(op="turn_buff", first=1, count=1, per_el="Light", buff=b, why="item_10636 text: one stack per equipped Technique that deals Light damage")], notes
    if pid == 10635 and names == {"RoundEnd"}: return [dict(op="charge", start=0, gain=2, cap=20, why="status 25251: two stacks of status 24031 at the end of the wearer's turn, MaxStackedCount 20")], notes
    if pid == 10662:
        b = self_buff(24187); b["rounds"] = P(2, "desc", "item_10662 text (2 turns; DurationRound of status 24187 is 1)")
        return [dict(op="charge", start=14, gain=0, cap=20, every=2, buff=b, why="status 25278: 14 stacks at the start, one buff per 2 stacks used")], notes
    if pid == 10613 and "CureReduce" in names: return [dict(op="stat", prop="BeCureAddPercent", v=P(scaled(MC.prop_row(stid), "BeCureAddPercent", rank, curves), "db", "TbEntityProp(%d).BeCureAddPercent x rank curve" % stid)), dict(op="stat", prop="BeCureAdd", v=P(scaled(MC.prop_row(stid), "BeCureAdd", rank, curves), "assumed", "TbEntityProp(%d).BeCureAdd x rank curve x level-1801 value" % stid)), dict(op="heal_shield", id=stid, rounds=P(2, "desc", "item_10613 text"), why="healing becomes a shield 1:1 for 2 turns; what is left turns into HP when it ends. A new heal adds to it and restarts the 2 turns (assumed)")], notes
    if pid == 10616 and names == {"RoundCheckSkill"}:
        b = self_buff(24432); return [dict(op="idle_buff", buff=b)], notes
    if names == {"RoundStart"}:
        v = LY.decode(stid, "FightStatusRoundStartComponent")
        if v.get("ListenTargetType") != 2 or v.get("TargetActions") or v.get("TargetHpPer", -1) not in (-1, 0) or v.get("Rate") != 1.0 or v.get("MeetCount", 1) > 1 or v.get("StatusRandomOneTrigger") or v.get("TriggerTargetNotStatus") or v.get("RemoveOldStatusOnInvoke"): return None
        first = v.get("DelayRound", 0) + 1; cnt = v.get("MaxCount") or -1; sts = list(v.get("StatusTriggerStatusCfgs") or [])
        for c in v.get("StatusTriggerSkillCfgs") or []:
            pr = MC.prop_row(c["SkillId"])
            if pr and ("SkillAttack1" in pr["f"] or "SkillCureByHp" in pr["f"]): return None
            try:
                if LY.decode(c["SkillId"], "FightSkillComponent")["SkillType"] != 2: return None
            except Exception: return None
            sts += hit_statuses(c["SkillId"])
        if not sts: return None
        for s in sts:
            i = s["StatusId"]; nm = set(MC.status_core(i)[0])
            if i == 24063:
                pr = MC.prop_row(24033)
                ops.append(dict(op="vs_cold", reduce=P(scaled(pr, "StatusDmgReducePer", rank, curves), "db", "TbEntityProp(24033).StatusDmgReducePer x rank curve"), flat=P(scaled(pr, "FixedStatusDmgReduce", rank, curves), "assumed", "FixedStatusDmgReduce x rank curve x level-1801 value"), per=P(.2, "assumed", "text: 'each stack of Cold increases this reduction by 20%': read as x (1 + 0.2 per stack after the first)")))
            elif i == 24669: continue          # Anchor: only against being pushed or pulled (entry_24669_desc), which the model does not have
            elif "FightStatusShieldPersistentComponent" in nm:
                pr = MC.prop_row(i) or dict(f={}, rank_curve=0)
                if "ShieldByConvertedCurHp" in pr["f"]: ops.append(dict(op="start_shield", back=bool((LY.decode(i, "FightStatusShieldPersistentComponent") or {}).get("IsConvertShieldToHp")), id=i, hp=P(scaled(pr, "ShieldByConvertedCurHp", rank, curves), "db", "TbEntityProp(%d).ShieldByConvertedCurHp: this share of current HP becomes a shield" % i)))
                else:
                    sh = shield_of(i, rank, curves)
                    if not sh: return None
                    ops.append(dict(op="start_shield", id=i, shield=sh))
            else:
                if "FightStatusMoveRangeComponent" in nm and "FightStatusPropComponent" not in nm: return None
                b = self_buff(i, entry=s)
                if not b or not b["mods"]: return None
                if pid == 10590: ops.append(dict(op="start_hp_cost", frac=P(.5, "desc", "item_10590 text: consumes 50% of current HP before the battle")))
                ops.append(dict(op="turn_buff", first=first, count=cnt, buff=b))
        return ops, notes
    return None

# passives that only ever help other characters or cancel a movement the model does not have: nothing to do in a fight with one character
HEAL_OK = {10615, 10632}          # healing Charms whose whole text is in extract_rules.HEAL_PASSIVES
SOLO_NOOP = {}          # the ally Charms act only with the pretend teammate switched on (kit_lines, engine opts.ally)

def active_kit(sid, ec, row, rank, curves):
    """ops of single Techniques that the general decoder cannot express"""
    txt = DS.func(sid) or ""; kit = []
    try: sk = MC.dec_loose(ec, "FightSkillComponent")
    except Exception: sk = {}
    if sk.get("ResetCDAtStart"): row["zero_cd"] = P(True, "db-entity", "FightSkillComponent.ResetCDAtStart: ready on turn 1")
    if "before battle starts" in txt and row["mode"]["v"] == "self": row["precast"] = P(True, "desc", "item_%d text: also cast once before the battle" % sid)
    if sid in (10082, 10184):
        kit.append(dict(op="dmg_shield", id=24377, frac=P(.2, "db-entity", "DamageCostHpPer of status 24377"), cap=P(.5, "db-entity", "FightDamageLimit 5000: 50% of max HP"), rounds=P(2, "db-entity", "DurationRound of status 24377")))
    if sid == 10161:
        kit.append(dict(op="ramp", per=P(scaled(MC.prop_row(24183), "StatusDmgAddPer", rank, curves), "db", "TbEntityProp(24183).StatusDmgAddPer x rank curve"), max=P(10, "db-entity", "MaxStackedCount of status 24183")))
    if sid == 10162:
        kit.append(dict(op="def_diff", unit=P(.05, "db-entity", "FightHitTransientPropDiff.PropDiffPercent"), per=P(.05, "db-entity", "DamageDiffPercent"), max=P(.5, "db-entity", "DamageDiffPercentMax")))
    if sid == 10105:
        kit.append(dict(op="spend_shield", why="CostType 2, DamageType 6 (SkillCost): damage basis = the shield strength removed; without a shield it is not cast (assumed)"))
    if sid in (10137, 10214):
        kit.append(dict(op="charge_boost", need=P(5, "db-entity", "ConsumeStackCount of status 24079"), add=P(scaled(MC.prop_row(24079), "StatusDmgAddPer", rank, curves), "db", "TbEntityProp(24079).StatusDmgAddPer x rank curve")))
    if sid == 10165:
        b = buff_of(COLD, rank, curves, False, dict(BasePercent=.5, AffectedByProp=True), sid); kit.append(dict(op="shield_react", id=24184, buff=b, why="item_10165 text: while this shield holds, being hit by a Technique has a 50% base chance to put Cold on the attacker"))
        row["noop_reasons"] = []
    if sid == 10163: kit.append(dict(op="charge_recast", need=P(10, "desc", "item_10163 text")))
    if sid in (10017, 10138):
        a, b = {10017: (10970, None), 10138: (12875, 12873)}[sid]; h = hit_of(a); row["factor"] = P(h["factor"]["v"], "db-entity", "child skill %d of the pulling hit (ChildSkillCfg)" % a)
        if b: h2 = hit_of(b); kit.append(dict(op="second_hit", factor=h2["factor"], entity=b))
        row["buffs"] = [x for x in [buff_of(s["StatusId"], rank, curves, False, s, sid) for s in hit_statuses(b or a)] if x]
    if sid == 10196: kit.append(dict(op="charge_all", per=P(.07, "db-entity", "script of skill 13820: 700 / 10000 of the hit per Charge stack; all stacks used")))
    if sid == 10197: kit.append(dict(op="charge_hit", gain=1, cap=20, why="script of skill 13830: one stack of status 24031 per hit"))
    if sid == 10198:
        b = buff_of(24697, rank, curves, True, {}, sid); b["rounds"] = P(-1, "db-entity", "DurationRound 1, counted at the START of the caster's turn (RoundUpdateTiming 0)"); b["until_start"] = True
        kit.append(dict(op="cold_hit_buff", need=COLD, buff=b))
    if sid == 10201: kit.append(dict(op="execute", below=P(.3, "db-entity", "script of skill 13870: 0.3"), add=P(.5, "db-entity", "script of skill 13870: 5000 / 10000 of the hit")))
    if sid == 10108:
        b = buff_of(24426, rank, curves, True, {}, sid); b["rounds"] = P(2, "db-entity", "DurationRound of status 24425 (the aura that carries it)"); row["buffs"] = [b]
    if sid == 10122:          # 'inflict 1 random debuff': one of the three, not all of them
        for b in row.get("buffs") or []: b["chance"] = P(round(b["chance"]["v"] / 3, 6), "desc", "item_10122 text: 70% to inflict 1 random debuff of three")
    if sid == 10074:          # pulls the enemies of the chosen square in front of the caster, then strikes them there: read as three strikes on the chosen square (assumed)
        areas = row["shape"]["v"]["areas"]; row["shape"]["v"]["areas"] = [areas_at_target(ec)] * len(areas); row["post"] = []
        kit.append(dict(op="gather", cells=areas_in_front(ec), why="the first hit pulls the chosen square to the grids of the later hits' area in front of the caster (FightHit scopes)"))
    if sid == 10188: kit += salvo(ec, row, rank, curves)
    if sid in KL.TECH: kit += KL.TECH[sid](KL.C(sid, rank, curves), row); row["noop_reasons"] = []
    if sid in KL.ALSO: kit += KL.ALSO[sid](KL.C(sid, rank, curves), row); row["noop_reasons"] = []
    if kit: row["kit"] = kit
    return kit
def areas_in_front(ec):
    """cells of the damaging hits, relative to the caster facing forward"""
    h = LY.decode(ec, "FightSkillComponent")["HitList"][1]["ClassId"]
    return [[q["Pos"]["X"], q["Pos"]["Y"]] for q in LY.decode(h, "FightHitFixedComponent")["Scope"]]
def areas_at_target(ec):
    """cells of the damage-less first hit (the pulled square), relative to the chosen grid"""
    h = LY.decode(ec, "FightSkillComponent")["HitList"][0]["ClassId"]
    return [[q["Pos"]["X"], q["Pos"]["Y"]] for q in LY.decode(h, "FightHitFixedComponent")["Scope"]]
def salvo(ec, row, rank, curves):
    """Triune Salvo (no in-game text): a RandomTarget hit with three sub-hits, i.e. three waves, each with its own debuff. Read like Wind's Delight. That each wave deals the whole factor is assumed."""
    sk = LY.decode(ec, "FightSkillComponent"); first = sk["HitList"][0]; rt = MC.dec_loose(first["ClassId"], "FightHitRandomTargetComponent"); xy = lambda p: [p["X"], p["Y"]]
    subs = [MC.dec_loose(h["ClassId"], "FightHitFixedComponent") for h in rt["HitList"]]
    row["shape"] = P(dict(range=[xy(p) for p in sk["Range"]], near=not sk["RangeType"], anchor=first["ActOnSouce"], reset=False, waves=len(subs), areas=[[xy(q["Pos"]) for q in subs[0]["Scope"]]], pick=[xy(q["Pos"]) for q in rt["Scope"]]), "db-entity", "FightHitRandomTarget of entity %d" % ec)
    row["waves"] = P(len(subs), "db-entity", "sub-hits of the RandomTarget hit"); row["mode"] = P("waves", "db-entity", "FightHitRandomTarget")
    row["buffs"] = [b for h in subs for s in MC.dec_loose(h["DamageId"], "FightDamage")["StatusList"] for b in [buff_of(s["StatusId"], rank, curves, False, s, 10188)] if b]
    return []
# Techniques whose missing pieces are all covered by active_kit / the general decoder: component names that must not flag them any more
ACTIVE_OK = {10017, 10010, 10048, 10135, 10082, 10184, 10105, 10108, 10137, 10214, 10138, 10140, 10161, 10162, 10163, 10196, 10197, 10198, 10201} | set(KL.TECH) | {10062, 10147, 10002, 10195, 10190, 10182, 10092} | set(SU.CAST)
STUN_EACH = {10048}         # 'each hit has a chance to Stun'
TWIN = {10163: 13223, 10100: 12093}      # 10163's own skill entity has an undecodable filter; the entity of its repeat cast (same hit, factor, element) is read instead
