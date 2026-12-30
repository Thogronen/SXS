r"""Build the rule rows the interpreter runs, FROM the game tables, and mark what could not come from them.

    python sim_port\rules\extract_rules.py            ->  rules\out\rules_db.json        (database values wherever the DB holds them)
                                                          rules\out\rules_baseline.json  (same rows + the Python baseline's typed values where they differ)
                                                          rules\out\typed_vs_db.md       (every typed number of the Python sim checked against the DB)
Read-only: sxs.db, data\entities\fight_entities.jsonl (via grid_sim), data\level_props.csv, sim_port\data\sxs_sim.json (character state, stats, stages).
Every parameter is {v, src, ref}: src = db | db-entity | derived | desc | hand | state.
src desc = description-stated: read from the game's own English skill text (strings item_<id>_func_desc / entry_<id>_desc). Evidence, not table-verified.
"""
import sys, os, json, csv, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import graph as g
import desc as DS
import functools
import layout as LY
import mechanics as MC
ROOT = g.ROOT
OUT = os.environ.get("RULES_OUT") or os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
# Level of the player's skill SLOTS: the one input for the flat part of every player skill (damage, heal, summon stats; also the level-scaled Charm stats).
# The game gives an equipped skill its slot's level, not the player's (facts SL001). 38 is the measured account of 2026-12-16 (B026); SXS_SLOT=n switches it,
# and the engines also take a changed `slot_level` in the rules at run time (that leaves the Charm stats baked here as they are).
SLOT = int(os.environ.get("SXS_SLOT") or 38)
EXPORT = json.load(open(os.environ.get("SXS_SIM_DATA") or os.path.join(os.path.dirname(HERE), "data", "sxs_sim.json")))     # SXS_SIM_DATA=..\data\sxs_sim_scen.json RULES_OUT=out_scen: the scenario stages (export_data.py --scen)
HAND = json.load(open(os.path.join(HERE, "hand.json")))
RANK_ENV = int(os.environ["SXS_RANK"]) if os.environ.get("SXS_RANK") else None     # SXS_RANK=n: every player skill and charm row is generated at rank n (rank_tabs.py uses this to write the per-rank patches `at_rank`)

def P(v, src, ref=None):
    d = {"v": v, "src": src}
    if ref: d["ref"] = ref
    return d

# ---------------------------------------------------------------- curves (rank / level curves the rows refer to)
NEED = {2022: "SkillAttack1,SkillFixedAttack1", 2010: "SkillAttack1,SkillFixedAttack1,SkillCureByHp,SkillFixedCure", 2011: "SkillAttack1,SkillFixedAttack1,SkillCureByHp,SkillFixedCure", 3021: "*", 3000: "*", 3001: "*", 3012: "*", 1801: "SkillFixedAttack1,ElementMaster,SkillFixedShield,SkillFixedCure,FixedAttack,FixedDefence,FixedSpeed,FixedStatusDmgAdd,FixedStatusDmgReduce,FixedstatusDmgVulnerable,FixedBlockValue,FixedDamageByDamage,FixedSuckHp,StatusFixedAdd1,StatusFixedAdd2,KongFuResistance,FixedCritPower,CritPower,FixedStatusIgnoreDefence,BeCureAdd,CureAdd,FixedMaxHp,MaxHp,Attack,Defence,Speed,EffectRate,EffectDodge,CritRatePercentValue,BlockAvoidPercentValue,WindDamageAdd,WaterDamageAdd,FireDamageAdd,LightDamageAdd,DarkDamageAdd,StatusFixedShieldAdd", 3030: "*", 2051: "*"}   # "*" = every prop of the rank curve (status buffs)
# Which level curve a skill's flat part is read on depends on the skill's group and the CHARACTER's sub rank (TbEntityPropGroupLevelInfo; facts SL002, SL003).
# SXS_SUBRANK=Silver1 switches it; the default is the exported character (battle_sim.SUBRANK).
SUB_RANK = os.environ.get("SXS_SUBRANK") or g.G.bs.SUBRANK
GROUP_CURVE = {str(a): c for a, c in g.q("select GroupId, LevelPropId from TbEntityPropGroupLevelInfo where SubRank=?", SUB_RANK)}
assert GROUP_CURVE, "unknown sub rank " + SUB_RANK
for c in GROUP_CURVE.values(): NEED.setdefault(c, "SkillFixedAttack1,SkillFixedCure")
def load_curves():
    cur = {}
    with open(os.path.join(ROOT, "data", "level_props.csv"), encoding="utf-8") as f:
        next(f)
        for line in f:
            cid, lv, prop, raw, _ = line.rstrip("\n").split(",")
            c = int(cid)
            if c in NEED and (NEED[c] == "*" or prop in NEED[c].split(",")):
                cur.setdefault(str(c), {}).setdefault(lv, {})[prop] = int(raw)
    return cur
CURVES = load_curves()
MC.CURVES_FOR_TICKS = CURVES
import kit as KIT          # conditional mechanics (counterattacks, block / shield / damage-taken reactions, auras, Charge)

def prop_row(eid):
    r = g.q("select RankPropId, PropFactors from TbEntityProp where EntityId=?", eid)
    if not r: return None
    return dict(rank_curve=r[0][0], f={k: v / 10000 for k, v in json.loads(r[0][1] or "{}").items()})

# ---------------------------------------------------------------- readers for values the tables / decoded entities DO hold
import re, struct
ELEM = {0: "None", 100: "Wind", 101: "Water", 102: "Fire", 103: "Light", 104: "Dark", 200: "Abyss"}
def entity_element(ec):
    """FightSkillComponentInfo.Key(5) ElementType of a skill entity (decompiled Common\\FightSkillComponentInfo.cs, enum ElementType)."""
    b = g.raw(ec, "FightSkillComponent"); i = 3; head = []
    for _ in range(8):
        v, i = g.G.rd(b, i); head.append(v)
    return ELEM.get(head[5], head[5]), head[0]        # element, SkillType (0 attack, 2 buff, 4 summon)

def child_skill_factor(hit):
    """damage-less hit (DamageType None): its damage entity points at a child skill (ChildSkillCfg) that carries the factor."""
    for h in [hit] + [x for x in sorted(g.refs(hit)) if g.hit_comp(x)]:
        d = g.damage_id(h)
        if not d: continue
        for x in sorted(g.refs(d)):
            pr = prop_row(x)
            if pr and "SkillAttack1" in pr["f"]: return x, pr
    return None

def walk_statuses(sid):
    r = g.walk(sid)
    return r[1] if r else {}

def falloff_rate(sid):
    for e, cs in walk_statuses(sid).items():
        if "FightStatusDamageFalloffComponent" in cs:
            b = g.raw(e, "FightStatusDamageFalloffComponent"); m = re.search(rb"\x3f\x80\x00\x00\xcd(..)", b)
            if m: return int.from_bytes(m.group(1), "big") / 10000, e
    return None

def status_dmg_add(sid):
    """FightStatusHitDmgAddPer status with a StatusDmgAddPer prop (Energy Burst +50% next cast)."""
    for e, cs in walk_statuses(sid).items():
        if "FightStatusHitDmgAddPerComponent" in cs:
            pr = prop_row(e)
            if pr and "StatusDmgAddPer" in pr["f"]: return e, pr
    return None

# ---------------------------------------------------------------- readers on top of the layout-following decoder (layout.py)
def hit_infos(ec):
    """[(hit entity, kind, decoded component)] of a skill entity, in HitList order"""
    out = []
    for hh in LY.decode(ec, "FightSkillComponent")["HitList"]:
        for c in g.comps(hh["ClassId"]):
            if c.startswith("FightHit") and c.endswith("Component") and not c.startswith(("FightHitTransient", "FightHitExt")):          # those two only modify the hit
                try: out.append((hh["ClassId"], c[8:-9], LY.decode(hh["ClassId"], c)))
                except Exception: out.append((hh["ClassId"], c[8:-9], None))
    return out
def cells(v): return frozenset((q["Pos"]["X"], q["Pos"]["Y"]) for q in ((v or {}).get("Scope") or (v or {}).get("BaseScopes") or []))
def derive_mode(ec):
    """hit-to-area mode from the hit entities: SkillType 2 self / 4 summon; RandomTarget waves; damaging hits (DamageType != None)
    1 -> once; repeated on one single cell -> single; repeated on the same area -> each; slices of one area -> once."""
    sk = LY.decode(ec, "FightSkillComponent")
    if sk["SkillType"] == 2: return "self", "SkillType 2 (buff)"
    if sk["SkillType"] == 4: return "summon", "SkillType 4 (summon)"
    hs = hit_infos(ec)
    if any(k == "RandomTarget" for _, k, _ in hs): return "waves", "FightHitRandomTarget"
    if any(k == "Chained" for _, k, _ in hs): return "once", "FightHitChained (chain is a post step)"
    dm = [(e, v) for e, k, v in hs if v and v["DamageType"] != 0]
    if len(dm) <= 1: return "once", "%d damaging hit" % len(dm)
    sets = {cells(v) for _, v in dm}
    if len(sets) > 1: return "once", "%d hits are slices of one area (different cells)" % len(dm)
    if len(next(iter(sets))) == 1: return "single", "%d repeated hits on one cell" % len(dm)
    return "each", "%d repeated hits on the same %d-cell area" % (len(dm), len(next(iter(sets))))
def slice_areas(ec):
    """indices (in HitList order = order of the shape's areas) of the damaging hits when they are DIFFERENT parts of one attack; [] otherwise. Every part strikes: the item
    texts say "Large targets may take multiple hits". The first version of the engine struck only area 0, so such a skill missed a target standing in any other part."""
    hs = hit_infos(ec)
    if any(k != "Fixed" for _, k, _ in hs): return []
    dm = [(i, cells(v)) for i, (_, _, v) in enumerate(hs) if v and v["DamageType"] != 0]
    return [i for i, _ in dm] if len(dm) > 1 and len({c for _, c in dm}) > 1 else []
def chain_len(ec):
    """linked FightHitChained entities: first strike + (len-1) chained jumps; Repeat=False -> each enemy once"""
    h = LY.decode(ec, "FightSkillComponent")["HitList"][0]["ClassId"]; n = 0; rep = False
    while h and n < 60:
        v = LY.decode(h, "FightHitChainedComponent"); n += 1; rep = rep or v["Repeat"]
        h = v["NextHitList"][0]["ClassId"] if v["NextHitList"] else 0
    return n, rep
def pull_radius_db(ec):
    """damage-less hit (DamageType None) = the pull; its Scope is the pulled area around the target grid. A RandomTarget hit is damage-less too but only picks targets."""
    for e, k, v in hit_infos(ec):
        if v and v["DamageType"] == 0 and k != "RandomTarget":
            cs = cells(v); return max(abs(a) + abs(b) for a, b in cs), e
    return None

# ---------------------------------------------------------------- actives
def shape_of(ec, hand):
    if "shape" in hand:
        h = hand["shape"]
        rng = [[x, y] for x in range(-4, 5) for y in range(-4, 5) if abs(x) + abs(y) <= 4] if h["range"] == "diamond4" else h["range"]
        s = dict(range=rng, near=h["near"], anchor=h["anchor"], reset=False, waves=0, areas=h["areas"])
        return P(s, "hand", h["why"])
    try:
        first = LY.decode(ec, "FightSkillComponent")["HitList"][0]
        if g.hit_comp(first["ClassId"]) == "FightHitChainedComponent":          # first strike of a chain: cast cells of the skill, area of the first linked hit
            sk = LY.decode(ec, "FightSkillComponent"); xy = lambda p: [p["X"], p["Y"]]
            s = dict(range=[xy(p) for p in sk["Range"]], near=not sk["RangeType"], anchor=first["ActOnSouce"], reset=bool(sk["ResetCDAtStart"]), waves=0, areas=[[xy(q["Pos"]) for q in LY.decode(first["ClassId"], "FightHitChainedComponent")["Scope"]]])
            return P(s, "db-entity", "FightSkillComponent / FightHitChained of entity %d" % ec)
    except Exception: pass
    try:
        s = g.G.skill_shape(ec)
    except Exception as e:
        return P(None, "db-entity", "shape not decodable (%s): hit component is not Fixed/RandomTarget" % type(e).__name__)
    s = json.loads(json.dumps(s, default=list))
    return P(s, "db-entity", "FightSkillComponent/FightHit* of entity %d" % ec)

