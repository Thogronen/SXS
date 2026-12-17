import sys, os, json, csv, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
gs=J("TbGameSettings")[0]; slot=gs.get("TreasureSlotPropAddRate"); print("TreasureSlotPropAddRate =",slot)
D=collections.defaultdict(dict)
need=set()
tr=[t for t in J("TbTreasureInfo") if any("HangUp" in p for p in t["LevelPropTypes"]+t["EffectPropTypes"])]
for t in tr: need|=set(t["LevelPropId"].values())|{t["StarScalePropId"]}
for r in csv.DictReader(open(os.path.join(W,"level_props.csv"),encoding="utf-8")):
    c=int(r["class_id"])
    if c in need and "HangUp" in r["prop"] or (c in need and False): D[(c,r["prop"])][int(r["level"])]=int(r["value_raw"])
print(f"{'id':>6} {'name':<26}{'prop':<28}{'level classes (season0..7)':<26}{'starMax':>7}")
for t in tr:
    cid=t["ClassId"]; name=en(f"item_{cid}_name") or "?"
    p=[p for p in t["LevelPropTypes"] if "HangUp" in p]
    lc=sorted(set(t["LevelPropId"].values()))
    print(f"{cid:>6} {name:<26}{','.join(p):<28}{str(lc):<26}{t['StarMax']:>7}")
t=tr[0]; p=t["LevelPropTypes"][0]; c=sorted(set(t["LevelPropId"].values()))[0]
cur=D[(c,p)]; print("\nexample",t["ClassId"],en(f'item_{t["ClassId"]}_name'),"level class",c,p,"value by level (percent):",{l:cur[l]/100 for l in sorted(cur)[:6]},"... max level",max(cur),"->",cur[max(cur)]/100)
star=D[(t["StarScalePropId"],p)]; print("star scale class",t["StarScalePropId"],p,"by star:",{s:star[s]/10000 for s in sorted(star)})
