"""Read the game's Spine 4.2 binary skeleton, pose it and draw frames. Ported from the decompiled reader
(M88SpineCopy.SkeletonBinary). Physics and path constraints are read but not applied."""
import math, struct, re
import numpy as np
from PIL import Image


class In:
    def __init__(s, b): s.b, s.i = b, 0; s.strings = []
    def u(s):
        v = s.b[s.i]; s.i += 1; return v
    def sb(s):
        v = s.u(); return v - 256 if v > 127 else v
    def bool(s): return s.u() != 0
    def f(s):
        v = struct.unpack_from('>f', s.b, s.i)[0]; s.i += 4; return v
    def i4(s):
        v = struct.unpack_from('>i', s.b, s.i)[0]; s.i += 4; return v
    def v(s, pos=True):
        r = sh = 0
        while True:
            x = s.u(); r |= (x & 0x7f) << sh; sh += 7
            if not x & 0x80 or sh > 28: break
        return r if pos else (r >> 1) ^ -(r & 1)
    def s(s_):
        n = s_.v()
        if n == 0: return None
        v = s_.b[s_.i:s_.i + n - 1].decode('utf-8'); s_.i += n - 1; return v
    def ref(s):
        n = s.v(); return s.strings[n - 1] if n else None
    def floats(s, n): return [s.f() for _ in range(n)]


