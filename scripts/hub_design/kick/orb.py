import re,zipfile,os,json,UnityPy,struct
S='C:/Github/SXS'; H=os.path.dirname(os.path.abspath(__file__)); O=H+'/raw/orb'; os.makedirs(O,exist_ok=True)
raw=open(S+'/data/manifests/PackageManifest_DefaultPackage_160_157112.v3.bytes','rb').read()
B={m.group(1).decode('utf8','ignore'):m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})',raw)}; R={v:k for k,v in B.items()}
z=zipfile.ZipFile(S+'/apk_pull/split_UnityDataAssetPack.apk'); CAB=json.load(open(S+'/work/cab_index.json')); CAB={k.lower():v for k,v in CAB.items()}
env=UnityPy.Environment(); loaded=set()
def lb(h):
    if h not in loaded: loaded.add(h); env.load_file(z.read(f'assets/yoo/DefaultPackage/{h}.bundle'))
def res(o,fid,pid):
    "PPtr -> object reader"
    f=o.assets_file
    if fid: 
        e=f.externals[fid-1]; c=re.search('cab-[0-9a-f]{32}',(e.path or e.name).lower()).group(0); lb(CAB[c]); 
        sf=env.cabs.get(c) or env.cabs.get(c.upper())
        if sf is None:
            sf=next((v for k,v in env.cabs.items() if k.lower()==c),None)
        return sf.objects.get(pid) if sf is not None and hasattr(sf,'objects') else None
    return f.objects.get(pid)
n=[k for k in B if 'scriptableconfig_modules_pet' in k]; print(n); lb(B[n[0]])
st=[o for p,o in env.container.items() if p.endswith('PetGachaSettings.asset')][0].deref(); d=st.get_raw_data(); print(len(d),[getattr(e,'path',e) for e in st.assets_file.externals][:20])
seen=[]
print(list(env.cabs)[:5])
print([struct.unpack_from('<iq',d,i) for i in range(28,130,4)])
for i in range(0,len(d)-11,4):
    f,p=struct.unpack_from('<iq',d,i)
    if 0<=f<=len(st.assets_file.externals) and abs(p)>2**32:
        t=res(st,f,p)
        if t is not None: 
            nm=t.read().m_Name if t.type.name in('GameObject','Material','Texture2D','AnimationClip') else ''; prev=struct.unpack_from('<i',d,i-4)[0]; print(i,'q',prev,t.type.name,nm); seen.append((prev,t))
def comps(go): return [(c.component if hasattr(c,'component') else c[1]) for c in go.m_Component]
def dump(t,dp=0):
    go=t.read() if hasattr(t,'read') else t
    cs=comps(go); tr=cs[0].read(); out=[]
    for c in cs:
        if c.type.name=='ParticleSystemRenderer':
            r=c.deref(); x=r.read()
            for m in x.m_Materials:
                if not m.path_id: continue
                mo=res(r,m.file_id,m.path_id)
                if mo is None: continue
                M=mo.read()
                for kk,v in M.m_SavedProperties.m_TexEnvs:
                    if v.m_Texture.path_id:
                        to=res(mo,v.m_Texture.file_id,v.m_Texture.path_id)
                        if to is not None: T=to.read(); T.image.save(f'{O}/{T.m_Name}.png'); out.append((M.m_Name,str(kk),T.m_Name,T.image.size))
        elif c.type.name=='ParticleSystem':
            try:
                p=c.read(); I=p.InitialModule; q=I.startColor; mc=q.maxColor; out.append(('col',q.minMaxState,round(mc.r,2),round(mc.g,2),round(mc.b,2),round(mc.a,2),'size',round(I.startSize.scalar,1),'life',round(I.startLifetime.scalar,2)))
            except Exception as e: out.append(repr(e)[:60])
        elif c.type.name not in('Transform','RectTransform','CanvasRenderer'): out.append(c.type.name)
    print('  '*dp+go.m_Name,('' if go.m_IsActive else '(off)'),out)
    for ch in tr.m_Children: dump(ch.read().m_GameObject.deref(),dp+1)
for q,t in seen:
    if t.type.name=='GameObject': print('---',q); dump(t)
