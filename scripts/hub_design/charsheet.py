import sys, chardraw as C
from PIL import Image
g = sys.argv[1]; D, R, X = C.load(g); box = (-120, -30, 130, 360)
rows = [[C.frame(D, R, X, C.look(g), a, D['anims'][a]['dur'] * i / 8, box, 0.6) for i in range(8)] for a in ('map/idle_01', 'map/run_01', 'home/walk_01')]
w, h = rows[0][0].size; S = Image.new('RGBA', (w * 8, h * 3), (150, 180, 140, 255))
for y, r in enumerate(rows):
    for x, f in enumerate(r): S.alpha_composite(f, (x * w, y * h))
S.save(f'out/charsheet_{g}.png'); print(S.size)
