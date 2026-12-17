import sys, os, json, re, collections, csv
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
items={i["ClassId"]:i for i in J("TbItemInfo")}
for i in (120,150,92250,92251,92252,92253): 
    it=items.get(i); print("item",i,"=",(en(f"item_{i}_name") or (it and it["Name"])),"| type",it and it["ItemType"],"| quality",it and it["Quality"])
pat=re.compile(r'HangUp')
def hu(d): return {k:v for k,v in d.items() if pat.search(k)} if isinstance(d,dict) else {}
print("\n-- TbTreasureInfo rows with idle props (sample)")
tr=J("TbTreasureInfo"); n=0
def find(x,path=""):
    out=[]
    if isinstance(x,dict):
        for k,v in x.items():
            if pat.search(k) and isinstance(v,(int,float)): out.append((path+"/"+k,v))
            out+=find(v,path+"/"+k)
    elif isinstance(x,list):
        for j,y in enumerate(x): out+=find(y,path+f"[{j}]")
    elif isinstance(x,str) and pat.search(x): out.append((path,x))
    return out
rows=[(r.get("ClassId") or r.get("Id"),find(r)) for r in tr]; rows=[r for r in rows if r[1]]
print(len(rows),"treasures carry idle props; first 4:",[(i,en(f"treasure_{i}_func_desc"),f[:3]) for i,f in rows[:4]])
for name in ("TbLegionMapHangUpToolInfo","TbLegionMapSkillStudyLevelInfo","TbPeriodicCardPayInfo","TbLegionPropInfo","TbLegionMapHangUpInfo"):
    d=J(name); rs=[(r,find(r)) for r in d]; rs=[x for x in rs if x[1]]
    print("\n--",name,len(d),"rows,",len(rs),"with idle props; sample:",json.dumps(rs[0][1][:3],ensure_ascii=False) if rs else None)
    if rs: print("   row keys:",[k for k in rs[0][0].keys()][:12])
print("\n-- TbOutputAdditionInfo (all):")
for r in J("TbOutputAdditionInfo"): print("  ",r["ClassId"],r["OutputActionType"],r["OutputGroupType"],r["ShowGroupKey"],r["OutputAdditionPropType"],r["OutputAdditionPropVal"]/10000)
print("\n-- items with idle props:",[(r["ClassId"],find(r)) for r in J("TbItemInfo") if find(r)])
# level_props: any idle props?
c=collections.Counter()
for row in csv.DictReader(open(os.path.join(W,"level_props.csv"),encoding="utf-8")):
    if pat.search(row["prop"]): c[row["prop"]]+=1
print("\nlevel_props rows with idle props:",dict(c) or None)
