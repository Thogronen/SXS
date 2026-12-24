"""Your character living in the home: every activity the game's own player graphs play, for three example outfits. python home_life.py
-> sprites/hl_you_{a,b,c}.webp (activities), hl_wing_NN{f,b}.webp (wings at home size), pf_{front,back}_{a,b,c}.webp (profile), home_life.json
Scale: the home draws the character at 0.4 (PlayerModel_Home in the Main scene) x 0.01 world per rig unit, and the board shows 33.49 px per world unit.
In bed you wear the game's Comfy Pajamas and Sleep Mask. Wings stay on at home (HomePlayerBackDecorationFollow) and follow their bone."""
import json, os
from multiprocessing import Pool
import numpy as np
from PIL import Image
import charlib, spine, chardraw as C
S = 1440 / 4300; U = .4 * S; K = .335     # screen px per rig unit; sheet px per rig unit (2.5 x the screen, so it stays sharp zoomed in)
BASE = ['faceShape_M_01', 'eye_M_01', 'brow_M_01', 'mouth_M_01', 'ethnicity_G_01']
LOOKS = {'a': ['body_0_M_056', 'hair_M_75', 'faceDecoration_1_M_002'], 'b': ['body_0_M_050', 'hair_M_69', 'headOrnament_1_M_008'], 'c': ['body_0_M_022', 'hair_M_35', 'headOrnament_1_G_003']}      # Reverie Parade, Dustfire Ranger, Bamboo Breeze
LOOK = [*BASE, *LOOKS['a'], 'map_01']
# clip -> frames a second. Which clip belongs to which activity is read from the action graphs, except cook_02 (the version with the ladle)
CLIPS = {'home-walk_01': 14, 'home-idle_01': 8, 'home-climbStairs_01': 12, 'home-sit_01': 8, 'home-sleep_01': 6, 'home-read_02': 8, 'home-eat_01': 8, 'home-cook_02': 12, 'home-sweep_01': 10, 'home-sweep_02': 8,
         'home-telescope_01': 5, 'home-fan_02': 8, 'home-fan_03': 8, 'home-observeTree_01': 6, 'home-workingOut_03': 14}
MORE = ['map-idle_B_01', '200-idle_01', '100-idle_01']      # from behind; ready to fight with a staff, with a sword
BACK = ['cook2', 'sweep2', 'telescope1', 'observeTree1', 'climbStairs1']      # seen from behind: the wings' own back version, in front of the body
PAIRS = ['backDecoration_01', 'backDecoration_03', 'backDecoration_12']
BOX = (-260, -130, 260, 400); PBOX = (-150, -24, 150, 366); _ = {}
short = lambda n: n.split('-')[1].replace('_0', '')
def look(k, n): return [*BASE, *(['body_0_M_010', LOOKS[k][1], 'headOrnament_2_G_006'] if n == 'home-sleep_01' else LOOKS[k]), 'map_01']
def load():
    if _: return _
    last = []; old = spine.In
    class R(old):
        def __init__(s, b): super().__init__(b); last.append(s)
    T = charlib.texts('model_male_1.bundle'); spine.In = R
    D = spine.read(T['character_Male_1.skel'], want=('map/idle_01', 'home/idle_01', 'home/walk_01')); st = last[0].strings; spine.In = old
    for k, o in charlib.load(charlib.P + 'model_male_1_splitanimations.bundle').container.items():
        n = k.split('/')[-1][:-6]
        if n in CLIPS or n in MORE:
            s = o.read().m_Script; p = old(s.encode('utf-8', 'surrogateescape') if isinstance(s, str) else bytes(s)); p.strings = st; p.s(); D['anims'][n] = spine.animation(p, D)
    for n in ('idle_01', 'walk_01'): D['anims']['home-' + n] = D['anims']['home/' + n]
    X = charlib.Textures(); X.index('male'); _.update(D=D, X=X, R=spine.atlas(T['character_Male_1.atlas'].decode('utf-8-sig'))); return _
def shot(j):
    k, n, i, f = j; L = load(); return k, n, i, C.frame(L['D'], L['R'], L['X'], look(k, n), n, i / f, BOX, K)
def still(j):
    k, side = j; L = load(); im = C.frame(L['D'], L['R'], L['X'], look(k, '')[:-1], 'map/idle_01' if side == 'front' else 'map-idle_B_01', 0, PBOX, 1.5); im.save(f'sprites/pf_{side}_{k}.webp', quality=90)
