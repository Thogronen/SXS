import sys, os, json, glob, re, xxhash
W=sys.argv[1]
P={f[:-5]:json.load(open(os.path.join(W,"text",f),encoding="utf-8"))["hash"] for f in os.listdir(os.path.join(W,"text")) if f.endswith(".json") and f!="resolved_keys.json"}
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
h=lambda s: xxhash.xxh64_intdigest(s.encode(),0)
res={str(h(k)) for k in R}
en=P["5eaa2fd3"]; zh=P["7ede7d76"]
un={k for k in en if k not in res}
zmap={}  # zh text -> hash for unresolved
for k in un:
    if k in zh: zmap.setdefault(zh[k],[]).append(k)
# index table strings -> (table,row idx, row)
hits={}
for f in glob.glob(os.path.join(W,"json","*.json")):
    tn=os.path.basename(f)[:-5]; rows=json.load(open(f,encoding="utf-8"))
    if not isinstance(rows,list): continue
    for r in rows:
        if not isinstance(r,dict): continue
        for fk,v in r.items():
            if isinstance(v,str) and v in zmap:
                hits.setdefault(tn,[]).append((fk,v,{kk:vv for kk,vv in r.items() if isinstance(vv,(int,str)) and kk.lower().endswith("id") or kk=="Id"}))
tot=sum(len(v) for v in hits.values()); print("unresolved zh strings that appear verbatim in a table:",tot)
for tn,v in sorted(hits.items(),key=lambda x:-len(x[1]))[:25]: print(f"  {tn:<40}{len(v):>6}  e.g. {v[0][0]}={v[0][1]!r} {v[0][2]}")
