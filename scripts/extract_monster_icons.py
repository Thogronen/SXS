r"""Export monster head icons (ItemIcon/GameHeadIcon/Monster/*/G_<id>.png) from the APK to data\icons\monsters.
Usage (project root): python scripts\extract_monster_icons.py
Read-only on game files. Writes <out>\<IconId>.png and <out>\index.csv (icon_id, monster_ids, names_en, asset path).
Same bundle-resolution method as extract_icons.py."""
import sys, os, re, csv, zipfile, sqlite3, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import yoo_manifest, UnityPy

apk = os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk')
man = os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes')
out = os.path.join(ROOT, 'data', 'icons', 'monsters')
os.makedirs(out, exist_ok=True)

db = sqlite3.connect(os.path.join(ROOT, 'data', 'sxs.db'))
by_icon = collections.defaultdict(list)
for i, icon, name in db.execute('select Id, IconId, Memo_en from TbMonsterInfo'):
    by_icon[icon].append((i, name))

paths = {}  # icon id -> asset path
for x in yoo_manifest.parse(man)[0]:
    m = re.search(r'ItemIcon/GameHeadIcon/Monster/[^/]+/G_(\d+)\.png$', x['path'])
    if m:
        paths.setdefault(int(m.group(1)), x['path'])
bundles = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(
    rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(man, 'rb').read())}

todo = collections.defaultdict(dict)  # bundle hash -> {lower path: icon id}
for icon, p in paths.items():
    bn = 'defaultpackage_' + os.path.dirname(p).lower().replace('/', '_') + '.bundle'
    if bn in bundles:
        todo[bundles[bn]][p.lower()] = icon

saved = {}
z = zipfile.ZipFile(apk)
for h, want in todo.items():
    env = UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{h}.bundle'))
    got = {}
    for key, obj in env.container.items():
        icon = want.get(key.lower())
        if icon is not None and (obj.type.name == 'Texture2D' or icon not in got):
            if obj.type.name in ('Texture2D', 'Sprite'):
                got[icon] = obj
    for icon, obj in got.items():
        obj.read().image.convert('RGBA').save(os.path.join(out, f'{icon}.png'))
        saved[icon] = paths[icon]

with open(os.path.join(out, 'index.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['icon_id', 'monster_ids', 'names_en', 'asset_path'])
    for icon in sorted(saved):
        ms = by_icon.get(icon, [])
        w.writerow([icon, ' '.join(str(i) for i, _ in ms), ' | '.join(n or '' for _, n in ms), saved[icon]])

need = set(by_icon)
print(f'icons exported {len(saved)}; monster table icon ids {len(need)}; with icon {len(need & set(saved))}; '
      f'missing {len(need - set(saved))}: {sorted(need - set(saved))[:20]}')
