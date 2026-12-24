"""Skill icons and rank emblems for the profile card, from the APK into data\\icons\\skills. Read-only on game files."""
import os, re, sys, zipfile, sqlite3, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import yoo_manifest, UnityPy

SKILLS = [10006, 10035, 10028, 10005, 10512, 10555, 10583, 10550]     # the game's recommended Mage set (TbSkillRecommendInfo 5)
EXTRA = sys.argv[1:]                                                  # more asset paths, e.g. a rank emblem
man = os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes')
out = os.path.join(ROOT, 'data', 'icons', 'skills')
db = sqlite3.connect('file:' + os.path.join(ROOT, 'data', 'sxs.db') + '?mode=ro', uri=True)
want = {i: db.execute('select RawIcon from TbItemInfo where ClassId=?', (i,)).fetchone()[0] for i in SKILLS}
want.update({os.path.basename(p): p for p in EXTRA})

assets = collections.defaultdict(list)
for x in yoo_manifest.parse(man)[0]:
    if x['path'].lower().endswith('.png'):
        assets[os.path.basename(x['path'])[:-4].lower()].append(x['path'])
bundles = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(
    rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(man, 'rb').read())}
z = zipfile.ZipFile(os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk'))
os.makedirs(out, exist_ok=True)
for name, icon in want.items():
    cands = assets.get(os.path.basename(icon).lower(), [])
    cands = [p for p in cands if os.path.dirname(icon).split('/')[-1].lower() in p.lower()] or cands
    if not cands:
        print('missing', name, icon); continue
    p = sorted(cands)[0]
    bn = 'defaultpackage_' + os.path.dirname(p).lower().replace('/', '_') + '.bundle'
    if bn not in bundles:                       # subfolder packed with its parent
        bn = next((b for b in (bn.rsplit('_', 1)[0] + '.bundle',) if b in bundles), None)
        if bn is None: print('no bundle for', p); continue
    env = UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{bundles[bn]}.bundle'))
    objs = {o.type.name: o for k, o in env.container.items() if k.lower() == p.lower()}
    obj = objs.get('Texture2D') or objs.get('Sprite')
    obj.read().image.convert('RGBA').save(os.path.join(out, f'{name}.png'))
    print('ok', name, p)
