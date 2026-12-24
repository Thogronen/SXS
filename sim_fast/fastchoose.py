"""Vectorised replacement for grid_sim.choose (same rules, same tie-breaking distribution).

The slow version loops over reachable cells x range cells x area cells in Python and builds sets each time.
Here every (position, range cell) candidate is scored at once on a bitmask occupancy grid:
  hits  = OR of occupancy bitmasks over the rotated area cells (precomputed per skill, per range cell),
  keys  = the AI priority rules as integer columns, narrowed lexicographically,
  ties  = picked uniformly at random (the original orders ties by rng.random()).
Usage: import fastchoose; fastchoose.install()   (patches grid_sim.choose and grid_sim.reachable)
"""
import numpy as np
import sys
sys.path.insert(0, r"C:\Github\SXS\scripts")
import grid_sim as G

PAD = 24
GW = max(c[0] for c in G.GROUND) + 1 + 2 * PAD
GH = max(c[1] for c in G.GROUND) + 1 + 2 * PAD
GROUND_ARR = np.zeros((GW, GH), bool)
for _x, _y in G.GROUND:
    GROUND_ARR[_x + PAD, _y + PAD] = True
BIG = 10 ** 6
_GEO = {}


def geometry(g, s):
    """Per (skill, body centre, facing): range cells (C,2), facing flag, area offsets (C,K,2) relative to pos."""
    key = (s["id"], g.centre, g.face, id(s["range"]))
    r = _GEO.get(key)
    if r is not None:
        return r
    cells = list(s["range"])
    offs, same, pickoffs = [], [], []
    for cell in cells:
        rel = (cell[0] - g.centre[0], cell[1] - g.centre[1])
        d = G.facing(rel, g.face)
        same.append(d != g.face)
        if s["waves"]:
            picks = [G.add(cell, G.rotate(c, d)) for c in s["pick"]]       # relative to pos
            pickoffs.append(picks)
            sub = s["areas"][0]
            offs.append([[G.add(p, c) for c in sub] for p in picks])
        else:
            allc = []
            for area in s["areas"]:
                if s["anchor"] == 0 and s["id"] != 14074:
                    allc += [G.add(cell, G.rotate(c, d)) for c in area]
                else:
                    allc += [G.add((0, 0), G.rotate(c, d, g.centre)) for c in area]
            offs.append(allc)
    if s["waves"]:
        OFF = np.array(offs, dtype=np.int32)                 # (C,npick,K,2)
        PICK = np.array(pickoffs, dtype=np.int32)            # (C,npick,2)
    else:
        K = max(len(o) for o in offs)
        OFF = np.array([o + [o[0]] * (K - len(o)) for o in offs], dtype=np.int32)   # pad with a repeat of the first cell
        PICK = None
    R = int(np.abs(OFF).sum(axis=-1).max())                  # farthest any area cell lies from the standing position
    r = (np.array(cells, dtype=np.int32), np.array(same), OFF, PICK, R)
    _GEO[key] = r
    return r


def reachable_fast(g, units, budget):
    """Same result as grid_sim.reachable, with precomputed cell sets."""
    offs = g.offsets
    enemy, taken = set(), set()
    side = g.side
    for o in units:
        if o is not g:
            c = o.cells()
            taken |= c
            if o.side != side:
                enemy |= c
    gr = G.GROUND
    seen, frontier = {g.pos: 0}, [g.pos]
    single = len(offs) == 1
    for n in range(1, budget + 1):
        nxt = []
        for p in frontier:
            px, py = p
            for dx, dy in ((0, 1), (0, -1), (-1, 0), (1, 0)):
                q = (px + dx, py + dy)
                if q in seen:
                    continue
                if single:
                    ox, oy = offs[0]
                    c = (q[0] + ox, q[1] + oy)
                    if c in gr and c not in enemy:
                        seen[q] = n
                        nxt.append(q)
                else:
                    cs = [(q[0] + ox, q[1] + oy) for ox, oy in offs]
                    if all(c in gr for c in cs) and not any(c in enemy for c in cs):
                        seen[q] = n
                        nxt.append(q)
        frontier = nxt
    if single:
        ox, oy = offs[0]
        return {p: n for p, n in seen.items() if (p[0] + ox, p[1] + oy) not in taken}
    return {p: n for p, n in seen.items() if not any((p[0] + ox, p[1] + oy) in taken for ox, oy in offs)}


def _popcount(a):
    return np.bitwise_count(a).astype(np.int32)


