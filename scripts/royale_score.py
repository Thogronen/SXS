r"""Score the arena simulator against recorded Battle Royale rounds. Reads files only.

  python scripts\royale_score.py                          today's (newest day's) royale recordings
  python scripts\royale_score.py captures\a.pcapng ...    these recordings
    --exe PATH     another royale.exe (default: the release build)
    --seeds N      simulated fights per round for the damage table (default 40; 0 skips it)
    --no-moves     winners only

Prints: picked v real winner per round, how often the engine takes the recorded square / aim / walk, the worst
monsters and Techniques, and damage recorded v simulated. Details are left in captures\arena_check\score_rows.pkl.
No player or account data is read or printed.
"""
import argparse, collections, concurrent.futures as cf, glob, json, os, pickle, re, struct, subprocess, sys, tempfile, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import sxs_decode as D
import live_tail as LT

FIGHT, RESULT = "PlayerBattleRoyaleFightCreateMsg", "PlayerBattleRoyaleRoundResultMsg"
ENTS, STEPS = "FightEntityListMsg", "FightEntityRoundMsg"
NOT_CASTS = (11150, 11280, 15610, 60461, 60460, 60150)     # skill entities that are effects, not a unit's Technique


def fix_decoder():
    """Enums outside the schema read as numbers; byte[] fields."""
    plain = D.read_type

    def rt(r, t, depth=0):
        if t.strip() == "byte[]":
            c = r.take(1)[0]
            if c == 0xC0:
                return None
            n = {0xC4: 1, 0xC5: 2, 0xC6: 4}[c]
            return bytes(r.take(int.from_bytes(r.take(n), "big")))
        if "." in t and "<" not in t and not t.endswith(".DataKey") and t.split(".")[-1] not in D.SC.fields:
            return r.num()
        return plain(r, t, depth)
    D.read_type = rt


def rounds_of(path):
    got = []

    def apply(self, t, kind, body):
        if len(body) > 2:
            name = D.SC.ops.get(struct.unpack("<H", body[:2])[0])
            if name in (FIGHT, RESULT, ENTS, STEPS):
                got.append((t, name, bytes(body)))
    LT.Stream.apply = apply
    LT.Tail(set()).poll(path)
    got.sort(key=lambda x: x[0])
    out, cur, open_ = [], None, {}
    for t, name, body in got:
        v = D.decode_record(body)[1]
        if name == FIGHT:
            team = dict(v["FightMonsterInfo"])
            cur = dict(t=t, round=v["Round"], teams=(team[0], team[127]), buffs=",".join(map(str, v["BuffIds"])),
                       ents=[], steps=[], win=None)
            out.append(cur)
            open_[v["Round"]] = cur
        elif name == RESULT:
            f = open_.pop(v["Round"], None)
            if f:
                f["win"] = 0 if v["WinFaction"] == 0 else 1     # nothing else is read: the rest holds player ids
            cur = None
        elif cur is not None and name == ENTS:
            cur["ents"] += v["EntityList"]
        elif cur is not None and name == STEPS:
            cur["steps"] += v["StepList"]
    return out


class Sim:
    def __init__(self, exe, root=None):
        self.exe, self.root = exe, root or ROOT      # root: the folder whose data\royale.json is simulated
        self.data = json.load(open(os.path.join(self.root, "data", "royale.json"), encoding="utf8"))
        self.mon = self.data["monsters"]

    def run(self, f, *more):
        args = [self.exe, str(f["teams"][0]), str(f["teams"][1]), *map(str, more)]
        if f["buffs"]:
            args += ["--buffs", f["buffs"]]
        p = subprocess.run(args, cwd=self.root, capture_output=True, text=True, encoding="utf8", errors="replace")
        if p.returncode:
            raise RuntimeError(p.stderr[-400:])
        return p.stdout

    def name(self, mid):
        m = self.mon.get(str(mid))
        return m["name"] if m else "monster %s" % mid

    def side(self, group):
        c = collections.Counter(self.name(x[0]) for x in self.data["groups"][str(group)])
        return ", ".join("%d %s" % (n, k) for k, n in c.items())

    def odds(self, f):
        return [float(x) for x in re.findall(r"wins\s+([\d.]+)%", self.run(f, 2000))]


