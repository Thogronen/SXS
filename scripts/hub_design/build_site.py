"""The boards as a plain website (desktop). python scripts\\hub_design\\build_site.py  -> out_site/ ; serve with serve_site.py
Builds the same public boards the canvas gets (private live parts stripped), points pictures at local files, keeps only
pages reachable from the home, moves big tables into shared cached files, and stops on any missing page or picture."""
import time, hashlib, json, os, re, shutil, sys
ONLY = [a for a in sys.argv[1:] if not a.startswith('-')]      # python build_site.py index profile: only these pages again
sys.argv = [sys.argv[0], '--canvas']       # public build: the private parts are stripped exactly as for the canvas
import core, gen, links, newstart, p_one, parts, responsive, site_share
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
assert core.MODE['canvas']
core.MODE['site'] = True          # a real website can carry '#relic=…' in a link; the canvas cannot

ROOT = core.ROOT
OUT = os.path.join(ROOT, os.environ.get('SXS_SITE_OUT', 'out_site'))      # update_hub.py builds beside the site and swaps when all is well
boards = {f: (t, fn, w, h) for _, items in gen.rows() for f, t, fn, w, h in items}
names = lambda: {url: name for name, url in p_one._blobs().items()}      # grows while the pages are built: pictures the canvas does not have
NAMES = {'You_Home': 'index', 'You_Profile': 'profile', 'Wardrobe_A': 'wardrobe', 'Map_Explore': 'map', 'Map_Dishes': 'recipes',
         'Map_Gather': 'gather', 'Pets_Case': 'pets', 'Relics_Page': 'relics', 'Companions_Wall': 'companions', 'Gear_Forge': 'gear',
         'Spell_Book': 'skills', 'Tier_List': 'tier-list', 'Prayer_Page': 'prayer', 'Event_Page': 'event', 'Hunt_Page': 'treasure-hunt', 'Season_Page': 'season-goals', 'Chest': 'storage',
         'Market': 'ledger', 'Wiki': 'wiki', 'Classes_Page': 'classes', 'Skills_Page': 'class-skills'}
PAGE = re.compile(r'\b([A-Z][A-Za-z_]*_[LD])\.dc\.html')
# one page for every screen (responsive.py): these computer boards are joined with their phone boards. A screen is added here once its two boards run one script.
RESPONSIVE = {'Event_Page': 'Event_Phone', 'Hunt_Page': 'Hunt_Phone', 'Season_Page': 'Season_Phone', 'Chest': 'Chest_Phone', 'Companions_Wall': 'Companions_Phone',
              'Gear_Forge': 'Gear_Phone', 'Market': 'Ledger_Phone', 'Map_Explore': 'Map_Phone', 'Map_Gather': 'Gather_Phone', 'Map_Dishes': 'Dishes_Phone', 'Pets_Case': 'Pets_Phone',
              'Prayer_Page': 'Prayer_Phone', 'Relics_Page': 'Relics_CasePhone', 'Spell_Book': 'Skills_Phone', 'Tier_List': 'Tier_Phone', 'Wardrobe_A': 'Wardrobe_Phone',
              'Wiki': 'Wiki_Phone', 'You_Profile': 'You_Phone', 'You_Home': 'Home_TodayPhone'}
OTHER = {p: d for d, p in RESPONSIVE.items()}      # a link to a phone board leads to the joined page
# the gacha's phone board is its own program: two files, and each sends a screen of the other shape across
APART = {'gacha': 'gacha-phone'}
PHONE_ONLY = {'Gacha_Phone': 'gacha-phone', 'Calendar_Phone': 'calendar'}
NAMES.update(PHONE_ONLY)
TO_OTHER = re.compile(r'\b(%s)_([LD])\.dc\.html' % '|'.join(sorted(OTHER, key=len, reverse=True)))


def switch(name):
    """The script that sends a screen to the other arrangement of this page, or nothing."""
    base = name[:-5].replace('-night', ''); end = ('-night' if '-night' in name else '') + '.html'
    pair = {**{d: (p, 'true') for d, p in APART.items()}, **{p: (d, 'false') for d, p in APART.items()}}.get(base)
    if not pair: return ''
    return (f"<script>(()=>{{const m=matchMedia('{responsive.PHONE}'),go=()=>{{if(m.matches==={pair[1]})location.replace('{pair[0]}{end}'+location.hash)}};go();m.addEventListener('change',go)}})()</script>\n")
