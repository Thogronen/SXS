import sys, os, csv, collections
W=sys.argv[1]
props=collections.Counter(); cls=collections.defaultdict(set); cur={}
for r in csv.DictReader(open(os.path.join(W,"level_props.csv"),encoding="utf-8")):
    if "HangUp" in r["prop"]:
        props[r["prop"]]+=1; cls[r["prop"]].add(r["class_id"])
        if r["class_id"]=="4023": cur[int(r["level"])]=int(r["value_raw"])
flat=[p for p in props if not p.endswith(("Percent","MaxStore"))]
print("idle props in curves:",{p:len(c) for p,c in cls.items()})
print("flat (non-percent) idle props anywhere in curves:",flat or "none")
print("class 4023 (money treasure) level->bonus%:",{l:round(cur[l]/100,1) for l in sorted(cur)[:8]},"... max level",max(cur) if cur else None,"value",round(cur[max(cur)]/100,1) if cur else None)
