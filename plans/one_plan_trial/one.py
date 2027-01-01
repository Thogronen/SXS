import subprocess,sys,time,ctypes,os
W,secs,seeds=sys.argv[1],sys.argv[2],sys.argv[3].split(',')
class SYS(ctypes.Structure): _fields_=[("length",ctypes.c_ulong),("load",ctypes.c_ulong)]+[(f"f{i}",ctypes.c_ulonglong) for i in range(7)]
def free():
    s=SYS(length=ctypes.sizeof(SYS)); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); return s.f1/2**30
def cpu():
    a=[ctypes.c_ulonglong() for _ in range(3)]; ctypes.windll.kernel32.GetSystemTimes(*map(ctypes.byref,a)); return [x.value for x in a]
def gpu():
    try: return subprocess.run(["nvidia-smi","--query-gpu=temperature.gpu,power.draw,utilization.gpu","--format=csv,noheader"],capture_output=True,text=True,timeout=5,creationflags=0x08000000).stdout.strip()
    except Exception as e: return type(e).__name__
log=open(f"{W}/watch.log","a")
def say(x): log.write(time.strftime("%H:%M:%S ")+x+"\n"); log.flush(); os.fsync(log.fileno())
for seed in seeds:
    for n in ("old","new"):
        say(f"start {n} seed {seed}, free {free():.1f} GB"); out=f"{W}/{n}1_{seed}"
        p=subprocess.Popen([f"{W}/{n}.exe","search",f"{W}/model.json",f"{W}/plan.json",out+".json",secs,"1",seed,"0"],stderr=open(out+".txt","w"),creationflags=0x4000)
        low=99; was=cpu()
        while p.poll() is None:
            time.sleep(2); f=free(); low=min(low,f); c=cpu(); tot=(c[1]-was[1])+(c[2]-was[2]); busy=100*(1-(c[0]-was[0])/max(tot,1)); was=c
            say(f"{n} free {f:.1f} GB cpu {busy:.0f}% gpu {gpu()}")
            if f<5: p.kill(); say("STOPPED low memory")
        say(f"end {n} seed {seed} code {p.returncode} lowest free {low:.1f} GB"); print(n,seed,p.returncode,"lowest free %.1f"%low); print(open(out+".txt").read(),flush=True)
