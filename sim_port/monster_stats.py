r"""Every monster's stats as every stage places it, from the tables: python sim_port\monster_stats.py
  -> sim_port\data\monster_stats.json  {"stats": [distinct stat sets], "stages": {id: {level, subrank, group,
     waves: [[[monster id, x, y, level, stat set], ...]]}}, "skipped": {stage: why}}
The rule: level = stage level + stage MonsterLevelAdd + the square's LevelAdd (game code StageBehStageComponent and the
monster array); curve = TbRolePropGroupInfo(the monster's PropGroupId, the STAGE's SubRank); value = curve x
PropFactors / 10000, plus the monster's ExtraProps. Matches every monster of the recorded dungeon run.
x, y are relative to the player's square, as TbStageMonsterArrayInfo has them."""
import collections, json, os, re, sqlite3, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "sim_port", "data", "monster_stats.json")
db = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
FLOAT = {p for p, fl in db.execute("select PropType, Float from TbPropCfgInfo") if fl}
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import level_prop

CURVES = level_prop.load()
TOP = {}                      # a level above a curve's last row uses that row (LevelPropParser.GetConfigProps)
for _c, _lv in CURVES:
    TOP[_c] = max(TOP.get(_c, _lv), _lv)
PROP_GROUP = {(i, s): lp for i, s, lp in db.execute("select ID, SubRank, LevelPropID from TbRolePropGroupInfo")}
MONSTERS = {(m, g): (json.loads(cfg), json.loads(extra or "null") or {})
            for m, g, cfg, extra in db.execute("select MonsterId, GroupNo, PropCfg, ExtraProps from TbMonsterGroupInfo")}


def stats(mid, group, subrank, level):
    cfg, extra = MONSTERS[(mid, group)]
    cid = PROP_GROUP[(cfg["PropGroupId"], subrank)]
    curve = CURVES[(cid, min(level, TOP.get(cid, level)))]
    raw = {p: v * cfg["PropFactors"].get(p, 0) / 10000 for p, v in curve.items()}
    for p, v in extra.items():
        raw[p] = raw.get(p, 0) + v
    return {p: v / 10000 if p in FLOAT else float(v) for p, v in raw.items()}          # zeros kept: the engine reads stats by name


def stage(sid, arrays, at_level=None):
    """(level, subrank, group, waves of (monster id, x, y, level)). at_level replaces the table level, for the
    stages whose level the server sets."""
    level, subrank, group, add, waves, layouts = db.execute(
        "select Level, SubRank, MonsterGroupNo, MonsterLevelAdd, WaveMonsterIds, WaveArrayIds from TbStageInfo where Id=?", (sid,)).fetchone()
    level = level if at_level is None else at_level
    out = []
    for ids, a in zip(json.loads(waves or "[]"), json.loads(layouts or "[]")):
        placed, slot, last = [], 0, None
        for p in arrays[str(a)]["Monsters"]:
            # the game's rule (GenerateMonsters): the next listed monster each time the group number changes
            if last is not None and p["GroupId"] != last:
                slot += 1
            last = p["GroupId"]
            if slot >= len(ids):
                raise ValueError("the layout asks for monster %d of %d" % (slot + 1, len(ids)))
            placed.append((ids[slot], p["Pos"]["X"], p["Pos"]["Y"], int(level + add + p.get("LevelAdd", 0))))
        out.append(placed)
    return level, subrank, group, out


def main():
    arrays = json.loads(db.execute("select InfoDict from TbStageMonsterArrayInfo").fetchone()[0])
    sets, index, stages, skipped = [], {}, {}, {}
    for (sid,) in db.execute("select Id from TbStageInfo where WaveMonsterIds is not null and WaveMonsterIds not in ('[]', '[[]]') order by Id").fetchall():
        try:
            level, subrank, group, waves = stage(sid, arrays)
            out = []
            for placed in waves:
                row = []
                for mid, x, y, lv in placed:
                    key = (mid, group, subrank, lv)
                    if key not in index:
                        sets.append(stats(*key))          # may raise: index it only once it exists
                        index[key] = len(sets) - 1
                    row.append([mid, x, y, lv, index[key]])
                out.append(row)
            stages[str(sid)] = {"level": level, "subrank": subrank, "group": group, "waves": out}
        except (KeyError, ValueError) as e:
            skipped[str(sid)] = "%s: %s" % (type(e).__name__, e)
    with open(OUT + ".tmp", "w", encoding="utf-8") as fh:
        json.dump({"stats": sets, "stages": stages, "skipped": skipped}, fh, separators=(",", ":"))
    os.replace(OUT + ".tmp", OUT)
    print("stages", len(stages), "skipped", len(skipped), "distinct monster stat sets", len(sets))
    why = collections.Counter(re.sub(r"\d+", "N", v) for v in skipped.values())
    print(why.most_common(6))
    placed = {r[0] for s in stages.values() for w in s["waves"] for r in w}
    every = {m for m, _ in MONSTERS}
    print("monsters placed by a stage", len(placed), "of", len(every), "in the monster table")


if __name__ == "__main__":
    main()
