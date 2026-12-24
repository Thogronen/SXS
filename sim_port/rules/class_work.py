r"""Per-class work list: every skill in a class's Skills and FightUsedSkills (TbProfessionBaseInfo), classified by the rule vocabulary.
Unsupported skills are FLAGGED with the missing mechanic, never dropped.
    python sim_port\rules\class_work.py   ->  out\class_work.md, out\class_work.csv
Class names are the in-game names (data\game_names.csv)."""
import os, sys, json, csv, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import graph as g, report_support as R
OUT = os.environ.get("RULES_OUT") or os.path.join(HERE, "out")
NAMES = {}
with open(os.path.join(g.ROOT, "data", "game_names.csv"), encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        if r["group"] == "class": NAMES[r["file_name"]] = r["game_name"]
rules = json.load(open(os.path.join(OUT, "rules_all.json")))      # fifth pass: rows of every class (skills + passives), flagged = reason it has none
done = {int(k) for k in rules["skills"]} | {int(k) for k in rules["charms"]}
flag = {f["id"]: f for f in rules["meta"]["flagged"] if f["category"] != "partial"}
partial = {f["id"]: f for f in rules["meta"]["flagged"] if f["category"] == "partial"}
cats = ["implemented", "fits_db", "fits_hand", "new_mechanic", "out_of_scope", "unknown"]
rows = []; per = {}
for prof, sk, fu in g.q("select Profession, Skills, FightUsedSkills from TbProfessionBaseInfo where Profession not in ('None')"):
    ids = list(dict.fromkeys(json.loads(sk or "[]") + json.loads(fu or "[]")))
    c = collections.Counter(); 
    for sid in ids:
        it = g.q("select ItemType, Name_en from TbItemInfo where ClassId=?", sid)
        it, nm = (it[0] if it else ("?", ""))
        cat, why = R.classify(sid, it)
        if sid in flag: cat, why = flag[sid]["category"], flag[sid]["why"]
        elif sid in done:
            cat, why = "implemented", ["has an interpreter row"]
            row = rules["skills"].get(str(sid)) or rules["charms"].get(str(sid)) or {}
            extra = [k for k in ("buffs", "dots", "noop", "noop_reasons") if row.get(k)]
            if extra: why = ["has an interpreter row (%s)" % ", ".join(extra)]
            if sid in partial: why = why + ["partial: " + "; ".join(partial[sid]["why"])]
        elif cat in ("fits_db", "fits_hand"): cat, why = "new_mechanic", ["no row generated (see rules_all.json meta.flagged)"]
        if cat in ("shape_not_decoded", "no_effect_found", "row_failed", "mode_not_derived"): cat = "unknown"
        c[cat] += 1; rows.append((NAMES.get(prof, prof), sid, nm or "", it, cat, "; ".join(why)))
    per[prof] = (len(ids), c)
L = ["# Work list per class (skills in TbProfessionBaseInfo.Skills + FightUsedSkills)", "",
     "| class | skills | " + " | ".join(cats) + " | fit now |", "|---|---|" + "---|" * (len(cats) + 1)]
for prof, (n, c) in per.items():
    fit = c["implemented"] + c["fits_db"] + c["fits_hand"]
    L.append("| %s | %d | %s | %d%% |" % (NAMES.get(prof, prof), n, " | ".join(str(c[k]) for k in cats), round(100 * fit / n) if n else 0))
tot = collections.Counter()
for _, (n, c) in per.items(): tot.update(c)
L.append("| **all** | %d | %s | %d%% |" % (sum(n for n, _ in per.values()), " | ".join(str(tot[k]) for k in cats), round(100 * (tot["implemented"] + tot["fits_db"] + tot["fits_hand"]) / max(1, sum(n for n, _ in per.values())))))
mech = collections.Counter()
for r in rows:
    if r[4] in ("new_mechanic", "out_of_scope", "unknown"):
        for w in r[5].split("; "): mech[w] += 1
L += ["", "Missing mechanics across all classes (rows needing each):", "", "| mechanic | rows |", "|---|---|"] + ["| %s | %d |" % kv for kv in mech.most_common(12)]
L += ["", "Per-skill rows (flagged, not dropped) are in class_work.csv."]
open(os.path.join(OUT, "class_work.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
with open(os.path.join(OUT, "class_work.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["class", "id", "name", "item_type", "category", "why"]); w.writerows(rows)
print("\n".join(L))
