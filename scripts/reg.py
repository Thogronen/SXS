import sys, os, json, re, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
reg=J("TbMapRegionInfo")
hit=[r for r in reg if "HangUp" in json.dumps(r)]
print("regions",len(reg),"with idle bonus",len(hit))
s=json.dumps(hit[0],ensure_ascii=False); print(s[:1500])
print("field names:",list(reg[0].keys()))