MODE_CHECK = []     # (skill, hand mode, derived mode)
DESC_DIFF = []      # (what, id, hand/typed value, description value)
def auto_post(ec, h, sid):
    """post / on_strike ops for a skill with no hand entry: read what the hit entities hold"""
    post = []
    try:
        hs = hit_infos(ec)
    except Exception:
        return post
    if any(k == "Chained" for _, k, _ in hs):
        txt = DS.func(sid)
        rg = DS.num(txt, r"within (\d+) grids of the target", conv=int)
        nlink, rep = chain_len(ec)
        post.append(dict(op="chain", jumps=nlink - 1, range=rg or DS.num(txt, r"enemy within (\d+) grids up to", conv=int) or 4, each_once=not rep, **({"revisit": True} if rep else {})))
    # a damage-less hit alone is not proof of a pull (Void Slash has one): the text must say so, or the skill entity must carry a move action
    moves = "pull" in (DS.func(sid) or "").lower() or any("FightActionSkillMove" in g.comps(x) for x in (g.walk(sid, 3) or ([], {}))[1])
    if sid not in KIT.SU.CAST and moves and pull_radius_db(ec): post.append(dict(op="pull", radius=pull_radius_db(ec)[0], skip_resilient=True))
    return post

def hp_bonus(ec, pr):
    """more damage for every share of max HP the target has already lost (Soul Reap, Starfire Annihilation, Grim Pursuit)"""
    return P(dict(unit=pr["f"]["SkillTargetReduceHpPer"], per=pr["f"]["SkillDmgUnitAddPer"], max=pr["f"]["SkillDmgMaxAddPer"]), "db", "TbEntityProp(%d).SkillTargetReduceHpPer / SkillDmgUnitAddPer / SkillDmgMaxAddPer" % ec)

def hit_parts(ec, pr, row):
    """skills whose strikes are not all alike: a hit with DamageProp 201 reads SkillAttack2 (Eclipse Slash's last strike), and a damage-less hit of the list is not a strike"""
    try: hs = hit_infos(ec)
    except Exception: return
    if any(k != "Fixed" or not v for _, k, v in hs): return
    dm = [(i, v) for i, (_, _, v) in enumerate(hs) if v["DamageType"] != 0]
    if not dm: return
    a1, a2 = pr["f"].get("SkillAttack1", 0), pr["f"].get("SkillAttack2")
    if a2:
        fs = [a2 if v["DamageProp"] == 201 else a1 for _, v in dm]; base = a1 or a2
        row["factor"] = P(base, "db", "TbEntityProp(%d).SkillAttack%d" % (ec, 1 if a1 else 2))
        if any(f != base for f in fs): row["hit_factors"] = P([f / base for f in fs], "db", "TbEntityProp(%d).SkillAttack1 / SkillAttack2 by the DamageProp (200 / 201) of each damaging hit, relative to the row's factor" % ec)
    if len(dm) < len(hs) and row["mode"]["v"] in ("each", "single"):
        row["hits_db"] = P(len(dm), "db-entity", "damaging hits (the list also holds a damage-less one)")
        areas = (row["shape"]["v"] or {}).get("areas") or []
        if row["mode"]["v"] == "each" and len(areas) == len(hs): row["shape"]["v"]["areas"] = [areas[i] for i, _ in dm]

def ally_reach(sid, hits):
    """Who a Technique's heal or shield reaches when there are teammates (team fights only; alone it is the caster).
    pick: low = the n allies with the lowest HP share; all; chain (jumps in the row's post); self_low = the caster and the lowest other.
    A chain also takes Back from its hit entity: false = a jump cannot return to the one healed just before (read from the field's name and tooltip)."""
    t = DS.func(sid) or ""
    for pat, f in ((r"Heals all allies within (\d+) grids", lambda m: dict(pick="all", r=int(m[1]))),
                   (r"Heals an ally with the lowest HP percentage within (\d+) grids", lambda m: dict(pick="low", n=1, r=int(m[1]))),
                   (r"Heals the (\d+) allies with the lowest HP percentage within (\d+) grids", lambda m: dict(pick="low", n=int(m[1]), r=int(m[2]))),
                   (r"Heals an ally within (\d+) grids of the caster once\. The effect then chains .*diminished by (\d+)%", lambda m: dict(pick="chain", r=int(m[1]), fall=int(m[2]) / 100)),
                   (r"to the caster and the ally with the lowest HP percentage within (\d+) grids", lambda m: dict(pick="self_low", n=1, r=int(m[1]))),
                   (r"shield based on the caster's DEF to the ally with the lowest HP percentage within (\d+) grids", lambda m: dict(pick="low", n=1, r=int(m[1])))):
        m = re.search(pat, t)
        if not m: continue
        d = f(m)
        if d["pick"] == "chain": d["back"] = bool(LY.decode(hits[0], "FightHitChainedComponent")["Back"])
        return P(d, "desc", "item_%d text" % sid + ("; back: FightHitChainedComponent.Back of hit %d" % hits[0] if "back" in d else ""))
    return None

def ai_cfg(ec):
    """SkillAiCfg (FightSkillComponent key 23, 15 fields) of a skill entity, or None. Found by its shape near the end of the blob."""
    b = g.raw(ec, "FightSkillComponent")
    def rd(i):
        c = b[i]; i += 1
        if c < 0x80: return c, i
        if c >= 0xe0: return c - 256, i
        if 0x90 <= c <= 0x9f or c == 0xdc:
            n = c & 15
            if c == 0xdc: n, i = int.from_bytes(b[i:i + 2], "big"), i + 2
            out = []
            for _ in range(n): v, i = rd(i); out.append(v)
            return out, i
        if c in (0xc2, 0xc3): return c == 0xc3, i
        size = {0xcc: 1, 0xcd: 2, 0xce: 4, 0xd0: 1, 0xd1: 2, 0xd2: 4}
        if c in size: return int.from_bytes(b[i:i + size[c]], "big", signed=c >= 0xd0), i + size[c]
        raise ValueError(c)
    kinds = (bool, list, list, list, int, bool, bool, None, bool, int, bool, list, int, bool, list)
    found = []
    for off in range(len(b or b"") - 1):
        if b[off] != 0x9f or b[off + 1] not in (0xc2, 0xc3): continue
        try: v, _ = rd(off)
        except (ValueError, IndexError): continue
        if all(k is None or type(x) is k for x, k in zip(v, kinds)) and 0 <= v[4] <= 9: found.append(v)
    return found[0] if len(found) == 1 else None

