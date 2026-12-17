import sys, os, json, glob, collections
W=sys.argv[1]
spend=collections.Counter(); ex={}
def walk(o,tn,field):
    if isinstance(o,dict):
        for k,v in o.items():
            if k=="2" and isinstance(v,(int,float)) and any(s in field for s in("Cost","Price","Consume","Need","Require")):
                spend[(tn,field)]+=1; ex.setdefault((tn,field),v)
            walk(v,tn,k if not k.isdigit() else field)
    elif isinstance(o,list):
        for y in o: walk(y,tn,field)
for f in glob.glob(os.path.join(W,"json","*.json")):
    tn=os.path.basename(f)[:-5]
    try: d=json.load(open(f,encoding="utf-8"))
    except: continue
    walk(d,tn,"")
    if isinstance(d,list) and d and isinstance(d[0],dict):
        for k in d[0]:
            if k in("Currency","CostItemId","PriceItemId","CurrencyId"):
                n=sum(1 for x in d if x.get(k)==2)
                if n: spend[(tn,k+"==2")]+=n
print("Dawnium as a cost, by table/field (rows, example amount):")
for (tn,fl),n in spend.most_common(30): print(f"  {tn:<44}{fl:<22}{n:>5}  ex {ex.get((tn,fl),'')}")
