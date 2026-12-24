r"""What makes up each monster of the 5 sim stages (and, with --all, all 471): active skills, passive skills, deactive passives, resilience bar, HP phases, extra props.
Every skill is classified with the support classifier plus the scripted-status check, so the report says exactly which parts the rules engine can already read and which flows it cannot.
Writes out\monsters.md (+ out\monsters.csv). Read-only."""
import os, sys, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import graph as g, report_support as RS, mechanics as MC, extract_rules as X, desc as DS
STAGES = {"farm wolves": 62044, "farm rider pack": 63044, "slime boss pack": 1242, "Golem": 64044, "Geocrusher": 30105}
ALL = "--all" in sys.argv
def mids_of(stage):
    w = json.loads(g.q("select WaveMonsterIds from TbStageInfo where Id=?", stage)[0][0] or "[]")
    return [m for wave in w for m in wave]
def jl(x):
    try: return json.loads(x or "[]") or []
    except Exception: return []
mon = {}
if ALL: mon = {r[0]: ["all"] for r in g.q("select Id from TbMonsterInfo")}
else:
    for n, st in STAGES.items():
        for m in mids_of(st): mon.setdefault(m, []).append(n)
import layout as LY
ELN = {100: "Wind", 101: "Water", 102: "Fire", 103: "Light", 104: "Dark", 200: "Abyss"}
def element_passive(sid):
    """FightStatusDamageElement of a passive, decoded: 'Light -20% taken, Dark +20% taken' (value > 0 = less damage taken, 1.0 = immune)"""
    try: w = g.walk(sid, 3)
    except Exception: return None
    out = []
    for e, cs in (w[1].items() if w else []):
        if "FightStatusDamageElementComponent" in cs:
            try: v = LY.decode(e, "FightStatusDamageElement")
            except Exception: return "decode failed"
            for x in v["ElementInfos"]:
                f = x["Value"]; out.append("%s %s" % (ELN.get(x["ElementType"], x["ElementType"]), "immune" if f >= 1 else ("%+d%% taken" % round(-100 * f))))
    return ", ".join(out) or None
def skill_info(sid):
    it = g.q("select ItemType, Name_en from TbItemInfo where ClassId=?", sid); it, nm = it[0] if it else ("?", "")
    try: cat, why = RS.classify(sid, it)
    except Exception as e: cat, why = "classify_failed", [str(e)[:60]]
    lp = None
    if "scripted status logic" in why:
        lp = MC.logic_pattern(sid, 3, X.CURVES)
        if lp: why = [w for w in why if w != "scripted status logic"]; why.append("scripted status: recognised as " + lp[0])
    if cat == "new_mechanic" and set(why) <= set(RS.COVERED): cat = "fits_db"
    # monsters hit back: the player-side "recorded no-op" mechanics are real effects here, so they are not plain damage skills
    NEED = {"reaction when damaged", "damage reaction", "shield", "incoming damage rule", "heal modifier", "incoming damage reduction", "HP floor (survival)", "on death (survival)"}
    parts = [w.strip() for w in why for w in w.split(";")] if False else [x.strip() for w in why for x in w.split(";")]
    if cat == "fits_db" and any(x in NEED for x in parts): cat = "needs_survival_model"
    if "status effect on hit (kind/duration not decoded" in " ".join(parts) or "chance is)" in parts: cat = "needs_status_decode" if cat in ("fits_db", "fits_hand") else cat
    if cat == "needs_status_decode" and it in ("MonsterActiveSkill", "ActiveSkill"):        # the old classifier cannot see the status; the mechanics decoder can
        try:
            a = MC.analyze_active(sid, g.q("select EcEntityId from TbSkillInfo where ClassId=?", sid)[0][0], 3, X.CURVES)
            if (a["buffs"] or a["dots"]) and not a["unsupported"]:
                cat = "fits_db"; parts.append("status decoded: " + "; ".join("%s %s for %s turns" % (b["target"], ",".join("%s %+g" % (m["prop"], m["val"]["v"]) for m in b["mods"]) or "no modelled prop", b["rounds"]["v"]) for b in a["buffs"]) + (" (monster skill rank unknown: curve value 1.0)" if any("missing" in m["val"]["ref"] for b in a["buffs"] for m in b["mods"]) else ""))
                why = parts
        except Exception: pass
    el = element_passive(sid)
    if el: cat = "fits_db" if cat == "new_mechanic" and set(parts) <= {"FightStatusDamageElement"} else cat; parts.append("element: " + el); why = parts
    desc = (DS.func(sid) or DS.entry(sid) or "")[:140].replace("\n", " ")
    return dict(id=sid, name=nm, type=it, cat=cat, why="; ".join(why), desc=desc)
rows, L = [], ["# Monsters of the sim stages: skills, passives and what can be read", "",
               "category: fits_db = the rules engine reads it (damage skills with table numbers); new_mechanic = needs a mechanic that is flagged or not built; the `why` column names it.",
               "'scripted status logic' = a FightStatusLogic flow whose opcodes are not in the client: not decoded.", ""]
for mid, where in mon.items():
    r = g.q("select Memo_en, TempEntityId, MonsterType from TbMonsterInfo where Id=?", mid)
    if not r: continue
    nm, te, mt = r[0]
    grp = g.q("select GroupNo, ActiveSkills, PassiveSkills, DeactivePassiveSkills, HpPliesId, ResilienceInfo, ExtraProps from TbMonsterGroupInfo where MonsterId=? order by GroupNo", mid)
    L += ["## %s (%d, %s) - %s" % (nm, mid, mt, ", ".join(where)), ""]
    for gno, act, pas, dea, hpp, res, ext in grp:
        if gno not in (0, 1): continue
        L.append("group %d: HP phases id %s; resilience %s; extra props %s" % (gno, hpp, (res or "none")[:90], (ext or "none")[:90]))
        L += ["", "| kind | id | name | category | reading | text |", "|---|---|---|---|---|---|"]
        for kind, lst in (("active", jl(act)), ("passive", jl(pas)), ("deactive passive", jl(dea))):
            for sid in lst:
                s = skill_info(sid); rows.append(dict(monster=nm, monster_id=mid, group=gno, kind=kind, **s))
                L.append("| %s | %d | %s | %s | %s | %s |" % (kind, sid, s["name"] or "-", s["cat"], s["why"] or "ok", s["desc"].replace("|", "/")))
        L.append("")
open(os.path.join(HERE, "out", "monsters_all.md" if ALL else "monsters.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
with open(os.path.join(HERE, "out", "monsters_all.csv" if ALL else "monsters.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["monster", "monster_id", "group", "kind", "id", "name", "type", "cat", "why", "desc"]); w.writeheader(); w.writerows(rows)
import collections
print(len(mon), "monsters,", len(rows), "skill entries")
c = collections.Counter((r["kind"], r["cat"]) for r in rows); print(dict(c))
w = collections.Counter(x.strip() for r in rows for x in r["why"].split(";") if x.strip()); print(w.most_common(14))
