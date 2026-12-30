"""target.py <last day> <cut> <seconds> <threads> <name> [season:min score,..]: plan anew from cut+1 with a floor on season scores, then search."""
import sys,json,math,time,os
sys.path.insert(0,'C:/Github/SXS/scripts')
import year,year_parity as Y
from year_calc import search
from year_calc.tables import M
last,cut,sec,thr=map(int,sys.argv[1:5]);name=sys.argv[5]
floor={int(a.split(':')[0]):float(a.split(':')[1]) for a in (sys.argv[6].split(',') if len(sys.argv)>6 else [])}
t0=time.time()
old=json.load(open('pact214.json',encoding='utf-8'))
c=year.build({"day":1},{**Y.CFG,"days":last}); year.raise_gates(c,old['asks'])
# frame.solve reads min_season_score once per season in the order of season_score_items
class Floor(float): pass
class Items(list):
    def __iter__(s):
        for x in list.__iter__(s):
            c.min_season_score=floor.get(x[0],0.0) or 1e-9
            yield x
if floor:
    c.season_score_items=Items(c.season_score_items); c.min_season_score=1e-9
cost=[x[1] for x in M['astral_ladder']];S={1:(12,46),2:(47,113),3:(114,214),4:(215,315)}
def show(tag,p):
    r=c.play(p);q=r['path'];o=[]
    for s,(a,b) in S.items():
        if b<=last:
            al=int(q[b]['levels']['astral'])
            o.append(f"S{s} mean {math.exp(sum(math.log(q[d]['power']) for d in range(a,b+1))/(b-a+1))/1e6:.3f} end {q[b]['power']/1e6:.2f} pact {al} stars {sum(cost[:al])+q[b]['have'].get(61,0):.0f}")
    print(name,tag,f"[{time.time()-t0:.0f}s] avg {c.score(r):.4f}",'; '.join(o),flush=True)
full=search.carry(old,c)
show('old plan',full) if name.startswith('ctl') else None
p=search.solve_from(c,full,cut);show('planned anew',p)
s=search.Search(c)
try: p,said=s.better(p,sec,thr)
finally: s.close()
show('searched',p)
json.dump(dict(days=p['days'],levels=p['levels'],uses=[[n,k,x] for (n,_r,k),x in p['uses'].items()]),open(f'tg_{name}.json','w'))
c.strength.close()
