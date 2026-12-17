"""Dump ScriptableConfig/Story assets (MonoBehaviour typetrees) from the YooAsset DefaultPackage to JSON.
Usage: python scripts\\story_extract.py <assets_list.json> <out_dir (new, empty)>; list = [{path,bundle}] from yoo_manifest. Read-only on the APK."""
import sys, json, os, zipfile, io, collections, UnityPy
L = json.load(open(sys.argv[1])); out = sys.argv[2]
z = zipfile.ZipFile(r'apk_pull\split_UnityDataAssetPack.apk')
by = collections.defaultdict(set)
for x in L: by[x['bundle']].add(os.path.splitext(os.path.basename(x['path']))[0])
n = 0; allj = {}
for h, names in by.items():
    env = UnityPy.load(z.read(f'assets/yoo/DefaultPackage/{h}.bundle'))
    for o in env.objects:
        if o.type.name != 'MonoBehaviour': continue
        try:
            t = o.read_typetree()
        except Exception as e: continue
        nm = t.get('m_Name')
        if nm in names: allj[f'{h}:{nm}:{o.path_id}'] = t; n += 1
json.dump(allj, open(os.path.join(out, 'story.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print(n, 'objects')
