"""Fast sim of the first fight met in every region (and the toughest one) for a day-1 free-to-play Mage.

  python scripts\\entrance_sim.py              # prints the tables (--out FILE to save them)
  python scripts\\entrance_sim.py --seeds 60

Read-only. Uses battle_sim's model through module globals; battle_sim.py is not edited.
All account numbers below are assumptions (see notes\\entrance_fights.md).
"""
import argparse, json, math, random, sqlite3
import msgpack
import battle_sim as B
import rating as R        # for the S-rank gear switch

ROOT = B.ROOT

# ---------------------------------------------------------------- curves not loaded by battle_sim
def load_curves(ids):
    wanted = {str(i) for i in ids}
    with open(ROOT + "/data/level_props.csv", encoding="utf-8") as f:
        next(f)
        for line in f:
            cid, lv, prop, raw, _ = line.rstrip("\n").split(",")
            if cid in wanted:
                B.CURVES.setdefault((int(cid), int(lv)), {})[prop] = int(raw)

load_curves([1, 3, 50, 3061, 1801, 1000, 1001, 1003, 1004, 1050, 1051, 1053, 1054, 1100, 1200,
             1210, 1211, 1212, 1213, 2010, 2051]
            + [r[0] for r in B.q("select distinct LevelPropID from TbRolePropGroupInfo where SubRank in "
                                 "('Norank','Blackiron1','Blackiron2','Blackiron3','Bronze1','Bronze2','Bronze3')")])

# ---------------------------------------------------------------- the day-1 account (assumed)
def interp(points, x):
    if x <= points[0][0]:
        return points[0][1]
    for (a, va), (b, vb) in zip(points, points[1:]):
        if x <= b:
            return va + (vb - va) * (x - a) / (b - a)
    return points[-1][1]

GEAR_UP = [(1, 0), (9, 3), (12, 6), (15, 8), (20, 11), (21, 12), (27, 16), (30, 18), (40, 25)]
SLOT = [(1, 1), (9, 3), (12, 6), (15, 8), (20, 11), (21, 12), (27, 15), (40, 20)]
CLASS_LV = [(1, 1), (12, 3), (15, 5), (20, 6), (27, 8), (40, 10)]

S_RANK = R.S_RANK_GEAR_DUNGEON                     # --s-rank: Orange gear instead of the Blue/Purple average
STARTER_GEAR = (20500, 22000, 22500, 23000)        # white, item level 3
ROUTE_GEAR = (20504, 22004, 22504, 23004)          # Verdantglade chest set
# quality: (main/secondary bonus, number of extra lines, line roll as a share of curve 1100)  TbEquipRankInfo
QUALITY = {"White": (0, 0, 0), "Blue": (.10, 1.5, .8), "Purple": (.25, 3, .9), "Orange": (.42, 4, .975)}
# your gear on the level 45 sheet: id, quality, item level, upgrade, secondary (None = average)
MY_GEAR = [(20523, "Orange", 40, 43, "Attack"), (22022, "Purple", 41, 40, "MaxHp"),
           (22521, "Blue", 41, 40, "ElementResistance"), (23018, "Purple", 43, 40, None)]
AFFINITY = {"Killian": 20, "Hermes": 20, "Qin": 20, "Akane": 17, "Karlos": 2, "Chief": 1}
MY_RELICS = {"Attack": 372, "Defence": 241, "MaxHp": 1000, "Speed": 156}    # rating_equip_relic.md section 9
DAY1_PARTNERS = ("Killian", "Hermes", "Qin", "Akane")
DAY1_AFFINITY = [(10, 2), (20, 5), (27, 8), (40, 12)]
FOUR = ("Attack", "Defence", "MaxHp", "Speed")

def raw(cid, lv, prop):
    return B.CURVES.get((cid, lv), {}).get(prop, 0)

