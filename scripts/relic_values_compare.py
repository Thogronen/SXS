"""Compare two relic_values files by the tier the relic page would show (web/rules.js tier(): cut = 4th best of the element at 0 stars).

  python scripts\\relic_values_compare.py [old.json [new.json]]   # default: newest in data\\relic_values_history vs newest live
Writes notes\\relic_values_compare.md. Mode PvE, stars 0 and 6.
"""
import glob, json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import relic_values as rv

T = ["SSS", "SS", "S", "A", "B", "C", "D"]


def tiers(data, isl, cls, star):
    vals = data["values"][isl]["PvE"][cls]
    by_el = collections.defaultdict(list)
    for rid in vals:
        by_el[data["relics"][rid]["element"]].append(vals[rid][0])
    cut = {e: sorted(v, reverse=True)[min(3, len(v) - 1)] for e, v in by_el.items()}
    out = {}
    for rid, v in vals.items():
        c, x = cut[data["relics"][rid]["element"]], v[star]
        if x > 0 and x >= c:
            over = x / c if c > 0 else 1
            out[rid] = 0 if over >= 2.5 else 1 if over >= 1.5 else 2
        else:
            sh = x / c if c > 0 else 0
            out[rid] = 3 if sh >= .75 else 4 if sh >= .5 else 5 if sh >= .25 else 6
    return out


def main():
    hist = sorted(glob.glob(os.path.join(rv.HIST, "relic_values.*.json")), key=os.path.getmtime)
    old_p = sys.argv[1] if len(sys.argv) > 1 else None
    if not old_p:   # the old-model file is the first build, recognised by its character.model
        old_p = next((p for p in hist if str(rv.load(p).get("character", {}).get("model", "")).startswith("old") or "character" not in rv.load(p)), hist[0])
    new_p = sys.argv[2] if len(sys.argv) > 2 else rv.latest_path()
    old, new = rv.load(old_p), rv.load(new_p)
    L = ["# Relic values: old model vs new model (tiers as the relic page would draw them)", "",
         "Old `%s` (fixed sheet, level-44 monsters, relic scale by monster growth) vs new `%s` (character per region). PvE, simulated, unverified; regions 4-8 (indexes 3-7) unchecked." % (os.path.basename(old_p), os.path.basename(new_p)), "",
         "| region | class line | relics | tier changed at 0★ | at 6★ | S-or-better set changed (0★) | worst jump (tiers) |", "|---|---|---|---|---|---|---|"]
    movers = collections.defaultdict(lambda: [0, 0, []])
    for isl in sorted(new["values"], key=int):
        for cls in sorted(new["values"][isl]["PvE"]):
            if cls not in old["values"].get(isl, {}).get("PvE", {}):
                continue
            row = []
            for star in (0, 6):
                a, b = tiers(old, isl, cls, star), tiers(new, isl, cls, star)
                ids = [r for r in b if r in a]
                ch = [r for r in ids if a[r] != b[r]]
                row.append((len(ids), ch, a, b))
            n, ch0, a0, b0 = row[0]
            sa = {r for r in a0 if a0[r] <= 2}; sb = {r for r in b0 if b0[r] <= 2}
            jump = max((abs(a0[r] - b0[r]) for r in ch0), default=0)
            name = new["classes"][isl][cls] if cls in new["classes"].get(isl, {}) else cls
            L.append("| %d %s | %s | %d | %d | %d | %d out / %d in | %d |" % (int(isl) + 1, new["regions"][int(isl)]["name"], name, n, len(ch0), len(row[1][1]), len(sa - sb), len(sb - sa), jump))
            for r in ch0:
                m = movers[r]; m[0] += 1; m[1] = max(m[1], abs(a0[r] - b0[r])); m[2].append((isl, cls, a0[r], b0[r]))
    L += ["", "## Top movers (cells where the 0★ tier changed; worst jump)", "", "| id | relic | element | region introduced | cells | worst jump | example (region, line: old -> new) |", "|---|---|---|---|---|---|---|"]
    for r, (n, j, ex) in sorted(movers.items(), key=lambda kv: (-kv[1][1], -kv[1][0]))[:25]:
        e = max(ex, key=lambda x: abs(x[2] - x[3]))
        L.append("| %s | %s | %s | %d | %d | %d | %d %s: %s -> %s |" % (r, new["relics"][r]["name"], new["relics"][r]["element"], new["relics"][r]["region"] + 1, n, j, int(e[0]) + 1, e[1], T[e[2]], T[e[3]]))
    # flags: S-or-better relics (old) that fall to C/D in the new model in the same cell, and the reverse
    flag = []
    for isl in new["values"]:
        for cls in new["values"][isl]["PvE"]:
            if cls not in old["values"].get(isl, {}).get("PvE", {}):
                continue
            a, b = tiers(old, isl, cls, 0), tiers(new, isl, cls, 0)
            for r in b:
                if r in a and a[r] <= 2 and b[r] >= 5:
                    flag.append((new["relics"][r]["name"], int(isl) + 1, cls, T[a[r]], T[b[r]]))
                if r in a and b[r] <= 2 and a[r] >= 5:
                    flag.append((new["relics"][r]["name"], int(isl) + 1, cls, T[a[r]], T[b[r]]))
    L += ["", "## Flags: old S-or-better becomes C/D, or old C/D becomes S-or-better (%d cells)" % len(flag), ""]
    L += ["- %s, region %d, %s: %s -> %s" % f for f in flag[:40]]
    open(os.path.join(rv.ROOT, "notes", "relic_values_compare.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L[:30]))
    print("flags", len(flag))


if __name__ == "__main__":
    main()