TIP = "Component = (Base => class extends Base { renderVals() { if (!RSP.matches && this.state.tip === null) this.state = { ...this.state, tip: '0.0' }; return super.renderVals(); } })(Component);"


def address(board):
    base, side = board[:-2], board[-1]
    return NAMES.get(base, base.lower().replace('_', '-')) + ('-night' if side == 'D' else '') + '.html'


def build(b):
    """One board, in a worker: its page, its size, and the pictures the canvas does not have."""
    t, fn, w, h = boards[b + '.dc.html']; f = b + '.dc.html'
    body = fn()
    if b[:-2] in RESPONSIVE:
        pf = f'{RESPONSIVE[b[:-2]]}_{b[-1]}.dc.html'
        body = responsive.join(links.connect(pf, boards[pf][1]()), body, b[:-2], OTHER, TIP if 'Page' in b and b[:-2] in ('Event_Page', 'Hunt_Page', 'Season_Page') else '')
    html = re.sub(r'\bGacha_Phone_([LD])\.dc\.html', lambda m: 'gacha-night.html' if m[1] == 'D' else 'gacha.html', links.connect(f, core.board(t, body, w, h)))
    if b[:-2] in PHONE_ONLY: html = TO_OTHER.sub(lambda m: f'{OTHER[m[1]]}_{m[2]}.dc.html', html)
    return html, w, h, p_one._blobs()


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
    todo, pages = [f'{n}_{s}' for n in ('You_Home', 'Gacha_Phone') for s in 'LD'], {}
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


STILL, MOVING = 45, 45      # AVIF quality: still pictures, moving ones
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


SUNI = '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.300"/><path d="M12 2.500v2.200M12 19.300v2.200M2.500 12h2.200M19.300 12h2.200M5.300 5.300l1.500 1.500M17.200 17.200l1.500 1.500M5.300 18.700l1.500-1.500M17.200 6.800l1.500-1.500"/></svg>'
MOONI = '<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.600" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.500A8.500 8.500 0 0 1 9.500 4a8.500 8.500 0 1 0 10.500 10.500z"/></svg>'
TWOI = f'<span class="mdd">{MOONI}</span><span class="mdn">{SUNI}</span>'      # on the home, which turns by itself


def mode(html, name, night):
    """Light or dark, on every page (user, 1 Jan): a button in the bar beside Home, and by name in the phone's More. site.js does the turning."""
    from p_relics3 import HOME
    page = name[:-5].replace('-night', ''); to = page + ('' if night else '-night') + '.html'; say = 'Light mode' if night else 'Dark mode'; ic = SUNI if night else MOONI; n = 0
    btn = lambda c, inner=ic: f'<a class="{c} mdb" href="{to}" data-mode="1" aria-label="Light or dark" title="Light or dark">{inner}</a>'
    html = re.sub(r'<(a|label)([^>]*)>Day or night</\1>', lambda m: f'<a class="mdl" href="{to}" data-mode="1">' + (TWOI + '<span class="mdd">Dark mode</span><span class="mdn">Light mode</span>' if page in ('index', 'profile') else ic + say) + '</a>', html)
    if page in ('index', 'profile'):
        at = '<div class="tl"><label class="find nmb" for="nm"'
        if html.count(at) != 1: raise SystemExit(f'{name}: no place for light and dark')
        html = html.replace(at, '<div class="tl">' + btn('find', TWOI) + '<em>Light or dark</em></div>' + at); at = f'title="Home">{HOME}</button>'
        if html.count(at) != 1: raise SystemExit(f'{name}: the profile has no home button')
        return html.replace(at, at + btn('phm', TWOI))
    wide = max(html.find('<sc-if value="{{wide}}">'), 0); m = list(re.finditer(r'<a class="(hm|vhm|find)" href="index(?:-night)?\.html" aria-label="Back to the home".*?</a>(<em>Home</em></div>)?', html[wide:], re.S))
    if len(m) != 1: raise SystemExit(f'{name}: {len(m)} home buttons, expected 1')
    at = wide + m[0].end(); b = btn(m[0][1]); return html[:at] + (f'<div class="tl">{b}<em>{say}</em></div>' if m[0][2] else b) + html[at:]


