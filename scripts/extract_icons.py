r"""Export relic, companion (partner + pet) and equipment icons from the APK to data\icons for screenshot recognition.
Usage (from the project root): python scripts\extract_icons.py [apk] [manifest.bytes] [out_dir]
Writes <out>\relics, companions\{partners,pets,pet_heads}, equipment, index.csv and _samples\*.png. Read-only on game files.
Image used: the full-canvas Texture2D (untrimmed, as laid out in a UI slot), Sprite only if there is no texture.
  relic/equipment: TbItemInfo.RawIcon.  pet: TbPetEvolutionInfo.PetIcon (Childhood = type pet, Adulthood = pet_adult).
  pet_head: ItemIcon/GameHeadIcon/Pet/G_<adult FightEntityClassId> (round-ish head; adult stage only; link inferred from matching numbers).
  partner: TbNpcInfo.Icon (square list avatar), FigureImage (full-body) where Icon is empty. MapExploreBoss rows are skipped.
Bundles are found by the asset's directory name (the manifest's bundle_id does not index the bundle list reliably)."""
import sys, os, re, csv, json, zipfile, sqlite3, hashlib, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import yoo_manifest, UnityPy
from PIL import Image, ImageDraw

args = sys.argv[1:]
apk = args[0] if args else os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk')
man = args[1] if len(args) > 1 else os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes')
out = args[2] if len(args) > 2 else os.path.join(ROOT, 'data', 'icons')

db = sqlite3.connect(os.path.join(ROOT, 'data', 'sxs.db'))
q = lambda s: db.execute(s).fetchall()
keys = json.load(open(os.path.join(ROOT, 'data', 'text', 'resolved_keys.json'), encoding='utf-8'))['keys']
items = {r[0]: r[1:] for r in q('select ClassId,Name_en,Quality,ElementType,RawIcon from TbItemInfo')}

# (type, subfolder, file stem, id, name, quality, element, icon_path)
rows = []
def add(kind, folder, ident, name, quality, element, path, stem=None):
    rows.append((kind, folder, stem or str(ident), ident, name, quality, element, path))

for kind, folder, table in (('relic', 'relics', 'TbTreasureInfo'), ('equipment', 'equipment', 'TbEquipInfo')):
    for (i,) in q(f'select ClassId from {table} order by ClassId'):
        name, qual, elem, icon = items.get(i, ('', '', '', ''))
        add(kind, folder, i, name, qual, elem, icon)
for i, key, icon, figure in q("select Id,NameKey,Icon,FigureImage from TbNpcInfo where NpcType!='MapExploreBoss' order by Id"):
    add('partner', 'companions/partners', i, keys.get(key, {}).get('5eaa2fd3', key), '', '', icon or figure)
for i, phase, icon in q('select ClassId,EvolutionPhase,PetIcon from TbPetEvolutionInfo order by ClassId'):
    name, qual, elem, _ = items[i]
    adult = phase != 'Childhood'
    add('pet_adult' if adult else 'pet', 'companions/pets', i, name, qual, elem, icon, f'{i}_adult' if adult else None)
for i, fight in q("select ClassId,FightEntityClassId from TbPetEvolutionInfo where EvolutionPhase!='Childhood' order by ClassId"):
    name, qual, elem, _ = items[i]
    add('pet_head', 'companions/pet_heads', i, name, qual, elem, f'ItemIcon/GameHeadIcon/Pet/G_{fight}')

# resolve icon paths against the manifest
assets = collections.defaultdict(list)
for x in yoo_manifest.parse(man)[0]:
    if x['path'].lower().endswith('.png'):
        assets[os.path.basename(x['path'])[:-4].lower()].append(x['path'])
# own bundle-list regex: yoo_manifest's skips non-ASCII names
bundles = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(
    rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(man, 'rb').read())}

todo = collections.defaultdict(set)  # bundle hash -> asset paths
resolved, failed = {}, {}
for icon in {r[7] for r in rows}:
    cands = assets.get(os.path.basename(icon or '').lower(), [])
    cands = [p for p in cands if os.path.dirname(icon).split('/')[-1].lower() in p.lower()] or cands
    if not cands:
        failed[icon] = 'no png of that name in the manifest'
        continue
    p = sorted(cands)[0]
    bn = 'defaultpackage_' + os.path.dirname(p).lower().replace('/', '_') + '.bundle'
    if bn not in bundles:
        failed[icon] = 'bundle not found: ' + bn
        continue
    resolved[icon] = p
    todo[bundles[bn]].add(p)