def piece(cid, quality, ilv, up, sec=None):
    """One gear piece: main and secondary stat, then the expected value of its extra lines."""
    main, mc, sc, types, weights, item_type = B.q(
        "select e.MainPropType, e.MainPropId, e.SecPropId, e.SecPropTypes, e.SecPropWeights, i.ItemType "
        "from TbEquipInfo e join TbItemInfo i on i.ClassId=e.ClassId where e.ClassId=?", cid)[0]
    names = [quality] if isinstance(quality, str) else quality
    bonus, lines, roll = (sum(QUALITY[q][k] for q in names) / len(names) for k in range(3))
    types, weights = json.loads(types), json.loads(weights)
    secs = [(sec, 1)] if sec else [(t, w / sum(weights)) for t, w in zip(types, weights)]
    out = {}
    for cur, p, share in [(mc, main, 1)] + [(sc, p, sh) for p, sh in secs]:
        B.add(out, {p: B.scaled(p, raw(cur, ilv, p) * (1 + raw(1200, up, p) / 10000) * (1 + bonus) * share)})
    if lines:                       # extra lines: every listed type assumed equally likely
        pool = json.loads(B.q("select OtherPropTypes from TbEquipTypeInfo where ItemType=?", item_type)[0][0])
        for p in pool:
            B.add(out, {p: B.scaled(p, raw(1100, ilv, p)) * lines * roll / len(pool)})
    return out

def gear_stats(level, up):
    """Four pieces (the base Mage has no second-hand slot)."""
    blue = 0 if level < 12 else 2 if level < 15 else 4
    quality = "Orange" if S_RANK else ("Blue", "Purple")
    out = {}
    for i in range(4):
        if i < blue:
            B.add(out, piece(ROUTE_GEAR[i], quality, min(40, level), up))
        else:
            B.add(out, piece(STARTER_GEAR[i], "White", 3, up))
    return out

def resonance(ups):
    out = {}
    for count, lv, effect in B.q("select EquipCount, EquipLevel, Effect from TbEquipResonanceInfo"):
        if sum(u >= lv for u in ups) >= count:
            B.add(out, {p: B.scaled(p, v) for p, v in json.loads(effect).items()})
    return out

def build(level, subrank_idx, class_level, gear, ups, affinity, relics):
    """Sheet stats (no Charms) from parts. Returns (stats, {part: {stat: value}})."""
    B.LEVEL, B.SUBRANK_IDX, B.CLASS1_LEVEL = level, subrank_idx, class_level
    base = B.base_stats()
    part, _ = B.class_part("Fashi")
    sources = {"level, rank, class": part, "gear": gear, "resonance": resonance(ups), "companions": {}, "relics": relics}
    for name, lv in affinity.items():
        B.add(sources["companions"], B.COMP.partner_stats(name, lv))
    s = dict(B.curve(3, level))
    s.update({k: v for k, v in B.curve(50, subrank_idx).items() if not k.startswith("Base")})
    shown = {}
    for name, src in sources.items():
        got = {}
        for p, v in src.items():
            if p.startswith("Base") and p.endswith("Percent") and p[4:-7] in FOUR:
                B.add(got, {p[4:-7]: base["Base" + p[4:-7]] * v})
            elif not p.startswith("Base"):
                B.add(got, {p: v})
        shown[name] = got
        B.add(s, got)
    return s, shown

def real_build():
    """Your level 45 account built the same way, on your real gear."""
    gear = {}
    for cid, q, ilv, up, sec in MY_GEAR:
        B.add(gear, piece(cid, q, ilv, up, sec))
    return build(45, 5, 20, gear, [g[3] for g in MY_GEAR], AFFINITY, MY_RELICS)

_ratio = {}
def residual(level):
    """Real sheet / built sheet at 45, scaled linearly with level (assumed)."""
    if not _ratio:
        s, _ = real_build()
        _ratio.update({p: B.SHEET[p] / s[p] for p in FOUR})
    return {p: 1 + (r - 1) * level / 45 for p, r in _ratio.items()}

