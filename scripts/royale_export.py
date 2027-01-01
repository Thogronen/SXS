"""Write data/royale.json for the Rust arena simulator (sim_port/rust/src/royale.rs): every arena group, its
monsters' level-100 stats and body sizes, and each skill's cast range, areas, hits, statuses, summons and moves,
decoded from data/sxs.db and data/entities/fight_entities.jsonl. Run: python scripts\\royale_export.py"""
import csv, json, os, re, sqlite3, struct, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import sxs_decode as D

GAME_ENTITY = 930        # grid entity of the arena stages (TbStageInfo 21000)
LEVEL = 100              # read from a captured event: every unit is level 100 ...
SUBRANK = "Gold1"        # ... at this stat sub-rank, monster group 0
GROUP_NO = 0

D.SC = D.Schema()
_read = D.read_type


def _read_type(r, t, depth=0):
    """sxs_decode plus dotted enum names (plain numbers) and byte arrays."""
    if t.strip() == "byte[]":
        c = r.take(1)[0]
        if c == 0xc0:
            return None
        n = {0xc4: 1, 0xc5: 2, 0xc6: 4}[c]
        return bytes(r.take(int.from_bytes(r.take(n), "big")))
    if "." in t and "<" not in t and not t.endswith(".DataKey") and t.split(".")[-1] not in D.SC.fields:
        return r.num()
    return _read(r, t, depth)


D.read_type = _read_type
ENT = {}
with open(os.path.join(ROOT, "data", "entities", "fight_entities.jsonl"), encoding="utf-8") as f:
    for line in f:
        d = json.loads(line)
        ENT[d["id"]] = d["comps"]
db = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
UNMODELLED = {}


def one(sql, *a):
    return db.execute(sql, a).fetchone()


def dec(eid, comp):
    v = ENT.get(eid, {}).get(comp)
    if not isinstance(v, dict) or "_raw" not in v:
        return None
    cls = comp + "Info" if comp + "Info" in D.SC.fields else comp
    b = bytes.fromhex(v["_raw"])
    for off in (0, 2):
        r = D.Rd(b, off)
        try:
            out = D.read_obj(r, cls)
            if r.p == len(b):
                return out
        except Exception:
            pass
    return None


def props(eid):
    r = one("select PropFactors from TbEntityProp where EntityId=?", eid)
    return json.loads(r[0] or "{}") if r else {}


def cell(p):
    p = p or {}
    return [p.get("X") or 0, p.get("Y") or 0]


def cells(scope):
    return [cell(s.get("Pos") if isinstance(s, dict) and "Pos" in s else s) for s in scope or []]


def rd(b, i):
    """Just enough MessagePack for grid cells."""
    r = D.Rd(b, i)
    return r.num(), r.p


def body(eid):
    """[[x, y], walk type] entries of GridTransformComponent."""
    b = bytes.fromhex(ENT[eid]["GridTransformComponent"]["_raw"])
    out = []
    for m in re.finditer(rb"\x94\x92", b):
        x, i = rd(b, m.end())
        y, i = rd(b, i)
        out.append([x, y])
    return out or [[0, 0]]


def ground():
    """Walkable cells of the arena grid (cell type 0). Entries are [[x, y], type, n]."""
    b = bytes.fromhex(ENT[GAME_ENTITY]["FightGridGroundComponent"]["_raw"])
    i = b.index(b"\xdc")
    n = int.from_bytes(b[i + 1:i + 3], "big")
    out, r = [], D.Rd(b, i + 3)
    for _ in range(n):
        assert r.take(2)[0] == 0x93, "unexpected ground entry"
        x, y = r.num(), r.num()
        t, _ = r.num(), r.num()
        if t == 0:
            out.append([x, y])
    return out


PRIO = {i: json.loads(t) for i, t in db.execute("select Id, AiPriorityTypes from TbAiPriorityInfo")}


def enum_names(name):
    """Member names of a C# enum in decompiled/, by value."""
    for top, _, files in os.walk(os.path.join(ROOT, "decompiled")):
        if name + ".cs" in files:
            out, n = {}, 0
            text = open(os.path.join(top, name + ".cs"), encoding="utf-8-sig").read()
            for k, v in re.findall(r"^\s*(\w+)(?:\s*=\s*(\d+))?,?\s*$", text[text.index("{", text.index("enum")):], re.M):
                n = int(v) if v else n
                out[n] = k
                n += 1
            return out
    return {}


PRIO_ENUM = enum_names("AiPriorityType")


def note(owner, what):
    UNMODELLED.setdefault(owner, set()).add(what)


