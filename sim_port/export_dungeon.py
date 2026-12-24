r"""Dungeon rooms as player-engine scenario stages: the recorded monsters, their start squares and the room's own floor.
python sim_port\export_dungeon.py  ->  sim_port\data\sxs_sim_dungeon_<floor>.json (one file per floor; the engine holds one floor per model).
Input: data\dungeon_rooms.json (room monsters and floor cells from a recording; no player data). sxs_sim*.json are not touched.
Monster skills are the ones export_data.py --scen builds (simplified), NOT the arena engine's (royale.rs)."""
import json, os, shutil, sys, tempfile
import export_data as X
import monster_stats as S

ROOMS = json.load(open(os.path.join(X.HERE, "data", "dungeon_rooms.json")))
DATA = X.OUT
TOLERANT = X.tolerant_monsters
m = X.E._mods()
G = m["G"]
ROOM = {}          # the stage being built
_monster = G.bs.monster


def monster(mid, group, level):
    """battle_sim.monster with the stats the stage really gives (monster_stats.py): it builds every monster at one
    fixed sub-rank. A summoned monster takes its caster's level (FightHitSummonMonsterCfg, SourceLevel)."""
    sub, grp = ROOM["subrank"], ROOM["group"]
    out = _monster(mid, group, level)
    out["stats"] = dict(S.stats(mid, grp if (mid, grp) in S.MONSTERS else group, sub, int(level)), RankScale=G.bs.rank_scale(sub))
    return out


G.bs.monster = monster
GROUPS = json.load(open(os.path.join(X.HERE, "data", "royale_pve", "stage_groups.json")))
PVE = {}


def summoned(stage, ids):
    """Every monster the room's monsters can call up, themselves calling others included (arena behaviour data)."""
    g = GROUPS[str(stage)]
    if g not in PVE:
        PVE[g] = json.load(open(os.path.join(X.HERE, "data", "royale_pve", "g%d.json" % g)))["monsters"]

    def walk(v, out):
        if isinstance(v, dict):
            if v.get("kind") == "summon":
                out.update([v["mid"]] if v.get("mid") else [])
                out.update(v.get("pool") or [])
            if isinstance(v.get("summon"), int):
                out.add(v["summon"])
            v = list(v.values())
        if isinstance(v, list):
            for x in v:
                walk(x, out)

    seen, todo = set(), list(ids)
    while todo:
        out = set()
        walk(PVE[g].get(str(todo.pop()), {}), out)
        todo += list(out - seen)
        seen |= out
    return sorted(i for i in seen if str(i) in PVE[g])


real_q = G.bs.q
for floor in sorted({r["floor"] for r in ROOMS}):
    rooms = [r for r in ROOMS if r["floor"] == floor]
    X.SCEN, X.DROPPED, X.SCEN_STAGES = True, {}, {"dungeon: stage %d" % r["stage"]: r["stage"] for r in rooms}
    G.GROUND = {tuple(c) for c in rooms[0]["ground"]}
    G.PLAYER = tuple(rooms[0]["start"])
    byid = {r["stage"]: dict(r, extra=summoned(r["stage"], [m[0] for m in r["monsters"]])) for r in rooms}
    base = TOLERANT(G, G.bs, json)

    def monsters(stage_id, base=base, byid=byid):
        r = byid.get(stage_id)
        if not r:
            raise ValueError("not a dungeon room")
        level, ROOM["subrank"], ROOM["group"] = real_q("select Level, SubRank, MonsterGroupNo from TbStageInfo where Id=?", r["stage"])[0]
        assert int(level) == r["level"], (r["stage"], level, r["level"])
        G.MONSTER_LEVEL = r["level"]
        r = dict(r, monsters=r["monsters"] + [[mid, G.PLAYER[0], G.PLAYER[1]] for mid in r["extra"]])
        arrays = {"Monsters": [{"GroupId": i + 1, "Pos": {"X": x - G.PLAYER[0], "Y": y - G.PLAYER[1]}, "Rot": "Down"} for i, (_, x, y) in enumerate(r["monsters"])]}
        real = G.bs.q
        G.ARRAYS["dungeon"] = arrays
        G.bs.q = lambda sql, *a: [(json.dumps([[v[0] for v in r["monsters"]]]), json.dumps(["dungeon"]))] if "WaveMonsterIds" in sql else real(sql, *a)
        try:
            return base(stage_id)
        finally:
            G.bs.q = real

    X.tolerant_monsters = lambda G_, bs, js, f=monsters: f
    X.OUT = tempfile.mkdtemp()
    X.main()
    path = os.path.join(X.OUT, "sxs_sim_scen.json")
    sim = json.load(open(path, encoding="utf-8"))
    for sid, r in byid.items():
        st, n = sim["stages"]["dungeon: stage %d" % sid], len(r["extra"])
        if n:          # the summonable monsters were listed as extra places to get their stats: keep the kinds only
            st["summons"] = {str(mid): u["kind"] for mid, u in zip(r["extra"], st["units"][-n:])}
            st["units"] = st["units"][:-n]
            print("stage", sid, "summons", st["summons"])
    json.dump(sim, open(path, "w", encoding="utf-8"), separators=(",", ":"))
    shutil.move(path, os.path.join(DATA, "sxs_sim_dungeon_%d.json" % floor))
