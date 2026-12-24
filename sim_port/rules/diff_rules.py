r"""Update diff between two exports (snapshots).   python diff_rules.py out\snapshot_v1.json out\snapshot_v2.json  [-> out\update_diff.md]
Lists new / removed / changed skill rows, field by field, and what each needs: nothing (fits, numbers refreshed by re-extraction),
hand input (element, mode ...), or new interpreter code (new mechanic).  Rows already modelled in hand.json are flagged: a change there
changes simulation results and must be re-run through test_parity.mjs."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
old, new = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
hand = json.load(open(os.path.join(HERE, "hand.json")))
modelled = set(hand["actives"]) | set(hand["charms"])
def nm(i, s): return "%s (%s)" % (s.get("name"), i)
L = ["# Update diff", "", "old: %s (%d rows)  new: %s (%d rows)" % (os.path.basename(sys.argv[1]), len(old), os.path.basename(sys.argv[2]), len(new)), ""]
added = [i for i in new if i not in old]; removed = [i for i in old if i not in new]
changed = {}
for i in new:
    if i in old:
        d = {k: (old[i].get(k), new[i].get(k)) for k in set(old[i]) | set(new[i]) if old[i].get(k) != new[i].get(k) and k != "why"}
        if d: changed[i] = d
need_hand = [i for i in added if new[i]["category"] in ("fits_db", "fits_hand") and new[i]["type"] in ("ActiveSkill", "PassiveSkill")]
need_code = [i for i in added if new[i]["category"] in ("new_mechanic", "unknown") and new[i]["type"] in ("ActiveSkill", "PassiveSkill")]
L += ["| | rows |", "|---|---|", "| new | %d |" % len(added), "| removed | %d |" % len(removed), "| changed | %d |" % len(changed),
      "| changed AND modelled by an interpreter row | %d |" % sum(1 for i in changed if i in modelled),
      "| new, fits the vocabulary, needs element/mode by hand | %d |" % len(need_hand), "| new, needs a new mechanic | %d |" % len(need_code), ""]
if added:
    L += ["## New", "", "| id | name | type | category | action |", "|---|---|---|---|---|"]
    for i in added:
        c = new[i]["category"]; a = {"fits_db": "add element + mode to hand.json, re-extract", "fits_hand": "add element + mode + parameters to hand.json", "implemented": "-"}.get(c, "new interpreter code (" + "; ".join(new[i]["why"][:2]) + ")")
        L.append("| %s | %s | %s | %s | %s |" % (i, new[i].get("name"), new[i].get("type"), c, a))
    L.append("")
if removed:
    L += ["## Removed", "", "| id | name | was modelled |", "|---|---|---|"] + ["| %s | %s | %s |" % (i, old[i].get("name"), "YES: drop from hand.json" if i in modelled else "no") for i in removed] + [""]
if changed:
    L += ["## Changed", "", "| id | name | field | old | new | modelled |", "|---|---|---|---|---|---|"]
    for i, d in changed.items():
        for k, (a, b) in d.items(): L.append("| %s | %s | %s | %s | %s | %s |" % (i, new[i].get("name"), k, a, b, "**yes: re-run parity**" if i in modelled else "no"))
open(os.path.join(HERE, "out", "update_diff.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
