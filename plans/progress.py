"""Live progress of a whole-game plan: only reads its log. python plans/progress.py [log] [--watch]"""
import os, re, sys, time
sys.stdout.reconfigure(encoding="utf-8")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
LOG = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), "sorcerer.log")
# expected seconds: measured for the draft and season 1, estimated for the rest until they are measured
PARTS = [(f"d{d}", f"first draft, up to day {d}", s) for d, s in ((46, 25), (113, 62), (214, 125), (315, 151), (416, 218), (517, 209), (618, 220))]
for n, solve in enumerate((24, 300, 330, 330, 330, 220, 60), 1):
    PARTS += [(f"{n}a", f"season {n} of 7, starting plans", solve), (f"{n}b", f"season {n} of 7, searching", 125), (f"{n}c", f"season {n} of 7, checking and saving", 35 if n == 1 else 90)]
ORDER = [p[0] for p in PARTS]; TOTAL = sum(p[2] for p in PARTS)
def read():
    got, season = {}, 0
    for line in open(LOG, encoding="utf-8", errors="replace"):
        m = re.match(r"\[(\d+) s\]\s+(.*)", line)
        if not m: continue
        t, s = int(m[1]), m[2]
        if g := re.match(r"draft to day (\d+)", s): got["d" + g[1]] = t
        elif g := re.match(r"season (\d+) of", s): season = int(g[1])
        elif re.search(r"as it was|from nothing", s): got[f"{season}a"] = t
        elif s.startswith("start "): got[f"{season}b"] = t
        elif s.startswith("saved after"): got[f"{season}c"] = t
    return got
def line():
    got = read(); began = os.path.getctime(LOG); t = time.time() - began
    i = max((ORDER.index(k) for k in got if k in ORDER), default=-1)
    if i == len(PARTS) - 1: return 100, "100%  finished"
    last = got[ORDER[i]] if i >= 0 else 0
    done = sum(p[2] for p in PARTS[:i + 1])
    later = [p for p in PARTS[7:i + 1] if p[0][0] != "1"]                  # how the seasons really go against the guess
    pace = 1.0
    if later:
        start = got["1c"]; pace = (last - start) / sum(p[2] for p in later)
    want = PARTS[i + 1][2] * pace; spent = t - last
    left = max(want - spent, 0.05 * want) + pace * sum(p[2] for p in PARTS[i + 2:])
    p = 100 * t / (t + left)
    late = "  (this step is slower than expected)" if spent > 2 * want + 60 else ""
    return p, f"{p:3.0f}%  {PARTS[i + 1][1]}, about {left / 60:.0f} min left, done near {time.strftime('%H:%M', time.localtime(time.time() + left))}{late}"
while True:
    p, s = line()
    if "--watch" not in sys.argv: print(s); break
    w = max(os.get_terminal_size().columns - 1, 20)
    print("\r" + ("[" + ("#" * int(p / 5)).ljust(20, ".") + "] " + s)[:w].ljust(w), end="", flush=True)
    if p >= 100: print(); break
    time.sleep(3)
