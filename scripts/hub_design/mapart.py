"""Island pictures for the map page, one to one: every square of the game's own minimap (data/entities/terrain/<id>.png) stays exactly where it is, with its own kind of ground. Added on top, inside those squares: a small shadow where a wall meets the floor, trees and hills from the ground table, a cliff on the south coast and shallows around the island.
Also the sea and the clouds. python mapart.py [id ...] -> sprites/map/isle<id>_day.webp, isle<id>_night.webp; python mapart.py sea -> sea_*.jpg, cloud_*.webp"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as N

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'sprites', 'map'); T = os.path.join(HERE, '..', '..', 'data', 'entities', 'terrain'); K = 8; M = 10      # pixels per square, empty squares around the island
ISLES = [11, 12, 13, 14, 17, 19, 21, 23]
hexa = lambda s: np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


def noise(h, w, seed, scales, wrap=False):
    R = np.random.default_rng(seed); a = np.zeros((h, w))
    for s, k in scales:
        g = N.gaussian_filter(R.standard_normal((h, w)), s, mode='wrap' if wrap else 'reflect'); a += k * g / g.std()
    return a / a.std()


def cells(mid):
    """the squares of one island: colour, kind of ground (floor, wall, water, open), and what stands on it. Squares the minimap leaves blank take the kind from the ground table and the colour of the nearest such square."""
    t = json.load(open(os.path.join(T, f'{mid}.json'), encoding='utf-8')); mp = json.load(open(os.path.join(HERE, 'out', 'mapref', 'MAPS.json'), encoding='utf-8'))[str(mid)]
    y0 = mp['gh'] - mp['y0'] - mp['h']; cut = lambda rows: np.array([list(r.ljust(t['width'])) for r in rows])[y0:y0 + mp['h'], mp['x0']:mp['x0'] + mp['w']]
    mm, gr = cut(t['minimap_rows']), cut(t['ground_rows']); leg = t['minimap_legend']; land = mm != ' '; col = np.zeros(mm.shape + (3,)); kind = np.full(mm.shape, ' ')
    for c, v in leg.items(): m = mm == c; col[m] = hexa(v['color'][1:]); kind[m] = {'floor': 'f', 'wall': 'w', 'water': '~'}.get(v['walk'], 'f')
    blank = land & ((mm == '?') | np.isin(mm, [c for c, v in leg.items() if v['walk'] == 'clear']))
    kind[blank & np.isin(gr, list('.,ah'))] = 'f'; kind[blank & np.isin(gr, list('W#T^'))] = 'w'; kind[blank & (gr == '~')] = '~'; kind[blank & (kind == ' ')] = 'f'
    for k in 'fw~':
        src = (kind == k) & ~blank; todo = blank & (kind == k)
        if todo.any(): src = src if src.any() else (kind != ' ') & ~blank; i = N.distance_transform_edt(~src, return_distances=False, return_indices=True); col[todo] = col[i[0][todo], i[1][todo]]
    P = lambda a: np.pad(a, ((M, M), (M, M)) + ((0, 0),) * (a.ndim - 2), constant_values=(0 if a.dtype != kind.dtype else ' ')); return P(col), P(kind), P(gr), P(land)


def island(mid, night):
    col, kind, gr, land = cells(mid); big = lambda a: a.repeat(K, 0).repeat(K, 1)
    l = col.mean(2, keepdims=True); col = (l + (col - l) * 1.14).clip(0, 1); hot = land & (kind == '~') & (col[..., 0] > col[..., 2] + .3); wet = land & (kind == '~') & ~hot; wall, floor = kind == 'w', kind == 'f'
    col = np.where(floor[..., None], col ** .82, np.where(wall[..., None], col ** .92, col ** .84))
    col[(gr == '^') & wall] *= 1.07; col[(gr == 'T') & wall] = col[(gr == 'T') & wall] * np.array([.80, .98, .76])
    C, W, L, F, A = big(col), big(wall), big(land), big(floor), big(wet); up = lambda m, k: np.roll(m, -k, 0); dn = lambda m, k: np.roll(m, k, 0)
    lit = W & ~dn(W, 2) & L; C[lit] = C[lit] * .8 + .2 * np.array([1, .95, .82]); edge = W & up(F | A | big(hot), 3) & ~up(W, 3); C[edge] *= .74
    cast = np.zeros_like(W)
    for k in range(1, 4): cast |= dn(W, k)
    C[cast & F] *= .84; C[cast & (A | big(hot))] *= .86
    if hot.any(): h = N.gaussian_filter(big(hot).astype(float), 7)[..., None]; C = C + h * np.array([.42, .16, 0]) * .7; C[big(hot)] = C[big(hot)] * .85 + np.array([1, .78, .35]) * .2
    D = 14; cliff = np.zeros_like(L)
    for k in range(1, D + 1): cliff |= dn(L, k)
    cliff &= ~L; cc = np.where(dn(L, 3)[..., None], hexa('8a6248'), hexa('5f4436')); top = L & ~dn(L, 2); C[top] = C[top] * .75 + .25; C[L & (~up(L, 2) | ~np.roll(L, 2, 1) | ~np.roll(L, -2, 1))] *= .86
    if night: C = (C * .72 + C.mean(2, keepdims=True) * .28) * np.array([.62, .60, .77]) + np.array([.02, .022, .055]); cc = cc * .42 * np.array([.8, .9, 1.4])
    if night and hot.any(): C += N.gaussian_filter(big(hot).astype(float), 6)[..., None] * np.array([.5, .2, .02])
    foot = L | cliff; df = N.distance_transform_edt(~foot); rgb = np.zeros(C.shape); rgb[:] = hexa('8fdcd8') if not night else hexa('3b6f9a'); a = np.round((.5 * np.exp(-df / 16) + (.7 if not night else .36) * (df < 4) * (df > 0)) * 40) / 40
    rgb[(df < 4) & (df > 0)] += .3; rgb[cliff] = cc[cliff]; a[cliff] = 1; rgb[L] = C[L]; a[L] = 1
    return Image.fromarray((np.dstack([rgb.clip(0, 1), a.clip(0, 1)]) * 255).round().astype('uint8'), 'RGBA')


def sea(night):
    H, W = 900, 1440; n = noise(H, W, 40, [(60, 1), (150, 1.4)]); r = np.abs(noise(H, W, 41, [(9, 1), (24, 1)])); a, b = (hexa('2f7fa0'), hexa('4fa6bd')) if not night else (hexa('0f1d33'), hexa('1b3350'))
    t = (.5 + n * .2).clip(0, 1)[..., None]; c = a * (1 - t) + b * t + (np.exp(-(r / .035) ** 2) * (.045 if not night else .03))[..., None]
    return Image.fromarray((c.clip(0, 1) * 255).astype('uint8'))


def cloud(night):
    H, W = 1050, 1400; n = noise(H, W, 50, [(14, .5), (34, 1), (80, 1)]); g = np.gradient(N.gaussian_filter(n, 5)); s = np.clip(-(g[0] * 1.3 + g[1]) * 9, -1, 1)
    lo, hi = (hexa('a9c3d3'), hexa('eef5f7')) if not night else (hexa('1a2740'), hexa('3c4f72')); t = (.5 + .2 * n + .3 * s).clip(0, 1)[..., None]
    c = lo * (1 - t) + hi * t; a = (.80 + .09 * n).clip(.6, .95); return Image.fromarray((np.dstack([c, a]).clip(0, 1) * 255).astype('uint8'), 'RGBA')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if 'sea' in sys.argv:
        for x, t in enumerate(('day', 'night')): sea(x).save(f'{OUT}/sea_{t}.jpg', quality=86); cloud(x).save(f'{OUT}/cloud_{t}.webp', quality=86)
        sys.exit()
    from concurrent.futures import ProcessPoolExecutor
    ids = [int(a) for a in sys.argv[1:]] or ISLES
    with ProcessPoolExecutor(6) as ex:
        F = {(m, t): ex.submit(island, m, x) for m in ids for x, t in enumerate(('day', 'night'))}
        for (m, t), f in F.items(): p = f'{OUT}/isle{m}_{t}.webp'; i = f.result(); i.save(p, lossless=True, quality=60, method=3); print(m, t, i.size, os.path.getsize(p) // 1024, 'KB')
