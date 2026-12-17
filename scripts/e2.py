import sys, os, json, collections, re, glob
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
items={i["ClassId"]:i for i in J("TbItemInfo")}
nm=lambda i: en(f"item_{i}_name") or f"#{i}"
rr={r["Id"]:r for r in J("TbRewardRuleInfo")}
t=J("TbTaskInfo")
def rules(x):
    v=x.get("RewardRuleId"); v=v if isinstance(v,list) else ([v] if v else [])
    v2=x.get("RewardRuleIdWithProbability"); v2=v2 if isinstance(v2,list) else ([v2] if v2 else [])
    return v+v2
def expd(x):
    e=0
    for rid in rules(x):
        r=rr.get(rid)
        if r and 2 in r["IdList"]:
            tw=sum(r["WeightList"]) or 1
            for a,w,c in zip(r["IdList"],r["WeightList"],r["CountList"]):
                if a==2: e+=c*(r["Percent"] if r["Percent"] and r["Percent"]<=1 else 1)*w/tw
    return e
agg=collections.defaultdict(lambda:[0,0.0])
for x in t:
    e=expd(x)
    if e: a=agg[(x["TaskType"],x["RefreshType"])]; a[0]+=1; a[1]+=e
print("via reward rules (type,refresh): n, expected total:",{k:(v[0],round(v[1])) for k,v in agg.items()})
print("DAILY-type tasks rewards (TaskType Daily/BattlePassDaily/Map15GroupDaily):")
for x in t:
    if x["TaskType"] in ("Daily","BattlePassDaily","BattlePassWeekly","Weekly","Map15GroupDaily"):
        print(" ",x["TaskType"],x["ClassId"],{nm(int(k)):v for k,v in (x["Reward"] or {}).items()},"rules",rules(x),"limit",x["CompletedTimes"])
