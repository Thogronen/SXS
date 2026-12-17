import sys, os, json, glob, re, xxhash, itertools, time
from multiprocessing import Pool
W=sys.argv[1]
P={f[:-5]:json.load(open(os.path.join(W,"text",f),encoding="utf-8"))["hash"] for f in os.listdir(os.path.join(W,"text")) if f.endswith(".json") and f!="resolved_keys.json"}
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
xx=lambda s: xxhash.xxh64_intdigest(s.encode(),0)
res={str(xx(k)) for k in R}; en=P["5eaa2fd3"]; zh=P["7ede7d76"]
un={k for k in en if k not in res}
zmap={}
for k in un:
    if k in zh: zmap.setdefault(zh[k],[]).append(int(k))
heads=set(); tails=set()
for k in R:
    m=re.match(r'^(\D*?)\d',k); 
    if m: heads.add(m.group(1))
    m=re.search(r'\d(\D*)$',k)
    if m: tails.add(m.group(1))
heads.add(""); tails.add("")
print("heads",len(heads),"tails",len(tails),flush=True)
targets={}  # hash -> (table,field,id)
rows=[]
for f in glob.glob(os.path.join(W,"json","*.json")):
    tn=os.path.basename(f)[:-5]; data=json.load(open(f,encoding="utf-8"))
    if not isinstance(data,list): continue
    for r in data:
        if not isinstance(r,dict): continue
        ids=[v for kk,v in r.items() if isinstance(v,int) and not isinstance(v,bool) and (kk=="Id" or kk.endswith("Id"))]
        for fk,v in r.items():
            if isinstance(v,str) and v in zmap: rows.append((tn,fk,zmap[v],ids[:3]))
print("rows",len(rows),flush=True)
H=list(heads); T=list(tails)
def work(chunk):
    out=[]
    for tn,fk,hs,ids in chunk:
        hs=set(hs)
        for i in ids:
            for a in H:
                for b in T:
                    k=f"{a}{i}{b}"
                    if xx(k) in hs: out.append((tn,fk,k))
    return out
if __name__=="__main__":
    ch=[rows[i::32] for i in range(32)]; t0=time.time(); found=[]
    with Pool(8) as p:
        for n,r in enumerate(p.imap_unordered(work,ch)): found+=r; print("chunk",n+1,len(found),round(time.time()-t0),"s",flush=True)
    import collections
    c=collections.Counter((tn,fk,re.sub(r'\d+','{}',k)) for tn,fk,k in found)
    for (tn,fk,t),n in c.most_common(25): print(f"  {tn}.{fk}: {t}  x{n}")
    for tn,fk,k in found: R.setdefault(k,{n:p_.get(str(xx(k))) for n,p_ in P.items()})
    json.dump({"langs":list(P),"keys":R},open(os.path.join(W,"text","resolved_keys.json"),"w",encoding="utf-8"),ensure_ascii=False)
