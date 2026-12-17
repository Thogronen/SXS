import sys, os, json
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
items={i["ClassId"]:i for i in J("TbItemInfo")}
nm=lambda i: en(f"item_{i}_name") or items.get(i,{}).get("Name") or f"#{i}"
rr={r["Id"]:r for r in J("TbRewardRuleInfo")}
def rule(i):
    r=rr.get(i)
    if not r: return None
    tot=sum(r["WeightList"]) or 1
    return {"pct":r["Percent"],"cond":r["Condition"],"items":[(nm(a),w,round(100*w/tot,1),c) for a,w,c in zip(r["IdList"],r["WeightList"],r["CountList"])]}
for m in J("TbMopUpDungeonInfo"):
    print("MopUp",m["Id"],m["Type"],"cost",{nm(int(k)):v for k,v in m["CostDict"].items()},"unlock stages",len(m["UnlockStages"]),"| yield-boost prop:",m["AddtionAwardProp"])
    print("   generate rule",m["GenerateMaterialRuleId"],rule(m["GenerateMaterialRuleId"]))
mats={x["ClassId"]:x for x in J("TbMopUpMaterialInfo")}
for cid in sorted(mats)[:17]:
    x=mats[cid]; 
    for k in ("AttackRewardIds","BreakRewardIds"):
        for rid in x[k]:
            rl=rule(rid); 
            if rl: print(f"  material {cid} {k} rule {rid}: {rl['items']}")