STARTER = [(10000, "Water", {}), (10028, "Fire", dict(area=3)), (10035, "Water", {})]  # guide reward 13
PULLED = [(10072, "Fire", dict(hits=3, area=3, each=True)), (10020, "None", dict(heal=("MaxHp", 10020)))]

def start_rank(sid):
    quality = B.q("select quality from items where id=?", sid)[0][0]
    return B.q("select min(Rank) from TbSkillRankInfo where Quality=?", quality)[0][0]

def account(level, pulls=False, up=None, slot=None, rank=None, resid=False):
    """Sets battle_sim's globals for this level and returns (stats, loadout)."""
    lv = int(level)
    idx = 1 if lv < 10 else 2 if lv < 20 else 3 if lv < 30 else 4
    B.SKILL_LEVEL = int(slot if slot is not None else interp(SLOT, lv))
    bonus = rank if rank is not None else 0 if lv < 20 else 1 if lv < 27 else 2
    up = int(up if up is not None else interp(GEAR_UP, lv))
    friends = {n: int(interp(DAY1_AFFINITY, lv)) for n in DAY1_PARTNERS} if lv >= 10 else {}
    s, _ = build(lv, idx, int(interp(CLASS_LV, lv)), gear_stats(lv, up), [up] * 4, friends, {})
    if resid:
        for p, k in residual(lv).items():
            s[p] *= k
        B.LEVEL, B.SUBRANK_IDX = lv, idx
        B.CLASS1_LEVEL = int(interp(CLASS_LV, lv))
    # Elemental Mystery charm (guide reward, Blue): level curve x rank factor
    B.add(s, {"ElementMaster": raw(1801, B.SKILL_LEVEL, "ElementMaster") * raw(2051, 1 + bonus, "ElementMaster") / 10000})
    loadout = []
    for sid, el, extra in STARTER + (PULLED if pulls else []):
        kw = dict(extra)
        hits = kw.pop("hits", 1)
        B.SKILL_RANK = start_rank(sid) + bonus          # a skill's lowest rank follows its quality
        sk = B.sk(sid, el, hits=hits, **kw)
        if "heal" in sk:                                # fix the heal now, at this skill's rank
            c = json.loads(B.q("select PropFactors from TbEntityProp where EntityId="
                               "(select EcEntityId from TbSkillInfo where ClassId=?)", sid)[0][0])
            rk = B.CURVES[(2010, B.SKILL_RANK)]
            sk["_heal"] = (c["SkillCureByHp"] / 10000 * rk["SkillCureByHp"] / 10000,
                           B.CURVES[(1801, B.SKILL_LEVEL)]["SkillFixedCure"] * rk["SkillFixedCure"] / 10000
                           * c["SkillFixedCure"] / 10000)
        loadout.append(sk)
    return s, loadout

# ---------------------------------------------------------------- monsters and fights
STAGE = {}
def stage(sid, level, subrank):
    """(waves of (monster, level), round limit)."""
    key = (sid, level, subrank)
    if key not in STAGE:
        waves, group, rounds, add = B.q("select WaveMonsterIds, MonsterGroupNo, MaxRound, MonsterLevelAdd "
                                        "from TbStageInfo where Id=?", sid)[0]
        B.SUBRANK = subrank
        lv = max(1, level + (add or 0))
        STAGE[key] = ([[(B.monster(m, group, lv), lv) for m in w] for w in json.loads(waves)], rounds)
    return STAGE[key]

