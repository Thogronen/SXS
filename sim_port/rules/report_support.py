r"""Which skills / charms / passives of the WHOLE database fit the rule vocabulary?  ->  out\support_report.md, out\support_all.csv

Classification of every TbSkillInfo row by the component types found by walking its entity graph (graph.py):
  fits_db        every component is structural or in the vocabulary, and every number is in the tables (element still hand)
  fits_hand      in the vocabulary, but some parameter is not in the tables (pull distance, chain, burn size ...)
  new_mechanic   needs a mechanic the interpreter does not have (summon unit, timed buff, shield, heal, damage reaction, DoT tick ...)
  out_of_scope   only matters when monsters deal damage to the player (the sim ignores incoming damage): shields, heal, cure, reflect
  unknown        no entity / layout not decoded / walk found nothing
"""
import sys, os, json, csv, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import graph as g
OUT = os.environ.get("RULES_OUT") or os.path.join(HERE, "out")

STRUCT = {"Action", "FightStatus", "FightSkill", "FightGameplayTag", "StatusEnd", "StatusAutoRemove", "FightStatusDie", "StatusStackCount"}
VOCAB_DB = {"FightHitFixed": "hit shape (fixed cells)", "FightDamage": "damage hit", "FightHitRandomTarget": "waves (random sub-hits)",
            "FightStatusHitSkill": "trigger: extra hit on a technique hit", "FightStatusHitDmgAddPer": "modifier: damage per status",
            }
VOCAB_HAND = {"<status on hit>": "status effect on hit (kind/duration not decoded; chance is)"}
VOCAB_DB.update({"FightHitChained": "chain hits (jumps from the linked hit entities, third pass)", "FightActionSkillMove": "pull (area from the damage-less hit, third pass)",
                 "FightStatusHitScope": "trigger on cast (chance, element filter decoded, third pass)", "FightStatusDamageFalloff": "damage falloff per repeat (percent decoded)"})
OUT_SCOPE = {"FightStatusShieldPersistent": "shield", "FightStatusDamageSkill": "reaction when damaged", "FightStatusDamageRemove": "damage reaction",
             "FightStatusDamageProcess": "incoming damage rule", "FightStatusHitApplyDamage": "damage reaction", "FightStatusCureReduce": "heal modifier"}
NEW = {"<timed/conditional stat status>": "timed or conditional stat buff/debuff", "FightHitSummon": "summon a unit", "<UnitEntity>": "summoned / spawned unit", "FightStatusRoundStart": "tick every round (DoT/HoT/regen)",
       "FightStatusLogic": "scripted status logic", "FightStatusMoveNear": "unit AI movement", "FightStatusStart": "effect at fight start"}

COVERED = {"FightStatusActionStart", "timed or conditional stat buff/debuff", "tick every round (DoT/HoT/regen)", "shield", "reaction when damaged", "damage reaction", "incoming damage rule", "heal modifier", "summon a unit", "summoned / spawned unit"}   # ops added in the fifth pass (mechanics.py)

def classify(sid, item_type):
    r = g.walk(sid)
    pf = g.q("select PassivePropFactors, EcEntityId from TbSkillInfo where ClassId=?", sid)
    has_prop = bool(pf and json.loads(pf[0][0] or "{}"))
    if not r or not r[0]:
        if has_prop: return "fits_db", ["PassivePropFactors (stat charm)"]
        return "unknown", ["no entity"]
    comps = collections.Counter()
    for e, cs in r[1].items():
        for c in cs: comps[c.replace("Component", "")] += 1
    names = set(comps) - {"GridTransform", "Transform"}
    if has_prop: names.add("FightStatusProp")
    if len(r[1]) <= 1 and not (names - STRUCT): return ("fits_db", ["PassivePropFactors (stat charm)"]) if has_prop else ("unknown", ["entity has no decoded component"])
    why = []
    if "FightStatusProp" in names:
        if has_prop: pass
        else:
            hit_st = any(g.damage_statuses(d) for e in r[1] for h in (g.skill_hits(e) if "FightSkillComponent" in g.ENT.get(e, {}) else []) for d in [g.damage_id(h)] if d)
            if hit_st: names.add("<status on hit>")
            else: names.add("<timed/conditional stat status>")
        names.discard("FightStatusProp")
    new = names & set(NEW); oos = names & set(OUT_SCOPE); hand = names & set(VOCAB_HAND)
    unk = names - STRUCT - set(VOCAB_DB) - set(VOCAB_HAND) - set(OUT_SCOPE) - set(NEW)
    if new or unk: return "new_mechanic", sorted(NEW[n] for n in new) + sorted(OUT_SCOPE[n] for n in oos) + sorted(unk)
    if oos and not (names & set(VOCAB_DB) - {"FightDamage", "FightHitFixed"}) and "FightDamage" not in names: return "out_of_scope", sorted(OUT_SCOPE[n] for n in oos)
    if oos: return "new_mechanic", sorted(OUT_SCOPE[n] for n in oos)
    if hand: return "fits_hand", sorted(VOCAB_HAND[n] for n in hand)
    return "fits_db", sorted(VOCAB_DB[n] for n in names & set(VOCAB_DB))

