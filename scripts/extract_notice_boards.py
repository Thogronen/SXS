import sys,re,json,zipfile;sys.path.insert(0,'scripts')
import yoo_manifest as y, UnityPy
out=sys.argv[1]; a,bu=y.parse('data/manifests/PackageManifest_DefaultPackage_160_157112.v3.bytes');cab=json.load(open('work/cab_index.json'))
z=zipfile.ZipFile('apk_pull/split_UnityDataAssetPack.apk'); B=lambda h:z.read(f'assets/yoo/DefaultPackage/{h}.bundle')
for m in (11,12,13,14,17):
    h=dict(bu)[f'defaultpackage_assets_prefabs_map_map_{m}_entitydisplays_worldbuilding.bundle']; env=UnityPy.load(B(h)); need=set()
    for f in env.files.values():
        for g in getattr(f,'files',{}).values():
            for e in getattr(g,'externals',[]):
                k=re.search(r'cab-([0-9a-f]{32})',e.path,re.I)
                if k and 'CAB-'+k[1].lower() in cab: need.add(cab['CAB-'+k[1].lower()])
    for d in need:
        try: env.load_file(B(d))
        except Exception as x: print('dep',x)
    for o in env.objects:
        if o.type.name!='GameObject': continue
        g=o.read()
        if g.m_Name!=f'6015_{m}_view': continue
        todo=[g]
        while todo:
            c0=todo.pop(0)
            for c in c0.m_Components:
                try: co=c.read()
                except Exception: continue
                if c.type.name=='SpriteRenderer' and co.m_Sprite:
                    try: s=co.m_Sprite.read(); im=s.image; print(m,c0.m_Name,s.m_Name,im.size); im.save(f'{out}/{m}_{s.m_Name}.png')
                    except Exception as x: print('sprite',x)
                elif 'Transform' in c.type.name:
                    todo+= [t.read().m_GameObject.read() for t in co.m_Children]
