"""The boards as a plain website (desktop). python scripts\\hub_design\\build_site.py  -> out_site/ ; serve with serve_site.py
Builds the same public boards the canvas gets (private live parts stripped), points pictures at local files, keeps only
pages reachable from the home, moves big tables into shared cached files, and stops on any missing page or picture."""
import time, hashlib, json, os, re, shutil, sys
ONLY = [a for a in sys.argv[1:] if not a.startswith('-')]      # python build_site.py index profile: only these pages again
sys.argv = [sys.argv[0], '--canvas']       # public build: the private parts are stripped exactly as for the canvas
import core, gen, links, newstart, p_one, site_share
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
assert core.MODE['canvas']
core.MODE['site'] = True          # a real website can carry '#relic=…' in a link; the canvas cannot

ROOT = core.ROOT
OUT = os.path.join(ROOT, 'out_site')
boards = {f: (t, fn, w, h) for _, items in gen.rows() for f, t, fn, w, h in items}
names = lambda: {url: name for name, url in p_one._blobs().items()}      # grows while the pages are built: pictures the canvas does not have
NAMES = {'You_Home': 'index', 'You_Profile': 'profile', 'Wardrobe_A': 'wardrobe', 'Map_Explore': 'map', 'Map_Dishes': 'recipes',
         'Map_Gather': 'gather', 'Pets_Case': 'pets', 'Relics_Page': 'relics', 'Companions_Wall': 'companions', 'Gear_Forge': 'gear',
         'Spell_Book': 'skills', 'Tier_List': 'tier-list', 'Prayer_Page': 'prayer', 'Event_Page': 'event', 'Chest': 'storage',
         'Market': 'ledger', 'Wiki': 'wiki', 'Classes_Page': 'classes', 'Skills_Page': 'class-skills'}
PAGE = re.compile(r'\b([A-Z][A-Za-z_]*_[LD])\.dc\.html')


def address(board):
    base, side = board[:-2], board[-1]
    return NAMES.get(base, base.lower().replace('_', '-')) + ('-night' if side == 'D' else '') + '.html'


def build(b):
    """One board, in a worker: its page, its size, and the pictures the canvas does not have."""
    t, fn, w, h = boards[b + '.dc.html']; f = b + '.dc.html'
    return links.connect(f, core.board(t, fn(), w, h)), w, h, p_one._blobs()


def some(want):
    """Only these pages (by address, without .html), into the site that is already there."""
    todo = [f'{n}_{s}' for n in NAMES for s in 'LD' if address(f'{n}_{s}')[:-5].replace('-night', '') in want]
    with ProcessPoolExecutor(4) as pool: made = list(pool.map(build, todo))
    for *_, more in made: p_one._blobs().update(more)
    return {b: m[:3] for b, m in zip(todo, made)}


def reachable():
    """Every board a visitor can get to from the home, by day or by night. Known pages are built side by side; one that no page leads to is left out."""
    known = [f'{n}_{s}' for n in NAMES for s in 'LD' if f'{n}_{s}.dc.html' in boards]
    with ProcessPoolExecutor(4) as pool: made = dict(zip(known, pool.map(build, known)))
    todo, pages = ['You_Home_L', 'You_Home_D'], {}
    while todo:
        b = todo.pop()
        if b in pages: continue
        if b + '.dc.html' not in boards: raise SystemExit(f'a page links to {b}, which is not built')
        html, w, h, more = made.get(b) or build(b)
        p_one._blobs().update(more); pages[b] = (html, w, h); todo += [m for m in PAGE.findall(html) if m not in pages]
    return pages


def picture(name):
    for d in ('sprites', os.path.join('out_canvas', 'assets')):
        p = os.path.join(ROOT, d, name)
        if os.path.exists(p): return p
    raise SystemExit('no local file for ' + name)


def webp(src):
    """The picture re-encoded, kept between builds; None when that would not save anything."""
    cached = os.path.join(ROOT, 'out', 'webp', hashlib.sha256(open(src, 'rb').read()).hexdigest()[:16] + '.webp')
    if not os.path.exists(cached):
        os.makedirs(os.path.dirname(cached), exist_ok=True)
        Image.open(src).convert('RGBA').save(cached, quality=88, method=4)
    return open(cached, 'rb').read() if os.path.getsize(cached) < os.path.getsize(src) * 0.85 else None