def fight(acc, level, sid, mlevel, subrank, n, mult=1.0):
    """(win rate, average share of enemy HP removed)."""
    waves, rounds = stage(sid, mlevel, subrank)
    stats, loadout = acc
    if mult != 1:
        stats = dict(stats, **{p: stats[p] * mult for p in ("Attack", "Defence", "MaxHp")})
    total = sum(m["stats"]["MaxHp"] for w in waves for m, _ in w)
    wins = share = 0.0
    for i in range(n):
        rng = random.Random(1000 + i)
        me = B.Unit(stats, loadout, level, 0, True, {})
        left, dealt, cleared = rounds, 0.0, True
        for wave in waves:                                   # HP and cooldowns carry over between waves
            them = B.foes(wave)
            for u in them:
                u.t = me.t - me.interval + u.interval
            before = me.t
            B.run([me] + them, False, rng, left)
            left -= round((me.t - before) / me.interval)
            dealt += sum(u.max - max(0, u.hp) for u in them)
            if me.hp <= 0 or any(u.hp > 0 for u in them):
                cleared = False
                break
        wins += cleared
        share += dealt / total
    return wins / n, share / n

def needed(acc, level, fargs, n):
    """Smallest ATK+DEF+HP multiplier winning half the fights (None: over 4x)."""
    if fight(acc, level, *fargs, n, 4.0)[0] < .5:
        return None
    lo, hi = 1.0, 4.0
    for _ in range(8):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if fight(acc, level, *fargs, n, mid)[0] >= .5 else (mid, hi)
    return hi

def first_level(level, fargs, n, pulls, resid=False):
    for lv in range(level + (0 if pulls or resid else 1), 41):
        if fight(account(lv, pulls, resid=resid), lv, *fargs, n)[0] >= .5:
            return lv
    return None

def first_gear(level, fargs, n):
    up0 = int(interp(GEAR_UP, level))
    if fight(account(level, up=40), level, *fargs, n)[0] < .5:
        return None
    for up in range(up0 + 1, 41):
        if fight(account(level, up=up), level, *fargs, n)[0] >= .5:
            return up

_pick = B.pick
def one_skill_monsters(u, enemies, allies=()):
    got = _pick(u, enemies, allies)
    return got if u.player else got[:1]

def sensitivity(rows, n):
    """rows = (player level, fight args) for every entrance. Wins (>= 50%) under one changed assumption."""
    global S_RANK
    def count(extra=1.0, mon_one=False, rank=None, resid=False, s_rank=S_RANK):
        global S_RANK
        keep, S_RANK = S_RANK, s_rank
        B.pick = one_skill_monsters if mon_one else _pick
        wins = sum(fight(account(lv, rank=rank, resid=resid), lv, *f, n, extra)[0] >= .5 for lv, f in rows)
        B.pick, S_RANK = _pick, keep
        return wins
    out = ["| Assumption changed | Entrance fights won (of %d) |" % len(rows), "|---|---|",
           "| none | %d |" % count(), "| level 45 residual, scaled to level | %d |" % count(resid=True),
           "| Orange gear (S-rank switch) | %d |" % count(s_rank=True),
           "| monsters cast only one skill a turn | %d |" % count(mon_one=True),
           "| ATK, DEF, HP +25%% | %d |" % count(extra=1.25), "| ATK, DEF, HP +50%% | %d |" % count(extra=1.5),
           "| skill ranks +3 above each skill's lowest | %d |" % count(rank=3)]
    return out

def calibration():
    s, shown = real_build()
    lines = ["| Part (level 45, your real gear) | ATK | DEF | HP | SPD |", "|---|---|---|---|---|"]
    row = lambda name, d: "| %s | %s |" % (name, " | ".join("%.0f" % d.get(p, 0) for p in FOUR))
    lines += [row(k, v) for k, v in shown.items()]
    lines += [row("**built total**", s), row("**real sheet** (`battle_sim.SHEET`)", B.SHEET),
              "| built / real | %s |" % " | ".join("%.0f%%" % (100 * s[p] / B.SHEET[p]) for p in FOUR)]
    return lines

# ---------------------------------------------------------------- map placements
PATH_CLASSES = {5001: "minion", 5002: "minion", 5003: "elite", 5004: "elite", 5005: "boss", 5006: "boss",
                8600: "camp", 8601: "camp", 8602: "camp", 8606: "camp"}
