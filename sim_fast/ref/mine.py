import itertools, math, random, json, time, multiprocessing as mp
import grp                                  # today's totals, level-5 relics
C=grp.C; b=C.b; A=C.A
def fac(s): 
    h,cd=b.COMP.active_hits(s,C.BASE[C.QUAL[s]],38)
    ec=b.q("select EcEntityId from TbSkillInfo where ClassId=?",s)[0][0]
    return json.loads(b.q("select PropFactors from TbEntityProp where EntityId=?",ec)[0][0])["SkillAttack1"]/10000
NEW=[A(10000,"Water",fac(10000),area=1,cd=0), A(10001,"Wind",fac(10001),5,1,each=True),
     A(10005,"Wind",fac(10005),area=3), A(10006,"Wind",fac(10006),area=5),
     A(10035,"Water",fac(10035),area=3,freeze=.4), A(10020,"None",0,heal=.03,cd=1),
     A(10019,"None",0,stone=True,cd=5,zero=True)]
ACT={a["id"]:a for a in C.ACTIVE["Fashi"]+C.MAGE_EXTRA+NEW+[x for x in C.ACTIVE["Shushi"] if x["id"] in (10030,10004,10038)]}
PAS=[10520,10555,10583,10550,10513,10561,10512,10521,10522,10559,10578,10502,10569,10602]
_st=C.stats_for
def stats(cls,pas,act):
    s=_st(cls,pas,act)
    for p in (10521,10522,10559):
        if p in pas: b.add(s,b.COMP.passive_stats(p,C.rank_of(p),38))
    return s
C.stats_for=stats
_cast=C.Fight.cast
def cast(self,u,a):
    if a["kw"].get("stone"):
        s=dict(u.s)
        for k,v in dict(Attack=.70,Defence=.80,Speed=.70).items(): s[k]*=v
        s["MaxHp"]=u.max*.18
        m=C.U("stone",s,u.level,u.side,True,summon=True); m.owner=u; m.life=5; m.kind="stone"; m.t=self.now; m.rank_scale=u.rank_scale
        self.units.append(m); return
    return _cast(self,u,a)
C.Fight.cast=cast
_st2=C.Fight.summon_turn
def summon_turn(self,m):
    if m.kind!="stone": return _st2(self,m)
    foes=self.enemies(m)
    if not foes: return
    self.hit(m,foes[0],.45,0,"None")
    m.life-=1
    if m.life<=0: m.hp=0; self.units.remove(m)
C.Fight.summon_turn=summon_turn
_hit=C.Fight.hit
def hit(self,a,d,frac,fixed,el,tech=True,doom=False,mult=1.0,block=None):
    real=tech and not a.owner
    if real and 10578 in a.passives:
        n=bool(d.burn and d.burn[0]>0)+bool(d.erosion)+bool(d.weak[0]>0)+bool(d.ctrl_p>0 or d.skip)
        mult*=1+.075*C.R(3000,3,"StatusDmgAddPer")*min(3,n)
    r=_hit(self,a,d,frac,fixed,el,tech=tech,doom=doom,mult=mult,block=block)
    if real and 10512 in a.passives and el!="x":
        pr=self.p(.25)
        if pr: _hit(self,a,d,.40,0,"Wind",tech=False,mult=pr)
    return r
C.Fight.hit=hit
AREA=grp.CASE["half"]
ACT={k:dict(v,area=AREA(v["area"])) for k,v in ACT.items()}
def ev(key,scen=None):
    ai,ps=key
    k,d=C.evaluate("Shushi",[ACT[i] for i in ai],list(ps),scen or C.ALLSCEN)
    return (-math.log(k)+.35*math.log(d),k,d)
def climb(seed):
    rng=random.Random(seed); cache={}
    def f(a,p):
        key=(tuple(sorted(a)),tuple(sorted(p)))
        if key not in cache: cache[key]=ev(key)
        return cache[key][0]
    a=rng.sample(list(ACT),4); p=rng.sample(PAS,4); v=f(a,p)
    while True:
        moves=[([x if x!=o else n for x in a],p) for o in a for n in ACT if n not in a]+[(a,[x if x!=o else n for x in p]) for o in p for n in PAS if n not in p]
        best=max(moves,key=lambda m:f(*m))
        if f(*best)<=v+1e-9: break
        a,p=best; v=f(a,p)
    key=(tuple(sorted(a)),tuple(sorted(p)))
    return (cache[key],key)
def nm(key): return " | ".join(C.NAME[i] for i in key[0])+"  ||  "+" | ".join(C.NAME[i] for i in key[1])
if __name__=="__main__":
    t=time.time()
    print({C.NAME[i]:round(ACT[i]["f"] or 0,3) for i in ACT})
    with mp.Pool(max(2,mp.cpu_count()-2)) as P: res=P.map(climb,range(120))
    uniq=sorted({k:v for v,k in res}.items(),key=lambda x:-x[1][0])
    top=uniq[0]
    print("starts reaching best:",sum(1 for v,k in res if k==top[0]),"of 120; %.0fs"%(time.time()-t))
    for k,v in uniq[:5]: print("kill %.0f die %.0f  %s"%(v[1],v[2],nm(k)))
    cur=((10028,10031,10036,10072),(10520,10550,10555,10583))
    for label,key in (("current",cur),("best",top[0])):
        r=ev(key); fm=ev(key,C.FARM); bo=ev(key,C.BOSS)
        print(label,"all kill %.0f die %.0f | farm kill %.0f | boss kill %.0f die %.0f"%(r[1],r[2],fm[1],bo[1],bo[2]))
