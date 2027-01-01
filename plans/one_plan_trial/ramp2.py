"""Search run after run, each from the last result; stops when memory gets short."""
import sys,json; W=sys.argv[1]; steps=[x.split(':') for x in sys.argv[2].split(',')]   # exe:threads:seconds:seed:start
src=open(f"{W}/one.py").read().split("for seed in seeds:")[0]; sys.argv=["",W,"1","1"]; exec(src)
last=None
for k,(n,th,secs,seed,start) in enumerate(steps):
    out=f"{W}/r_{n}_{th}_{seed}_{start}"; start=f"{W}/{start}.json"
    say(f"start {n} {th} threads {secs}s, free {free():.1f} GB")
    p=subprocess.Popen([f"{W}/{n}.exe","search",f"{W}/model.json",start,out+".json",secs,th,seed,"0"],stderr=open(out+".txt","w"),creationflags=0x4000); low=99; top=0; was=cpu()
    while p.poll() is None:
        time.sleep(2); f=free(); low=min(low,f); c=cpu(); busy=100*(1-(c[0]-was[0])/max(c[1]-was[1]+c[2]-was[2],1)); was=c; top=max(top,busy)
        say(f"{n} t{th} free {f:.1f} GB cpu {busy:.0f}% gpu {gpu()}")
        if f<5: p.kill(); say("STOPPED low memory")
        try: w=float(gpu().split(",")[1].split()[0])
        except Exception: w=0
        if w>100: p.kill(); say("STOPPED graphics card busy"); print("graphics card busy")
    say(f"end {n} {th} code {p.returncode} lowest {low:.1f}"); t=open(out+".txt").read()
    print(n,th,"threads code",p.returncode,"lowest free %.1f GB, top cpu %.0f%%"%(low,top)); print("\n".join(l for l in t.splitlines() if l.startswith(("start","best","moves","same"))),flush=True)
    if p.returncode==0: last=out+".json"
    else: break
