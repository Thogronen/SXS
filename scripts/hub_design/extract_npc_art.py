"""Companion pictures from the APK into scripts\\hub_design\\sprites\\npc. Read-only on game files. Args: asset paths or ids; 'list TEXT' lists matching assets."""
import os, re, sys, zipfile, sqlite3
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..')); sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import yoo_manifest, UnityPy
MAN = os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes'); OUT = os.path.join(HERE, 'sprites', 'npc')
paths = [x['path'] for x in yoo_manifest.parse(MAN)[0]]
if sys.argv[1] == 'list':
    for p in paths:
        if re.search(sys.argv[2], p, re.I): print(p)
    sys.exit()
bundles = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(MAN, 'rb').read())}
z = zipfile.ZipFile(os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk')); names = set(z.namelist()); os.makedirs(OUT, exist_ok=True); envs = {}
for want in sys.argv[1:]:
    for p in [p for p in paths if p.lower().endswith('.png') and re.search(want, p, re.I)]:
        d = 'defaultpackage_' + os.path.dirname(p).lower().replace('/', '_'); bn = next((b for b in (d + '.bundle', d.rsplit('_', 1)[0] + '.bundle') if b in bundles), None)
        f = bn and f'assets/yoo/DefaultPackage/{bundles[bn]}.bundle'
        if not f or f not in names: print('not in apk', p, bn); continue
        if bn not in envs: envs[bn] = {k.lower(): o for k, o in UnityPy.load(z.read(f)).container.items() if o.type.name in ('Texture2D', 'Sprite')}
        o = envs[bn].get(p.lower())
        if o is None: print('no object', p); continue
        im = o.read().image.convert('RGBA'); im.save(os.path.join(OUT, os.path.basename(p))); print('ok', p, im.size)
