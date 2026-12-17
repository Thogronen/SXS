import sys, os, json, glob, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
names=sorted(os.path.basename(f)[:-5] for f in glob.glob(os.path.join(W,"json","*.json")))
act=[n for n in names if n.startswith("TbActivity")]
print(len(act),"Activity tables")
for n in act:
    d=J(n); print(f"{n:<48}{len(d):>6}", list(d[0].keys())[:7] if d else "")
