import re,zipfile,os,json,UnityPy,struct,sys
S='C:/Github/SXS'
raw=open(S+'/data/manifests/PackageManifest_DefaultPackage_160_157112.v3.bytes','rb').read()
B={m.group(1).decode('utf8','ignore'):m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})',raw)}; R={v:k for k,v in B.items()}
z=zipfile.ZipFile(S+'/apk_pull/split_UnityDataAssetPack.apk'); N=set(z.namelist()); CAB={k.lower():v for k,v in json.load(open(S+'/work/cab_index.json')).items()}
env=UnityPy.Environment(); loaded=set(); miss=set()
def lb(h):
    if h in loaded: return
    loaded.add(h); f=f'assets/yoo/DefaultPackage/{h}.bundle'
    if f in N: env.load_file(z.read(f))
    else: miss.add(R.get(h,h))
def res(o,fid,pid):
    f=o.assets_file
    if fid:
        m=re.search('cab-[0-9a-f]{32}',(f.externals[fid-1].path or f.externals[fid-1].name).lower())
        if not m or m.group(0) not in CAB: return None
        c=m.group(0); lb(CAB[c]); sf=next((v for k,v in env.cabs.items() if k.lower()==c),None)
        return sf.objects.get(pid) if sf is not None and hasattr(sf,'objects') else None
    return f.objects.get(pid)
def comps(go): return [(c.component if hasattr(c,'component') else c[1]) for c in go.m_Component]
def refs(o,types):
    d=o.get_raw_data(); out=[]
    for i in range(28,len(d)-11,4):
        f,p=struct.unpack_from('<iq',d,i)
        if 0<=f<=len(o.assets_file.externals) and abs(p)>2**32:
            t=res(o,f,p)
            if t is not None and t.type.name in types: out.append((i,t))
    return out
