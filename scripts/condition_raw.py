r"""Recover the And/Or tag of composite conditions (TbConditionInfo rows with Ids), which the json dump dropped.
Usage: python scripts\condition_raw.py <split_UnityDataAssetPack.apk> <data_dir>
Reads TextAsset 'conditions.g' from the Config bundle that holds it (found by scanning assets/yoo/Config/*.bundle < 20 MB), writes work\tables\conditions.g.bin and data\entities\composite_types.json {ClassId: 'And'|'Or'}.
Format (verified): Luban ByteBuf, size varint (0x91a4 = 4516 rows); row = ClassId varint, type id as 0xF0 + 4 bytes BIG-endian (CompositeAnd -2028226293, CompositeOr -1270231663 from decompiled __ID__), then 00 (Jumpable null), 01, count, ids. Varint: <0x80 1 byte; <0xC0 2 bytes (b&0x3f)<<8|next; 0xC0.. 3 bytes; 0xE0.. 4 bytes; 0xF0 + 4 bytes.
All 404 composites match: 292 And, 111 Or (+1 with an empty list is skipped)."""
import sys, os, json, struct, zipfile, UnityPy
apk, D = sys.argv[1:3]
out = os.path.join('work', 'tables'); os.makedirs(out, exist_ok=True); fp = os.path.join(out, 'conditions.g.bin')
if not os.path.exists(fp):
    z = zipfile.ZipFile(apk)
    for i in z.infolist():
        if i.filename.startswith('assets/yoo/Config/') and i.file_size < 20_000_000:
            for o in UnityPy.load(z.read(i.filename)).objects:
                if o.type.name == 'TextAsset':
                    x = o.read()
                    if x.m_Name == 'conditions.g':
                        s = x.m_Script; open(fp, 'wb').write(s.encode('utf-8', 'surrogateescape') if isinstance(s, str) else bytes(s))
b = open(fp, 'rb').read()
def enc(v):
    if v < 0x80: return bytes([v])
    if v < 0x4000: return bytes([0x80 | (v >> 8), v & 255])
    if v < 0x200000: return bytes([0xC0 | (v >> 16), (v >> 8) & 255, v & 255])
    return b'\xf0' + struct.pack('>I', v)
T = {-2028226293: 'And', -1270231663: 'Or'}; res = {}
for r in json.load(open(os.path.join(D, 'json', 'TbConditionInfo.json'), encoding='utf-8')):
    ids = r['Condition'].get('Ids')
    if not ids: continue
    tail = b'\x00\x01' + enc(len(ids)) + b''.join(enc(i) for i in ids)
    for t, n in T.items():
        if enc(r['ClassId']) + b'\xf0' + struct.pack('>i', t) + tail in b: res[r['ClassId']] = n
json.dump(res, open(os.path.join(D, 'entities', 'composite_types.json'), 'w'))
print(len(res), 'composites', {n: list(res.values()).count(n) for n in T.values()})
