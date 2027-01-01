"""Solve, play, go on from what was really played; as long as it gets better. chain.py tag plan rounds [reach]"""
import sys,json,subprocess,time,shutil,os
import onelp2 as O
tag,start,N=sys.argv[1],sys.argv[2],int(sys.argv[3]); reach=int(sys.argv[4]) if len(sys.argv)>4 else 14; T=lambda x:print(x,flush=True); M="model_o.json"; t0=time.time()
def facts(p,f,c,M=M):
    subprocess.run(["./op4.exe","facts",M,p,f],check=True); return float(subprocess.run([sys.executable,"canon.py",".",f,c],capture_output=True,text=True,check=True).stdout.split()[1])
def play(p,M=M): return float(subprocess.run(["./op4.exe","play",M,p,tag+"_o.json"],capture_output=True,text=True,check=True).stderr.split()[1].strip(","))
known=set(); best=facts(start,f"{tag}_f.json",f"{tag}_c.json"); shutil.copy(start,f"{tag}_best.json"); T(f"start {best:.6f}")
for it in range(N):
    s=O.load(M,f"{tag}_f.json",f"{tag}_c.json",tag); b=O.build(s,reach,lambda x:None); got=[]
    def each(x,k):
        for sh in (1.0,0.6):
            p=f"{tag}_try{k}_{sh}.json"; O.plan(s,b,x,p,sh); got.extend((play(p,w),p,w) for w in (M,))
    O.grow(b,secs=120,tell=lambda x:T(x) if "gain" in x else None,rounds=1,each=each,known=known); sc,p,w=max(got)
    T(f"{it}: reach {reach} played {[round(g[0],4) for g in got]}  {time.time()-t0:.0f}s")
    if sc>best+1e-5: best=sc; facts(p,f"{tag}_f.json",f"{tag}_c.json",w); best=play(f"{tag}_c.json"); shutil.copy(f"{tag}_c.json",f"{tag}_best.json")
    elif reach>2: reach=reach//2
    else: break
T(f"best {best:.6f}")
