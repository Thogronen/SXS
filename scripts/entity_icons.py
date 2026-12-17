r"""Export item/treasure icons used by entity rewards and treasures to data\entities\icons\<id>.png and write icon_index.csv.
Usage: python scripts\entity_icons.py <apk> <manifest.bytes> <out_dir> [extra ids...]
Source: YooAsset DefaultPackage bundles (assets/yoo/DefaultPackage/<hash>.bundle) found via scripts\yoo_manifest.py. Read-only."""
import sys, os, re, zipfile, io, csv, sqlite3, collections
sys.path.insert(0, os.path.dirname(__file__))
import yoo_manifest as y, UnityPy
apk, man, out = sys.argv[1:4]
extra = [int(x) for x in sys.argv[4:]]
a, bu = y.parse(man)
byname = {}; by = {}
for x in a:
    if x['path'].endswith('.png') and '/Image/ItemIcon/' in x['path']: byname.setdefault(os.path.basename(x['path'])[:-4], []).append(x)
db = sqlite3.connect(os.path.join(os.path.dirname(__file__), '..', 'data', 'sxs.db'))
ids = set(extra)
ids |= {r[0] for r in db.execute("select distinct item_id from item_flows where source_table in ('TbEntityExtendParameterInfo') or note like '%rule%'") if r[0]}
ids |= {r[0] for r in db.execute("select id from items where id between 61000 and 63999")}
e = sqlite3.connect(os.path.join(os.path.dirname(__file__), '..', 'data', 'entities', 'entities.db'))
ids |= {int(r[0]) for r in e.execute("select distinct item_id from entity_rewards where item_id!=''") if str(r[0]).isdigit()}
raw = {r[0]: r[1] for r in db.execute("select ClassId, RawIcon from TbItemInfo")}
for i, rp in raw.items():
    c = byname.get(os.path.basename(rp or ''), [])
    c = [x for x in c if 'ItemIcon/' + os.path.dirname(rp).split('ItemIcon/')[-1] in x['path']] or c
    if c: by[i] = c
os.makedirs(out, exist_ok=True)
H = {n: h for n, h in bu}; missing = []
z = zipfile.ZipFile(apk); todo = collections.defaultdict(list)
for i in ids:
    if i in by:
        x = by[i][0]; bn = 'defaultpackage_' + os.path.dirname(x['path']).lower().replace('/', '_') + '.bundle'
        if bn not in H: missing.append((i, bn)); continue
        todo[H[bn]].append((i, os.path.basename(x['path'])[:-4]))
rows = []
for h, lst in todo.items():
    env = UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{h}.bundle'))
    want = {n: i for i, n in lst}
    for o in env.objects:
        if o.type.name in ('Texture2D', 'Sprite'):
            d = o.read()
            if d.m_Name in want and not os.path.exists(f'{out}/{want[d.m_Name]}.png'):
                d.image.save(f'{out}/{want[d.m_Name]}.png'); rows.append((want[d.m_Name], d.m_Name))
print(len(missing), 'icons whose bundle name could not be derived', missing[:3])
print(len(ids), 'ids,', len(rows), 'icons written,', len(os.listdir(out)), 'files')
