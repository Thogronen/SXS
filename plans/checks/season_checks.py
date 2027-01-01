"""Times everything around the search for one season of a new plan, with a saved plan in place of what the search would find, so
that two versions of the planner must give the same answer to the last digit.

python plans/checks/season_checks.py before.json found.json season out.json [threads]"""
import argparse, collections, json, os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import year
from year_calc import search, strength

before, found, season, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
year.FIGHTERS = int(sys.argv[5]) if len(sys.argv) > 5 else 2
spent, calls, inside = collections.Counter(), collections.Counter(), []


def timed(where, name, label):
    f = getattr(where, name)

    def g(*a, **k):
        t0 = time.time()
        inside.append(0.0)
        try:
            return f(*a, **k)
        finally:
            took = time.time() - t0
            spent[label] += took - inside.pop()     # its own time, without what it calls that is timed too
            calls[label] += 1
            if inside: inside[-1] += took
    setattr(where, name, g)


timed(year, "build", "build"); timed(year, "open_areas", "open areas"); timed(year, "verify_fights", "fights")
timed(year.Calc, "play", "play"); timed(year, "go_to", "go to the first day"); timed(year.search, "carry", "carry")
new = json.load(open(found, encoding="utf-8"))
search.Search.better = lambda self, plan, *a, **k: (search.carry(new, self.c), "best: a saved plan")


class Done(Exception):
    pass


def store(_a, plan, run, asks, *_x, **_k):
    raise Done(run["path"], asks, plan["levels"])


year.store = store
old = json.load(open(before, encoding="utf-8"))
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "plan.json")
    json.dump({**old, "stage": season - 1}, open(p, "w", encoding="utf-8"))
    a = argparse.Namespace(plan=p, new=False, start_from=None, no_grid_check=False, fresh_starts=False, seconds=1, threads=year.FIGHTERS)
    t0 = time.time()
    try:
        year.new_plan(old["base"], old["cfg"], a)
    except Done as e:
        path, asks, levels = e.args
took = time.time() - t0
json.dump(dict(power={d: x["power"] for d, x in path.items()}, held={d: x["levels"] for d, x in path.items()}, asks={str(k): v for k, v in sorted(asks.items(), key=str)}, wanted=levels),
          open(out, "w", encoding="utf-8"), sort_keys=True)
print(f"{took:.0f} s in all; " + ", ".join(f"{n} {x:.0f} s ({calls[n]}x)" for n, x in spent.most_common()))
sys.stdout.flush()
os._exit(0)
