import sys, os, json, collections, datetime
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
rg=J("TbRegionReleaseTimeInfo"); us={x["GroupId"]:x["Date"].strip("()") for x in rg if x["Region"]=="US"}
ai=J("TbActivityInfo"); free={x["Id"]:x["Reward"] for x in J("TbFreeRewardInfo")}
rows=[]
for x in ai:
    g=x["FixedStartDateGroupId"]
    if g and g in us:
        st=datetime.datetime.strptime(us[g],"%Y-%m-%d %H:%M:%S"); en=st+datetime.timedelta(hours=x["Duration"]+1)
        rows.append((st,en,x))
today=datetime.datetime(2026,12,15)
cur=[r for r in rows if r[0]<=today<r[1]]; up=sorted([r for r in rows if r[0]>today],key=lambda r:(r[0],r[2]['Id']))
print("US events running today:",len(cur)); 
for st,en,x in sorted(cur,key=lambda r:r[1]): print(f"  {x['ActivityType']:<24} id {x['Id']:<5} {st:%m-%d} -> {en:%m-%d}  openCond {x['OpenConditionId']} free {free.get(x['FreeAwardGiftId'])}")
print("US events upcoming:",len(up),"first 40")
for st,en,x in up[:40]: print(f"  {st:%Y-%m-%d} -> {en:%m-%d} ({round((en-st).days)}d) {x['ActivityType']:<24} id {x['Id']:<5} openCond {x['OpenConditionId']} free {free.get(x['FreeAwardGiftId'])}")
print("US date range:",min(us.values()),max(us.values()))

