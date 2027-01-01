"""The background of an event page, from the game's own screen for that event. Nothing is picked by hand (read-only on the game files).
backdrop(kind, season, theme) -> (computer picture, phone picture), names in sprites/
  1. the screen: the prefab <kind>Panel, or <kind>PanelSeason<N> / PanelS<N> where a season has its own
  2. every picture that screen shows, by following its references and the paths it loads
  3. the best one: big, full (not see-through), wide or square, with something painted on it
  The answer is kept in event_backdrops.json with the game version, so a new client looks again.
python event_backdrop.py ActivePay SevenDayTask:1 LinkageActivity::Christmas"""
import os, sys; sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import game_files
import os, re, sys, json, struct, zipfile, collections, functools, io, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
SPRITES = os.path.join(HERE, 'sprites'); KEEP = os.path.join(HERE, 'event_backdrops.json')
MAN = game_files.MAN


class Game:
    def __init__(s):
        sys.path.insert(0, os.path.join(ROOT, 'scripts')); import yoo_manifest
        A, B = yoo_manifest.parse(MAN); s.paths = [a['path'] for a in A]; s.low = {p.lower(): p for p in s.paths}
        s.hash = dict(B); s.cab = {k.lower(): v for k, v in json.load(open(game_files.CAB)).items()}; s.zip = game_files.Pack(); s.envs = {}

    def load(s, h):
        import UnityPy
        if h not in s.envs:
            try: s.envs[h] = UnityPy.load(s.zip.read(f'assets/yoo/DefaultPackage/{h}.bundle'))
            except KeyError: s.envs[h] = None          # not in the APK: the game downloads it later
        return s.envs[h]

    def of(s, path):
        """the bundle an asset sits in: its folder's, or the nearest folder above"""
        d = path.lower()[:path.rfind('.')].replace('/', '_'); d0 = os.path.dirname(path).lower().replace('/', '_')
        for n in (d, d0): 
            if f'defaultpackage_{n}.bundle' in s.hash: return s.hash[f'defaultpackage_{n}.bundle']
        while '_' in d0:
            d0 = d0.rsplit('_', 1)[0]
            if f'defaultpackage_{d0}.bundle' in s.hash: return s.hash[f'defaultpackage_{d0}.bundle']

    def asset(s, path):
        e = s.load(s.of(path) or '')
        got = {o.type.name: o for k, o in e.container.items() if k.lower() == path.lower()} if e else {}
        return got

    def panel(s, kind, season=0):
        P = [p for p in s.paths if p.endswith('.prefab') and '/Prefabs/UI/' in p]; name = lambda p: os.path.basename(p)[:-7]
        if season:
            for n in (f'{kind}PanelSeason{season}', f'{kind}PanelS{season}'):
                for p in P:
                    if name(p) == n: return p
        for n in (f'{kind}Panel', f'{kind}ActivityPanel', f'Activity{kind}Panel'):
            for p in P:
                if name(p) == n: return p

    def pictures(s, prefab):
        """[(name, image)] of everything the screen shows"""
        e = s.load(s.of(prefab)); root = next(o for k, o in e.container.items() if k.lower() == prefab.lower()); root = root.deref() if hasattr(root, 'deref') else root; sf = root.assets_file
        ext = {}
        for i, x in enumerate(sf.externals, 1):
            m = re.search(r'(cab-[0-9a-f]{32})', x.path.lower()); h = m and s.cab.get(m[1]); env = h and s.load(h)
            if env:
                for o in env.objects:
                    if o.type.name in ('Sprite', 'Texture2D'): ext[(i, o.path_id)] = o
        for o in sf.objects.values():
            if o.type.name in ('Sprite', 'Texture2D'): ext[(0, o.path_id)] = o
        # only what hangs under this screen, not under the other prefabs in the same bundle
        seen, todo, raws = set(), [root.path_id], []
        while todo:
            i = todo.pop()
            if i in seen or i not in sf.objects: continue
            seen.add(i); raw = sf.objects[i].get_raw_data()
            if sf.objects[i].type.name in ('Sprite', 'Texture2D'): continue
            raws.append(raw)
            for a in range(0, len(raw) - 11, 4):
                if raw[a:a + 4] == b'\0\0\0\0':
                    q = struct.unpack_from('<q', raw, a + 4)[0]
                    if q in sf.objects and q not in seen: todo.append(q)
        out = {}
        for raw in raws:
            for a in range(0, len(raw) - 11, 4):
                k = struct.unpack_from('<iq', raw, a)
                if k in ext and k not in out: out[k] = ext[k]
            for m in re.finditer(rb'UI/[\w/&\-]{6,120}', raw):         # a picture the screen loads by its path
                for x in ('.png', '.jpg'):
                    p = s.low.get(('Assets/Image/' + m[0].decode() + x).lower())
                    if p:
                        g = s.asset(p); o = g.get('Sprite') or g.get('Texture2D')
                        if o: out[p] = o
        pics = {}
        for o in out.values():
            d = o.read(); im = d.image; pics.setdefault(d.m_Name, im.convert('RGBA'))
        return list(pics.items())


