import sys, os, json, re, collections
W=sys.argv[1]
R=json.load(open(os.path.join(W,"text","resolved_keys.json"),encoding="utf-8"))["keys"]
c=collections.Counter(re.sub(r'\d+','#',k).split("_{}")[0] for k in R)
fam=collections.Counter()
for k in R:
    t=re.sub(r'\d+','#',k); fam[t]+=1
for pre in ("skill","equip","pet","stage","map","monster","entity","profession","region","area","npc","furniture","relic","talent","summon","gacha","treasure"):
    top=[(t,n) for t,n in fam.most_common() if t.lower().startswith(pre)][:6]
    print(pre, top)
