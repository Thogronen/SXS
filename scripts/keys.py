import sys, os, json, re, glob, itertools, time
import xxhash
W=sys.argv[1]
h=lambda s: xxhash.xxh64_intdigest(s.encode("utf-8"),0)
packs={f[:-5]:json.load(open(os.path.join(W,"text",f),encoding="utf-8"))["hash"] for f in os.listdir(os.path.join(W,"text")) if f.endswith(".json")}
allh=set()
for p in packs.values(): allh.update(int(k) for k in p)
# templates from all decompiled sources
tm=set()
pat=re.compile(r'\$"((?:[^"\\]|\\.)*)"')
for f in glob.glob(os.path.join(W,"src_*","**","*.cs"),recursive=True):
    t=open(f,encoding="utf-8",errors="ignore").read()
    for m in pat.finditer(t):
        s=m.group(1)
        if re.match(r'^[A-Za-z0-9_.]+(\{[^{}]+\}[A-Za-z0-9_.]*)*$',s) and len(s)<90 and ("_" in s or "." in s): tm.add(s)
    for m in re.finditer(r'"([A-Za-z][A-Za-z0-9_.]{3,60})"',t):
        s=m.group(1)
        if "_" in s or "." in s: tm.add(s)
print("templates/literals",len(tm))
# id and enum pools from tables
ints=set(range(0,2001)); enums=set(); 
def walk(x,k=""):
    if isinstance(x,bool): return
    if isinstance(x,int):
        if 0<=x<3_000_000 and (k.endswith("Id") or k.endswith("ClassId") or k=="Id" or k.endswith("Level") or k.endswith("Rank")): ints.add(x)
    elif isinstance(x,str):
        if re.fullmatch(r'[A-Za-z][A-Za-z0-9]{1,40}',x): enums.add(x)
    elif isinstance(x,list):
        for y in x: walk(y,k)
    elif isinstance(x,dict):
        for kk,y in x.items():
            if kk.isdigit() and 0<=int(kk)<3_000_000: ints.add(int(kk))
            walk(y,kk)
for f in glob.glob(os.path.join(W,"json","*.json")): walk(json.load(open(f,encoding="utf-8")))
print("ints",len(ints),"enums",len(enums))
found={}
t0=time.time()
for s in tm:
    ph=re.findall(r'\{[^{}]+\}',s)
    if not ph:
        if h(s) in allh: found[s]=h(s)
        continue
    if len(ph)>2: continue
    parts=re.split(r'\{[^{}]+\}',s)
    pools=[ints, enums]  # try ints, and enums per placeholder
    for combo in itertools.product(*[(0,1)]*len(ph)):
        lists=[ (ints if c==0 else enums) for c in combo]
        size=1
        for l in lists: size*=len(l)
        if size>4_000_000: continue
        for vals in itertools.product(*lists):
            k=parts[0]
            for i,v in enumerate(vals): k+=str(v)+parts[i+1]
            hv=h(k)
            if hv in allh: found[k]=hv
print("matched keys",len(found),"in",round(time.time()-t0),"s")
en=packs.get("5eaa2fd3"); zh=packs.get("7ede7d76")
def cjk(p): return sum(1 for t in list(p.values())[:2000] for c in t if '\u4e00'<=c<='\u9fff')
out={k:{n:p.get(str(hv)) for n,p in packs.items()} for k,hv in found.items()}
json.dump({"langs":list(packs),"keys":out},open(os.path.join(W,"text","resolved_keys.json"),"w",encoding="utf-8"),ensure_ascii=False)
ex=[k for k in found if k.startswith("item_") and k.endswith("_name")][:5]
for k in ex: print(k, {n:out[k][n] for n in ("5eaa2fd3","7ede7d76")})
