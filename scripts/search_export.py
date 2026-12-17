"""Export what the site needs to run the Technique-set search in the browser, and record Python results to check it against.

  python scripts\\search_export.py            # about 3 minutes: engine\\data\\search.json + engine\\test\\search_cases.json
  python scripts\\search_export.py --no-cases # bundle only (seconds)
  node engine\\test\\compare_search.mjs        # replay the recordings in JavaScript

Rule: change build_search.py / region_sim.py / battle_sim.py first, re-run this, then make engine\\search.js match.
The bundle holds game data (monsters, curves): it stays local until the user publishes the site. It holds no player numbers:
the player's stats come from the page. Read-only on the data.
"""
import argparse, collections, itertools, json, os, random, sys
from concurrent.futures import ProcessPoolExecutor
import msgpack

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import region_sim as r
import battle_sim as bs
import build_search as b

ROOT = bs.ROOT
OUT = os.path.join(ROOT, "engine", "data", "search.json")
CASES = os.path.join(ROOT, "engine", "test", "search_cases.json")
MAP = 12
SINGLE_KINDS = {5001: "minion", 5011: "roaming minion", 5003: "elite", 5005: "boss"}


def curve_rows(ids, max_level=120):
    want = {str(i) for i in ids}
    out = collections.defaultdict(lambda: collections.defaultdict(dict))
    with open(ROOT + "/data/level_props.csv", encoding="utf-8") as f:
        next(f)
        for line in f:
            c, lv, p, raw, _ = line.rstrip("\n").split(",")
            if c in want and int(lv) <= max_level:
                out[c][lv][p] = int(raw)
    return out


def passive_ids(sid):
    rp, grp, rf, fac = bs.q("select PassiveRankPropId, PassiveGroupLevelPropId, PassiveRankFactorId, PassivePropFactors "
                            "from TbSkillInfo where ClassId=?", sid)[0]
    lp = bs.q("select LevelPropId from TbEntityPropGroupLevelInfo where GroupId=? and SubRank=?", grp, bs.SUBRANK)[0][0]
    assert len({str(lp), str(rp), str(rf)}) == 3, "passive curves share an id: the Python rows dict would mix them"
    return dict(lp=lp, rp=rp, rf=rf, fac=json.loads(fac))


def charm_kind(sid):
    return ("stat" if sid in b.CHARM_STAT else "proc" if sid in b.CHARM_PROC else "shield" if sid in b.CHARM_SHIELD
            else "harmony" if sid in b.CHARM_HARMONY else "none")


def charm_model():
    """What the JavaScript needs to rebuild build_search.charm_effect: kind per modelled Charm and its table numbers."""
    out = {}
    for sid in b.CHARM_STAT:
        out[sid] = dict(kind="stat")
    for sid, (ent, el, chance, only) in b.CHARM_PROC.items():
        out[sid] = dict(kind="proc", el=el, chance=chance, only=list(only) if only else None, coef=b.hit_coef(ent))
    for sid, fac in b.CHARM_SHIELD.items():
        out[sid] = dict(kind="shield", fac=fac)
    for sid, fac in b.CHARM_HARMONY.items():
        out[sid] = dict(kind="harmony", fac=fac)
    return {str(k): v for k, v in out.items()}


def skill_row(sid):
    el, hits, area, extra = b.POOL[sid]
    ec = bs.q("select EcEntityId from TbSkillInfo where ClassId=?", sid)[0][0]
    fac, rp = bs.q("select PropFactors, RankPropId from TbEntityProp where EntityId=?", ec)[0]
    assert rp == 2010, "a pool skill is not on the player skill rank curve"
    row = dict(id=sid, name=b.name(sid), el=el, hits=hits, area=area, extra=extra, fac=json.loads(fac),
               falloff=bs.FALLOFF.get(sid, 0), owned=sid not in b.NOT_OWNED)
    if extra.get("kind") == "summon":
        row["summon"] = b.summon_row(sid)
    if extra.get("kind") == "bless":
        row["bless"] = json.loads(bs.q("select PropFactors from TbEntityProp where EntityId=?", b.BLESS_FAC[sid])[0][0])
    return row


