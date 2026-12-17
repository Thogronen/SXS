import sys, os, json, random
W=sys.argv[1]
P={f[:-5]:json.load(open(os.path.join(W,"text",f),encoding="utf-8"))["hash"] for f in os.listdir(os.path.join(W,"text")) if f.endswith(".json") and f!="resolved_keys.json"}
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=P["5eaa2fd3"]; zh=P["7ede7d76"]
res=set()
import xxhash
for k in R: res.add(str(xxhash.xxh64_intdigest(k.encode(),0)))
un=[h for h in en if h not in res]
print("en entries",len(en),"resolved",len(en)-len(un),"unresolved",len(un))
random.seed(3)
for h in random.sample(un,45): print(" ",repr(en[h][:90]),"|",repr((zh.get(h) or "")[:30]))
# by shape
import re,collections
c=collections.Counter()
for h in un:
    t=en[h]
    c["has {0}" if "{0}" in t else "plain"]+=1
print(c)