def active_row(sid, name, rank=None):
    auto = str(sid) not in HAND["actives"]
    h = HAND["actives"].get(str(sid)) or {"auto": True}
    r = g.q("select EcEntityId, UpgradeMaterialId from TbSkillInfo where ClassId=?", sid)[0]
    pr = prop_row(r[0]) or dict(rank_curve=2010, f={})
    ec = KIT.TWIN.get(sid, r[0])
    hits = g.skill_hits(ec)
    row = dict(id=sid, name=name, kind="active", entity=ec)
    row["cd"] = P(int(round(pr["f"].get("CD", 0))), "db", "TbEntityProp(%d).PropFactors.CD" % ec)
    if "factor_expr" in h:
        cf = child_skill_factor(hits[0]) if hits else None
        row["factor_typed"] = P(eval(h["factor_expr"]), "hand", h["why_factor"])
        row["factor"] = P(cf[1]["f"]["SkillAttack1"], "db-entity", "child skill %d of the hit's damage entity (SkillAttack1)" % cf[0]) if cf else row["factor_typed"]
    elif "SkillAttack1" in pr["f"]:
        row["factor"] = P(pr["f"]["SkillAttack1"], "db", "TbEntityProp(%d).SkillAttack1" % ec)
    else:
        row["factor"] = P(0, "db", "no SkillAttack1 in TbEntityProp(%d)" % ec)
    row["rank_curve"] = P(pr["rank_curve"], "db", "TbEntityProp.RankPropId")
    if "SkillCureByHp" in pr["f"] or "SkillFixedCure" in pr["f"]:          # heal: BattleFormulaHandler.Cure = (MaxHp x SkillCureByHp + SkillFixedCure) x (1 + CureAdd) x (1 + FinalCureScale), healer = target = the player
        row["heal"] = dict(by_hp=P(pr["f"].get("SkillCureByHp", 0), "db", "TbEntityProp(%d).SkillCureByHp x rank curve (BattleFormulaHandler.Cure: caster MaxHp x this)" % ec),
                           fixed=P(pr["f"].get("SkillFixedCure", 0), "assumed", "TbEntityProp(%d).SkillFixedCure x rank curve x level-1801 SkillFixedCure at the slot level: the level scaling is ASSUMED to work like SkillFixedAttack1 / SkillFixedShield" % ec))
    row["rank"] = P(rank or RANK_ENV or (EXPORT["skills"][str(sid)]["rank"] if str(sid) in EXPORT["skills"] else 3), "state", "character: skill rank (screenshot import later); 3 = what-if default" if auto else "character: skill rank (screenshot import later)")
    el_db, skill_type = entity_element(ec)
    if "el" in h: assert el_db == h["el"], (sid, el_db, h["el"])           # hand.json 'el' is only a cross-check now
    row["el"] = P(el_db, "db-entity", "FightSkillComponentInfo.Key5 ElementType of entity %d" % ec)
    row["skill_type"] = P(skill_type, "db-entity", "FightSkillComponentInfo.Key0 SkillType (0 attack, 2 buff, 4 summon)")
    base_rank = g.q("select Rank from TbItemInfo where ClassId=?", sid)[0][0]
    row["base_rank"] = P(base_rank, "db", "TbItemInfo.Rank (quality Blue 1 / Purple 3 / Orange 6)")
    try:
        md, why = derive_mode(ec)
        if "mode" in h: MODE_CHECK.append((sid, h["mode"], md))
        row["mode"] = P(md, "db-entity", "derived from the hit entities: " + why)
    except Exception as e:
        row["mode"] = P(h.get("mode"), "hand", h.get("why_mode", "how the hits map to areas") + " (not derivable: %s)" % str(e)[:60])
    row["hits_db"] = P(len(hits), "db-entity", "number of hit entries of the FightSkillComponent")
    fo = falloff_rate(sid)
    if fo: row["falloff"] = P(fo[0], "db-entity", "FightStatusDamageFalloff status %d (int 2500 = 25%%)" % fo[1])
    else:
        row["falloff"] = P(h.get("falloff", 0), "hand" if "falloff" in h else "derived", h.get("why_falloff", "none"))
        fd = DS.num(DS.func(sid), r"decreases by (\d+)% for each subsequent hit")
        if fd is not None:
            DESC_DIFF.append(("falloff", sid, h.get("falloff"), fd / 100))
            row["falloff"] = P(fd / 100, "desc", "item_%d_func_desc: DMG decreases by N%% for each subsequent hit on the same target" % sid)
            if "falloff" in h: row["falloff"]["typed"] = h["falloff"]
    sh = shape_of(ec, h)
    row["shape"] = sh
    if sh["v"] and sh["v"]["waves"]:
        row["waves"] = P(sh["v"]["waves"], "db-entity", "FightHitRandomTargetComponent sub-hit count")
    # status chances in the damage entity
    row["statuses_db"] = []
    for hid in hits[:1]:
        did = g.damage_id(hid)
        if did:
            for sidd, ch in g.damage_statuses(did):
                row["statuses_db"].append(dict(status=sidd, chance=ch, components=[c.replace("Component", "") for c in g.comps(sidd)]))
    row["on_strike"] = []
    if h.get("control"):
        if row["statuses_db"]:
            row["on_strike"].append(dict(op="control", base=P(row["statuses_db"][0]["chance"], "db-entity", "FightDamageComponent.StatusList[0].BasePercent (status %d)" % row["statuses_db"][0]["status"]), first_only=True))
    if auto: hit_parts(ec, pr, row)
    if "SkillTargetReduceHpPer" in pr["f"]: row["hp_bonus"] = hp_bonus(ec, pr)
    if auto and row["mode"]["v"] == "once" and row["shape"]["v"]:
        try: sl = slice_areas(ec)
        except Exception: sl = []
        if sl and max(sl) < len(row["shape"]["v"]["areas"]): row["slices"] = P(sl, "db-entity", "damaging hits on different cells: every part strikes (a large target can be hit by several)")
    row["post"] = []
    for o in (auto_post(ec, h, sid) if auto else h.get("post", [])):
        o = dict(o, src="db-entity" if auto else "hand")
        txt = DS.func(sid)
        if o["op"] == "chain":
            j = DS.num(txt, r"up to (\d+) times", conv=int); rg = DS.num(txt, r"within (\d+) grids of the target", conv=int)
            nlink, rep = chain_len(ec)
            DESC_DIFF.append(("chain jumps (text vs table)", sid, j, nlink - 1)); DESC_DIFF.append(("chain reach (hand vs text)", sid, o["range"], rg))
            o["typed"] = dict(jumps=o["jumps"], range=o["range"])
            o["jumps"] = nlink - 1; o["range"] = rg or o["range"]; o["each_once"] = not rep
            o["src"] = "db-entity+desc"; o["ref"] = "jumps: %d linked FightHitChained entities from entity %d (first strike + %d jumps; Repeat=%s); reach: item_%d_func_desc (not in the chained-hit scope)" % (nlink, ec, nlink - 1, rep, sid)
        if o["op"] == "pull":
            rg = DS.num(txt, r"within (\d+) grids of the target grid", conv=int)
            pd = pull_radius_db(ec)
            DESC_DIFF.append(("pull radius (text vs table)", sid, rg, pd[0] if pd else None)); DESC_DIFF.append(("pull radius (typed vs table)", sid, o["radius"], pd[0] if pd else None))
            o["typed"] = dict(radius=o["radius"])
            if pd: o["radius"] = pd[0]; o["src"] = "db-entity"; o["ref"] = "scope of the damage-less hit %d (DamageType None) = the pulled area; text agrees (item_%d_func_desc)" % (pd[1], sid)
            elif rg: o["radius"] = rg; o["src"] = "desc"
        if o["op"] == "buff_next_cast":
            sd = status_dmg_add(sid)
            if sd:
                rk = row["rank"]["v"]
                o["mult"] = sd[1]["f"]["StatusDmgAddPer"] * (CURVES["3001"].get(str(rk), {}).get("StatusDmgAddPer", 10000) / 10000)
                o["src"] = "db"; o["ref"] = "TbEntityProp(%d).StatusDmgAddPer x curve 3001 rank %d" % (sd[0], rk)
        row["post"].append(o)
    if auto:
        mech = MC.analyze_active(sid, ec, row["rank"]["v"], CURVES)       # new mechanics: timed buffs/debuffs, round-start / on-action ticks, summon config
        if mech["buffs"]: row["buffs"] = mech["buffs"]
        if mech["dots"]: row["dots"] = mech["dots"]
        if mech.get("shields"): row["shields"] = mech["shields"]
        if mech["controls"] and row["mode"]["v"] not in ("self", "summon") and not row["on_strike"]: row["on_strike"].append(dict(op="control", base=mech["controls"][0]["base"], first_only=sid not in KIT.STUN_EACH))
        if mech["noop"]: row["noop_reasons"] = sorted(set(mech["noop"]))
        if mech["summons"]: row["summon_cfg"] = mech["summons"]
        row["mech_unsupported"] = mech["unsupported"]
        KIT.active_kit(sid, ec, row, row["rank"]["v"], CURVES)
        if sid in KIT.ACTIVE_OK: row["mech_unsupported"] = []
        func_txt = DS.func(sid) or ""
        if row["shape"]["v"] and re.match(r"(?:Leaps|Moves) to any empty", func_txt): row["leap"] = P(True, "desc", "item_%d text: moves/leaps to the target grid; the area is laid out from there" % sid)
        m_dash = re.search(r"(?:Dashes|Charges)[^.]*?(\d+)\s*grids", func_txt)
        if m_dash: row["dash"] = P(int(m_dash.group(1)), "desc", "item_%d text: straight-line dash/charge distance" % sid)
        m_back = re.search(r"moves back\s+(\d+)\s*grids", func_txt)
        if m_back: row["step_back"] = P(int(m_back.group(1)), "desc", "item_%d text: steps back after striking" % sid)
        if re.search(r"(?:Leaps|Teleports) to an empty grid (?:adjacent to|next to)", func_txt): row["tp_adj"] = P(True, "desc", "item_%d text: lands on an empty grid adjacent to target" % sid)
        # "1 enemy within 1 grid of the caster" after the leap: the hit entity only marks the landing square, so the reach comes from the text
        if row.get("leap") and row["shape"]["v"]["areas"] == [[[0, 0]]] and re.search(r"1 enemy within 1 grid of the caster", DS.func(sid) or ""):
            row["shape"]["v"]["areas"] = [[[-1, 0], [0, -1], [0, 1], [1, 0]]]
            row["mode"] = P("single", "desc", "item_%d text: 1 enemy within 1 grid of where the caster lands" % sid)
    if h.get("summon"):
        row["summon"] = P(dict(h["summon"]), "hand", h["summon"]["why"])
        life = DS.num(DS.func(sid), r"up to (\d+) turns", conv=int)
        DESC_DIFF.append(("summon life", sid, h["summon"]["life"], life))
        if life: row["summon"]["v"]["life"] = life; row["summon"]["src"] = "desc+hand"; row["summon"]["ref"] = "life from item_%d_func_desc, stat multipliers from TbSummonMonsterAdditive row 3181 (mine.py typed)" % sid
    elif row.get("summon_cfg"):
        life = DS.num(DS.func(sid), r"up to (\d+) turns", conv=int) or DS.num(DS.func(sid), r"for (\d+) turns", conv=int) or 5
        hf = row["factor"]["v"] if row["factor"]["v"] > 0 else 0.45
        row["summon"] = P({"life": life, "mult": {"Attack": 0.7, "Defence": 0.8, "Speed": 0.7, "MaxHp": 0.18}, "hit_factor": hf}, "db-entity", "FightHitSummonComponent + item_%d_func_desc" % sid)
    if row.get("heal") or row.get("shields"):
        reach = ally_reach(sid, hits)
        if reach: row["ally"] = reach
        if reach and row.get("shields"):          # a shield for others has its own walk lists (turn's earlier casts, last cast), read by the engines like the heal lists
            pr = g.q("select AiPriorityId, LastAiPriorityId from TbSkillInfo where ClassId=?", sid)[0]
            if pr[0] > 0 and pr[1] > 0: row["move_prio"] = P([pr[0], pr[1]], "db", "TbSkillInfo(%d).AiPriorityId / LastAiPriorityId" % sid)
    if not (row.get("heal") or row.get("shields")):          # an attack's own walk lists and its distance setting
        pr = g.q("select AiPriorityId, LastAiPriorityId from TbSkillInfo where ClassId=?", sid)
        if pr and pr[0][0] > 0 and pr[0][1] > 0: row["own_prio"] = P([pr[0][0], pr[0][1]], "db", "TbSkillInfo(%d).AiPriorityId / LastAiPriorityId" % sid)
    cfg = ai_cfg(ec)
    if cfg and cfg[0]: row["no_keep"] = P(True, "db-entity", "SkillAiCfg.DontKeepDistance: the last cast does not step away")
    return row

# ---------------------------------------------------------------- charms
def stat_by_rank(pid):
    out = {}
    for rk in range(1, 35):          # was 1..6: rank_tabs.py needs ranks up to 10 (curve ranks exist up to 34; ranks above 6 had NO stat table, so the charm stat silently vanished)
        d = g.G.bs.COMP.passive_stats(pid, rk, SLOT)
        if d: out[str(rk)] = {k: float(v) for k, v in d.items()}
    return out

_SLOT_PROPS = {}
def stat_full(pid):
    """Charm stat by rank as the client computes it (BattleFormulaHandler.CalcSkillPassiveProps): level curve x rank curve x factor x rank factor. Two things stat_by_rank misses:
    props without a curve row, which take TbLevelPropDefaultValue (10000: the percent stats), and the flat points of later-class Charms (their level curve is not loaded by companions.py).
    ASSUMED: those flat points are read on the first group's curve (1 for 2..7, 31 for 32..37), as the fixed damage of every skill is. Their own curves belong to late-game sheets
    (Retributive Might would be 33,000 Physical Mastery next to this sheet's base of 1,690) and would swamp everything."""
    if not _SLOT_PROPS:
        with open(os.path.join(ROOT, "data", "level_props.csv"), encoding="utf-8") as f:
            next(f)
            for line in f:
                cid, lv, prop, raw, _ = line.rstrip("\n").split(",")
                if lv == str(SLOT): _SLOT_PROPS.setdefault(int(cid), {})[prop] = int(raw)
        for cid, names, d in g.q("select ClassId, PropTypes, DefaultValue from TbLevelPropDefaultValue"):
            for n in json.loads(names or "[]"): _SLOT_PROPS.setdefault(cid, {}).setdefault(n, d)
    C = g.G.bs.COMP; rp, grp, rf, fac = g.q("select PassiveRankPropId, PassiveGroupLevelPropId, PassiveRankFactorId, PassivePropFactors from TbSkillInfo where ClassId=?", pid)[0]
    props = lambda gr: _SLOT_PROPS.get((g.q("select LevelPropId from TbEntityPropGroupLevelInfo where GroupId=? and SubRank=?", gr, SUB_RANK) or [[0]])[0][0], {})
    old = stat_by_rank(pid); own, first = props(grp), props(1 if grp < 30 else 31); base = {p: own[p] if own.get(p) == 10000 or any(d.get(p) for d in old.values()) else first.get(p, 0) for p in own}; out = {}
    for rk in range(1, 35):
        for p, f in json.loads(fac or "{}").items():
            if p in base: out.setdefault(str(rk), {})[p] = float(g.G.bs.scaled(p, base[p] * C.curve_raw(rp, rk).get(p, 10000) / 10000 * f / 10000 * C.curve_raw(rf, rk).get(p, 10000) / 10000))
    return out

def raw_trigger(status_eid):
    """(trigger chance, referenced skill entity) of a FightStatusHitSkillComponent blob (layout checked on 10502/10512/10569)."""
    b = g.raw(status_eid, "FightStatusHitSkillComponent")
    if not b: return None
    chance = struct.unpack(">f", b[5:9])[0]       # dc 00 1b 90 02 <float>
    m = re.search(rb"\x9c\xcd(..)", b)
    return round(chance, 4), (int.from_bytes(m.group(1), "big") if m else None)