def regions_and_encounters():
    """Per Main region of the map: its fights, grouped. Camps as build_search.camp() builds them (all member stages at once)."""
    with open(ROOT + "/data/entities/region_requirements.json", encoding="utf-8") as f:
        regs = sorted((v for v in json.load(f)["regions"].values() if v["map"] == MAP), key=lambda v: v["region"])
    ents = [json.loads(line) for line in open(ROOT + "/data/entities/map_instances.jsonl", encoding="utf-8")]
    ents = [p for p in ents if p["map"] == MAP]
    with open(ROOT + "/work/cfg/unlock/%d.g.bin" % MAP, "rb") as f:
        u = msgpack.Unpacker(raw=False, strict_map_key=False)
        u.feed(f.read())
        cells = next(u)[1]
    def region_of(pos):                              # the lookup build_search.camp uses
        for k, (inner, border) in cells.items():
            if pos in inner:
                return int(k)
        return next((int(k) for k, (inner, border) in cells.items() if pos in inner + border), None)
    by = {p["inst"]: p for p in ents}
    members, groups = set(), collections.defaultdict(collections.Counter)    # region -> Counter{(kind, stage ids)}
    for p in ents:
        c = p["comps"].get("LoEntityCampComponent")
        if not c:
            continue
        want = set(c[0])
        mem = [q for q in ents if q["inst"] in want]            # file order, as build_search.camp() reads them
        members |= {q["inst"] for q in mem}
        reg = region_of(p["pos"])
        stages = tuple(q["comps"]["LoStageBehStageComponent"][0][0] for q in mem)
        if reg is not None and stages:
            groups[reg][("camp", stages)] += 1
    for p in ents:
        if p["class"] in SINGLE_KINDS and p["inst"] not in members:
            st = p["comps"].get("LoStageBehStageComponent")
            reg = region_of(p["pos"])
            if reg is not None and st and st[0]:
                groups[reg][(SINGLE_KINDS[p["class"]], (st[0][0],))] += 1
    return regs, groups


MON_OBJ = []


def export(with_cases):
    regs, groups = regions_and_encounters()
    mons, mon_ix, out_regs = [], {}, []
    MON_OBJ.clear()
    def mon_index(m):
        if id(m) not in mon_ix:
            mon_ix[id(m)] = len(mons)
            mons.append(dict(name=m[2], stats=m[0], skills=m[1]))
            MON_OBJ.append(m)
        return mon_ix[id(m)]
    for reg in regs:
        if not reg["recommended_cr"]:
            continue
        encs = []
        for (kind, stages), count in sorted(groups[reg["region"]].items(), key=lambda kv: (kv[0][0] != "boss", kv[0][0], kv[0][1])):
            fights = [r.fight(s, reg) for s in stages]
            ms = [m for f in fights for m in f["mons"]]
            rounds = 20 if kind == "camp" else fights[0]["rounds"]
            names = collections.Counter(m[2] for m in ms)
            encs.append(dict(kind=kind, stages=list(stages), count=count, rounds=rounds, mons=[mon_index(m) for m in ms],
                             label=", ".join("%dx %s" % (v, k) for k, v in names.items())))
        # the region's explore boss, as build_search --camp -STAGE reads it
        if reg["explore_boss_stage"]:
            sid = int(reg["explore_boss_stage"].split()[1])
            f = r.fight(sid, reg)
            if not any(e["kind"] == "boss" and e["stages"] == [sid] for e in encs):
                encs.insert(0, dict(kind="boss", stages=[sid], count=1, rounds=f["rounds"], mons=[mon_index(m) for m in f["mons"]],
                                    label=", ".join("%dx %s" % (v, k) for k, v in collections.Counter(m[2] for m in f["mons"]).items())))
        if encs:
            out_regs.append(dict(region=reg["region"], name=reg["name"], level=reg["level"], subrank=reg["subrank"],
                                 rcmd=reg["recommended_cr"], limit_level=reg["limit_level"], encounters=encs,
                                 bands=sorted(r._bands[reg["level"]])))
    pas = {sid: passive_ids(sid) for sid in b.CHARM_STAT}
    need = {2010, 1801, 3, 3000, 3021, 1901} | {v[k] for v in pas.values() for k in ("lp", "rp", "rf")}
    rows = curve_rows(need)
    sk_ids = list(b.POOL)
    bundle = dict(
        version=1,
        pool=[skill_row(s) for s in sk_ids],
        rank_defaults={}, current=sk_ids[:4],        # neutral: the calibration player's ranks and loadout stay in the test cases
        wind_wave=bs.WIND_WAVE, bless_turns=b.BLESS_TURNS, amp=b.AMP, upper=r.UPPER, float_props=sorted(bs.FLOAT),
        base_sheet={k: v for k, v in bs.character("Shushi")[0].items()},
        curves={k: v for k, v in rows.items()},
        passives={str(k): v for k, v in pas.items()},
        charms=[dict(id=i, name=b.name(i), modelled=i in b.CHARM_MODELLED, kind=charm_kind(i), why=b.CHARM_NO_MODEL.get(i)) for i in sorted(b.CHARM_MODELLED + tuple(b.CHARM_NO_MODEL))],
        charms_now=list(b.CHARM_STAT[:4]), charm_min_gain=b.CHARM_MIN_GAIN,      # neutral defaults: the player's Charms come from the page
        charm_model=charm_model(),
        defaults=dict(level=b.MY_LEVEL, tech_level=b.TECH_LEVEL, charm_level=b.CHARM_LEVEL),
        monsters=mons, regions=out_regs)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(bundle, f, separators=(",", ":"))
    n_enc = sum(len(x["encounters"]) for x in out_regs)
    print("wrote %s: %d regions, %d encounters, %d monsters, %.2f MB" % (OUT, len(out_regs), n_enc, len(mons), os.path.getsize(OUT) / 1e6))
    return bundle


