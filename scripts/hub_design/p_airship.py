"""Airship notice banner. The card sits BEHIND the ship art (as in the game), so the frame itself cuts it: no measured corners.
Texts come from engine_cards.json (engine_cards.py = one run of the progression engine)."""
import json, re
from PIL import Image
from core import *
L, D = '', 'dk'
E = json.load(open(os.path.join(ROOT, 'engine_cards.json'), encoding='utf-8'))
DAY = {int(k): v for k, v in E['days'].items()}

SHIP_W, SHIP_H = 1205, 861
CARD = (425, 236, 430, 247)             # left, top, width, height: a few px under the frame on every side (the hole is 431-850 x 242-477)


def ship_img(night):
    flat = f'airship_front_{"night" if night else "day"}.png'      # extract_ship.py: the ship layer alone, billboard hole transparent
    NEEDED.add(flat)
    if MODE['canvas']: return json.load(open(BLOBS_FILE))[flat]
    return '../../sprites/' + flat


TONE = {'blue': ('#6cc3e6', '#2f86b8', '#ffffff'), 'yellow': ('#f6d35a', '#e2a92a', '#3a2a00'), 'red': ('#e0604c', '#b93a2a', '#ffffff')}
# One picture per message, all from the game: crop box (left, top, right, bottom), True = mirrored, so the empty side is left, where the words are.
# Islands: the game's own painting of each (Collection Book). There is no table that ties the billboard pictures to a message, so that choice is ours.
ISLE = {'Verdantglade': 11, 'Cinder Ridge': 12, 'Aqualis': 13, 'Loong Haven': 14, 'Aethyris': 17, 'Harpadia': 19, 'Ignis': 21, 'Aeperis': 23}
BOARD = 'home/Home_Dynamic_Airship/LargePoster_'
ART = {'opens': (BOARD + '1', (0, 0, 367, 160), False), 'rank': (BOARD + '2', (0, 0, 524, 228), False), 'rewards': (BOARD + '3', (0, 0, 524, 228), True),
       'boss': (BOARD + '4', (0, 0, 524, 228), True), 'fete': ('events/209', (0, 0, 736, 320), True)}


def art(name):
    """-> url of poster_<name>.jpg, cut to the billboard's shape."""
    flat = f'poster_{name}.jpg'; out = os.path.join(SPRITES, flat)
    if not os.path.exists(out):
        if name.startswith('isle'): im = Image.open(os.path.join(os.environ['TEMP'], 'cb', f'ImgBg_CollectBook_Map_{name[4:]}.png')).convert('RGB').crop((190, 12, 726, 245)); flip = False
        else:
            key, box, flip = ART[name]
            im = Image.open(os.path.join(SPRITES, 'event_209_head.jpg') if name == 'fete' else os.path.join(ICONS, key + '.png')).convert('RGB').crop(box)
        if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
        im.resize((688, 299), Image.LANCZOS).save(out, quality=88)
    NEEDED.add(flat)
    return json.load(open(BLOBS_FILE))[flat] if MODE['canvas'] else '../../sprites/' + flat


def grad(t):
    a, b, ink = TONE[t]
    return f'background:linear-gradient({a},{b});color:{ink}'


# ---------- cards from the engine: two fixed lines on the picture, one short line in the strip. The steps belong to the list below, not here. ----------
def msg(tone, pic, a, b, line):
    return dict(tone=tone, art=pic, a=a, b=b, line=line)


def c_push(d):
    e = DAY[d]; to = e['today'].replace('Push to ', ''); n = next(s for s in e['steps'] if s['id'] == 'clear')['how'].split(' ')[0]
    return dict(msg('blue', f'isle{next(v for k, v in ISLE.items() if to.startswith(k))}', 'Push to', to, f'{n} regions to clear'), day=d)


def c_rank(d):
    s = next(s for s in DAY[d]['steps'] if s['id'] == 'promote')
    return dict(msg('yellow', 'rank', 'Promote to', s['do'].replace('Promote to ', ''), 'First thing today'), day=d)


def c_notice(d, word, cut, pic, line):
    n = next(n for n in DAY[d]['notices'] if word in n['text']); i = n['text'].index(cut)
    return dict(msg(n['tone'], pic, n['text'][:i].strip(), n['text'][i:], line), day=d)


def c_region(name, days):
    """For everyone, whatever they own: old gear and its shards should go before the next region opens. Shown in the last week (user, 24 Dec)."""
    return msg('red', f'isle{ISLE[name]}', name, 'opens tomorrow' if days == 1 else 'opens today' if days < 1 else f'opens in {days} days', 'Sell or scrap old gear')


FETE = msg('red', 'fete', 'Starfrost Fete', 'until 8 January', '5 quests a day')


