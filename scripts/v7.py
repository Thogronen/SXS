import sys, os, json, glob
W=sys.argv[1]
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
en=lambda k:(R.get(k) or {}).get("5eaa2fd3")
nm=lambda i: en(f"item_{i}_name") or f"#{i}"
def d2(o):
    if isinstance(o,dict): return sum((v if k=="2" and isinstance(v,(int,float)) else d2(v)) for k,v in o.items())
    if isinstance(o,list): return sum(d2(y) for y in o)
    return 0
TARGET=(209,2091,2092,2093,2094)
for f in sorted(glob.glob(os.path.join(W,"json","*.json"))):
    n=os.path.basename(f)[:-5]
    try: d=json.load(open(f,encoding="utf-8"))
    except: continue
    if not d or not isinstance(d[0],dict): continue
    key=next((k for k in ("ActivityId","Activity","TemplateActivityId","Id") if k in d[0]),None)
    if not key or n in("TbActivityInfo",): continue
    rows=[x for x in d if x.get(key) in TARGET]
    if rows and ("Activity" in n or "Task" in n or "Gacha" in n or "Shop" in n or "Sign" in n):
        print(f"{n:<42} rows {len(rows):>3} Dawnium-in-rows {d2(rows):>6}  sample {json.dumps(rows[0],ensure_ascii=False)[:230]}")
