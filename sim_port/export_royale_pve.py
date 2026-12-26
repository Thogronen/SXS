r"""Arena-engine behaviour data (skills, grids, passives, bodies, summons) for EVERY monster in the game tables, one
file per monster variant (TbMonsterGroupInfo.GroupNo): sim_port/data/royale_pve/g<group>.json. A stage uses the
variant in TbStageInfo.MonsterGroupNo. Same readers as scripts/royale_export.py; run again after a table rebuild and
new monsters come in by themselves. Stats in these files are not used: the player engine supplies them.
Also writes coverage.json (what could not be read, per monster) and stage_groups.json (stage id -> variant)."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import royale_export as R

# the current version's monster skill files, written by scripts/update_game.py; else the ones the arena export reads
CURRENT = os.path.join(R.ROOT, "data", "entities", "fight_entities_current.jsonl")
if os.path.exists(CURRENT):
    with open(CURRENT, encoding="utf-8") as fh:
        R.ENT.clear()
        R.ENT.update((d["id"], d["comps"]) for d in map(json.loads, fh))

OUT = os.path.join(HERE, "data", "royale_pve")
os.makedirs(OUT, exist_ok=True)


def write(name, value):
    tmp = os.path.join(OUT, name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(value, fh)
    os.replace(tmp, os.path.join(OUT, name))


# One unreadable part must not lose the whole monster: each is left out and listed instead.
_skill, _passives, _body = R.skill, R.passive_records, R.body


def skill(eid, class_id, owner, depth=0):
    try:
        return _skill(eid, class_id, owner, depth)
    except Exception as e:
        R.note(owner, "skill %s not readable (%s): does nothing" % (class_id or eid, type(e).__name__))
        return {"ec": eid, "id": class_id or 0, "name": str(class_id or eid), "cd": 0, "hits": [], "el": 0, "form": 0,
                "switch": False, "limit": 0, "heal": 0.0, "range": [], "self": True, "pos": False, "move": False, "prio": []}


def passive_records(pid, mon, owner, sids=None):
    try:
        return _passives(pid, mon, owner, sids)
    except Exception as e:
        R.note(owner, "passive %s not readable (%s): missing" % (pid, type(e).__name__))
        return []


def body(eid):
    try:
        return _body(eid)
    except KeyError:
        R.note(current[0], "no body in the entity data: ASSUMED one grid")
        return [[0, 0]]


R.skill, R.passive_records, R.body = skill, passive_records, body
current = [""]
SUBRANK = R.SUBRANK


def sub_rank(mid, g):
    """The arena's stat sub-rank if the monster has it, else any it has (stats are not used, only move distance)."""
    row = R.one("select PropCfg from TbMonsterGroupInfo where MonsterId=? and GroupNo=?", mid, g)
    prop = json.loads(row[0])["PropGroupId"]
    have = [s for (s,) in R.db.execute("select SubRank from TbRolePropGroupInfo where ID=?", (prop,))]
    return SUBRANK if SUBRANK in have or not have else have[-1]


coverage = {"failed": {}, "unmodelled": {}, "not_in_group_table": []}
groups = [g for (g,) in R.db.execute("select distinct GroupNo from TbMonsterGroupInfo order by 1")]
total = 0
for g in groups:
    R.GROUP_NO = g
    R.MONSTERS.clear()
    ids = [i for (i,) in R.db.execute("select distinct MonsterId from TbMonsterGroupInfo where GroupNo=? order by 1", (g,))]
    for mid in ids:
        R.UNMODELLED.clear()
        info = R.one("select Memo_en from TbMonsterInfo where Id=?", mid)
        current[0] = (info and info[0]) or str(mid)
        try:
            R.SUBRANK = sub_rank(mid, g)
            R.monster(mid)
        except Exception as e:  # listed in coverage.json, not hidden
            R.MONSTERS.pop(mid, None)
            coverage["failed"]["%d:%d" % (mid, g)] = "%s: %s" % (type(e).__name__, str(e)[:120])
        if R.UNMODELLED:
            coverage["unmodelled"]["%d:%d" % (mid, g)] = sorted({x for v in R.UNMODELLED.values() for x in v})
    total += len(R.MONSTERS)
    write("g%d.json" % g, {"level": 0, "ground": [], "groups": {}, "buffs": {}, "unmodelled": {},
                           "keep_away": R.AI["HasEnemyRoundDistanceAfterKeepAway"],
                           "preferred_distance": R.AI["PreferredDistance"], "too_close_penalty": R.AI["TooClosePenalty"],
                           "monsters": {str(k): v for k, v in R.MONSTERS.items()},
                           "prio": {str(k): v for k, v in R.PRIO.items()}})
coverage["not_in_group_table"] = [i for (i,) in R.db.execute(
    "select Id from TbMonsterInfo where Id not in (select MonsterId from TbMonsterGroupInfo) order by 1")]
write("coverage.json", coverage)
write("stage_groups.json", {str(i): g for i, g in R.db.execute("select Id, MonsterGroupNo from TbStageInfo")})
print("variants", len(groups), "monster variants exported", total, "failed", len(coverage["failed"]),
      "with something unmodelled", len(coverage["unmodelled"]), "monsters with no variant", len(coverage["not_in_group_table"]))
