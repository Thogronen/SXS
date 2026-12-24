"""Pet tables for the Rust battle engine: data\\pets.json (merged into engine\\data\\game.json by game.rs).
Reads scripts\\pet_model.py's CURRENT pet list (comp.PETS incl. its extra, buff and stats-only pets), so re-run after the pet planner changes:
    python sim_port\\export_pets.py
Game data: stays local like game.json.
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import battle_sim as b
import companions as comp
import pet_model as pm      # registers the planner's extra pets and patches

ROOT = b.ROOT
pets = {n: {k: (list(v) if isinstance(v, tuple) else v) for k, v in p.items()} for n, p in comp.PETS.items()}
entities, skills, item_quality, level_prop, need = {}, {}, {}, {}, {1801, 3013, 1800}
def ent(eid):
    r = b.q("select RankPropId, PropFactors from TbEntityProp where EntityId=?", eid)
    if not r: return                          # skill-less pets have no entity
    rp, fac = r[0]
    entities[str(eid)] = [rp, json.loads(fac)]; need.add(rp)
for n, p in pets.items():
    sid = p["skill"]
    r = b.q("select EcEntityId from TbSkillInfo where ClassId=?", sid)
    ec = r[0][0] if r else None
    skills[str(sid)] = {"ec": ec}
    q = b.q("select quality from items where id=?", sid)[0][0]
    item_quality[str(sid)] = q
    lp = json.loads(b.q("select LevelPropId from TbPetInfo where ClassId=?", p["id"])[0][0])
    level_prop[str(p["id"])] = lp; need |= set(lp.values())
    for e in {ec, p.get("entity"), p.get("shield")} - {None}: ent(e)
    if "weaken" in p: ent(p["weaken"][1])
    for k, idx in (("timed", [0]), ("sleep", [0, 1]), ("gleam", [0])):       # PT047 status entities
        if k in p: [ent(p[k][i]) for i in idx]
    x = p.get("xfx") or {}                                                   # PT049 extra effects of the damage pets
    for e in (x.get("quack"), x.get("heal"), (x.get("boost") or [None])[0]):
        if e: ent(e)
gl = b.q("select LevelPropId from TbEntityPropGroupLevelInfo where GroupId=11 and SubRank=?", b.SUBRANK)[0][0]
need.add(gl)
REG = {r[0] for r in b.q("select LevelPropId from TbEntityPropGroupLevelInfo where GroupId in (1,11)")}     # region skill curves (PT047c)
need |= REG
rows = {}
with open(os.path.join(ROOT, "data", "level_props.csv"), encoding="utf-8") as f:
    next(f)
    for line in f:
        cid, lv, prop, raw, _ = line.rstrip("\n").split(",")
        if int(cid) in need:
            if int(cid) in REG and (int(lv) > 250 or not prop.startswith(("Skill", "Fixed", "Status")) and not prop.endswith("Value")): continue
            rows.setdefault(int(cid), {}).setdefault(int(lv), {})[prop] = int(raw)
curves = {}
for cid, lvls in rows.items():
    props = []
    for r in lvls.values():
        for p in r:
            if p not in props: props.append(p)
    curves[str(cid)] = {"props": props, "levels": {str(lv): [r.get(p) for p in props] for lv, r in sorted(lvls.items())}}
out = {"pets": pets, "entities": entities, "skills": skills, "item_quality": item_quality, "pet_level_prop": level_prop,
       "curves": curves, "buff_group_curve": gl, "pet_defaults": {"skill_level": 38, "level": 50}}
json.dump(out, open(os.path.join(ROOT, "sim_port", "data", "pets.json"), "w"))
print("pets", len(pets), "entities", len(entities), "curves", len(curves), file=sys.stderr)
