"""Export the airship mesh alone (the layer the game draws OVER the poster), so its billboard hole is really transparent."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import extract_home_scene as X
from PIL import Image
import numpy as np
from collections import deque
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sprites')
env = X.load('defaultpackage_assets_prefabs_home_dynamic_furniture_airship.bundle')
tr = X.Tree(env)
L = X.layers(env, X.prefab_root(env, 'Airship'), tr, (0, 0), 'Airship')
for l in L: print(l['sprite'], l['order'], l['im'].size)
ship = next(l for l in L if l['sprite'] == 'mesh')['im'].convert('RGBA')
ship.save(os.path.join(OUT, 'airship_front_day.png'), optimize=True)
r, g, b, a = ship.split()
Image.merge('RGBA', (r.point(lambda v: v * .52), g.point(lambda v: v * .58), b.point(lambda v: v * .82), a)).save(os.path.join(OUT, 'airship_front_night.png'), optimize=True)
# the hole: flood the transparent pixels from the middle of the billboard
A = np.array(a); H, W = A.shape
seen = np.zeros_like(A, bool); q = deque([(360, 640)]); seen[360, 640] = True
while q:
    y, x = q.popleft()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        v, u = y + dy, x + dx
        if 0 <= v < H and 0 <= u < W and not seen[v, u] and A[v, u] < 128: seen[v, u] = True; q.append((v, u))
ys, xs = np.nonzero(seen)
print('size', W, H, 'alpha at centre', A[360, 640], 'hole px', len(ys), 'box', xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
for y in sorted({ys.min(), ys.min() + 5, ys.min() + 10, ys.min() + 20, ys.min() + 30, (ys.min() + ys.max()) // 2, ys.max() - 20, ys.max() - 10, ys.max()}):
    r_ = np.nonzero(seen[y])[0]; print('row', y, r_.min(), r_.max())
im = Image.new('RGBA', ship.size, (120, 184, 232, 255)); m = np.array(im); m[seen] = (255, 0, 200, 255)
im = Image.fromarray(m); im.alpha_composite(ship); im.convert('RGB').save(os.path.join(os.path.dirname(OUT), 'out', 'frame_hole.png'))
