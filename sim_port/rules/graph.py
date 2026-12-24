"""Read-only walker over the decoded fight entities: skill -> hit entities -> damage entity -> status entities.
Heuristic where the msgpack layout is not decoded (11% of payloads are raw): entity references are 'cd XXXX' (uint16) tokens
found at known positions or, for status payloads, anywhere in the blob and kept only if they name a known entity."""
import sys, os, json, re, sqlite3
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import grid_sim as G            # read-only: loads data\entities\fight_entities.jsonl and sxs.db
ENT = G.ENT
DB = sqlite3.connect("file:" + os.environ.get("SXS_DB", os.path.join(ROOT, "data", "sxs.db")).replace("\\", "/") + "?mode=ro", uri=True)

def q(sql, *a): return DB.execute(sql, a).fetchall()

def comps(eid): return [k for k in ENT.get(eid, {}) if k not in ("GridTransformComponent", "TransformComponent")]

def raw(eid, comp):
    v = ENT.get(eid, {}).get(comp)
    if isinstance(v, dict) and "_raw" in v: return bytes.fromhex(v["_raw"])
    return None

def skill_hits(ec):
    """[hit entity ids] of an FightSkillComponent (same walk as grid_sim.skill_shape)."""
    b = raw(ec, "FightSkillComponent")
    if b is None: return []
    i = 3
    try:
        for _ in range(8): _, i = G.rd(b, i)
        n, i, out = b[i] & 15, i + 1, []
        for _ in range(n):
            cid, i = G.rd(b, i + 1); i += 4
            _, i = G.rd(b, i); _, i = G.rd(b, i); out.append(cid)
        return out
    except Exception:
        return []

def hit_comp(h):
    return next((k for k in ENT.get(h, {}) if k.startswith("FightHit")), None)

def damage_id(h):
    c = hit_comp(h); b = raw(h, c) if c else None
    if b and b[3] == 0xcd: return int.from_bytes(b[4:6], "big")
    return None

STATUS_RE = re.compile(rb"\x98(.{4})(.)\xcd(..)(.{4})", re.S)   # LessThanHpPer, TargetType, StatusId, BasePercent
import struct
def fl(b): return struct.unpack(">f", b)[0]

def damage_statuses(d):
    """[(status entity id, base chance)] from FightDamageComponent.StatusList (Key 3)."""
    b = raw(d, "FightDamageComponent")
    if not b: return []
    return [(int.from_bytes(m.group(3), "big"), round(fl(m.group(4)), 4)) for m in STATUS_RE.finditer(b)
            if 0 <= fl(m.group(4)) <= 1.0 and int.from_bytes(m.group(3), "big") in ENT]

def refs(eid, comp_filter=None):
    """entity ids referenced by 'cd XXXX' tokens in the raw blobs of eid that exist as entities."""
    out = set()
    for k, v in ENT.get(eid, {}).items():
        if isinstance(v, dict) and "_raw" in v:
            b = bytes.fromhex(v["_raw"])
            for m in re.finditer(rb"(?=\xcd(..))", b):
                t = int.from_bytes(m.group(1), "big")
                if t != eid and t in ENT and t > 255: out.add(t)
    return out

def walk(sid, depth=3):
    """component-type signature of one skill: set of component names over skill, hits, damage, statuses (and what they reference)."""
    r = q("select EcEntityId, PassiveStatusIdList from TbSkillInfo where ClassId=?", sid)
    if not r: return None
    ec = r[0][0]
    roots = [ec] if ec else []
    try: roots += [e for e in json.loads(r[0][1] or "[]") if e]
    except Exception: pass
    seen, sig, frontier = set(), {}, [(e, 0) for e in roots]
    while frontier:
        e, d = frontier.pop()
        if e in seen or e not in ENT: continue
        seen.add(e)
        cs = comps(e)
        if any(c in cs for c in ("FightAIComponent", "FightCombatRootComponent", "FightRoleRootComponent", "FightRoleMonsterComponent", "FightRoleCharacterComponent")):
            sig[e] = ["<UnitEntity>"]; continue          # a summoned / spawned unit: do not walk into its AI and stage scaffolding
        sig[e] = cs
        nxt = []
        if "FightSkillComponent" in ENT[e]:
            for h in skill_hits(e):
                nxt.append(h); dd = damage_id(h)
                if dd: nxt.append(dd)
        if d < depth:
            for x in refs(e):
                if x not in seen and (e in roots or d >= 1 or any(c.startswith("FightStatus") for c in comps(e))): nxt.append(x)
        for x in nxt:
            if d + 1 <= depth + 1: frontier.append((x, d + 1))
    return roots, sig