def charm_rows(names):
    rows = {}
    for nm, pid in names.items():
        r = g.q("select PassiveRankPropId, PassivePropFactors, PassiveStatusIdList from TbSkillInfo where ClassId=?", pid)
        if not r: continue
        rp, pf, sl = r[0]
        row = dict(id=pid, name=nm, kind="passive")
        row["rank"] = P(RANK_ENV or EXPORT["player"]["charm_rank"].get(str(pid), 1), "state", "character: charm rank")
        h = HAND["charms"].get(str(pid), {})
        row["order"] = P(h.get("order", 100), "hand", "evaluation order of procs (baseline: 10502, 10569, 10512)")
        if json.loads(pf or "{}"):
            row["stat"] = P(stat_by_rank(pid), "db", "TbSkillInfo.PassivePropFactors x level curve x rank curve (companions.passive_stats)")
        row["triggers"], row["modifiers"], row["stat_mods"] = [], [], []
        sts = json.loads(sl or "[]")
        for st in sts:
            rt = raw_trigger(st)
            if rt and rt[1]:
                chance, skill_ent = rt
                pr = prop_row(skill_ent)
                if pr is None:
                    # the referenced entity is the skill; its factor sits on that entity or on its hit chain
                    continue
                f = pr["f"].get("SkillAttack1")
                el_proc = entity_element(skill_ent)[0]
                if h.get("el"): assert el_proc == h["el"], (pid, el_proc)
                trig = dict(on="tech_hit", chance=P(chance, "db-entity", "FightStatusHitSkillComponent of status %d" % st),
                            do=[dict(op="extra_hit", factor=P(f, "db", "TbEntityProp(%d).SkillAttack1" % skill_ent), el=P(el_proc, "db-entity", "ElementType of proc skill entity %d" % skill_ent),
                                     scaled=True, rank_curve=pr["rank_curve"], phase="hit")])
                blob = g.raw(st, "FightStatusHitSkillComponent")
                m = re.search(rb"\xc2\x90\xc2\x90(\x90|\x91.)(\x90|\x91.)(.)\xff", blob)
                if m:
                    if m.group(1)[0] == 0x91: trig["filter_el"] = P(ELEM[m.group(1)[1]], "db-entity", "element filter list of status %d" % st)
                    if m.group(3)[0] > 1: trig["counter"] = P(m.group(3)[0], "db-entity", "trigger every n-th matching hit, status %d" % st)
                dd = g.damage_id(g.skill_hits(skill_ent)[0]); dblob = g.raw(dd, "FightDamageComponent")
                for sidd, ch in g.damage_statuses(dd):                              # delay status on the proc hit (Wind's Shadow)
                    ri = g.raw(sidd, "FightStatusRoundIntervalComponent")
                    if ri:
                        frac = struct.unpack(">f", ri[6:10])[0]
                        trig["do"].append(dict(op="delay", frac=P(round(frac, 4), "db-entity", "FightStatusRoundInterval of status %d" % sidd), base=P(ch, "db-entity", "StatusList BasePercent"), skip_resilient=True, phase="hit"))
                mk = re.search(rb"\xcd..\x00\x00\x00\x00\x92\x00\x00\xc2\x00\x01(.{4})", dblob)       # MoveCfg: knockback with a chance
                if mk:
                    trig["do"].append(dict(op="knockback", chance_factor=P(round(struct.unpack(">f", mk.group(1))[0], 4), "db-entity", "MoveCfg chance in damage entity %d" % dd), skip_resilient=True, phase="strike"))
                row["triggers"].append(trig)
        if pid == 10576:        # Raging Wildfire: graph shows HitScope (chance) + summon; the baseline reads it as a burn
            st = sts[0]
            b = g.raw(st, "FightStatusHitScopeComponent")
            chance = round(struct.unpack(">f", b[5:9])[0], 4)
            bn = h["burn"]
            hs_ = LY.decode(st, "FightStatusHitScopeComponent"); unit_st = LY.decode(11582, "FightStatusComponent")
            mv = LY.decode(11582, "FightStatusMoveNearComponent")
            bt_db = unit_st["DurationRound"]
            assert hs_["SkillEleTypes"] == [102] and mv["Skills"][0]["SkillId"] == 11590, (hs_["SkillEleTypes"], mv["Skills"][0]["SkillId"])
            bt = DS.num(DS.entry(9), r"Burn for (\d+) turns", conv=int)
            DESC_DIFF.append(("burn turns (text vs table)", pid, bt, bt_db))
            DESC_DIFF.append(("burn turns", pid, bn["turns"], bt)); DESC_DIFF.append(("burn chance", pid, bn.get("chance", chance), DS.num(DS.func(pid), r"(\d+)% chance") / 100))
            f11590 = prop_row(11590)["f"]["SkillAttack1"]
            DESC_DIFF.append(("burn factor (entity 11590 vs typed)", pid, bn["factor"], f11590))
            row["triggers"].append(dict(on="cast_end", filter_el=P("Fire", "db-entity", "FightStatusHitScope.SkillEleTypes [102] of status %d (102 = Fire); text agrees" % st), chance=P(chance, "db-entity", "FightStatusHitScopeComponent of status %d" % st),
                                        do=[dict(op="burn", factor=P(f11590, "db", "TbEntityProp(11590).SkillAttack1; 11590 is one of the skill's ViewPropEntities [25045,11580,11590], i.e. the number the game shows", ), turns=P(bt_db, "db-entity", "FightStatusComponent.DurationRound of the burn-zone unit status 11582 (unit 3320, summoned by hit 11581); text entry 9 agrees"), el=P(entity_element(g.refs(st)[0] if False else sorted(g.refs(st))[0])[0], "db-entity", "ElementType of the skill entity the status triggers"), rank_curve=2010, phase="cast")]))
        if pid == 10578:
            pr = prop_row(sts[0])
            blob = g.raw(sts[0], "FightStatusHitDmgAddPerComponent")
            mm = re.search(rb"\x9b\xc3(.)\x92(.)(.)\x90(.)(.)", blob)        # FightStatusStatusTypeCfg: Target, AnyStatusTypes[2], logic tags, CountType, MaxStatusCount
            kinds = {2: "Debuff", 3: "AbnormalDebuff"}
            row["modifiers"].append(dict(on="tech_hit", op="mult_per_status", per=P(pr["f"]["StatusDmgAddPer"], "db", "TbEntityProp(%d).StatusDmgAddPer" % sts[0]),
                                         rank_curve=pr["rank_curve"], flat=P(pr["f"]["FixedStatusDmgAdd"] * CURVES["1801"][MC.SLOT_LV]["FixedStatusDmgAdd"], "assumed", "TbEntityProp(%d).FixedStatusDmgAdd x level-1801 value at the slot level (x rank curve in the engine): flat DMG per status, like SkillFixedAttack1" % sts[0]), max=P(mm.group(5)[0], "db-entity", "FightStatusStatusTypeCfg.MaxStatusCount of status %d" % sts[0]),
                                         statuses=["burn", "control"], status_types=P([kinds[mm.group(2)[0]], kinds[mm.group(3)[0]]], "db-entity", "AnyStatusTypes: baseline reads burn and control as these two kinds")))
        if pid == 10602:
            ref = [e for e in g.walk(10602)[1] if "FightStatusPropComponent" in g.comps(e)][0]
            pr = prop_row(ref)
            row["stat_mods"].append(dict(op="per_distinct_element", prop="ElementMaster", per=P(pr["f"]["ElementMaster"], "db", "TbEntityProp(%d).ElementMaster" % ref),
                                         rank_curve=pr["rank_curve"], level_prop=P(SLOT, "state"), max=P(LY.decode(ref, "FightStatusComponent")["MaxStackedCount"], "db-entity", "FightStatusComponent.MaxStackedCount of status %d; text agrees (item_10602_func_desc)" % ref)))
            DESC_DIFF.append(("harmony cap (text vs table)", pid, DS.num(DS.func(pid), r"Stacks up to (\d+) times", conv=int), LY.decode(ref, "FightStatusComponent")["MaxStackedCount"]))
        rows[str(pid)] = row
    return rows

# ---------------------------------------------------------------- pet (what-if, no baseline in the fast sim)
def account_pet(spec):
    """SXS_PET = "<fantomon id>:<level>:<skill rank or 0>": the account's own Fantomon (use_fighter.py). Only the damage assists."""
    sys.path.append(os.path.join(ROOT, "scripts"))
    import companions as CO
    pid, level, rank = (int(x) for x in spec.split(":"))
    name, d = next(((n, d) for n, d in CO.PETS.items() if d["id"] == pid), (None, None))
    if not d or d.get("on") != "damage": return None
    ec = g.q("select EcEntityId from TbSkillInfo where ClassId=?", d["skill"])[0][0]
    pr = prop_row(ec)
    rank = rank or g.q("select Rank from TbItemInfo where ClassId=?", d["skill"])[0][0]
    why = "companions.PETS; facts AF013"
    return dict(name=name, skill=d["skill"], entity=ec, on=P("damage", "hand", why), el=P(d["el"], "hand", why), limit=P(list(d["limit"]), "hand", why),
                radius=P(d["radius"], "hand", "distance counted as rows + columns (assumed)"), large=P(d.get("large", 0), "hand", "as a factor of its own, for targets of more than one grid (assumed)"),
                rank=P(rank, "state"), rank_curve=pr["rank_curve"], factor=P(pr["f"].get("SkillAttack1", 0), "db", "TbEntityProp(%d).SkillAttack1" % ec), level=level, slot_level=level)

def pet_row():
    if os.environ.get("SXS_PET"): return account_pet(os.environ["SXS_PET"])
    p = HAND["pet"]
    ec = g.q("select EcEntityId from TbSkillInfo where ClassId=?", p["skill"])[0][0]
    pr = prop_row(ec)
    return dict(name=p["name"], skill=p["skill"], entity=ec, on=P(p["on"], "hand", p["why"]), el=P(p["el"], "hand"), limit=P(p["limit"], "hand"),
                radius=P(p["radius"], "hand"), rank=P(p["rank"], "hand", "what-if"), rank_curve=pr["rank_curve"],
                factor=P(pr["f"].get("SkillAttack1", 0), "db", "TbEntityProp(%d).SkillAttack1" % ec))

# ---------------------------------------------------------------- build
def build(baseline):
    DESC_DIFF.clear(); MODE_CHECK.clear()
    ids = EXPORT["search"]["ids"]
    names = {v: k for k, v in ids.items()}
    skills = {}
    dropped = []
    for sid in sorted(int(k) for k in HAND["actives"]):
        if not g.q("select 1 from TbSkillInfo where ClassId=?", sid):
            dropped.append(sid); print("WARNING: skill %d is in hand.json but no longer in the database: row dropped" % sid); continue
        skills[str(sid)] = active_row(sid, names.get(sid, g.q("select Name_en from TbItemInfo where ClassId=?", sid)[0][0]))
    charm_names = {k: v for k, v in ids.items() if 10500 <= v < 11000}
    charms = charm_rows(charm_names)
    if baseline:
        for pid, ov in HAND["baseline_overrides"].items():
            if pid.startswith("_"): continue
            t = charms[pid]["triggers"][0]["do"][0]
            t["factor"] = P(ov["factor"], "hand", "baseline typed: " + ov["note"]); t["scaled"] = ov["scaled"]
    classes = {}
    for pname, sk, fu in g.q("select Profession, Skills, FightUsedSkills from TbProfessionBaseInfo where Profession not in ('None')"):
        classes[pname] = dict(skills=P(json.loads(sk), "db", "TbProfessionBaseInfo.Skills"), fight_used=P(json.loads(fu or "[]"), "db", "TbProfessionBaseInfo.FightUsedSkills"))
    if baseline:                                      # the Python sim's typed numbers where the description differs (bit parity)
        for sk in skills.values():
            for o in sk["post"]:
                if "typed" in o: o.update(o["typed"]); o["src"] = "hand"
        for sk in skills.values():
            if sk["falloff"].get("typed") is not None: sk["falloff"]["v"] = sk["falloff"]["typed"]
    if baseline:
        sk = skills["10036"]; sk["factor"] = dict(sk["factor_typed"], ref="baseline typed .323/.7; table child skill says %s" % sk["factor"]["v"])
    out = dict(slot_level=SLOT, meta=dict(variant="baseline" if baseline else "db", dropped=dropped, note="rows generated from the game tables; see src on every parameter"),
               curves=CURVES, classes=classes, skills=skills, charms=charms, pet=pet_row())
    if not baseline:
        add_break(skills)
        out["monster_elem"] = monster_elem(); out["monster_resil"] = monster_resil()          # the Python baseline has no monster element passives (bit parity with the hand-written engine)
    return out

