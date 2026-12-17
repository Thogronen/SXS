import sys, os, csv, collections
W=sys.argv[1]; d=collections.defaultdict(dict)
for r in csv.DictReader(open(os.path.join(W,"level_props.csv"),encoding="utf-8")):
    if r["class_id"]=="100": d[r["prop"]][int(r["level"])]=int(r["value_raw"])
for p in sorted(d):
    s=d[p]; print(f"{p:<42} lv {min(s)}-{max(s)}  @1,10,20,30,40,50,100:",[s.get(x) for x in (1,10,20,30,40,50,100)])
