"""Every wearable cut into layers that can be mixed in the page: sprites/wd_<m|f>_<slot>.webp + wardrobe.json (names, where each layer sits, sets, what is limited).
One still pose (map/idle_01, first frame). A layer's depth is the game's own draw order. python wardrobe_data.py"""
import hashlib, released
import csv, json, os, re, sqlite3, collections, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image
import chardraw as C, spine, charlib
BOX, K = (-150, -24, 150, 366), 1.5
KIND = dict(body='body', hair='hair', headOrnament='head', faceDecoration='face', backDecoration='back', facePaint='paint', ethnicity='ears', eye='eye', brow='brow', mouth='mouth', faceShape='base')
SLOT = {'Outfit': 'body', 'Hair': 'hair', 'Headwear': 'head', 'Face': 'face', 'Back': 'back', 'Face paint': 'paint', 'Ears and horns': 'ears', 'Eyes': 'eye', 'Brows': 'brow', 'Mouth': 'mouth', 'Face shape': 'base'}
_L = {}
def rig(g):
    if g not in _L: _L[g] = C.load('male' if g == 'm' else 'female')
    return _L[g]

def cut(job):
    """one piece -> [(depth, x, y, picture)], x and y in the 450 x 585 frame"""
    g, name = job; D, R, X = rig(g); a = D['anims']['map/idle_01']; world = spine.pose(D, a, 0)
    ix = {s['name']: i for i, s in enumerate(D['slots'])}
    if name.startswith('backDecoration'):
        # the game draws wings at full size, up to four times as wide as you: shrink the big ones around the point where they attach so the whole pair stays in view
        q = C.backpiece(D, R, world, name, 0); V = np.concatenate([x[2] for x in q]); at = np.array(world[next(i for i, b in enumerate(D['bones']) if b['name'] == 'backDecoration_01')][4:6])
        k = min(1, 195 / np.abs(V[:, 0] - at[0]).max(), 215 / max(1, (V[:, 1] - at[1]).max())); geo = [(4, (*x[:2], (x[2] - at) * k + at, *x[3:])) for x in q]
    else:
        geo = [(ix[x[0]], x) for x in spine.geometry(D, C.skins(D, [name]), a, 0, world) if not any(d in x[0] or d in x[1] for d in ('ZZshadow', 'buff'))]
    out = []; band = []
    # slots in between that belong to another kind split a piece into bands
    def flush():
        if band:
            A = np.concatenate([x[2] for _, x in band]); lo, hi = np.floor(A.min(0) / 2) * 2 - 4, np.ceil(A.max(0) / 2) * 2 + 4      # only draw where the piece is (even units keep whole pixels)
            im = spine.draw([x for _, x in band], R, X, (lo[0], lo[1], hi[0], hi[1]), K); b = im.getbbox()
            if b: out.append((band[0][0], int(round((lo[0] - BOX[0]) * K)) + b[0], int(round((BOX[3] - hi[1]) * K)) + b[1], im.crop(b)))
            band.clear()
    for i, x in geo:
        if band and BANDS[g][i] != BANDS[g][band[-1][0]]: flush()
        band.append((i, x))
    flush()
    return g, name, out

def bands(g):
    D, R, X = rig(g); own = collections.defaultdict(set)
    for s in D['skins']:
        k = KIND.get(s['name'].split('_')[0])
        if k:
            for key in s['a']: own[key[0]].add(k)
    b, last, o = 0, None, {}
    for i in range(len(D['slots'])):
        k = tuple(sorted(own.get(i, ()))) or last
        if k != last: b += 1; last = k
        o[i] = b
    return o
BANDS = {}
def init(b): BANDS.update(b)