def back(html, name, night):
    """A back button left of the home button on every page but the home itself; site.js takes you to where you came from."""
    from p_relics3 import HOME
    if name.startswith(('index', 'profile')):      # the profile stands over the home, but wears the bar every page has
        at = '<section class="{{whlc}}" aria-label="Your full setup"><header>'
        wide = max(html.find('<sc-if value="{{wide}}">'), 0)
        if html[wide:].count(at) != 1: raise SystemExit(f'{name}: the profile has no bar')
        return html[:wide] + html[wide:].replace(at, at + f'<a class="phm" href="{"index-night.html" if night else "index.html"}" data-back="1" aria-label="Back" title="Back">{ARROW}</a><button class="phm" onClick="{{{{shutMe}}}}" aria-label="Back to the home" title="Home">{HOME}</button><b class="prt">Profile</b>')
    wide = max(html.find('<sc-if value="{{wide}}">'), 0)          # a joined page: the phone arrangement has its own bars
    found = list(BAR.finditer(html, wide))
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
    if n < 1: raise SystemExit(f'{name}: no door to the relic gacha')
    return html


def fonts():
    """fonts_all.css is Google's own listing of our two fonts: 513 pieces, nearly all Japanese. Only the pieces with a letter the site uses stay."""
    pages = [os.path.join(OUT, f) for f in os.listdir(OUT) if f.endswith('.html')]; used = set()
    for d in (OUT, os.path.join(OUT, 'd'), os.path.join(OUT, 'img')):
        for f in os.listdir(d):
            if f.endswith(('.html', '.js')): used |= set(open(os.path.join(d, f), encoding='utf-8').read())
    used = {ord(c) for c in used if ord(c) > 126}; keep = []
    for name, face in re.findall(r'/\* (.*?) \*/\s*(@font-face \{.*?\})', open(os.path.join(ROOT, 'fonts_all.css'), encoding='utf-8').read(), re.S):
        span = [[int(x, 16) for x in r.split('-')] for r in re.findall(r'U\+([0-9A-Fa-f-]+)', face)]
        if name in ('latin', 'latin-ext') or any(r[0] <= u <= r[-1] for r in span for u in used): keep.append(re.sub(r'\s+', ' ', face))
    with open(os.path.join(OUT, 'fonts.css'), 'w', encoding='utf-8', newline='') as f: f.write('\n'.join(keep))
    for p in pages:
        t = open(p, encoding='utf-8').read(); t = re.sub(r'href="https://fonts\.googleapis\.com/css2[^"]*"', 'href="fonts.css"', t).replace('<link rel="preconnect" href="https://fonts.googleapis.com">', '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>')
        with open(p, 'w', encoding='utf-8', newline='') as f: f.write(t)
    print('font pieces', len(keep), os.path.getsize(os.path.join(OUT, 'fonts.css')) // 1024, 'KB')


def stamp():
    """the shared scripts and styles get a mark of their content in the address, so a browser keeps them until they change"""
    import hashlib
    mark = {f: hashlib.sha1(open(os.path.join(OUT, f), 'rb').read()).hexdigest()[:8] for f in os.listdir(OUT) if f.endswith(('.js', '.css'))}
    for f in os.listdir(OUT):
        if not f.endswith('.html'): continue
        p = os.path.join(OUT, f); t = open(p, encoding='utf-8', newline='').read()
        n = re.sub(r'(<(?:script|link)\b[^>]*?\b(?:src|href)=")(?:\./)?([\w.-]+\.(?:js|css))(")', lambda m: m[0] if m[2] not in mark else f'{m[1]}{m[2]}?v={mark[m[2]]}{m[3]}', t)
        if n != t: open(p, 'w', encoding='utf-8', newline='').write(n)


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
                open(os.path.join(OUT, 'img', name), 'w', encoding='utf-8', newline='').write(local(parts.FILES.get(name, lambda t: t)(open(src, encoding='utf-8').read())))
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
        html = parts.page(html, address(b))
        html = local(shared(html if b[:-2] in PHONE_ONLY else back(html, address(b), side == 'night'), data))
        html = gacha_door(html, address(b))
        html = re.sub(r'<a [^>]*>Day or night</a>', lambda m: '<a class="mdl" data-mode="1"' + m[0][2:].replace('Day or night', (SUNI if side == 'night' else MOONI) + ('Light mode' if side == 'night' else 'Dark mode')), html) if b[:-2] in PHONE_ONLY else mode(html, address(b), side == 'night')
        html = html.replace('</head>', f'<link rel="stylesheet" href="site.css">\n<link rel="stylesheet" href="site_frame.css">\n<script src="me.js"></script>\n<script src="site.js" data-page="{address(b)[:-5].replace('-night', '')}" data-w="{w}" data-h="{h}" data-side="{side}"></script>\n</head>', 1)
        if responsive.MARK in html or b[:-2] in PHONE_ONLY:      # the computer's frame styles and scaling only where the computer arrangement shows
            html = html.replace('href="site.css">', f'href="site.css" media="{responsive.WIDE}">').replace('href="site_frame.css">', f'href="site_frame.css" media="{responsive.WIDE}">').replace('<script src="site.js" ', '<script src="site.js" data-resp ')
        if 'name="viewport"' not in html: html = html.replace('<head>', '<head>\n<meta name="viewport" content="width=device-width,initial-scale=1">', 1)      # without it a phone lays the page out 980 wide
        html = html.replace('<head>', '<head>\n' + switch(address(b)), 1)
        open(os.path.join(OUT, address(b)), 'w', encoding='utf-8', newline='').write(html)
        sizes[address(b)] = len(html.encode())
    for k, v in data.items():
        open(os.path.join(OUT, 'd', k + '.js'), 'w', encoding='utf-8', newline='').write(local(v))
    shutil.copyfile(os.path.join(ROOT, 'out', 'project', 'support.js'), os.path.join(OUT, 'support.js'))
    for f in ('site.css', 'site_frame.css', 'site.js', 'me.js', 'parts.js'):
        shutil.copyfile(os.path.join(ROOT, f), os.path.join(OUT, f))
    m = os.path.join(OUT, 'me.js'); t = open(m, encoding='utf-8').read().replace("'BUILD'", repr(time.strftime('%y%m%d%H%M'))); t = site_share.tables(t); open(m, 'w', encoding='utf-8', newline='').write(t)      # figures kept in the browser are worked out again after a build
    m = os.path.join(OUT, 'parts.js'); t = open(m, encoding='utf-8').read().replace("'BUILD'", repr(time.strftime('%y%m%d%H%M'))); open(m, 'w', encoding='utf-8', newline='').write(t); parts.write(OUT)
    if not os.path.isdir(os.path.join(ROOT, 'gacha_site')): raise SystemExit('run gacha.py first')
    shutil.copytree(os.path.join(ROOT, 'gacha_site'), OUT, dirs_exist_ok=True)
    shutil.copytree(os.path.join(ROOT, 'start_site'), OUT, dirs_exist_ok=True)      # newstart.py
    for f in ('gacha.html', 'gacha-night.html'):
        p = os.path.join(OUT, f); t = mode(open(p, encoding='utf-8').read(), f, 'night' in f).replace('</head>', f'<link rel="stylesheet" href="site.css">\n<script src="me.js"></script>\n<script src="site.js" data-page="gacha" data-w="1440" data-h="900" data-side="{"night" if "night" in f else "day"}"></script>\n</head>', 1).replace('<head>', '<head>\n' + switch(f), 1)
        open(p, 'w', encoding='utf-8', newline='').write(t)
    if os.path.exists(os.path.join(OUT, 'wardrobe.html')): print('clothes', newstart.clothes(OUT))
    fonts(); stamp()
    for n, s in sorted(sizes.items()):
        print(f'{n:28s} {s // 1024:5d} KB')
    print(len(sizes), 'pages,', len(used), 'pictures,', len(data), 'shared files')


if __name__ == '__main__':
    main()
