"""Wardrobe page art and icons from the APK into data\\icons\\wardrobe. Read-only on game files."""
import os, sys; sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import game_files
import os, re, sys, collections, charlib, UnityPy
sys.path.insert(0, os.path.join(charlib.ROOT, 'scripts')); import yoo_manifest
out = os.path.join(charlib.ROOT, 'data', 'icons', 'wardrobe'); B = charlib.B
P = [x['path'] for x in yoo_manifest.parse(game_files.MAN)[0]]
RX = sys.argv[1] if len(sys.argv) > 1 else r'UI/Appearance/(Appearance_Atlas/|ImgBg)|IconAppearance|TryDress|Equiptype_Clothes|itemtype_(Appearance|Fashion)|ItemFashion|BtnFashion|_IconClothes|IconClothes|ImgBgAppearance|Building_HalloweenMirror\.png|(wardrobe|mirror|closet|yigui|jingzi|CrossDress|dresser)[^/]*\.png$'
want = [p for p in P if re.search(RX, p, re.I) and re.search(r'\.(png|jpg)$', p)]
by = collections.defaultdict(list)
for p in want:
    d = os.path.dirname(p); bn = None
    while d and not bn:
        n = 'defaultpackage_' + d.lower().replace('/', '_') + '.bundle'
        if n in B: bn = n
        d = os.path.dirname(d)
    by[bn].append(p)
for bn, ps in by.items():
    if not bn: print('no bundle', ps[:5]); continue
    try: env = charlib.load(bn)
    except KeyError: print('not in apk', bn, [os.path.basename(p) for p in ps][:4]); continue
    c = collections.defaultdict(dict)
    for k, o in env.container.items(): c[k.lower()][o.type.name] = o
    for p in ps:
        o = c.get(p.lower(), {}); o = o.get('Sprite') or o.get('Texture2D')
        if not o: print('missing', p); continue
        try: im = o.read().image.convert('RGBA')
        except FileNotFoundError: print('atlas elsewhere', p); continue
        n = os.path.splitext(os.path.basename(p))[0] + '.png'; im.save(os.path.join(out, n)); print(n, im.size, p[:90])
