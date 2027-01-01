r"""Export the world-map minimap mark sprites (Assets/Image/MapWorld/MiniMap_Atlas/*.png) to data\icons\minimap\<name>.png.
Usage: python scripts\extract_minimap_icons.py. Read-only on the APK; game art: keep local."""
import game_files
import os, re, zipfile, UnityPy, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import yoo_manifest
MAN = game_files.MAN
OUT = os.path.join(ROOT, 'data', 'icons', 'minimap'); os.makedirs(OUT, exist_ok=True)
zips = [game_files.Pack()]
bundles = {m.group(1).decode(): m.group(2).decode() for m in re.finditer(rb'([\x20-\x7e\x80-\xff]{3,400}\.bundle) \x00([0-9a-f]{32})', open(MAN, 'rb').read())}
bn = 'defaultpackage_assets_image_mapworld_minimap_atlas.bundle'
print([b for b in bundles if 'minimap' in b])
h = bundles.get(bn)
p = f'assets/yoo/DefaultPackage/{h}.bundle'
env = None
for z in zips:
    if p in z.namelist(): env = UnityPy.load(z.read(p))
n = 0
by = {}
for key, obj in env.container.items():
    if key.lower().endswith('.png'):
        by.setdefault(key, {})[obj.type.name] = obj
for key, objs in by.items():
    o = objs.get('Texture2D') or objs.get('Sprite')
    try:
        o.read().image.convert('RGBA').save(os.path.join(OUT, os.path.basename(key))); n += 1
    except Exception as e: print('fail', key, e)
print('wrote', n)
