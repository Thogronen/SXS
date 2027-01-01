"""Play recorded arena fights with the game's own turns, moves, targets and aims, under the engine's damage and
effect rules.  python scripts\\royale_replay.py [captures...] [--exe PATH] [--seeds N] [--misses]
If the real winner comes out ahead here but not in the free simulation, the miss lies in movement or targeting;
if it still loses, a damage or effect rule is wrong."""
import argparse, collections, glob, os, re, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import royale_score as S


def script_of(sim, f, ev):
    every = {e["id"][1]: e["class"] for e in f["ents"] if "FightRoleMonsterComponent" in dict(e["comps"])}
    every.update({x[1]: x[2] for x in ev if x[0] == "U"})
    acts = collections.defaultdict(list)
    for i, x in enumerate(ev):
        if x[0] == "K" and x[4] and x[2] not in S.NOT_CASTS:
            fs = x[3]
            w, item = (fs.get("SrcEntityId") or [0, 0])[1], fs.get("SrcSkillItemClassId")
            if (not item and 19700 <= x[2] < 20100) or S.skill_of(sim, every.get(w), item, x[2]):
                acts[w].append((i, (x[4]["X"], x[4]["Y"])))
    lines, mid, first, dead = [], {}, {}, set()

    def add(k, m, p, side, start=False):
        if str(m) not in sim.mon:
            return
        mid[k] = m
        if start:
            first[k] = side
        lines.append("U %d %d %d %d %d" % (k, m, p["X"], p["Y"], side))
    for e in f["ents"]:
        c = dict(e["comps"])
        if "FightRoleMonsterComponent" in c:
            add(e["id"][1], e["class"], c["GridTransformComponent"]["MyPos"], c["FightRoleFightComponent"]["Faction"], True)
    lines.append("G")
    for I, x in enumerate(ev):
        if x[0] == "R":
            lines.append("R %d" % x[1])
        elif x[0] == "U":
            add(x[1], x[2], x[3], x[4])
        elif x[0] == "T":
            lines.append("T %d" % x[1])
        elif x[0] == "X":
            if x[1] in mid:
                dead.add(x[1])
                lines.append("X %d" % x[1])
        elif x[0] == "K":
            _, _, cl, fs, p = x
            who, item = (fs.get("SrcEntityId") or [0, 0])[1], fs.get("SrcSkillItemClassId")
            tp = fs.get("TargetPos") or {}
            if cl == 17010:
                lines.append("B %d %d" % (tp.get("X"), tp.get("Y")))
                continue
            if who not in mid or not p or cl in S.NOT_CASTS:
                continue
            walk = not item and 19700 <= cl < 20100
            sk = None if walk else S.variant(sim, mid[who], item, cl)
            if not walk and not sk:
                continue
            lines.append("P %d %d %d" % (who, p["X"], p["Y"]))
            if walk:
                lines.append("W %d %d %d" % (who, tp.get("X"), tp.get("Y")))
                continue
            for k in mid:                              # the others where they next act from
                nx = k != who and k not in dead and next((a for a in acts[k] if a[0] > I), None)
                if nx:
                    lines.append("P %d %d %d" % (k, *nx[1]))
            lines.append("D %d %d %d %d" % (who, sk["id"], tp.get("X"), tp.get("Y")))
    lines.append("Z")
    return lines, first


def play(sim, f, seeds):
    """Per seed, each side's (starting units) share of HP left at the end, and the casts the engine could not make."""
    lines, first = script_of(sim, f, S.events(f))
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as tf:
        tf.write("\n".join(lines))
    try:
        out = sim.run(f, seeds, "--replay", tf.name)
    finally:
        os.unlink(tf.name)
    # each fight's output ends in its Z lines; the next one starts at the first line that is not one
    runs, left, top, inz = [], [0, 0], [0, 0], False
    lost = out.splitlines().count("lost cast") / max(1, seeds)
    made = sum(l.startswith("D ") for l in lines)
    for l in out.splitlines() + [""]:
        if l.startswith("Z "):
            _, k, side, mx, hp, _ = l.split()
            inz = True
            if int(k) in first:
                left[int(side)] += float(hp)
                top[int(side)] += float(mx)
        elif inz:
            runs.append((left[0] / max(top[0], 1), left[1] / max(top[1], 1)))
            left, top, inz = [0, 0], [0, 0], False
    return runs, 100 * lost / max(1, made)

