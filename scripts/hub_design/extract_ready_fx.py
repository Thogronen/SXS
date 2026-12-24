"""Bed and Cart 'ready' art: puffed quilt, bubbles, gold-pile sparkles. Writes data\\icons\\home\\ready\\*.png + placement.json.
Usage: python extract_ready_fx.py Bed|Cart"""
import sys, re, zipfile, os, json, math
import UnityPy
SXS = 'C:/Github/SXS'
OUT = SXS + '/data/icons/home/ready'; os.makedirs(OUT, exist_ok=True)
k = sys.argv[1]
B = {m.group(1).decode('utf8', 'ignore'): m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(SXS + '/data/manifests/PackageManifest_DefaultPackage_160_157112.v3.bytes', 'rb').read())}
z = zipfile.ZipFile(SXS + '/apk_pull/split_UnityDataAssetPack.apk')
env = UnityPy.Environment()
env.load_file(z.read(f"assets/yoo/DefaultPackage/{B[f'defaultpackage_assets_prefabs_home_dynamic_furniture_{k.lower()}.bundle']}.bundle"))
CAB = json.load(open(SXS + '/work/cab_index.json')) if os.path.exists(SXS + '/work/cab_index.json') else json.load(open(SXS + '/scripts/work/cab_index.json'))


def rd(ptr):
    for _ in range(6):
        try: return ptr.read()
        except FileNotFoundError as e:
            m = re.search(r'cab-([0-9a-f]{32})', str(e), re.I).group(1).lower()
            dep = CAB.get('CAB-' + m) or CAB.get('cab-' + m)
            if not dep: raise
            env.load_file(z.read(f'assets/yoo/DefaultPackage/{dep}.bundle'))


root = next(o for p, o in env.container.items() if p.lower().endswith(f'/{k.lower()}/{k.lower()}.prefab')).read()
res = []
def tex_out(tx):
    out = []
    for n, p in tx.items():
        if n == '_MainTex' and p.path_id:
            t = rd(p); t.image.save(f'{OUT}/{t.m_Name}.png'); out.append(t.m_Name)
    return out


def comps(go): return [(c.component if hasattr(c, 'component') else c[1]) for c in go.m_Component]
def walk(go, x, y, sx, sy, path):
    cs = comps(go); t = cs[0].read(); p, s = t.m_LocalPosition, t.m_LocalScale
    x, y, sx, sy = x + p.x * sx, y + p.y * sy, sx * s.x, sy * s.y
    path += '/' + go.m_Name
    for c in cs:
        if c.type.name == 'SpriteRenderer' and re.search(r'(?i)quilt|bed|paopao|heap', go.m_Name):
            try:
                sp = rd(c.read().m_Sprite); im = sp.image
                f = f'{sp.m_Name}.png'; im.save(f'{OUT}/{f}')
                res.append(dict(path=path, file=f, x=x, y=y, sx=sx, sy=sy, size=im.size, ppu=sp.m_PixelsToUnits, pivot=[sp.m_Pivot.x, sp.m_Pivot.y], rect=[sp.m_Rect.width, sp.m_Rect.height], off=[sp.m_RD.textureRectOffset.x, sp.m_RD.textureRectOffset.y]))
            except Exception as e: res.append(dict(path=path, err=repr(e)[:120], x=x, y=y, sx=sx, sy=sy))
        if c.type.name == 'ParticleSystemRenderer':
            try:
                m = rd(c.read().m_Materials[0]); tx = {str(n): e.m_Texture for n, e in m.m_SavedProperties.m_TexEnvs}
                res.append(dict(path=path, mat=m.m_Name, tex=tex_out(tx)))
            except Exception as e: res.append(dict(path=path, err=repr(e)[:90]))
    for ch in t.m_Children: walk(ch.read().m_GameObject.read(), x, y, sx, sy, path)
walk(root, 0, 0, 1, 1, '')
json.dump(res, open(f'{OUT}/{k}.json', 'w'), indent=1)
for r in res: print({a: b for a, b in r.items()})
