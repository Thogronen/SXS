"""How far under Rcmd Power can you be and still win the fights in a region? Simulated, not measured. Read-only.

  python scripts\\region_sim.py                        # Sorcerer, Cinder Ridge (map 12) Main regions, 3 scenarios
  python scripts\\region_sim.py --class Fashi --n 400  # Mage, more fights per point
  python scripts\\region_sim.py --region 12 --detail   # one region: every fight, win % at several Power levels
  python scripts\\region_sim.py --csv out.csv
Reuses the combat engine in battle_sim.py. Assumptions: notes\\region_sim.md
"""
import argparse, collections, csv, json, os, random, sys
import msgpack
import battle_sim as bs

ROOT = bs.ROOT
POWER_NOW = 93500          # assumed: today's Power for battle_sim.SHEET (facts B018)
UPPER = bs.setting("CombatRatingSuppressionUpperLimit", 1.0)
MONSTER_KINDS = {5001: "minion", 5011: "roaming minion", 5003: "elite", 5005: "boss", 8600: "camp", 8601: "camp", 8606: "camp"}
SCALED = ("Attack", "Defence", "MaxHp", "Speed")
SCENARIOS = {  # name: (monsters also gain from your shortfall, share of Power that sits in ATK/DEF/HP/SPD)
    "base": (False, 1.0),
    "monsters hit harder": (True, 1.0),
    "stats drop faster": (False, 0.7),
}

# ---------------------------------------------------------------- power-gap penalty
_bands = collections.defaultdict(list)
for _lv, _lim, _a, _b in bs.q("select Level, RangeLimit, ParameterA, ParameterB from TbFightCombatRatingSuppressionInfo"):
    _bands[_lv].append((_lim, _a, _b))

def suppression(x, level):
    """s for x = (your Power - Rcmd) / Rcmd. Assumed: RangeLimit is the lower edge of its band."""
    rows = sorted(_bands[level])
    a, b = rows[0][1:]
    for lim, pa, pb in rows:
        if x >= lim:
            a, b = pa, pb
    return min(a * x + b, UPPER)

GAP = [1.0, 1.0]           # damage multiplier for [your side, monsters], set per fight
_hit = bs.hit_damage

def _gapped(a, d, *args, **kw):
    n, block = _hit(a, d, *args, **kw)
    return n * GAP[0 if a.player else 1], block

bs.hit_damage = _gapped

# ---------------------------------------------------------------- regions and their fights
def load_curves(ids):
    want = {str(i) for i in ids}
    with open(ROOT + "/data/level_props.csv", encoding="utf-8") as f:
        next(f)
        for line in f:
            cid, lv, prop, raw, _ = line.rstrip("\n").split(",")
            if cid in want:
                bs.CURVES.setdefault((int(cid), int(lv)), {})[prop] = int(raw)

def regions(map_id):
    with open(ROOT + "/data/entities/region_requirements.json", encoding="utf-8") as f:
        rows = json.load(f)["regions"].values()
    return sorted((r for r in rows if r["map"] == map_id and r["tag"] == "Main"), key=lambda r: r["region"])

def placements(map_id):
    """{region: Counter{(kind, stage id): placements}} - same cell lookup as entity_regions.py."""
    with open(ROOT + "/work/cfg/unlock/%d.g.bin" % map_id, "rb") as f:
        u = msgpack.Unpacker(raw=False, strict_map_key=False)
        u.feed(f.read())
        d = next(u)[1]
    cells = {}
    for reg, (inner, border) in d.items():
        for x, y in border:
            cells.setdefault((x, y), int(reg))
    for reg, (inner, border) in d.items():
        for x, y in inner:
            cells[(x, y)] = int(reg)
    out = collections.defaultdict(collections.Counter)
    with open(ROOT + "/data/entities/map_instances.jsonl", encoding="utf-8") as f:
        for line in f:
            p = json.loads(line)
            if p["map"] != map_id or p["class"] not in MONSTER_KINDS:
                continue
            st = p["comps"].get("LoStageBehStageComponent")
            reg = cells.get(tuple(p["pos"]))
            if reg is not None and st and st[0]:
                out[reg][(MONSTER_KINDS[p["class"]], st[0][0])] += 1
    return out

_cache = {}
def monster(mid, group, level, subrank):
    """battle_sim.monster, but at the region's Rank instead of yours."""
    key = (mid, group, level, subrank)
    if key not in _cache:
        g = bs.q("select ActiveSkills, PropCfg from TbMonsterGroupInfo where MonsterId=? and GroupNo=?", mid, group)[0]
        cfg = json.loads(g[1])
        lp = bs.q("select LevelPropID from TbRolePropGroupInfo where ID=? and SubRank=?", cfg["PropGroupId"], subrank)[0][0]
        if (lp, level) not in bs.CURVES:
            load_curves([lp])
        stats = {p: v * cfg["PropFactors"].get(p, 0) / 10000 for p, v in bs.curve(lp, level).items()}
        stats["RankScale"] = bs.rank_scale(subrank)
        skills = []
        for sid in json.loads(g[0]):
            c, cd = bs.coef(sid)
            el, known = bs.skill_element(sid), bool(c and c[0][0] > 0)
            if known or el:
                skills.append(dict(id=sid, el=el or "None", hits=c[:1] if known else [(.5, 0)], area=1, falloff=0, cd=cd, ctrl=0))
        _cache[key] = (stats, skills or [dict(bs.FALLBACK, hits=[(.5, 0)])],
                       bs.q("select Memo_en from TbMonsterInfo where Id=?", mid)[0][0])
    return _cache[key]