def handover(sim, f, ev, rounds, seeds):
    """The real winner's chance when the engine takes over after `rounds` combat rounds played as recorded."""
    lines, _ = script_of(sim, f, ev)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as tf:
        tf.write("\n".join(["H %d" % rounds] + lines))
    try:
        out = sim.run(f, seeds, "--replay", tf.name)
    finally:
        os.unlink(tf.name)
    won = [int(l[2:]) for l in out.splitlines() if l.startswith("W ")]
    return 100 * won.count(f["win"]) / max(1, len(won))


def recorded_left(sim, f, ev):
    """What the game itself left each side: share of the starting units' HP."""
    hp, side, gone = {}, {}, collections.Counter()
    for e in f["ents"]:
        c = dict(e["comps"])
        if "FightRoleMonsterComponent" in c and str(e["class"]) in sim.mon:
            k = e["id"][1]
            hp[k], side[k] = sim.mon[str(e["class"])]["stats"]["MaxHp"] * 0.4, c["FightRoleFightComponent"]["Faction"] != 0
    for x in ev:
        if x[0] == "D" and x[2] in hp:
            gone[x[2]] -= x[3]["DamageValue"]
        elif x[0] == "X" and x[1] in hp:
            gone[x[1]] = hp[x[1]]
    return [sum(max(0, min(hp[k], hp[k] - gone[k])) for k in hp if side[k] == s) / max(1, sum(hp[k] for k in hp if side[k] == s)) for s in (0, 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("captures", nargs="*")
    ap.add_argument("--exe", default=os.path.join(S.ROOT, "sim_port", "rust", "target", "release", "royale.exe"))
    ap.add_argument("--seeds", type=int, default=30)
    ap.add_argument("--handover", action="store_true", help="copy the first 0..5 combat rounds, then let the engine finish")
    a = ap.parse_args()
    files = a.captures or sorted(glob.glob(os.path.join(S.ROOT, "captures", "*royale*.pcapng")))
    S.D.SC = S.D.Schema()
    S.fix_decoder()
    sim = S.Sim(os.path.abspath(a.exe))
    for p in files:
        for f in S.rounds_of(p):
            if f["win"] is None or not f["ents"]:
                continue
            if a.handover:
                ev = S.events(f)
                got = [handover(sim, f, ev, n, a.seeds) for n in (0, 1, 2, 3, 5)]
                print("%-9s R%-2d free %5.1f%% | recorded rounds copied 0/1/2/3/5: %s | %s beat %s" % (
                    os.path.basename(p).split("live_")[-1][:9], f["round"], sim.odds(f)[f["win"]], " ".join("%3.0f" % g for g in got),
                    sim.side(f["teams"][f["win"]]), sim.side(f["teams"][1 - f["win"]])), flush=True)
                continue
            try:
                odds = sim.odds(f)
                runs, lost = play(sim, f, a.seeds)
                real = recorded_left(sim, f, S.events(f))
            except (RuntimeError, KeyError) as e:
                print(os.path.basename(p), f["round"], "failed:", str(e)[-200:])
                continue
            w = f["win"]
            ahead = 100 * sum(r[w] > r[1 - w] for r in runs) / len(runs)
            mine, theirs = (100 * sum(r[i] for r in runs) / len(runs) for i in (w, 1 - w))
            print("%-9s R%-2d free %5.1f%% | recorded moves: winner ahead %5.1f%%, winner keeps %3.0f%% (game %3.0f%%), loser keeps %3.0f%%, casts lost %2.0f%% | %s beat %s" % (
                os.path.basename(p).split("live_")[-1][:9], f["round"], odds[w], ahead, mine, 100 * real[w], theirs, lost,
                sim.side(f["teams"][w]), sim.side(f["teams"][1 - w])), flush=True)


if __name__ == "__main__":
    main()
