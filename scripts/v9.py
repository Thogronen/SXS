import sys, os, json, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
nm=lambda i: en(f"item_{i}_name") or f"#{i}"
g=[x for x in J("TbShopGoodsInfo") if x["Currency"]==2]
print("goods",len(g),"fields",list(g[0].keys()))
shops={s["ShopId"] if "ShopId" in s else s.get("Id"):s for s in J("TbShopInfo")}
print("TbShopInfo fields",list(next(iter(shops.values())).keys()))
agg=collections.defaultdict(lambda:{"n":0,"unit":[],"cyc":set(),"lim":set()})
for x in g:
    a=agg[x["ItemId"]]; a["n"]+=1; a["unit"].append(x["OriginalPrice"]/max(1,x["Count"])); a["cyc"].add(x["RefreshCycleType"]); a["lim"].add((x["Inventory"],x["TotalBuyCountLimit"]))
print("items buyable with Dawnium:",len(agg))
for i,a in sorted(agg.items(),key=lambda kv:-kv[1]["n"])[:45]:
    print(f"  {i:<7}{nm(i)[:30]:<31} offers {a['n']:<3} dawnium/unit {min(a['unit']):g}-{max(a['unit']):g}  refresh {sorted(a['cyc'])}  (inv,totalLimit) {sorted(a['lim'])[:3]}")
