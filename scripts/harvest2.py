import sys, os, json, glob, re, xxhash
W=sys.argv[1]
h=lambda s: xxhash.xxh64_intdigest(s.encode("utf-8"),0)
P={f[:-5]:json.load(open(os.path.join(W,"text",f),encoding="utf-8"))["hash"] for f in os.listdir(os.path.join(W,"text")) if f.endswith(".json") and f!="resolved_keys.json"}
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
allh=set(int(k) for p in P.values() for k in p)
strs=set()
def walk(x,d=0):
    if isinstance(x,str):
        if 0<len(x)<300: strs.add(x)
        if d<6 and x[:1] in "[{" :
            try: walk(json.loads(x),d+1)
            except Exception: pass
    elif isinstance(x,list):
        for y in x: walk(y,d)
    elif isinstance(x,dict):
        for k,y in x.items(): strs.add(k) if len(k)<200 else None; walk(y,d)
nj=0
for f in glob.glob(os.path.join(W,"tables","*.bin")):
    b=open(f,"rb").read()
    if b[:1] in b"[{":
        try: walk(json.loads(b.decode("utf-8"))); nj+=1
        except Exception: pass
print("json files parsed",nj,"strings",len(strs))
new={s:h(s) for s in strs if h(s) in allh and s not in R}
print("new matched",len(new)); 
for s in list(new)[:15]: print("  ",s[:100])
for s,hv in new.items(): R[s]={n:p.get(str(hv)) for n,p in P.items()}
json.dump({"langs":list(P),"keys":R},open(os.path.join(W,"text","resolved_keys.json"),"w",encoding="utf-8"),ensure_ascii=False)
en=P["5eaa2fd3"]; res={str(h(k)) for k in R}
print("English resolved",sum(1 for x in en if x in res),"of",len(en))
