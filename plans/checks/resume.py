"""A playback that goes on from the last unchanged day (frame.py `remember`) must equal one played from the first day.

python plans/checks/resume.py plan.json"""
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import year
from year_calc import search

o = json.load(open(sys.argv[1], encoding="utf-8"))


def account():
    c = year.build(o["base"], {**o["cfg"], "days": o["last"]})
    year.raise_gates(c, o["asks"])
    c.checking = False
    return c


c, ref = account(), account()
c.remember = True
p = search.carry(o, c)
took = [time.time()]
c.play(p)
took.append(time.time())
wrong = 0
steps = c.ladders["region"].steps
reached = max(c.before["when"]["region"])
for what in ("nothing", "a use late on", "a level late on", "a level early", "a later area opens sooner", "an area's loot moves"):
    n = len(p["days"])
    if what == "a use late on":
        k = next(key for key in sorted(p["uses"], key=lambda x: x[2]) if key[2] > n * 0.7)
        p["uses"][k] *= 0.5
    elif what.startswith("a level"):
        name, at = next(iter(p["levels"])), int(n * (0.8 if "late" in what else 0.1))
        name = max(p["levels"], key=lambda q: p["levels"][q][at])
        p["levels"][name] = p["levels"][name][:at] + [x + 1 for x in p["levels"][name][at:]]
    elif what.endswith("sooner"):
        for s in (c, ref):
            s.ladders["region"].steps[int(reached * 0.8)].power *= 0.5
    elif what.endswith("moves"):
        where = int(reached * 0.6)
        item = next(iter(steps[where].gives), None)
        for s in (c, ref):
            s.ladders["region"].steps[where].gives[item] = s.ladders["region"].steps[where].gives.get(item, 0.0) * 0.5
    t0 = time.time()
    a = c.play(p)
    t1 = time.time()
    ref.before = None
    b = ref.play(p)
    same = a["path"] == b["path"] and {k: dict(v) for k, v in a["used"].items()} == {k: dict(v) for k, v in b["used"].items()} and dict(a["came"]) == dict(b["came"]) and dict(a["when"]) == dict(b["when"])
    wrong += not same
    print(f"{'same   ' if same else 'DIFFERS'} {what}: {t1 - t0:.1f} s against {time.time() - t1:.1f} s")
c.strength.close(); ref.strength.close()
sys.exit(1 if wrong else 0)
