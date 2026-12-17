import sys, os, json, glob, re, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
a=J("TbArenaDailyAwardInfo"); print("arena PlanesCount values",sorted({x["PlanesCount"] for x in a}),"ranks",sorted({x["LastRank"] for x in a})[:40])
print("plane1:",[(x["LastRank"],x["Award"].get("2")) for x in a if x["PlanesCount"]==1])
names=sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(W,"json","*.json")))
print([n for n in names if re.search(r"Sign|Login|Month|Card|Pass|Pay|Welfare|Vip|Subscri|Privilege|Checkin|Attend|Daily",n)])
