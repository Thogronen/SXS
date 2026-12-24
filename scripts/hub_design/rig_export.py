"""The game's character and wing rigs, cut down to what the hub shows, for rig.js to draw live in the browser. python rig_export.py
-> rig.json (bones, constraints, meshes, animations) and sprites/rg_{a,b,c}.webp, rg_w{01,03,12}.webp (parts sheets), rgs_*.webp (the same at 45%, for the home)
Replaces the frame sheets hl_you_*, hl_wing_*, pf_front/back_*, pf_wb_* on the You boards."""
import json, os, math
import numpy as np
from PIL import Image
import home_life as HL, spine, wings as W

SMALL = .45; r3 = lambda v, n=3: (lambda q: int(q) if q == int(q) else q)(round(float(v), n))
DROP = ('ZZshadow', 'buff')
OUT = {**{n: HL.short(n) for n in [*HL.CLIPS]}, 'map-idle_B_01': 'back1', 'map/idle_01': 'front1', '200-idle_01': 'staff1', '100-idle_01': 'sword1'}
HOLD = {'main': ('pWeapon_D03', 'W_jian_D/W_jian_D'), 'orb': ('sWeapon_02', 'faqiu/sWeapon_faqiu'), 'shield': ('sWeapon_dunpai', 'sWeapon_dunpai'), 'fist': ('sWeapon_quantao', 'sWeapon_quantao')}      # where weapons hang on you: bone, slot (drawing order)


def frames(fr, n=3):
    """[t, values, curve] per key; curve: 0 linear, 1 stepped, list of beziers"""
    return [[r3(t, 4), [r3(x, n) for x in v], 1 if c == 's' else 0 if c is None else [[r3(x, 4) for x in q] for q in c]] for t, v, c in fr]


