r"""The year planner's fight pack: every area fight on its own floor, and the rule rows its fighters need.
    python sim_port\export_planner_fights.py            -> sim_port\data\planner_fights\ (about 3 minutes, 4 processes)
Run after export_royale_pve.py and the planner model (sxs-builder); the planner's engine (planner/grid_gate.rs) reads the pack.

  stages_<map>.json   "<stage>@<level>@<rank>": the stage as export_stage.py builds it, at its area's level and rank; "floor": index into floors.json
  floors.json         [{ground, start}]
  sim.json            the character frame and formula constants the engine wants beside a stage
  rules.json          the rules without player rows, with every monster skill the area fights use and the flat curves of every rank;
                      "kits": class -> {packs, boss, arena, spare}: the hub's searched sets (scripts\hub_design\sets.json) and what a new account owns
  rows_<rank>.json    the player's Techniques and Charms at that rank's middle slot level, one patch per skill rank (at_rank)
  dungeons.json       the Daily Dungeons of the planner model: "runs": "<island + 100 x tier>[ Hard]" -> {start, asks}, "rooms", their stages, floors
                      and the rows of their monsters (python sim_port\export_planner_fights.py dungeons)
The flat part of a direct hit is read at the real slot level; the flat part of buffs and Charm stats at the rank's middle level."""
import json, os, sqlite3, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "data", "planner_fights")
TMP = os.path.join(OUT, "tmp")
JOBS = 4
RANKS = range(1, 35)          # TbSkillRankInfo: every rank a Technique can reach


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(path, value):
    with open(path + ".part", "w", encoding="utf-8") as fh:
        json.dump(value, fh, separators=(",", ":"), ensure_ascii=False)
    os.replace(path + ".part", path)


MODEL = load(os.path.join(HERE, "data", "planner_model.json"))


