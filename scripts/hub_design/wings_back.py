"""The profile seen from behind: the character (sprites/pf_back.webp, same 450 x 585 frame) and three pairs of wings in the game's own back version (loop_B). back.json. python wings_back.py"""
import json, os
from multiprocessing import Pool
import numpy as np
import home_life as HL
HL.CLIPS = {'map-idle_B_01': 10}
import chardraw as C, spine, wings as W
K, N, FPS = 1.5, 80, 10
PAIRS = ['backDecoration_01', 'backDecoration_03', 'backDecoration_12']; _ = {}
def bone(k):
    if not _:
        D = HL.load()['D']; w = spine.pose(D, D['anims']['map-idle_B_01'], 0); _.update({i: w[next(j for j, b in enumerate(D['bones']) if b['name'] == f'backDecoration_0{i}')] for i in (1, 2, 3)})
    return _[k]
def geo(name, t):
    r = W.rig(); D = r['D']; a = D['anims']['loop_B']; k, z, (ox, oy) = W.at(name); m = bone(k)
    return [(x[0], x[1], np.stack([m[0] * (x[2][:, 0] * z + ox) + m[1] * (x[2][:, 1] * z + oy), m[2] * (x[2][:, 0] * z + ox) + m[3] * (x[2][:, 1] * z + oy)], 1), *x[3:]) for x in spine.geometry(D, [r['S'][name]], a, t, spine.pose(D, a, t))]
def box(n):
    P = np.concatenate([x[2] for i in range(0, N, 4) for x in geo(n, i / FPS)]); return n, (*(np.floor(P.min(0)) - 6), *(np.ceil(P.max(0)) + 6))
def frame(j):
    n, i, b = j; r = W.rig(); return n, i, spine.draw(geo(n, i / FPS), r['R'], r['X'], b, K)
def save(j):
    n, F = j; f = f'sprites/pf_wb_{n[-2:]}.webp'; F[0].save(f, save_all=True, append_images=F[1:], duration=1000 // FPS, loop=0, quality=66, alpha_quality=80, method=1); print(f, F[0].size, os.path.getsize(f) // 1024, 'KB', flush=True)
def me(_x):
    L = HL.load(); im = C.frame(L['D'], L['R'], L['X'], [s for s in HL.LOOK if s != 'map_01'], 'map-idle_B_01', 0, (-150, -24, 150, 366), K); im.save('sprites/pf_back.webp', quality=90); print(im.size, flush=True)
if __name__ == '__main__':
    F = {n: [None] * N for n in PAIRS}
    with Pool(9) as p:
        q = p.apply_async(me, (0,)); B = dict(p.map(box, PAIRS, 1))
        for n, i, im in p.imap_unordered(frame, [(n, i, B[n]) for n in PAIRS for i in range(N)], 3): F[n][i] = im
        p.map(save, list(F.items()), 1); q.get()
    J = {}
    for n in PAIRS: b = B[n]; m = bone(W.at(n)[0]); J[n[-2:]] = [round(float(v), 1) for v in ((m[4] + 150 + b[0]) * K, (366 - m[5] - b[3]) * K, (b[2] - b[0]) * K, (b[3] - b[1]) * K)]
    json.dump(J, open('back.json', 'w')); print(J)