def fight(stage_id, region):
    waves, group, rounds = bs.q("select WaveMonsterIds, MonsterGroupNo, MaxRound from TbStageInfo where Id=?", stage_id)[0]
    mons = [monster(m, group, region["level"], region["subrank"]) for w in json.loads(waves) for m in w]
    return dict(stage=stage_id, mons=mons, rounds=rounds or 30)

# ---------------------------------------------------------------- you
def player_level(region):
    """Lowest level that can enter; regions with no gate: region level - 4, the usual gap on this map."""
    return region["limit_level"] or region["level"] - 4

def player_stats(cls, level, power, share):
    stats, _ = bs.character(cls)
    stats.update(bs.curve(3, level))           # level base constants (BaseElementAdd and friends)
    k = max(.05, 1 + (power / POWER_NOW - 1) / share)
    for p in SCALED:
        stats[p] *= k
    return stats

def win_rate(cls, region, f, power, scenario, n, level=None):
    mirrored, share = SCENARIOS[scenario]
    level = level or player_level(region)
    rec = region["recommended_cr"]
    s = suppression((power - rec) / rec, region["level"])
    you = 1 + s if s > 0 else 1 / (1 - s)
    GAP[0], GAP[1] = you, (1 / you if mirrored and s < 0 else 1.0)
    stats = player_stats(cls, level, power, share)
    wins = 0
    for i in range(n):
        rng = random.Random(1000 + i)
        me = bs.Unit(stats, bs.LOADOUT[cls], level, 0, True, bs.PROCS[cls])
        them = [bs.Unit(st, sk, region["level"], 1, False) for st, sk, _ in f["mons"]]
        bs.run([me] + them, False, rng, f["rounds"])
        wins += me.hp > 0 and all(u.hp <= 0 for u in them)
    GAP[0] = GAP[1] = 1.0
    return wins / n

def lowest_power(cls, region, f, scenario, target, n):
    """Smallest Power / Rcmd that still wins `target` of the fights (bisection, about 1% precise)."""
    rec = region["recommended_cr"]
    lo, hi = .1, 3.0
    if win_rate(cls, region, f, rec * hi, scenario, n) < target:
        return None
    for _ in range(9):
        mid = (lo + hi) / 2
        if win_rate(cls, region, f, rec * mid, scenario, n) >= target:
            hi = mid
        else:
            lo = mid
    return hi

def label(f):
    c = collections.Counter(m[2] for m in f["mons"])
    return ", ".join("%dx %s" % (v, k) for k, v in c.items())

def pct(v):
    return ">300%" if v is None else "<=11%" if v < .11 else "%d%%" % round(100 * v)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--class", dest="cls", default="Shushi", choices=list(bs.CLASSES))
    ap.add_argument("--map", type=int, default=12)
    ap.add_argument("--region", type=int)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--detail", action="store_true")
    ap.add_argument("--csv")
    a = ap.parse_args()
    place = placements(a.map)
    rows = []
    print("%s, map %d. Lowest Power (%% of Rcmd) that still wins, by scenario. %d fights per point." % (bs.CLASSES[a.cls], a.map, a.n))
    for r in regions(a.map):
        if a.region is not None and r["region"] != a.region:
            continue
        if not r["recommended_cr"]:
            print("\n%s: no Rcmd Power in the tables, skipped" % r["name"])
            continue
        fights = {}
        for (kind, sid), count in sorted(place[r["region"]].items()):
            fights[(kind, sid)] = dict(fight(sid, r), kind=kind, count=count)
        if not fights:
            print("\n%s: no monsters placed, skipped" % r["name"])
            continue
        print("\n%s (monster level %d %s, you level %d, Rcmd %s)" % (
            r["name"], r["level"], r["subrank"], player_level(r), format(r["recommended_cr"], ",")))
        if a.detail:
            for f in fights.values():
                print("  %-14s stage %d x%d, %d rounds: %s" % (f["kind"], f["stage"], f["count"], f["rounds"], label(f)))
                print("     win %% at Power/Rcmd: " + "  ".join("%d%%:%3.0f" % (100 * m, 100 * win_rate(
                    a.cls, r, f, r["recommended_cr"] * m, "base", a.n)) for m in (.5, .6, .7, .8, .9, 1.0, 1.15)))
        for scen in SCENARIOS:
            # the region needs every fight, so its limit is its hardest fight
            res = {}
            for target in (.5, .9):
                best = (0.0, None)
                for k, f in sorted(fights.items(), key=lambda kv: kv[0][0] not in ("boss", "elite")):
                    if best[1] and win_rate(a.cls, r, f, r["recommended_cr"] * best[0], scen, a.n) >= target:
                        continue                     # already passes where the hardest one so far does
                    v = lowest_power(a.cls, r, f, scen, target, a.n)
                    if best[1] is None or v is None or v > best[0]:
                        best = (v, k)
                    if v is None:
                        break
                res[target] = best
            worst = fights[res[.9][1]]
            print("  %-20s 50%% wins: %-6s 90%% wins: %-6s hardest: %s (%s)" % (
                scen, pct(res[.5][0]), pct(res[.9][0]), worst["kind"], label(worst)))
            rows.append(dict(region=r["region"], name=r["name"], rcmd=r["recommended_cr"], scenario=scen,
                             win50=res[.5][0], win90=res[.9][0], hardest_stage=worst["stage"]))
    if a.csv and rows:
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
