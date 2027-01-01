"""How much of the general shop's materials a plan buys. From C:\\Github\\SXS: python plans/checks/shop_left.py plan.json"""
import json,sys
sys.path.insert(0,'scripts')
import year
o=json.load(open(sys.argv[1],encoding='utf-8'));c=year.build(o['base'],o['cfg']);B=sorted(year.tables.season_bounds().items())
q=c.play(year.search.carry(o,c));P,used=q['path'],q['used']
N={41300:'Raw Ore',42200:'Battle Essence',41400:'Chrono Sand',41401:'Rare Chrono Sand',1500:'Basic Treats'}
seen=0
for name,u in c.uses.items():
    if not name.startswith('gen shop') or 'refresh' in name: continue
    it=int(name.split()[2])
    if it not in N: continue
    if not seen: seen=1;print(u)
    g={s:(sum(x for d,x in used.get(name,{}).items() if a<=int(d)<=e)) for s,(a,e) in B}
    g={s:round(v) for s,v in g.items() if v>=.5}
    rk=int(name.split()[-1]);days=[d for d in P if P[d]['levels']['rank']>=rk and (not u.until_rank or P[d]['levels']['rank']<u.until_rank)]
    if days: print(N[it],name,'| days',min(days),max(days),len(days),'| cost',{k:round(v) for k,v in u.cost.items()},'gives',{k:round(v) for k,v in {**u.flat,**u.scaled}.items()},'| cap d/w/m/season',u.cap_daily,u.cap_weekly,u.cap_monthly,u.cap_season,u.group_cap,u.group_period,u.group_limit,'| bought',g)
c.strength.close()
