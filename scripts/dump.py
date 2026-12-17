import sys, os, UnityPy
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
n=0
for sub in ("Config",):
    d=os.path.join(src,sub)
    for fn in os.listdir(d):
        if not fn.endswith(".bundle"): continue
        try: env=UnityPy.load(os.path.join(d,fn))
        except Exception as e: print("ERR",fn,e); continue
        for o in env.objects:
            if o.type.name!="TextAsset": continue
            t=o.read(); b=t.m_Script.encode("utf-8","surrogateescape") if isinstance(t.m_Script,str) else bytes(t.m_Script)
            open(os.path.join(out,t.m_Name+".bin"),"wb").write(b); n+=1
print("tables",n)