BREAK_SCALE = 0.375      # USER-MEASURED (one observation, Frosty Nova on a lv 40 Shielded Sylvanwolf Warrior/Shaman): 3 hits ~ 45-50% of the bar, the 7th hit broke it. Bar 120 assumed: drain 17.2-19.9 per hit = 50 x 0.34-0.40. The game formula has two inputs we cannot see (rate, skillFactor): this scale stands for both.
def add_break(skills):
    """row['break'] = TbEntityProp.PropFactors.BreakResilience of the skill entity (raw value 30-60, not /10000) for the control skills; not in the baseline variant"""
    for sid, row in skills.items():
        r = g.q("select PropFactors from TbEntityProp where EntityId=?", row["entity"])
        if r and r[0][0]:
            v = json.loads(r[0][0]).get("BreakResilience")
            if v: row["break"] = P(v * BREAK_SCALE, "user-measured", "TbEntityProp(%d).PropFactors.BreakResilience = %s (raw table value) x %s (rate x skillFactor, calibrated on ONE in-game observation: Frosty Nova needs 7 hits on a bar of 120, 3 hits ~ 45-50%%); per hit the bar loses (int) max(1, value x (1 + BreakResiliencePercent)); whether the scale is the same for every skill is not verified" % (row["entity"], v, BREAK_SCALE))
            if v: row["break"]["raw"] = v

def _monster_groups(col, only):
    """(key, monster id, the column's values): `only` = [(key, monster, group)], else every monster by its name, groups 0 and 1"""
    if only is not None:
        for key, mid, group in only: yield key, mid, g.q("select %s from TbMonsterGroupInfo where MonsterId=? and GroupNo=?" % col, mid, group)
        return
    for mid, nm in g.q("select Id, Memo_en from TbMonsterInfo"):
        yield nm, mid, g.q("select %s from TbMonsterGroupInfo where MonsterId=? and GroupNo in (0,1) order by GroupNo" % col, mid)

def monster_resil(only=None):
    """monster name -> what happens when its resilience bar breaks (TbMonsterGroupInfo.ResilienceInfo): refill after reset_round own turns; damage min(hp_pct x its max HP, atk_pct x the breaker's ATK)"""
    out = {}
    for nm, mid, found in _monster_groups("ResilienceInfo", only):
        if not nm: continue
        for (ri,) in found:
            try: v = json.loads(ri or "null")
            except Exception: v = None
            if not v or not v.get("SkillMaxHpPercent") and not v.get("ResetRound"): continue
            ref = "TbMonsterGroupInfo(%d).ResilienceInfo; BattleFormulaHandler.ResilienceBrokenDamage = min(MaxHp x SkillMaxHpPercent, breaker ATK x SkillAtkPercent)" % mid
            out.setdefault(nm, dict(reset_round=P(v["ResetRound"], "db-entity", ref), hp_pct=P(v["SkillMaxHpPercent"] / 10000, "db-entity", ref), atk_pct=P(v["SkillAtkPercent"] / 10000, "db-entity", ref),
                                     statuses=v.get("DisappearStatusIds"), self_skill=v.get("DisappearSkillId")))
    return out

# heal passives: WHEN they heal is stated in the item text (desc), HOW MUCH is the heal entity's SkillCureByHp / SkillFixedCure (db). Everything the text states that the model skips is listed under 'unmodelled'.
HEAL_PASSIVES = {
    10572: dict(on="turn_start", ent=11560, why="item_10572 text: heals the caster once at the start of the caster's turn"),
    10605: dict(on="turn_end_idle", ent=12190, why="item_10605 text: at the end of the caster's turn, if no Technique was cast this turn, enters Icebound which heals once before it expires", unmodelled="Icebound damage reduction"),
    10616: dict(on="turn_end_idle", ent=12500, why="item_10616 text: at the end of the caster's turn, if no Techniques were cast this turn, heals once"),
    10615: dict(on="light_casts", ent=12510, n=6, why="item_10615 text: each Light-DMG Technique cast gives 1 stack of Renewing Light; at 6 stacks heals once; the count starts again (StatusStackCountComponent RemoveOnMaxCount of status 24433)"),
    10694: dict(on="charge_spent", ent=13880, n=5, why="item_10694 text: whenever 5 or more Charge stacks are consumed at once, heals the caster once"),
    10518: dict(on="lethal", ent=10990, why="item_10518 text: first lethal DMG: survives with 1 HP, Indomitable 2 turns, heals once"),
    10581: dict(on="lethal", ent=11770, why="item_10581 text: first lethal DMG: survives with 1 HP, heals once, dispels all dispellable effects", purge=True),
    10632: dict(on="potion", ent=12620, start=3, every=3, cap=5, below=0.5, why="item_10632 text: 3 potions at battle start; below 50% HP uses a potion to heal; 1 potion per 3 turns, max 5"),
    10668: dict(on="potion_mod", every=2, mult=1.5, why="item_10668 text: potion brewing 1 per 2 turns; Healing from the caster's Potions +50%"),
}
def monster_push_and_stance(row):
    """what a monster Technique does besides damage: a knockback in its damage entity (MoveCfg), or a counterattack stance it puts on itself (status with FightStatusDamageSkill)"""
    ec = row["entity"]["v"] if isinstance(row["entity"], dict) else row["entity"]
    for h in g.skill_hits(ec):
        d = g.damage_id(h)
        if not d: continue
        dmg = MC.dec_loose(d, "FightDamageComponent")
        mv = dmg.get("MoveCfg") or {}
        if mv.get("Distance", -1) > 0 and mv.get("SkillMoveDirection") == 1:
            row["knock"] = P(mv["Distance"], "db-entity", "MoveCfg.Distance of damage entity %d (away from the caster)" % d)
            row["knock_p"] = P(mv.get("BasePercent", 1.0), "db-entity", "MoveCfg.BasePercent of damage entity %d" % d)
        for st in dmg.get("StatusList") or []:
            sid = st["StatusId"]
            if "FightStatusDamageSkillComponent" not in g.comps(sid): continue
            sk = MC.dec_loose(sid, "FightStatusDamageSkillComponent")["SkillId"]
            pr = prop_row(sk)
            row["stance"] = dict(status=sid, factor=P(pr["f"]["SkillAttack1"], "db", "TbEntityProp(%d).SkillAttack1" % sk), rank_curve=P(pr["rank_curve"], "db", "rank curve of entity %d" % sk),
                                 el=P(entity_element(sk)[0], "db-entity", "ElementType of counter skill entity %d; the status lasts until the caster's next turn (text of the skill)" % sk))
            row["mech_unsupported"] = []

def monster_skill_rows():
    """every active skill of the monsters in the 5 sim stages (+ the self-cast of a broken resilience bar), decoded like a player skill (active_row): factor (SkillAttack1 of the skill entity), element, hit-to-area mode, hit count, falloff, shape, cooldown.
    Rank curve 2011 (monster skills): SkillAttack1 is 1.0 at every rank, SkillFixedAttack1 grows with the rank."""
    ids = {s["id"] for st in EXPORT["stages"].values() for k in st["kinds"] for s in k["skills"]}
    for st in EXPORT["stages"].values():          # an export_stage stage names no skills: its monsters are played by the arena behaviour, which still needs their buffs, knockback and stances
        if "spots" in st:
            with open(os.path.join(HERE, "..", "data", "royale_pve", "g%d.json" % st["group"]), encoding="utf-8") as fh:
                pve = json.load(fh)["monsters"]
            for mid in [s[0] for s in st["spots"]] + [int(m) for m in st.get("summons", {})]:
                ids.update(s["id"] for s in pve[str(mid)]["skills"])
    for v in monster_resil().values():
        if v.get("self_skill"): ids.add(v["self_skill"])
    out = {}
    for sid in sorted(ids):
        nm = g.q("select Name_en from TbItemInfo where ClassId=?", sid)
        rank = g.q("select Rank from TbItemInfo where ClassId=?", sid)[0][0]          # FightRoleMonsterSkilItem: a monster skill's rank is its item's
        try:
            row = active_row(sid, nm[0][0] if nm else str(sid), rank=rank)
            monster_push_and_stance(row)
            for b in row.get("buffs", []):
                if b["target"] != "self": b["debuff"] = True          # what a monster puts on the player is a debuff there (Blight Armor counts it, dispels remove it)
        except Exception as e:
            out[str(sid)] = dict(id=sid, error=str(e)[:80]); continue
        row["rank"] = P(rank, "db", "TbItemInfo.Rank of the skill (FightRoleMonsterSkilItem / FightSkillItemFactory)")
        m = re.search(r"TbEntityProp\((\d+)\)", str(row.get("factor", {}).get("ref", "")))
        if m: row["fixed_factor"] = P(prop_row(int(m.group(1)))["f"].get("SkillFixedAttack1", 0), "db", "TbEntityProp(%s).SkillFixedAttack1: the client only computes the factors an entity lists (facts AF014)" % m.group(1))
        row["fixed_level"] = P(EXPORT["formula"]["monster_level"], "assumed", "SkillFixedAttack1 base read from curve 1801 at the monster level of the stage (the player's skills use slot level 38)")
        out[str(sid)] = row
    return out

ELN_ID = {100: "Wind", 101: "Water", 102: "Fire", 103: "Light", 104: "Dark"}
def monster_elem(only=None):
    """monster name -> {element: {v: damage-taken multiplier, src, ref}} from the monster's passives (TbMonsterGroupInfo.PassiveSkills ->
    FightStatusDamageElement, ElementInfos Value: >0 = less taken, 1.0 = immune, <0 = more taken). The text of the passive agrees (checked in monster_survey.py)."""
    out = {}
    for nm, mid, found in _monster_groups("PassiveSkills", only):
        for (pas,) in found:
            for psid in json.loads(pas or "[]"):
                try: w = g.walk(psid, 3)
                except Exception: w = None
                for e, cs in (w[1].items() if w else []):
                    if "FightStatusDamageElementComponent" not in cs: continue
                    try: v = LY.decode(e, "FightStatusDamageElement")
                    except Exception: continue
                    for x in v["ElementInfos"]:
                        el = ELN_ID.get(x["ElementType"])
                        if el is None: continue
                        out.setdefault(nm, {})[el] = P(round(1 - x["Value"], 6), "db-entity", "FightStatusDamageElement of status %d (passive %d, monster %d): Value %s = damage taken x (1 - Value); text: item_%d_func_desc" % (e, psid, mid, x["Value"], psid))
    return out