def status(sid, owner, depth):
    """A status applied by a hit. Returns None for the plain death marker and pure visuals."""
    if sid in (24000, None) or sid not in ENT:
        return None
    base = dec(sid, "FightStatusComponent") or {}
    out = {"id": sid, "rounds": base.get("DurationRound") or -1, "stacks": 1}
    if base.get("IsOpenStack"):
        out["stacks"] = base.get("MaxStackedCount") or 1
    f = props(sid)
    kind = text("entry_%d_name" % sid)
    if kind.startswith("Immobilize"):
        out["immobile"] = True
    if kind.startswith("Charm Seal"):
        out["seal"] = True
    if "ShieldByTargetHp" in f:
        out["shield"] = f["ShieldByTargetHp"] / 10000
    if "FightStatusPropComponent" in ENT[sid]:
        mods = {k: v / 10000 for k, v in f.items() if k != "CD"}
        if mods:
            out["mods"] = mods
    for comp in ENT[sid]:
        if not comp.startswith(("Fight", "Status")) or comp in (
                "FightStatusComponent", "FightStatusPropComponent", "FightStatusDieComponent",
                "StatusAutoRemoveComponent", "FightStatusDamageRemoveComponent"):
            continue
        v = dec(sid, comp)
        short = comp.replace("Fight", "").replace("Component", "")
        if comp == "FightStatusShieldPersistentComponent":
            continue
        if comp == "FightStatusRoundIntervalComponent" and v:
            out["delay"] = v.get("RoundIntervalPercent") or 0
        elif comp == "FightStatusActionStartComponent" and v and kind.startswith("Thundercloud"):
            out["on_move"] = [skill(c["SkillId"], None, owner, depth + 1) for c in v.get("Skills") or []]
        elif comp == "FightStatusSkillConditionComponent" and isinstance(ENT[sid][comp], list):
            out["unlock"] = [cast_skill(x[0], owner) for x in ENT[sid][comp][2]]
        elif comp == "StatusEndComponent":
            if v and v.get("StatusTriggerSkillCfgs"):
                out["end"] = [skill(c["SkillId"], None, owner, depth + 1) for c in v["StatusTriggerSkillCfgs"]]
        elif v is None:
            note(owner, "status effect %s (%s)" % (short, sid))
        elif comp == "FightStatusDamageFalloffComponent":
            out["falloff"] = [(v.get("FalloffPercent") or 0) / 10000, v.get("MaxFalloffCount") or -1]
        elif comp == "FightStatusRoundStartComponent":
            out["start"] = {"times": v.get("MaxCount") or -1, "skills": [
                skill(c["SkillId"], None, owner, depth + 1) for c in v.get("StatusTriggerSkillCfgs") or []]}
        elif comp == "StatusStackCountComponent":
            out["on_stack"] = {"n": v.get("StackCount") or 1, "skills": [
                skill(c["SkillId"], None, owner, depth + 1) for c in v.get("Skills") or []]}
            out["stacks"] = max(out["stacks"], v.get("StackCount") or 1)
        elif comp == "FightStatusDamageSkillComponent":
            if v.get("SkillId"):
                out["counter"] = skill(v["SkillId"], None, owner, depth + 1)
                if v.get("k2"):                 # the table's Block flag
                    out["on_block"] = True
        else:
            note(owner, "status effect %s (%s)" % (short, sid))
    if "start" in out and not base.get("ActionBehOfSameStatus"):
        out["each"] = True      # table + recordings: every hit adds its own copy, each with its own ticks
    if len(out) == 3 and out["rounds"] < 0:
        return None
    return out


