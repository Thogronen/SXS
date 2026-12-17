import sys, os, json, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
for k in ("item_120_name","item_150_name","Efurniture.Cart","Efurniture.Bed","Efurniture.FruitTree","item_92250_name","item_92251_name","item_92252_name","item_92253_name","item_42000_name","item_42001_name","item_50_name"): print(k,"=",en(k))
lv={r["Level"]:r["LevelNum"] for r in J("TbFurnitureLevelRuleInfo") if r["Id"]==2}
print("Bed LevelNum (rule 2) levels 1-30:",[lv[i] for i in range(1,31)])
print("jumps >=1.5x between consecutive levels (rule 2):",[(i,lv[i-1],lv[i]) for i in range(2,120) if lv.get(i) and lv[i]/lv[i-1]>=1.5][:12])
reg=J("TbMapRegionInfo")
byMap=collections.defaultdict(list)
for r in reg:
    d=r.get("GoddessActivePropAwardDict") or {}
    if d: byMap[r["ClassId"]].append((r["Region"],r["Level"],r["SubRank"],d.get("HangUpExpAddPercent"),d.get("HangUpWoodAddPercent"),r["FastStageCombatRating"]))
print("maps with statue regions",len(byMap))
for m in sorted(byMap)[:4]:
    print(" map",m,"regions:",len(byMap[m])," first 8 (region,lvl,subrank,exp,wood,rating):",byMap[m][:8])
vals=collections.Counter(v[3] for x in byMap.values() for v in x); print("EXP bonus value histogram:",vals.most_common(8))
