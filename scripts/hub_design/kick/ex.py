import sys,re,zipfile,os,json
import UnityPy
SXS='C:/Github/SXS'; O=os.path.dirname(os.path.abspath(__file__))+'/raw'; os.makedirs(O,exist_ok=True)
raw=open(SXS+'/data/manifests/PackageManifest_DefaultPackage_160_157112.v3.bytes','rb').read()
B={m.group(1).decode('utf8','ignore'):m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})',raw)}
z=zipfile.ZipFile(SXS+'/apk_pull/split_UnityDataAssetPack.apk'); N=set(z.namelist())
def L(n):
    f='assets/yoo/DefaultPackage/%s.bundle'%B['defaultpackage_assets_'+n+'.bundle']; print(n,f in N); return UnityPy.load(z.read(f)) if f in N else None
C='appearanceassets_character_model_male_1'
e=L(C)
for k,o in e.container.items():
    print(k.split("/")[-1],o.type.name)
    if o.type.name=='TextAsset':
        d=o.read(); b=d.m_Script; b=b.encode('utf-8','surrogateescape') if isinstance(b,str) else b; open(O+'/'+k.split('/')[-1],'wb').write(b)
        print('   ',b[:60])
    elif o.type.name=='MonoBehaviour' and 'Split' in k:
        open(O+'/split_so.bin','wb').write(o.deref().get_raw_data())
e=L(C+'_splitanimations'); n=0
for k,o in e.container.items():
    if re.search('home-kick|home-idle|map-idle_01|map-run_01|home-',k):
        d=o.read(); b=d.m_Script; b=b.encode('utf-8','surrogateescape') if isinstance(b,str) else b; open(O+'/'+k.split('/')[-1],'wb').write(b); n+=1
        if 'kick' in k: print(k,len(b),b[:80])
print(n)
for n in ['animation_home_fruittree','prefabs_home_dynamic_furniture_fruittree','prefabs_ui_pet','scriptableconfig_story_fruittreeguide']:
    e=L(n)
    if e:
        ks=list(e.container.items()); print(len(ks)); print([ (k.split('/')[-1],o.type.name) for k,o in ks if re.search('(?i)gacha|animation_home|/fruit|anim',k)][:45])
