import sys, os, json, glob, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
print("drop/reward-ish tables:",sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(W,"json","*.json")) if any(k in os.path.basename(f) for k in ("Drop","RewardRule","Award","Reward","Loot","Gacha")))[:45])
rr={r["Id"]:r for r in J("TbRewardRuleInfo")}
print("\nreward rules:",len(rr)); r=rr[11100]; print("rule 11100 (cart equipment):",json.dumps(r,ensure_ascii=False)[:500])
print("rule 11050:",json.dumps(rr[11050],ensure_ascii=False)[:300])
it={i["ClassId"]:i for i in J("TbItemInfo")}
for i in r["IdList"][:6]: print("  item",i,it.get(i,{}).get("Name"),it.get(i,{}).get("ItemType"),"->",json.dumps(it.get(i,{}).get("Effects"),ensure_ascii=False)[:200])
st=J("TbStageInfo") if os.path.exists(os.path.join(W,"json","TbStageInfo.json")) else []
print("\nTbStageInfo rows",len(st),"fields:",list(st[0].keys())[:30] if st else None)