EXTRA_CLASSES = {5013: "chest mob", 5014: "chest mob", 5015: "chest mob", 6026: "story rift",
                 6320: "cave", 6321: "cave"}

def cells(mid):
    u = msgpack.Unpacker(raw=False, strict_map_key=False)
    u.feed(open(ROOT + "/work/cfg/unlock/%d.g.bin" % mid, "rb").read())
    d = next(u)[1]
    cm = {}
    for reg, (inner, border) in d.items():
        for x, y in border:
            cm.setdefault((x, y), int(reg))
    for reg, (inner, border) in d.items():
        for x, y in inner:
            cm[(x, y)] = int(reg)
    return cm

def placements():
    cm = {m: cells(m) for m in (10, 11, 12)}
    out = {}
    with open(ROOT + "/data/entities/map_instances.jsonl", encoding="utf-8") as f:
        for line in f:
            p = json.loads(line)
            m, c = p["map"], p["class"]
            if m not in cm or (c not in PATH_CLASSES and c not in EXTRA_CLASSES):
                continue
            s = p["comps"].get("LoStageBehStageComponent")
            pos = tuple(p["pos"]) if p.get("pos") else None
            if not s or not s[0] or pos not in cm[m]:
                continue
            out.setdefault((m, cm[m][pos]), []).append((p["inst"], c, pos, s[0][0]))
    return cm, out

def player_level(m, r):
    """Level on entering the region (notes\\day1_plan.md 1c; later blocks assumed)."""
    if m == 10:
        return [1, 3, 5, 7, 9][r]
    if m == 11:
        for last, lv in ((5, 9), (11, 12), (19, 15), (26, 20), (28, 22), (31, 24), (37, 26), (41, 27),
                         (49, 30), (55, 36), (69, 37)):
            if r <= last:
                return lv
        return 40
    return 40

def regions():
    db = sqlite3.connect("file:%s/data/sxs.db?mode=ro" % ROOT.replace("\\", "/"), uri=True)
    out = []
    for m, r, lv, sr, adj, tag, lim in db.execute(
            "select ClassId, Region, Level, SubRank, AdjacentRegions, RegionTag, LimitLevel from TbMapRegionInfo "
            "where ClassId in (10,11,12) order by ClassId, Region"):
        out.append(dict(map=m, r=r, level=lv, sub=sr, adj=json.loads(adj), tag=tag, limit=lim))
    return out

def name_of():
    import csv
    with open(ROOT + "/data/entities/region_requirements.csv", encoding="utf-8-sig") as f:
        return {(int(x["map"]), int(x["region"])): x["name"] for x in csv.DictReader(f)}

def previous(reg, byid):
    low = [a for a in reg["adj"] if a < reg["r"]]
    main = [a for a in low if byid[(reg["map"], a)]["tag"] == "Main"]
    return max(main or low) if low else None

def entrance_of(reg, byid, cm, items):
    prev = previous(reg, byid)
    m = reg["map"]
    if prev is None:      # arrival region: start from the far side of the exit
        nxt = [c for c, v in cm[m].items() if v in reg["adj"]]
        return max(items, key=lambda p: min(math.dist(p[2], c) for c in nxt))
    border = [c for c, v in cm[m].items() if v == prev]
    return min(items, key=lambda p: (min(math.dist(p[2], c) for c in border), p[0]))

# ---------------------------------------------------------------- report
def describe(sid, mlevel, sub):
    waves, _ = stage(sid, mlevel, sub)
    n = [len(w) for w in waves]
    return "%s" % "+".join(map(str, n))