# Test setups (the player numbers here are test input only: this file stays in engine\\test, it is never published)
ME = {"Attack": 9030, "Defence": 7100, "MaxHp": 32200, "Speed": 5470}
BASE_CFG = dict(charmsNow=list(b.CHARMS_NOW), me=ME, myPower=128000, level=50, techLevel=41, charmLevel=40, ranks=b.RANK, power=128000, harsh=False)
# Extra checks for the non-attack Techniques: one set per kind (summon, heal, blessing, damage buff) and the Sorcerer attacks
FORCED = [(10031, 10072, 10036, 10019), (10031, 10072, 10036, 10020), (10031, 10072, 10036, 10060), (10031, 10072, 10030, 10041),
          (10034, 10075, 10030, 10041), (10019, 10020, 10060, 10031), (10019, 10060, 10036, 10072), (10020, 10060, 10041, 10030)]
CASES_SPEC = [  # (region name, encounter index or label, cfg changes, spread cases, full search?, extras: pool "all"|"owned", have)
    ("Sand Cluster", 0, {}, True),
    ("Sand Cluster", 0, dict(harsh=True, power=118000), False),
    ("Sand Cluster", 0, dict(power=112000, harsh=True), True, dict(pool="all", have=[10031, 10019, 10060, 10030])),
    ("Passion Orchard", None, {}, True),
    ("Colossus Ruins", "boss", dict(power=136000, level=48, techLevel=45, charmLevel=42, ranks={**b.RANK, 10001: 6, 10031: 7, 10502: 6},
                                    me={"Attack": 9600, "Defence": 7500, "MaxHp": 34000, "Speed": 5800}, myPower=136000), True),
    ("Cinder Ridge V", "elite", dict(power=80000, harsh=True), False),
    ("Cinder Ridge VI", "minion", dict(power=110000), False),
]


def apply_cfg(cfg):
    """Put a test config into build_search's module globals (the Python model reads them as globals)."""
    b.ME, b.MY_POWER, b.MY_LEVEL, b.TECH_LEVEL, b.CHARM_LEVEL = dict(cfg["me"]), cfg["myPower"], cfg["level"], cfg["techLevel"], cfg["charmLevel"]
    b.RANK = {int(k): v for k, v in cfg["ranks"].items()}


def init_worker(cfg, *args):
    """Pool initializer: Windows workers start with build_search's own defaults, so the test config goes in first."""
    apply_cfg(cfg)
    b.setup_with(*args)


