"""The game's own wings at the size the game wears them (its prefabs draw them at half scale, Warp Wings 0.45) and moving (loop_A, 8 seconds): sprites/wd_back_NN.webp, and their place in wardrobe.json. Run after wardrobe_data.py. python wings.py"""
import released
import json, os, csv
from multiprocessing import Pool
import numpy as np
import chardraw as C, spine, charlib
K, N, FPS = 1.5, 80, 10  # 1.5 = the scale of the character on the stage, so both are equally sharp
# from the game's backDecoration_NN_Integrated prefabs: the bone each pair hangs on, its size, and its offset
BONE = {'09': 1, '12': 1, '03': 3}; SIZE = {'12': .45}; OFF = {'03': (-14., -45.)}; at = lambda n: (BONE.get(n[-2:], 2), SIZE.get(n[-2:], .5), OFF.get(n[-2:], (0., 0.)))
_ = {}
def rig():
    if not _:
        T = charlib.texts('backdecoration.bundle'); X = charlib.Textures(); X.index('male'); D = spine.read(T['backDecoration.skel'])
        _.update(D=D, R=spine.atlas(T['backDecoration.atlas'].decode('utf-8-sig')), X=X, S={s['name']: s for s in D['skins']})
        for g, n in (('m', 'male'), ('f', 'female')):
            d = C.load(n)[0]; M = spine.pose(d, d['anims']['map/idle_01'], 0); _[g] = {k: M[next(i for i, b in enumerate(d['bones']) if b['name'] == f'backDecoration_0{k}')] for k in (1, 2, 3)}
    return _
def geo(name, t):
    r = rig(); D = r['D']; a = D['anims']['loop_A']; k, z, (ox, oy) = at(name); m = r['m'][k]
    return [(x[0], x[1], np.stack([m[0] * (x[2][:, 0] * z + ox) + m[1] * (x[2][:, 1] * z + oy), m[2] * (x[2][:, 0] * z + ox) + m[3] * (x[2][:, 1] * z + oy)], 1), *x[3:]) for x in spine.geometry(D, [r['S'][name]], a, t, spine.pose(D, a, t))]
def box(name):
    P = np.concatenate([x[2] for i in range(0, N, 2) for x in geo(name, i / FPS)]); return name, (*(np.floor(P.min(0)) - 6), *(np.ceil(P.max(0)) + 6))
def frame(j):
    name, i, b = j; r = rig(); return name, i, spine.draw(geo(name, i / FPS), r['R'], r['X'], b, K)
def save(j):
    n, F = j; n = n[-2:]; f = f'sprites/wd_back_{n}.webp'; F[0].save(f, save_all=True, append_images=F[1:], duration=1000 // FPS, loop=0, quality=66, alpha_quality=80, method=2)
    im = F[0].copy(); im.thumbnail((420, 420)); im.save(f'sprites/wd_still_{n}.webp', quality=80); print(f, F[0].size, os.path.getsize(f) // 1024, 'KB', flush=True)
if __name__ == '__main__':
    J = json.load(open('wardrobe.json', encoding='utf-8')); sk = {}
    for r in csv.DictReader(open(released.path('data/cosmetics.csv'), encoding='utf-8-sig')): sk[r['item_id']] = r['skin'].split('/')[0]
    names = sorted({sk[x['id']] for x in J['m'] if x['s'] == 'back' and x['l']}); r = rig(); F = {n: [None] * N for n in names}
    with Pool(8) as p:
        B = dict(p.map(box, names, 1))
        for n, i, im in p.imap_unordered(frame, [(n, i, B[n]) for n in names for i in range(N)], 4): F[n][i] = im
        p.map(save, [(n, F[n]) for n in names], 1)
    for g in 'mf':
        for x in J[g]:
            if x['s'] != 'back' or not x['l']: continue
            n = sk[x['id']]; b = B[n]; ax, ay = r[g][at(n)[0]][4], r[g][at(n)[0]][5]
            x['wg'] = [n[-2:], *[round(float(v), 1) for v in ((ax + 150) * 1.5, (366 - ay) * 1.5, b[0] * 1.5, -b[3] * 1.5, (b[2] - b[0]) * 1.5, (b[3] - b[1]) * 1.5)], round(float(min(1, 195 / max(-b[0], b[2]), 215 / b[3])), 3)]
        J[g] = [x for x in J[g] if not x['n'].startswith('DNT')]; J['sheets'].pop(g + 'back', None)
    ok = {g: {x['id'] for x in J[g]} for g in 'mf'}
    for g in 'mf': J[g + 'sets'] = [s for s in J[g + 'sets'] if all(p in ok[g] for p in s['p'])]
    J['wings'] = [n[-2:] for n in names]; json.dump(J, open('wardrobe.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print({n: J2 for n, J2 in ((x['n'], x['wg']) for x in J['m'] if 'wg' in x)})