CSS_A = """
<style>
.sky{position:absolute;border-radius:18px;overflow:hidden;background:linear-gradient(#78b8e8,#cde8f6)}
.dk .sky{background:linear-gradient(#16223f,#2c3a5c)}
.stage{position:absolute;transform-origin:0 0;width:1205px;height:861px}
.stage>img{position:absolute;left:0;top:0;width:1205px;height:861px;max-width:none;pointer-events:none}
.bob{animation:bob 6s ease-in-out infinite}
@keyframes bob{0%,100%{translate:0 0}50%{translate:0 -8px}}
.scr{position:absolute;left:425px;top:236px;width:430px;height:247px;overflow:hidden}
.card{position:absolute;inset:0;font-family:'M PLUS Rounded 1c'}
.card.rot{opacity:0;animation:rot 24s infinite}
/* the next card fades in over the old one, which stays solid until it is covered. isolation keeps those layers inside the billboard, behind the frame */
.scr{isolation:isolate}
.fc{position:absolute;inset:0;overflow:hidden;background:#22335a;color:#fff}
.fc img{position:absolute;left:0;top:0;width:430px;height:187px;object-fit:cover}
.fc::after{content:'';position:absolute;left:0;right:0;top:0;height:187px;background:linear-gradient(rgba(16,22,44,0) 30%,rgba(16,22,44,.5) 58%,rgba(16,22,44,.84))}
.fc h2{position:absolute;z-index:1;left:24px;right:16px;bottom:71px;margin:0;font:900 39px/1.06 'M PLUS Rounded 1c';white-space:nowrap;text-shadow:0 2px 5px rgba(16,22,44,.75)}
.fc h2 span{display:block}
.st{position:absolute;left:0;right:0;bottom:0;height:60px;text-align:center;white-space:nowrap;font:800 32px/54px 'M PLUS Rounded 1c';box-shadow:inset 0 2px 0 rgba(255,255,255,.4)}
@media (prefers-reduced-motion:reduce){.bob{animation:none}}
.flag{position:absolute;left:560px;top:70px;width:52px;height:60px}
.flag::before{content:'';position:absolute;left:0;top:0;width:5px;height:60px;background:#6b4a2b}
.flag b{position:absolute;left:5px;top:0;width:46px;height:36px;background:#c8402f;color:#fff;font:900 26px/36px 'M PLUS Rounded 1c';text-align:center;clip-path:polygon(0 0,100% 0,82% 50%,100% 100%,0 100%)}
.acap{position:absolute;display:flex;flex-direction:column;gap:1px}
.acap b{font:900 15px 'M PLUS Rounded 1c'}
.acap span,.ttl span{font:600 13px 'Asap Condensed';color:var(--mut)}
.ttl{position:absolute;left:20px;top:14px;display:flex;align-items:baseline;gap:12px}
.ttl h3{margin:0;font:900 20px 'M PLUS Rounded 1c'}
.pa{position:absolute;background:var(--panel);border-radius:18px;box-shadow:0 3px 0 var(--lip),0 8px 24px rgba(0,0,0,.10);padding:14px 16px;display:flex;flex-direction:column;gap:7px;overflow:hidden}
.pa h3{margin:0;font:900 17px 'M PLUS Rounded 1c'}
.pa .sub{font:600 13px 'Asap Condensed';color:var(--mut)}
.nn{display:grid;grid-template-columns:12px 1fr auto;gap:2px 10px;align-items:center;background:var(--card);border-radius:12px;padding:8px 10px}
.nn .tn{width:12px;height:100%;min-height:30px;border-radius:4px;grid-row:span 2}
.nn b{font:800 14px 'M PLUS Rounded 1c'}
.nn .w{font:700 13px 'Asap Condensed';color:var(--mut)}
.nn .s{grid-column:2 / span 2;font:600 13px 'Asap Condensed';color:var(--mut)}
</style>
"""


def card(c, rot=None, every=7):
    a = f' rot" style="animation-delay:{rot * every}s' if rot is not None else ''
    return (f'<div class="card{a}"><div class="fc"><img src="{art(c["art"])}" alt=""><h2><span>{esc(c["a"])}</span><span>{esc(c["b"])}</span></h2></div>'
            f'<div class="st" style="{grad(c["tone"])}">{esc(c["line"])}</div></div>')


def stage(theme, inner, k, x, y, extra='', cls=''):
    return (f'<div class="stage {cls}" style="left:{x}px;top:{y}px;scale:{k}"><div class="scr">{inner}</div>'
            f'<img src="{ship_img(theme == D)}" alt="The airship">{extra}</div>')


def grid(theme, title, hint, items, note):
    k, cw, ch = .94, 456, 318
    out = f'<div class="ttl"><h3>{title}</h3><span>{hint}</span></div>'
    for i, (c, name, src) in enumerate(items):
        X, Y = 20 + (i % 3) * (cw + 16), 54 + (i // 3) * (ch + 72)
        out += (f'<div class="sky" style="left:{X}px;top:{Y}px;width:{cw}px;height:{ch}px">{stage(theme, card(c), k, round(-640.5 * k + cw / 2), round(-360 * k + ch / 2))}</div>'
                f'<div class="acap" style="left:{X}px;top:{Y + ch + 8}px;width:{cw}px"><b>{name}</b><span>{src}</span></div>')
    return CSS_A + f'<div class="R {theme}" style="width:1440px;height:900px">{out}{footer(note)}</div>'


def posters(theme):
    eng = lambda d: f'From the plan, server day {d}'
    return grid(theme, 'Airship cards', 'a headline and one short line. The steps are in the list below the home',
                [(c_push(8), 'Today\'s goal', eng(8) + ' · the picture is the island'), (c_rank(16), 'Rank up', eng(16)),
                 (c_region('Loong Haven', 7), 'A new region opens', 'In the last week, for everyone'),
                 (c_notice(14, 'Battle Pass', 'ends', 'rewards', 'Claim your rewards'), 'Something ends', eng(14)),
                 (FETE, 'Event', 'Event dates · the picture is the event\'s own'), (msg('red', 'boss', 'New boss in', 'the Crucible', 'From 26 December'), 'New boss', 'Example date, follows your server day')], 'Airship cards')


ROWS = [('Airship posters', [
    (f'{f}_{s}.dc.html', f'{t} · {"day" if s == "L" else "night"}', (lambda fn=fn, th=th: fn(th)), 1440, 900)
    for f, t, fn in [('Home_AirshipPosters', 'Airship poster cards', posters)]
    for s, th in [('L', L), ('D', D)]])]
