import json,sys
m=json.load(open("model_o.json"));p=json.load(open("chk.json"));N=[l["name"] for l in m["ladders"]]
which=sys.argv[1]
if which!="none":
    for k,n in enumerate(N):
        if n.startswith("badge_301" if which=="rare" else "badge"): p["levels"][k]=[p["levels"][k][0]]*len(p["levels"][k])
    if which=="rarebuy" or which=="rare": p["uses"]=[u for u in p["uses"] if not(u[0].startswith("dawn quick 45r0 301"))]
json.dump(p,open(f"nb_{which}.json","w"))
