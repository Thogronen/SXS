r"""Any stage of the game as a player-engine stage file, from the tables and the game's own stage entity.
    python sim_port\export_stage.py 30203 56100          -> sim_port\data\stages\<id>.json
    python sim_port\export_stage.py 2378@60              at a given level (stages whose level the server sets)
    python sim_port\export_stage.py --all <folder>       every stage with monsters (failures in <folder>\failed.json)
    python sim_port\export_stage.py --rules              rule rows for every monster skill -> sim_port\rules\out_all
Run monster_stats.py and export_royale_pve.py first (update_game.py does). Floor and player square: the stage's GameId
entity (FightGridGroundComponent, FightComponent), wave positions: scripts\wave_positions.py; monsters: TbStageInfo and the monster array; stats: monster_stats.
The character, its skills and the formula constants are copied from data\sxs_sim.json. Every wave is on the map
from the start, as the game places them; that the far ones act from the first turn is ASSUMED (view range 0 in the
tables, read as no limit). Monsters get no skills of the simple kind: the arena behaviour (data\royale_pve) plays every one."""
import json, os, sqlite3, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(HERE, "data")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import monster_stats as S
import royale_export as R
import battle_sim as B

ENTITIES = os.path.join(ROOT, "data", "entities", "fight_entities_current.jsonl")
if os.path.exists(ENTITIES):
    with open(ENTITIES, encoding="utf-8") as fh:
        R.ENT.clear()
        R.ENT.update((d["id"], d["comps"]) for d in map(json.loads, fh))
db = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
ARRAYS = json.loads(db.execute("select InfoDict from TbStageMonsterArrayInfo").fetchone()[0])
WALKABLE = (0, 6)          # GroundType None, Shallow: what a player character can stand on (TbEntityGridMoverInfo 3)
FACE = {"Up": (0, 1), "Down": (0, -1), "Left": (-1, 0), "Right": (1, 0)}
AI = B.battle["Ai"]["MonsterAiPriorityId"]
FLOORS, PVE, BODIES = {}, {}, {}
with open(os.path.join(ROOT, "data", "entities", "wave_positions.json")) as fh:
    WAVES = json.load(fh)


def floor(game):
    """(walkable squares, player square) of a fight map."""
    if game not in FLOORS:
        grid = R.dec(game, "FightGridGroundComponent")
        cells = [(c["Pos"]["X"], c["Pos"]["Y"]) for c in grid["k2"] if c["GroundType"] in WALKABLE]
        start = R.ENT[game]["FightComponent"][2][0][1][0]
        FLOORS[game] = (cells, tuple(start))
    return FLOORS[game]


def behaviour(group):
    if group not in PVE:
        with open(os.path.join(DATA, "royale_pve", "g%d.json" % group), encoding="utf-8") as fh:
            PVE[group] = json.load(fh)["monsters"]
    return PVE[group]


def summon_rank(group, owners, mid):
    """Rank of the Technique that calls creature `mid`: the first of these monsters' skills that does. A monster skill's rank
    is its item's (TbItemInfo.Rank, FightRoleMonsterSkilItem)."""
    def calls(v):
        if isinstance(v, dict):
            if v.get("summon") == mid or (v.get("kind") == "summon" and (v.get("mid") == mid or mid in (v.get("pool") or []))):
                return True
            v = list(v.values())
        return isinstance(v, list) and any(calls(x) for x in v)

    for owner in owners:
        for skill in behaviour(group).get(str(owner), {}).get("skills", []):
            if calls(skill):
                return owner, table("select Rank from TbItemInfo where ClassId=?", skill["id"])[0]
    raise ValueError("creature %d: no skill of a placed monster calls it" % mid)


def summoned(group, ids):
    """Every monster these can call up, the called ones' own calls included."""
    monsters = behaviour(group)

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
        walk(monsters.get(str(todo.pop()), {}), out)
        todo += list(out - seen)
        seen |= out
    return sorted(i for i in seen if str(i) in monsters)


def kind(mid, stats, subrank):
    if mid not in BODIES:
        name, temp = db.execute("select Memo_en, TempEntityId from TbMonsterInfo where Id=?", (mid,)).fetchone()
        BODIES[mid] = (name or str(mid), R.body(temp))
    name, body = BODIES[mid]
    return {"name": name, "stats": dict(stats, RankScale=B.rank_scale(subrank)), "move": int(stats.get("MoveDist", 0)),
            "body": body, "prio": [AI, AI], "skills": []}


