import sys, os, json, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
ln=J("TbLevelNumber"); print("TbLevelNumber rows",len(ln),"fields",list(ln[0].keys()),"sample",json.dumps(ln[0])[:300])
for r in ln:
    if r.get("Id") in (1,6): print("id",r["Id"],json.dumps(r)[:600])
