"""Home furniture parts that stand in front of you when you use them (desk, table, quilt), and where the panorama's zero is. Writes sprites/hl_front_*.png and front.json. python front.py"""
import sys, os, csv, json
sys.path.insert(0, '..'); a = sys.argv; sys.argv = a[:1]
import extract_home_scene as H
from PIL import Image
S = 1440 / 4300; PY0 = round(2720 - 505 / S); Q = 2
WANT = {'Desk': ('desk', (12.196999549865723, -1.4300000667572021), ['homeDesk', 'tableLamp']), 'DiningTable': ('diningtable', (11.239953994750977, -4.455999374389648), ['diningTable', 'homePhone']), 'Bed': ('bed', (8.420000076293945, -1.6239999532699585), ['bedQuilt_Normal'])}
rows = list(csv.DictReader(open(H.OUT + '/layers.csv', encoding='utf-8'))); out = {}
for p, (b, pos, parts) in WANT.items():
    env = H.load(f'defaultpackage_assets_prefabs_home_dynamic_furniture_{b}.bundle'); tr = H.Tree(env); L = H.layers(env, H.prefab_root(env, p), tr, pos, p); got = []
    for r in rows:
        if r['piece'] != p or not (r['path'].split('/')[-1] in parts or r['sprite'] in parts): continue
        l = next(l for l in L if l['path'] == r['path']); x, y, w, h = (int(r[k]) for k in ('px', 'py', 'w', 'h')); im = l['im']
        if 'fixed' in l: print(p, r['path'], 'zero', l['fixed'][0] - x / 100, l['fixed'][1] + y / 100)
        else: ww = l['im'].width / l['ppu'] * abs(l['sx']); hh = l['im'].height / l['ppu'] * abs(l['sy']); print(p, r['path'], 'zero', l['x'] - l['pivot'][0] * ww - x / 100, l['y'] + (1 - l['pivot'][1]) * hh + y / 100)
        if l.get('flipx'): im = im.transpose(Image.FLIP_LEFT_RIGHT)
        got.append((int(r['sort_layer']), int(r['order']), im.resize((w, h), Image.LANCZOS), x, y))
    got.sort(key=lambda g: g[:2]); x0 = min(g[3] for g in got); y0 = min(g[4] for g in got); x1 = max(g[3] + g[2].width for g in got); y1 = max(g[4] + g[2].height for g in got)
    im = Image.new('RGBA', (x1 - x0, y1 - y0))
    for *_, i, x, y in got: im.alpha_composite(i, (x - x0, y - y0))
    im.resize((round(im.width * S * Q), round(im.height * S * Q)), Image.LANCZOS).save(f'sprites/hl_front_{p}.png'); out[p] = [round(v, 1) for v in (x0 * S, (y0 - PY0) * S, im.width * S, im.height * S)]
json.dump(out, open('front.json', 'w')); print(out)