def events(f):
    """The round's records, in order, as short tuples."""
    out = []
    for s in f["steps"]:
        cls, v = D.decode_record(s["Data"])
        if cls == "FightRoundNewModification":
            out.append(("R", v["GlobalRound"]))
        elif cls == "FightPersonalRoundNewModification":
            out.append(("T", v["k0"][1]))
        elif cls == "FightRoundRemoveDataModification":
            out.append(("X", v["RoundEntityId"][1]))
        elif cls == "FightEntityAddMsg":
            e = v["Entity"]
            c = dict(e["comps"])
            if "FightRoleMonsterComponent" in c:
                out.append(("U", e["id"][1], e["class"], c["GridTransformComponent"]["MyPos"], c["FightRoleFightComponent"]["Faction"]))
            if "FightSkillComponent" in c:
                out.append(("K", e["id"][1], e["class"], c["FightSkillComponent"], c.get("GridTransformComponent", {}).get("MyPos")))
            if "FightDamageComponent" in c:
                d = c["FightDamageComponent"]
                out.append(("D", d["SkillId"][1], d["TargetId"][1], d["DamageResult"]))
    return out


def skill_of(sim, mid, item, cl):
    """The monster's Technique that this skill entity is a cast of, or None."""
    m = sim.mon.get(str(mid))
    sk = m and item and next((s for s in m["skills"] if s["id"] == item), None)
    if sk and (cl == sk["ec"] or cl in [a["skill"]["ec"] for a in sk.get("alts", [])]):
        return sk


def variant(sim, mid, item, cl):
    """A Technique that turned into another (Filthy Water Bolt into Cannon): the one actually cast, if the unit has it."""
    sk = skill_of(sim, mid, item, cl)
    if sk and cl != sk["ec"]:
        return next((s for s in sim.mon[str(mid)]["skills"] if s["ec"] == cl), sk)
    return sk