def table(sql, *args):
    return db.execute(sql, args).fetchone()


def summon_stats(mid, owner, level, subrank, skill_rank):
    """Stats of a summoned Technique creature (TbSummonMonsterFix): BattleFormulaHandler.CalcSummonMonsterInheritProp. A share of its
    summoner's stats (TbSummonMonsterAdditive x the rank factor, a stat without one counts 0) plus a fixed part (level curve x rank
    curve x factor). Both use the summoning skill's rank. ASSUMED: the level is the stage's; the Base* divisors are the summoner's."""
    fix = table("select PropFactors, GroupLevelPropId, RankPropId from TbSummonMonsterFix where EntityId=?", mid)
    add = table("select RankGroup, PropAdditions from TbSummonMonsterAdditive where ClassId=?", mid)
    factors, group_prop, rank_prop = json.loads(fix[0]), fix[1], fix[2]
    lp = table("select LevelPropId from TbEntityPropGroupLevelInfo where GroupId=? and SubRank=?", group_prop, subrank)[0]
    curve = S.CURVES[(lp, min(level, S.TOP.get(lp, level)))]
    rank = S.CURVES.get((rank_prop, min(skill_rank, S.TOP.get(rank_prop, skill_rank))), {})
    rank_add = json.loads(table("select PropFactors from TbSummonRankAdditiveFactor where RankGroup=? and Rank=?", add[0], skill_rank)[0])
    out = {p: (v if p.startswith("Base") else 0.0) for p, v in owner.items()}
    for p, share in json.loads(add[1]).items():
        out[p] = share / 10000 * owner.get(p, 0) * rank_add.get(p, 0) / 10000
    for p, f in factors.items():
        v = curve.get(p, 0) * rank.get(p, 10000) / 10000 * f / 10000
        out[p] = out.get(p, 0) + (v / 10000 if p in S.FLOAT else v)
    cfg = table("select PropCfg from TbMonsterGroupInfo where MonsterId=? order by GroupNo", mid)
    out["MoveDist"] = json.loads(cfg[0])["PropFactors"].get("MoveDist", 40000) / 10000
    return out


def stage(sid, at_level=None, at_rank=None):
    """at_rank replaces the table's sub rank, for map fights: they take their area's level and rank."""
    if at_level is not None and at_level != int(at_level):          # a server level between two: the monsters' stats lie on the line (facts AF011)
        (a, ground, start), (b, _, _) = stage(sid, int(at_level), at_rank), stage(sid, int(at_level) + 1, at_rank)
        w = at_level - int(at_level)
        for x, y in zip(a["kinds"], b["kinds"]):
            x["stats"] = {k: v + (y["stats"][k] - v) * w for k, v in x["stats"].items()}
        a["level"] = at_level
        return a, ground, start
    level, subrank, group, waves = S.stage(sid, ARRAYS, at_level)
    subrank = at_rank or subrank
    game, layout, own, own_limit, rounds = db.execute("select GameId, WaveArrayIds, IsPlayerRoundLimit, PlayerRoundLimit, MaxRound "
                                                      "from TbStageInfo where Id=?", (sid,)).fetchone()
    ground, start = floor(game)
    kinds, index, units, spots = [], {}, [], []
    for wave, (placed, a) in enumerate(zip(waves, json.loads(layout))):
        origin = WAVES[str(game)][wave]
        for (mid, x, y, lv), p in zip(placed, ARRAYS[str(a)]["Monsters"]):
            if lv < 1:
                raise ValueError("level %d: the server sets this stage's level, give it as %d@<level>" % (lv, sid))
            if (mid, lv) not in index:
                index[(mid, lv)] = len(kinds)
                kinds.append(kind(mid, S.stats(mid, group, subrank, lv), subrank))
            pos = (origin[0] + x, origin[1] + y)
            units.append({"kind": index[(mid, lv)], "pos": pos, "face": FACE[p["Rot"]]})
            spots.append([mid, pos[0], pos[1]])
    if any(k["stats"].get("MaxHp", 0) <= 0 for k in kinds):
        raise ValueError("a placed monster has no health in the tables")
    summons, left_out = {}, []
    for mid in summoned(group, [s[0] for s in spots]):
        if table("select 1 from TbSummonMonsterFix where EntityId=?", mid):
            owner, skill_rank = summon_rank(group, [s[0] for s in spots], mid)          # the first placed monster that calls it (assumed)
            stats = summon_stats(mid, kinds[next(u["kind"] for u, s in zip(units, spots) if s[0] == owner)]["stats"], int(level), subrank, skill_rank)
        else:
            stats = S.stats(mid, group if (mid, group) in S.MONSTERS else 0, subrank, int(level))          # caller's level
        if stats.get("MaxHp", 0) <= 0:          # its stats are not in the monster tables: the engine counts it and leaves it out
            left_out.append(mid)
            continue
        summons[str(mid)] = len(kinds)
        kinds.append(kind(mid, stats, subrank))
    out = {"id": sid, "kinds": kinds, "units": units, "level": int(level), "waves": len(waves), "group": group, "spots": spots}
    out["limit"] = own_limit if own else rounds          # -1: the stage has none
    status, out["type"] = db.execute("select Status, Type from TbStageInfo where Id=?", (sid,)).fetchone()
    if len(waves) > 1:
        out["per_wave"] = [len(w) for w in waves]          # `units` in order: so many in the first wave, so many in the next
        out["wave_starts"] = [WAVES[str(game)][w] for w in range(len(waves))]          # where the player stands when each begins
    if status:
        out["stage_set"] = status          # the engines apply this stage's rules (rules.stage_sets) on their own
    if own:
        out["own_turns"] = True          # the limit counts your own turns, not fight-wide rounds
    if summons:
        out["summons"] = summons
    if left_out:
        out["left_out"] = left_out
    return out, ground, start


