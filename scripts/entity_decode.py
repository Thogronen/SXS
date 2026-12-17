r"""Decode per-entity component data from the Config asset bundles into JSONL.
Usage: python scripts\entity_decode.py <split_UnityDataAssetPack.apk> <work_dir> <out_dir>
Steps: reads assets/yoo/Config/*.bundle named in the YooAsset manifest (config_ec, maprootentitylite, mapregionactiveunlockposinfo),
dumps TextAssets to <work_dir>, then decodes World*.g.bin entity files (stream of msgpack blocks of [0, entityClassId, [[component, payload]...]]).
Payload: msgpack, with an optional 2-byte header (tried raw first, then skipping 2 bytes; the one that parses fully wins). Output: <out_dir>\entities.jsonl, one line per entity class. in_catalog=False marks files not listed in ecentity_catalog (WorldTap, WorldTouch, WorldLock, WorldEntry, ...): legacy duplicates whose values differ from the catalog version; prefer in_catalog=True."""
import sys, os, json, zipfile, glob, msgpack, UnityPy
apk, work, out = sys.argv[1:4]
BUNDLES = {'ec': 'cb57a5f22ed24d33d93855b755ef6e83', 'lite': '3c570584340f9fc7a3ba0e291ef9b73f', 'unlock': '4adbf59aed71f0aaa50d2aef0386cc7f'}
z = zipfile.ZipFile(apk)
for tag, h in BUNDLES.items():
    d = os.path.join(work, tag)
    if os.path.isdir(d) and os.listdir(d): continue
    os.makedirs(d, exist_ok=True)
    env = UnityPy.load(z.read(f'assets/yoo/Config/{h}.bundle'))
    for o in env.objects:
        if o.type.name == 'TextAsset':
            x = o.read(); s = x.m_Script
            if isinstance(s, str): s = s.encode('utf-8', 'surrogateescape')
            open(os.path.join(d, x.m_Name + '.bin'), 'wb').write(s)

def ents(x):
    if isinstance(x, list):
        if len(x) == 3 and isinstance(x[0], int) and isinstance(x[1], int) and isinstance(x[2], list) and all(isinstance(c, list) and len(c) == 2 for c in x[2]):
            yield x
        else:
            for y in x: yield from ents(y)

def payload(name, p):
    if not p: return None
    for b in (p, p[2:]):
        try: return msgpack.unpackb(b, raw=False, strict_map_key=False)
        except Exception: pass
    return {'_raw': p.hex()}

os.makedirs(out, exist_ok=True)
cat = set(open(os.path.join(work, 'ec', 'ecentity_catalog.bin'), encoding='utf-8').read().split())
cat = {c[:-5] for c in cat if c.endswith('.json')}
n = 0
with open(os.path.join(out, 'entities.jsonl'), 'w', encoding='utf-8') as fo:
    for f in sorted(glob.glob(os.path.join(work, 'ec', 'World*.g.bin'))):
        u = msgpack.Unpacker(raw=False, strict_map_key=False); u.feed(open(f, 'rb').read())
        for blk in u:
            for e in ents(blk):
                comps = {name.split('.')[-1]: payload(name, p) for name, p in e[2]}
                fo.write(json.dumps({'id': e[1], 'file': os.path.basename(f)[:-6], 'in_catalog': os.path.basename(f)[:-6] in cat, 'comps': comps}, ensure_ascii=False) + '\n'); n += 1
print('entities', n)
