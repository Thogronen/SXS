import sys, os, re, struct, csv, collections
W=sys.argv[1]
src=open(os.path.join(W,"src_Console","Common","PropType.cs"),encoding="utf-8").read() if os.path.exists(os.path.join(W,"src_Console","Common","PropType.cs")) else None
if src is None:
    import glob; f=[p for p in glob.glob(os.path.join(W,"src_*","**","PropType.cs"),recursive=True)][0]; src=open(f,encoding="utf-8").read()
pt={int(v):n for n,v in re.findall(r'\n\s+(\w+)\s*=\s*(\d+)',src)}
print("PropType enum entries",len(pt))
b=open(os.path.join(W,"extract","11e11b3ef06eaece6061f07f8f399542.rawfile"),"rb").read()
assert struct.unpack_from("<I",b,0)[0]==1280328262
ver=struct.unpack_from("<H",b,4)[0]; secOff,idxOff=struct.unpack_from("<ii",b,6)
p=secOff; ns=struct.unpack_from("<i",b,p)[0]; p+=4; secs=[]
for _ in range(ns):
    n=struct.unpack_from("<H",b,p)[0]; p+=2; secs.append([pt.get(struct.unpack_from("<H",b,p+2*j)[0],f"prop{struct.unpack_from('<H',b,p+2*j)[0]}") for j in range(n)]); p+=2*n
p=idxOff; ncls=struct.unpack_from("<i",b,p)[0]; p+=4; idx={}
for _ in range(ncls):
    cid,mn,mx=struct.unpack_from("<iii",b,p); p+=12; cnt=mx-mn+1; offs=struct.unpack_from(f"<{cnt}i",b,p); p+=4*cnt; idx[cid]=(mn,mx,offs)
def varint(pos):
    v=0;s=0
    while True:
        x=b[pos]; pos+=1; v|=(x&0x7f)<<s; s+=7
        if not x&0x80 or s>=64: break
    r=v>>1
    return (~r if v&1 else r),pos
rows=0
out=csv.writer(open(os.path.join(W,"level_props.csv"),"w",newline="",encoding="utf-8")); out.writerow(["class_id","level","prop","value_raw","value_scaled_if_float"])
summ={}
for cid,(mn,mx,offs) in idx.items():
    props=set()
    for lv in range(mn,mx+1):
        o=offs[lv-mn]
        if o==-1: continue
        si,pos=varint(o); 
        for name in secs[si]:
            v,pos=varint(pos)
            if v: out.writerow([cid,lv,name,v,v/10000]); rows+=1; props.add(name)
    summ[cid]=(mn,mx,props)
print("sections",ns,"classes",ncls,"rows",rows)
for cid,(mn,mx,pr) in list(summ.items())[:12]: print(f"  class {cid}: levels {mn}-{mx}, props {sorted(pr)[:6]}")