images = {}  # asset path -> RGBA image
z = zipfile.ZipFile(apk)
for h, paths in todo.items():
    env = UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{h}.bundle'))
    want = {p.lower(): p for p in paths}
    found = collections.defaultdict(dict)
    for key, obj in env.container.items():
        if key.lower() in want:
            found[want[key.lower()]][obj.type.name] = obj
    for p, objs in found.items():
        obj = objs.get('Texture2D') or objs.get('Sprite')
        if obj:
            images[p] = obj.read().image.convert('RGBA')

def pixel_hash(im):
    clean = Image.new('RGBA', im.size)
    clean.paste(im, (0, 0), im.getchannel('A').point(lambda a: 255 if a else 0))  # ignore RGB under alpha 0
    return hashlib.sha1(repr(im.size).encode() + clean.tobytes()).hexdigest()

done, missing, hashes = [], [], {}
for r in rows:
    kind, folder, stem, ident, name, qual, elem, icon = r
    p = resolved.get(icon)
    if p not in images:
        missing.append((kind, ident, name, icon, failed.get(icon, 'no texture/sprite in bundle')))
        continue
    rel = f'{folder}/{stem}.png'
    os.makedirs(os.path.join(out, folder), exist_ok=True)
    images[p].save(os.path.join(out, rel))
    if p not in hashes:
        hashes[p] = pixel_hash(images[p])
    done.append(dict(type=kind, id=ident, name=name, quality=qual, element=elem, icon_path=icon, file=rel, _h=hashes[p], _p=p))

# dup_group: same pixels under different ids
by_hash = collections.defaultdict(list)
for d in done:
    by_hash[d['_h']].append(d)
group = {}
for d in done:
    h = d['_h']
    if len({x['id'] for x in by_hash[h]}) > 1:
        d['dup_group'] = group.setdefault(h, f'dup{len(group) + 1:04d}')

with open(os.path.join(out, 'index.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, ['type', 'id', 'name', 'quality', 'element', 'icon_path', 'file', 'dup_group'], extrasaction='ignore')
    w.writeheader()
    w.writerows(done)

def sheet(name, sample, cols=6, cell=190):
    im = Image.new('RGB', (cols * cell, (len(sample) + cols - 1) // cols * (cell + 28)), (110, 110, 110))
    draw = ImageDraw.Draw(im)
    for n, d in enumerate(sample):
        x, y = n % cols * cell, n // cols * (cell + 28)
        t = images[d['_p']].copy()
        t.thumbnail((cell - 10, cell - 10))
        im.paste(t, (x + (cell - t.width) // 2, y + 28 + (cell - t.height) // 2), t)
        draw.text((x + 4, y + 2), f"{d['type']} {d['id']}", fill='white')
        draw.text((x + 4, y + 14), str(d['name'])[:30], fill='white')
    os.makedirs(os.path.join(out, '_samples'), exist_ok=True)
    im.save(os.path.join(out, '_samples', name + '.png'))

spread = lambda l, n: l[::max(1, len(l) // n)][:n]
of = lambda k: [d for d in done if d['type'] == k]
sheet('relics', spread(of('relic'), 30))
sheet('equipment', spread(of('equipment'), 30))
heads = of('pet_head')[:6]
pick = {d['id'] for d in heads}
sheet('companions', spread(of('partner'), 18) + [d for k in ('pet', 'pet_adult') for d in of(k) if d['id'] in pick] + heads)

for k in ('relic', 'equipment', 'partner', 'pet', 'pet_adult', 'pet_head'):
    exp = [r for r in rows if r[0] == k]
    got = of(k)
    print(f"{k}: expected {len(exp)}, extracted {len(got)}, distinct images {len({d['_h'] for d in got})}, "
          f"dup groups {len({d['dup_group'] for d in got if d.get('dup_group')})}, ids in dup groups {sum(bool(d.get('dup_group')) for d in got)}, "
          f"sizes {collections.Counter(images[d['_p']].size for d in got).most_common(4)}")
print('dup groups total', len(group), '| across types', sum(len({x['type'] for x in by_hash[h]}) > 1 for h in group))
print('missing', len(missing))
for m in missing:
    print('  ', m)
size = sum(os.path.getsize(os.path.join(p, f)) for p, _, fs in os.walk(out) for f in fs)
print(f'total size {size / 1e6:.1f} MB')