def sheet(name, need, regions, tex):
    """need: path -> list of page pixel points used by meshes. Cuts each part out of the game's page, with room for mesh points outside the picture, and packs them."""
    parts = []
    for path, P in need.items():
        r = regions[path]; t = tex.get(r['page']); th, tw = t.shape[:2]; kx, ky = tw / (r['psize'][0] or tw), th / (r['psize'][1] or th)
        w, h = (r['h'], r['w']) if r['rotate'] in (90, 270) else (r['w'], r['h']); x0, y0, x1, y1 = r['x'], r['y'], r['x'] + w, r['y'] + h
        P = np.array(P); ax, ay = min(x0, math.floor(P[:, 0].min())), min(y0, math.floor(P[:, 1].min())); bx, by = max(x1, math.ceil(P[:, 0].max())), max(y1, math.ceil(P[:, 1].max()))
        im = np.zeros((round((by - ay) * ky), round((bx - ax) * kx), 4), np.float32); q = t[round(y0 * ky):round(y1 * ky), round(x0 * kx):round(x1 * kx)]; oy, ox = round((y0 - ay) * ky), round((x0 - ax) * kx); q = q[:im.shape[0] - oy, :im.shape[1] - ox]; im[oy:oy + q.shape[0], ox:ox + q.shape[1]] = q
        parts.append([path, im, ax, ay, kx, ky])
    parts.sort(key=lambda p: -p[1].shape[0]); area = sum((p[1].shape[0] + 4) * (p[1].shape[1] + 4) for p in parts); width = max(max(p[1].shape[1] for p in parts) + 4, int(area ** .5 * 1.06)); x = y = h = 0; at = {}
    for path, im, ax, ay, kx, ky in parts:
        ph, pw = im.shape[:2]
        if x + pw + 4 > width: x = 0; y += h; h = 0
        at[path] = (x + 2, y + 2, ax, ay, kx, ky); x += pw + 4; h = max(h, ph + 4)
    H = y + h; A = np.zeros((H, width, 4), np.float32)
    for path, im, *_ in parts: X, Y = at[path][:2]; A[Y:Y + im.shape[0], X:X + im.shape[1]] = im
    a = A[..., 3:4]; im = Image.fromarray((np.clip(np.concatenate([np.where(a > 0, A[..., :3] / np.maximum(a, 1e-6), 0), a], 2), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
    im.save(f'sprites/rg_{name}.webp', quality=82, alpha_quality=90, method=6)
    s = Image.fromarray((np.clip(A, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').resize((round(width * SMALL), round(H * SMALL)), Image.LANCZOS); B = np.asarray(s, np.float32) / 255; a = B[..., 3:4]
    Image.fromarray((np.clip(np.concatenate([np.where(a > 0, B[..., :3] / np.maximum(a, 1e-6), 0), a], 2), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(f'sprites/rgs_{name}.webp', quality=84, alpha_quality=90, method=6)
    print(name, im.size, len(parts), 'parts', os.path.getsize(f'sprites/rg_{name}.webp') // 1024, 'KB,', os.path.getsize(f'sprites/rgs_{name}.webp') // 1024, 'KB small', flush=True)
    return lambda path, X, Y: ((at[path][0] + (X - at[path][2]) * at[path][4]) / width, (at[path][1] + (Y - at[path][3]) * at[path][5]) / H)


def rig(D, regions, tex, looks, anims, sheets, keep=(), room=()):
    """looks: name -> skin list (later wins); sheets: sheet name -> the looks that share it; keep: bones asked for by name"""
    S = {s['name']: s for s in D['skins']}; names = {}
    for si, s in enumerate(D['slots']):
        names[si] = {s['att']} | {n for a in anims.values() for _, n in a['slots'].get(si, {}).get('att', [])}
    M, need, bones = {}, {k: {} for k in sheets}, {next(i for i, b in enumerate(D['bones']) if b['name'] == k) for k in keep}
    for sh, ls in sheets.items():
        for l in ls:
            sk = [S[n] for n in looks[l]]
            for si, s in enumerate(D['slots']):
                if any(d in s['name'] for d in DROP): continue
                for n in names[si]:
                    if not n: continue
                    _, a = spine.resolve(D, sk, si, n)
                    if not a or a['t'] not in ('region', 'mesh', 'linked') or any(d in a['path'] for d in DROP) or a['path'] not in regions: continue
                    r = regions[a['path']]
                    if tex.get(r['page']) is None: continue
                    m = a; msi = si
                    while m['t'] == 'linked': m = D['skins'][m['skin']]['a'][(si, m['parent'])]
                    if a['t'] == 'region':      # only the part of the picture that is not empty
                        u0, u1 = r['offx'] / r['ow'], (r['offx'] + r['w']) / r['ow']; v0, v1 = (r['oh'] - r['offy'] - r['h']) / r['oh'], (r['oh'] - r['offy']) / r['oh']; cs, sn = math.cos(math.radians(a['rot'])), math.sin(math.radians(a['rot'])); uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; V = []
                        for u, v in uv: lx, ly = (u - .5) * a['w'] * a['sx'], (.5 - v) * a['h'] * a['sy']; V += [a['x'] + lx * cs - ly * sn, a['y'] + lx * sn + ly * cs]
                        B, tri = None, [0, 1, 2, 0, 2, 3]
                    else: V, B, tri, uv = m['verts'], m['bones'], m['tri'], list(zip(m['uvs'][::2], m['uvs'][1::2]))
                    px = [spine.page_uv(r, u, v) for u, v in uv]; need[sh].setdefault(a['path'], []).extend(px); bones.add(s['bone'])
                    if B is not None:
                        i = 0
                        while i < len(B): k = B[i]; bones.update(B[i + 1:i + 1 + k]); i += 1 + k
                    M[(l, si, n)] = (sh, a['path'], V, B, tri, px, a['color'])
    # bones: everything a mesh hangs on, what moves it by constraint, and all their parents
    cons = [('ik', k, c) for k, c in enumerate(D['ik'])] + [('tr', k, c) for k, c in enumerate(D['tr'])]; used = set()
    def up():
        for b in list(bones):
            while b >= 0: bones.add(b); b = D['bones'][b]['parent']
    up()
    for _ in range(4):
        for kind, k, c in cons:
            live = c['mix'] or any(k in a['ik'] for a in anims.values()) if kind == 'ik' else any(c[q] for q in ('mrot', 'mx', 'my')) or any(k in a.get('tr', {}) for a in anims.values())
            if (kind, k) not in used and live and not c['req'] and bones & set(c['bones']): used.add((kind, k)); bones.update([*c['bones'], c['target']]); up()
    bl = sorted(bones); bi = {b: i for i, b in enumerate(bl)}; sl = sorted({k[1] for k in M} | {i for i, s in enumerate(D['slots']) if s['name'] in room}); si_ = {s: i for i, s in enumerate(sl)}
    put = {k: sheet(k, need[k], regions, tex) for k in sheets}; mesh, mi = [], {}; sees = {l: {} for l in looks}
    for (l, si, n), (sh, path, V, B, tri, px, col) in M.items():
        key = (sh, si, path, id(V) if B is not None or len(tri) > 6 else tuple(V))
        if key not in mi:
            uv = [round(q, 5) for X, Y in px for q in put[sh](path, X, Y)]; mi[key] = len(mesh)
            if B is None: vv, bb = [r3(v, 2) for v in V], 0
            else:
                bb, i = [], 0
                while i < len(B): k = B[i]; bb += [k, *[bi[b] for b in B[i + 1:i + 1 + k]]]; i += 1 + k
                vv = [r3(v, 4 if j % 3 == 2 else 2) for j, v in enumerate(V)]
            mesh.append([vv, bb, tri, uv, [r3(c) for c in col] if any(c != 1 for c in col) else 0])
        sees[l].setdefault(si_[si], {})[n] = mi[key]
    A = {}
    for nm, a in anims.items():
        o = {'d': r3(a['dur'], 4), 'b': {bi[b]: {k: frames(f, 4 if k[:2] == 'sc' else 3) for k, f in g.items()} for b, g in a['bones'].items() if b in bi}, 's': {}, 'i': {str([x for x in range(len(D['ik']))].index(k)): frames(f) for k, f in a['ik'].items() if ('ik', k) in used}, 'r': {str(k): frames([(t, v[:3], c[:3] if isinstance(c, list) else c) for t, v, c in f]) for k, f in a.get('tr', {}).items() if ('tr', k) in used}, 'o': [[r3(t, 4), [si_[s] for s in od if s in si_] if od else 0] for t, od in a['order']]}
        for s, g in a['slots'].items():
            if s in si_: o['s'][si_[s]] = {k: [[r3(t, 4), n] for t, n in f] if k == 'att' else frames(f) for k, f in g.items() if k in ('att', 'rgba', 'rgb', 'alpha')}
        A[OUT.get(nm, nm)] = o
    J = dict(b=[[bi.get(b['parent'], -1), *[r3(b[k], 4) for k in ('rot', 'x', 'y', 'sx', 'sy', 'shx', 'shy')], b['inherit'], r3(b['len'], 3)] for b in (D['bones'][i] for i in bl)],
             c=[(dict(k='ik', n=k, b=[bi[x] for x in c['bones']], t=bi[c['target']], m=c['mix'], d=c['bend']) if kind == 'ik' else dict(k='tr', n=k, b=[bi[x] for x in c['bones'] if x in bi], t=bi[c['target']], l=c['local'], r=c['relative'], **{q: r3(c[q], 4) for q in ('orot', 'ox', 'oy', 'mrot', 'mx', 'my')})) for kind, k, c in sorted((x for x in cons if (x[0], x[1]) in used), key=lambda x: x[2]['order'])],
             s=[[bi[D['slots'][s]['bone']], D['slots'][s]['att'], D['slots'][s]['blend'], 0 if all(c == 1 for c in D['slots'][s]['color']) else [r3(c) for c in D['slots'][s]['color']]] for s in sl], m=mesh, l=sees, a=A, at={k: bi[next(i for i, b in enumerate(D['bones']) if b['name'] == k)] for k in keep}, sat={D['slots'][s]['name']: i for i, s in enumerate(sl) if D['slots'][s]['name'] in room})
    print(len(bl), 'bones,', len(sl), 'slots,', len(mesh), 'meshes,', len(J['c']), 'constraints'); return J


def main():
    L = HL.load(); D = L['D']; BK = [f'backDecoration_0{i}' for i in (1, 2, 3)]
    looks = {}
    for k in HL.LOOKS: looks[k] = ['default', *[s for s in HL.look(k, '') if s != 'map_01'], 'map_01']; looks[k + 'z'] = ['default', *[s for s in HL.look(k, 'home-sleep_01') if s != 'map_01'], 'map_01']
    # props (book, ladle, broom) come with the skin map_01 and show only in the clips that use them; the still figure leaves them out
    for k in HL.LOOKS: looks[k + 'p'] = [s for s in looks[k] if s != 'map_01']
    you = rig(D, L['R'], L['X'], looks, {n: D['anims'][n] for n in OUT}, {k: [k, k + 'z', k + 'p'] for k in HL.LOOKS}, BK + [b for b, _ in HOLD.values()], [s for _, s in HOLD.values()])
    r = W.rig(); P = {n[-2:]: [n] for n in HL.PAIRS}; OUT.update(loop_A='f', loop_B='b')
    wing = rig(r['D'], r['R'], r['X'], P, {n: r['D']['anims'][n] for n in ('loop_A', 'loop_B')}, {'w' + k: [k] for k in P} if False else {k: [k] for k in P})
    for k in P:
        for a in ('rg_', 'rgs_'): os.replace(f'sprites/{a}{k}.webp', f'sprites/{a}w{k}.webp')
    wing['hang'] = {n[-2:]: [W.at(n)[0], W.at(n)[1], *W.at(n)[2]] for n in HL.PAIRS}
    J = dict(you=you, wing=wing, back=[*HL.BACK, 'back1'], bare=['front1', 'back1', 'staff1', 'sword1'], hold={k: [you['at'][b], you['sat'][s]] for k, (b, s) in HOLD.items()}, wp=json.load(open('weapons.json'))); json.dump(J, open('rig.json', 'w'), separators=(',', ':')); print('rig.json', os.path.getsize('rig.json') // 1024, 'KB: rig', len(json.dumps(you)) // 1024, 'wings', len(json.dumps(wing)) // 1024)


if __name__ == '__main__': main()
