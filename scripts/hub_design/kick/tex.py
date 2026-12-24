"""starter textures (atlas + colour maps) of the male and female character -> raw/tex, raw/cm"""
import re,zipfile,os,json,UnityPy
H=os.path.dirname(os.path.abspath(__file__)); S='C:/Github/SXS'
raw=open(S+'/data/manifests/PackageManifest_DefaultPackage_160_157112.v3.bytes','rb').read()
B={m.group(1).decode('utf8','ignore'):m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})',raw)}
z=zipfile.ZipFile(S+'/apk_pull/split_UnityDataAssetPack.apk'); want=set(json.load(open(H+'/pages.json')))
for d in('tex','cm'): os.makedirs(H+'/raw/'+d,exist_ok=True)
got=set()
for who in ('male_1','common'):
    for kind,d in (('atlas','tex'),('colormap','cm')):
        for g in ('default','profession'):
            n=f'defaultpackage_assets_appearanceassets_character_model_{who}_{kind}_{g}.bundle'
            if n not in B: print('no',n[50:]); continue
            c=UnityPy.load(z.read('assets/yoo/DefaultPackage/'+B[n]+'.bundle')).container.items(); hit=0
            for k,o in c:
                b=k.split('/')[-1]
                if '/Low/' in k or b not in want: continue
                o.read().image.save(f'{H}/raw/{d}/{b}'); hit+=1; got.add((d,b))
            print(n[56:],len(list(c)),hit)
print('missing',[w for w in want if ('tex',w) not in got])
