import sys, os, json, glob, xxhash
W=sys.argv[1]
P={f[:-5]:json.load(open(os.path.join(W,"text",f),encoding="utf-8"))["hash"] for f in os.listdir(os.path.join(W,"text")) if f.endswith(".json") and f!="resolved_keys.json"}
en=P["5eaa2fd3"]; zh=P["7ede7d76"]
h=lambda s: xxhash.xxh64_intdigest(s.encode("utf-8"),0)
n=sum(1 for k,t in zh.items() if str(h(t))==k); print("key==hash(zh text):",n,"of",len(zh))
# where does the zh string for an unresolved entry occur in raw assets?
target="哦对对对！差点忘了正事！".encode()
for f in glob.glob(os.path.join(W,"tables","*.bin")):
    b=open(f,"rb").read()
    i=b.find(target)
    if i>=0: print("found in",os.path.basename(f),"at",i,"context",b[max(0,i-80):i+len(target)+40])
for f in ("AperixChapter12","RescuedByWeiYang"):
    b=open(os.path.join(W,"tables",f+".bin"),"rb").read(); print(f,len(b),b[:300])
