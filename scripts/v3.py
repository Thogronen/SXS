import sys, os, json, collections, glob, statistics
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
a=J("TbActivityInfo")
by=collections.defaultdict(list)
for x in a: by[x["ActivityType"]].append(x)
print(f'{"type":<26}{"n":>4} {"days-since-start":<22} {"duration d":<14} fixedGrp openCond playerCreate')
for t,l in sorted(by.items(),key=lambda kv:-len(kv[1])):
    ds=sorted({x["DaysSinceServerStart"] for x in l}); du=sorted({x["Duration"] for x in l})
    fx=sum(1 for x in l if x["FixedStartDateGroupId"]); oc=sum(1 for x in l if x["OpenConditionId"]); pc=sum(1 for x in l if x["DaysSincePlayerCreate"]>=0)
    print(f"{t:<26}{len(l):>4} {str(ds[:4])+('..'+str(ds[-1]) if len(ds)>4 else ''):<22} {str(du[:4])+('..'+str(du[-1]) if len(du)>4 else ''):<14} {fx:>4} {oc:>6} {pc:>6}")
names=[os.path.basename(f)[:-5] for f in glob.glob(os.path.join(W,"json","*.json"))]
print([n for n in names if "FixedStart" in n or "StartTimeLimit" in n or "ServerStart" in n or "TimeLimit" in n])
