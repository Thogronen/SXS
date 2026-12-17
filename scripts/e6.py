import sys, os, json
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
def d2(o):
    if isinstance(o,dict):
        s=0
        for k,v in o.items():
            if k=="2" and isinstance(v,(int,float)): s+=v
            else: s+=d2(v)
        return s
    if isinstance(o,list): return sum(d2(y) for y in o)
    return 0
for n in ("TbDailyRewardInfo","TbSeasonSignAwardInfo","TbActivitySignDaysInfo","TbPeriodCardItemInfo","TbPeriodicCardPayInfo","TbBattlePassLevelInfo","TbBattlePassInfo"):
    d=J(n); print("==",n,len(d),"rows; Dawnium total",d2(d),"; fields",list(d[0].keys())[:12])
    print("   ",json.dumps(d[0],ensure_ascii=False)[:360])
