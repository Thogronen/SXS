import sys, os, json, csv, collections, glob
W=sys.argv[1]
d=collections.defaultdict(dict)
for row in csv.DictReader(open(os.path.join(W,"level_props.csv"),encoding="utf-8")):
    d[(int(row["class_id"]),row["prop"])][int(row["level"])]=int(row["value_raw"])
jl=collections.Counter(); clsj=collections.defaultdict(set)
for (c,p),s in d.items():
    lv=sorted(s)
    for l in lv[1:]:
        a=s.get(l-1)
        if a and a>0 and s[l]/a>=1.5 and len(lv)>=20: jl[l]+=1; clsj[c].add(l)
print("levels where many curves jump >=1.5x (level: #curves):",jl.most_common(25))
print("classes with big jumps:",{c:sorted(v)[:8] for c,v in list(clsj.items())[:12]})
# rank tables
print("rank-ish tables:",[os.path.basename(f)[:-5] for f in glob.glob(os.path.join(W,"json","*Rank*.json"))+glob.glob(os.path.join(W,"json","*Blessing*.json"))][:20])
