import json,sys
N=int(sys.argv[1]); m=json.load(open("../whole/model_new.json")); p=json.load(open("start.json"))
m["last"]=N; m["once"]=[x for x in m["once"] if x[0]<=N]; m["awards"]=[x for x in m["awards"] if x["day"]<=N]
json.dump(m,open(f"m{N}.json","w")); json.dump({"levels":[l[:N] for l in p["levels"]],"uses":[u for u in p["uses"] if u[1]<N]},open(f"s{N}.json","w"))
