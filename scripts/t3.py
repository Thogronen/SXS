import sys, os, json, glob, re, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3"); zh=lambda k:(R.get(k) or {}).get("7ede7d76")
items={i["ClassId"]:i for i in J("TbItemInfo")}
print("Ganwu check: item for station 8:",[ (i,en(f"item_{i}_name"),zh(f"item_{i}_name")) for i in (92,93,94,95,96) if i in items][:0])
tr=[t for t in J("TbTreasureInfo") if any("HangUp" in p for p in t["LevelPropTypes"])]
print("treasures:",len(tr))
ids={}
for t in tr: ids[t["ClassId"]]=("treasure",t["ClassId"]); ids[t["TreasurePieceId"]]=("piece",t["ClassId"])
hits=collections.defaultdict(lambda: collections.defaultdict(set))
def walk(x,tn,path=""):
    if isinstance(x,bool): return
    if isinstance(x,int):
        if x in ids: hits[ids[x]][tn].add(path)
    elif isinstance(x,list):
        for y in x: walk(y,tn,path)
    elif isinstance(x,dict):
        for k,y in x.items():
            if k.isdigit() and int(k) in ids: hits[ids[int(k)]][tn].add(path+"/<key>")
            walk(y,tn,k)
for f in glob.glob(os.path.join(W,"json","*.json")):
    tn=os.path.basename(f)[:-5]
    if tn in ("TbTreasureInfo","TbItemInfo"): continue
    walk(json.load(open(f,encoding="utf-8")),tn)
for t in tr:
    cid=t["ClassId"]; it=items.get(cid,{}); pc=items.get(t["TreasurePieceId"],{})
    tabs=sorted(set(list(hits[("treasure",cid)])+list(hits[("piece",cid)])))
    print(f'{cid} {en(f"item_{cid}_name") or it.get("Name")!r:<28} q={it.get("Quality")} limited={t["IsLimited"]} shown={t["ObtainedShow"]} tables={tabs[:8]}')
print("\n'Material Realm' strings:",[ (h[:0],t) for h,t in []])
en_pack=json.load(open(os.path.join(W,"text","5eaa2fd3.json"),encoding="utf-8"))["hash"]
m=[t for t in en_pack.values() if re.search(r"Material Realm|Materials? Realm",t)]
print(len(m),"strings mention it; samples:",m[:5])
