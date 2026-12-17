import sys, os, json
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
for n in ("TbRegionReleaseTimeInfo","TbSeasonLoopActivityInfo","TbAstrologicalSeasonActivityInfo","TbAstrologicalSeasonConfig"):
    try: d=J(n)
    except Exception as e: print(n,"missing"); continue
    print("==",n,len(d),list(d[0].keys())); print("  ",json.dumps(d[0],ensure_ascii=False)[:500]); print("  ",json.dumps(d[len(d)//2],ensure_ascii=False)[:500])