PASSIVE_RANK = 3        # what-if default for passives that are not in the character export (player state comes with the screenshot import)
def generic_passive_rows(ids, existing, flagged):
    """charm rows for EVERY class passive (not only the 14 hand-listed): PassivePropFactors -> stat row (database); FightStatusHitSkill ->
    extra-hit trigger decoded with layout.py (chance = Rate, element filter, every n-th hit = ConditionCount, proc factor = TbEntityProp of the
    referenced skill); defensive / heal statuses -> recorded no-ops; everything else is flagged (not dropped)."""
    out = {}
    for pid in ids:
        if str(pid) in existing: continue
        it = g.q("select ItemType, Name_en from TbItemInfo where ClassId=?", pid)
        if not it or it[0][0] != "PassiveSkill": continue
        nm = it[0][1]
        r = g.q("select PassiveRankPropId, PassivePropFactors, PassiveStatusIdList from TbSkillInfo where ClassId=?", pid)
        if not r: continue
        rp, pf, sl = r[0]
        row = dict(id=pid, name=nm, kind="passive", generated=True)
        rank = RANK_ENV or EXPORT["player"]["charm_rank"].get(str(pid), PASSIVE_RANK)
        row["rank"] = P(rank, "state", "character: charm rank (what-if default %d: not in the character export)" % PASSIVE_RANK)
        row["order"] = P(100, "hand", "evaluation order of procs (default)")
        row["triggers"], row["modifiers"], row["stat_mods"] = [], [], []
        why, noop = [], []
        try:
            if json.loads(pf or "{}"):
                st = stat_full(pid)
                if st: row["stat"] = P(st, "db", "TbSkillInfo.PassivePropFactors x level curve (default TbLevelPropDefaultValue) x rank curve x rank factor; flat points of later-class Charms on the first group's curve (assumed)")
            for stid in json.loads(sl or "[]"):
                cs = [c for c in g.comps(stid) if c not in MC.STRUCT]
                if pid in KIT.SOLO_NOOP: noop.append(KIT.SOLO_NOOP[pid]); continue
                kt = KIT.charm_kit(pid, stid, cs, rank, CURVES)
                if kt is None and pid in KIT.HEAL_OK: continue
                if kt: row.setdefault("kit", []).extend(kt[0]); noop += kt[1]; continue
                if cs == ["FightStatusHitSkillComponent"]:
                    hs = LY.decode(stid, "FightStatusHitSkillComponent")
                    if hs.get("StatusCfgs") and not hs.get("SkillCfgs"): why.append("hit trigger applies a status (stack mark): not modelled"); continue
                    els = hs.get("HitSkillElementTypes") or []
                    if len(els) > 1: why.append("hit trigger filters %d elements" % len(els)); continue
                    if not hs.get("Damage") or hs.get("IsSkillTargetPos") or hs.get("MaxInvokeCount", -1) not in (-1, 0) or hs.get("RoundResetCount", -1) not in (-1, 0):
                        why.append("hit trigger with a per-round / invoke limit or non-damage condition"); continue
                    for sc in hs.get("SkillCfgs") or []:
                        pr = prop_row(sc["SkillId"])
                        if not pr or "SkillAttack1" not in pr["f"]: why.append("hit trigger skill %d has no damage factor" % sc["SkillId"]); continue
                        el = entity_element(sc["SkillId"])[0]
                        trig = dict(on="tech_hit", chance=P(round(hs["Rate"] * sc["BasePercent"], 6), "db-entity", "FightStatusHitSkill.Rate x SkillCfgs.BasePercent of status %d (layout-decoded)" % stid),
                                    do=[dict(op="extra_hit", factor=P(pr["f"]["SkillAttack1"], "db", "TbEntityProp(%d).SkillAttack1" % sc["SkillId"]), el=P(el, "db-entity", "ElementType of proc skill entity %d" % sc["SkillId"]),
                                             scaled=True, rank_curve=pr["rank_curve"], phase="hit")])
                        if hs.get("Crit"): trig["crit"] = P(True, "db-entity", "FightStatusHitSkill.Crit of status %d: only on a critical hit" % stid)
                        if "SkillTargetReduceHpPer" in pr["f"]: trig["do"][0]["hp_bonus"] = hp_bonus(sc["SkillId"], pr)
                        if els: trig["filter_el"] = P(ELEM[els[0]], "db-entity", "FightStatusHitSkill.HitSkillElementTypes of status %d" % stid)
                        if hs.get("ConditionCount", 1) > 1: trig["counter"] = P(hs["ConditionCount"], "db-entity", "FightStatusHitSkill.ConditionCount of status %d" % stid)
                        row["triggers"].append(trig)
                else:
                    kind, pay = MC.classify_passive_status(stid, cs)
                    if kind == "noop": noop.append(pay)
                    else: why.append(pay)
        except Exception as e:
            why.append("%s: %s" % (type(e).__name__, str(e)[:80]))
        if pid == 10697: row.setdefault("kit", []).append(dict(op="anchor", n=P(5, "desc", "item_10697 text: 5 stacks of Anchor"), per=P(.1, "desc", "entry_24669 text: each stack grants a 10% chance of immunity to a knockback or pull; 1 stack is used when it happens")))
        if noop: row["noop_reasons"] = sorted(set(noop))
        if why: row["unsupported"] = why
        if pid in HEAL_PASSIVES:
            hh = HEAL_PASSIVES[pid]; hl = dict(on=P(hh["on"], "desc", hh["why"]))
            for k in ("n", "every", "cap", "start", "lock", "below", "mult"):
                if k in hh: hl[k] = P(hh[k], "desc", hh["why"])
            if "ent" in hh:
                hpr = prop_row(hh["ent"])
                hl["heal"] = dict(by_hp=P(hpr["f"].get("SkillCureByHp", 0), "db", "TbEntityProp(%d).SkillCureByHp x rank curve" % hh["ent"]),
                                  fixed=P(hpr["f"].get("SkillFixedCure", 0), "assumed", "TbEntityProp(%d).SkillFixedCure x rank curve x level-1801 SkillFixedCure at the slot level (level scaling ASSUMED)" % hh["ent"]),
                                  rank_curve=P(hpr["rank_curve"], "db", "TbEntityProp(%d).RankPropId" % hh["ent"]))
            if hh.get("unmodelled"): hl["unmodelled"] = hh["unmodelled"]
            if hh.get("purge"): hl["purge"] = True
            row["heals"] = [hl]
        has_effect = row.get("stat") or row["triggers"] or row.get("heals") or row.get("kit")
        if why and not has_effect: flagged.append(dict(id=pid, name=nm, category="new_mechanic", why=why[:4]))
        elif has_effect or noop: out[str(pid)] = row
        else: flagged.append(dict(id=pid, name=nm, category="no_effect_found", why=["no stat factors and no decodable status"]))
        if why and has_effect: flagged.append(dict(id=pid, name=nm, category="partial", why=why[:4]))
    return out

def all_class_rows():
    """rules_all.json: the hand rows + a generated row for EVERY active skill of EVERY class (TbProfessionBaseInfo.Skills + FightUsedSkills)
    that the vocabulary covers; the rest are listed as flagged (never dropped silently)."""
    import report_support as RS
    base = build(False); skills = dict(base["skills"]); flagged = []
    ids = []
    for pname, sk, fu in g.q("select Profession, Skills, FightUsedSkills from TbProfessionBaseInfo where Profession not in ('None')"):
        for sid in json.loads(sk or "[]") + json.loads(fu or "[]"):
            if sid not in ids: ids.append(sid)
    for pid, row in base["charms"].items():          # percent part of a Charm's stat: missing in the hand-written engine and so in the baseline
        if row.get("stat"): row["stat"] = P(stat_full(int(pid)), "db", "TbSkillInfo.PassivePropFactors x level curve (default TbLevelPropDefaultValue) x rank curve x rank factor")
    for sid, row in skills.items():          # the hand rows follow the hand-written engine in every other variant: what it leaves out is added here
        ec = row["entity"]
        try: sl = slice_areas(ec) if row["mode"]["v"] == "once" else []
        except Exception: sl = []
        if sl and row["shape"]["v"] and max(sl) < len(row["shape"]["v"]["areas"]): row["slices"] = P(sl, "db-entity", "damaging hits on different cells: every part strikes")
        try:
            if MC.dec_loose(ec, "FightSkillComponent").get("ResetCDAtStart"): row["zero_cd"] = P(True, "db-entity", "FightSkillComponent.ResetCDAtStart: ready on turn 1")
        except Exception: pass
    for m in (base["charms"].get("10578") or {}).get("modifiers", []):      # Curse Resonance counts every ailment or debuff; the hand-written engine (baseline, db) only knows Burn and control
        m["statuses"] = ["any"]
    for sid in ids:
        it = g.q("select ItemType, Name_en from TbItemInfo where ClassId=?", sid)
        it, nm = it[0] if it else ("?", "")
        if str(sid) in skills or it != "ActiveSkill": continue
        cat, why = RS.classify(sid, it)
        covered = set(RS.COVERED)
        lp = None
        if cat == "new_mechanic" and "scripted status logic" in why:
            lp = MC.logic_pattern(sid, RANK_ENV or 3, CURVES)                       # recognised scripted-status patterns only (mechanics.py); anything else stays flagged
            if lp: why = [w for w in why if w != "scripted status logic"]
        if cat == "new_mechanic" and set(why) <= covered: cat = "fits_db"          # every missing mechanic of the old report is an op now (checked by the decode below)
        if sid in KIT.ACTIVE_OK: cat = "fits_db"
        if cat not in ("fits_db", "fits_hand"): flagged.append(dict(id=sid, name=nm, category=cat, why=why)); continue
        try:
            row = active_row(sid, nm)
            if lp and row.get("mech_unsupported"):          # the recognised Logic status is accounted for by lp: drop only its own 'status N: Logic' entry
                row["mech_unsupported"] = [u for u in row["mech_unsupported"] if not re.match(r"status \d+: Logic$", u)]
            if row.get("mech_unsupported"):
                flagged.append(dict(id=sid, name=nm, category="new_mechanic", why=row["mech_unsupported"][:4], **({"summon_cfg": row["summon_cfg"]} if row.get("summon_cfg") else {}))); continue
            if any(c.get("cfg") == "FightHitSummonGridItemCfg" for c in row.get("summon_cfg") or []) and row["mode"]["v"] == "summon":          # Blast Spirit: a unit on a grid cell, not built
                flagged.append(dict(id=sid, name=nm, category="new_mechanic", why=["summon: unit placed as a grid item"])); continue
            if row["shape"]["v"] is None and row["mode"]["v"] not in ("self", "summon"):
                flagged.append(dict(id=sid, name=nm, category="shape_not_decoded", why=["hit entities are not plain FightHitFixed/RandomTarget (%s)" % row["shape"].get("ref", "")])); continue
            if row["mode"]["v"] is None:
                flagged.append(dict(id=sid, name=nm, category="mode_not_derived", why=[row["mode"].get("ref", "")[:120]])); continue
            if lp and lp[0] == "next_cast" and sid != 10199:          # Frostcast is a kit row of its own (flat part and Water element too)
                row["post"].append(dict(op="buff_next_cast", mult=lp[1]["mult"]["v"], src="db", ref=lp[1]["mult"]["ref"] + "; " + lp[2], fixed_unmodelled=lp[1]["fixed"]))
            elif lp and lp[0] == "reaction":
                if isinstance(lp[1], dict):
                    row["counter"] = P(lp[1], "db-entity", lp[2])
                else:
                    row["noop_reasons"] = sorted(set(row.get("noop_reasons", []) + [lp[1]]))
            frozen = [b for b in row.get("buffs") or [] if b["id"] == 24215]          # Frozen takes the turn away (entry 24215): a control roll, as Ice Spike has, not a status with no effect
            if frozen and row["mode"]["v"] not in ("self", "summon"):
                if not row["on_strike"]: row["on_strike"].append(dict(op="control", base=frozen[0]["chance"], first_only=sid not in KIT.STUN_EACH))
                row["buffs"] = [b for b in row["buffs"] if b["id"] != 24215]
            if row["mode"]["v"] in ("self", "summon") and not row["post"] and not any(row.get(k) for k in ("buffs", "counter", "shields", "heal", "kit")): row["noop"] = P(True, "derived", "buff/summon/defensive skill with no modelled effect on dealt damage: casts do nothing in this interpreter")
            skills[str(sid)] = row
        except Exception as e:
            flagged.append(dict(id=sid, name=nm, category="row_failed", why=[type(e).__name__ + ": " + str(e)[:80]]))
    base["charms"].update(generic_passive_rows(ids, base["charms"], flagged))
    if not os.environ.get("RULES_OUT"):          # hand-made rows of the project's own out/ (patched_rows.json); a run into another folder (sets search) stays table-only, as before
        PR = json.load(open(os.path.join(HERE, "patched_rows.json"), encoding="utf-8"))
        for k, v in PR["skills"].items(): skills.setdefault(k, v)
        for k, v in PR["charms"].items(): base["charms"].setdefault(k, v)
    import summons as SU, kit_lines as KL
    for pid, make in KL.CHARM.items():          # Charms that also have a hand-written row: the rules of their text go on top of it
        row = base["charms"].get(str(pid))
        if row and not row.get("kit") and not row.get("triggers") and not row.get("modifiers"): row["kit"] = make(KL.C(pid, row["rank"]["v"], CURVES))
        if row and any(o["op"] == "frost" for o in row.get("kit", [])): row.pop("heals", None)          # the Icebound rule carries its own heal
    base["charms"].update(generic_passive_rows([p for p in KL.CHARM if str(p) not in base["charms"]], base["charms"], flagged))          # Charms no class list carries (Thunderbolt Mark)
    for pid, make in KL.ALSO.items():
        row = base["charms"].get(str(pid))
        if row: row["kit"] = row.get("kit", []) + make(KL.C(pid, row["rank"]["v"], CURVES))
    base["units"] = SU.units(active_row, KL.C(0, 1, CURVES), CURVES)
    for sid, r in skills.items():
        if int(sid) in SU.CAST: r["units"] = SU.cast_row(int(sid), DS.func(int(sid)) or ""); r.pop("noop", None); r["mode"] = P("summon", "db-entity", "SkillType 4 (summon)")
    add_break(skills)
    for sid, r in skills.items():
        if "SingleHit" in ((g.q("select SkillSortTypes from TbSkillInfo where ClassId=?", int(sid)) or [[""]])[0][0] or ""): r["single"] = P(True, "db", "TbSkillInfo.SkillSortTypes has SingleHit")
    base["skills"] = skills
    base["meta"] = dict(base["meta"], variant="all_classes", flagged=flagged, note="generated rows for every covered class active skill; flagged = not generated (missing mechanic or failure)")
    return base

