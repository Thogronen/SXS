import pickle, spine, charlib, numpy as np
from PIL import Image
def load(g):
    T = charlib.texts(f'model_{g}_1.bundle'); G = 'Male' if g == 'male' else 'Female'
    try: D = pickle.load(open(f'out/{g}.pkl', 'rb'))
    except FileNotFoundError:
        D = spine.read(T[f'character_{G}_1.skel'], want=('map/idle_01', 'map/run_01', 'home/walk_01', 'home/idle_01')); pickle.dump(D, open(f'out/{g}.pkl', 'wb'))
    R = spine.atlas(T[f'character_{G}_1.atlas'].decode('utf-8-sig'))
    X = charlib.Textures(); X.index(g)
    return D, R, X

def skins(D, names):
    S = {s['name']: s for s in D['skins']}
    return [S['default']] + [S[n] for n in names]

def frame(D, R, X, names, anim, t, box=(-90, -20, 90, 230), scale=1.0, drop=('ZZshadow', 'buff')):
    a = D['anims'][anim]; S = {s['name']: s for s in D['skins']}
    back = [n for n in names if n.startswith('backDecoration')]; sk = skins(D, [n for n in names if n not in back])
    world = spine.pose(D, a, t)
    g = spine.geometry(D, sk, a, t, world)
    g = [x for x in g if not any(d in x[0] or d in x[1] for d in drop)]
    if back:
        g = backpiece(D, R, world, back[0], t) + g
    return spine.draw(g, R, X, box, scale)

def look(g, n=1):
    s = 'M' if g == 'male' else 'F'
    return [f'faceShape_{s}_01', 'ethnicity_M_01' if g == 'male' else 'ethnicity_G_01', f'eye_{s}_01', f'brow_{s}_01', f'mouth_{s}_01', f'body_0_{s}_0{n}', f'hair_{s}_01']

_back = None
def backpiece(D, R, world, name, t):
    """wings and the like are a small rig of their own, hung on the character's back bone and drawn behind"""
    global _back
    if _back is None:
        T = charlib.texts('backdecoration.bundle'); _back = (spine.read(T['backDecoration.skel']), spine.atlas(T['backDecoration.atlas'].decode('utf-8-sig')))
    W, Rw = _back; R.update(Rw); an = W['anims']['loop_A']
    m = world[next(i for i, b in enumerate(D['bones']) if b['name'] == 'backDecoration_01')]
    g = spine.geometry(W, [s for s in W['skins'] if s['name'] == name], an, t % .5, spine.pose(W, an, t % .5))
    return [(s, p, np.stack([m[0] * P[:, 0] + m[1] * P[:, 1] + m[4], m[2] * P[:, 0] + m[3] * P[:, 1] + m[5]], 1), uv, tri, col, bl) for s, p, P, uv, tri, col, bl in g]
