import json,sys,subprocess,time
sys.path.insert(0,"C:/Github/SXS/scripts")
m=json.load(open("../whole/model_new.json")); j=json.load(open("C:/Github/SXS/plans/sorcerer_one.json",encoding="utf8"))
at={d:k for k,d in enumerate(j["days"])}; names=[l["name"] for l in m["ladders"]]; ok={u["name"] for u in m["uses"]}
L=[j["levels"].get(n,[l["start"]]*618) for n,l in zip(names,m["ladders"])]
U=[[n,at[int(d)],x] for d,us in sorted(j["uses"].items(),key=lambda e:int(e[0])) for n,x in us if n in ok]
json.dump({"levels":L,"uses":U},open("start.json","w"))
from year_calc import one_plan as O, search
t=time.time(); print(O.scored(search.EXE,"../whole/model_new.json","start.json","."),time.time()-t)
O.ran(search.EXE,"facts","../whole/model_new.json","start.json","one_facts.json"); print(time.time()-t)
