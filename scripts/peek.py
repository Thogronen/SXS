import sys, os, UnityPy
root = sys.argv[1]
for fn in sorted(os.listdir(root))[:60]:
    if not fn.endswith(".bundle"): continue
    p = os.path.join(root, fn)
    head = open(p,"rb").read(8)
    try:
        env = UnityPy.load(p)
        objs = [(o.type.name, o.read().m_Name if hasattr(o.read(),"m_Name") else "") for o in env.objects]
        print(fn[:10], head[:7], len(objs), objs[:4])
    except Exception as e:
        print(fn[:10], head.hex(), "ERR", str(e)[:70])