def mark_dispel(x, seen={}):
    """buff rows whose status the game marks as removable (FightStatusComponent.CanDispersed)"""
    if isinstance(x, dict):
        if "id" in x and "mods" in x and "rounds" in x:
            if x["id"] not in seen:
                try: seen[x["id"]] = bool((LY.decode(x["id"], "FightStatusComponent") or {}).get("CanDispersed"))
                except Exception: seen[x["id"]] = False
            if seen[x["id"]]: x["dispel"] = True
        for v in x.values(): mark_dispel(v)
    elif isinstance(x, list):
        for v in x: mark_dispel(v)
# The rank of the class that brings a skill or Charm (TbProfessionBaseInfo.Skills / FightUsedSkills); searches only offer rows up to the character's rank.
RANKS = ["Norank", "Blackiron", "Bronze", "Silver", "Gold", "Saint", "Legend", "Angel", "Godtouched1", "Godtouched2", "Godtouched3", "Demigod1", "Demigod2", "Demigod3"]   # enum Rank, 1-based
CHAR_RANK = 1 + max(i for i, n in enumerate(RANKS) if SUB_RANK.startswith(n))
CLASS_RANK = {}
for r, a, b in g.q("select Rank, Skills, FightUsedSkills from TbProfessionBaseInfo where Profession not in ('None')"):
    for i in json.loads(a or "[]") + json.loads(b or "[]"): CLASS_RANK[i] = min(int(r), CLASS_RANK.get(i, 99))
@functools.lru_cache(4)
def _level_rows(at):
    levels = {}
    with open(os.path.join(ROOT, "data", "level_props.csv"), encoding="utf-8") as f:
        next(f)
        for line in f:
            cid, lv, prop, raw, _ = line.rstrip("\n").split(",")
            if lv in at: levels[(cid, lv, prop)] = int(raw)
    return levels

def slot_level_buffs(rules):
    """A built fighter's Techniques (SXS_SLOTS="id:level,...", use_fighter.py): the flat part of a buff comes from the status's own group curve at the
    character's sub rank and that slot's level, fractions dropped after each step like a heal (Void Blessing exact on recordings, facts AF018).
    Without SXS_SLOTS the what-if rows keep curve 1801 at level 38."""
    slots = dict(x.split(":") for x in (os.environ.get("SXS_SLOTS") or "").split(",") if x)
    if not slots: return
    levels = _level_rows(frozenset(slots.values()))
    for sid, lv in slots.items():
        for buff in rules["skills"].get(sid, {}).get("buffs", []):
            for mod in buff["mods"]:
                m = re.match(r"TbEntityProp\((\d+)\)\.(\w*Fixed\w*) = .* rank (\d+) \(", mod["val"]["ref"])
                if not m or m[2] == "FixedMoveDist": continue
                eid, prop, rank = int(m[1]), m[2], m[3]
                rank_curve, group, factors = g.q("select RankPropId, GroupLevelPropId, PropFactors from TbEntityProp where EntityId=?", eid)[0]
                curve = str(GROUP_CURVE[str(group)])
                if (curve, lv, prop) not in levels: continue          # no row: the what-if value stays
                k = CURVES.get(str(rank_curve), {}).get(rank, {}).get(prop, 10000)
                flat = int(int(levels[(curve, lv, prop)] * k / 10000) * json.loads(factors)[prop] / 10000)
                sign = -1 if mod["val"]["v"] < 0 else 1
                mod["val"] = P(sign * flat, "db", "TbEntityProp(%d).%s x rank curve %s rank %s x level curve %s level %s" % (eid, prop, rank_curve, rank, curve, lv))

def add_level_groups(rules):
    """row['level_group'] + rules['group_curve']: the engines read the flat part of damage and heals on that curve. Not in the baseline variant (bit parity with the Python sim)."""
    if rules.get("meta", {}).get("variant") == "baseline": return
    rules["sub_rank"], rules["group_curve"], rules["char_rank"] = SUB_RANK, GROUP_CURVE, CHAR_RANK
    for sec in ("skills", "charms"):
        for i, row in rules.get(sec, {}).items():
            if int(i) in CLASS_RANK: row["class_rank"] = CLASS_RANK[int(i)]
    def of_entity(e):
        r = g.q("select GroupLevelPropId from TbEntityProp where EntityId=?", e); return r[0][0] if r else None
    for row in rules["skills"].values():
        row["level_group"] = of_entity(row["entity"])
        u = row.get("units")
        if u and str(u["v"]["unit"]) in rules.get("units", {}): rules["units"][str(u["v"]["unit"])]["level_group"] = row["level_group"]
    for cid, row in rules.get("charms", {}).items():
        row["level_group"] = g.q("select PassiveGroupLevelPropId from TbSkillInfo where ClassId=?", int(cid))[0][0]
    if rules.get("pet") and rules["pet"].get("entity"): rules["pet"]["level_group"] = of_entity(rules["pet"]["entity"])
# ---------------------------------------------------------------- stage rules (TbStageInfo.Status -> TbFightStageStatusInfo; notes/ue_stage_rules.md)
STAGE_MONSTER = ("AttackScale", "MaxHpScale", "BlockPercent", "BlockValuePercent", "CritAvoidPercent", "BlockAvoidPercent", "CritRatePercent", "CritPowerPercent", "StatusDmgAddPer", "StatusDmgReducePer", "FinalCureScale", "FinalShieldScale")   # what the engines apply to monsters (their heals: none modelled)
STAGE_ALLY = ("FinalCureScale", "FinalShieldScale", "StatusDmgAddPer", "StatusDmgReducePer", "AttackScale", "DefenceScale", "MaxHpScale", "SpeedScale")
def stage_sets():
    """class_depth is beside it in rules: how far down the class tree a class sits. set id -> {monster: props, ally: {class: {status, props}}, round: {status, props, max}, from_round, stages}. A set with anything the engines cannot apply says so in `unsupported` and is not built."""
    mf = str(g.q("select MonsterFaction from TbGameSettings")[0][0])
    used = {}
    for st, ty, n in g.q("select Status, Type, count(*) from TbStageInfo where Status != 0 group by 1, 2"): used.setdefault(st, {})[ty] = n
    def props(ids, allowed, who, bad):
        out = {}
        for i in ids:
            r = g.q("select PropFactors from TbEntityProp where EntityId=?", i)
            for k, v in (json.loads(r[0][0]) if r and r[0][0] else {}).items():
                if k in allowed: out[k] = out.get(k, 0.0) + v / 10000
                else: bad.append("%s %d %s" % (who, i, k))
        return out
    res = {}
    pre = dict(g.q("select Profession, PrePro from TbProfessionBaseInfo where Profession != 'None'"))
    def chain(p):
        while p in pre: yield p; p = pre[p]
    cols = "ClassId, Status, CharacterStatus, FactionStatus, ProfessionStatus, GlobalRoundStatus, GlobalRoundStatusDelay, TargetIdStatus, FactionGlobalRoundStatus"
    for row in g.q("select %s from TbFightStageStatusInfo" % cols):
        sid, every, chars, facs, profs, rnd, delay, targets, facrnd = [row[0]] + [json.loads(x or "null") if isinstance(x, str) else x for x in row[1:]]
        if sid not in used: continue
        bad = []
        if every: bad.append("Status (everyone) %s" % every)
        if targets: bad.append("TargetIdStatus")
        if facrnd: bad.append("FactionGlobalRoundStatus")
        mon = list((chars or {}).get("Monster", [])) + list((facs or {}).get(mf, []))
        ally = {}
        for prof, ids in (profs or {}).items():
            ids = ids + (chars or {}).get("Player", [])
            ally[prof] = dict(status=ids[0], props=props(ids, STAGE_ALLY, "class " + prof, bad))
        for p in pre:          # an advanced class gets what the class it grew from gets
            hit = next((q for q in chain(p) if q in (profs or {})), None)
            if hit: ally[p] = ally[hit]
        others = {t: v for t, v in (chars or {}).items() if t not in ("Monster", "Player") and v}          # companions, summons, pets: the engines have no stage rule for them
        if not profs and (chars or {}).get("Player"): ally["*"] = dict(status=chars["Player"][0], props=props(chars["Player"], STAGE_ALLY, "player", bad))
        e = dict(monster=props(mon, STAGE_MONSTER, "monster", bad), ally=ally, stages=used[sid], source="db, TbFightStageStatusInfo(%d) + TbEntityProp.PropFactors / 10000" % sid)
        if rnd:
            caps = [(MC.dec_loose(i, "FightStatusComponent") or {}).get("MaxStackedCount") or 1 for i in rnd]
            e["round"] = dict(status=rnd[0], props=props(rnd, ("StatusDmgAddPer",), "round", bad), max=min(caps)); e["from_round"] = delay
        # your summoned units get the "Summon" status. Pets only strike (no heal or shield of theirs to cut) and companions are not fought by the engines.
        if others.get("Summon"): e["units"] = props(others["Summon"], STAGE_ALLY, "summon", bad)
        others = {t: v for t, v in others.items() if t == "Npc"}
        if others:
            e["no_companions"] = True
            if not mon and not ally and not rnd and not e.get("units"): bad.append("only companions")
        if bad: e["unsupported"] = bad
        res[str(sid)] = e
    return res

def arena_rules():
    """the Arena's stage rules (TbStageInfo type Arena): the engines' arena mode reads every number from here"""
    sid = g.q("select Status from TbStageInfo where Type='Arena'")[0][0]
    base, rnd, delay = g.q("select Status, GlobalRoundStatus, GlobalRoundStatusDelay from TbFightStageStatusInfo where ClassId=?", sid)[0]
    def add(ids):
        out, cap = {}, {}
        for i in ids:
            r = g.q("select PropFactors from TbEntityProp where EntityId=?", i)
            n = (MC.dec_loose(i, "FightStatusComponent") or {}).get("MaxStackedCount") or 1
            for k, v in (json.loads(r[0][0]) if r and r[0][0] else {}).items(): out[k] = out.get(k, 0.0) + v / 10000; cap[k] = n
        return out, cap
    b, _ = add(json.loads(base)); r, cap = add(json.loads(rnd))
    return dict(char=b["FinalCharacterDamageScale"], summon=b["FinalSummonDamageScale"], chance=b["AbnormalDebuffRateScale"], from_round=delay,
                ramp=r["FinalCharacterDamageScale"], ramp_summon=r["FinalSummonDamageScale"], ramp_max=cap["FinalCharacterDamageScale"],
                cure=r["FinalCureScale"], shield=r["FinalShieldScale"], fade_max=cap["FinalCureScale"],
                source="db, TbFightStageStatusInfo(%d) + TbEntityProp.PropFactors / 10000; stack caps from FightStatusComponent" % sid)

