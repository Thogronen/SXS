import sys, os, json, re, csv, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
tr=[r for r in J("TbTreasureInfo") if "HangUp" in json.dumps(r)]
print("treasure fields:",list(tr[0].keys()))
for r in tr[:2]: print(json.dumps(r,ensure_ascii=False)[:900])
print([ (r.get("ClassId"),r.get("EffectPropTypes")) for r in tr])
print("\nlevel_props rows with HangUp:", sum(1 for row in csv.DictReader(open(os.path.join(W,"level_props.csv"),encoding="utf-8")) if "HangUp" in row["prop"]))
# legion
for n,key in (("TbLegionMapHangUpToolInfo","Prop"),("TbLegionMapSkillStudyLevelInfo","Props")):
    print(n,[ (r.get("ToolId") or r.get("SkillClassId"),r.get("Level"),r[key]) for r in J(n) if "HangUp" in json.dumps(r[key])][:6])
print("periodic cards:",[(r["Id"],r["PeriodicDuration"],r["ExtraProps"]) for r in J("TbPeriodicCardPayInfo")])
