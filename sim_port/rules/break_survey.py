r"""Which skills have hits flagged IsBreakResilience (FightHitBaseComponentInfo.Key17)? Writes out\break_hits.md. Read-only."""
import os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import graph as g, layout as LY
rows = g.q("select s.ClassId, i.ItemType, i.Name_en, s.EcEntityId from TbSkillInfo s join TbItemInfo i on i.ClassId=s.ClassId")
hit = collections.defaultdict(list); n = 0; fail = 0
for sid, it, nm, ec in rows:
    if not ec: continue
    try: sk = LY.decode(ec, "FightSkillComponent")
    except Exception: fail += 1; continue
    if not sk: continue
    for h in sk["HitList"]:
        hid = h["ClassId"]
        for c in g.comps(hid):
            if c.startswith("FightHit") and c.endswith("Component"):
                v = None
                for mode in ("unique", "all"):
                    LY.GUESS_MODE = mode
                    try: v = LY.decode(hid, c); break
                    except Exception: pass
                LY.GUESS_MODE = "unique"
                if not v: fail += 1; continue
                n += 1
                if v.get("IsBreakResilience"): hit[(sid, it, nm)].append(hid)
c = collections.Counter(k[1] for k in hit)
L = ["# Hits flagged IsBreakResilience", "", "%d skills, %d hits decoded, %d not decodable. Skills with a break hit by type: %s" % (len(rows), n, fail, dict(c)), "", "| id | type | name | break hits |", "|---|---|---|---|"]
for (sid, it, nm), h in sorted(hit.items(), key=lambda x: (x[0][1], x[0][0])): L.append("| %s | %s | %s | %d |" % (sid, it, nm, len(h)))
open(os.path.join(HERE, "out", "break_hits.md"), "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L[:3])); print(c)
