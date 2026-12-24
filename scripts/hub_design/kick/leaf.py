from sc import *
lb(B['defaultpackage_assets_prefabs_ui_pet.bundle']); con={p.split('/')[-1]:o for p,o in env.container.items()}
os.makedirs('raw/leaf',exist_ok=True)
def go(g,dp,on):
    cs=comps(g); on=on or g.m_Name.startswith(('Eff_Ui_PhantomBeast_Leaf','OneHit','Eff_Ui_PhantomBeast_Boxing'))
    if on:
        out=[]
        for c in cs:
            r=c.deref()
            if r.type.name=='ParticleSystemRenderer':
                x=r.read()
                for m in x.m_Materials:
                    if not m.path_id: continue
                    mo=res(r,m.file_id,m.path_id)
                    if mo is None: continue
                    for kk,v in mo.read().m_SavedProperties.m_TexEnvs:
                        if v.m_Texture.path_id:
                            to=res(mo,v.m_Texture.file_id,v.m_Texture.path_id)
                            if to is not None: T=to.read(); T.image.save(f'raw/leaf/{T.m_Name}.png'); out.append((T.m_Name,T.image.size))
            elif r.type.name=='ParticleSystem':
                p=r.read(); I=p.InitialModule; q=I.startColor.maxColor; out.append(('delay',round(p.startDelay.scalar,2) if hasattr(p,'startDelay') else '','col',round(q.r,2),round(q.g,2),round(q.b,2),'size',round(I.startSize.scalar,1),'life',round(I.startLifetime.scalar,2)))
        print(' '*dp,g.m_Name,out)
    for ch in cs[0].read().m_Children: go(ch.read().m_GameObject.read(),dp+1,on)
go(con['PetGachaPanel.prefab'].read(),0,False)
