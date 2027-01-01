"""The whole-year run, watched: stopped when the graphics card works hard or memory runs short, taken up again when quiet."""
import subprocess,sys,time,ctypes,os
S="C:/Users/Thomas/AppData/Local/Temp/claude/s/503596315193/scratchpad"; R="C:/Github/SXS"; P=R+"/plans/sorcerer_one.json"
class M(ctypes.Structure): _fields_=[("l",ctypes.c_ulong),("load",ctypes.c_ulong)]+[(k,ctypes.c_ulonglong) for k in("tp","ap","tf","af","tv","av","x")]
def free(): m=M();m.l=ctypes.sizeof(m);ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));return m.ap/2**30
def watts():
    try: return float(subprocess.run(["nvidia-smi","--query-gpu=power.draw","--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=5,creationflags=0x08000000).stdout)
    except Exception: return 999
say=lambda x:print(time.strftime("%H:%M"),x,flush=True)
low=99
while True:
    quiet=0
    while quiet<6: quiet=quiet+1 if watts()<60 and free()>6 else 0; time.sleep(5)
    say("start, %.0f W, %.1f GB free"%(watts(),free()))
    a=[sys.executable,"-u","-X","utf8",R+"/scripts/year.py",S+"/fresh.json","--class","sorcerer","--plan",P,"--seconds","1800","--threads","6"]+([] if os.path.exists(P) else ["--start-from",R+"/plans/sorcerer_one_start.json"])
    with open(S+"/full_log.txt","a") as f:
        p=subprocess.Popen(a,stdout=f,stderr=f,cwd=R); busy=0
        while p.poll() is None:
            w,m=watts(),free(); low=min(low,m); busy=busy+1 if w>90 else 0
            if busy>=3 or m<2.5:
                subprocess.run(["taskkill","/F","/T","/PID",str(p.pid)],capture_output=True); say("stopped: %.0f W, %.1f GB free"%(w,m)); break
            time.sleep(3)
        else: say("ended, code %s; least memory free %.1f GB"%(p.returncode,low)); break
