import sys, os, re, zipfile, time, json
import UnityPy
from multiprocessing import Pool
W=sys.argv[1]; mode=sys.argv[2]
ZP=os.path.join(W,"apk_pull","split_UnityDataAssetPack.apk")
rx=re.compile(rb'[\x20-\x7e]{3,160}')
def work(names):
    z=zipfile.ZipFile(ZP); out=set(); err=0
    for n in names:
        try:
            data=z.read(n); env=UnityPy.load(data)
            for o in env.objects:
                if o.type.name in ("Texture2D","AudioClip","Mesh","Sprite","AnimationClip","Shader","Material","VideoClip","Font"): continue
                try: raw=bytes(o.get_raw_data())
                except Exception: continue
                for m in rx.finditer(raw):
                    s=m.group().decode()
                    out.add(s)
                    for t in re.split(r'[\s,;:|/\\"\']+',s):
                        if len(t)>=3: out.add(t)
        except Exception: err+=1
    return out,err
if __name__=="__main__":
    z=zipfile.ZipFile(ZP)
    names=[i.filename for i in z.infolist() if "yoo/DefaultPackage/" in i.filename and i.filename.endswith(".bundle")]
    if mode=="test": names=names[:300]
    print("bundles",len(names),flush=True)
    chunks=[names[i::64] for i in range(64)]
    t0=time.time(); allc=set(); errs=0
    with Pool(8) as p:
        for k,(s,e) in enumerate(p.imap_unordered(work,chunks)):
            allc|=s; errs+=e; print("chunk",k+1,"strings",len(allc),"errs",errs,round(time.time()-t0),"s",flush=True)
    open(os.path.join(W,"text","bundle_strings_%s.txt"%mode),"w",encoding="utf-8").write("\n".join(allc))