def score(name, im):
    """0 = no background. Bigger is better; see-through, small and plain pictures drop out, and so do screenshots (the game calls its backgrounds Bg or KV)"""
    import numpy as np
    w, h = im.size
    if not re.search('bg|kv', name, re.I) or w * h < 400_000 or not .5 <= w / h <= 3: return 0
    a = np.asarray(im.resize((96, 96)), dtype=float); g = a[..., :3].mean(2)
    detail = (abs(np.diff(g, axis=0)).mean() + abs(np.diff(g, axis=1)).mean()) / 2
    return 0 if (a[..., 3] > 240).mean() < .85 else min(w * h, 1_000_000) / 1e6 * min(detail, 12) * min(g.std(), 50) / 50


def person(pics):
    """the character the screen shows, cut out"""
    import numpy as np
    L = [(im.width * im.height, im) for n, im in pics if n.startswith('npc_img_') and .1 < (np.asarray(im.resize((64, 64)))[..., 3] > 200).mean() < .85]
    return max(L, key=lambda x: x[0])[1] if L else None


def look(kind, season=0, theme='', game=None):
    """(where from, [(score, name, picture)], character)"""
    G = game or Game(); p = G.panel(kind, season); pics = G.pictures(p) if p else []
    if theme and not any(score(n, im) for n, im in pics):         # a themed event: every background of its own art folders
        p = f'pictures named {theme}'; low = theme.lower()
        for q in [q for q in G.paths if q.startswith('Assets/Image/UI/') and low in q.lower() and re.search('bg|kv', os.path.basename(q), re.I) and '_Atlas' not in q][:40]:
            g = G.asset(q); o = g.get('Texture2D') or g.get('Sprite')
            if o: d = o.read(); pics.append((d.m_Name, d.image.convert('RGBA')))
    return p, sorted(((round(score(n, im), 2), n, im) for n, im in pics), key=lambda x: -x[0]), person(pics)


