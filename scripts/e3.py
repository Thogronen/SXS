import sys, os, json, collections, re, glob
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
nm=lambda i: en(f"item_{i}_name") or f"#{i}"
rr={r["Id"]:r for r in J("TbRewardRuleInfo")}
for rid in range(3200,3221):
    r=rr.get(rid)
    if r: print(rid,"pct",r["Percent"],"cond",r["Condition"],[(nm(a),w,c) for a,w,c in zip(r["IdList"],r["WeightList"],r["CountList"])][:5])
print("--- FreeReward")
for x in J("TbFreeRewardInfo"):
    if "2" in (x["Reward"] or {}): print(" ",x["Id"],x["SourceOperate"],x["Reward"])
print("--- Arena daily (PlanesCount,LastRank)->Award")
for x in J("TbArenaDailyAwardInfo")[:60:6]: print(" ",x["PlanesCount"],x["LastRank"],{nm(int(k)):v for k,v in x["Award"].items()})
