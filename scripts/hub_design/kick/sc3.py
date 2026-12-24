from sc import *
f=lambda u:round(struct.unpack('<f',struct.pack('<I',u))[0],3)
one=[4286578687, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1023969417, 1, 0, 3365683200, 1186693120, 0, 0, 1034594987, 1, 0, 1218199550, 3334176766, 0, 1101004800, 1040746633, 1, 0, 0, 0, 0, 0, 2139095040, 0]
ten=[4286578687, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1047457519, 1, 0, 3362414597, 1183621122, 0, 0, 1049694481, 1, 0, 1214930935, 3331104764, 0, 1097859072, 1051372203, 1, 0, 0, 0, 0, 0, 1058362709, 1, 0, 3362414583, 1183621116, 0, 0, 1059201570, 1, 0, 1214930935, 3331104764, 0, 1097859072, 1060040431, 1, 0, 0, 0, 0, 0, 1063955115, 1, 0, 3370803243, 1192009746, 0, 0, 1064793975, 1, 0, 1223319543, 3339493372, 0, 1106247680, 1065493026, 1, 0, 0, 0, 0, 0, 2139095040, 0]
import zlib
print([ (n,zlib.crc32(n.encode())) for n in('m_AnchoredPosition.x','m_AnchoredPosition.y') ], zlib.crc32(b'BG'))
for s in(one,ten):
    i=0
    while i<len(s)-1:
        t,n=f(s[i]),s[i+1]; i+=2; print(t,[(s[i+5*k],[f(x) for x in s[i+5*k+1:i+5*k+5]]) for k in range(n)]); i+=5*n
lb(B['defaultpackage_assets_prefabs_ui_pet.bundle']); con={p.split('/')[-1]:o for p,o in env.container.items()}
def find(go,n):
    if go.m_Name==n: return go
    for ch in comps(go)[0].read().m_Children:
        r=find(ch.read().m_GameObject.read(),n)
        if r: return r
for n in('PetGachaResultPerformer','PetGachaRewardItemPerformer','PlayerModel_UI'):
    g=find(con['PetGachaPanel.prefab'].read(),n); print('==',n)
    for c in comps(g):
        r=c.deref()
        if r.type.name!='MonoBehaviour': continue
        d=r.get_raw_data(); out=[]
        for i in range(28,len(d)-3,4):
            v=struct.unpack_from('<f',d,i)[0]
            if .01<=abs(v)<3000 and abs(v*1000-round(v*1000))<2e-2: out.append((i,round(v,3)))
        print(len(d),out[:90])
g=find(con['PetGachaPanel.prefab'].read(),'DropRange')
