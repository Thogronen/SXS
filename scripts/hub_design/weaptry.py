import pickle, spine, charlib, chardraw as C, numpy as np
from PIL import Image
D, R, X = C.load('male'); names = C.look('male')
W = {}
for n, pre in (('pweapon', 'primaryWeapon'), ('sweapon', 'secondaryWeapon'), ('backdecoration', 'backDecoration')):
    T = charlib.texts(n + '.bundle'); W[n] = (pickle.load(open(f'out/{n}.pkl', 'rb')), spine.atlas(T[pre + '.atlas'].decode('utf-8-sig')))
a = D['anims']['map/idle_01']; world = spine.pose(D, a, 0)
bone = {b['name']: i for i, b in enumerate(D['bones'])}
base = spine.geometry(D, C.skins(D, names), a, 0, world); base = [x for x in base if 'ZZshadow' not in x[0]]
def extra(n, skin, anim, at, x0=0, y0=0):
    Dw, Rw = W[n]; R.update(Rw); an = Dw['anims'][anim]; wp = spine.pose(Dw, an, 0)
    g = spine.geometry(Dw, [s for s in Dw['skins'] if s['name'] == skin], an, 0, wp)
    m = world[bone[at]]
    return [(s, p, np.stack([m[0]*(P[:,0]) + m[1]*(P[:,1]) + m[4], m[2]*(P[:,0]) + m[3]*(P[:,1]) + m[5]], 1), uv, tri, col, bl) for s, p, P, uv, tri, col, bl in g]
ps = [s['name'] for s in W['pweapon'][0]['skins']]; ss = [s['name'] for s in W['sweapon'][0]['skins']]; bs = [s['name'] for s in W['backdecoration'][0]['skins']]
print(ps[:3], ss[:3], bs[:3]); print([ (b, [round(v,2) for v in world[bone[b]]]) for b in ('pWeapon_zhu','pWeapon_R1','pWeapon_L1','sWeapon_02','backDecoration_01')])
box = (-260, -40, 260, 420)
tiles = []
for at in ('pWeapon_zhu', 'pWeapon_R1', 'pWeapon_L1'):
    g = extra('backdecoration', bs[0], 'loop_A', 'backDecoration_01') + base + extra('pweapon', ps[0], W['pweapon'][0]['anim_names'][0], at)
    tiles.append(spine.draw(g, R, X, box, .5))
S = Image.new('RGBA', (tiles[0].width * 3, tiles[0].height), (150, 180, 140, 255))
for i, t in enumerate(tiles): S.alpha_composite(t, (i * t.width, 0))
S.save('out/weap.png')
