import sys, os, csv, collections
W=sys.argv[1]
d=collections.defaultdict(dict)
for r in csv.DictReader(open(os.path.join(W,"level_props.csv"),encoding="utf-8")):
    if r["class_id"]=="4023": d[r["prop"]][int(r["level"])]=int(r["value_raw"])
for p,s in sorted(d.items()):
    vals=sorted(set(s.values())); print(p,"levels",min(s),"-",max(s),"distinct raw values",vals[:8],"| first/last",s[min(s)],s[max(s)])
