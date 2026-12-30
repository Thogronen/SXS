"""Runs a command at low priority and writes down what the PC is doing every 5 s, flushed to disk so it is there after a
freeze. Stops the command (and only it) when free memory falls under 3 GB. From C:\\Github\\SXS:
python plans/checks/watched.py log.csv plan.json command [args ..]     (plan.json: copied to plan.json.bak after each save)"""
import sys,os,time,json,shutil,subprocess,psutil
log,plan,cmd=sys.argv[1],sys.argv[2],sys.argv[3:]
p=subprocess.Popen(cmd,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
me=psutil.Process(p.pid);seen=0;psutil.cpu_percent()
def gpu():
    try: return subprocess.run(["nvidia-smi","--query-gpu=temperature.gpu,power.draw","--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=4).stdout.strip().replace(" ","")
    except Exception: return ","
with open(log,"a",encoding="utf-8") as f:
    f.write("time,free_gb,cpu_pct,run_gb,others,gpu_c,gpu_w\n")
    while p.poll() is None:
        try: tree=[me,*me.children(recursive=True)]
        except psutil.NoSuchProcess: break
        mine={x.pid for x in tree};used=0;others=[]
        for x in tree:
            try: used+=x.memory_info().rss
            except psutil.NoSuchProcess: pass
        for x in psutil.process_iter(["pid","name"]):
            if x.pid not in mine and (x.info["name"] or "").split(".")[0] in("year_plan","strength","royale","cargo","rustc","plan_opt"): others.append(x.info["name"].split(".")[0])
        free=psutil.virtual_memory().available/2**30
        f.write(f"{time.strftime('%H:%M:%S')},{free:.1f},{psutil.cpu_percent():.0f},{used/2**30:.2f},{'+'.join(others) or '-'},{gpu()}\n");f.flush();os.fsync(f.fileno())
        if free<3:
            f.write("STOPPED: under 3 GB free\n")
            for x in reversed(tree):
                try: x.kill()
                except psutil.NoSuchProcess: pass
            break
        try:
            if os.path.getmtime(plan)!=seen:
                time.sleep(1);json.load(open(plan,encoding="utf-8"));shutil.copy2(plan,plan+".bak");seen=os.path.getmtime(plan)
        except (OSError,ValueError): pass
        time.sleep(5)
sys.exit(p.wait())