def hit(hid, src, ent_factor, owner, depth, leech=0):
    if hid not in ENT:
        note(owner, "hit %s is missing from the entity data" % hid)
        return None
    own = props(hid).get("SkillAttack1")
    factor = own / 10000 if own is not None else ent_factor
    for comp in ("FightHitFixedComponent", "FightHitRandomTargetComponent", "FightHitSummonComponent",
                 "FightHitChainedComponent"):
        if comp not in ENT[hid]:
            continue
        v = dec(hid, comp)
        if v is None:
            note(owner, "%s %s could not be decoded" % (comp, hid))
            return None
        out = {"kind": "area", "src": bool(src), "cells": cells(v.get("Scope")), "f": factor}
        if comp == "FightHitRandomTargetComponent":
            out["kind"] = "random"
            subs = [hit(h["ClassId"], False, factor, owner, depth) for h in v.get("HitList") or []]
            out["subs"] = [s for s in subs if s]
            # the game's own placement rules for the picks (read for summons; see royale.rs)
            out["no_repeat"] = bool(v.get("NotSameEmptyScope") or v.get("NotSameGrid"))
            out["need_target"] = not v.get("AllowEmptyScope", True)
            return out
        if comp == "FightHitChainedComponent":
            out["chain"] = chain_length(hid)
        if comp == "FightHitSummonComponent":
            cfg = v.get("SummonCfg")
            info = cfg[1] if isinstance(cfg, (list, tuple)) else cfg or {}
            info = info if isinstance(info, dict) else {}
            mid = info.get("k0")
            # TABLE + MEASURED: a cell's SummonOffset shifts what lands there (Deep Water Bomb: one square back, so it is left
            # under the crab; 599 of 642 recorded explosions)
            spots = [[a + b for a, b in zip(cell((s.get("Base") or {}).get("Pos")), cell(s.get("SummonOffset")))]
                     for s in v.get("SummonScope") or []]
            stats = [s for s in info.get("k1") or [] if s != 24001]
            kind = cfg[0] if isinstance(cfg, (list, tuple)) else ""
            pool = (info.get("SummonPoolSetting") or {}).get("SummonPools") or []
            if kind == "FightHitSummonMonsterCfg" and pool:     # one of several minions at random
                ids = [p["SummonPoolCfg"]["SummonId"] for p in pool]
                for i in ids:
                    monster(i)
                life = [dec(x, "FightStatusComponent") for x in pool[0].get("SummonStatus") or [] if x != 24001]
                out.update(kind="summon", mid=ids[0], pool=ids, spots=spots, end=[],
                           rounds=next((x.get("DurationRound") for x in life if x), 3))
                return out
            if kind == "FightHitSummonMonsterCfg" and monster_exists(mid):
                out.update(kind="summon", mid=mid, spots=spots, rounds=1, end=[])
                for st_id in stats:
                    st = status(st_id, owner, depth)
                    if st:
                        out["rounds"] = st["rounds"]
                        out["end"] += st.get("end", [])
                monster(mid)
                return out
            for st_id in stats:      # a ground item: a trap that strikes whoever enters its cell, or a bomb
                trig = dec(st_id, "FightStatusMoveNearComponent")
                key = "Skills"
                if not trig:
                    trig, key = dec(st_id, "FightStatusItemTriggerComponent"), "StatusTriggerSkillCfgs"
                if not trig:
                    continue
                base = dec(st_id, "FightStatusComponent") or {}
                end = dec(st_id, "StatusEndComponent") or {}
                # a summon hit with its own damage also strikes whoever stands on the cells when it lands
                # fires when walked onto, and how often; all of them also fire on landing and at the turn start
                out.update(enter=bool(trig.get("TryAtEnterRange", True)), once=trig.get("MaxCount") == 1)
                # MEASURED (Giant Raccoon's Seed Trap, 79 recorded hits): a one-shot mine goes off as soon as an enemy is
                # within its trigger squares, not only on it; lasting patches are left to their own square (not measured)
                near = cells(trig.get("Range")) if key == "Skills" and trig.get("MaxCount") == 1 else []
                # TABLE: some items do not fire as they land (Hunter's Trap: none of 68 laid under an enemy did)
                if key == "Skills" and not trig.get("TryAtStart", True):
                    out["waits"] = True
                if near and near != [[0, 0]]:
                    out["near"] = near
                out.update(kind="trap", direct=bool(v.get("DamageId") or v.get("k0")), spots=spots,
                           # chance that each cell is left with the ground item
                           rates=[s.get("Rate") or 0.0 for s in v.get("SummonScope") or []], rounds=base.get("DurationRound") or 3,
                           skills=[skill(c["SkillId"], None, owner, depth + 1) for c in trig.get(key) or []],
                           end=[skill(c["SkillId"], None, owner, depth + 1) for c in end.get("StatusTriggerSkillCfgs") or []])
                # an item with its own trigger (not "walked near") that also goes off by itself is a time bomb: nothing sets
                # it off early (MEASURED: 105 of 109 recorded Deep Water Bombs went off on the bomb's own turn)
                out["timed"] = key == "StatusTriggerSkillCfgs" and bool(out["end"])
                # MEASURED: Netherlion's Fireball (ground item 56622) left nothing in 13 recorded casts, about 32 cells
                # expected from the table rate of 50%; the reason is not in the tables
                if st_id == 56622:
                    out["rates"] = [0.0 for _ in out["rates"]]
                return out
            note(owner, "summon by hit %s" % hid)
            return None
        if "FightHitExtHemophagiaComponent" in ENT[hid]:
            out["leech"] = props(hid).get("OnceHitHemophagiaPer", leech) / 10000
        dmg = v.get("DamageId") or v.get("k0")          # the typed schema leaves it unnamed
        dv = dec(dmg, "FightDamageComponent") if dmg else None
        if dv:
            out["statuses"] = []
            for s in dv.get("StatusList") or []:
                st = status(s.get("StatusId"), owner, depth)
                if st:
                    st["pct"] = s.get("BasePercent") or 1.0
                    st["to_self"] = s.get("TargetType") == 1
                    out["statuses"].append(st)
            child = (dv.get("ChildSkillCfg") or {}).get("SkillId")
            if child and depth < 3:
                out["child"] = [skill(child, None, owner, depth + 1)]
        return out
    note(owner, "hit %s of an unhandled kind" % hid)
    return None


