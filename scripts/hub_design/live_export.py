"""Every wearable as a live part of the game's own character rig, so any mix can be drawn moving, male and female. python live_export.py   (about a minute)
-> sprites/live/<m|f>/core.json   bones every body has, constraints, draw order, the movements
   sprites/live/<m|f>/<skin>.json one piece: its meshes, the bones only it needs (with their movement) and its parts picture
   sprites/live/wing/<NN>.json    one pair of wings, a rig of its own;  live_ids.json: wardrobe id -> skin
dress.js puts pieces together in the browser. Bones and slots keep the game's own numbers, so pieces from different files fit."""
import base64, io, json, math, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image
import charlib, chardraw as C, spine, home_life as HL, wings as W
from rig_export import frames, r3, HOLD, DROP
CLIPS = {**{n: HL.short(n) for n in HL.CLIPS}, 'map-idle_B_01': 'back1', 'map/idle_01': 'front1', '200-idle_01': 'staff1', '100-idle_01': 'sword1'}
ALWAYS = ('default', 'map_01'); BED = {'m': ['body_0_M_010', 'headOrnament_2_G_006'], 'f': ['body_0_F_010', 'headOrnament_2_G_006']}; OUT = 'sprites/live'; _ = {}

def load(g):
    if g in _: return _[g]
    n = 'male' if g == 'm' else 'female'; G = n.capitalize(); last = []; old = spine.In
    class In(old):
        def __init__(s, b): super().__init__(b); last.append(s)
    T = charlib.texts(f'model_{n}_1.bundle'); spine.In = In; D = spine.read(T[f'character_{G}_1.skel'], want=('map/idle_01', 'home/idle_01', 'home/walk_01')); st = last[0].strings; spine.In = old
    for k, o in charlib.load(charlib.P + f'model_{n}_1_splitanimations.bundle').container.items():
        c = k.split('/')[-1][:-6]
        if c in CLIPS: s = o.read().m_Script; p = old(s.encode('utf-8', 'surrogateescape') if isinstance(s, str) else bytes(s)); p.strings = st; p.s(); D['anims'][c] = spine.animation(p, D)
    for c in ('idle_01', 'walk_01'): D['anims'].setdefault('home-' + c, D['anims']['home/' + c])
    D['anims'] = {c: D['anims'][c] for c in CLIPS}; X = charlib.Textures(); X.index(n); _[g] = (D, spine.atlas(T[f'character_{G}_1.atlas'].decode('utf-8-sig')), X, *core(D)); return _[g]

def up(D, B):
    for b in list(B):
        while b >= 0: B.add(b); b = D['bones'][b]['parent']
    return B
def core(D):
    """bones on every body: what constraints, weapons and wings hang on, and what the bare rig draws"""
    A = D['anims']; cons = []
    for kind, L in (('ik', D['ik']), ('tr', D['tr'])):
        for k, c in enumerate(L):
            if not c['req'] and (c['mix'] or any(k in a['ik'] for a in A.values()) if kind == 'ik' else any(c[q] for q in ('mrot', 'mx', 'my')) or any(k in a.get('tr', {}) for a in A.values())): cons.append((kind, k, c))
    at = {b['name']: i for i, b in enumerate(D['bones'])}; B = {at[b] for b, _s in HOLD.values()} | {at[f'backDecoration_0{i}'] for i in (1, 2, 3)}
    for _k, _n, c in cons: B |= {*c['bones'], c['target']}
    S = {s['name']: s for s in D['skins']}
    for n in ALWAYS: B |= {b for m in meshes(D, S[n], None)[0] for b in m['bones']}
    names = {si: {s['att']} | {n for a in A.values() for _t, n in a['slots'].get(si, {}).get('att', [])} for si, s in enumerate(D['slots'])}
    return up(D, B), cons, at, names

def meshes(D, skin, names):
    out = []; dup = {}
    for (si, n), a0 in skin['a'].items():
        s = D['slots'][si]
        if any(d in s['name'] for d in DROP) or names is not None and n not in names[si]: continue
        a = a0; m = a
        if a['t'] not in ('region', 'mesh', 'linked') or any(d in a['path'] for d in DROP): continue
        while m['t'] == 'linked': m = D['skins'][m['skin']]['a'][(si, m['parent'])]
        bones = {s['bone']}
        if a['t'] != 'region' and m['bones'] is not None:
            i = 0
            while i < len(m['bones']): k = m['bones'][i]; bones.update(m['bones'][i + 1:i + 1 + k]); i += 1 + k
        out.append(dict(si=si, n=n, a=a, m=m, bones=bones))
    return out, dup