def decisions(sim, f, ev):
    """Every recorded attack and walk on its recorded board, with what the engine would choose there."""
    pos, mid, side, lines, meta = {}, {}, {}, [], []
    for e in f["ents"]:
        c = dict(e["comps"])
        if "FightRoleMonsterComponent" in c:
            k = e["id"][1]
            p = c["GridTransformComponent"]["MyPos"]
            pos[k], mid[k], side[k] = (p["X"], p["Y"]), e["class"], c["FightRoleFightComponent"]["Faction"]
            lines.append("U %d %d %d %d %d" % (k, e["class"], *pos[k], side[k]))
    if not pos:
        return []
    dead, taken, used, walked = set(), collections.Counter(), collections.Counter(), {}
    hits = collections.defaultdict(list)
    acts = collections.defaultdict(list)          # unit -> (index, square it stood on when it acted)
    every = {x[1]: x[2] for x in ev if x[0] == "U"}
    for i, x in enumerate(ev):
        if x[0] == "D" and x[3].get("Pos"):
            hits[x[1]].append(x[2])
        if x[0] != "K":
            continue
        _, sid, cl, fs, p = x
        w, item = (fs.get("SrcEntityId") or [0, 0])[1], fs.get("SrcSkillItemClassId")
        if not p or cl in NOT_CASTS:
            continue
        sk = skill_of(sim, mid.get(w, every.get(w)), item, cl)
        if (not item and 19700 <= cl < 20100) or sk:
            acts[w].append((i, (p["X"], p["Y"])))
    hopped, attacked = {}, {}      # attacked: the Techniques a unit has used so far this turn
    bombs = []                     # Deep Water Bombs waiting to go off: (square, side that laid it)

    def maxhp(k):
        m = sim.mon.get(str(mid[k]))
        return m["stats"]["MaxHp"] * 0.4 if m else 1e15

    def state():
        for k in pos:
            lines.append("S %d %d %d %d" % (k, *pos[k], 0 if k in dead else max(1, int(maxhp(k) - taken[k]))))

    def snap(who, start):
        at = pos[who]
        pos[who] = start
        n = len(lines)
        state()
        pos[who] = at
        out = lines[n:]
        del lines[n:]
        return out

    def walk_only(who):
        w = walked.pop(who, None)
        if w and who not in dead:
            start, dest, budget, board, units, before, waiting = w
            lines.extend(board)
            lines.append("A %d %d %d %d %d" % (who, budget, dest[0], dest[1], len(meta)))
            meta.append(dict(kind="walk", mid=mid[who], start=start, dest=dest, budget=budget, round=f["round"], units=units, who=who, after=before, bombs=waiting))

    combat = 1
    for I, x in enumerate(ev):
        if x[0] == "R":
            combat = x[1]
        elif x[0] == "U":
            _, k, cl, p, fac = x
            side[k], pos[k], mid[k] = fac, (p["X"], p["Y"]), cl
            lines.append("U %d %d %d %d %d" % (k, cl, *pos[k], fac))
        elif x[0] == "X":
            if x[1] in pos:
                walked.pop(x[1], None)
                dead.add(x[1])
        elif x[0] == "T":
            walk_only(x[1])
            used[x[1]] = 0
            attacked[x[1]] = []
        elif x[0] == "D":
            if x[2] in pos:
                taken[x[2]] -= x[3]["DamageValue"] + x[3]["ShieldValue"]
        else:
            _, sid, cl, fs, p = x
            who, item = (fs.get("SrcEntityId") or [0, 0])[1], fs.get("SrcSkillItemClassId")
            tp = fs.get("TargetPos") or {}
            if cl == 17000 and who in side:
                bombs.append(((tp.get("X"), tp.get("Y")), side[who]))
            if cl == 17010:
                at = (tp.get("X"), tp.get("Y"))
                i = next((i for i, b in enumerate(bombs) if b[0] == at), None)
                if i is not None:
                    bombs.pop(i)
                continue
            if who not in pos or not p or cl in NOT_CASTS:
                continue
            m = sim.mon.get(str(mid[who]))
            mv = int(m["stats"]["MoveDist"]) if m else 0
            here, to = (p["X"], p["Y"]), (tp.get("X"), tp.get("Y"))
            for k in pos:                          # where the others really stood: their next known square
                if k == who or k in dead:
                    continue
                nx = next((a for a in acts[k] if a[0] > I), None)
                if nx:
                    pos[k] = nx[1]
            hopped[who] = False
            if not item and 19700 <= cl < 20100:
                walk_only(who)
                units = {k: (pos[k], mid[k], side[k]) for k in pos if k not in dead and k != who}
                walked[who] = (here, to, mv - used[who], snap(who, here), units, list(attacked.get(who, [])),
                               [c for c, laid_by in bombs if laid_by != side[who]])
                pos[who] = to
                used[who] += abs(here[0] - to[0]) + abs(here[1] - to[1])
                continue
            sk = skill_of(sim, mid[who], item, cl)
            if not sk:
                continue
            board = None
            if who in walked and walked[who][1] == here:
                w = walked.pop(who)
                start, budget, board = w[0], w[2], w[3]
            else:
                walk_only(who)
                start, budget = here, mv - used[who]
            attacked.setdefault(who, []).append(sk["name"])
            pos[who] = here
            if sk.get("self") or all(h["kind"] == "summon" for h in sk["hits"]):
                continue
            lines.extend(board if board is not None else snap(who, start))
            lines.append("Q %d %d %d %d %d %d %d %d %d" % (who, item, max(budget, 0), *here, *to, len(meta), len(attacked[who]) > 1))
            lines.append("F %d %d %d" % (who, *to))
            if sk.get("move"):
                pos[who] = to
            meta.append(dict(kind="cast", mid=mid[who], skill=sk["name"], start=start, here=here, aim=to,
                             budget=budget, moved=start != here, round=f["round"], combat=combat))
            hopped[who] = bool(sk.get("back"))
    for w in list(walked):
        walk_only(w)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as tf:
        tf.write("\n".join(lines))
    try:
        out = sim.run(f, 1, "--replay", tf.name)
    finally:
        os.unlink(tf.name)
    for l in out.splitlines():
        if l.startswith("Q "):
            head, rules, rec, best, got, ties = [z.strip() for z in l.split("|")]
            meta[int(head.split()[1])].update(reach=int(head.split()[2]),
                                              ties=[tuple(map(int, t.split(","))) for t in ties.split(";") if t])
        elif l.startswith("A "):
            _, i, x, y, _, _ = l.split()
            meta[int(i)]["eng"] = (int(x), int(y))
    return meta


