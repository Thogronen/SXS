import sys,json;sys.path.insert(0,"C:/Github/SXS/scripts")
import year
from year_calc.systems import region as R
from year_calc.tables import M
o=json.load(open("C:/Github/SXS/plans/sorcerer_plan.json",encoding="utf-8"))
c=year.build(o["base"],dict(o["cfg"],days=618)); g=c.ladders["region"].steps
D=json.load(open("C:/Github/SXS/plans/sorcerer_out.json"))["days"]
when={}
for d in range(1,619): when.setdefault(int(D[str(d)]["levels"]["region"]),d)
def show(a,b):
    for i in range(a,b): print(i+1,R.ORDER[i],round(g[i].power/1e6,1),g[i].needs,'day',when.get(i+1),'gives',{k:round(v) for k,v in g[i].gives.items() if str(k).startswith('4307') or str(k).startswith('4308')})
show(620,634);print();show(740,757)
for it in (43076,43078,43083,43084):
    print(it,[(R.ORDER.index(a)+1,round(g[R.ORDER.index(a)].power/1e6,1)) for a in R.AREAS.get(it,[]) if a in R.ORDER])
# what still grows in season 6: levels day 430 against 517, and unspent stock
a,b=D["430"],D["517"]
print({k:(round(a["levels"][k]),round(v)) for k,v in b["levels"].items() if v!=a["levels"][k]})
print(sorted(((round(v),M['items'].get(k,k)) for k,v in b["have"].items() if v>1000),reverse=True)[:25])
c.strength.close()