def pack(L, R, X):
    """the parts a piece uses, cut from the game's pages with room for mesh points outside the picture, in one small sheet"""
    need = {}
    for q in L:
        a, m, r = q['a'], q['m'], R[q['a']['path']]
        if a['t'] == 'region':
            u0, u1 = r['offx'] / r['ow'], (r['offx'] + r['w']) / r['ow']; v0, v1 = (r['oh'] - r['offy'] - r['h']) / r['oh'], (r['oh'] - r['offy']) / r['oh']; cs, sn = math.cos(math.radians(a['rot'])), math.sin(math.radians(a['rot'])); uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; V = []
            for u, v in uv: lx, ly = (u - .5) * a['w'] * a['sx'], (.5 - v) * a['h'] * a['sy']; V += [a['x'] + lx * cs - ly * sn, a['y'] + lx * sn + ly * cs]
            q['V'], q['B'], q['T'] = V, None, [0, 1, 2, 0, 2, 3]
        else: q['V'], q['B'], q['T'], uv = m['verts'], m['bones'], m['tri'], list(zip(m['uvs'][::2], m['uvs'][1::2]))
        q['px'] = [spine.page_uv(r, u, v) for u, v in uv]; need.setdefault(a['path'], []).extend(q['px'])
    parts = []
    for path, P in need.items():
        r = R[path]; t = X.get(r['page']); th, tw = t.shape[:2]; kx, ky = tw / (r['psize'][0] or tw), th / (r['psize'][1] or th); w, h = (r['h'], r['w']) if r['rotate'] in (90, 270) else (r['w'], r['h']); x0, y0, x1, y1 = r['x'], r['y'], r['x'] + w, r['y'] + h
        P = np.array(P); ax, ay = min(x0, math.floor(P[:, 0].min())), min(y0, math.floor(P[:, 1].min())); bx, by = max(x1, math.ceil(P[:, 0].max())), max(y1, math.ceil(P[:, 1].max()))
        im = np.zeros((round((by - ay) * ky), round((bx - ax) * kx), 4), np.float32); c = t[round(y0 * ky):round(y1 * ky), round(x0 * kx):round(x1 * kx)]; oy, ox = round((y0 - ay) * ky), round((x0 - ax) * kx); c = c[:im.shape[0] - oy, :im.shape[1] - ox]; im[oy:oy + c.shape[0], ox:ox + c.shape[1]] = c; parts.append([path, im, ax, ay, kx, ky])
    parts.sort(key=lambda p: -p[1].shape[0]); area = sum((p[1].shape[0] + 4) * (p[1].shape[1] + 4) for p in parts); width = max(max(p[1].shape[1] for p in parts) + 4, int(area ** .5 * 1.06)); x = y = h = 0; at = {}
    for path, im, ax, ay, kx, ky in parts:
        ph, pw = im.shape[:2]
        if x + pw + 4 > width: x = 0; y += h; h = 0
        at[path] = (x + 2, y + 2, ax, ay, kx, ky); x += pw + 4; h = max(h, ph + 4)
    A = np.zeros((y + h, width, 4), np.float32)
    for path, im, *_r in parts: X0, Y0 = at[path][:2]; A[Y0:Y0 + im.shape[0], X0:X0 + im.shape[1]] = im
    a = A[..., 3:4]; im = Image.fromarray((np.clip(np.concatenate([np.where(a > 0, A[..., :3] / np.maximum(a, 1e-6), 0), a], 2), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA'); f = io.BytesIO(); im.save(f, 'WEBP', quality=82, alpha_quality=90, method=5)
    return im.size, 'data:image/webp;base64,' + base64.b64encode(f.getvalue()).decode(), lambda p, X, Y: (at[p][0] + (X - at[p][2]) * at[p][4], at[p][1] + (Y - at[p][3]) * at[p][5])

bone = lambda b: [b['parent'], *[r3(b[k], 4) for k in ('rot', 'x', 'y', 'sx', 'sy', 'shx', 'shy')], b['inherit'], r3(b['len'], 3)]
moves = lambda D, B, clips: {clips[n]: o for n, a in D['anims'].items() if n in clips for o in [{b: {k: frames(f, 4 if k[:2] == 'sc' else 3) for k, f in t.items()} for b, t in a['bones'].items() if b in B}] if o}
def piece(D, R, X, skin, names, CB, clips):
    L = [q for q in meshes(D, skin, names)[0] if q['a']['path'] in R and X.get(R[q['a']['path']]['page']) is not None]
    if not L: return None
    size, pic, put = pack(L, R, X); M, mi, sees = [], {}, {}
    for q in L:
        a = q['a']; key = (q['si'], a['path'], id(q['V']) if q['B'] is not None or len(q['T']) > 6 else tuple(q['V']))
        if key not in mi:
            mi[key] = len(M); M.append([[r3(v, 4 if q['B'] is not None and j % 3 == 2 else 2) for j, v in enumerate(q['V'])], q['B'] or 0, list(q['T']), [round(c, 1) for P in q['px'] for c in put(a['path'], *P)], [r3(c) for c in a['color']] if any(c != 1 for c in a['color']) else 0])
        sees.setdefault(q['si'], {})[q['n']] = mi[key]
    B = up(D, {b for q in L for b in q['bones']}) - CB
    return dict(b={b: bone(D['bones'][b]) for b in sorted(B)}, a=moves(D, B, clips), m=M, l=sees, z=size, pic=pic)
def save(f, J): os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(J, open(f, 'w'), separators=(',', ':')); return os.path.getsize(f)

def one(job):
    g, n = job; D, R, X, CB, _c, _a, names = load(g); S = next((s for s in D['skins'] if s['name'] == n), None); J = S and piece(D, R, X, S, names, CB, CLIPS); return g, n, save(f'{OUT}/{g}/{n}.json', J) if J else 0, len(J['b']) if J else 0
def body(g):
    D, R, X, CB, cons, at, names = load(g); a = {}
    for n, A in D['anims'].items():
        a[CLIPS[n]] = dict(d=r3(A['dur'], 4), b=moves(D, CB, CLIPS).get(CLIPS[n], {}) if False else {b: {k: frames(f, 4 if k[:2] == 'sc' else 3) for k, f in t.items()} for b, t in A['bones'].items() if b in CB}, s={s: {k: [[r3(t, 4), v] for t, v in f] if k == 'att' else frames(f) for k, f in q.items() if k in ('att', 'rgba', 'rgb', 'alpha')} for s, q in A['slots'].items()},
            i={str(k): frames(f) for k, f in A['ik'].items()}, r={str(k): frames([(t, v[:3], c[:3] if isinstance(c, list) else c) for t, v, c in f]) for k, f in A.get('tr', {}).items()}, o=[[r3(t, 4), od or 0] for t, od in A['order']])
    J = dict(b={b: bone(D['bones'][b]) for b in sorted(CB)}, c=[dict(k='ik', n=k, b=c['bones'], t=c['target'], m=c['mix'], d=c['bend']) if kind == 'ik' else dict(k='tr', n=k, b=c['bones'], t=c['target'], l=c['local'], r=c['relative'], **{q: r3(c[q], 4) for q in ('orot', 'ox', 'oy', 'mrot', 'mx', 'my')}) for kind, k, c in sorted(cons, key=lambda x: x[2]['order'])],
             s=[[s['bone'], s['att'], s['blend'], 0 if all(c == 1 for c in s['color']) else [r3(c) for c in s['color']]] for s in D['slots']], a=a, at={b: at[b] for b in [f'backDecoration_0{i}' for i in (1, 2, 3)] + [b for b, _s in HOLD.values()]}, hold={k: [at[b], next(i for i, q in enumerate(D['slots']) if q['name'] == s)] for k, (b, s) in HOLD.items()}, bed=BED[g])
    J['b'] = {**J['b'], **{s[0]: bone(D['bones'][s[0]]) for s in J['s'] if False}}
    df = sum(len(A['deform']) for A in D['anims'].values()); return g, save(f'{OUT}/{g}/core.json', J), len(CB), len(cons), df
def pair(n):
    r = W.rig(); D = dict(r['D']); clips = {'loop_A': 'f', 'loop_B': 'b'}; D['anims'] = {k: D['anims'][k] for k in clips}; names = {si: {s['att']} | {q for a in D['anims'].values() for _t, q in a['slots'].get(si, {}).get('att', [])} for si, s in enumerate(D['slots'])}
    J = piece(D, r['R'], r['X'], r['S'][n], names, set(), clips); k, z, (ox, oy) = W.at(n); J['hang'] = [k, z, ox, oy]; J['s'] = [[s['bone'], s['att'], s['blend'], 0 if all(c == 1 for c in s['color']) else [r3(c) for c in s['color']]] for s in D['slots']]
    J['x'] = {clips[c]: dict(d=r3(a['dur'], 4), s={s: {k: [[r3(t, 4), v] for t, v in f] if k == 'att' else frames(f) for k, f in q.items() if k in ('att', 'rgba', 'rgb', 'alpha')} for s, q in a['slots'].items()}, o=[[r3(t, 4), od or 0] for t, od in a['order']]) for c, a in D['anims'].items()}; J['cons'] = len(D['ik']) + len(D['tr']); return n, save(f'{OUT}/wing/{n[-2:]}.json', J), len(J['b']), J['cons']

if __name__ == '__main__':
    import wardrobe_data as WD
    P = WD.rows(); ids = {g: {str(x['id']): x['sk'] for x in P[g]} for g in 'mf'}; json.dump(ids, open('live_ids.json', 'w'), separators=(',', ':'))
    jobs = [(g, n) for g in 'mf' for n in dict.fromkeys([*ALWAYS, *BED[g], *ids[g].values()]) if not n.startswith('backDecoration')]; w = sorted({n for g in 'mf' for n in ids[g].values() if n.startswith('backDecoration')}); tot = 0; none = []; big = []
    with Pool(6) as p:
        a, b = p.map_async(body, 'mf', 1), p.map_async(pair, w, 1)
        for g, n, z, nb in p.imap_unordered(one, jobs, 6):
            tot += z; big.append((z // 1024, g, n, nb)); z or none.append((g, n))
        print('core (size, bones, constraints, bending)', a.get()); print('wings', b.get())
    big.sort(reverse=True); print(len(jobs), 'pieces', tot // 1024, 'KB; biggest', big[:4], 'middle', big[len(big) // 2], 'nothing to draw', none[:8], len(none))