# TbGameSettings.Battle.Ai: which priority list a monster's attack uses when it names none, and how far a unit keeping
# away backs off. ASSUMED: a monster whose MonsterArrayType is Near... is the "near" kind (the two lists match the
# recorded arena decisions about equally well).
AI = json.loads(one("select Battle from TbGameSettings")[0])["Ai"]


def monster_list(array_type):
    lid = AI["MonsterNearAiPriorityId" if str(array_type).startswith("Near") else "MonsterAiPriorityId"]
    return [PRIO_ENUM.get(t, str(t)) for t in PRIO[lid]]


def monster_exists(mid):
    return one("select 1 from TbMonsterGroupInfo where MonsterId=? and GroupNo=?", mid, GROUP_NO) is not None


def skill_name(class_id):
    r = one("select name from items where id=?", class_id)
    return r[0] if r and r[0] else str(class_id)


def allies(out, x, hid, class_id):
    """A hit meant for the caster's own side. TABLE: amounts; who it is for is read from the skill's text."""
    d = text("item_%d_func_desc" % class_id) if class_id else ""
    who = re.search(r"\b(all allies|1 ally)\b", d)
    if not who:
        return
    x["ally"] = 2 if who.group(1) == "1 ally" else 1
    x["others"] = "excluding the caster" in d
    x["f"] = 0
    if d.startswith("Heals") or " heals " in d.lower():
        x["heal"] = (props(hid).get("SkillCureByHp") or props(out["ec"]).get("SkillCureByHp", 0)) / 10000
    view = one("select ViewPropEntities from TbSkillInfo where ClassId=?", class_id)
    for e in json.loads((view and view[0]) or "[]"):
        if "ShieldByConvertedCurHp" in props(e):
            x["convert"] = props(e)["ShieldByConvertedCurHp"] / 10000


def skill(eid, class_id, owner, depth=0):
    """One skill entity, with its hits."""
    s = dec(eid, "FightSkillComponent")
    f = props(eid)
    out = {"ec": eid, "id": class_id or 0, "name": skill_name(class_id) if class_id else str(eid),
           "cd": int(f.get("CD", 0) / 10000), "hits": [], "el": 0}
    # weapon stances, by the skill names (the Swordlion): form 1 = the starting one
    out["form"] = 1 if out["name"].endswith("(Twin Blades)") or "(Twin Blades " in out["name"] else 2 if "(Greatsword" in out["name"] else 0
    out["switch"] = out["name"] == "Stance Switch"
    if s is None:
        note(owner, "skill %s could not be decoded" % out["name"])
        return out
    factor = f.get("SkillAttack1", 0) / 10000
    out["limit"] = s.get("LimitedTimes") or -1
    # some techniques turn into another one by chance (RandomSkillEntityId with RandomSkillWeightList)
    r = one("select RandomSkillEntityId, RandomSkillWeightList from TbSkillInfo where ClassId=?", class_id) if class_id else None
    if r and depth == 0:
        for e, w in zip(json.loads(r[0] or "[]"), json.loads(r[1] or "[]")):
            v = skill(e, class_id, owner, 1)
            own = one("select ClassId from TbSkillInfo where EcEntityId=?", e)
            if own:
                v["name"] = skill_name(own[0])
            out.setdefault("alts", []).append({"skill": v, "weight": w})
    out["el"] = s.get("ElementType") or 0
    out["heal"] = f.get("SkillCureByHp", 0) / 10000
    out.update(follow_ups(eid, owner))
    out["range"] = cells(s.get("Range"))
    out["self"] = s.get("SkillType") == 2 or s.get("TargetType") == 5
    out["pos"] = s.get("SkillTargetType") == 2
    moves = s.get("SourceMoveList") or []
    # TowardsTargetPos off with a distance: the caster steps that far AWAY from the target after the hits (Deep Water Bomb,
    # Retreat Shot and the like); otherwise it leaps or charges to the target
    away = bool(moves) and all(not m.get("TowardsTargetPos") and m.get("Distance", -1) > 0 for m in moves)
    out["move"] = bool(moves) and not away
    out["back"] = max(m["Distance"] for m in moves) if away else 0
    types = (s.get("Ai") or {}).get("AiPriorityTypes") or []
    listed = one("select AiPriorityId from TbSkillInfo where EcEntityId=? and AiPriorityId>0", eid)
    if listed and str(listed[0]) != "-1":
        types = PRIO.get(listed[0], types)
    if types:
        out["prio"] = [PRIO_ENUM.get(t, str(t)) for t in types]
    if depth > 3:
        return out
    for h in s.get("HitList") or []:
        x = hit(h["ClassId"], h.get("ActOnSouce"), factor, owner, depth, f.get("OnceHitHemophagiaPer", 0))
        if x:
            x["t"] = h.get("Delay") or 0.0      # seconds into the cast
            out["hits"].append(x)
            if x["kind"] == "area":
                allies(out, x, h["ClassId"], class_id)
    if any(x.get("ally") for x in out["hits"]) and all(x.get("ally") or x["f"] <= 0 for x in out["hits"]):
        out["self"], out["heal"] = True, 0      # cast where the caster stands; the heal is the hit's
    # aimed at the caster's own square and harming nobody (a heal or a buff): cast with no enemy needed
    if out["hits"] and out["range"] == [[0, 0]] and all(x["kind"] == "area" and x["f"] <= 0 for x in out["hits"]):
        out["self"] = True
    for comp in ENT.get(eid, {}):
        if comp.startswith("Fight") and comp not in ("FightSkillComponent", "FightSkillBehAttachOperateComponent",
                                                     "FightSkillBehAutoRemoveComponent"):
            note(owner, "skill extra %s (%s)" % (comp.replace("Fight", "").replace("Component", ""), out["name"]))
    return out


