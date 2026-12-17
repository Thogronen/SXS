import sys, os, re, json, glob, xxhash
W=sys.argv[1]
h=lambda s: xxhash.xxh64_intdigest(s.encode("utf-8"),0)
P={f[:-5]:json.load(open(os.path.join(W,"text",f),encoding="utf-8"))["hash"] for f in os.listdir(os.path.join(W,"text")) if f.endswith(".json") and f!="resolved_keys.json"}
allh={}
for n,p in P.items():
    for k in p: allh.setdefault(int(k),None)
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
known={k:True for k in R}
rx=re.compile(rb'[\x21-\x7e]{3,120}')   # printable no space
rxs=re.compile(rb'[\x20-\x7e]{3,200}')  # with spaces
cands=set()
files=glob.glob(os.path.join(W,"tables","*.bin"))
for f in files:
    b=open(f,"rb").read()
    for m in rx.finditer(b): cands.add(m.group().decode())
    for m in rxs.finditer(b): cands.add(m.group().decode())
print("table files",len(files),"candidate runs",len(cands))
# also code literals incl. spaces-free any
for f in glob.glob(os.path.join(W,"src_*","**","*.cs"),recursive=True):
    t=open(f,encoding="utf-8",errors="ignore").read()
    for m in re.finditer(r'"([^"\\\n]{2,120})"',t): cands.add(m.group(1))
print("with code literals",len(cands))
new={}
for s in cands:
    hv=h(s)
    if hv in allh and s not in known: new[s]=hv
print("new keys matched",len(new))
for s in list(new)[:25]: print("  ",s)
R2=dict(R)
for s,hv in new.items(): R2[s]={n:p.get(str(hv)) for n,p in P.items()}
json.dump({"langs":list(P),"keys":R2},open(os.path.join(W,"text","resolved_keys.json"),"w",encoding="utf-8"),ensure_ascii=False)
en=P["5eaa2fd3"]; res={str(h(k)) for k in R2}
print("English resolved",sum(1 for x in en if x in res),"of",len(en))