def rgba(v):
    v &= 0xffffffff
    return ((v >> 24) / 255, ((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255)


def verts(p, weighted):
    n = p.v()
    if not weighted: return n * 2, p.floats(n * 2), None
    V, B = [], []
    for _ in range(n):
        c = p.v(); B.append(c)
        for _ in range(c):
            B.append(p.v()); V += [p.f(), p.f(), p.f()]
    return n * 2, V, B


def attachment(p, name, ness):
    fl = p.u(); nm = p.ref() if fl & 8 else name; t = fl & 7
    def seq(): return (p.v(), p.v(), p.v(), p.v())
    if t == 0:
        path = p.ref() if fl & 16 else None; col = p.i4() if fl & 32 else -1
        if fl & 64: seq()
        rot = p.f() if fl & 128 else 0.0
        x, y, sx, sy, w, h = p.floats(6)
        return dict(t='region', name=nm, path=path or nm, color=rgba(col), rot=rot, x=x, y=y, sx=sx, sy=sy, w=w, h=h)
    if t == 1:
        verts(p, fl & 16); ness and p.i4(); return dict(t='box', name=nm)
    if t == 2:
        path = p.ref() if fl & 16 else nm; col = p.i4() if fl & 32 else -1
        if fl & 64: seq()
        hull = p.v(); n, V, B = verts(p, fl & 128)
        uvs = p.floats(n); tri = [p.v() for _ in range((n - hull - 2) * 3)]
        if ness:
            [p.v() for _ in range(p.v())]; p.f(); p.f()
        return dict(t='mesh', name=nm, path=path, color=rgba(col), verts=V, bones=B, uvs=uvs, tri=tri)
    if t == 3:
        path = p.ref() if fl & 16 else nm; col = p.i4() if fl & 32 else -1
        if fl & 64: seq()
        inherit = bool(fl & 128); skin = p.v(); parent = p.ref()
        if ness: p.f(); p.f()
        return dict(t='linked', name=nm, path=path, color=rgba(col), skin=skin, parent=parent, inherit=inherit)
    if t == 4:
        n, V, B = verts(p, fl & 64); p.floats(n // 6); ness and p.i4(); return dict(t='path', name=nm)
    if t == 5:
        p.floats(3); ness and p.i4(); return dict(t='point', name=nm)
    p.v(); verts(p, fl & 16); ness and p.i4(); return dict(t='clip', name=nm)


def skin(p, default, ness):
    if default:
        slots = p.v()
        if not slots: return None
        sk = dict(name='default', a={}, bones=[], cons=[])
    else:
        sk = dict(name=p.s(), a={}, bones=[], cons=[])
        ness and p.i4()
        sk['bones'] = [p.v() for _ in range(p.v())]
        for kind in ('ik', 'tr', 'path', 'phys'):
            sk['cons'] += [(kind, p.v()) for _ in range(p.v())]
        slots = p.v()
    for _ in range(slots):
        si = p.v()
        for _ in range(p.v()):
            name = p.ref(); sk['a'][(si, name)] = attachment(p, name, ness)
    return sk


def bezier(p, curves, nvals):
    curves.append([p.floats(4) for _ in range(nvals)])


def curve_tl(p, n, nvals):
    """CurveTimeline1/2: frames [(time, vals, curve)], curve None=linear, 's'=stepped, list=bezier per value."""
    frames = []
    t = p.f(); vals = p.floats(nvals)
    for i in range(n):
        if i == n - 1:
            frames.append((t, vals, None)); break
        t2 = p.f(); v2 = p.floats(nvals); c = p.u(); cur = None
        if c == 1: cur = 's'
        elif c == 2: cur = [p.floats(4) for _ in range(nvals)]
        frames.append((t, vals, cur)); t, vals = t2, v2
    return frames


def animation(p, data):
    A = dict(bones={}, slots={}, ik={}, deform={}, order=[])
    p.v()
    for _ in range(p.v()):  # slot timelines
        si = p.v()
        for _ in range(p.v()):
            t = p.u(); n = p.v()
            if t == 0:
                A['slots'].setdefault(si, {})['att'] = [(p.f(), p.ref()) for _ in range(n)]
                continue
            p.v()  # bezier count
            size = {1: 4, 2: 3, 3: 7, 4: 6, 5: 1}[t]
            tm = p.f(); col = [p.u() / 255 for _ in range(size)]; fr = []
            for i in range(n):
                if i == n - 1:
                    fr.append((tm, col, None)); break
                t2 = p.f(); c2 = [p.u() / 255 for _ in range(size)]; c = p.u(); cur = None
                if c == 1: cur = 's'
                elif c == 2: cur = [p.floats(4) for _ in range(size)]
                fr.append((tm, col, cur)); tm, col = t2, c2
            A['slots'].setdefault(si, {})[{1: 'rgba', 2: 'rgb', 3: 'rgba2', 4: 'rgb2', 5: 'alpha'}[t]] = fr
    for _ in range(p.v()):  # bone timelines
        bi = p.v()
        for _ in range(p.v()):
            t = p.u(); n = p.v()
            if t == 10:
                [(p.f(), p.u()) for _ in range(n)]; continue
            p.v()
            key = ['rot', 'tr', 'trx', 'try', 'sc', 'scx', 'scy', 'sh', 'shx', 'shy'][t]
            A['bones'].setdefault(bi, {})[key] = curve_tl(p, n, 2 if key in ('tr', 'sc', 'sh') else 1)
    for _ in range(p.v()):  # ik
        ci = p.v(); n = p.v(); p.v()
        def frame():
            fl = p.u(); t = p.f()
            mix = (p.f() if fl & 2 else 1.0) if fl & 1 else 0.0
            soft = p.f() if fl & 4 else 0.0
            return fl, t, mix, soft
        fl, t, mix, soft = frame(); fr = []
        for i in range(n):
            bend = 1 if fl & 8 else -1
            if i == n - 1:
                fr.append((t, [mix, soft, bend], None)); break
            fl2, t2, mix2, soft2 = frame(); cur = None
            if fl2 & 64: cur = 's'
            elif fl2 & 128: cur = [p.floats(4), p.floats(4)] + [[0, 0, 0, 0]]
            fr.append((t, [mix, soft, bend], cur)); fl, t, mix, soft = fl2, t2, mix2, soft2
        A['ik'][ci] = fr
    for _ in range(p.v()):  # transform
        ci = p.v(); n = p.v(); p.v(); A.setdefault('tr', {})[ci] = curve_tl(p, n, 6)   # mix: rotate, x, y, scale x, scale y, shear
    for _ in range(p.v()):  # path
        ci = p.v()
        for _ in range(p.v()):
            t = p.u(); n = p.v(); p.v(); curve_tl(p, n, 3 if t == 2 else 1)
    for _ in range(p.v()):  # physics
        p.v()
        for _ in range(p.v()):
            t = p.u(); n = p.v()
            if t == 8:
                p.floats(n); continue
            p.v(); curve_tl(p, n, 1)
    for _ in range(p.v()):  # attachment timelines
        sk = data['skins'][p.v()]
        for _ in range(p.v()):
            si = p.v()
            for _ in range(p.v()):
                name = p.ref(); att = sk['a'][(si, name)]
                t = p.u(); n = p.v()
                if t == 1:
                    [(p.f(), p.i4(), p.f()) for _ in range(n)]; continue
                p.v()
                base = att
                while base['t'] == 'linked': base = data['skins'][base['skin']]['a'][(si, base['parent'])]
                weighted = base['bones'] is not None
                length = len(base['verts']) // 3 * 2 if weighted else len(base['verts'])
                tm = p.f(); fr = []
                for i in range(n):
                    end = p.v(); d = np.zeros(length)
                    if end:
                        start = p.v(); d[start:start + end] = p.floats(end)
                    if i == n - 1:
                        fr.append((tm, d, None)); break
                    t2 = p.f(); c = p.u(); cur = None
                    if c == 1: cur = 's'
                    elif c == 2: cur = [p.floats(4)]
                    fr.append((tm, d, cur)); tm = t2
                A['deform'][(sk['name'], si, name)] = fr
    for _ in range(p.v()):  # draw order
        t = p.f(); cnt = p.v(); nslots = len(data['slots'])
        order = [-1] * nslots; unchanged = []; orig = 0
        for _ in range(cnt):
            si = p.v()
            while orig != si:
                unchanged.append(orig); orig += 1
            off = p.v(False) if False else p.v()
            off = off - (1 << 32) if off >= 1 << 31 else off
            order[orig + off] = orig; orig += 1
        while orig < nslots:
            unchanged.append(orig); orig += 1
        for i in range(nslots - 1, -1, -1):
            if order[i] == -1: order[i] = unchanged.pop()
        A['order'].append((t, order if cnt else None))
    for _ in range(p.v()):  # events
        p.f(); e = data['events'][p.v()]; p.v(False); p.f(); p.s()
        if e['audio']: p.f(); p.f()
    dur = 0
    for g in A['bones'].values():
        for fr in g.values(): dur = max(dur, fr[-1][0])
    for g in A['slots'].values():
        for fr in g.values(): dur = max(dur, fr[-1][0])
    for fr in list(A['deform'].values()) + list(A['ik'].values()): dur = max(dur, fr[-1][0])
    A['dur'] = dur
    return A


def read(b, want=()):
    """want: names of the animations to keep; reading stops after the last one."""
    p = In(b); p.i4(); p.i4()
    data = dict(version=p.s()); p.floats(4); p.f()
    ness = p.bool()
    if ness:
        p.f(); p.s(); p.s()
    p.strings = [p.s() for _ in range(p.v())]
    bones = []
    for i in range(p.v()):
        nm = p.s(); parent = p.v() if i else -1
        rot, x, y, sx, sy, shx, shy, ln = p.floats(8)
        inherit = p.v(); req = p.bool()
        if ness: p.i4(); p.s(); p.bool()
        bones.append(dict(name=nm, parent=parent, rot=rot, x=x, y=y, sx=sx, sy=sy, shx=shx, shy=shy, len=ln, inherit=inherit, req=req))
    slots = []
    for i in range(p.v()):
        nm = p.s(); bi = p.v(); col = p.i4(); dark = p.i4(); att = p.ref(); blend = p.v()
        ness and p.bool()
        slots.append(dict(name=nm, bone=bi, color=rgba(col), att=att, blend=blend))
    data.update(bones=bones, slots=slots)
    iks = []
    for _ in range(p.v()):
        c = dict(name=p.s(), order=p.v()); c['bones'] = [p.v() for _ in range(p.v())]; c['target'] = p.v(); fl = p.u()
        c.update(req=bool(fl & 1), bend=1 if fl & 2 else -1, compress=bool(fl & 4), stretch=bool(fl & 8), uniform=bool(fl & 16),
                 mix=(p.f() if fl & 64 else 1.0) if fl & 32 else 0.0, soft=p.f() if fl & 128 else 0.0)
        iks.append(c)
    trs = []
    for _ in range(p.v()):
        c = dict(name=p.s(), order=p.v()); c['bones'] = [p.v() for _ in range(p.v())]; c['target'] = p.v(); fl = p.u()
        c.update(req=bool(fl & 1), local=bool(fl & 2), relative=bool(fl & 4))
        for bit, k in ((8, 'orot'), (16, 'ox'), (32, 'oy'), (64, 'osx'), (128, 'osy')): c[k] = p.f() if fl & bit else 0.0
        fl = p.u()
        for bit, k in ((1, 'oshy'), (2, 'mrot'), (4, 'mx'), (8, 'my'), (16, 'msx'), (32, 'msy'), (64, 'mshy')): c[k] = p.f() if fl & bit else 0.0
        trs.append(c)
    for _ in range(p.v()):  # path
        p.s(); p.v(); p.bool(); [p.v() for _ in range(p.v())]; p.v(); fl = p.u()
        if fl & 128: p.f()
        p.floats(5)
    for _ in range(p.v()):  # physics
        p.s(); p.v(); p.v(); fl = p.u()
        for bit in (2, 4, 8, 16, 32, 64):
            if fl & bit: p.f()
        p.u(); p.floats(3)
        if fl & 128: p.f()
        p.floats(2); fl = p.u()
        if fl & 128: p.f()
    data.update(ik=iks, tr=trs)
    d = skin(p, True, ness)
    skins = [d] if d else []
    for _ in range(p.v()): skins.append(skin(p, False, ness))
    data['skins'] = skins
    events = []
    for _ in range(p.v()):
        nm = p.s(); p.v(False); p.f(); p.s(); audio = p.s()
        if audio is not None: p.f(); p.f()
        events.append(dict(name=nm, audio=audio))
    data['events'] = events
    anims = {}; names = []
    for _ in range(p.v()):
        nm = p.s(); names.append(nm); a = animation(p, data)
        if not want or nm.strip() in want:
            anims[nm.strip()] = a
            if want and len(anims) == len(want): break
    data.update(anims=anims, anim_names=names)
    return data


# ---------------- atlas ----------------
def atlas(text):
    regions = {}; page = None
    lines = text.lstrip('﻿').replace('\r', '').split('\n')
    i = 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            page = None; i += 1; continue
        if page is None:
            page = ln.strip(); i += 1
            info = {}
            while i < len(lines) and ':' in lines[i] and lines[i].split(':')[0].strip() in ('size', 'filter', 'repeat', 'pma', 'format', 'scale'):
                k, v = lines[i].split(':', 1); info[k.strip()] = v.strip(); i += 1
            psize = tuple(int(float(v)) for v in info.get('size', '0,0').split(','))
            pma = info.get('pma') == 'true'
            continue
        name = ln.strip(); i += 1
        r = dict(page=page[:-4], psize=psize, pma=pma, rotate=0, x=0, y=0, w=0, h=0, offx=0, offy=0, ow=0, oh=0)
        while i < len(lines) and lines[i].startswith(('\t', ' ')):
            k, v = lines[i].split(':', 1); k = k.strip(); vv = [a.strip() for a in v.split(',')]; i += 1
            if k == 'bounds': r['x'], r['y'], r['w'], r['h'] = map(int, vv)
            elif k == 'xy': r['x'], r['y'] = map(int, vv)
            elif k == 'size': r['w'], r['h'] = map(int, vv)
            elif k == 'offsets': r['offx'], r['offy'], r['ow'], r['oh'] = map(int, vv)
            elif k == 'offset': r['offx'], r['offy'] = map(int, vv)
            elif k == 'orig': r['ow'], r['oh'] = map(int, vv)
            elif k == 'rotate': r['rotate'] = 90 if vv[0] == 'true' else 0 if vv[0] == 'false' else int(vv[0])
        if not r['ow']: r['ow'], r['oh'] = r['w'], r['h']
        regions[name] = r
    return regions


def page_uv(r, u, v):
    """(u,v) of the untrimmed picture -> pixel on the atlas page."""
    if r['rotate'] == 90:
        return (r['x'] + v * r['oh'] - (r['oh'] - r['offy'] - r['h']), r['y'] + (1 - u) * r['ow'] - (r['ow'] - r['offx'] - r['w']))
    if r['rotate'] == 270:
        return (r['x'] + (1 - v) * r['oh'] - r['offy'], r['y'] + u * r['ow'] - r['offx'])
    if r['rotate'] == 180:
        return (r['x'] + (1 - u) * r['ow'] - (r['ow'] - r['offx'] - r['w']), r['y'] + (1 - v) * r['oh'] - r['offy'])
    return (r['x'] + u * r['ow'] - r['offx'], r['y'] + v * r['oh'] - (r['oh'] - r['offy'] - r['h']))


# ---------------- pose ----------------
def bez(c, t0, v0, t1, v1, t):
    cx1, cy1, cx2, cy2 = c; lo, hi = 0.0, 1.0
    for _ in range(22):
        m = (lo + hi) / 2; n = 1 - m
        x = n * n * n * t0 + 3 * n * n * m * cx1 + 3 * n * m * m * cx2 + m * m * m * t1
        lo, hi = (m, hi) if x < t else (lo, m)
    m = (lo + hi) / 2; n = 1 - m
    return n * n * n * v0 + 3 * n * n * m * cy1 + 3 * n * m * m * cy2 + m * m * m * v1


def sample(fr, t):
    if t < fr[0][0]: return None
    i = 0
    while i + 1 < len(fr) and fr[i + 1][0] <= t: i += 1
    t0, v0, cur = fr[i]
    if i == len(fr) - 1 or cur == 's': return v0
    t1, v1, _ = fr[i + 1]; k = (t - t0) / (t1 - t0)
    if isinstance(v0, np.ndarray):
        if cur: k = bez(cur[0], t0, 0, t1, 1, t)
        return v0 + (v1 - v0) * k
    if cur is None: return [a + (b - a) * k for a, b in zip(v0, v1)]
    return [bez(cur[j], t0, a, t1, b, t) if j < len(cur) else a for j, (a, b) in enumerate(zip(v0, v1))]


def pose(D, anim, t):
    loc = [dict(b) for b in D['bones']]
    for bi, g in anim['bones'].items():
        b, o = loc[bi], D['bones'][bi]
        for key, fr in g.items():
            v = sample(fr, t)
            if v is None: continue
            if key == 'rot': b['rot'] = o['rot'] + v[0]
            elif key == 'tr': b['x'], b['y'] = o['x'] + v[0], o['y'] + v[1]
            elif key == 'trx': b['x'] = o['x'] + v[0]
            elif key == 'try': b['y'] = o['y'] + v[0]
            elif key == 'sc': b['sx'], b['sy'] = o['sx'] * v[0], o['sy'] * v[1]
            elif key == 'scx': b['sx'] = o['sx'] * v[0]
            elif key == 'scy': b['sy'] = o['sy'] * v[0]
            elif key == 'sh': b['shx'], b['shy'] = o['shx'] + v[0], o['shy'] + v[1]
            elif key == 'shx': b['shx'] = o['shx'] + v[0]
            elif key == 'shy': b['shy'] = o['shy'] + v[0]
    world = [None] * len(loc)

    def update(i):
        b = loc[i]
        rx = math.radians(b['rot'] + b['shx']); ry = math.radians(b['rot'] + 90 + b['shy'])
        la, lc = math.cos(rx) * b['sx'], math.sin(rx) * b['sx']
        lb, ld = math.cos(ry) * b['sy'], math.sin(ry) * b['sy']
        if b['parent'] < 0:
            world[i] = [la, lb, lc, ld, b['x'], b['y']]; return
        pa, pb, pc, pd, px, py = world[b['parent']]
        wx, wy = pa * b['x'] + pb * b['y'] + px, pc * b['x'] + pd * b['y'] + py
        m = b['inherit']  # 0 normal, 1 onlyTranslation, 2 noRotationOrReflection, 3 noScale, 4 noScaleOrReflection
        if m == 1:
            world[i] = [la, lb, lc, ld, wx, wy]
        elif m == 0:
            world[i] = [pa * la + pb * lc, pa * lb + pb * ld, pc * la + pd * lc, pc * lb + pd * ld, wx, wy]
        else:
            sx = math.hypot(pa, pc) or 1; sy = math.hypot(pb, pd) or 1
            if m == 2: ca, cb, cc, cd = 1, 0, 0, 1
            else: ca, cb, cc, cd = pa / sx, pb / sy, pc / sx, pd / sy
            world[i] = [ca * la + cb * lc, ca * lb + cb * ld, cc * la + cd * lc, cc * lb + cd * ld, wx, wy]

    for i in range(len(loc)): update(i)
    cons = sorted([('ik', k, c) for k, c in enumerate(D['ik'])] + [('tr', k, c) for k, c in enumerate(D['tr'])], key=lambda x: x[2]['order'])
    kids = [[] for _ in loc]
    for i, b in enumerate(loc):
        if b['parent'] >= 0: kids[b['parent']].append(i)

    def redo(i):
        update(i)
        for k in kids[i]: redo(k)

    def wrap(a): return (a + 180) % 360 - 180

    def local_of(i, x, y):
        p = loc[i]['parent']
        if p < 0: return x, y
        a, b, c, d, px, py = world[p]; det = a * d - b * c or 1e-9
        dx, dy = x - px, y - py
        return (dx * d - dy * b) / det, (dy * a - dx * c) / det

    for kind, k, c in cons:
        if c['req']: continue
        tgt = world[c['target']]
        if kind == 'ik':
            mix, soft, bend = c['mix'], c['soft'], c['bend']
            if k in anim['ik']:
                v = sample(anim['ik'][k], t)
                if v is not None: mix, soft, bend = v[0], v[1], v[2]
            if mix <= 0: continue
            tx, ty = tgt[4], tgt[5]
            if len(c['bones']) == 1:
                i = c['bones'][0]; x, y = local_of(i, tx, ty)
                ang = math.degrees(math.atan2(y - loc[i]['y'], x - loc[i]['x']))
                if loc[i]['sx'] < 0: ang += 180
                loc[i]['rot'] += wrap(ang - loc[i]['rot'] - loc[i]['shx']) * mix
                redo(i)
            else:
                i, j = c['bones']; a_, b_ = loc[i], loc[j]
                tlx, tly = local_of(i, tx, ty); dx, dy = tlx - a_['x'], tly - a_['y']
                l1 = math.hypot(b_['x'], b_['y']) or 1e-6
                l2 = D['bones'][j]['len'] * abs(b_['sx']) * abs(a_['sx'])
                L1 = l1 * abs(a_['sx']); dist = max(1e-6, math.hypot(dx, dy))
                cos = max(-1, min(1, (dist * dist - L1 * L1 - l2 * l2) / (2 * L1 * l2 or 1e-6)))
                a2 = math.acos(cos) * (1 if bend > 0 else -1)
                a1 = math.atan2(dy, dx) - math.atan2(l2 * math.sin(a2), L1 + l2 * math.cos(a2))
                off = math.atan2(b_['y'], b_['x'])
                r1 = math.degrees(a1 - off * (1 if a_['sx'] >= 0 else -1))
                r2 = math.degrees(a2 + off) * (1 if a_['sy'] >= 0 else -1)
                a_['rot'] += wrap(r1 - a_['rot']) * mix
                b_['rot'] += wrap(r2 - b_['rot'] - b_['shx']) * mix
                redo(i)
        else:
            ta, tb, tc, td = tgt[0], tgt[1], tgt[2], tgt[3]
            v = sample(anim['tr'][k], t) if k in anim.get('tr', {}) else None
            if v is not None: c = {**c, 'mrot': v[0], 'mx': v[1], 'my': v[2]}
            for i in c['bones']:
                w = world[i]
                if c['local']:
                    b, s = loc[i], loc[c['target']]
                    b['rot'] += (wrap(s['rot'] - b['rot'] + c['orot']) if not c['relative'] else s['rot'] + c['orot']) * c['mrot']
                    b['x'] += ((s['x'] + c['ox'] - b['x']) if not c['relative'] else s['x'] + c['ox']) * c['mx']
                    b['y'] += ((s['y'] + c['oy'] - b['y']) if not c['relative'] else s['y'] + c['oy']) * c['my']
                    redo(i); continue
                if c['mrot']:
                    r = math.atan2(tc, ta) - math.atan2(w[2], w[0]) + math.radians(c['orot'])
                    r = (r + math.pi) % (2 * math.pi) - math.pi; r *= c['mrot']
                    cs, sn = math.cos(r), math.sin(r)
                    w[0], w[2] = cs * w[0] - sn * w[2], sn * w[0] + cs * w[2]
                    w[1], w[3] = cs * w[1] - sn * w[3], sn * w[1] + cs * w[3]
                if c['mx'] or c['my']:
                    x = tgt[0] * c['ox'] + tgt[1] * c['oy'] + tgt[4]; y = tgt[2] * c['ox'] + tgt[3] * c['oy'] + tgt[5]
                    w[4] += (x - w[4]) * c['mx']; w[5] += (y - w[5]) * c['my']
                for k2 in kids[i]: redo(k2)
    return world


# ---------------- draw ----------------
def resolve(D, skins, si, name):
    for sk in reversed(skins):
        a = sk['a'].get((si, name))
        if a: return sk, a
    return None, None


def geometry(D, skins, anim, t, world):
    """List of (slot name, attachment path, Nx2 world points, Nx2 uv, triangles, rgba) in draw order."""
    order = list(range(len(D['slots'])))
    for tm, o in anim['order']:
        if tm <= t: order = o or list(range(len(D['slots'])))
    out = []
    for si in order:
        s = D['slots'][si]; name = s['att']; col = list(s['color'])
        g = anim['slots'].get(si, {})
        if 'att' in g:
            for tm, n in g['att']:
                if tm <= t: name = n
        for key, n in (('rgba', 4), ('rgb', 3), ('rgba2', 4), ('rgb2', 3), ('alpha', 1)):
            if key in g:
                v = sample(g[key], t)
                if v is None: continue
                if key == 'alpha': col[3] = v[0]
                else: col[:n] = v[:n]
        if not name: continue
        sk, a = resolve(D, skins, si, name)
        if not a or a['t'] not in ('region', 'mesh', 'linked'): continue
        bone = world[s['bone']]
        if a['t'] == 'region':
            cs, sn = math.cos(math.radians(a['rot'])), math.sin(math.radians(a['rot']))
            pts = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                lx, ly = (u - .5) * a['w'] * a['sx'], (.5 - v) * a['h'] * a['sy']
                x, y = a['x'] + lx * cs - ly * sn, a['y'] + lx * sn + ly * cs
                pts.append((bone[0] * x + bone[1] * y + bone[4], bone[2] * x + bone[3] * y + bone[5]))
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)]; tri = [0, 1, 2, 0, 2, 3]
        else:
            m, msk = a, sk
            while m['t'] == 'linked':
                msk = D['skins'][m['skin']]; m = msk['a'][(si, m['parent'])]
            key = (sk['name'], si, name) if not (a['t'] == 'linked' and a['inherit']) else (msk['name'], si, m['name'])
            key = next((k for k in ((sk['name'], si, name), key) if k in anim['deform']), None)
            d = sample(anim['deform'][key], t) if key else None
            V, B = m['verts'], m['bones']; pts = []
            if B is None:
                v = np.array(V) + (d if d is not None else 0)
                for i in range(0, len(v), 2):
                    pts.append((bone[0] * v[i] + bone[1] * v[i + 1] + bone[4], bone[2] * v[i] + bone[3] * v[i + 1] + bone[5]))
            else:
                bi = vi = di = 0
                while bi < len(B):
                    n = B[bi]; bi += 1; wx = wy = 0.0
                    for _ in range(n):
                        w = world[B[bi]]; bi += 1; x, y, wt = V[vi], V[vi + 1], V[vi + 2]; vi += 3
                        if d is not None: x += d[di]; y += d[di + 1]
                        di += 2
                        wx += (w[0] * x + w[1] * y + w[4]) * wt; wy += (w[2] * x + w[3] * y + w[5]) * wt
                    pts.append((wx, wy))
            uv = list(zip(m['uvs'][::2], m['uvs'][1::2])); tri = m['tri']
        ac = a['color']
        out.append((s['name'], a['path'], np.array(pts), uv, tri, [col[i] * ac[i] for i in range(4)], s['blend']))
    return out


def draw(geom, regions, textures, box, scale, ss=2):
    """box=(x0,y0,x1,y1) in skeleton units (y up). Returns RGBA."""
    x0, y0, x1, y1 = box; k = scale * ss
    W, H = int(round((x1 - x0) * k)), int(round((y1 - y0) * k))
    out = np.zeros((H, W, 4), np.float32)  # premultiplied
    for slot, path, pts, uv, tri, col, blend in geom:
        r = regions.get(path)
        if not r: continue
        tex = textures.get(r['page'])
        if tex is None: continue
        th, tw = tex.shape[:2]
        src = np.array(uv, np.float32)  # in the untrimmed picture
        kx, ky = tw / (r['psize'][0] or tw), th / (r['psize'][1] or th)
        ulo, uhi = r['offx'] / r['ow'], (r['offx'] + r['w']) / r['ow']
        vlo, vhi = (r['oh'] - r['offy'] - r['h']) / r['oh'], (r['oh'] - r['offy']) / r['oh']
        dst = np.stack([(pts[:, 0] - x0) * k, (y1 - pts[:, 1]) * k], 1)
        layer = np.zeros((H, W, 4), np.float32); hit = np.zeros((H, W), bool)
        for i in range(0, len(tri), 3):
            a, b, c = (dst[tri[i + j]] for j in range(3))
            lo = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); hi = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
            lx, ly = max(lo[0], 0), max(lo[1], 0); hx, hy = min(hi[0] + 1, W), min(hi[1] + 1, H)
            if hx <= lx or hy <= ly: continue
            det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(det) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(lx, hx) + .5, np.arange(ly, hy) + .5)
            l1 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / det
            l2 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / det
            l3 = 1 - l1 - l2
            m = (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4)
            if not m.any(): continue
            sa, sb, sc = (src[tri[i + j]] for j in range(3))
            u = l1[m] * sa[0] + l2[m] * sb[0] + l3[m] * sc[0]
            v = l1[m] * sa[1] + l2[m] * sb[1] + l3[m] * sc[1]
            inside = (u >= ulo) & (u <= uhi) & (v >= vlo) & (v <= vhi)
            px, py = page_uv(r, u, v)
            sx = px * kx - .5; sy = py * ky - .5
            ix = np.clip(np.floor(sx).astype(int), 0, tw - 2); iy = np.clip(np.floor(sy).astype(int), 0, th - 2)
            fx = np.clip(sx - ix, 0, 1)[:, None]; fy = np.clip(sy - iy, 0, 1)[:, None]
            val = (tex[iy, ix] * (1 - fx) * (1 - fy) + tex[iy, ix + 1] * fx * (1 - fy) + tex[iy + 1, ix] * (1 - fx) * fy + tex[iy + 1, ix + 1] * fx * fy)
            yy, xx = np.nonzero(m); yy, xx, val = yy[inside], xx[inside], val[inside]
            layer[yy + ly, xx + lx] = val; hit[yy + ly, xx + lx] = True
        if not hit.any(): continue
        layer *= np.array([col[0] * col[3], col[1] * col[3], col[2] * col[3], col[3]], np.float32)
        a = layer[..., 3:4]
        if blend == 1: out[..., :3] += layer[..., :3]
        else: out = layer + out * (1 - a)
    a = out[..., 3:4]
    rgb = np.where(a > 0, out[..., :3] / np.maximum(a, 1e-6), 0)
    im = Image.fromarray((np.clip(np.concatenate([rgb, a], 2), 0, 1) * 255).astype(np.uint8), 'RGBA')
    return im.resize((W // ss, H // ss), Image.LANCZOS) if ss > 1 else im


def premultiply(im, pma):
    a = np.asarray(im.convert('RGBA'), np.float32) / 255
    if not pma: a = np.concatenate([a[..., :3] * a[..., 3:4], a[..., 3:4]], 2)
    return a.astype(np.float32)
