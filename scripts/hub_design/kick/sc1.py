from sc import *
lb(B['defaultpackage_assets_prefabs_ui_pet.bundle'])
con=[(p,o) for p,o in env.container.items()]
print([p.split('/')[-1] for p,o in con if 'acha' in p])
strs=re.compile(rb'[\x20-\x7e]{4,}')
def walk(go,d,mx):
    ty=[]; cs=comps(go)
    for c in cs:
        t=c.type.name
        if t=='MonoBehaviour':
            r=c.deref(); im=[x.read().m_Name for i,x in refs(r,('Sprite','Texture2D','AnimationClip'))]; s=[x.decode() for x in strs.findall(r.get_raw_data())][:8]
            if im or s: ty.append(('MB',im[:8],s))
        elif t in('Animation','Animator'):
            a=c.read(); ty.append((t,[(res(c.deref(),x.m_FileID,x.m_PathID) or type('q',(),{'read':lambda s:type('n',(),{'m_Name':'?'})})()).read().m_Name for x in getattr(a,'m_Animations',[])]))
        elif t not in('CanvasRenderer','RectTransform'): ty.append(t)
    tr=cs[0].read(); q=lambda v:(round(v.x,2),round(v.y,2))
    sz=(q(tr.m_SizeDelta),'ap',q(tr.m_AnchoredPosition),'a',q(tr.m_AnchorMin),q(tr.m_AnchorMax),'pv',q(tr.m_Pivot)) if hasattr(tr,'m_SizeDelta') else ()
    print(' '*d+go.m_Name,'' if go.m_IsActive else '(off)','p',q(tr.m_LocalPosition),'s',q(tr.m_LocalScale),sz,str(ty)[:330])
    if d<mx:
        for ch in tr.m_Children: walk(ch.read().m_GameObject.read(),d+1,mx)
for p,o in con:
    if p.split('/')[-1] in ('PetGachaPanel.prefab','PetGachaSubPanel.prefab'):
        print('=====',p); walk(o.read(),0,14)
print(miss)
