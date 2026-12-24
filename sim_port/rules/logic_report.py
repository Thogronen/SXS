r"""Lists every FightStatusLogic status: owner skill(s), decodability, the flow strings, and whether mechanics.logic_pattern recognises it. Writes out\logic_flows.md. Read-only."""
import os, sys, json, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import graph as g, layout as LY, mechanics as MC, extract_rules as X
ids = sorted(e for e in g.ENT if "FightStatusLogicComponent" in g.ENT[e])
owners = {}
for sid, it in g.q("select ClassId, ItemType from TbItemInfo where ItemType like '%Skill%'"):
    try: w = g.walk(sid, 4)
    except Exception: continue
    if not w: continue
    for e, c in w[1].items():
        if "FightStatusLogicComponent" in c: owners.setdefault(e, []).append((sid, it))
L = ["# FightStatusLogic statuses", "", "The flow script (filters + handles) has opcodes that are not in the decompiled client, so it is not executed; only recognised patterns are used (mechanics.logic_pattern).", "",
     "| status | decodes? | owners (id type) | flow strings | pattern |", "|---|---|---|---|---|"]
for e in ids:
    try: LY.decode(e, "FightStatusLogic"); d = "yes"
    except Exception as x: d = "no"
    st = sorted(MC.logic_strings(e))
    ow = owners.get(e, [])
    pats = set()
    for sid, it in ow:
        if it == "ActiveSkill":
            p = MC.logic_pattern(sid, 3, X.CURVES)
            if p: pats.add(p[0])
    L.append("| %d | %s | %s | %s | %s |" % (e, d, ", ".join("%s %s" % (a, b.replace("Skill", "")) for a, b in ow[:4]) or "-", ", ".join(st)[:90], ", ".join(sorted(pats)) or "-"))
open(os.path.join(HERE, "out", "logic_flows.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print(len(ids), "statuses")