def same_attack(sim, f, ev):
    """Each recorded attack played from the recorded square at the recorded aim with the engine's rules:
    whom it hits and how hard, next to what the recording hit."""
    pos, mid, hp, taken, order = {}, {}, {}, collections.Counter(), []
    lines, casts = [], []
    hits = collections.defaultdict(dict)
    for x in ev:
        if x[0] == "D":
            r = x[3]
            amt = -r["DamageValue"] + r["ShieldValue"]
            if amt > 0:
                hits[x[1]][x[2]] = hits[x[1]].get(x[2], 0) + amt
    acts = collections.defaultdict(list)
    units = {e["id"][1]: (e["class"], dict(e["comps"])) for e in f["ents"] if "FightRoleMonsterComponent" in dict(e["comps"])}
    every = {k: v[0] for k, v in units.items()}
    every.update({x[1]: x[2] for x in ev if x[0] == "U"})
    for i, x in enumerate(ev):
        if x[0] == "K" and x[4] and x[2] not in NOT_CASTS:
            fs = x[3]
            w, item = (fs.get("SrcEntityId") or [0, 0])[1], fs.get("SrcSkillItemClassId")
            if (not item and 19700 <= x[2] < 20100) or skill_of(sim, every.get(w), item, x[2]):
                acts[w].append((i, (x[4]["X"], x[4]["Y"])))

    def add(k, m, p, side):
        if str(m) not in sim.mon:
            return
        mid[k], pos[k], hp[k] = m, (p["X"], p["Y"]), sim.mon[str(m)]["stats"]["MaxHp"] * 0.4
        order.append(k)
        lines.append("U %d %d %d %d %d" % (k, m, *pos[k], side))
    for k, (m, c) in units.items():
        add(k, m, c["GridTransformComponent"]["MyPos"], c["FightRoleFightComponent"]["Faction"])
    dead = set()
    for I, x in enumerate(ev):
        if x[0] == "R":
            lines.append("R %d" % x[1])
        elif x[0] == "U":
            add(x[1], x[2], x[3], x[4])
        elif x[0] == "X":
            if x[1] in pos:
                dead.add(x[1])
        elif x[0] == "D":
            if x[2] in pos:
                taken[x[2]] -= x[3]["DamageValue"] + x[3]["ShieldValue"]
        elif x[0] == "K":
            _, sid, cl, fs, p = x
            who, item = (fs.get("SrcEntityId") or [0, 0])[1], fs.get("SrcSkillItemClassId")
            tp = fs.get("TargetPos") or {}
            if who not in pos or not p or cl in NOT_CASTS:
                continue
            pos[who] = (p["X"], p["Y"])
            if not item and 19700 <= cl < 20100:
                pos[who] = (tp.get("X"), tp.get("Y"))
                lines.append("M %d %d %d" % (who, *pos[who]))
                continue
            sk = variant(sim, mid[who], item, cl)
            if not sk:
                continue
            item = sk["id"]
            at = dict(pos)
            for k in at:
                nx = k != who and next((a for a in acts[k] if a[0] > I), None)
                if nx:
                    at[k] = nx[1]
            for k in at:
                lines.append("S %d %d %d %d" % (k, *at[k], 0 if k in dead else max(1, int(hp[k] - taken[k]))))
            rec = {k: v for k, v in hits.get(sid, {}).items() if k in pos}
            casts.append((sk["name"], rec))
            lines.append("C %d %d %d %d %d" % (who, item, tp.get("X"), tp.get("Y"), len(casts) - 1))
    if not casts:
        return []
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as tf:
        tf.write("\n".join(lines))
    try:
        with cf.ThreadPoolExecutor(8) as pool:
            outs = list(pool.map(lambda seed: sim.run(f, 1, "--replay", tf.name, "--seed", seed), range(1, 21)))
    finally:
        os.unlink(tf.name)
    got = [collections.defaultdict(float) for _ in casts]
    for out in outs:
        cur = None
        for l in out.splitlines():
            c = re.match(r"cast (\d+)$", l)
            if c:
                cur = int(c[1])
                continue
            a = re.match(r"    .*?#(\d+)\([AB]\) takes (\d+).*\[(.*)\]", l)
            if a and cur is not None and a[3] == casts[cur][0] and int(a[1]) < len(order):
                got[cur][order[int(a[1])]] += int(a[2]) / len(outs)
    return [(name, rec, dict(g)) for (name, rec), g in zip(casts, got)]


