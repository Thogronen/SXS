import sys, os, json
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
tg=J("TbTreasureGachaInfo"); print("rows",len(tg),"fields",list(tg[0].keys()))
print(json.dumps(tg[0],ensure_ascii=False)[:900])
g=J("TbGachaInfo"); print("TbGachaInfo rows",len(g),"fields",list(g[0].keys())[:20])
ch=[c for c in J("TbChestInfo")][:1]; print("chest sample keys:",list(ch[0].keys()))
