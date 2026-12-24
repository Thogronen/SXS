r"""Summon skills of every class with the decoded summon config (unit entity, config class, life from the status duration, stat rows).  -> out\summons.md
NOT simulated: unit AI, unit skills and the stat inheritance formula are not traced (the interpreter counts a summon cast as 'unsupported', as before)."""
import os, sys, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import graph as g, layout as LY, mechanics as MC, desc as DS
rows = list(csv.reader(open(os.path.join(HERE, "out", "class_work.csv"), encoding="utf-8")))[1:]
seen = set(); L = ["# Summon skills (decoded config, not simulated)", "", "| skill | class | unit | config | life (turns) | additive stat row (TbSummonMonsterAdditive) | text |", "|---|---|---|---|---|---|---|"]
for cl, sid, nm, it, cat, why in rows:
    sid = int(sid)
    if sid in seen or it != "ActiveSkill": continue
    seen.add(sid); ec = g.q("select EcEntityId from TbSkillInfo where ClassId=?", sid)[0][0]
    a = MC.analyze_active(sid, ec, 3, {})
    for s in a["summons"]:
        life = None
        for st in s["status"] or []:
            try: life = LY.decode(st, "FightStatusComponent")["DurationRound"]
            except Exception: pass
        add = g.q("select PropAdditions from TbSummonMonsterAdditive where ClassId=?", s["unit"])
        L.append("| %s (%d) | %s | %s | %s | %s | %s | %s |" % (nm, sid, cl, s["unit"], s["cfg"] + (" (resolved)" if s.get("guess") else ""), life, (add[0][0][:70] if add else "-"), DS.func(sid)[:90]))
open(os.path.join(HERE, "out", "summons.md"), "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L[:12]), len(L) - 4, "summon hits")
