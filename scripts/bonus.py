import sys, os, json, glob, re, collections
W=sys.argv[1]
J=lambda n: json.load(open(os.path.join(W,"json",n+".json"),encoding="utf-8"))
gs=J("TbGameSettings")[0]
for k in ("FastHangUpItemId","DayFreeFastHangUpTimes","HangUpCalcMaxLevelUp","ResetHangUpIdList","RepaireGuideBaseHangUpAwardSeconds","MaxStatueInteractionCountOneDay","BaseBlessingLevel","GoddessToBlessingLevel","LostGoddnessHangUpEfficiencyAwardWeights"): print(k,"=",json.dumps(gs[k])[:200])
hl=J("TbHomeLevelInfo"); print("HomeLevel rows",len(hl),"first",hl[:3],"last",hl[-2:])
print("TbFastHangUpInfo:",json.dumps(J("TbFastHangUpInfo"))[:600])
# which tables mention HangUp-related PropTypes anywhere
pat=re.compile(r'HangUp\w*(Percent|Add|MaxStore|All)\w*')
src=collections.defaultdict(collections.Counter)
def walk(x,tn):
    if isinstance(x,str):
        for m in pat.finditer(x): src[tn][m.group()]+=1
    elif isinstance(x,list):
        for y in x: walk(y,tn)
    elif isinstance(x,dict):
        for k,y in x.items():
            for m in pat.finditer(k): src[tn][m.group()]+=1
            walk(y,tn)
for f in glob.glob(os.path.join(W,"json","*.json")): walk(json.load(open(f,encoding="utf-8")),os.path.basename(f)[:-5])
for tn,c in sorted(src.items(),key=lambda x:-sum(x[1].values()))[:30]: print(f"  {tn:<42}{sum(c.values()):>6}  {dict(c.most_common(4))}")
