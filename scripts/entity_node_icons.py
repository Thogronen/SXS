r"""Export the in-world sprite of resource nodes (taps, gem/ore nodes, ingredient nodes) to data\entities\node_icons\<class>.png.
Usage: python scripts\entity_node_icons.py <apk> <manifest> <cab_index.json> <out_dir> <bundle_name_fragment ...>
Needs work\cab_index.json from scripts\yoo_cab_index.py. Prefab <class>_view.prefab -> first SpriteRenderer sprite (dependency bundles resolved via CAB index)."""
import sys, os, json, zipfile, re
sys.path.insert(0, os.path.dirname(__file__))
import yoo_manifest as y, UnityPy
apk, man, cabf, out = sys.argv[1:5]; frags = sys.argv[5:]
a, bu = y.parse(man); H = {n: h for n, h in bu}; cab = json.load(open(cabf))
z = zipfile.ZipFile(apk); os.makedirs(out, exist_ok=True)
def bundle(h): return z.read(f'assets/yoo/DefaultPackage/{h}.bundle')
n = 0
for name, h in H.items():
    if not any(f in name for f in frags): continue
    env = UnityPy.load(bundle(h))
    need = set()
    for f in env.files.values():
        for g in getattr(f, 'files', {}).values():
            for e in getattr(g, 'externals', []):
                m = re.search(r'(cab-[0-9a-f]{32})', e.path, re.I)
                k = m and m.group(1).upper().replace('CAB-','CAB-') ; k = k and 'CAB-' + k[4:].lower()
                if k and k in cab: need.add(cab[k])
    for dh in need:
        try: env.load_file(bundle(dh))
        except Exception as ex: print('dep fail', dh, ex)
    for o in env.objects:
        if o.type.name != 'GameObject': continue
        g = o.read()
        if not re.match(r'^\d+_view$', g.m_Name): continue
        todo = [g]; done = False
        while todo and not done:
            cur = todo.pop(0)
            for c in cur.m_Components:
                try: co = c.read()
                except Exception: continue
                if c.type.name == 'SpriteRenderer' and co.m_Sprite:
                    try:
                        sp = co.m_Sprite.read(); sp.image.save(f'{out}/{g.m_Name.split("_")[0]}.png'); n += 1; done = True; break
                    except Exception as ex: print('sprite fail', g.m_Name, ex)
                elif c.type.name in ('Transform', 'RectTransform'):
                    for ch in co.m_Children:
                        try: todo.append(ch.read().m_GameObject.read())
                        except Exception: pass
print(n, 'node icons written')
