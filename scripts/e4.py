import sys, os, json, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
rr={r["Id"]:r for r in J("TbRewardRuleInfo")}
D={3200:10,3206:50,3219:30}
tot=0
for x in J("TbTaskInfo"):
    if x["TaskType"]=="Daily":
        rl=x["RewardRuleId"] if isinstance(x["RewardRuleId"],list) else [x["RewardRuleId"]]
        d=sum(D.get(r,0) for r in rl); tot+=d
        print(x["ClassId"],"Dawnium",d,"| fin:",json.dumps(x["FinishCondition"],ensure_ascii=False)[:150],"| acq:",json.dumps(x["AcquestCondition"],ensure_ascii=False)[:90])
print("sum if all 11 daily tasks done:",tot)
a=J("TbArenaDailyAwardInfo"); print("arena rows",len(a)); 
for x in a[:12]: print(" ",x["PlanesCount"],x["LastRank"],x["Award"])
