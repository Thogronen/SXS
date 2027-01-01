"""Do stacked layers look the same as the whole character drawn in one go? Prints the mean difference, saves out/wd_check.png (left whole, right stacked). Second rows: sets."""
import json, numpy as np, chardraw as C
from PIL import Image
J = json.load(open('wardrobe.json', encoding='utf-8')); SH = {}
def sheet(k):
    if k not in SH: SH[k] = Image.open('sprites/' + J['sheets'][k][0]).convert('RGBA')
    return SH[k]
def stack(g, items):
    I = Image.new('RGBA', (450, 585)); L = sorted([(l, x['s']) for x in items for l in x['l']], key=lambda q: q[0][0])
    for (z, x, y, w, h, sx, sy, *k), s in L: I.alpha_composite(sheet(g + s + (str(k[0]) if k else '')).crop((sx, sy, sx + w, sy + h)), (x, y))
    return I
def base(g): return [next(x for x in J[g] if x['s'] == s) for s in ('base', 'ears', 'eye', 'brow', 'mouth')]
if __name__ == '__main__':
    T = []; sk = {}
    import wardrobe_data as W
    for g, ps in W.rows().items():
        for p in ps: sk[g, str(p['id'])] = p['sk']
    for g in 'mf':
        D, R, X = C.load('male' if g == 'm' else 'female')
        for st in J[g + 'sets'][3:33:10]:
            it = base(g) + [next(x for x in J[g] if x['id'] == p) for p in st['p']]
            if not any(x['s'] == 'hair' for x in it): it.append(next(x for x in J[g] if x['s'] == 'hair' and x['free']))
            a = C.frame(D, R, X, [sk[g, x['id']] for x in it], 'map/idle_01', 0, W.BOX, W.K); b = stack(g, it)
            d = np.abs(np.asarray(a, float) * (np.asarray(a)[..., 3:] / 255) - np.asarray(b, float) * (np.asarray(b)[..., 3:] / 255)); print(g, st['n'], [x['s'] for x in it[5:]], round(d.mean(), 2), 'off by a lot:', round((d.max(2) > 60).mean() * 100, 2), '%'); T += [a, b]
    S = Image.new('RGBA', (len(T) * 150, 195), (150, 170, 180, 255))
    for i, t in enumerate(T): S.alpha_composite(t.resize((150, 195)), (i * 150, 0))
    S.save('out/wd_check.png')
    for g in 'mf': print(g, [f"{s['n']} {len(s['p'])}" for s in J[g + 'sets']])
