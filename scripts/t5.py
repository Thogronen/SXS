import sys, os, json, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
items={i["ClassId"]:i for i in J("TbItemInfo")}
tr=[t for t in J("TbTreasureInfo") if any("HangUp" in p for p in t["LevelPropTypes"])]
src=J("TbItemSourceInfo"); print("TbItemSourceInfo rows",len(src),"fields",list(src[0].keys()))
st={s["Id"]:s for s in J("TbStageInfo")}
for t in tr:
    cid=t["ClassId"]; pid=t["TreasurePieceId"]
    rows=[r for r in src if r.get("ItemId") in (cid,pid) or r.get("ClassId") in (cid,pid)]
    pn=en(f"item_{pid}_name") or items.get(pid,{}).get("Name")
    s=st.get(pid)
    print(cid,en(f"item_{cid}_name") or items[cid]["Name"],"| piece",pid,pn,"| source rows:",[ (r.get("SourceType") or r.get("Type"), r.get("Param") or r.get("Params")) for r in rows][:3],"| stage",None if not s else (s["Type"],en(f"stage_{pid}_name"),s.get("Level"),s.get("SubRank")))
