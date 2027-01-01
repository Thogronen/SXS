"""Runs each step only after the graphics card has been idle for a minute; a run the guard stops is done again."""
import subprocess,sys,time
W,steps=sys.argv[1],sys.argv[2].split(","); end=time.time()+3*3600
def watts():
    try: return float(subprocess.run(["nvidia-smi","--query-gpu=power.draw","--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=5,creationflags=0x08000000).stdout)
    except Exception: return 999
for s in steps:
    while time.time()<end:
        q=0
        while q<12 and time.time()<end: q=q+1 if watts()<60 else 0; time.sleep(5)
        if time.time()>=end: print("gave up waiting",flush=True); sys.exit(1)
        r=subprocess.run([sys.executable,W+"/ramp2.py",W,s],capture_output=True,text=True).stdout
        if "graphics card busy" in r: print("stopped, card busy; again later",flush=True); continue
        print(s,r[:800],flush=True); break
