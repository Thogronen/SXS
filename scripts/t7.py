import sys, os, json, glob, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
items={i["ClassId"]:i for i in J("TbItemInfo")}
tr=[t for t in J("TbTreasureInfo") if any("HangUp" in p for p in t["LevelPropTypes"])]
pieces={t["TreasurePieceId"]:t["ClassId"] for t in tr}; tids={t["ClassId"] for t in tr}
rules=collections.defaultdict(set)
for r in J("TbRewardRuleInfo"):
    for i in r["IdList"]:
        if i in pieces: rules[r["Id"]].add(pieces[i])
        elif i in tids: rules[r["Id"]].add(i)
print("reward rules containing an idle treasure or its shard:",len(rules),"covering",len(set().union(*rules.values())) if rules else 0,"treasures")
ref=collections.defaultdict(lambda: collections.defaultdict(set))
rid=set(rules)
def walk(x,tn,row,p=""):
    if isinstance(x,bool): return
    if isinstance(x,int):
        if x in rid: ref[x][(tn,p)].add(row)
    elif isinstance(x,list):
        for y in x: walk(y,tn,row,p)
    elif isinstance(x,dict):
        for k,y in x.items():
            if k.isdigit() and int(k) in rid: ref[int(k)][(tn,p+"/key")].add(row)
            walk(y,tn,row,k)
for f in glob.glob(os.path.join(W,"json","*.json")):
    tn=os.path.basename(f)[:-5]
    if tn=="TbRewardRuleInfo": continue
    d=json.load(open(f,encoding="utf-8"))
    if isinstance(d,list):
        for i,r in enumerate(d): walk(r,tn,r.get("Id") or r.get("ClassId") or i if isinstance(r,dict) else i)
tabs=collections.Counter()
by=collections.defaultdict(set)
for x,m in ref.items():
    for (tn,p),rows in m.items():
        tabs[(tn,p)]+=len(rows)
        for t in rules[x]: by[t].add(tn)
print("tables/fields that point at those rules:",tabs.most_common(14))
for t in tr:
    c=t["ClassId"]; print(c,en(f"item_{c}_name") or items[c]["Name"],"->",sorted(by.get(c,[])) or "no reward-rule path found")
