import sys, os, json, glob, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
items={i["ClassId"]:i for i in J("TbItemInfo")}
tr={t["ClassId"]:t for t in J("TbTreasureInfo") if any("HangUp" in p for p in t["LevelPropTypes"])}
want=set(tr)|{t["TreasurePieceId"] for t in tr.values()}
piece2t={t["TreasurePieceId"]:c for c,t in tr.items()}
def refs(tn,rowkey):
    out=collections.defaultdict(list)
    for r in J(tn):
        s=json.dumps(r,ensure_ascii=False)
        found=set()
        def walk(x,p=""):
            if isinstance(x,bool): return
            if isinstance(x,int) and x in want: found.add((x,p))
            elif isinstance(x,list):
                for y in x: walk(y,p)
            elif isinstance(x,dict):
                for k,y in x.items():
                    if k.isdigit() and int(k) in want: found.add((int(k),p+"/key"))
                    walk(y,k)
        walk(r)
        for x,p in found: out[x].append((r.get(rowkey),p))
    return out
for tn,key in (("TbChestInfo","ClassId"),("TbShopGoodsInfo","Id"),("TbStageInfo","Id"),("TbRewardRuleInfo","Id"),("TbArenaSeasonLimitedTreasureInfo","ClassId")):
    try: o=refs(tn,key)
    except Exception as e: print(tn,"ERR",e); continue
    print("==",tn,"hits for",len(o),"ids")
    for x,l in sorted(o.items()):
        who=piece2t.get(x,x); kind="piece" if x in piece2t else "treasure"
        print("  ",kind,who,en(f"item_{who}_name") or items[who]["Name"],"<-",l[:3],"(+%d)"%(len(l)-3) if len(l)>3 else "")
