import sys, json, time
sys.path.insert(0, r"C:\Github\SXS\scripts")
import battle_sim as b
b.RELIC_LEVEL = 5
relics = b.load_relics({"11"})
print("relics", len(relics), file=sys.stderr)
out = {}
for cls in ("Fashi", "Xianzhe", "Huwei"):
    for mode, pvp in (("PvE", False), ("PvP", True)):
        t = time.time()
        scen = {b.CLASSES[c]: (c, b.character(c)[0]) for c in b.CLASSES} if pvp else b.STAGES
        _, _, pick4, singles = b.best_loadouts(cls, relics, scen, pvp)
        out[cls + "|" + mode] = {"pick4": {e: [r["id"] for r in pick4[e]] for e in b.ELEMENTS},
                                 "singles": {e: [[g, r["id"]] for g, r in singles[e]] for e in b.ELEMENTS}}
        print(cls, mode, round(time.time() - t, 1), file=sys.stderr)
json.dump(out, open(sys.argv[1], "w"))
