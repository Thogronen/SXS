"""Pet panel art (aptitude nodes, stat icons, main/support badges) from the APK into data\\icons\\petui. Read-only on game files."""
import os, re, sys, zipfile, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import yoo_manifest, UnityPy
man = os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes')
out = os.path.join(ROOT, 'data', 'icons', 'petui'); os.makedirs(out, exist_ok=True)
paths = [x['path'] for x in yoo_manifest.parse(man)[0] if x['path'].lower().endswith('.png')]
want = [p for p in paths if re.search(r'UI/Pet/(ImgAbilityUpgrade|Pet_Atlas/(ImgActive|ImgUnActive|ImgAbility|ImgUnAbility|ImgPetAbility|ImgSign|ImgType|ImgEngage|ImgSupport|ImgAdd|ImgSel|ImgPet_Sel|ImgListItem_Bg|ImgBg_Engage|ImgBg_Combat|ImgLock))', p)
        or re.search(r'(Bag|Backpack|BeiBao)[^/]*\.png$', p, re.I)]
bundles = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(man, 'rb').read())}
z = zipfile.ZipFile(os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk'))
by = collections.defaultdict(list)
for p in want:
    bn = 'defaultpackage_' + os.path.dirname(p).lower().replace('/', '_') + '.bundle'
    if bn not in bundles: bn = bn[:-7].rsplit('_', 1)[0] + '.bundle'
    if bn not in bundles: bn = 'defaultpackage_' + os.path.dirname(os.path.dirname(p)).lower().replace('/', '_') + '.bundle'
    by[bn].append(p)
for bn, ps in by.items():
    if bn not in bundles: print('no bundle', ps[:3]); continue
    try: env = UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{bundles[bn]}.bundle'))
    except KeyError: print('not in apk', bn, len(ps)); continue
    cont = collections.defaultdict(dict)
    for k, o in env.container.items(): cont[k.lower()][o.type.name] = o
    for p in ps:
        o = cont.get(p.lower(), {}); o = o.get('Sprite') or o.get('Texture2D')
        if not o: print('missing', p); continue
        im = o.read().image.convert('RGBA'); im.save(os.path.join(out, os.path.basename(p))); print(os.path.basename(p), im.size)
