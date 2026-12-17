from grid2 import *
def mortal(job):
    order,charms,stage,seed,turns=job
    rng=random.Random(seed)
    pas=[ids[x] for x in charms]; acts=[ACTS[i] for i in order]
    u=C.me("Shushi",acts,pas); u.t=u.interval
    skills=[dict(shape(i),id=i,cd=ACTS[i]["cd"],last=0,hits=[1],falloff=0,el=ACTS[i]["el"],ai=(-1,-1),name=C.NAME[i]) for i in order]
    move=int(G.bs.curve(50,G.bs.SUBRANK_IDX)["MoveDist"])
    me=G.G("me",u,G.PLAYER,G.body(3100),move,skills,(G.AI["PlayerAiPriorityId"],G.AI["PlayerLastAiPriorityId"]),G.UP)
    units=[me]+monsters(STAGES[stage])
    f=C.Fight([u],[g.u for g in units[1:]],False); f.immortal={0}
    n=0; early=0; missed=0
    while n<turns and len(units)>1:
        units[:]=[x for x in units if x is me or x.u.hp>0]
        if len(units)==1: break
        g=min(units,key=lambda x:x.u.t); g.u.t+=g.u.interval; g.round+=1
        ready=[s for s in g.skills if g.round-s["last"]>s["cd"]]
        budget=g.move
        if g is not me:
            g.u.ctrl_acc+=g.u.ctrl_p; g.u.ctrl_p=0
            if g.u.ctrl_acc>=1: g.u.ctrl_acc-=1; continue
            best=None
            if ready:
                s=ready[0]; best=G.choose(g,s,units,budget,G.AI["MonsterNearAiPriorityId"] if s["near"] else g.prio[0],rng)
                if best: g.pos=best[1]; s["last"]=g.round
            if not best: g.pos=G.approach(g,units,budget)
            continue
        cast_any=False
        for k,s in enumerate(ready):
            prio=g.prio[1 if k==len(ready)-1 else 0]
            best=G.choose(g,s,units,budget,prio,rng)
            if best is None: missed+=1; continue
            _,pos,steps,cell=best; g.pos=pos; budget-=steps
            cast(f,g,s,pos,cell,units,rng); units[:]=[x for x in units if x is me or x.u.hp>0]; s["last"]=g.round; cast_any=True
        if ready and not cast_any: g.pos=G.approach(g,units,budget)
        n+=1
        if n==4: early=u.dealt
    return n, len(units)-1, u.dealt


SETS={"my earlier set":["Blazing Fire Ring","Flame Jet","Wind's Delight","Tempest Sphere"],
 "Fireball + Chain":["Blazing Fire Ring","Fireball","Lightning Chain","Wind's Delight"],
 "Cyclone + Chain":["Cyclone","Blazing Fire Ring","Wind's Delight","Lightning Chain"],
 "boss set":["Flame Jet","Wind's Delight","Water Shot","Tempest Sphere"]}
if __name__=="__main__":
    with mp.Pool(max(2,mp.cpu_count()-2)) as P:
        for name,sk in SETS.items():
            o=tuple(ids[x] for x in sk); line=[]
            for st in STAGES:
                r=P.map(mortal,[(o,CHARMS,st,100+k,60) for k in range(16)])
                line.append("%s %.1f turns%s"%(st,sum(x[0] for x in r)/16,"" if all(x[1]==0 for x in r) else " (not cleared)"))
            print(name,"|"," | ".join(line),flush=True)
