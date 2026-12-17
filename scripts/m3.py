import sys, os, json, glob, csv, re, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
items={i["ClassId"]:i for i in J("TbItemInfo")}
nm=lambda i: en(f"item_{i}_name") or items.get(i,{}).get("Name") or f"#{i}"
print("MATERIALS (durability, can_count, needs_cost, per-hit item x qty, break item x qty)")
rr={r["Id"]:r for r in J("TbRewardRuleInfo")}
def fmt(ids):
    out=[]
    for rid in ids:
        r=rr.get(rid)
        if r:
            t=sum(r["WeightList"]) or 1
            out.append("/".join(f"{nm(a)}x{c}@{round(100*w/t)}%" for a,w,c in zip(r["IdList"],r["WeightList"],r["CountList"])))
    return " + ".join(out) or "-"
for x in J("TbMopUpMaterialInfo"):
    print(f' {x["ClassId"]} {nm(x["ClassId"])!r:<30} dur={x["Durability"]:<4} count={x["CanCount"]!s:<5} cost={x["NeedCost"]!s:<5} hit: {fmt(x["AttackRewardIds"]):<50} break: {fmt(x["BreakRewardIds"])}')
pat=re.compile(r'MopUp\w*(Attack|CritRate|CritPower|OutputAddRate)\w*|\w*MaterialOutputAddRate|RoughRefineStoneOutputAddRate')
src=collections.Counter()
def walk(x,tn):
    if isinstance(x,str):
        for m in pat.finditer(x): src[(tn,m.group())]+=1
    elif isinstance(x,list):
        for y in x: walk(y,tn)
    elif isinstance(x,dict):
        for k,y in x.items():
            for m in pat.finditer(k): src[(tn,m.group())]+=1
            walk(y,tn)
for f in glob.glob(os.path.join(W,"json","*.json")): walk(json.load(open(f,encoding="utf-8")),os.path.basename(f)[:-5])
print("\nTables granting mop-up stats:"); 
by=collections.defaultdict(dict)
for (tn,p),n in src.items(): by[tn][p]=n
for tn,d in sorted(by.items(),key=lambda x:-sum(x[1].values()))[:12]: print(" ",tn,d)
c=collections.Counter(); 
for r in csv.DictReader(open(os.path.join(W,"level_props.csv"),encoding="utf-8")):
    if pat.search(r["prop"]): c[(r["class_id"],r["prop"])]+=1
print("level_props classes with mop-up stats:",sorted({k[0] for k in c})[:20], sorted({k[1] for k in c})[:12])
