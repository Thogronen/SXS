import sys, os, json, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
rr={r["Id"]:r for r in J("TbRewardRuleInfo")}
print("item 2 name:",en("item_2_name"),"| item 1:",en("item_1_name"),"| item 3:",en("item_3_name"))
r=rr[13105]; print("rule 13105 ids",r["IdList"],[en(f"item_{i}_name") for i in r["IdList"]])
t=J("TbTaskInfo"); print("TbTaskInfo fields",list(t[0].keys()))
c=collections.Counter()
for x in t:
    rw=x.get("Reward")
    if isinstance(rw,dict) and "2" in rw: c[(x.get("TaskType") or x.get("Type"),x.get("Cycle") or x.get("RefreshType") or "")]+=rw["2"]
print("task Dawnium(item2) totals by type/cycle:",dict(c))
for n in ("TbFreeRewardInfo","TbArenaDailyAwardInfo"):
    d=J(n); print(n,len(d),list(d[0].keys())); print(" ",json.dumps(d[0],ensure_ascii=False)[:300])