def avif(src, now, name):
    """A picture as AVIF when that is smaller than what would be sent otherwise (moving ones stay moving); kept between builds."""
    cached = os.path.join(ROOT, 'out', 'avif', hashlib.sha256(open(src, 'rb').read()).hexdigest()[:16] + f'-{STILL}-{MOVING}-0.avif')
    if not os.path.exists(cached):
        os.makedirs(os.path.dirname(cached), exist_ok=True)
        im = Image.open(src); frames, ms = [], []
        for i in range(getattr(im, 'n_frames', 1)):
            im.seek(i); f = im.convert('RGBA'); ms.append(im.info.get('duration', 100))
            frames.append(f)
        more = dict(save_all=True, append_images=frames[1:], duration=ms, loop=0) if len(frames) > 1 else {}
        frames[0].save(cached + '.part', 'AVIF', quality=MOVING if more else STILL, speed=6, **more)
        os.replace(cached + '.part', cached)
    return open(cached, 'rb').read() if os.path.getsize(cached) < now * 0.92 else None


STILL, MOVING = 55, 45      # AVIF quality: still pictures, moving ones
# never change a picture's size here: pages cut sheets by pixel (a smaller skill sheet broke the prayer, 28 Dec)


def shared(html, data):
    """Big tables and pictures written into a page become their own files: the browser keeps them for the next page."""
    def one(m):
        name, val = m[1], m[2]
        if len(val) < 20000: return m[0]
        if val[0] in '{[':
            try: json.loads(val)
            except ValueError: return m[0]
        elif not re.fullmatch(r"'[^'\\]*'", val): return m[0]
        key = 'd' + hashlib.sha256(val.encode()).hexdigest()[:10]
        data[key] = f'window.{key}={val};'
        need.append(key)
        return f'const {name} = window.{key};'
    need = []
    html = re.sub(r"^(const LIVEAT = '[^']*'), LIVEPACK = (\{.*\});$", r'\1;\nconst LIVEPACK = \2;', html, flags=re.M)
    html = re.sub(r'^const (\w+) = ([\{\[\'].*);$', one, html, flags=re.M)
    tags = ''.join(f'<script src="d/{k}.js"></script>\n' for k in dict.fromkeys(need))
    return html.replace('<script src="./support.js"></script>\n', '<script src="./support.js"></script>\n' + tags, 1)


ARROW = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5.500M11.500 5.500L5 12l6.500 6.500"/></svg>'
BAR = re.compile(r'<a class="(hm|vhm|find)" href="([\w-]+\.html)" aria-label="Back to (the home|your profile)"')


def back(html, name, night):
    """A back button left of the home button on every page but the home itself; site.js takes you to where you came from."""
    from p_relics3 import HOME
    if name.startswith(('index', 'profile')):      # the profile stands over the home, but wears the bar every page has
        at = '<section class="{{whlc}}" aria-label="Your full setup"><header>'
        if html.count(at) != 1: raise SystemExit(f'{name}: the profile has no bar')
        return html.replace(at, at + f'<a class="phm" href="{"index-night.html" if night else "index.html"}" data-back="1" aria-label="Back" title="Back">{ARROW}</a><button class="phm" onClick="{{{{shutMe}}}}" aria-label="Back to the home" title="Home">{HOME}</button><b class="prt">Profile</b>')
    found = list(BAR.finditer(html))
    if len(found) != 1: raise SystemExit(f'{name}: {len(found)} home buttons, expected 1')
    m = found[0]; home = 'index-night.html' if night else 'index.html'; btn = f'<a class="{m[1]}{" bkh" if m[1] != "find" else ""}" href="{home}" data-back="1" aria-label="Back" title="Back">{ARROW}</a>'
    if m[1] == 'find':          # a round button with its name under it
        a = html.rindex('<div class="tl">', 0, m.start()); return html[:a] + '<div class="tl">' + btn + '<em>Back</em></div>' + html[a:]
    if m[3] == 'your profile':  # the wardrobe only led back to the profile: that is what Back does now
        b = html.index('</a>', m.end()) + 4; return html[:m.start()] + btn + f'<a class="{m[1]}" href="{home}" aria-label="Back to the home">{HOME}</a>' + html[b:]
    return html[:m.start()] + btn + html[m.start():]


def gacha_door(html, name):
    """Website only: the home's Relic gacha leads to its page (gacha.py), for the day and for the night."""
    if not name.startswith('index'): return html
    html, n = re.subn(r'<a href="#"(?=[^>]*aria-label="Aeonic Gacha: Relic gacha")', f'<a href="{"gacha-night.html" if "night" in name else "gacha.html"}"', html)
    if n != 1: raise SystemExit(f'{name}: {n} doors to the relic gacha')
    return html


