r"""Export inventory item icons (every TbItemInfo row with a RawIcon) to data\icons\items\<id>.png and data\icons\items\index.csv.
Usage (from the project root): python scripts\extract_item_icons.py
Icon path: TbItemInfo.RawIcon (e.g. ItemIcon/Money/Money_57_Tili) -> asset Assets/Image/<RawIcon>.png in the YooAsset manifest; bundle name is
derived from the asset folder (defaultpackage_assets_image_itemicon_<folder>.bundle), as in extract_icons.py. Image: the standalone
Texture2D when the bundle has one (full canvas), else the Sprite (cut from its SpriteAtlas, e.g. ItemIcon/Money). Read-only.
Images are game art: keep them local, do not publish."""
import os, re, csv, zipfile, sqlite3, collections, hashlib, UnityPy
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys; sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import yoo_manifest
MAN = os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes')
OUT = os.path.join(ROOT, 'data', 'icons', 'items')
zips = [zipfile.ZipFile(os.path.join(ROOT, 'apk_pull', n)) for n in ('split_UnityDataAssetPack.apk', 'base.apk')]
znames = [set(z.namelist()) for z in zips]
def load_hash(h):
    p = f'assets/yoo/DefaultPackage/{h}.bundle'
    for z, n in zip(zips, znames):
        if p in n: return UnityPy.load(z.read(p))
    return None

db = sqlite3.connect(os.path.join(ROOT, 'data', 'sxs.db'))
items = db.execute("select ClassId, Name_en, Quality, RawIcon from TbItemInfo where RawIcon is not null and RawIcon != '' order by ClassId").fetchall()
assets = collections.defaultdict(list)
for x in yoo_manifest.parse(MAN)[0]:
    if x['path'].lower().endswith('.png') and '/image/' in x['path'].lower():
        assets[os.path.basename(x['path'])[:-4].lower()].append(x['path'])
bundles = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(
    rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(MAN, 'rb').read())}

resolved, status = {}, {}
todo = collections.defaultdict(set)
for icon in {r[3] for r in items}:
    want = ('Assets/Image/' + icon + '.png').lower()
    cands = assets.get(os.path.basename(icon).lower(), [])
    exact = [p for p in cands if p.lower() == want]
    cands = exact or [p for p in cands if os.path.dirname(icon).split('/')[-1].lower() in p.lower()] or cands
    if not cands: status[icon] = 'no png of that name in the manifest'; continue
    p = sorted(cands)[0]
    bn = 'defaultpackage_' + os.path.dirname(p).lower().replace('/', '_') + '.bundle'
    if bn not in bundles: status[icon] = 'bundle not found: ' + bn; continue
    resolved[icon] = p; todo[bundles[bn]].add(p)

images = {}
for n, (h, paths) in enumerate(todo.items()):
    env = load_hash(h)
    if env is None:
        for p in paths: status[p] = 'bundle file not in APK'
        continue
    want = {p.lower(): p for p in paths}
    found = collections.defaultdict(dict)
    for key, obj in env.container.items():
        if key.lower() in want: found[want[key.lower()]][obj.type.name] = obj
    for p, objs in found.items():
        obj = objs.get('Texture2D') or objs.get('Sprite')
        try: images[p] = (obj.read().image.convert('RGBA'), 'Texture2D' if 'Texture2D' in objs else 'Sprite')
        except Exception as e: status[p] = f'decode failed: {e}'
    if n % 20 == 0: print(f'bundle {n}/{len(todo)}, images {len(images)}', flush=True)

os.makedirs(OUT, exist_ok=True)
rows, missing, written = [], 0, {}
for i, name, qual, icon in items:
    p = resolved.get(icon)
    if p in images:
        im, kind = images[p]
        f = f'{i}.png'; im.save(os.path.join(OUT, f))
        rows.append(dict(id=i, name=name, quality=qual, icon_path=icon, asset=p, image=kind, width=im.width, height=im.height, file=f'items/{f}', status='ok'))
    else:
        missing += 1
        rows.append(dict(id=i, name=name, quality=qual, icon_path=icon, asset=p or '', image='', width='', height='', file='', status=status.get(icon) or status.get(p) or 'no texture/sprite in bundle'))
with open(os.path.join(OUT, 'index.csv'), 'w', newline='', encoding='utf-8') as fo:
    w = csv.DictWriter(fo, list(rows[0])); w.writeheader(); w.writerows(rows)
print(f'items with RawIcon {len(items)}, written {len(items) - missing}, missing {missing}, distinct icons {len(images)}')
print('missing reasons', collections.Counter(r['status'] for r in rows if r['status'] != 'ok').most_common(8))
for i in (1, 2, 15, 57, 100, 101, 102, 103, 110, 120, 40501, 41300, 41400, 41401, 42200, 43027):
    r = next((r for r in rows if r['id'] == i), None)
    print(i, r and (r['status'], r['image'], r['width'], r['height']))
