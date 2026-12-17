import sys, os, json, csv, re, glob
W=sys.argv[1]
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
TPL=["item_{}_name","stage_{}_name","entity_{}_name","pet_{}_name","equip_suit_{}","treasure_{}_func_desc","npc_adventure_travel_name_{}","monster_{}","skill_recommend_name_{}","equip_attributes_{}_desc","map_{}_desc","achievement_group_{}"]
out=os.path.join(W,"exports"); os.makedirs(out,exist_ok=True)
idf=lambda k: k=="Id" or k.endswith("Id") or k=="ClassId"
def flat(v):
    return json.dumps(v,ensure_ascii=False,separators=(",",":")) if isinstance(v,(dict,list)) else v
n=0; named=0; tot=0
for f in sorted(glob.glob(os.path.join(W,"json","*.json"))):
    tn=os.path.basename(f)[:-5]; rows=json.load(open(f,encoding="utf-8"))
    if not isinstance(rows,list) or not rows or not isinstance(rows[0],dict): continue
    cols=list(rows[0].keys()); cnt=0
    with open(os.path.join(out,tn+".csv"),"w",newline="",encoding="utf-8-sig") as fh:
        w=csv.writer(fh); w.writerow(["name_en"]+cols)
        for r in rows:
            name=None
            if tn=="TbMapRegionInfo": name=en(f'region_{r.get("ClassId")}_{r.get("Region")}')
            if not name:
                for k,v in r.items():
                    if idf(k) and isinstance(v,int) and not isinstance(v,bool):
                        for t in TPL:
                            name=en(t.format(v))
                            if name: break
                    if name: break
            tot+=1; named+= bool(name); cnt+= bool(name)
            w.writerow([name or ""]+[flat(r.get(c)) for c in cols])
    n+=1
print("tables exported",n,"rows",tot,"rows with an English name",named)