def rows():
    R = [r for r in csv.DictReader(open(released.path('data/cosmetics.csv'), encoding='utf-8-sig')) if not r['hidden'] and not r['name'].startswith('DNT') and r['slot'] in SLOT]      # DNT: not translated, so not in the game here yet
    out = {'m': [], 'f': []}
    for g, G in (('m', 'Male'), ('f', 'Female')):
        by = {}
        for r in R:
            w = r['who'].split('/')
            if G not in w: continue
            sk = r['skin'].split('/'); s = sk[w.index(G)] if len(sk) == len(w) else sk[0]
            lent = '(7 Days)' in r['name']; k = (SLOT[r['slot']], s)
            it = dict(id=r['item_id'] or s, n=re.sub(r' \(7 Days\)$', '', r['name']), s=SLOT[r['slot']], q=r['rarity'], how=r['obtained'], sk=s, ic=r['icon'], lent=lent, free=not r['item_id'], p=r['collection_points'])
            if k in by and lent: continue      # the lasting one wins over the 7-day loan of the same look
            if k in by and not by[k]['lent']: by[k].setdefault('same', []).append(it['id']); continue
            by[k] = it
        # hair, ears or hats that only come with another piece: not in any list, but drawn with it
        c = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True); S = {i: n for i, n in c.execute('select Id, SkinName from TbSpineSkinInfo')}; own = {k['name'] for k in rig(g)[0]['skins']}; B = {n: json.loads(b or '[]') for n, b in c.execute('select SkinName, BindingIdList from TbSpineSkinInfo')}
        for x in list(by.values()):
            for i in B.get(x['sk'], []):
                s = S[i]; k = (KIND[s.split('_')[0]], s)
                if k not in by and s in own: by[k] = dict(id=f'b{i}', n=s, s=k[0], q='', how='', sk=s, ic='', lent=False, free=False, p=0, extra=1)
        out[g] = list(by.values())
    return out

LIM = {'Paid outfit pack': 'Outfit pack, sold for about two weeks at a time', 'Event draw': 'Event draw, only while the event runs', 'Event sign-in': 'Event sign-in, only while the event runs', 'Event': 'Only while its event runs', 'Collaboration event': 'Collaboration event, only while it runs'}
OPEN = {'Shop': 'From a shop', 'Chest': 'From chests', 'Quest': 'From a quest', 'Companion bond': 'From a companion’s bond', 'Mailed gift': 'Sent by mail', 'Given by the game': 'Given by the game', 'Total spending reward (paid)': 'Reward for total spending', 'Character creator': 'Free for everyone', 'Team challenge': 'From the team challenge', 'Season rank reward': 'Season rank reward'}

def pack_names(c, have, items):
    """which outfit pack each piece is sold in, so the page can say it"""
    for n, aw in c.execute('select GiftName_en, AwardDict from TbActivityAppearanceGiftInfo order by GiftId desc'):
        n = re.sub(r' \((Outfit|Weapon)\)$|^Outfit - ', '', n or '')
        if not n or n.startswith('DNT'): continue
        for k in json.loads(aw):
            if k in have and have[k]['w'].startswith('Outfit pack'): have[k]['pk'] = n