def main():
    pages = some(ONLY) if ONLY else reachable(); blobs = names()
    if not ONLY: shutil.rmtree(OUT, ignore_errors=True)
    for d in ('img', 'd'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
    used, data = {}, {}

    def put(name):
        """Copy one file into the site, pictures as WebP when that is smaller; returns the name it has there."""
        if name not in used:
            src = picture(name)
            stem, ext = os.path.splitext(name)
            used[name] = name
            if ext in ('.js', '.json', '.css'):
                open(os.path.join(OUT, 'img', name), 'w', encoding='utf-8', newline='').write(local(open(src, encoding='utf-8').read()))
            else:
                small = webp(src) if ext in ('.png', '.jpg') else None
                now = len(small) if small else os.path.getsize(src)
                smaller = avif(src, now, name) if ext in ('.png', '.jpg', '.webp') and now > 8_000 else None
                if smaller or small:
                    used[name] = stem + '_' + ext[1:] + ('.avif' if smaller else '.webp')
                    open(os.path.join(OUT, 'img', used[name]), 'wb').write(smaller or small)
                else:
                    shutil.copyfile(src, os.path.join(OUT, 'img', name))
        return used[name]

    def local(text):
        def one(m):
            if m[0] not in blobs: raise SystemExit('unknown picture ' + m[0])
            return 'img/' + put(blobs[m[0]])
        return re.sub(r'/_blob/[0-9a-f]{32}', one, text)

    sizes = {}
    for b, (html, w, h) in sorted(pages.items()):
        html = PAGE.sub(lambda m: address(m[1]), html)
        if '.dc.html' in html: raise SystemExit(f'{b}: a link is put together at run time and was not renamed: '
                                                + html[max(0, html.index(".dc.html") - 80):html.index(".dc.html") + 20])
        side = 'night' if b.endswith('_D') else 'day'
        html = re.sub(r"viewBox='0 0 (780|552) 26'", r"viewBox='0 0 \1 26' preserveAspectRatio='none'", html)      # the relic case's wooden top stretches with the page
        html = site_share.join(html, address(b)[:-5].replace('-night', ''))      # what is yours, the same on every page
        html = local(shared(back(html, address(b), side == 'night'), data))
        html = gacha_door(html, address(b))
        html = html.replace('</head>', f'<link rel="stylesheet" href="site.css">\n<link rel="stylesheet" href="site_frame.css">\n<script src="me.js"></script>\n<script src="site.js" data-page="{address(b)[:-5].replace('-night', '')}" data-w="{w}" data-h="{h}" data-side="{side}"></script>\n</head>', 1)
        open(os.path.join(OUT, address(b)), 'w', encoding='utf-8', newline='').write(html)
        sizes[address(b)] = len(html.encode())
    for k, v in data.items():
        open(os.path.join(OUT, 'd', k + '.js'), 'w', encoding='utf-8', newline='').write(local(v))
    shutil.copyfile(os.path.join(ROOT, 'out', 'project', 'support.js'), os.path.join(OUT, 'support.js'))
    for f in ('site.css', 'site_frame.css', 'site.js', 'me.js'):
        shutil.copyfile(os.path.join(ROOT, f), os.path.join(OUT, f))
    m = os.path.join(OUT, 'me.js'); t = open(m, encoding='utf-8').read().replace("'BUILD'", repr(time.strftime('%y%m%d%H%M'))); t = site_share.tables(t); open(m, 'w', encoding='utf-8', newline='').write(t)      # figures kept in the browser are worked out again after a build
    if not os.path.isdir(os.path.join(ROOT, 'gacha_site')): raise SystemExit('run gacha.py first')
    shutil.copytree(os.path.join(ROOT, 'gacha_site'), OUT, dirs_exist_ok=True)
    shutil.copytree(os.path.join(ROOT, 'start_site'), OUT, dirs_exist_ok=True)      # newstart.py
    for f in ('gacha.html', 'gacha-night.html'):
        p = os.path.join(OUT, f); t = open(p, encoding='utf-8').read().replace('</head>', f'<link rel="stylesheet" href="site.css">\n<script src="me.js"></script>\n<script src="site.js" data-page="gacha" data-w="1440" data-h="900" data-side="{"night" if "night" in f else "day"}"></script>\n</head>', 1)
        open(p, 'w', encoding='utf-8', newline='').write(t)
    if os.path.exists(os.path.join(OUT, 'wardrobe.html')): print('clothes', newstart.clothes(OUT))
    for n, s in sorted(sizes.items()):
        print(f'{n:28s} {s // 1024:5d} KB')
    print(len(sizes), 'pages,', len(used), 'pictures,', len(data), 'shared files')


if __name__ == '__main__':
    main()
