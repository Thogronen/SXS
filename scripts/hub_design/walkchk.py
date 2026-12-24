import json, numpy as np, collections
from scipy import ndimage as N
import mapart
D = json.load(open('map_data.json', encoding='utf-8'))
for I in D['isl']:
    col, kind, gr, land = mapart.cells(I['id']); w = (kind == 'f') & (gr != 'T')
    lab, n = N.label(w)  # 4-neighbours
    cell = np.full(w.size, -1); o = 0
    for i in range(0, len(I['rle']), 2): cell[o:o + I['rle'][i + 1]] = I['rle'][i]; o += I['rle'][i + 1]
    cell = cell.reshape(w.shape)
    size = np.bincount(lab.ravel()); size[0] = 0
    areas = [int(a) for a in I['areas']]
    none = [I['areas'][str(a)]['n'] for a in areas if not (w & (cell == a)).any()]
    # components joined by portals
    par = list(range(n + 1))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    near = []
    ys, xs = np.nonzero(w)
    for p in I['pins'].get('portal', []):
        k = np.argmin((xs + .5 - p[0]) ** 2 + (ys + .5 - p[1]) ** 2); near.append(int(lab[ys[k], xs[k]]))
    for c in near[1:]: par[f(c)] = f(near[0])
    main = f(near[0]) if near else f(int(size.argmax()))
    cut = []
    for a in areas:
        m = w & (cell == a)
        if m.any() and not any(f(int(l)) == main for l in np.unique(lab[m])): cut.append(I['areas'][str(a)]['n'])
    print(I['n'], w.sum(), 'walkable of', land.sum(), '| pieces', n, '| biggest', round(size.max() / w.sum(), 2), '| portals', len(near), '| areas with no floor', none, '| cut off even with portals', len(cut), cut[:8])