def ranks():
    """[(sub rank, middle slot level)] of every rank the model's seasons reach."""
    out, low = [], 0
    last = max(i for i, r in enumerate(MODEL["ranks"]) if any(x["sub"] == r["sub"] for x in MODEL["regions"]))
    for r in MODEL["ranks"][:last + 1]:
        name, cap = r["sub"], int(r["level_limit"])
        if cap <= 0:
            continue
        out.append((name, (low + cap) // 2))
        low = cap
    return out


# ------------------------------------------------------------ the fights
def stages():
    sys.path.insert(0, HERE)
    import export_stage as X
    floors, index, maps = [], {}, {}
    for r in MODEL["regions"]:
        todo = {f["sid"] for f in r["fights"]} | ({r["ent"]} if r["ent"] else set())
        for sid in sorted(todo):
            st, ground, start = X.stage(sid, r["level"], r["sub"])          # an unreadable fight stops the export
            key = json.dumps([ground, start])
            if key not in index:
                index[key] = len(floors)
                floors.append({"ground": ground, "start": start})
            st["floor"] = index[key]
            ids = {u["kind"]: spot[0] for u, spot in zip(st["units"], st["spots"])}
            ids.update({k: int(m) for m, k in st.get("summons", {}).items()})
            for k, one in enumerate(st["kinds"]):          # named by id and variant: two monsters may share a name, some have none
                one["name"] = "m%d_%d" % (ids[k], st["group"])
            maps.setdefault(r["map"], {})["%d@%s@%s" % (sid, r["level"], r["sub"])] = st
    save(os.path.join(OUT, "floors.json"), floors)
    for m, v in maps.items():
        save(os.path.join(OUT, "stages_%d.json" % m), v)
    print("fights", sum(map(len, maps.values())), "floors", len(floors))


# ------------------------------------------------------------ the kits
def kits():
    """class -> its searched sets. The sets are filed by island 0..7 = the class rank less one; higher class ranks take the last."""
    db = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
    base = {p: (r, json.loads(s or "[]"), pre) for p, r, s, pre in db.execute("select Profession, Rank, Skills, PrePro from TbProfessionBaseInfo where Profession != 'None'")}
    sets = load(os.path.join(ROOT, "scripts", "hub_design", "sets.json"))["sets"]
    out = {}
    for c, (rank, _, _) in base.items():
        line, x = [], c
        while x in base:
            line.append(x)
            x = base[x][2]
        line.reverse()
        key = line[min(1, len(line) - 1)]
        i = min(rank, 8) - 1
        out[c] = {"packs": sets["%d|%s|packs" % (i, key)], "boss": sets["%d|%s|boss" % (i, key)], "arena": sets["%d|%s|arena" % (i, key)],
                  "spare": [s for x in line[:2] for s in base[x][1]]}          # used only while a set's skill is not owned yet
    return out


def wanted(k):
    return sorted({s for v in k.values() for part in ("packs", "boss", "arena") for kind in v[part] for s in kind} | {s for v in k.values() for s in v["spare"]})


# ------------------------------------------------------------ the rules
def extractor(rank, slot, sub):
    """extract_rules.py as a module, on this version's skill files."""
    os.environ.update(SXS_SIM_DATA=os.path.join(HERE, "data", "sxs_sim.json"), RULES_OUT=TMP, SXS_RANK=str(rank), SXS_SLOT=str(slot), SXS_SUBRANK=sub)
    os.makedirs(TMP, exist_ok=True)
    sys.path.insert(0, os.path.join(HERE, "rules"))
    import extract_rules as X
    with open(os.path.join(ROOT, "data", "entities", "fight_entities_current.jsonl"), encoding="utf-8") as fh:
        for d in map(json.loads, fh):
            X.g.G.ENT.setdefault(d["id"], d["comps"])
    return X


def only(X, ids):
    """class rows for these skills only"""
    q = X.g.q
    X.g.q = lambda s, *a: [("planner", json.dumps(ids), "[]")] if s.startswith("select Profession, Skills, FightUsedSkills") else q(s, *a)


def quick(X):
    """the same rows are read once per rank: keep the table answers and the decoded parts (each caller gets its own copy)"""
    import functools, pickle
    X.LY._abstract = functools.lru_cache(None)(X.LY._abstract)
    q, decode, asked, read = X.g.q, X.LY.decode, {}, {}

    def cached_q(s, *a):
        k = (s, a)
        if k not in asked:
            asked[k] = q(s, *a)
        return list(asked[k])

    def cached_decode(entity, comp):
        k = (entity, comp)
        if k not in read:
            read[k] = pickle.dumps(decode(entity, comp))          # a part that cannot be decoded raises every time, as before
        return pickle.loads(read[k])

    X.g.q, X.LY.decode = cached_q, cached_decode
    X.monster_elem = X.monster_resil = lambda: {}          # not used by the player's rows


def set_rank(X, sub, slot):
    """move the extractor to another sub rank and slot level"""
    X.SUB_RANK, X.SLOT = sub, slot
    X.GROUP_CURVE = {str(a): c for a, c in X.g.q("select GroupId, LevelPropId from TbEntityPropGroupLevelInfo where SubRank=?", sub)}
    X.CHAR_RANK = 1 + max(i for i, n in enumerate(X.RANKS) if sub.startswith(n))
    X._SLOT_PROPS.clear()
    X.MC.SLOT_LV = str(slot)
    X.CURVES["1801"] = {**X.LEVELS[str(X.GROUP_CURVE["1"])]}          # flat values the rows bake in: the rank's own first-group curve, not the first ranks' one


def flat_curves(X):
    return {str(c) for (c,) in X.g.q("select distinct LevelPropId from TbEntityPropGroupLevelInfo")}


def all_levels(X):
    """every flat-value curve a skill group reads at some rank"""
    out, use = {}, flat_curves(X)
    with open(os.path.join(ROOT, "data", "level_props.csv"), encoding="utf-8") as f:
        next(f)
        for line in f:
            c, lv, prop, raw, _ = line.rstrip("\n").split(",")
            if c in use:
                out.setdefault(c, {}).setdefault(lv, {})[prop] = int(raw)
    return out


def rows(which):
    names = ranks()
    todo = [names[i] for i in which]
    X = extractor(6, todo[0][1], todo[0][0])
    X.LEVELS = all_levels(X)
    ids = wanted(kits())
    only(X, ids)
    quick(X)
    same = lambda a, b: json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    for sub, slot in todo:
        set_rank(X, sub, slot)
        os.environ["SXS_SLOTS"] = ",".join("%d:%d" % (i, slot) for i in ids)
        t, base = time.time(), None
        for rank in RANKS:
            X.RANK_ENV = rank
            r = X.all_class_rows()
            r["meta"]["variant"] = "planner"
            X.add_level_groups(r)
            X.slot_level_buffs(r)
            X.mark_dispel(r)
            r = json.loads(json.dumps({"skills": {k: v for k, v in r["skills"].items() if int(k) in ids}, "charms": {k: v for k, v in r["charms"].items() if int(k) in ids}, "units": r.get("units", {})}))
            for c in r["charms"].values():
                if c.get("stat"):
                    c["stat"]["v"] = {str(rank): c["stat"]["v"].get(str(rank), {})}
            if base is None:
                base = r
                continue
            for sec in ("skills", "charms"):
                assert base[sec].keys() == r[sec].keys(), (sub, rank, sec, set(base[sec]) ^ set(r[sec]))
                for i, row in r[sec].items():
                    b = base[sec][i]
                    patch = {k: v for k, v in row.items() if k not in b or not same(b[k], v)}
                    patch.update({k: None for k in b if k not in row and k != "at_rank"})
                    b.setdefault("at_rank", {})[str(rank)] = patch
        missing = [i for i in ids if str(i) not in base["skills"] and str(i) not in base["charms"]]
        save(os.path.join(OUT, "rows_%s.json" % sub), dict(base, slot_level=slot, group_curve=X.GROUP_CURVE, char_rank=X.CHAR_RANK, first_rank=RANKS[0]))
        print(sub, slot, "rows", len(base["skills"]), len(base["charms"]), "not playable", missing, "%.0f s" % (time.time() - t), flush=True)


def rules():
    X = extractor(6, 38, "Bronze1")
    levels = all_levels(X)
    k = kits()
    only(X, wanted(k))
    use = set()
    for s in MODEL["stages"].values():
        for m in (m for w in s["waves"] for m in w):
            use.update(MODEL["groups"]["%d_%d" % (m, s["group"])]["skills"])
    X.EXPORT["stages"]["planner"] = {"kinds": [{"skills": [{"id": i} for i in sorted(use)]}]}
    r = X.all_class_rows()
    every = [("m%s" % k, *map(int, k.split("_"))) for k in MODEL["groups"]]
    r["monster_elem"], resil = X.monster_elem(every), X.monster_resil(every)
    extra = {v["self_skill"] for v in resil.values() if v.get("self_skill")}
    X.EXPORT["stages"]["planner"]["kinds"][0]["skills"] = [{"id": i} for i in sorted(use | extra)]
    P = X.P
    r = dict(r, meta=dict(r["meta"], variant="planner"), monster_resil=resil, monster_skills=X.monster_skill_rows(),
             cure_softcap=dict(threshold=P(5.0, "db", "TbGameSettings.Battle.CureAddSoftCapThreshold 50000 / 10000"), overflow=P(2.5, "db", "TbGameSettings.Battle.CureAddOverflowScale 25000 / 10000")),
             monster_atk_down=load(os.path.join(HERE, "rules", "out_all", "rules_surv.json"))["monster_atk_down"])
    bad = {i: v["error"] for i, v in r["monster_skills"].items() if v.get("error")}
    if bad:
        raise SystemExit("monster skills that cannot be read: %s" % bad)
    for v in r["monster_skills"].values():      # no target rule in the tables: the engine plays the hits one after another itself
        if isinstance(v.get("mode"), dict) and v["mode"].get("v") is None:
            v["mode"]["v"] = "once"
    path = os.path.join(TMP, "rules_surv.json")
    X.dump(r, path)
    print(subprocess.run(["node", os.path.join(HERE, "rules", "pow_table.mjs"), TMP], capture_output=True, text=True).stdout.strip())
    r = load(path)
    sys.path.append(os.path.join(ROOT, "scripts"))
    import companions
    companions.PETS["Falko"]["limit"] = (99, 1)          # item_16000: its text names no limit
    pet = X.account_pet("1600:1:0")          # Falko, the Fantomon every account starts with; the engine sets its level
    pet["level_group"] = X.g.q("select GroupLevelPropId from TbEntityProp where EntityId=?", pet["entity"])[0][0]
    flat = {c: {lv: {p: v for p, v in d.items() if p in ("SkillFixedAttack1", "SkillFixedCure")} for lv, d in rows.items()} for c, rows in levels.items()}
    group = {}
    for g, s, c in X.g.q("select GroupId, SubRank, LevelPropId from TbEntityPropGroupLevelInfo"):
        group.setdefault(s, {})[str(g)] = c
    first = {str(v["1"]): levels[str(v["1"])] for v in group.values() if str(v.get("1")) in levels}
    rank_curves = {c: v for c, v in r["curves"].items() if c not in levels}
    out = {k2: v for k2, v in r.items() if k2 not in ("skills", "charms", "curves", "meta", "effects", "units", "stage_monsters")}
    out.update(curves=rank_curves, flat=flat, first=first, group=group, pet=pet, kits=k,
               first_rank={str(i): X.g.q("select Rank from TbItemInfo where ClassId=?", i)[0][0] for i in wanted(k)})
    save(os.path.join(OUT, "rules.json"), out)
    sys.path.insert(0, HERE)
    import export_stage as E
    sim = E.template()
    sim["ai"] = dict(sim["ai"], **{k: E.B.battle["Ai"][k] for k in ("CureSkillAiPriorityId", "CureSkillLastAiPriorityId")})          # as export_stage.write
    save(os.path.join(OUT, "sim.json"), sim)
    print("monster skills", len(out["monster_skills"]))


# ------------------------------------------------------------ the Daily Dungeons
def dungeons():
    """Every room of every Daily Dungeon the planner runs. Hard has the same rooms and monsters as Normal in the tables; it only
    asks more Power, which the damage rule for a Power gap (TbFightCombatRatingSuppressionInfo) turns into harder fights."""
    sys.path.insert(0, HERE)
    import export_stage as E
    db = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
    rooms = {i: (kind, sid, json.loads(nxt or "[]")) for i, kind, sid, nxt in db.execute("select RoomId, RoomType, StageId, NextRoomIdList from TbDailyDungeonRoomInfo")}
    begin = dict(db.execute("select GroupId, StartRoomId from TbDailyDungeonMapGroupInfo"))

    def asked(cond, kind):
        i = json.loads(cond or "{}").get(kind)
        row = db.execute("select Condition from TbConditionInfo where ClassId=?", (i,)).fetchone() if i else None
        return float(json.loads(row[0]).get("CombatRating") or 0) if row and row[0] else 0.0

    battles = [(entry, asked(cond, "Normal"), asked(cond, "Hard"), json.loads(maps)) for entry, cond, maps in
               db.execute("select EntryMapClassId, EntryConditionIdDict, DifficultyMapIdDict from TbDailyDungeonBattleInfo") if "Normal" in json.loads(maps or "{}")]
    runs, nth = {}, {}
    for dg in MODEL["gear_sources"]["dungeons"]:
        mp = int(dg["map"])
        n = nth[mp] = nth.get(mp, -1) + 1
        hard = float(dg["hard"][0]) if dg.get("hard") else 0.0
        found = [b for b in battles if b[0] == mp and b[1] == float(dg["rating"]) and b[2] == hard]
        if len(found) != 1:
            raise SystemExit("dungeon %s of island %s: %d rows in the table fit" % (n, mp, len(found)))
        runs["%d" % (mp + 100 * n)] = {"start": begin[found[0][3]["Normal"]], "asks": float(dg["rating"])}
        if hard:
            runs["%d Hard" % (mp + 100 * n)] = {"start": begin[found[0][3]["Hard"]], "asks": hard}
    todo, out, stages, floors, index = [x["start"] for x in runs.values()], {}, {}, [], {}
    while todo:
        i = todo.pop()
        if str(i) in out or i not in rooms:
            continue
        kind, sid, nxt = rooms[i]
        out[str(i)] = {"type": kind, "stage": sid, "next": nxt}
        todo += nxt
        if "Monster" not in kind and "Boss" not in kind:
            continue
        st, ground, start = E.stage(sid)          # its own level and rank; an unreadable room stops the export
        key = json.dumps([ground, start])
        if key not in index:
            index[key] = len(floors)
            floors.append({"ground": ground, "start": start})
        st["floor"], st["sub"] = index[key], db.execute("select SubRank from TbStageInfo where Id=?", (sid,)).fetchone()[0]
        ids = {u["kind"]: spot[0] for u, spot in zip(st["units"], st["spots"])}
        ids.update({k: int(m) for m, k in st.get("summons", {}).items()})
        for k, one in enumerate(st["kinds"]):
            one["name"] = "m%d_%d" % (ids[k], st["group"])
        stages[str(sid)] = st
    names = sorted({k["name"] for st in stages.values() for k in st["kinds"]})
    every = [(n, *map(int, n[1:].split("_"))) for n in names]
    skills = {}
    for name, mid, group in every:
        row = db.execute("select ActiveSkills from TbMonsterGroupInfo where MonsterId=? and GroupNo=?", (mid, group)).fetchone() or db.execute("select ActiveSkills from TbMonsterGroupInfo where MonsterId=? and GroupNo=0", (mid,)).fetchone()
        skills[name] = json.loads(row[0] or "[]") if row else []
    X = extractor(6, 38, "Bronze1")
    only(X, wanted(kits())[:1])
    X.EXPORT["stages"]["planner"] = {"kinds": [{"skills": []}]}
    X.all_class_rows()
    elem, resil = X.monster_elem(every), X.monster_resil(every)
    use = {i for v in skills.values() for i in v} | {v["self_skill"] for v in resil.values() if v.get("self_skill")}
    X.EXPORT["stages"]["planner"]["kinds"][0]["skills"] = [{"id": i} for i in sorted(use)]
    rows_ = X.monster_skill_rows()
    bad = {i: v["error"] for i, v in rows_.items() if v.get("error")}
    for i in bad:
        del rows_[i]
    for v in rows_.values():
        if isinstance(v.get("mode"), dict) and v["mode"].get("v") is None:
            v["mode"]["v"] = "once"
    save(os.path.join(OUT, "dungeons.json"), json.loads(json.dumps({"runs": runs, "rooms": out, "bonfire_below": json.loads(db.execute("select DailyDungeonSetting from TbGameSettings").fetchone()[0])["DailyDungeonTeamHpPercentThreshold"], "stages": stages, "floors": floors, "kind_skills": skills,
                                                                "monster_elem": elem, "monster_resil": resil, "monster_skills": rows_, "unreadable": bad}, default=str)))
    print("dungeons", len(runs), "rooms", len(out), "fights", len(stages), "monsters", len(names), "skills", len(rows_), "not readable", bad)


def main():
    os.makedirs(OUT, exist_ok=True)
    a = sys.argv[1:]
    if a[:1] == ["stages"]:
        return stages()
    if a[:1] == ["rules"]:
        return rules()
    if a[:1] == ["dungeons"]:
        return dungeons()
    if a[:1] == ["rows"]:
        return rows([int(x) for x in a[1].split(",")])
    n = len(ranks())
    if a[:1] == ["missing"]:          # only the ranks not written yet
        todo = [i for i, (sub, _) in enumerate(ranks()) if not os.path.exists(os.path.join(OUT, "rows_%s.json" % sub))]
    else:
        todo = list(range(n))
    run = [["stages"], ["rules"], ["dungeons"]] + [["rows", ",".join(str(i) for i in todo[j::JOBS])] for j in range(JOBS)]
    run = [r for r in run if r[-1]]
    live, failed = [], 0
    while run or live:
        while run and len(live) < JOBS:
            live.append(subprocess.Popen(creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0), args=[sys.executable, "-X", "utf8", "-B", os.path.abspath(__file__), *run.pop(0)]))
        live[0].wait()
        failed += live.pop(0).returncode != 0
    sys.exit("%d part(s) failed" % failed if failed else 0)


if __name__ == "__main__":
    main()