def sheet(j):
    k, F = j; J = {}; W = 2400; x = y = h = 0; pos = []
    for n, fr in sorted(F.items(), key=lambda q: -max(im.getbbox()[3] - im.getbbox()[1] for im in q[1])):
        B = [im.getbbox() for im in fr]; b = (min(q[0] for q in B) - 1, min(q[1] for q in B) - 1, max(q[2] for q in B) + 1, max(q[3] for q in B) + 1); w0, h0 = b[2] - b[0], b[3] - b[1]; at = []
        for im in fr:
            if x + w0 > W: x = 0; y += h; h = 0
            pos.append((im.crop(b), x, y)); at.append((x, y)); x += w0; h = max(h, h0)
        z = U / K; J[short(n)] = dict(ms=round(1000 / CLIPS[n]), w=round(w0 * z, 2), h=round(h0 * z, 2), x=round((b[0] / K + BOX[0]) * U, 2), y=round((b[1] / K - BOX[3]) * U, 2), at=[[round(a * z, 2), round(c * z, 2)] for a, c in at])
    im = Image.new('RGBA', (W, y + h))
    for q, a, c in pos: im.paste(q, (a, c))
    f = f'sprites/hl_you_{k}.webp'; im.save(f, quality=84, alpha_quality=88, method=4); J['size'] = [round(W * U / K, 2), round((y + h) * U / K, 2)]; print(f, im.size, os.path.getsize(f) // 1024, 'KB', flush=True); return k, J
# wings, in their own space: the page puts them on the bone, frame by frame
def wing(j):
    import wings as WG
    name, side = j; r = WG.rig(); D = r['D']; a = D['anims']['loop_A' if side == 'f' else 'loop_B']; N, FPS = 40, 5; z = WG.at(name)[1]; q = U * z * 2.2
    G = [spine.geometry(D, [r['S'][name]], a, i / FPS, spine.pose(D, a, i / FPS)) for i in range(N)]; P = np.concatenate([x[2] for g in G for x in g]); b = (*(np.floor(P.min(0)) - 8), *(np.ceil(P.max(0)) + 8))
    F = [spine.draw(g, r['R'], r['X'], b, q) for g in G]; f = f'sprites/hl_wing_{name[-2:]}{side}.webp'; F[0].save(f, save_all=True, append_images=F[1:], duration=1000 // FPS, loop=0, quality=72, alpha_quality=80, method=2)
    print(f, F[0].size, os.path.getsize(f) // 1024, 'KB', flush=True); return name[-2:] + side, [round(float(v) * U, 2) for v in (b[0], -b[3], b[2] - b[0], b[3] - b[1])]
def bones(N):
    import wings as WG
    D = load()['D']; ix = {k: next(i for i, b in enumerate(D['bones']) if b['name'] == f'backDecoration_0{k}') for k in (1, 2, 3)}; o = {p[-2:]: {} for p in PAIRS}
    for n, k in N.items():
        for i in range(k):
            M = spine.pose(D, D['anims'][n], i / CLIPS[n])
            for p in PAIRS:
                q, z, (ox, oy) = WG.at(p); m = [float(v) for v in M[ix[q]][:6]]
                o[p[-2:]].setdefault(short(n), []).append([round(m[0] * z, 3), round(-m[2] * z, 3), round(-m[1] * z, 3), round(m[3] * z, 3), round((m[0] * ox + m[1] * oy + m[4]) * U, 2), round(-(m[2] * ox + m[3] * oy + m[5]) * U, 2)])
    return o
if __name__ == '__main__':
    D = load()['D']; N = {n: max(1, round(D['anims'][n]['dur'] * f)) for n, f in CLIPS.items()}; F = {k: {n: [None] * c for n, c in N.items()} for k in LOOKS}
    with Pool(10) as p:
        w = p.map_async(wing, [(n, s) for n in PAIRS for s in 'fb'], 1); s = p.map_async(still, [(k, s) for k in LOOKS for s in ('front', 'back')], 1)
        for k, n, i, im in p.imap_unordered(shot, [(k, n, i, CLIPS[n]) for k in LOOKS for n, c in N.items() for i in range(c)], 4): F[k][n][i] = im
        J = dict(you=dict(p.map(sheet, list(F.items()), 1)), wing=dict(w.get()), bone=bones(N), back=BACK); s.get()
    json.dump(J, open('home_life.json', 'w'), separators=(',', ':')); print(os.path.getsize('home_life.json') // 1024, 'KB json')
