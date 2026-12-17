import sys, os, json, re, glob, time, itertools
import xxhash
from multiprocessing import Pool
W=sys.argv[1]
P={f[:-5]:json.load(open(os.path.join(W,"text",f),encoding="utf-8"))["hash"] for f in os.listdir(os.path.join(W,"text")) if f.endswith(".json") and f!="resolved_keys.json"}
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
allh=set(int(k) for p in P.values() for k in p)
fam={}
for k in R:
    t=re.sub(r'\d+','{}',k)
    if t.count("{}")<=3 and "{}" in t: fam.setdefault(t,0); fam[t]+=1
print("families",len(fam),flush=True)
ints=set(range(0,300001))
def walk(x,key=""):
    if isinstance(x,bool): return
    if isinstance(x,int):
        if 0<=x<3_000_000: ints.add(x)
    elif isinstance(x,list):
        for y in x: walk(y,key)
    elif isinstance(x,dict):
        for kk,y in x.items():
            if kk.isdigit(): ints.add(int(kk))
            walk(y,kk)
for f in glob.glob(os.path.join(W,"json","*.json")): walk(json.load(open(f,encoding="utf-8")))
ints=sorted(ints); small=list(range(0,401)); print("ints",len(ints),flush=True)
def work(tpls):
    found={}; xx=xxhash.xxh64_intdigest
    for t in tpls:
        a,*rest=t.split("{}")
        if len(rest)==1:
            b=rest[0]
            for i in ints:
                k=f"{a}{i}{b}"
                if xx(k.encode(),0) in allh: found[k]=1
        elif len(rest)==3:
            b,c,d=rest
            for i in range(0,61):
                for j in range(0,61):
                    for l in range(0,61):
                        k=f"{a}{i}{b}{j}{c}{l}{d}"
                        if xx(k.encode(),0) in allh: found[k]=1
        else:
            b,c=rest
            for i in small:
                for j in small:
                    k=f"{a}{i}{b}{j}{c}"
                    if xx(k.encode(),0) in allh: found[k]=1
            for i in ints[::1]:
                if i<=400: continue
                for j in range(0,21):
                    k=f"{a}{i}{b}{j}{c}"
                    if xx(k.encode(),0) in allh: found[k]=1
    return list(found)
if __name__=="__main__":
    tp=list(fam); chunks=[tp[i::48] for i in range(48)]
    t0=time.time(); got=set()
    with Pool(8) as p:
        for n,r in enumerate(p.imap_unordered(work,chunks)):
            got.update(r); print("chunk",n+1,"found",len(got),round(time.time()-t0),"s",flush=True)
    new=[k for k in got if k not in R]
    h=xxhash.xxh64_intdigest
    for k in new: R[k]={n:p.get(str(h(k.encode(),0))) for n,p in P.items()}
    json.dump({"langs":list(P),"keys":R},open(os.path.join(W,"text","resolved_keys.json"),"w",encoding="utf-8"),ensure_ascii=False)
    en=P["5eaa2fd3"]; res={str(h(k.encode(),0)) for k in R}
    print("new",len(new),"English resolved",sum(1 for x in en if x in res),"of",len(en))