def recorded_totals(sim, f, ev, names, classes):
    """{Technique or effect: casts, units hit, damage} in the recording."""
    out = collections.defaultdict(collections.Counter)
    mid = {e["id"][1]: e["class"] for e in f["ents"] if "FightRoleMonsterComponent" in dict(e["comps"])}
    sk, seen = {}, set()
    for x in ev:
        if x[0] == "U":
            mid[x[1]] = x[2]
        elif x[0] == "K":
            _, sid, cl, fs, _ = x
            item, w = fs.get("SrcSkillItemClassId"), (fs.get("SrcEntityId") or [0, 0])[1]
            nm = names.get(item) if item and cl not in NOT_CASTS + (60021, 60121, 60411) else None
            if nm and skill_of(sim, mid.get(w), item, cl):
                nm = variant(sim, mid.get(w), item, cl)["name"]
            sk[sid] = nm
            if nm:
                classes[str(cl)] = nm     # the engine logs some damage under the effect's number
            if nm and skill_of(sim, mid.get(w), item, cl):
                out[nm]["casts"] += 1
        elif x[0] == "D":
            _, sid, tg, res = x
            amt = -res["DamageValue"] + res["ShieldValue"]
            if amt <= 0:
                continue
            nm = sk.get(sid) or "(round buffs and other effects)"
            out[nm]["dmg"] += amt
            if (sid, tg) not in seen:
                seen.add((sid, tg))
                out[nm]["units"] += 1
    return out


def simulated_totals(sim, f, seeds, names, classes):
    known = set(names.values())
    out = collections.defaultdict(collections.Counter)

    def one(seed):
        return sim.run(f, 1, "--log", "--seed", seed)
    with cf.ThreadPoolExecutor(8) as pool:
        for log in pool.map(one, range(1, seeds + 1)):
            seen = set()
            for l in log.splitlines():
                a = re.match(r"  \S.*? casts (.*?)(?: from .*)?$", l)
                if a:
                    seen = set()
                    out[a[1]]["casts"] += 1 / seeds
                    continue
                a = re.match(r"    (.*?#\d+\([AB]\)) takes (\d+).*\[(.*)\]", l)
                if a:
                    nm = classes.get(a[3], a[3])
                    nm = nm if nm in known else "(round buffs and other effects)"
                    out[nm]["dmg"] += int(a[2]) / seeds
                    if a[1] not in seen:
                        seen.add(a[1])
                        out[nm]["units"] += 1 / seeds
    return out


def pct(x, n):
    return 100 * x / n if n else 0.0


def cast_score(m):
    t = m.get("ties") or []
    n = len(t) or 1
    return (sum((a, b) == m["here"] for a, b, c, d in t) / n, sum((c, d) == m["aim"] for a, b, c, d in t) / n,
            sum((a, b, c, d) == (*m["here"], *m["aim"]) for a, b, c, d in t) / n)


