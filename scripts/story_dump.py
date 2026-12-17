"""Dump xNode StoryGraph assets (ScriptableConfig/Story bundles of the YooAsset DefaultPackage) to JSON: per graph, per node: class name + printable strings
+ PPtr links. Typetrees are stripped past the MonoBehaviour header, so node fields are read heuristically (length-prefixed strings, int32 values).
Usage: python scripts\\story_dump.py <story_bundles.json [[name,hash],..]> <out.json>. Read-only; MonoScript names from the CAB referenced by each bundle."""
import sys, json, zipfile, struct, re, UnityPy
B = json.load(open(sys.argv[1])); out = sys.argv[2]
ci = json.load(open('work/cab_index.json'))
z = zipfile.ZipFile(r'apk_pull\split_UnityDataAssetPack.apk')
scripts = {}  # (cab, pathid) -> class
def script_map(cab):
    if cab in scripts: return scripts[cab]
    env = UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{ci[cab]}.bundle'))
    scripts[cab] = {o.path_id: o.read().m_ClassName for o in env.objects if o.type.name == 'MonoScript'}
    return scripts[cab]
def strs(d):
    r = []; i = 0
    while i < len(d) - 4:
        n = struct.unpack_from('<i', d, i)[0]
        if 1 <= n <= 400 and i + 4 + n <= len(d):
            s = d[i + 4:i + 4 + n]
            if all(32 <= c < 127 or c >= 128 for c in s) and (n > 1):
                try: r.append(s.decode('utf-8')); i += 4 + (n + 3) // 4 * 4; continue
                except Exception: pass
        i += 4
    return r
res = {}
for name, h in B:
    env = UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{h}.bundle'))
    sf = env.assets[0]; ext = [e.path.split('/')[1] for e in sf.externals]
    key = name.replace('defaultpackage_assets_scriptableconfig_story_', '').replace('.bundle', '')
    nodes = {}
    for o in sf.objects.values():
        if o.type.name != 'MonoBehaviour': continue
        d = o.get_raw_data(); fid, pid = struct.unpack_from('<iq', d, 16)
        cls = script_map(ext[fid - 1]).get(pid, f'?{pid}') if fid >= 1 else '?'
        ln = struct.unpack_from('<i', d, 28)[0]; nm = d[32:32 + ln].decode('utf-8', 'replace'); p = 32 + (ln + 3) // 4 * 4
        pl = []
        if cls == 'StoryGraph':
            q = p + 4; cnt = struct.unpack_from('<i', d, p)[0]
            for _ in range(cnt):
                f2, p2 = struct.unpack_from('<iq', d, q); pl.append(p2); q += 12
        nodes[o.path_id] = dict(cls=cls, list=pl, name=nm, strs=strs(d[p:]), hex=d[p:p + 400].hex() if len(d) - p < 400 else '', tail=d[-48:].hex(), n=len(d) - p)
    res[key] = nodes
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
print(len(res), sum(len(v) for v in res.values()))
