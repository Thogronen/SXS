"""Rolla spent on materials that are never used before the plan ends, and Rolla lying idle. From C:\\Github\\SXS: python plans/checks/dead_buys.py plan.json"""
import json,sys
sys.path.insert(0,'scripts')
import year
from year_calc.tables import RANKS
o=json.load(open(sys.argv[1],encoding='utf-8'));c=year.build(o['base'],o['cfg']);year.raise_gates(c,o['asks']);c.checking=False;B=sorted(year.tables.season_bounds().items())
q=c.play(year.search.carry(o,c));P,used=q['path'],q['used'];days=sorted(P);last=days[-1];B=[(s,(a,z)) for s,(a,z) in B if a<=last];B=[(s,(a,min(z,last))) for s,(a,z) in B]
N={41300:'Raw Ore',42200:'Battle Essence',41400:'Chrono Sand',1500:'Basic Treats'}
def floor(it):
    m={};x=float('inf')
    for d in reversed(days): x=min(x,P[d]['have'].get(it,0));m[d]=x
    return m
for it,n in N.items():
    m=floor(it);buys=sorted(((int(d),x,u.flat[it],u.cost[1]) for name,u in c.uses.items() if name.startswith('gen shop') and 'refresh' not in name and u.flat.get(it) for d,x in used.get(name,{}).items() if x>0),reverse=True)
    taken=0;out={s:[0,0,0] for s,_ in B}
    for d,x,g,r in buys:            # latest first: a purchase is dead as far as the stock never falls below it later on
        k=min(x,max(0,(m[max(d,days[0])]-taken)/g));taken+=k*g
        s=next(s for s,(a,e) in B if a<=d<=e) if d>=B[0][1][0] else B[0][0]
        out[s][0]+=k*r;out[s][1]+=x*r
    print(f"{n:15s}",' '.join(f"s{s}: {v[0]/1e6:.2f} of {v[1]/1e6:.2f}M wasted;" for s,v in out.items()))
m=floor(1);print('Rolla never needed again (least later stock) at season starts',{s:round(m[max(a,days[0])]/1e6,1) for s,(a,e) in B})
lots={n:u for n,u in c.uses.items() if n.startswith('gen shop refresh')}
print('refresh gives',[(n[-2:],{k:round(v,2) for k,v in u.flat.items() if any(k.endswith(str(i)) for i in N)},u.cost) for n,u in lots.items()][:3])
print('free lots a day',{k:round(v,2) for k,v in c.base.items() if str(k).startswith('SHOP_LOT') and any(str(k).endswith(str(i)) for i in N)})
for s,(a,e) in B: print('season',s,'last day left over',{k:round(v) for k,v in P[e]['have'].items() if str(k).startswith('SHOP_LOT') and any(str(k).endswith(str(i)) for i in N)})
print('Rolla by rank',[(r['name'],r['promo'].get('1',0)) for r in RANKS[16:]])
c.strength.close()