def rates(rows):
    c = [cast_score(m) for m in rows if m["kind"] == "cast"]
    w = [m for m in rows if m["kind"] == "walk" and "eng" in m]
    return (len(c), *[pct(sum(s[i] for s in c), len(c)) for i in range(3)], len(w), pct(sum(m["eng"] == m["dest"] for m in w), len(w)))


LINE = "%-34s attacks %5d  square %5.1f  aim %5.1f  both %5.1f | walks %4d  square %5.1f"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("captures", nargs="*")
    ap.add_argument("--exe", default=os.path.join(ROOT, "sim_port", "rust", "target", "release", "royale.exe"))
    ap.add_argument("--seeds", type=int, default=40)
    ap.add_argument("--no-moves", action="store_true")
    a = ap.parse_args()
    files = a.captures
    if not files:
        everything = sorted(glob.glob(os.path.join(ROOT, "captures", "*royale*.pcapng")))
        day = re.search(r"live_(\d{4})", os.path.basename(everything[-1]))[1]
        files = [p for p in everything if "live_%s" % day in p]
    D.SC = D.Schema()
    fix_decoder()
    sim = Sim(os.path.abspath(a.exe))
    names = {s["id"]: s["name"] for m in sim.mon.values() for s in m["skills"]}
    rounds = [f for p in files for f in rounds_of(p)]
    print("%d rounds in %s\n" % (len(rounds), ", ".join(os.path.basename(p) for p in files)))

    print("WINNERS (odds are the engine's chance for the side that really won)")
    ok = n = brier = 0
    for i, f in enumerate(rounds, 1):
        f["no"] = i
        when = time.strftime("%H:%M", time.localtime(f["t"])) if f["t"] > 1e9 else ""
        try:
            odds = sim.odds(f)
        except (RuntimeError, KeyError) as e:
            print("%2d %s R%-2d could not simulate: %s" % (i, when, f["round"], str(e).strip()[-100:]))
            continue
        if f["win"] is None:
            print("%2d %s R%-2d no result yet; picks %s %.0f%%" % (i, when, f["round"], "Blue" if odds[0] >= odds[1] else "Red", max(odds)))
            continue
        w = f["win"]
        p = f["p"] = odds[w]
        ok, n, brier = ok + (p > 50), n + 1, brier + (1 - p / 100) ** 2
        print("%2d %s R%-2d %-4s picked %-4s won %-4s %5.1f%% | %s  beat  %s" % (
            i, when, f["round"], "ok" if p > 50 else "MISS", ("Blue", "Red")[0 if odds[0] >= odds[1] else 1], ("Blue", "Red")[w], p,
            sim.side(f["teams"][w]), sim.side(f["teams"][1 - w])))
    print("picked the winner in %d of %d; mean squared error %.3f\n" % (ok, n, brier / max(n, 1)))

    classes, same = {}, []
    rows, rec, eng = [], collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for f in rounds:
        if a.no_moves or not f["ents"] or "p" not in f:
            continue
        ev = events(f)
        got = decisions(sim, f, ev)
        for m in got:
            m["no"] = f["no"]
        rows += got
        same += same_attack(sim, f, ev)
        if a.seeds:
            for k, v in recorded_totals(sim, f, ev, names, classes).items():
                rec[k].update(v)
            for k, v in simulated_totals(sim, f, a.seeds, names, classes).items():
                eng[k].update(v)
    if a.no_moves:
        return
    pickle.dump((rounds and [{k: f.get(k) for k in ("no", "round", "teams", "buffs", "win", "p")} for f in rounds], rows),
                open(os.path.join(ROOT, "captures", "arena_check", "score_rows.pkl"), "wb"))

    print("DECISIONS (%% of recorded choices the engine makes too)")
    print(LINE % ("all", *rates(rows)))
    for label, sel in (("  attack after a walk", lambda m: m["kind"] == "cast" and m["moved"]),
                       ("  attack without a walk", lambda m: m["kind"] == "cast" and not m["moved"])):
        print(LINE % (label, *rates([m for m in rows if sel(m)])))
    print("\nper round")
    for f in rounds:
        r = [m for m in rows if m["no"] == f["no"]]
        if r:
            print(LINE % ("  %2d (round %d)" % (f["no"], f["round"]), *rates(r)))
    for title, key, pool, least in (("monsters, worst first (8+ attacks)", lambda m: sim.name(m["mid"]), rows, 8),
                                    ("Techniques, worst first (8+ attacks)", lambda m: m.get("skill"), [m for m in rows if m["kind"] == "cast"], 8)):
        print("\n" + title)
        by = collections.defaultdict(list)
        for m in pool:
            by[key(m)].append(m)
        scored = sorted((rates(v)[3], k, v) for k, v in by.items() if sum(m["kind"] == "cast" for m in v) >= least)
        for _, k, v in scored[:12]:
            print(LINE % ("  " + k[:32], *rates(v)))

    # how far off a wrong walk is
    w = [m for m in rows if m["kind"] == "walk" and "eng" in m and m["eng"] != m["dest"]]
    steps = lambda p, q: abs(p[0] - q[0]) + abs(p[1] - q[1])
    if w:
        print("\nwrong walks: %d; game's square within 1 of ours %d, game walked fewer steps %d, same %d, more %d, game stayed put or we would have %d" % (
            len(w), sum(steps(m["eng"], m["dest"]) <= 1 for m in w),
            sum(steps(m["start"], m["dest"]) < steps(m["start"], m["eng"]) for m in w),
            sum(steps(m["start"], m["dest"]) == steps(m["start"], m["eng"]) for m in w),
            sum(steps(m["start"], m["dest"]) > steps(m["start"], m["eng"]) for m in w),
            sum(m["eng"] == m["start"] or m["dest"] == m["start"] for m in w)))

    print("\nSAME ATTACK FROM THE SAME SQUARE AT THE SAME AIM (engine damage rules on the recorded board)")
    by = collections.defaultdict(lambda: collections.Counter())
    for name, r, g in same:
        for t in (by[name], by["all"]):
            hit = {k for k, v in g.items() if v > 0}
            t["n"] += 1
            t["same"] += hit == set(r)
            t["rh"] += len(r)
            t["eh"] += len(hit)
            t["rd"] += sum(r[k] for k in hit & set(r))
            t["ed"] += sum(g[k] for k in hit & set(r))
    print("%-30s %7s %14s %16s %22s" % ("Technique", "attacks", "same units hit", "hits rec / eng", "damage on shared hits"))
    worst = sorted((k for k in by if k != "all"), key=lambda k: -(by[k]["n"] - by[k]["same"]))
    for k in ["all"] + worst[:15]:
        t = by[k]
        print("%-30s %7d %13.0f%% %7d / %6d %18s" % (k[:30], t["n"], pct(t["same"], t["n"]), t["rh"], t["eh"],
                                                  "x%.2f" % (t["ed"] / t["rd"]) if t["rd"] else "-"))

    if a.seeds:
        print("\nDAMAGE AND USE, all rounds together (recorded / simulated average)")
        print("%-34s %15s %15s %24s" % ("Technique or effect", "casts", "units hit", "damage"))
        order = sorted(set(rec) | set(eng), key=lambda k: -abs(rec[k]["dmg"] - eng[k]["dmg"]))
        for k in ["TOTAL"] + order[:18]:
            if k == "TOTAL":
                r, e = (sum(t.values(), collections.Counter()) for t in (rec, eng))
            else:
                r, e = rec[k], eng[k]
            print("%-34s %6d / %6.0f %6d / %6.0f %9.0f / %9.0f  x%.2f" % (
                k[:34], r["casts"], e["casts"], r["units"], e["units"], r["dmg"], e["dmg"], e["dmg"] / r["dmg"] if r["dmg"] else 0))


if __name__ == "__main__":
    main()