def choose_fast(g, s, units, budget, prio_id, rng, _want_all=False):
    foes = [o for o in units if o.side != g.side]
    cells, same, OFF, PICK, RMAX = geometry(g, s)
    gx, gy = g.pos
    lim = budget + RMAX
    for o in foes:                                   # cheap exit: nobody is within walk + cast reach
        for (x, y) in o.cells():
            if abs(x - gx) + abs(y - gy) <= lim:
                break
        else:
            continue
        break
    else:
        return None
    reach = reachable_fast(g, units, budget)
    if not reach:
        return None
    pos_l = list(reach)
    P = np.array(pos_l, dtype=np.int32)
    steps = np.array([reach[p] for p in pos_l], dtype=np.int32)
    C = len(cells)
    M = np.zeros((GW, GH), np.int64)
    fcells = []
    for i, o in enumerate(foes):
        cs = o.cells()
        fcells.append(cs)
        bit = np.int64(1 << i)
        for (x, y) in cs:
            M[x + PAD, y + PAD] |= bit
    Px = P[:, 0] + PAD
    Py = P[:, 1] + PAD
    if s["waves"]:
        hit = np.zeros((len(P), C), np.int64)
        for j in range(OFF.shape[1]):
            pk = M[(Px[:, None] + PICK[None, :, j, 0]), (Py[:, None] + PICK[None, :, j, 1])]   # (P,C) occupancy at pick
            a = np.zeros((len(P), C), np.int64)
            for k in range(OFF.shape[2]):
                a |= M[(Px[:, None] + OFF[None, :, j, k, 0]), (Py[:, None] + OFF[None, :, j, k, 1])]
            hit |= np.where(pk != 0, a, 0)
    else:
        hit = np.zeros((len(P), C), np.int64)
        for k in range(OFF.shape[1]):
            hit |= M[(Px[:, None] + OFF[None, :, k, 0]), (Py[:, None] + OFF[None, :, k, 1])]
    tx = P[:, 0][:, None] + cells[None, :, 0]
    ty = P[:, 1][:, None] + cells[None, :, 1]
    valid = (hit != 0) & GROUND_ARR[tx + PAD, ty + PAD]
    if not valid.any():
        return None
    cols = []
    for rule in G.PRIO[prio_id]:
        if rule == "MoreHitCount":
            cols.append(-_popcount(hit))
        elif rule == "SaferPos":
            gaps = []
            my = np.array(sorted(g.offsets), dtype=np.int32)
            mine = P[:, None, :] + my[None, :, :]
            for cs in fcells:
                fc = np.array(sorted(cs), dtype=np.int32)
                d = np.abs(mine[:, :, None, 0] - fc[None, None, :, 0]) + np.abs(mine[:, :, None, 1] - fc[None, None, :, 1])
                gaps.append(d.min(axis=(1, 2)))
            gaps = np.stack(gaps, axis=1)
            cols.append(('r', -gaps.min(axis=1)))
            cols.append(('r', -gaps.sum(axis=1)))
        elif rule in ("ShorterMoveDist", "LeastMoveNearTarget"):
            cols.append(('r', steps))
        elif rule == "ShorterTargetDist":
            body = np.array(sorted(g.cells()), dtype=np.int32)
            dd = np.abs(tx[:, :, None] - body[None, None, :, 0]) + np.abs(ty[:, :, None] - body[None, None, :, 1])
            cols.append(dd.min(axis=2))
        elif rule == "LowerTargetHp":
            hp = np.full(hit.shape, np.inf)
            for i, o in enumerate(foes):
                hp = np.minimum(hp, np.where((hit >> i) & 1, o.u.hp, np.inf))
            cols.append(hp)
        elif rule == "ShorterEnemyTargetPosDistAndSameDir":
            my = np.array(sorted(g.offsets), dtype=np.int32)
            mine = P[:, None, :] + my[None, :, :]
            dd = np.abs(tx[:, :, None] - mine[:, None, :, 0]) + np.abs(ty[:, :, None] - mine[:, None, :, 1])
            cols.append(dd.min(axis=2))
            cols.append(('c', same.astype(np.int32)))
        elif rule == "PriorTargetEntityPos":
            cols.append((M[tx + PAD, ty + PAD] == 0).astype(np.int32))
    cols.append(('r', steps))
    cand = valid
    for col in cols:
        if isinstance(col, tuple):
            kind, col = col
            if kind == 'r':                                          # one value per standing position
                v = np.where(cand.any(axis=1), col, BIG * 10)
                cand = cand & (v == v.min())[:, None]
            else:                                                    # one value per range cell
                v = np.where(cand.any(axis=0), col, BIG * 10)
                cand = cand & (v == v.min())[None, :]
        else:
            v = np.where(cand, col, BIG * 10)
            cand = cand & (v == v.min())
    idx = np.flatnonzero(cand)
    if _want_all:
        return [(pos_l[i // C], tuple(int(z) for z in cells[i % C])) for i in idx]
    i = idx[int(rng.random() * len(idx))] if len(idx) > 1 else idx[0]
    pi, ci = divmod(int(i), C)
    return (None, pos_l[pi], int(steps[pi]), (int(cells[ci][0]), int(cells[ci][1])))


_orig = {}


def install():
    if not _orig:
        _orig["choose"], _orig["reachable"], _orig["approach"] = G.choose, G.reachable, G.approach
    G.choose = choose_fast
    G.reachable = reachable_fast
    G.approach = approach_fast


def uninstall():
    if _orig:
        G.choose, G.reachable, G.approach = _orig["choose"], _orig["reachable"], _orig["approach"]


def approach_fast(g, units, budget):
    """grid_sim.approach: reachable spot closest to any foe (ties: fewer steps, then position)."""
    foes = [c for o in units if o.side != g.side for c in o.cells()]
    spots = reachable_fast(g, units, budget)
    offs = g.offsets
    best, bk = None, None
    for p, n in spots.items():
        d = 10 ** 9
        for ox, oy in offs:
            x, y = p[0] + ox, p[1] + oy
            for fx, fy in foes:
                v = abs(x - fx) + abs(y - fy)
                if v < d:
                    d = v
        k = (d, n, p)
        if bk is None or k < bk:
            best, bk = p, k
    return best
