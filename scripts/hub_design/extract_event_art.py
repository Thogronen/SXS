"""Starfrost Fete art from the APK into data\\icons\\events\\209 (read-only on game files)."""
import os, sys; sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import game_files
import os,re,sys,zipfile,collections
ROOT=r'C:\Github\SXS'; sys.path.insert(0,ROOT+r'\scripts'); import yoo_manifest,UnityPy
man=game_files.MAN; out=ROOT+r'\data\icons\events\209'; os.makedirs(out,exist_ok=True)
P=[x['path'] for x in yoo_manifest.parse(man)[0]]
want=[p for p in P if re.search(r'UI/Christams/(Main|Shop|Sign|Task|Turntable|BlindBox|GiftBox)/',p) and p.lower().endswith(('.png','.jpg'))]
want+=[p for p in P if re.search(r'ItemIcon/ActivityIcon/.*(christ|chirs|serverpreview)',p,re.I) or re.search(r'ChristmasMinigame/[A-Za-z]+/Img[^/]*(Bg|bg)[^/]*\.jpg$',p)]
B={m.group(1).decode():m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})',open(man,'rb').read())}
z=game_files.Pack(); by=collections.defaultdict(list)
for p in want:
    bn='defaultpackage_'+os.path.dirname(p).lower().replace('/','_')+'.bundle'
    if bn not in B: bn=bn[:-7].rsplit('_',1)[0]+'.bundle'
    if bn not in B: bn='defaultpackage_'+os.path.dirname(os.path.dirname(p)).lower().replace('/','_')+'.bundle'
    if bn not in B:
        s=p.lower().replace('/','_').replace('.png','').replace('.jpg',''); bn=next((k for k in B if s in k),bn)
    by[bn].append(p)
for bn,ps in by.items():
    if bn not in B: print('no bundle',bn,len(ps),[k for k in B if 'christams' in k][:3]); continue
    try: env=UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{B[bn]}.bundle'))
    except KeyError: print('not in apk',bn,len(ps)); continue
    co=collections.defaultdict(dict)
    for k,o in env.container.items(): co[k.lower()][o.type.name]=o
    for p in ps:
        o=co.get(p.lower(),{}); o=o.get('Sprite') or o.get('Texture2D')
        if not o: print('missing',p); continue
        im=o.read().image.convert('RGBA'); im.save(os.path.join(out,os.path.splitext(os.path.basename(p))[0]+'.png')); print(os.path.basename(p),im.size)
