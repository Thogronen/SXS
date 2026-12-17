import sys, os, json, glob, csv, re, collections, xxhash
W=sys.argv[1]
P={f[:-5]:json.load(open(os.path.join(W,"text",f),encoding="utf-8"))["hash"] for f in os.listdir(os.path.join(W,"text")) if f.endswith(".json") and f!="resolved_keys.json"}
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
xx=lambda s: xxhash.xxh64_intdigest(s.encode(),0)
key_of={str(xx(k)):k for k in R}
en=P["5eaa2fd3"]; zh=P["7ede7d76"]
# source-text join (zh verbatim in a table)
zrow={}
for f in glob.glob(os.path.join(W,"json","*.json")):
    tn=os.path.basename(f)[:-5]; data=json.load(open(f,encoding="utf-8"))
    if not isinstance(data,list): continue
    for r in data:
        if not isinstance(r,dict): continue
        rid=next((r[k] for k in ("Id","ClassId") if k in r),None)
        for fk,v in r.items():
            if isinstance(v,str) and v: zrow.setdefault(v,(tn,fk,rid))
zhhash=collections.defaultdict(list)
for h,t in zh.items(): zhhash[t].append(h)
rows=[]; cat=collections.Counter(); un=[]
for h,t in en.items():
    if h in key_of: cat["resolved by key"]+=1; rows.append((h,key_of[h],"key",t,zh.get(h,""))); continue
    z=zh.get(h,"")
    if z in zrow: cat["linked by source text to a table row"]+=1; tn,fk,rid=zrow[z]; rows.append((h,f"{tn}.{fk}#{rid}","table-join",t,z)); continue
    cat["unresolved"]+=1; un.append((h,t,z)); rows.append((h,"","unresolved",t,z))
with open(os.path.join(W,"strings_en_zh.csv"),"w",newline="",encoding="utf-8-sig") as f:
    w=csv.writer(f); w.writerow(["hash","key_or_source","how","english","chinese"]); w.writerows(rows)
print(len(en),dict(cat))
L=collections.Counter()
for h,t,z in un:
    if t.startswith("DNT"): L["DNT-prefixed (untranslated placeholders)"]+=1
    elif "\n" in t or len(t)>60: L["long text (dialogue/story/descriptions)"]+=1
    elif len(t)<=40 and not re.search(r'[.!?…]$',t): L["short label/name (<=40 chars)"]+=1
    else: L["sentence-length (41-60 or punctuated)"]+=1
print(dict(L))
short=[(t,z) for h,t,z in un if len(t)<=30 and not t.startswith("DNT")][:30]
for t,z in short: print("   ",t,"|",z)