CURVE = {}
with open(os.path.join(ROOT, "data", "level_props.csv"), encoding="utf-8") as fh:
    for row in csv.DictReader(fh):
        if row["level"] == str(LEVEL):
            CURVE.setdefault(int(row["class_id"]), {})[row["prop"]] = int(row["value_raw"])
MONSTERS = {}
STATS = ("MaxHp", "Attack", "Defence", "Speed", "MoveDist", "CritRatePercent", "CritAvoidPercent",
         "CritPowerPercent", "BlockPercent", "BlockAvoidPercent", "DmgAddPercent", "DmgReducePercent",
         "BaseElementAdd", "BaseElementReduce", "FinalCureScale", "FinalShieldScale") + tuple(
             e + k for e in ("Wind", "Water", "Fire", "Light", "Dark") for k in ("DamageAdd", "DamageReduce"))


# ---- monster passives, chains and follow-ups
def raw(eid, comp):
    v = ENT.get(eid, {}).get(comp)
    return bytes.fromhex(v["_raw"]) if isinstance(v, dict) and "_raw" in v else b""


def ec_of(skill_id):
    r = one("select EcEntityId from TbSkillInfo where ClassId=?", skill_id)
    return r[0] if r and r[0] else skill_id


def cast_skill(skill_id, owner):
    return skill(ec_of(skill_id), skill_id if one("select 1 from items where id=?", skill_id) else None, owner, 1)


def passive_status(sid, owner):
    """A status given by a passive or a follow-up: stat changes per stack, stacks, and what they are limited to.
    ASSUMED: monster statuses are not rank-scaled (the monster curve is 100%)."""
    base = dec(sid, "FightStatusComponent") or {}
    out = {"id": sid, "rounds": base.get("DurationRound") or -1, "init": base.get("InitStackCount") or 1,
           "stacks": (base.get("MaxStackedCount") or 1) if base.get("IsOpenStack") else 1,
           "mods": {k: v / 10000 for k, v in props(sid).items() if k != "CD"}}
    dmg = dec(sid, "FightStatusHitDmgAddPerComponent")
    if dmg and dmg.get("k12"):
        # the table lists skill entities; the engine compares technique ids
        out["only"] = [r[0] for e in dmg["k12"] for r in db.execute("select ClassId from TbSkillInfo where EcEntityId=?", (e,))] or dmg["k12"]
        out["consume"] = 1 if dmg.get("k14", -1) > 0 else 0
    elif "FightStatusDamageSkillComponent" in ENT.get(sid, {}):
        out["shed"] = 1                                       # loses a stack when hit by a technique
    st = dec(sid, "StatusStackCountComponent")
    if st:
        out["on_stack"] = {"n": st.get("StackCount") or 1, "skills": [cast_skill(c["SkillId"], owner) for c in st.get("Skills") or []]}
        out["stacks"] = max(out["stacks"], st.get("StackCount") or 1)
    return out


def cells_of(lst):
    return [cell(c) for c in lst or []]


