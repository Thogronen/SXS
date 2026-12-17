import sys, os, json, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
a=J("TbActivityInfo"); print(list(a[0].keys()))
print(json.dumps(a[0],ensure_ascii=False)[:700]); print(json.dumps(a[300],ensure_ascii=False)[:700])
print(collections.Counter(x["ActivityType"] for x in a).most_common(40))
print("ReleaseType-ish keys:",[k for k in a[0] if "Release" in k or "Server" in k or "Start" in k or "Dur" in k or "End" in k or "Cycle" in k or "Loop" in k])
