"""Badge advice for a few made-up collections, in plain words. From C:\\Github\\SXS: python sim_port\\badge_check\\examples.py [case ...]
The collections are examples (random draws with a fixed seed), not real players."""
import json, os, random, subprocess, sys, time
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT); sys.path.insert(0, "scripts")
import region_characters
D = json.load(open("sim_port/data/relic_pulls.json", encoding="utf-8")); CHAR = region_characters.build(); GAME = json.load(open("engine/data/game.json", encoding="utf-8"))
Q = ("Rare", "Epic", "Legendary", "Mythic"); QUAL = {r[0]: r[2] for r in D["relics"]}; NAME = {r[0]: r[1] for r in D["relics"]}; ELS = ("Wind", "Water", "Fire", "Light", "Dark")
def some(pools, share, stars, seed):
    """own `share` of each quality (Rare..Mythic) of these regions, at up to `stars`"""
    g = random.Random(seed); return [dict(id=i, star=g.randint(0, stars[QUAL[i]])) for p in D["pools"] if p["id"] in pools for i in p["relics"] if g.random() < share[QUAL[i]]]
def near_sets(pools, q, miss, star):
    """every set of quality q in these regions, all but `miss` relics each"""
    ids = {i for p in D["pools"] if p["id"] in pools for i in p["relics"]}; return [dict(id=i, star=star) for s in D["sets"] if QUAL.get(s[2][0]) == q and all(x in ids for x in s[2]) for i in s[2][miss:]]
def merge(*lists): return list({r["id"]: r for l in lists for r in l}.values())
BOSS = {1: (1293, 1292, 1290, 1294, 1291, 1242), 3: (1856, 1852, 1851)}
HELD = {"301": 300, "302": 200, "303": 60, "304": 20, "311": 30}
CASES = {
    "start": ("New on Cinder Ridge: a handful of Verdantglade relics, slots at level 7", 1, 7, [11, 21], some([11], (.4, .2, .05, 0), (0, 0, 0, 0), 1)),
    "deep": ("Cinder Ridge, but Verdantglade already well pulled", 1, 7, [11, 21], some([11], (1, .9, .4, 0), (3, 1, 0, 0), 2)),
    "arrive": ("New in Loong Haven: the three older regions partly done, slots at level 13", 3, 13, [11, 21, 31, 41, 42], some([11, 21, 31], (.95, .7, .25, .05), (2, 1, 0, 0), 3)),
    "sets": ("Loong Haven, every Epic set of Cinder Ridge one relic short", 3, 13, [11, 21, 31, 41, 42], merge(some([11, 31], (.95, .7, .25, .05), (2, 1, 0, 0), 4), near_sets([21], 1, 1, 0))),
    "mythic": ("Loong Haven, four Mythic relics missing one each from sets shared by Verdantglade and Cinder Ridge", 3, 13, [11, 21, 31, 41, 42], None),
}
two = [s for s in D["sets"] if QUAL.get(s[2][0]) == 3 and len({p["id"] for p in D["pools"] for i in s[2] if i in p["relics"]}) == 2 and any(i in D["pools"][1]["relics"] for i in s[2])]
CASES["mythic"] = (*CASES["mythic"][:4], merge(some([11, 21, 31], (.95, .7, .25, 0), (2, 1, 0, 0), 5), [dict(id=i, star=0) for s in two for i in s[2] if i in D["pools"][0]["relics"]], [dict(id=[i for i in s[2] if i in D["pools"][1]["relics"]][0], star=0) for s in two]))
def ask(key, **extra):
    _, isl, level, regions, relics = CASES[key]; c = CHAR.get(isl) or CHAR[str(isl)]
    player = {**GAME["player"], "sheet": {**GAME["player"]["sheet"], **c["stats"]}, "companions": {"pet": {"name": None}, "party": [], "partners": {}, "partner_level": 44}, **{k: c[k] for k in ("level", "subrank", "subrank_idx", "skill_rank", "skill_level")}}
    q = dict(op="badges", cls="Shushi", relics=relics, regions=regions, slots={e: [level] * 4 for e in ELS}, held=HELD, base_scale=c["scale_from_curve"], fights=[dict(boss=b, level=c["level"]) for b in BOSS[isl]], stats_out=False, **extra)
    t = time.time(); r = subprocess.run([os.environ.get("BATTLE_CLI", r"sim_port\rust\target\release\battle_cli.exe"), "engine/data/game.json", "engine/data/rules.json"], input=json.dumps(dict(op="player", player=player)) + "\n" + json.dumps(q) + "\n", capture_output=True, text=True, encoding="utf-8"); assert r.returncode == 0, r.stderr[-800:]
    a = json.loads(r.stdout.splitlines()[1]); assert "error" not in a, a; return a, time.time() - t, len(relics)
def where(x): return f"{x['island']} ({x['name']}{', ' + x['element'] if 'element' in x else ''})"
if __name__ == "__main__":
    for key in sys.argv[1:] or CASES:
        for by in ("strength", "power"):
            a, sec, n = ask(key, by=by, **({"target": {"id": D["pools"][1]["relics"][12], "star": 0}} if key == "start" else {})); unit = (lambda g: f"{g['strength'] / 100:.2f}%") if by == "strength" else (lambda g: f"{g['power']:.0f} Power")
            one = (lambda v: f"{v / 100:.1f}%") if by == "strength" else (lambda v: f"{v:.0f}")
            print(f"\n== {CASES[key][0]} ({n} relics), by {by}, {sec:.1f} s; now {json.dumps(a['now'])}")
            for b in a["badges"]:
                print(f" {b['name']}: " + "; ".join(f"{where(r)} next {unit(r['next'])}, per pull {unit(r['mean'])} (sets {unit(r['mean_sets'])}), new relic {100 * r['next_new']:.0f}%" + (f", move after {r['move']['after']}" if r.get("move") else "") for r in b["regions"][:5]))
            for p in a["plan"]: print(f"  plan {p['badge']} x{p['pulls']}: " + " + ".join(f"{s['pulls']} in {where(s)}" for s in p["stays"]) + f" = {one(p['gain'])} (one region {one(p['one_region'])}, even {one(p['even_split'])})")
            for s in a["slot_steps"][:2]: print("  slot", s["element"], s["slot"], "to", s["to"], s["cost"], unit(s["gain"]))
            if a.get("target"): print("  target", a["target"])
