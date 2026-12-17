"""Sorcerer build on the real grid: grid_sim's geometry and movement, cls_sim's damage and charms."""
import sys, json, math, random, itertools, time, multiprocessing as mp
from mine import *                      # cls_sim with today's stats, relics, ranks, extra skills
import mine, grid_sim as G
ids={C.NAME[i]:i for i in C.NAME}
G.MONSTER_LEVEL=44
STAGES={"farm wolves":62044,"farm rider pack":63044,"slime boss pack":1242,"Golem":64044,"Geocrusher":30105}
PACKS=("farm wolves","farm rider pack","slime boss pack"); BOSSES=("Golem","Geocrusher")
ACTS={a["id"]:a for a in C.ACTIVE["Fashi"]+C.MAGE_EXTRA+mine.NEW+C.ACTIVE["Shushi"]}
CHARMS=["Lightning Mystery","Unstable Aura","Elemental Mystery","Mana Surge"]
SHAPE={}; MON={}
def shape(sid):
    if sid==10030: SHAPE[sid]=dict(range=[(x,y) for x in range(-4,5) for y in range(-4,5) if abs(x)+abs(y)<=4],near=False,anchor=0,reset=False,waves=0,areas=[[(0,0)]])   # no hit entity: range from skill text
    if sid not in SHAPE: SHAPE[sid]=G.skill_shape(G.bs.q("select EcEntityId from TbSkillInfo where ClassId=?",sid)[0][0])
    return SHAPE[sid]
def monsters(st):
    if st not in MON: MON[st]=G.monsters(st)
    out=[]
    for m in MON[st]:
        u=C.U(m.name,m.u.s,44,1,False); u.t=u.interval
        g=G.G(m.name,u,m.pos,m.offsets,m.move,[dict(s) for s in m.skills],m.prio,m.face); out.append(g)
    return out
def free(o,pos,units):
    cells=o.cells(pos)
    return cells<=G.GROUND and not any(cells&x.cells() for x in units if x is not o)

def cast(f,me,s,pos,cell,units,rng):
    sid=s["id"]; a=ACTS[sid]; kw=a["kw"]
    target,d,areas,picks=G.aim(me,s,pos,cell); me.face=d
    foes=[o for o in units if o.side!=me.side]
    fr,fx=C.dmg(sid,b.WIND_WAVE if s["waves"] else a["f"])
    seen={}; struck=[]; boost=1+me.u.burst; me.u.burst=0.0
    def strike(o):
        n=seen.get(o,0); seen[o]=n+1
        f.hit(me.u,o.u,fr,fx,a["el"],doom=kw.get("doom",False),mult=boost*(1-(.35 if s["waves"] else kw.get("falloff",0)))**n)
        if kw.get("freeze") and n==0: f.control(me.u,o.u,kw["freeze"])
        struck.append(o)
        # Unstable Aura knockback: 25% trigger x 60% base chance, one grid away
        if 10512 in me.u.passives and not o.u.s.get("Resilience") and rng.random()<.25*.6:
            v=(o.pos[0]-me.pos[0],o.pos[1]-me.pos[1]); step=G.facing(v,me.face); to=G.add(o.pos,step)
            if free(o,to,units): o.pos=to
    if s["waves"]:
        for i in range(s["waves"]):
            live=[x for x,p in zip(areas,picks) if any(p in o.cells() for o in foes)] or areas
            area=rng.choice(live)
            for o in foes:
                if o.cells()&area: strike(o)
    elif sid==10001:
        hit=[o for o in foes if o.cells()&areas[0]]
        for i in range(a["nhits"]):
            for o in hit[:1]: strike(o)
    else:
        n=a["nhits"] if kw.get("each") else 1
        cover=areas[:max(1,n)] if n>1 else areas[:1]
        for i in range(n):
            area=areas[min(i,len(areas)-1)]
            for o in [o for o in foes if o.cells()&area]: strike(o)
        if sid==10030 and struck:                      # Lightning Chain
            last=struck[0]; used={last}
            for j in range(8):
                near=[o for o in foes if o not in used and G.gap(o.cells(),last.cells())<=4]
                if not near: break
                last=rng.choice(near); used.add(last); strike(last)
        if sid==10006:                                 # Cyclone: drag what was hit to the target
            for o in sorted(set(struck),key=lambda o:G.dist(o.pos,target)):
                if o.u.s.get("Resilience"): continue
                spots=[G.add(target,(x,y)) for x in range(-3,4) for y in range(-3,4)]
                for p in sorted(spots,key=lambda p:G.dist(p,target)):
                    if G.dist(p,target)>=G.dist(o.pos,target): break
                    if free(o,p,units): o.pos=p; break

    after(f,me,struck,rng,sid)

