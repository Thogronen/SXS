import sys,time
sys.path.insert(0,r"C:\Github\SXS\sim_fast")
import engine as E
if __name__=="__main__":
    ids=None
    for W in (0,4,8,14):
        eng=E.Engine(workers=W); ids=eng.ids
        o=tuple(ids[x] for x in ["Blazing Fire Ring","Flame Jet","Wind's Delight","Tempest Sphere"])
        ch=["Lightning Mystery","Unstable Aura","Elemental Mystery","Mana Surge"]
        jobs=[(o,ch,s,100+k,12) for s in ("farm wolves","farm rider pack","Golem","Geocrusher") for k in range(30)]
        eng.run(jobs[:8]) 
        t=time.time(); eng.run(jobs,chunksize=3 if W else None); dt=time.time()-t
        print("workers",W,"%d fights %.2fs  %.0f fights/s"%(len(jobs),dt,len(jobs)/dt)); eng.close()
