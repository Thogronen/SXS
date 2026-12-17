import sys, os, json, csv, collections
W=sys.argv[1]
d=collections.defaultdict(dict)
for row in csv.DictReader(open(os.path.join(W,"level_props.csv"),encoding="utf-8")):
    if row["class_id"] in ("1","4023","4005"): d[(row["class_id"],row["prop"])][int(row["level"])]=int(row["value_raw"])
for key in sorted(d):
    s=d[key]; lv=sorted(s)
    jumps=[(l,s[l-1],s[l]) for l in lv[1:] if (l-1) in s and s[l-1]>0 and s[l]/s[l-1]>=1.25]
    print(key,"levels",lv[0],"-",lv[-1],"| value@1,10,50,100,200:",[s.get(x) for x in (1,10,50,100,200)],"| big jumps(>=1.25x):",[(l,round(b),round(a)) for l,b,a in jumps][:10])
