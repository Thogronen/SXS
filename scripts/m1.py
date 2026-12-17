import sys, os, json
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
for n in ("TbMopUpDungeonInfo","TbMopUpMaterialInfo"):
    d=J(n); print("==",n,len(d),"rows; fields",list(d[0].keys())); 
    for r in d[:3]: print("  ",json.dumps(r,ensure_ascii=False)[:420])
b=J("TbDailyDungeonBattleInfo"); print("== TbDailyDungeonBattleInfo",len(b),"fields",list(b[0].keys())); print("  ",json.dumps(b[0],ensure_ascii=False)[:500])
