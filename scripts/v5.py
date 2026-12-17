import sys, os, json, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
rg=J("TbRegionReleaseTimeInfo")
print(collections.Counter((x["Region"],x["ReleaseType"]) for x in rg))
ai={x["Id"]:x for x in J("TbActivityInfo")}
# which fixed-group ids are used by activities
used={x["FixedStartDateGroupId"] for x in ai.values() if x["FixedStartDateGroupId"]}
print("fixed groups used:",len(used))
dates=collections.defaultdict(dict)
for x in rg:
    dates[x["GroupId"]][(x["Region"],x["ReleaseType"])]=x["Date"].strip("()")
# upcoming groups per key after today
import datetime
today="2026-12-15"
for key in [("HKMOT","OpenTest"),("CN","Release"),("CN","AdvanceTest")]:
    up=sorted((d[key],g) for g,d in dates.items() if key in d and d[key]>=today and g in used)
    print(key,"upcoming used groups:",up[:8])
for g in sorted(used)[:5]: print(g,dates.get(g))
