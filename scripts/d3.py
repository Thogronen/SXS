import sys, os, json, random, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
items={i["ClassId"]:i for i in J("TbItemInfo")}
nm=lambda i: en(f"item_{i}_name") or items.get(i,{}).get("Name") or f"#{i}"
rr={r["Id"]:r for r in J("TbRewardRuleInfo")}
LN={r["Id"]:r["Nums"] for r in J("TbLevelNumber")}
mat={m["ClassId"]:m for m in J("TbMopUpMaterialInfo")}
RANKS={"Norank":1,"Blackiron1":2,"Blackiron2":3,"Blackiron3":4,"Bronze1":5,"Bronze2":6,"Bronze3":7,"Silver1":8,"Silver2":9,"Silver3":10,"Gold1":11,"Gold2":12,"Gold3":13,"Saint1":14}
def scale(rule,i,rank):
    ids=rule.get("SubRankCountId") or []
    sid=ids[i] if i<len(ids) else (ids[0] if len(ids)==1 else 0)
    return LN[sid][rank] if sid>0 else 1
def reward(rids,rank):
    out=collections.Counter()
    for rid in rids:
        r=rr[rid]; i=random.choices(range(len(r["IdList"])),weights=r["WeightList"])[0]
        out[nm(r["IdList"][i])]+=r["CountList"][i]*scale(r,i,rank)
    return out
def pick(rid): r=rr[rid]; return random.choices(range(len(r["IdList"])),weights=r["WeightList"])[0]
ATK,CR,CP,FL=10,0.20,0.50,0.1
def run(mid,rank):
    m=mat[mid]; tot=collections.Counter(); hits=0
    if m["Durability"]<=0: tot+=reward(m["BreakRewardIds"],rank); return tot
    d=m["Durability"]
    while d>0:
        dmg=ATK*random.uniform(1-FL,1+FL)
        if random.random()<CR: dmg*=1+CP
        d-=int(dmg+0.5); tot+=reward(m["AttackRewardIds"],rank)
    tot+=reward(m["BreakRewardIds"],rank); return tot
random.seed(11); N=4000
print("scaler ids used by MR rules:",sorted({tuple(rr[r]["SubRankCountId"] or []) for m in mat.values() for r in m["AttackRewardIds"]+m["BreakRewardIds"]}))
print("scale class 6 by rank:",{k:LN[6][v] for k,v in RANKS.items()})
for rank in ("Norank","Blackiron1","Blackiron3","Bronze1","Silver1","Gold1","Saint1"):
    row=[]
    for d in J("TbMopUpDungeonInfo"):
        rule=rr[d["GenerateMaterialRuleId"]]; tot=collections.Counter()
        for _ in range(N): tot+=run(rule["IdList"][pick(d["GenerateMaterialRuleId"])],RANKS[rank])
        main=max(tot,key=tot.get); row.append(f"{main} {tot[main]/N:,.0f}")
    print(f"{rank:<11}"," | ".join(row))