def window(im, aspect):
    """the part of the picture with this shape that has the most in it: (left, top, right, bottom)"""
    import numpy as np
    w, h = im.size; g = np.asarray(im.convert('L').resize((w // 8, h // 8)), dtype=float); e = np.zeros_like(g)
    e[1:] += abs(np.diff(g, axis=0)); e[:, 1:] += abs(np.diff(g, axis=1))
    if w / h > aspect:
        n = int(h * aspect); c = np.convolve(e.sum(0), np.ones(max(1, n // 8)), 'valid'); x = min(int(c.argmax()) * 8, w - n); return x, 0, x + n, h
    n = int(w / aspect); c = np.convolve(e.sum(1), np.ones(max(1, n // 8)), 'valid'); y = min(int(c.argmax()) * 8, h - n); return 0, y, w, y + n


def wide(art, who, K=1.5):
    """the computer page: its panel covers everything right of 500 px, so the art stands in the left part and melts into its own blur"""
    from PIL import Image, ImageFilter
    W, H, V = int(1440 * K), int(900 * K), int(620 * K); art = art.convert('RGB')
    x0, y0, x1, y1 = window(art, V / H); part = art.crop((x0, y0, art.width, y1)); k = H / part.height; part = part.resize((max(V, int(part.width * k)), H), Image.LANCZOS)
    bg = art.crop((x0, y0, x1, y1)).resize((W, H)).filter(ImageFilter.GaussianBlur(60 * K)); bg = Image.blend(bg, Image.new('RGB', bg.size, (22, 30, 44)), .25)
    n = int(120 * K); m = Image.new('L', part.size, 255); ramp = Image.linear_gradient('L').rotate(-90).resize((n, H)); ramp = ramp if ramp.getpixel((0, 5)) > 128 else ramp.transpose(Image.FLIP_LEFT_RIGHT)
    if part.width < W: m.paste(ramp, (part.width - n, 0))
    bg.paste(part, (0, 0), m)
    if who: 
        c = who.crop(who.getchannel('A').getbbox()); h = int(860 * K); c = c.resize((int(c.width * h / c.height), h), Image.LANCZOS); bg.paste(c, (int(245 * K) - c.width // 2, H - h), c)
    return bg


def head(art, who, K=2):
    """the phone page: a strip of 768 x 190, the middle 390 shows on a phone"""
    from PIL import Image
    W, H = 768 * K, 190 * K; art = art.convert('RGB'); x0, y0, x1, y1 = window(art, 768 / 260); part = art.crop((x0, y0, x1, y1)).resize((W, 260 * K), Image.LANCZOS).crop((0, 20 * K, W, 210 * K))
    if who:
        c = who.crop(who.getchannel('A').getbbox()); h = 300 * K; c = c.resize((int(c.width * h / c.height), h), Image.LANCZOS); part.paste(c, (int(W * .5 + 118 * K) - c.width // 2, 3 * K), c)
    return part


def hue(im):
    """the colour the picture is known by, 0 to 359: strong colours count, greys do not"""
    import numpy as np
    a = np.asarray(im.convert('RGB').resize((64, 64)).convert('HSV'), dtype=float).reshape(-1, 3); w = (a[:, 1] / 255) ** 2 * a[:, 2] / 255; t = a[:, 0] / 256 * 2 * np.pi
    return int(np.degrees(np.arctan2((w * np.sin(t)).sum(), (w * np.cos(t)).sum())) % 360)


def paper(names, night):
    """the page's paper in the colour of its picture"""
    from PIL import Image
    im = Image.open(os.path.join(SPRITES, names[0])); h = hue(im.crop((0, 0, im.width // 3, im.height * 2 // 3))); c = lambda s, l: f'hsl({h} {s}% {l}%)'
    v = dict(pap=c(24, 13), str=c(24, 17), crd=c(22, 21), lin=c(18, 32)) if night else dict(pap=c(42, 94), str=c(38, 91), crd=c(60, 99), lin=c(26, 81))
    return '.R.evp.evg{' + ''.join(f'--{k}:{x};' for k, x in v.items()) + '}'


@functools.lru_cache(None)
def _game(): return Game()


def swap(t, o):
    """Windows refuses while another page has the old file open: wait for it, it only reads for a moment"""
    for n in range(40):
        try: return os.replace(t, o)
        except PermissionError:
            if n == 39: raise
            time.sleep(.25)


def backdrop(kind, season=0, theme=''):
    """-> (computer picture, phone picture), names in sprites/. Made once per game version"""
    key = f'{kind}{season or ""}{theme}'; ver = os.path.basename(MAN).split('.')[0].split('_', 2)[2]; keep = json.load(open(KEEP)) if os.path.exists(KEEP) else {}
    names = (f'eventbg_{key}.jpg', f'eventhead_{key}.jpg')
    if keep.get(key, {}).get('version') != ver or not all(os.path.exists(os.path.join(SPRITES, n)) for n in names):
        p, L, who = look(kind, season, theme, _game())
        if not L or not L[0][0]: raise ValueError(f'no background in the game files for {key} (screen: {p})')
        s, n, art = L[0]; 
        for n_, im, q in ((names[0], wide(art, who), 84), (names[1], head(art, who), 86)):         # whole or not at all: boards are built side by side
            t = os.path.join(SPRITES, f'{os.getpid()}_{n_}'); im.save(t, quality=q); swap(t, os.path.join(SPRITES, n_))
        keep = json.load(open(KEEP)) if os.path.exists(KEEP) else {}
        
        keep[key] = dict(version=ver, screen=p, picture=n, character=bool(who)); t = KEEP + f'.{os.getpid()}'
        with open(t, 'w') as f: json.dump(keep, f, indent=1)
        swap(t, KEEP); print('background', key, '<-', n)
    return names


if __name__ == '__main__':          # python event_backdrop.py ActivePay SevenDayTask:1 LinkageActivity::Christmas
    for a in sys.argv[1:]:
        k, n, t = (a + '::').split(':')[:3]; print(a, backdrop(k, int(n or 0), t))
