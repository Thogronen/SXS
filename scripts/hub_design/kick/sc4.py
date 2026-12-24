from sc import *
from sc3 import find,con
g=find(con['PetGachaPanel.prefab'].read(),'SlotContent')
for ch in comps(g)[0].read().m_Children:
    h=ch.read().m_GameObject.read()
    for c in comps(h):
        r=c.deref()
        if r.type.name=='MonoBehaviour':
            d=r.get_raw_data()
            if len(d)>300: print(h.m_Name,[round(struct.unpack_from('<f',d,i)[0],3) for i in(104,108,112,116)],[(i,round(struct.unpack_from('<f',d,i)[0],3)) for i in range(180,204,4)])
n=[k for k in B if 'scriptableconfig_modules_pet' in k]; lb(B[n[0]])
st=[o for p,o in env.container.items() if p.endswith('PetGachaSettings.asset')][0].deref(); d=st.get_raw_data()
print('scales',[round(x,3) for x in struct.unpack_from('<6f',d,len(d)-24)])
for i,t in refs(st,('GameObject',))[:2]:
    print('PLAYABLE',t.read().m_Name)
    def w(go,dp):
        print(' '*dp,go.m_Name)
        for c in comps(go):
            r=c.deref(); 
            if r.type.name=='MonoBehaviour':
                q=r.get_raw_data(); print(' '*dp,'  MB',len(q)); 
                try:
                    s=r.read(check_read=False).m_Script; sc=res(r,s.m_FileID,s.m_PathID); print('    script',sc.read().m_Name if sc else s.m_PathID)
                except Exception as e: print(repr(e)[:80])
                fl=[]
                for k in range(28,len(q)-3,4):
                    v=struct.unpack_from('<f',q,k)[0]; iv=struct.unpack_from('<i',q,k)[0]
                    fl.append(round(v,3) if 1e-3<abs(v)<1e4 else iv)
                print('    ',fl[:140])
            else: print(' '*dp,'  ',r.type.name)
        for ch in comps(go)[0].read().m_Children: w(ch.read().m_GameObject.read(),dp+1)
    w(t.read(),0)
