import sys, os, json, random, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
items={i["ClassId"]:i for i in J("TbItemInfo")}
nm=lambda i: en(f"item_{i}_name") or items.get(i,{}).get("Name") or f"#{i}"
rr={r["Id"]:r for r in J("TbRewardRuleInfo")}
mat={m["ClassId"]:m for m in J("TbMopUpMaterialInfo")}
def pick(rid):
    r=rr[rid]; return random.choices(range(len(r["IdList"])),weights=r["WeightList"])[0]
def reward(rids):
    out=collections.Counter()
    for rid in rids:
        r=rr[rid]; i=pick(rid); out[nm(r["IdList"][i])]+=r["CountList"][i]
    return out
ATK,CR,CP,FL=10,0.20,0.50,0.1
def run_material(mid):
    m=mat[mid]; tot=collections.Counter(); hits=0
    if m["Durability"]<=0: tot+=reward(m["BreakRewardIds"]); return tot,0
    d=m["Durability"]
    while d>0:
        dmg=ATK*random.uniform(1-FL,1+FL)
        if random.random()<CR: dmg*=1+CP
        d-=int(dmg+0.5); hits+=1; tot+=reward(m["AttackRewardIds"])
    tot+=reward(m["BreakRewardIds"]); return tot,hits
random.seed(7); N=20000
print("assumptions: attack 10, crit 20% x1.5, +-10% spread (class-100 level curve is flat); yield boost not applied\n")
for d in J("TbMopUpDungeonInfo"):
    rule=rr[d["GenerateMaterialRuleId"]]; tool=nm(int(next(iter(d["CostDict"]))))
    tot=collections.Counter(); hs=0
    for _ in range(N):
        i=pick(d["GenerateMaterialRuleId"]); t,h=run_material(rule["IdList"][i]); tot+=t; hs+=h
    print(f'{d["Type"]:<20} per 1 {tool}: avg hits {hs/N:.1f} | expected yield', {k:round(v/N,1) for k,v in tot.most_common()})