def passive_records(pid, mon, owner, sids=None):
    """The triggers of one passive, as records the engine understands."""
    row = one("select EcEntityId, PassiveStatusIdList from TbSkillInfo where ClassId=?", pid)
    out, desc = [], text("item_%d_func_desc" % pid)
    for sid in sids or json.loads(row[1] or "[]") or [row[0]]:
        for comp in ENT.get(sid, {}):
            if comp in ("FightStatusComponent", "ActionComponent", "GridTransformComponent", "FightStatusPropComponent"):
                continue
            v = dec(sid, comp)
            if comp == "FightStatusDamageElementComponent":
                res = {str(e[0]): round(struct.unpack(">f", f)[0], 4)
                       for e, f in re.findall(rb"\x93\xc0(.)(.{4})", raw(sid, comp), re.S)}
                out.append({"on": "element", "res": res})
            elif comp == "FightStatusHpAccDecreaseComponent":
                r = {"on": "lost", "pct": v["UnitHpPercentage"], "max": v.get("MaxCount") or 0}
                for c in v.get("Skills") or []:
                    sm = re.match(r"Summons (\d+) ", desc)
                    if sm and c["SkillId"] in (16310, 58170):     # Spider Queen, Chaos Herald
                        mid, life = {16310: (3197, 16313), 58170: (3908, 58133)}[c["SkillId"]]
                        monster(mid)
                        r.update(summon=mid, n=int(sm.group(1)), life=(dec(life, "FightStatusComponent") or {}).get("DurationRound") or 3)
                    else:
                        r["skill"] = cast_skill(c["SkillId"], owner)
                        r["die"] = desc.startswith("Self-destructs")
                out.append(r)
            elif comp == "FightStatusHpLessThanComponent":
                r = {"on": "below", "pct": v["HpLessThanPercentage"]}
                if v.get("StatusList"):
                    r["status"] = [passive_status(i, owner) for i in v["StatusList"]]
                if v.get("SkillId"):
                    r["skill"] = cast_skill(v["SkillId"], owner)
                if v.get("ActivatePassiveSkills"):
                    r["swap"] = [v["DeactivatePassiveSkills"][0], v["ActivatePassiveSkills"][0]]
                out.append(r)
            elif comp == "FightStatusDamageSkillComponent":
                r = {"on": "taken", "chance": v.get("k1") or 1.0, "cells": cells_of((v.get("Range") or {}).get("Range"))}
                if v.get("StatusId"):
                    r["status"] = [passive_status(v["StatusId"], owner)]
                if v.get("SkillId"):
                    r["skill"] = cast_skill(v["SkillId"], owner)
                out.append(r)
            elif comp == "FightStatusHitSkillComponent":
                r = {"on": "dealt", "chance": v.get("k2") or 1.0}
                if v.get("SkillId"):
                    r["skill"] = cast_skill(v["SkillId"], owner)
                if v.get("StatusCfgs"):
                    r["status"] = [passive_status(c["StatusId"], owner) for c in v["StatusCfgs"]]
                    stated = re.search(r"(\d+)% base chance", desc)
                    if stated:
                        r["chance"] = int(stated.group(1)) / 100
                out.append(r)
            elif comp in ("FightStatusRoundStartComponent", "FightStatusRoundEndComponent", "StatusRoundEndComponent"):
                r = {"on": "turn_start" if "Start" in comp else "turn_end", "once": v.get("MaxCount") == 1}
                for c in v.get("StatusTriggerSkillCfgs") or v.get("TriggerSkillCfgs") or []:
                    r["skill"] = cast_skill(c["SkillId"], owner)
                if v.get("TriggerStatusCfgs"):
                    r["status"] = [passive_status(c["StatusId"], owner) for c in v["TriggerStatusCfgs"]]
                out.append(r)
            elif comp in ("FightStatusStartComponent", "StatusStartComponent"):
                out.append({"on": "start", "status": [passive_status(c["StatusId"], owner) for c in v.get("StatusList") or []]})
            elif comp == "FightStatusMoveNearComponent":
                ids = [v["SkillId"]] if v.get("SkillId") else [c["SkillId"] for c in v.get("Skills") or []]
                out.append({"on": "near", "cells": cells_of(v.get("Range")), "skill": cast_skill(ids[0], owner)})
            elif comp == "FightStatusSkillEndComponent":
                lst = ENT[sid][comp]
                out.append({"on": "every", "n": lst[2], "status": [passive_status(lst[3], owner)]})
            elif comp == "FightStatusActionExistComponent":
                out.append({"on": "shielded", "status": [passive_status(ENT[sid][comp][1], owner)]})
            elif comp == "FightStatusSkillConditionComponent":
                for i in re.findall(rb"\x93\xcd(..)\xc3", raw(sid, comp), re.S):
                    u = cast_skill(int.from_bytes(i, "big"), owner)
                    out.append({"on": "below", "pct": 0.5, "unlock": u})
            else:
                note(owner, "passive %s (%s)" % (skill_name(pid), comp.replace("Fight", "").replace("Component", "")))
        for r in out:
            r.setdefault("sid", sid)
    for r in out:
        r["pid"] = pid
    return out


def chain_length(hid):
    n = 0
    while True:
        v = dec(hid, "FightHitChainedComponent") or {}
        nxt = v.get("NextHitList") or []
        if not nxt:
            return n
        hid, n = nxt[0]["ClassId"], n + 1


def follow_ups(eid, owner):
    """What a technique does besides hitting: self-buffs it grants, and whether it uses up the caster."""
    out = {}
    gained = []
    for i in re.findall(rb"\xcd(..)\x3f\x80\x00\x00", raw(eid, "FightSkillBehAttachOperateComponent"), re.S):
        hit_ = dec(dec(int.from_bytes(i, "big"), "FightSkillComponent")["HitList"][0]["ClassId"], "FightHitFixedComponent")
        for st in dec(hit_.get("DamageId") or hit_.get("k0"), "FightDamageComponent").get("StatusList") or []:
            gained.append(passive_status(st["StatusId"], owner))
    if gained:
        out["gain"] = gained
    if "FightSkillBehAutoRemoveComponent" in ENT.get(eid, {}):
        out["die"] = True
    return out


