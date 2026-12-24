r"""Export the game's 2D home art (furniture sprites, posters, sky art, home icons, furniture/home UI) to data\icons\home.
Usage (from the project root): python scripts\extract_home_art.py [apk] [manifest.bytes]
Read-only on game files. Writes data\icons\home\<folder>\<name>.png (folder = the asset's directory with Assets/ and
the common prefixes removed, / -> _) plus data\icons\home\index.csv (file, asset path, width, height) and a contact sheet
data\icons\home\_sheet_<n>.png for a quick look."""
import sys, os, re, csv, zipfile, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import yoo_manifest, UnityPy, json
CAB = json.load(open(os.path.join(ROOT, 'work', 'cab_index.json')))  # CAB name -> bundle hash (scripts\yoo_cab_index.py)
from PIL import Image, ImageDraw

args = sys.argv[1:]
apk = args[0] if args else os.path.join(ROOT, 'apk_pull', 'split_UnityDataAssetPack.apk')
man = args[1] if len(args) > 1 else os.path.join(ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes')
out = os.path.join(ROOT, 'data', 'icons', 'home')

PAT = re.compile(r'/home|furniture', re.I)
paths = [x['path'] for x in yoo_manifest.parse(man)[0]
         if x['path'].lower().endswith(('.png', '.jpg', '.tga')) and PAT.search(x['path'])]
bundles = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(
    rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(man, 'rb').read())}

todo, nobundle = collections.defaultdict(set), []
for p in paths:
    d = os.path.dirname(p)
    cands = ['defaultpackage_' + d.lower().replace('/', '_') + '.bundle',
             'defaultpackage_' + os.path.dirname(d).lower().replace('/', '_') + '.bundle']
    b = next((bundles[c] for c in cands if c in bundles), None)
    if b: todo[b].add(p)
    else: nobundle.append(p)

def folder(p):
    d = os.path.dirname(p)
    for pre in ('Assets/OptionalRes/', 'Assets/Image/', 'Assets/AppearanceAssets/', 'Assets/'):
        if d.startswith(pre): d = d[len(pre):]; break
    return d.replace('/', '_')

z = zipfile.ZipFile(apk)
names = set(z.namelist())
rows, missing = [], []
for h, want in todo.items():
    key = f'assets/yoo/DefaultPackage/{h}.bundle'
    if key not in names:
        missing += list(want); continue
    env = UnityPy.load(z.read(key))
    wl = {p.lower(): p for p in want}
    got = collections.defaultdict(dict)
    for k, obj in env.container.items():
        if k.lower() in wl: got[wl[k.lower()]][obj.type.name] = obj
    # atlas-packed sprites are addressed by sprite name rather than container path
    by_name = collections.defaultdict(dict)
    for obj in env.objects:
        if obj.type.name in ('Sprite', 'Texture2D'):
            try: by_name[obj.read().m_Name.lower()][obj.type.name] = obj
            except Exception: pass
    for lp, p in wl.items():
        objs = got.get(p) or by_name.get(os.path.splitext(os.path.basename(p))[0].lower())
        obj = objs and (objs.get('Sprite') or objs.get('Texture2D'))
        if not obj: missing.append(p); continue
        im = None
        for _ in range(4):
            try: im = obj.read().image.convert('RGBA'); break
            except FileNotFoundError as e:
                m = re.search(r'(cab-[0-9a-f]{32})', str(e), re.I)
                dep = m and CAB.get(m.group(1).upper().replace('CAB-', 'CAB-'))
                dep = dep or (m and CAB.get('CAB-' + m.group(1)[4:]))
                if not dep: break
                env.load_file(z.read(f'assets/yoo/DefaultPackage/{dep}.bundle'))
            except Exception: break
        if im is None: missing.append(p); continue
        rel = f'{folder(p)}/{os.path.splitext(os.path.basename(p))[0]}.png'
        os.makedirs(os.path.join(out, folder(p)), exist_ok=True)
        im.save(os.path.join(out, rel))
        rows.append((rel, p, im.width, im.height))

rows.sort()
with open(os.path.join(out, 'index.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['file', 'asset_path', 'w', 'h']); w.writerows(rows)

# contact sheets, 8 x 8 per sheet, labelled
cell, cols = 200, 8
for s in range(0, len(rows), 64):
    chunk = rows[s:s + 64]
    sheet = Image.new('RGBA', (cols * cell, ((len(chunk) + cols - 1) // cols) * (cell + 24)), (60, 60, 60, 255))
    dr = ImageDraw.Draw(sheet)
    for i, (rel, _, _, _) in enumerate(chunk):
        im = Image.open(os.path.join(out, rel)); im.thumbnail((cell - 10, cell - 10))
        x, y = (i % cols) * cell, (i // cols) * (cell + 24)
        sheet.alpha_composite(im, (x + (cell - im.width) // 2, y + (cell - im.height) // 2))
        dr.text((x + 4, y + cell + 4), rel.split('/')[-1][:30], fill=(230, 230, 230, 255))
    sheet.save(os.path.join(out, f'_sheet_{s // 64 + 1}.png'))
print(f'{len(rows)} images, {len(missing)} missing, {len(nobundle)} without bundle -> {out}')
for p in (missing + nobundle)[:15]: print('  missing', p)