def after(f,me,struck,rng,sid):
    if ACTS[sid]["el"]=="Fire" and 10576 in me.u.passives and struck:
        pr=f.p(.2)
        if pr:
            fr,fx=C.dmg(10576,.443)
            for o in set(struck): f.burn_apply(me.u,o.u,(fr,fx),pr)

def fight(job):
    order,charms,stage,seed,turns=job
    rng=random.Random(seed)
    pas=[ids[x] for x in charms]; acts=[ACTS[i] for i in order]
    u=C.me("Shushi",acts,pas); u.t=u.interval
    skills=[dict(shape(i),id=i,cd=ACTS[i]["cd"],last=0,hits=[1],falloff=0,el=ACTS[i]["el"],ai=(-1,-1),name=C.NAME[i]) for i in order]
    move=int(G.bs.curve(50,G.bs.SUBRANK_IDX)["MoveDist"])
    me=G.G("me",u,G.PLAYER,G.body(3100),move,skills,(G.AI["PlayerAiPriorityId"],G.AI["PlayerLastAiPriorityId"]),G.UP)
    units=[me]+monsters(STAGES[stage])
    f=C.Fight([u],[g.u for g in units[1:]],False); f.immortal={0,1}
    n=0; early=0; missed=0
    while n<turns:
        g=min(units,key=lambda x:x.u.t); g.u.t+=g.u.interval; g.round+=1
        ready=[s for s in g.skills if g.round-s["last"]>s["cd"]]
        budget=g.move
        if g is not me:
            if g.u.burn and g.u.burn[0]>0:
                f.hit(g.u.burn[2],g.u,*g.u.burn[1],"Fire",tech=False,mult=g.u.burn[3]); g.u.burn[0]-=1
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
            if ACTS[s["id"]]["kw"].get("burst"):
                u.burst=.5; s["last"]=g.round; continue
            prio=g.prio[1 if k==len(ready)-1 else 0]
            best=G.choose(g,s,units,budget,prio,rng)
            if best is None: missed+=1; continue
            _,pos,steps,cell=best; g.pos=pos; budget-=steps
            cast(f,g,s,pos,cell,units,rng); s["last"]=g.round; cast_any=True
        if ready and not cast_any: g.pos=G.approach(g,units,budget)
        n+=1
        if n==4: early=u.dealt
    return u.dealt, early, missed

def names(o): return " > ".join(C.NAME[i] for i in o)
SEEDS=8
def table(P,orders,charms,stages,seeds=SEEDS):
    jobs=[(o,charms,s,100+k,12) for o in orders for s in stages for k in range(seeds)]
    res=P.map(fight,jobs,chunksize=2)
    out={}
    for j,r in zip(jobs,res): out.setdefault(j[0],{}).setdefault(j[2],[]).append(r)
    summ={}
    for o,d in out.items():
        gm=lambda i: C.gmean([sum(x[i] for x in v)/len(v) for v in d.values()])
        summ[o]=(gm(0),gm(1),sum(x[2] for v in d.values() for x in v)/sum(len(v) for v in d.values()))
    return summ
if __name__=="__main__":
    t=time.time()
    with mp.Pool(max(2,mp.cpu_count()-2)) as P:
        for label,names_,stages in (("PACKS",["Blazing Fire Ring","Flame Jet","Wind's Delight","Tempest Sphere"],PACKS),("BOSSES",["Flame Jet","Wind's Delight","Water Shot","Tempest Sphere"],BOSSES)):
            rec=tuple(ids[x] for x in names_)
            r=table(P,list(itertools.permutations(rec)),CHARMS,stages)
            ref=r[rec]
            rank=sorted(r.items(),key=lambda kv:-kv[1][0])
            print("==",label,"orders: recommended order rank %d of 24"%(1+[k for k,_ in rank].index(rec)))
            for k,v in rank[:4]+rank[-1:]: print("  %+5.1f%% 4-turn %+5.1f%% missed %.1f  %s"%(100*(v[0]/ref[0]-1),100*(v[1]/ref[1]-1),v[2],names(k)),flush=True)
            v=ref; print("  recommended: %.0f, missed casts %.1f"%(v[0],v[2]))
            g=table(P,[rec],[x if x!="Unstable Aura" else "Gale Shield" for x in CHARMS],stages)[rec]
            print("  Gale Shield instead of Aura: %+.1f%% (4-turn %+.1f%%)  %.0fs"%(100*(g[0]/ref[0]-1),100*(g[1]/ref[1]-1),time.time()-t),flush=True)
