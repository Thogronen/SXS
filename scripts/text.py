import sys, os, json, struct, re, glob
M=(1<<64)-1
P1,P2,P3,P4,P5=11400714785074694791,14029467366897019727,1609587929392839161,9650029242287828579,2870177450012600261
rotl=lambda x,r:((x<<r)|(x>>(64-r)))&M
def rnd(a,i): return (rotl((a+i*P2)&M,31)*P1)&M
def mrg(a,v): a^=rnd(0,v); return (a*P1+P4)&M
def xxh64(b,seed=0):
    n=len(b); i=0
    if n>=32:
        v=[(seed+P1+P2)&M,(seed+P2)&M,seed,(seed-P1)&M]
        while i<=n-32:
            for k in range(4): v[k]=rnd(v[k],struct.unpack_from("<Q",b,i+8*k)[0])
            i+=32
        h=(rotl(v[0],1)+rotl(v[1],7)+rotl(v[2],12)+rotl(v[3],18))&M
        for k in range(4): h=mrg(h,v[k])
    else: h=(seed+P5)&M
    h=(h+n)&M
    while i<=n-8: h^=rnd(0,struct.unpack_from("<Q",b,i)[0]); h=(rotl(h,27)*P1+P4)&M; i+=8
    if i<=n-4: h^=(struct.unpack_from("<I",b,i)[0]*P1)&M; h=(rotl(h,23)*P2+P3)&M; i+=4
    while i<n: h^=(b[i]*P5)&M; h=(rotl(h,11)*P1)&M; i+=1
    h^=h>>33; h=(h*P2)&M; h^=h>>29; h=(h*P3)&M; h^=h>>32; return h
assert xxh64(b"")==0xef46db3751d8e999, "xxh64 self-test"
W=sys.argv[1]; raw=os.path.join(W,"extract"); out=os.path.join(W,"text"); os.makedirs(out,exist_ok=True)
packs={}
for fn in os.listdir(raw):
    b=open(os.path.join(raw,fn),"rb").read()
    if b[:4]==b"FBPL" or len(b)<1_000_000: continue
    n=struct.unpack_from("<i",b,0)[0]
    if not (0<n<500000) or 4+n*12>len(b): print("skip",fn[:8],n); continue
    idx={}
    for i in range(n):
        h,o=struct.unpack_from("<Qi",b,4+12*i); idx[h]=o
    base=4+n*12; txt={}
    for h,o in idx.items():
        L=struct.unpack_from("<H",b,base+o)[0]; txt[h]=b[base+o+2:base+o+2+L].decode("utf-8","replace")
    packs[fn[:8]]=txt; print(fn[:8],"entries",n)
# candidate keys: every string in all json tables
keys=set()
def walk(x):
    if isinstance(x,str):
        if 0<len(x)<200: keys.add(x)
    elif isinstance(x,list):
        for y in x: walk(y)
    elif isinstance(x,dict):
        for k,y in x.items():
            walk(y)
for f in glob.glob(os.path.join(W,"json","*.json")):
    try: walk(json.load(open(f,encoding="utf-8")))
    except Exception as e: print("jsonerr",f,e)
print("candidate strings",len(keys))
hk={xxh64(k.encode("utf-8")):k for k in keys}
for name,txt in packs.items():
    hit=sum(1 for h in txt if h in hk)
    sample=next(((hk[h],t) for h,t in txt.items() if h in hk),None)
    cjk=sum(1 for t in list(txt.values())[:3000] for c in t if '\u4e00'<=c<='\u9fff'); cyr=sum(1 for t in list(txt.values())[:3000] for c in t if '\u0400'<=c<='\u04ff')
    print(name,"entries",len(txt),"matched keys",hit,"cjk",cjk,"cyr",cyr,sample)
    json.dump({"hash":{str(h):t for h,t in txt.items()},"keys":{hk[h]:t for h,t in txt.items() if h in hk}},open(os.path.join(out,name+".json"),"w",encoding="utf-8"),ensure_ascii=False)
