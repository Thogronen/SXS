import sys, os, json, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
tr={t["ClassId"] for t in J("TbTreasureInfo") if any("HangUp" in p for p in t["LevelPropTypes"])}
pc={t["TreasurePieceId"]:t["ClassId"] for t in J("TbTreasureInfo") if t["ClassId"] in tr}
tg=J("TbTreasureGachaInfo"); found=collections.defaultdict(list)
for g in tg:
    for i in g["ChestGachaItems"]:
        if i in tr: found[i].append(g["MapClassId"])
        if i in pc: found[pc[i]].append(g["MapClassId"])
print("maps in treasure gacha:",[(g['MapClassId'],g['MainTitle'],len(g['ChestGachaItems'])) for g in tg][:6],"...")
print("idle treasures present in any map gacha pool:",{k:v for k,v in found.items()} or None)
print("not in any gacha pool:",sorted(tr-set(found)))