def monster(mid):
    if mid in MONSTERS:
        return
    active, passives_, cfg = one("select ActiveSkills, PassiveSkills, PropCfg from TbMonsterGroupInfo "
                               "where MonsterId=? and GroupNo=?", mid, GROUP_NO)
    cfg = json.loads(cfg)
    curve = CURVE[one("select LevelPropID from TbRolePropGroupInfo where ID=? and SubRank=?",
                      cfg["PropGroupId"], SUBRANK)[0]]
    st = {k: v * cfg["PropFactors"].get(k, 0) / 10000 for k, v in curve.items()}
    info = one("select TempEntityId, Memo_en, MonsterArrayType from TbMonsterInfo where Id=?", mid)
    name = info[1] or str(mid)
    m = MONSTERS[mid] = {"name": name, "stats": {k: st.get(k, 0) for k in STATS}, "body": body(info[0]), "skills": [],
                         "prio": monster_list(info[2])}
    for sid in json.loads(active or "[]"):
        e = one("select EcEntityId from TbSkillInfo where ClassId=?", sid)
        if e:
            m["skills"].append(skill(e[0], sid, name))
    m["passives"] = []
    for sid in json.loads(passives_ or "[]"):
        m["passives"] += passive_records(sid if isinstance(sid, int) else sid.get("ClassId"), mid, name)
    for r in list(m["passives"]):
        if r.get("swap"):            # the replacement waits for the fall below half
            off, on = r["swap"]       # these are status ids: one replaces the other
            if not any(q["sid"] == on for q in m["passives"]):
                m["passives"] += passive_records(r["pid"], mid, name, [on])
            for q in m["passives"]:
                if q["sid"] in (off, on):
                    q["phase"] = 1 if q["sid"] == off else 2
    if any(r.get("unlock") for r in m["passives"]) and any(s["el"] == 103 for s in m["skills"]) and any(s["el"] == 102 for s in m["skills"]):
        for sk in m["skills"]:       # ASSUMED (skill texts): the Loong uses Fire skills, then Light once awakened
            sk["form"] = {102: 1, 103: 2}.get(sk["el"], 0)


# ---- round buffs (TbBattleRoyaleFightBuffInfo): every number from the tables
BUFF_RANK = 6            # rank level of the round buffs: the one whose 2010 curve gives the measured Blazing Momentum hit
FLAT_PROP, FLAT_LEVEL = 1822, 100    # the curve flat damage, attack and shields are scaled by
EQUIP_FACTOR = 1.5       # ASSUMED: rank factor of the equipment buffs (as used for Electric Arc)
# trigger chances written on the status or passive itself (not on an equipment entry)
PASSIVE_SKILLS = {0: [], 3: [11230], 7: [11020], 12: [11150], 13: [], 21: [11290], 28: [11810], 31: [11370], 35: [12430]}
EQUIP_SKILLS = {1100: [60001], 1102: [60021], 1107: [60071], 1112: [60121], 1118: [60182], 1126: [60411], 1134: [60491]}


def curve(prop, level):
    with open(os.path.join(ROOT, "data", "level_props.csv"), encoding="utf-8") as fh:
        return {r["prop"]: int(r["value_raw"]) / 10000 for r in csv.DictReader(fh)
                if r["class_id"] == str(prop) and r["level"] == str(level)}


def status_value(eid):
    """A status's numbers after its rank curve: percent parts as fractions, flat parts as points."""
    r = one("select RankPropId, PropFactors from TbEntityProp where EntityId=?", eid)
    rank, flat = curve(r[0], BUFF_RANK), curve(FLAT_PROP, FLAT_LEVEL)
    out = {}
    for k, v in json.loads(r[1]).items():
        mult = rank.get(k, 1.0)
        if k in ("FixedStatusDmgAdd", "FixedAttack", "SkillFixedShield"):
            mult *= flat[k] * 10000       # flat curves are points, not fractions
        out[k] = v / 10000 * mult
    return out


KEYS = {}


def text(key):
    if not KEYS:
        with open(os.path.join(ROOT, "data", "text", "resolved_keys.json"), encoding="utf-8") as fh:
            KEYS.update(json.load(fh)["keys"])
    v = KEYS.get(key)
    if isinstance(v, dict):
        v = next((x for x in v.values() if x and x.isascii()), "")
    return re.sub(r"<[^>]*>", "", v or "").strip()


