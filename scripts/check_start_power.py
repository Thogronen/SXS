r"""Does the planner start from the account's real Power? The planner's split beside the builder's game-exact one.

  python scripts\check_start_power.py captures\live_1226_stats

Needs captures\<name>_account.json (capture_account.py) and <name>_plan_input.json (plan_from_account.py).
Private: Power by source only, nothing is written. Build both programs first (cargo build --release)."""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# row -> (the builder's sources, the planner's parts)
ROWS = [
    ("level, rank, classes", ["level, sub rank and classes"], ["level, rank and class"]),
    ("gear, without sets", ["gear"], ["gear before upgrades", "gear upgrades", "gear extra lines"]),
    ("gear sets", [], ["gear set bonuses"]),
    ("resonance", ["resonance"], ["gear resonance"]),
    ("skills", ["skills"], ["skill quality", "skill slot levels"]),
    ("Fantomons", ["Fantomons"], ["Fantomons"]),
    ("companions", ["companion affinity"], ["companions"]),
    ("relics and relic sets", ["relics", "relic sets"], ["relics"]),
    ("dishes, Visage, extra", ["dishes", "Visage", "extra stats"], ["statues, dishes, visage"]),
]


def run(*args):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", check=True).stdout


base = os.path.abspath(sys.argv[1])
game = {}
for line in run(os.path.join(ROOT, "sim_port", "builder", "target", "release", "sxs-builder.exe"), "fighter", ROOT, base + "_account.json").splitlines():
    n, _, name = line.strip().partition("  ")
    if n.lstrip("-").isdigit():
        game[name] = int(n)
with open(base + "_plan_input.json", encoding="utf-8") as f:
    one = dict(json.load(f), days=1)
with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "one.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(one, f)
    start = json.loads(run(os.path.join(ROOT, "sim_port", "rust", "target", "release", "guide.exe"), path))["start"]
parts = start["parts"]
used = {p for _, _, ps in ROWS for p in ps}
assert used == set(parts), "planner parts changed: %s" % (used ^ set(parts))
bad = 0
print("%-24s %9s %9s %9s" % ("source", "game", "planner", "gap"))
for name, gs, ps in ROWS:
    g, p = sum(game[x] for x in gs), sum(parts[x] for x in ps)
    bad += round(p) != g
    print("%-24s %9d %9d %+9d" % (name, g, p, p - g))
g = game["the game's own Power in the capture"]
bad += round(start["power"]) != g
print("%-24s %9d %9d %+9d" % ("total", g, start["power"], start["power"] - g))
print("%d of %d rows do not match" % (bad, len(ROWS) + 1))
sys.exit(1 if bad else 0)
