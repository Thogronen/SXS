from sc import *
lb(B['defaultpackage_assets_prefabs_ui_pet.bundle'])
con={p.split('/')[-1]:o for p,o in env.container.items()}
os.makedirs('raw/sc',exist_ok=True)
seen=set()
def clip(c):
    if c.m_Name in seen: return
    seen.add(c.m_Name); print('\n## CLIP',c.m_Name,'legacy',c.m_Legacy,'rate',c.m_SampleRate)
    for nm in('m_PositionCurves','m_ScaleCurves','m_EulerCurves','m_FloatCurves','m_RotationCurves'):
        for q in getattr(c,nm,[]) or []:
            print(nm,q.path,getattr(q,'attribute',''),[(round(k.time,3),(round(k.value.x,3),round(k.value.y,3),round(k.value.z,3)) if hasattr(k.value,'x') else round(k.value,3)) for k in q.curve.m_Curve])
    for e in c.m_Events: print('ev',round(e.time,3),e.functionName,e.data)
    if not c.m_Legacy:
        try:
            m=c.m_MuscleClip; print('stop',m.m_StopTime)
            b=c.m_ClipBindingConstant.genericBindings; print([(x.path,x.attribute,x.typeID) for x in b])
            d=m.m_Clip.data; print('stream',list(d.m_StreamedClip.data),'dense',d.m_DenseClip.m_FrameCount,d.m_DenseClip.m_CurveCount,d.m_DenseClip.m_SampleRate,list(d.m_DenseClip.m_SampleArray)[:400],'const',list(d.m_ConstantClip.data) if getattr(d,'m_ConstantClip',None) else '')
        except Exception as e: print(repr(e))
    sys.stdout.flush()
def walk(go):
    cs=comps(go)
    for c in cs:
        r=c.deref(); t=c.type.name
        if t in('MonoBehaviour','Animation'):
            if t=='Animation':
                for x in c.read().m_Animations:
                    q=res(r,x.m_FileID,x.m_PathID)
                    if q: clip(q.read())
            for i,x in refs(r,('Sprite','AnimationClip')):
                y=x.read()
                if x.type.name=='AnimationClip': clip(y)
                elif y.m_Name in('ImgBg_PetsDrawCards','ImgTopBg','shadow') and y.m_Name not in seen:
                    seen.add(y.m_Name); y.image.save(f'raw/sc/{y.m_Name}.png'); print('IMG',y.m_Name,y.image.size)
    for ch in cs[0].read().m_Children: walk(ch.read().m_GameObject.read())
walk(con['PetGachaPanel.prefab'].read())