def main():
    for g in 'mf': BANDS[g] = bands(g)
    P = rows(); jobs = [(g, s) for g in 'mf' for s in dict.fromkeys(x['sk'] for x in P[g])]
    print(len(jobs), 'pieces', flush=True); lay = {}
    with Pool(min(8, max(4, os.cpu_count() // 2)), init, (BANDS,)) as pool:
        for n, (g, s, o) in enumerate(pool.imap_unordered(cut, jobs, 4)):
            lay[g, s] = o
            if n % 100 == 0: print(n, flush=True)
    J = {'sheets': {}, 'm': [], 'f': []}
    for g in 'mf':
        for slot in dict.fromkeys(SLOT.values()):
            L = [(x, l) for x in P[g] if x['s'] == slot for l in lay[g, x['sk']]]
            if not L: continue
            L.sort(key=lambda q: -q[1][3].height); W = 2048; x = y = h = 0; pos = []; part = []
            for it, l in L:
                w0, h0 = l[3].size
                if x + w0 + 2 > W:
                    x = 0; y += h + 2; h = 0
                    if y + h0 > 900: part.append((pos, W, y)); pos = []; y = 0      # a new file: a page fetches only those with something it shows
                pos.append((it, l, x, y)); x += w0 + 2; h = max(h, h0)
            part.append((pos, W if y else x, y + h))
            for k, (pos, w, h) in enumerate(part):
                S = Image.new('RGBA', (w, h)); t = str(k) if k else ''
                for it, l, x, y in pos: S.paste(l[3], (x, y)); it.setdefault('l', []).append([l[0], l[1], l[2], l[3].width, l[3].height, x, y] + ([k] if k else []))
                f = f'wd_{g}_{slot}{t}_{hashlib.md5(S.tobytes()).hexdigest()[:6]}.webp'; S.save('sprites/' + f, quality=86, alpha_quality=90, method=5);      # named by content: a browser never mixes an old sheet with new positions
                J['sheets'][g + slot + t] = [f, *S.size]; print(f, S.size, os.path.getsize('sprites/' + f) // 1024, 'KB', flush=True)
    # icons in one sheet
    ics = sorted({x['ic'] for g in 'mf' for x in P[g] if x['ic']}); N, Z = 22, 96; S = Image.new('RGBA', (N * Z, -(-len(ics) // N) * Z))
    for i, n in enumerate(ics):
        im = Image.open(f'sprites/cosm/{n}.webp').convert('RGBA'); b = im.getbbox(); im = im.crop(b); im.thumbnail((Z - 6, Z - 6), Image.LANCZOS); S.paste(im, (i % N * Z + (Z - im.width) // 2, i // N * Z + (Z - im.height) // 2))
    S.save('sprites/wd_icons.webp', quality=86, method=5); J['icons'] = [N, S.height // Z]
    for g in 'mf':
        for x in P[g]:
            hows = x['how'].split('; '); free = [OPEN[h] for h in hows if h in OPEN]; lim = [LIM[h] for h in hows if h in LIM]
            J[g].append(dict(id=str(x['id']), n=x['n'], s=x['s'], q=x['q'], i=ics.index(x['ic']) if x['ic'] else -1, l=sorted(x['l']) if 'l' in x else [], w=(free or lim or ['Not known'])[0], lim=int(not free and bool(lim)), d7=int(x['lent']), free=int(x['free']), p=int(x['p'] or 0), same=[str(q) for q in x.get('same', [])], **({'x': 1} if x.get('extra') else {})))
    # what the game hides: a worn piece hides whole kinds of piece, bar a few exceptions, and can bring its own ears or hat
    c = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True); T = {n: (i, *[json.loads(v or '[]') for v in r]) for i, n, *r in c.execute('select Id, SkinName, BlackTypeList, BlackIdList, WhiteCustomTypeList, WhiteIdList, BindingIdList from TbSpineSkinInfo')}
    KN = {'headDecoration': 'head', 'ethnicity': 'ears', 'backDecoration': 'back', 'faceDecoration': 'face', 'facePaint': 'paint'}; cus = collections.defaultdict(list); lost = set()
    for i, k in c.execute("select Id, SkinCustomType from TbSpineSkinInfo where SkinCustomType <> ''"): cus[k].append(i)
    for g in 'mf':
        id2 = {T[x['sk']][0]: str(x['id']) for x in P[g] if x['sk'] in T}
        for x, o in zip(P[g], J[g]):
            if x['sk'] not in T: continue
            _, bt, bi, wc, wi, bd = T[x['sk']]; h = [KN.get(t, t) for t in bt]
            if h: o['h'] = h
            w = [id2[i] for i in wi + [i for k in wc for i in cus[k]] if i in id2]
            if w: o['hx'] = w
            w = [id2[i] for i in bi if i in id2]
            if w: o['hi'] = w
            w = [id2[i] for i in bd if i in id2]; lost |= {(g, x['sk'], i) for i in bd if i not in id2}
            if w: o['b'] = w
    print('own extras not found:', sorted(lost))
    # sets: the outfit packs the game sells together
    c = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True); st = {'m': {}, 'f': {}}
    for g in 'mf':
        have = {i: x for x in J[g] for i in [x['id']] + x['same']}
        for n, aw in c.execute("select GiftName_en, AwardDict from TbActivityAppearanceGiftInfo where AppearanceType in ('Skin','All') order by GiftId"):
            ps = list(dict.fromkeys(have[k]['id'] for k in json.loads(aw) if k in have))
            if len(ps) < 2 or not any(have[p]['s'] == 'body' for p in ps): continue
            body = next(have[p] for p in ps if have[p]['s'] == 'body')
            n = re.sub(r' \(Outfit\)$|^Outfit - ', '', n or ''); n = body['n'] if not n or re.match('DNT', n) else n
            st[g].setdefault(tuple(sorted(ps)), dict(n=n, p=ps))
        J[g + 'sets'] = list(st[g].values())
        pack_names(c, have, J[g]); print(g, len(J[g]), 'pieces', len(J[g + 'sets']), 'sets', collections.Counter(x['s'] for x in J[g]), 'limited', sum(x['lim'] for x in J[g]))
    json.dump(J, open('wardrobe.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(os.path.getsize('wardrobe.json') // 1024, 'KB')
if __name__ == '__main__': main()
