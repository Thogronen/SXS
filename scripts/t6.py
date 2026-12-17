import sys, os, json, glob, collections, re
W=sys.argv[1]
pieces={6301,6302,6311,6321,6331,6341}  # prefixes only for display
want=set()
tr=[t for t in json.load(open(os.path.join(W,"json","TbTreasureInfo.json"),encoding="utf-8")) if any("HangUp" in p for p in t["LevelPropTypes"])]
for t in tr: want|={t["ClassId"],t["TreasurePieceId"]}
hit=collections.defaultdict(set)
for f in glob.glob(os.path.join(W,"json","*Dungeon*.json"))+glob.glob(os.path.join(W,"json","*Realm*.json"))+glob.glob(os.path.join(W,"json","*MopUp*.json"))+glob.glob(os.path.join(W,"json","*Material*.json")):
    s=open(f,encoding="utf-8").read(); tn=os.path.basename(f)[:-5]
    for x in want:
        if re.search(r'(?<![0-9])%d(?![0-9])'%x,s): hit[tn].add(x)
print({k:sorted(v) for k,v in hit.items()})