def main():
    rows = g.q("select s.ClassId, i.ItemType, i.Name_en, s.UserType, i.Quality from TbSkillInfo s left join TbItemInfo i on i.ClassId=s.ClassId order by 1")
    res = []
    RA = json.load(open(os.path.join(OUT, "rules_all.json")))      # rows of the fifth pass (every class); flagged = no row, with the reason
    done = {int(k) for k in RA["skills"]} | {int(k) for k in RA["charms"]}
    flag = {f["id"]: f for f in RA["meta"]["flagged"] if f["category"] != "partial"}
    for sid, it, nm, ut, ql in rows:
        cat, why = classify(sid, it)
        if sid in flag: cat, why = flag[sid]["category"], flag[sid]["why"]
        elif sid in done: cat, why = "implemented", ["has an interpreter row today (%s)" % cat]
        res.append((sid, it or "?", nm or "", ut, cat, "; ".join(why)))
    with open(os.path.join(OUT, "support_all.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "item_type", "name", "user_type", "category", "why"]); w.writerows(res)
    cats = ["implemented", "fits_db", "fits_hand", "new_mechanic", "out_of_scope", "unknown"]
    by = collections.defaultdict(collections.Counter)
    for r in res: by[r[1]][r[4]] += 1
    L = ["# Rule-vocabulary coverage of the whole skill table (%d rows)" % len(res), "",
         "| item type | rows | " + " | ".join(cats) + " |", "|---|---|" + "---|" * len(cats)]
    tot = collections.Counter()
    for it, c in sorted(by.items(), key=lambda kv: -sum(kv[1].values())):
        L.append("| %s | %d | %s |" % (it, sum(c.values()), " | ".join(str(c[k]) for k in cats))); tot.update(c)
    L.append("| **all** | %d | %s |" % (len(res), " | ".join(str(tot[k]) for k in cats)))
    L += ["", "`fits_db`: the element is read from the skill entity (FightSkillComponentInfo.Key5); the hit-to-area mode is derived from the hit entities. Still hand for a new skill: nothing, unless it needs a status effect kind or a new mechanic. Third pass: chain, pull, burn-zone and falloff components count as in the vocabulary.", ""]
    for it in ("ActiveSkill", "PassiveSkill"):
        L += ["## Player %s rows (%d)" % (it, sum(by[it].values())), "", "| id | name | category | why |", "|---|---|---|---|"]
        for r in res:
            if r[1] == it and r[4] not in ("fits_db", "implemented"): L.append("| %s | %s | %s | %s |" % (r[0], r[2], r[4], r[5]))
        L.append("")
    # mechanics ranking
    mech = collections.Counter()
    for r in res:
        if r[1] in ("ActiveSkill", "PassiveSkill") and r[4] in ("new_mechanic", "out_of_scope", "shape_not_decoded", "partial"):
            for w in r[5].split("; "): mech[w] += 1
    L += ["## Missing mechanics, by number of player techniques/charms that need them (component type or mechanic)", "", "| mechanic | rows |", "|---|---|"]
    L += ["| %s | %d |" % kv for kv in mech.most_common(15)]
    open(os.path.join(OUT, "support_report.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L[:30]))
    print("\n".join(L[-20:]))

if __name__ == "__main__":
    main()