def buffs():
    ids = set()
    for (b,) in db.execute("select BuffIds from TbBattleRoyaleFightBuffGroupInfo"):
        ids.update(json.loads(b))
    passive_flat = curve(FLAT_PROP, FLAT_LEVEL)["SkillFixedAttack1"] * 10000
    rank = curve(2010, BUFF_RANK)
    out = {}
    for i in sorted(ids):
        sid, kind, cfg = one("select FightStatusId, Type, Config from TbBattleRoyaleFightBuffInfo where ClassId=?", i)
        b, rates, bid = {}, [], sid
        if kind == "Equip":
            sid, props_ = one("select SkillId, Props from TbEquipAttributesPassiveSkillInfo where Id=?", sid)
            at = json.loads(cfg).get("PropIndices") or []
            for n, p in enumerate(json.loads(props_ or "[]")):
                rates.append(p["Values"][at[n] if n < len(at) else -1])
        if i in (1102, 1112):   # the chance also takes the tier's factor (PropsFactors); MEASURED for these two only:
            # 131 of 1104 and 174 of 806 critical hits. Soul Devour's 60% was seen without it.
            pf, = one("select PropsFactors from TbEquipAttributesPassiveSkillInfo where Id=?", bid)
            rates = [round(x * json.loads(pf)[0]["Values"][at[0]] / 10000) for x in rates]
        name = skill_name(sid)
        desc = text("item_%d_func_desc" % sid)
        if name == "Gear Affixes":
            name = "Gear Affixes: " + desc.rstrip(".")
        b.update(name=name, desc=desc, params=rates)
        chance = {7: ("FightStatusHitSkillComponent", "k2"), 21: ("FightStatusHitSkillComponent", "k2"),
                  31: ("FightStatusMoveNearComponent", "Rate")}.get(i)
        if chance:           # passives carry their trigger chance on the status itself
            rates.append(round(dec(one("select EcEntityId from TbSkillInfo where ClassId=?", sid)[0], chance[0])[chance[1]] * 10000))
        hits = []
        for s in PASSIVE_SKILLS.get(i, []) + EQUIP_SKILLS.get(i, []):
            e = one("select EcEntityId from TbSkillInfo where ClassId=?", s)
            eid = e[0] if e else s
            f, sk = props(eid), skill(eid, None, "round buffs")
            for h in sk["hits"]:
                passive = i in PASSIVE_SKILLS
                hits.append({"cells": h["cells"], "el": sk["el"], "f": f["SkillAttack1"] / 10000 * (rank["SkillAttack1"] if passive else EQUIP_FACTOR),
                             "flat": f.get("SkillFixedAttack1", 0) / 10000 * rank["SkillFixedAttack1"] * passive_flat if passive else 0})
        b["hits"] = hits
        if i == 0:
            b["vals"] = status_value(24268)
        elif i == 6:
            b["vals"] = dict(status_value(24213), dodge=props(24209)["DodgePercent"] / 10000)
        elif i == 11:
            b["vals"] = status_value(24212)
        elif i == 13:
            b["vals"] = dict(status_value(24471), overflow=props(25024)["DamageByDamage"] / 10000)
        elif i in (15, 34):
            pf = json.loads(one("select PassivePropFactors from TbSkillInfo where ClassId=?", sid)[0])
            c = curve(2001, BUFF_RANK)
            b["vals"] = {k: v / 10000 * c[k] for k, v in pf.items() if k in c}
        elif i == 29:
            b["vals"] = {"share": 0.5}                 # "converts 50% of the caster's current HP into a shield"
        elif i in (1001, 1002, 1005):
            eq = {1001: 60230, 1002: 60240, 1005: 60270}[i]
            b["vals"] = status_value(eq)
        elif i == 1103:
            b["vals"] = {"ShieldByTargetHp": props(60031)["ShieldByTargetHp"] / 10000 * EQUIP_FACTOR}
        elif i == 1131:
            b["vals"] = {"heal": props(60461)["SkillCureByHp"] / 10000 * EQUIP_FACTOR}
        out[str(i)] = b
    return out


def main():
    table = json.loads(one("select InfoDict from TbBattleRoyaleStageMonsters")[0])
    groups = {k: [[m["Id"]] + cell(m.get("Pos")) for m in v] for k, v in table.items()}
    for mid in sorted({m[0] for g in groups.values() for m in g}):
        monster(mid)
    spots = ground()
    buff_table = buffs()
    UNMODELLED.pop("round buffs", None)
    with open(os.path.join(ROOT, "data", "royale.json"), "w", encoding="utf-8") as fh:
        json.dump({"level": LEVEL, "ground": spots, "groups": groups,
                   "keep_away": AI["HasEnemyRoundDistanceAfterKeepAway"],
                   "preferred_distance": AI["PreferredDistance"], "too_close_penalty": AI["TooClosePenalty"],
                   "monsters": {str(k): v for k, v in MONSTERS.items()},
                   "prio": {str(k): v for k, v in PRIO.items()}, "buffs": buff_table,
                   "unmodelled": {k: sorted(v) for k, v in UNMODELLED.items()}}, fh)
    print("%d groups, %d monsters, %d ground cells, %d monster kinds with something unmodelled"
          % (len(groups), len(MONSTERS), len(spots), len(UNMODELLED)))


if __name__ == "__main__":
    main()
