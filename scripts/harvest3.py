import sys, os, json, xxhash
W=sys.argv[1]
h=lambda s: xxhash.xxh64_intdigest(s.encode("utf-8"),0)
P={f[:-5]:json.load(open(os.path.join(W,"text",f),encoding="utf-8"))["hash"] for f in os.listdir(os.path.join(W,"text")) if f.endswith(".json") and f!="resolved_keys.json"}
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
allh=set(int(k) for p in P.values() for k in p)
S=open(os.path.join(W,"text","bundle_strings_full.txt"),encoding="utf-8").read().split("\n")
print("bundle strings",len(S))
new={s:h(s) for s in S if h(s) in allh and s not in R}
print("new matched",len(new))
for s in list(new)[:20]: print("  ",s[:90])
for s,hv in new.items(): R[s]={n:p.get(str(hv)) for n,p in P.items()}
json.dump({"langs":list(P),"keys":R},open(os.path.join(W,"text","resolved_keys.json"),"w",encoding="utf-8"),ensure_ascii=False)
en=P["5eaa2fd3"]; res={str(h(k)) for k in R}
print("English resolved",sum(1 for x in en if x in res),"of",len(en))