def fix_text(level, fargs, n):
    base = account(level)
    k = needed(base, level, fargs, n)
    out = ["x%.2f" % k if k else ">x4"]
    out.append("%d%%" % round(100 * fight(account(level, resid=True), level, *fargs, n)[0]))
    w = fight(account(level, pulls=True), level, *fargs, n)[0]
    out.append("%d%%" % round(100 * w))
    g = first_gear(level, fargs, n)
    out.append("+%d" % g if g else "no")
    lv = first_level(level, fargs, n, False)
    out.append(str(lv) if lv else ">40")
    lv = first_level(level, fargs, n, True)
    out.append(str(lv) if lv else ">40")
    lv = first_level(level, fargs, n, False, True)
    out.append(str(lv) if lv else ">40")
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=40)
    ap.add_argument("--s-rank", action="store_true", help="gear dungeon cleared at S: Orange gear")
    ap.add_argument("--out", default=None, help="also write the tables to this file")
    a = ap.parse_args()
    n = a.seeds
    global S_RANK
    S_RANK = S_RANK or a.s_rank
    print("\n".join(calibration()))
    cm, place = placements()
    regs = regions()
    byid = {(x["map"], x["r"]): x for x in regs}
    names = name_of()
    lines, losses, entrances = [], [], []
    lines.append("| Region | Tag | Reg lv | You | Entrance fight (monsters) | Win | Win+res | Toughest fight | Win | Win+res |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for reg in regs:
        m, r = reg["map"], reg["r"]
        if (m == 12 and (reg["level"] > 46 or reg["tag"] != "Main")) or (m == 11 and reg["level"] >= 70):
            continue
        items = place.get((m, r), [])
        path = [p for p in items if p[1] in PATH_CLASSES]
        label = "%d:%d %s" % (m, r, names.get((m, r), ""))
        lv = max(player_level(m, r), reg["limit"])
        if not items:
            lines.append("| %s | %s | %d | %d | none | - | - | - | - | - |" % (label, reg["tag"], reg["level"], lv))
            continue
        res, res2 = {}, {}
        for p in items:
            if p[3] not in res:
                res[p[3]] = (fight(account(lv), lv, p[3], reg["level"], reg["sub"], n), p)
                res2[p[3]] = fight(account(lv, resid=True), lv, p[3], reg["level"], reg["sub"], n)[0]
        ent = entrance_of(reg, byid, cm, path) if path else None
        hard_id = min(res, key=lambda s: res[s][0])
        hard, hp = res[hard_id]
        kind = lambda c: PATH_CLASSES.get(c) or EXTRA_CLASSES[c]
        cell = lambda p: "%s %d (%s)" % (kind(p[1]), p[3], describe(p[3], reg["level"], reg["sub"]))
        ew = res[ent[3]][0][0] if ent else None
        if ent:
            entrances.append((lv, (ent[3], reg["level"], reg["sub"])))
        lines.append("| %s | %s | %d | %d | %s | %s | %s | %s | %d%% | %d%% |" % (
            label, reg["tag"], reg["level"], lv, cell(ent) if ent else "none",
            "%d%%" % round(100 * ew) if ent else "-", "%d%%" % round(100 * res2[ent[3]]) if ent else "-",
            cell(hp), round(100 * hard[0]), round(100 * res2[hard_id])))
        for which, sid, w in (("entrance", ent[3] if ent else None, ew), ("toughest", hard_id, hard[0])):
            if sid and w < .5 and not (which == "toughest" and ent and sid == ent[3] and ew < .5):
                losses.append((m, r, label, reg["tag"], which, lv, (sid, reg["level"], reg["sub"])))
        print(lines[-1], flush=True)
    lines.append("")
    lines.append("### Losses (win under 50%)")
    lines.append("")
    lines.append("| Region | Fight | You | ATK+DEF+HP needed | Win now with residual | Win now with 2 pulled skills | "
                 "Gear upgrade alone | Player level, starter kit | Player level, with pulls | Player level, with residual |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for m, r, label, tag, which, lv, fargs in losses:
        row = "| %s | %s %d | %d | %s |" % (label, which, fargs[0], lv, " | ".join(fix_text(lv, fargs, n)))
        lines.append(row)
        print(row, flush=True)
    lines += ["", "### Sensitivity", ""] + sensitivity(entrances, n)
    print("\n".join(lines[-10:]))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

if __name__ == "__main__":
    main()
