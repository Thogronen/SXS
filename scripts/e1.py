import sys, os, json, collections, re
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
rr={r["Id"]:r for r in J("TbRewardRuleInfo")}
t=J("TbTaskInfo")
print("RefreshType counts:",collections.Counter(x["RefreshType"] for x in t))
print("TaskType counts:",collections.Counter(x["TaskType"] for x in t))
def d2(x):
    n=0
    rw=x.get("Reward")
    if isinstance(rw,dict): n+=rw.get("2",0)
    return n
agg=collections.defaultdict(lambda:[0,0])
for x in t:
    v=d2(x)
    if v: a=agg[(x["TaskType"],x["RefreshType"])]; a[0]+=1; a[1]+=v
print("tasks paying Dawnium (type,refresh):count,total:",{k:tuple(v) for k,v in agg.items()})
for x in t:
    if x["RefreshType"] in("Daily",) and d2(x): print(" daily task",x["ClassId"],x["Reward"],"limit",x["CompletedTimes"],"cond",json.dumps(x["FinishCondition"])[:110])
# tasks with RewardRuleId giving item 2
rl=[(x["ClassId"],x["TaskType"],x["RefreshType"],x["RewardRuleId"]) for x in t if x.get("RewardRuleId") and 2 in rr.get(x["RewardRuleId"],{}).get("IdList",[])]
print("tasks whose reward rule can give Dawnium:",len(rl),rl[:6])
# table-name scan for daily/recurring systems
import glob
names=[os.path.basename(f)[:-5] for f in glob.glob(os.path.join(W,"json","*.json"))]
print([n for n in names if re.search(r"Daily|Sign|Login|CheckIn|Month|Pass|Weekly|Active|Livenes|Vigor",n)])