def template():
    with open(os.path.join(DATA, "sxs_sim.json"), encoding="utf-8") as fh:
        t = json.load(fh)
    t.pop("stages")
    t.pop("ground")
    return t


def write(t, sid, path, at_level=None):
    st, ground, start = stage(sid, at_level)
    data = dict(t, ground=ground, stages={"stage %d" % sid: st})
    data["player"] = dict(t["player"], pos=start)
    data["formula"] = dict(t["formula"], monster_level=int(st["level"]))
    data["ai"] = dict(t["ai"], **{k: B.battle["Ai"][k] for k in ("CureSkillAiPriorityId", "CureSkillLastAiPriorityId")})          # where heals are cast from
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, separators=(",", ":"))


def rules():
    """extract_rules.py reads monster skills from the stages it is given: give it one with every monster skill."""
    skills = set()
    for (a,) in db.execute("select ActiveSkills from TbMonsterGroupInfo"):
        skills.update(json.loads(a or "[]"))
    t = template()
    with open(os.path.join(DATA, "sxs_sim.json"), encoding="utf-8") as fh:
        ground = json.load(fh)["ground"]
    every = {"id": 0, "level": t["formula"]["monster_level"], "units": [],
             "kinds": [{"skills": [{"id": s} for s in sorted(skills)]}]}
    path = os.path.join(DATA, "stages", "all_skills.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(dict(t, ground=ground, stages={"all skills": every}), fh)
    env = dict(os.environ, SXS_SIM_DATA=path, RULES_OUT=os.path.join(HERE, "rules", "out_all"))
    subprocess.run([sys.executable, os.path.join(HERE, "rules", "extract_rules.py")], env=env, check=True)


def main(args):
    os.makedirs(os.path.join(DATA, "stages"), exist_ok=True)
    if args[:1] == ["--rules"]:
        return rules()
    t = template()
    if args[:1] == ["--all"]:
        out, failed = args[1], {}
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(DATA, "monster_stats.json"), encoding="utf-8") as fh:
            have = json.load(fh)
        for sid in have["stages"]:
            try:
                write(t, int(sid), os.path.join(out, sid + ".json"))
            except Exception as e:          # listed, not hidden
                failed[sid] = "%s: %s" % (type(e).__name__, str(e)[:100])
        with open(os.path.join(out, "failed.json"), "w") as fh:
            json.dump(failed, fh)
        print("stages written", len(have["stages"]) - len(failed), "failed", len(failed), "without stats", len(have["skipped"]))
        return
    for arg in args:
        sid, _, level = arg.partition("@")
        try:
            write(t, int(sid), os.path.join(DATA, "stages", "%s.json" % sid), float(level) if level and "." in level else int(level) if level else None)
            print("wrote data\\stages\\%s.json" % sid)
        except (KeyError, ValueError, TypeError) as e:
            print("stage %s cannot be built: %s: %s" % (sid, type(e).__name__, e))


if __name__ == "__main__":
    main(sys.argv[1:])
