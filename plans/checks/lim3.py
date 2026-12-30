import sys,json;sys.path.insert(0,"C:/Github/SXS/scripts")
import year
o=json.load(open("C:/Github/SXS/plans/sorcerer_plan.json",encoding="utf-8"))
n=json.load(open("C:/Github/SXS/plans/sorcerer_out.json"))["days"]
c=year.build(o["base"],dict(o["cfg"],days=618))
r=c.ladders["rank"].steps
for i in range(19,28): print("rank",i+1,"day",r[i].day,"power",r[i].power,"needs",r[i].needs,"cost",dict(r[i].cost))
g=c.ladders["region"].steps;when={}
for d in sorted(map(int,n)):
    when.setdefault(n[str(d)]["levels"]["region"],d)
print("region: needs power / had power that day")
for i in list(range(716,836,3)): 
    d=when.get(i+1);print(i+1,year.ORDER[i] if hasattr(year,"ORDER") else "","needs",round(g[i].power/1e6,1),g[i].needs,"day",d,round(n[str(d)]["power"]/1e6,1) if d else "-")
print("asks",len(o["asks"]),[(k,round(v/1e6,1)) for k,v in (o["asks"].items() if isinstance(o["asks"],dict) else []) ][-12:])
c.strength.close()