def status_effects():
    """carry-in effects (dishes, statue blessings, witch curses): TbStatusEffectInfo. id -> where it works and the fight statuses it adds for the whole battle, one stack each.
    Stats are the status's PropFactors / 10000, applied flat as the client's preview does (notes/ue_buff_rules.md)."""
    scope = {r[0]: json.loads(r[1] or "[]") for r in g.q("select Id, StageTypes from TbStatusEffectScopeInfo")}
    dishes = {r[0] for r in g.q("select json_extract(EffectInfos,'$.Buff.StatusEffectId') from TbCookingInfo") if r[0] is not None}
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "strings_en_zh.csv"), encoding="utf-8-sig") as fh:
        names = {r["key_or_source"]: r["english"] for r in csv.DictReader(fh) if r["key_or_source"].startswith("entry_")}
    out = {}
    for cid, fight, mode, scopes, uses, once, entry, etype in g.q("select ClassId, FightStatusIds, ActivateModeType, Scopes, MaxActivateTimes, IsReduceOncePerPlay, EntryId, EffectType from TbStatusEffectInfo"):
        statuses, partial = [], False
        for sid in json.loads(fight or "[]"):
            pr = MC.prop_row(sid)
            statuses.append(dict(status=sid, props={k: v for k, v in pr["f"].items() if v}))
            partial = partial or any(c != "FightStatusPropComponent" for c in MC.status_core(sid)[0] if c != "FightStatusComponent")
        if not statuses: continue
        name = names.get("entry_%d_name" % entry, "")
        e = dict(statuses=statuses, uses=uses, once_per_play=bool(once), name=name, kind="dish" if cid in dishes else "blessing" if etype == "Buff" else "curse",
                 released=bool(name) and name.isascii())          # no English name: taken as not released yet
        types = sorted({t for s in json.loads(scopes or "[]") for t in scope.get(s, [])})
        if mode == "ActivateOnly": e["only"] = types
        elif mode == "DeactivateOnly": e["not"] = types
        if partial: e["partial"] = True          # the status does something besides stats; only the stats are applied
        out[str(cid)] = e
    return out

def statue_weights():
    """how often a statue gives each entry of its list (strongest first): TbMapPeriodicityRandomAwardInteractionInfo, group 1, award group 2"""
    rows = g.q("select StageResultComps, Weight from TbMapPeriodicityRandomAwardInteractionInfo where PeriodicityGroupId=1 and AwardGroupId=2")
    w = {json.loads(c)["ResultAwardStatusEffect"]: v for c, v in rows if "ResultAwardStatusEffect" in json.loads(c)}
    return [w[i] for i in sorted(w)]

def formula_extras():
    """two numbers of the damage and turn formulas: the damage bonus for a level gap past the table, and each rank's Speed multiplier (only the ranks where it is not 1)"""
    beyond = g.q("select json_extract(Battle,'$.MaxLevelOffsetDamageScale') from TbGameSettings")[0][0] / 10000
    return beyond, [[d / 10000, s] for d, s in g.q("select DamageScale, SpeedScale from TbFightRankOffsetDamageInfo") if s != 1]

def team_pos():
    """where the members of a four-player team start, from the start grid (TbGamePlayModeInfo.TeamPosOffset, Daily Dungeon)"""
    row = g.q("select TeamPosOffset from TbGamePlayModeInfo where GamePlayMode = 'DailyDungeon'")[0][0]
    return [[p["X"], p["Y"]] for p in json.loads(row)]


def pvp_rules():
    """numbers only player-against-player fights use (PVPSkillPropsScaleOnBattleProcessor): each entity's own scale, the balance value by level and rank,
    the average Technique rank by server day, the rank curve (TbLevelNumber 456, FightConst) and the smallest number of hits a fighter must be able to take"""
    return dict(
        scale={str(e): s / 10000 for e, s in g.q("select EntityId, PvpPropScale from TbEntityProp where PvpPropScale > 0 and PvpPropScale != 10000")},
        balance={"%d,%d" % (l, r): v / 10000 for l, r, v in g.q("select Level, Rank, BalanceValue from TbBalanceValuInfo")},
        avg_rank=[[d, r] for d, r in g.q("select ServerDays, AvgSkillRank from TbAvgSkillRankInfo order by ServerDays")],
        rank_curve=json.loads(g.q("select Nums from TbLevelNumber where Id = 456")[0][0]),
        min_survival=g.q("select json_extract(Battle,'$.MinSurvivalRatio') from TbGameSettings")[0][0] / 10000)

def power_gap():
    """Power gap rows (facts AF012): [lower bound of (Power - recommended) / recommended, a, b, first level, last level]; factor s = a x + b, capped."""
    rows = [[float(lo), float(a), float(b), f, t] for lo, a, b, f, t in g.q("select RangeLimit, ParameterA, ParameterB, min(Level), max(Level) from TbFightCombatRatingSuppressionInfo group by 1, 2, 3 order by 1, 4")]
    return dict(rows=rows, cap=float(g.q("select json_extract(Battle, '$.CombatRatingSuppressionUpperLimit') from TbGameSettings")[0][0]))

def dump(rules, path):
    if rules.get("meta", {}).get("variant") != "baseline": rules["power_gap"] = power_gap()
    if rules.get("meta", {}).get("variant") != "baseline": rules["pvp"], rules["team_pos"] = pvp_rules(), team_pos()
    rules["level_offset_beyond"], rules["speed_scale"] = formula_extras()
    rules["arena"] = arena_rules()
    if rules.get("meta", {}).get("variant") != "baseline": rules["effects"], rules["statue_weights"] = status_effects(), statue_weights()
    add_level_groups(rules)
    slot_level_buffs(rules)
    if rules.get("meta", {}).get("variant") != "baseline": rules["stage_sets"] = stage_sets()
    if "stage_sets" in rules:
        pre = dict(g.q("select Profession, PrePro from TbProfessionBaseInfo where Profession != 'None'"))
        def depth(p): return 1 + depth(pre[p]) if p in pre else 0
        rules["class_depth"] = {p: depth(p) for p in pre}
    mark_dispel(rules); json.dump(rules, open(path, "w"), separators=(",", ":"))
def main():
    res = {}
    BREAK_ON = os.environ.get("BREAK_MODEL", "on") == "on"       # resilience bar model, calibrated on one in-game observation (BREAK_SCALE); BREAK_MODEL=off writes monster_resil = {} (bars never break)
    for baseline in (False, True):
        rules = build(baseline)
        name = "rules_baseline.json" if baseline else "rules_db.json"
        resil = rules.get("monster_resil")
        if resil is not None and not BREAK_ON: rules["monster_resil"] = {}
        dump(rules, os.path.join(OUT, name))
        res[name] = rules
    allr = all_class_rows()
    resil = allr.get("monster_resil")
    if resil is not None:
        brk = dict(allr, monster_resil=resil, meta=dict(allr["meta"], variant="all_classes+break_model"))
        dump(brk, os.path.join(OUT, "rules_break.json"))
        surv = dict(brk, cure_softcap=dict(threshold=P(5.0, "db", "TbGameSettings.Battle.CureAddSoftCapThreshold 50000 / 10000"), overflow=P(2.5, "db", "TbGameSettings.Battle.CureAddOverflowScale 25000 / 10000")), monster_skills=monster_skill_rows(), monster_atk_down=P(prop_row(24278)["f"]["AttackScale"], "db", "TbEntityProp(24278).AttackScale (status of the broken bar; curve-3001 rank unknown, value x1.0)"), meta=dict(allr["meta"], variant="all_classes+break_model+survival"))
        dump(surv, os.path.join(OUT, "rules_surv.json"))
        if not BREAK_ON: allr["monster_resil"] = {}
    dump(allr, os.path.join(OUT, "rules_all.json"))
    print("rules_all.json: %d skill rows, %d flagged" % (len(allr["skills"]), len(allr["meta"]["flagged"])))
    rules = res["rules_db.json"]
    # ---- typed vs db table
    lines = ["# Typed numbers of the Python sim vs the database", "", "| item | field | typed (Python) | database / decoded entity | match |", "|---|---|---|---|---|"]
    ok = bad = 0
    for sid, a in EXPORT["skills"].items():
        r = rules["skills"].get(sid)
        if not r: continue
        n = r["name"]
        typed_f = a["factor"] if not a["kw"].get("waves") else None
        chk = [("factor", typed_f, r["factor"]["v"] if r["factor"]["src"] == "db" else None),
               ("cooldown", a["cd"], r["cd"]["v"]),
               ("hit count", a["nhits"], None if a["kw"].get("waves") else r["hits_db"]["v"])]
        fz = a["kw"].get("freeze")
        if fz is not None: chk.append(("freeze chance", fz, r["on_strike"][0]["base"]["v"] if r["on_strike"] else None))
        for fld, t, d in chk:
            if t is None or d is None: continue
            m = abs(t - d) < 1e-9
            ok += m; bad += (not m)
            if not m or fld == "factor": lines.append("| %s (%s) | %s | %s | %s | %s |" % (n, sid, fld, t, d, "yes" if m else "**NO**"))
    for pid, p in EXPORT["procs"].items():
        r = rules["charms"][pid]
        d = r["triggers"][0]["do"][0]["factor"]["v"] if r["triggers"] and r["triggers"][0]["do"][0]["op"] == "extra_hit" else None
        if d is not None:
            m = abs(p["factor"] - d) < 1e-9; ok += m; bad += (not m)
            lines.append("| %s (%s) | proc factor | %s | %s | %s |" % (r["name"], pid, p["factor"], d, "yes" if m else "**NO**"))
    d = rules["charms"]["10512"]["triggers"][0]["do"][0]["factor"]["v"]
    lines.append("| Unstable Aura (10512) | proc factor (mine.py `.40`, unscaled) | 0.40 | %s (rank-scaled on curve 2010) | **NO** |" % d); bad += 1
    sp = rules["charms"]["10578"]["modifiers"][0]["per"]["v"]
    cv = CURVES["3000"]["3"]["StatusDmgAddPer"] / 10000
    lines.append("| Curse Resonance (10578) | status damage per status | %s | %s x %s (rank 3 curve) = %s | %s |" % (EXPORT["formula"]["status_per"], sp, cv, sp * cv, "yes" if abs(sp * cv - EXPORT["formula"]["status_per"]) < 1e-12 else "**NO**"))
    hm = rules["charms"]["10602"]["stat_mods"][0]["per"]["v"]
    lines.append("| Elemental Harmony (10602) | ElementMaster factor per element | 0.32 | %s | %s |" % (hm, "yes" if abs(hm - .32) < 1e-12 else "**NO**"))
    chain = rules["charms"]["10576"]["triggers"][0]["chance"]["v"]
    lines.append("| Raging Wildfire (10576) | proc chance | 0.20 | %s | %s |" % (chain, "yes" if abs(chain - .2) < 1e-9 else "**NO**"))
    for pid in ("10502", "10569", "10512"):
        c = rules["charms"][pid]["triggers"][0]["chance"]["v"]
        want = {"10502": .3, "10569": .3, "10512": .25}[pid]
        lines.append("| %s (%s) | proc chance | %s | %s (status raw blob) | %s |" % (rules["charms"][pid]["name"], pid, want, c, "yes" if abs(c - want) < 1e-6 else "**NO**"))
    lines += ["", "Typed numbers that match the database: %d; that differ: %d (+ Unstable Aura above)." % (ok, bad),
              "", "Read from the decoded entities in the second/third pass (no longer hand): element, hit-to-area mode, falloff, Wind's Delight factor, Lightning Chain jumps, Cyclone pull area, Energy Burst +50%, proc counters/delay/knockback chance, Raging Wildfire duration/chance/filter/factor, caps (3 statuses, 4 elements). Still hand: Lightning Chain reach (text only), evaluation order of procs, Wind's Delight falloff (text only), hit areas of single-cell chain links, pet what-if."]
    open(os.path.join(OUT, "typed_vs_db.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    for n, r in res.items(): print(n, os.path.getsize(os.path.join(OUT, n)), "bytes")
    import subprocess                                  # JS-computed (1-falloff)^n table: keeps Rust / WASM bit-identical to Math.pow (see pow_table.mjs)
    print(subprocess.run(["node", os.path.join(HERE, "pow_table.mjs"), OUT], capture_output=True, text=True).stdout.strip())

if __name__ == "__main__":
    main()
