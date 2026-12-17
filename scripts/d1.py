import sys, os, json, collections, glob
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
rules=J("TbRewardRuleInfo")
by=collections.defaultdict(list)
for r in rules: by[r["Id"]].append(r)
mr=[r for r in rules if 13000<=r["Id"]<=13222]
print("MR rule rows",len(mr),"distinct ids",len({r['Id'] for r in mr}),"| ids with >1 row:",[i for i,l in by.items() if 13000<=i<=13222 and len(l)>1])
print("rows with LevelCountId/SubRankCountId/Condition set:",[(r["Id"],r["LevelCountId"],r["SubRankCountId"],r["Condition"]) for r in mr if r["LevelCountId"] or r["SubRankCountId"] or r["Condition"]][:8] or "none")
print("any duplicate-Id rules overall:",sum(1 for l in by.values() if len(l)>1),"of",len(by))
# materials: are more material sets gated by stages? generate rules
print("MopUpMaterial rows:",len(J("TbMopUpMaterialInfo")),"; dungeons:",[ (d["Type"],d["GenerateMaterialRuleId"],len(by[d["GenerateMaterialRuleId"]])) for d in J("TbMopUpDungeonInfo")])
# Dawnium (item 2) sources: tables that mention item 2 as a reward key/value
hits=collections.Counter()
def walk(x,tn,p=""):
    if isinstance(x,list):
        for y in x: walk(y,tn,p)
    elif isinstance(x,dict):
        for k,v in x.items():
            if k=="2" and isinstance(v,int): hits[(tn,p or "(row)")]+=1
            walk(v,tn,k)
for f in glob.glob(os.path.join(W,"json","*.json")):
    tn=os.path.basename(f)[:-5]
    if tn in ("TbItemInfo",): continue
    walk(json.load(open(f,encoding="utf-8")),tn)
print("tables where Dawnium (item 2) appears as a reward/cost key:")
for (tn,p),n in hits.most_common(22): print(f"  {tn:<44} {p:<22} {n}")
# rewards via reward rules containing item 2
rr2=[r["Id"] for r in rules if 2 in r["IdList"]]; print("reward rules that can give Dawnium:",len(rr2),"first ids",rr2[:12])