def record(bundle, regs_by_no):
    rng = random.Random(7)
    all_sets = list(itertools.combinations(b.POOL, 4))
    cases = []
    for rname, which, change, full, *more in CASES_SPEC:
        more = more[0] if more else {}
        pool_ids = list(b.POOL if more.get("pool") == "all" else b.OWNED)
        sets = list(itertools.combinations(pool_ids, 4))
        reg = next(x for x in bundle["regions"] if x["name"] == rname)
        encs = reg["encounters"]
        if which is None:
            ei = next(i for i, e in enumerate(encs) if e["kind"] == "camp" and any(m == 0 for m in [0]))
        elif isinstance(which, int):
            ei = which
        else:
            ei = next(i for i, e in enumerate(encs) if e["kind"] == which)
        cfg = {**BASE_CFG, **change}
        cfg["ranks"] = {str(k): v for k, v in cfg["ranks"].items()}
        have = more.get("have", list(b.CURRENT))
        rec = dict(region=reg["region"], enc=ei, cfg=cfg, have=have, pool=pool_ids, runs=[])
        for spread in (False, True):
            apply_cfg(cfg)
            b.setup_with(regs_by_no[reg["region"]], [MON_OBJ[i] for i in encs[ei]["mons"]], encs[ei]["rounds"], cfg["power"], spread, not cfg["harsh"])
            sample = rng.sample(all_sets, 24) + (FORCED if rname == "Sand Cluster" and not change else []) + [tuple(have)]
            scores = [dict(ids=list(s), n=40, res=list(b.score((s, 40))[:2])) for s in sample]
            best = b.score((sample[0], 400))
            scores.append(dict(ids=list(sample[0]), n=400, res=list(best[:2])))
            rows, med = b.explain_rows(sample[-1], 100)
            run = dict(spread=spread, scores=scores, explain=dict(ids=list(sample[-1]), n=100, rows=rows, median=med))
            # Charm sets: 8 random sets of four modelled Charms on random Technique sets, one with every special kind, and an explain
            crng = random.Random(11)
            csets = [tuple(sorted(crng.sample(b.CHARM_MODELLED, 4))) for _ in range(8)] + [(10502, 10513, 10569, 10602)]
            run["cscores"] = [dict(ids=list(t), charms=list(c), n=40, res=list(b.score((t, 40, c))[:2]))
                              for t, c in zip((rng.sample(all_sets, 1)[0] for _ in csets), csets)]
            ct = sample[-1]
            crows, cmed = b.explain_rows(ct, 100, (10502, 10513, 10569, 10602))
            run["cexplain"] = dict(ids=list(ct), charms=[10502, 10513, 10569, 10602], n=100, rows=crows, median=cmed)
            if full:
                with ProcessPoolExecutor(initializer=init_worker, initargs=(cfg, regs_by_no[reg["region"]], [MON_OBJ[i] for i in encs[ei]["mons"]],
                                                                            encs[ei]["rounds"], cfg["power"], spread, not cfg["harsh"])) as pool:
                    pmap = lambda f, it: list(pool.map(f, it, chunksize=8))
                    final = b.rank_sets(pmap, sets, 40, tuple(have))
                    techs = [next(x for x in final if len(set(x[2]) - set(have)) == k)[2] for k in range(3)]
                    techs = list(dict.fromkeys(techs + [final[0][2]]))
                    ranked = b.rank_charms(pmap, techs, b.CHARMS_NOW, b.CHARMS_OWNED)
                run["final"] = [[w, t, list(ids)] for w, t, ids in final]
                run["charm_rank"] = dict(have=list(b.CHARMS_NOW), owned=list(b.CHARMS_OWNED),
                                         techs=[[list(t), [[w, tt, list(c)] for w, tt, c in rows]] for t, rows in ranked.items()])
            rec["runs"].append(run)
        cases.append(rec)
        print("recorded", rname, encs[ei]["kind"], "full" if full else "")
    return cases


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-cases", action="store_true")
    a = ap.parse_args()
    bundle = export(not a.no_cases)
    if not a.no_cases:
        with open(ROOT + "/data/entities/region_requirements.json", encoding="utf-8") as f:
            regs_by_no = {v["region"]: v for v in json.load(f)["regions"].values() if v["map"] == MAP}
        cases = record(bundle, regs_by_no)
        with open(CASES, "w", encoding="utf-8") as f:
            json.dump(cases, f, separators=(",", ":"))
        print("wrote", CASES, round(os.path.getsize(CASES) / 1e6, 2), "MB")
