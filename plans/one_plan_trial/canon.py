import json,sys
W=sys.argv[1]; src,dst=sys.argv[2:4]
f=json.load(open(f"{W}/{src}"));m=json.load(open(f"{W}/model_o.json"))
nd=len(f["log"]);names=[l["name"] for l in m["ladders"]];K=names.index("rank");lv=f["lv"]; L=[]
for n in range(len(names)): L.append([lv[0][n]]+[lv[d+1][n] for d in range(nd-1)] if n==K else [lv[d+1][n] for d in range(nd)])
import onelp2 as O; q=O.load(f"{W}/model_o.json",f"{W}/{src}","","x"); auto=q.tpb|{u for x in q.cnt.values() for u in x}
json.dump({"levels":L,"uses":O.in_order(q,[[m["uses"][u]["name"],d,k] for d,us in enumerate(f["used"]) for u,k in us if u not in auto])},open(f"{W}/{dst}","w"))
print("score",sum(f["log"])/nd)
