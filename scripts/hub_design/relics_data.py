"""Data and art for the relics page: relics_page.json, one picture sheet, the workshop backdrop. Reads the site's relic values and the tables; writes only in this folder.
Values: fight value of a relic at 0-6 stars, per island, against monsters or in the Arena, per class (simulated)."""
import released
import csv, glob, json, os, re, sqlite3
from PIL import Image, ImageFilter
from core import ICONS, SPRITES
from p_one import HS
HERE = os.path.dirname(os.path.abspath(__file__)); SXS = os.path.dirname(os.path.dirname(HERE)); PUB = os.path.join(SXS, 'site', 'public', 'data')
ELEM = ['Wind', 'Water', 'Fire', 'Light', 'Dark']; CLS = ['Shushi', 'Xianzhe', 'Huwei', 'Doushi']; Q = ['Blue', 'Purple', 'Orange', 'Gold']
from p_setup import P3
CN = [i['cls'] for i in P3.data()['isl']]
CELL, COLS = 92, 20
load = lambda k: json.load(open(max(glob.glob(os.path.join(PUB, k + '.*.json')), key=os.path.getmtime), encoding='utf-8'))


def line(i, c): return c if i else 'Fashi' if c in ('Shushi', 'Xianzhe') else 'Zhanshi'      # Verdantglade: the class you came from


def build(owned):
    V = load('relic_values'); page = load('relics')['page']; R = V['relics']; keep = set(map(str, owned))
    for i, modes in V['values'].items():
        for rows in modes.values():
            for r in rows.values():
                for e in ELEM:
                    ids = [x for x in r if R[x]['element'] == e]
                    for k in (0, 3, 6): keep |= set(sorted(ids, key=lambda x: -r[x][k])[:10])
    sets = {s['id']: s for s in page['sets']}; best = set()
    for i, modes in V['sets'].items():
        for rows in modes.values():
            for r in rows.values(): best |= {int(s) for s in sorted((s for s in r if s != '0'), key=lambda s: -r[s][1])[:8]}
    mine = {s for s, x in sets.items() if len(set(map(str, x['pieces'])) & set(map(str, owned))) > 1}
    best = {s for s in best | mine if s in sets}
    for s in best: keep |= set(map(str, sets[s]['pieces']))
    keep = sorted((x for x in keep if x in R), key=lambda x: (R[x]['region'], ELEM.index(R[x]['element']), x))
    con = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)
    st = {x[1]: x[2] for x in csv.reader(open(released.path('data/game_names.csv'), encoding='utf-8-sig')) if x[0] == 'stat'}
    relics, vals = [], {}
    for n, x in enumerate(keep):
        r = R[x]; a, b = con.execute('select LevelPropTypes, StarPropTypes from TbTreasureInfo where ClassId=?', (int(x),)).fetchone()
        p = page['relics'][x]; num = [[re.search(r'\+[\d.,]+%?', y).group(0)[1:] for y in s.split(', ') if '+' in y] for s in p['s']]
        num = [[float(y.replace(',', '').rstrip('%')) for y in s] + [any(z.endswith('%') for z in s[:1])] for s in ([re.search(r'\+[\d.,]+%?', y).group(0)[1:] for y in re.split(r', (?=[A-Za-z])', q)] for q in p['s'])]
        task = ''
        if p.get('task'): task = re.sub(r'\s*\ufffd|\s*�', ' ', re.sub(r', [^,]*\+[\d.,]+%?\.?$', '', p['task'][1].split('. ', 1)[1])).replace('day(s)', 'day').replace('level(s) up for', 'level gained on').replace('(s)', '').replace(' (s)', '').replace('  ', ' ').replace('1 Rolla mining', 'time you mine Rolla').replace('1 Raw Ore mining', 'time you mine Raw Ore').replace('1 Chrono Sand mining', 'time you mine Chrono Sand').replace('4 exploration completed', '4 explorations completed').replace('2 skill ascension completed', '2 skill ascensions').replace('1 day of', 'day of').replace('1 level gained', 'level gained')
        relics.append(dict(id=int(x), n=r['name'], q=Q.index(r['quality']), e=ELEM.index(r['element']), r=r['region'], a=st[json.loads(a)[0]], b=st[json.loads(b)[0]], v=[[s[0], s[1]] for s in num], pc=int(num[0][2]), task=task, s=n))
        vals[x] = [[[(V['values'][str(i)][m][line(i, c)].get(x) or 0) for c in CLS] for m in ('PvE', 'PvP')] if i >= r['region'] % 99 else 0 for i in range(8)]
    # a relic that is a C whatever you do needs no numbers
    top = {(i, m, c, e, k): max([w[k] for y, w in V['values'][str(i)][m][line(i, c)].items() if R[y]['element'] == e and R[y]['region'] != 99] or [1]) for i in range(8) for m in ('PvE', 'PvP') for c in CLS for e in ELEM for k in (0, 6)}
    for x, w in vals.items():
        for i in range(8):
            if w[i] and all(max(q[0] / top[i, m, c, R[x]['element'], 0], q[6] / top[i, m, c, R[x]['element'], 6]) < .2 for m, y in zip(('PvE', 'PvP'), w[i]) for c, q in zip(CLS, y) if q) and int(x) not in owned: w[i] = 1
    tops = [[[[[top[i, m, c, e, k] for k in (0, 6)] for c in CLS] for m in ('PvE', 'PvP')] for i in range(8)] for e in ELEM]
    out = dict(relics=relics, vals=vals, top=tops, isl=page['islands'] and [dict(n=q['name'], lv=q['level'], cls=c) for q, c in zip(page['islands'], CN)],
               sets=[dict(id=s, n=sets[s]['name'], e=ELEM.index(sets[s]['el']) if sets[s]['el'] in ELEM else -1, q=Q.index(sets[s]['q']), r=sets[s]['island'], p=sets[s]['pieces'], b=[[st[k] + ' +' + f'{100 * v:.1f}%' for k, v in z.items()] for z in sets[s]['steps']],
                          v=[[[(lambda w: [w[1]] + w[0] if w else 0)(V['sets'][str(i)].get(m, {}).get(line(i, c), {}).get(str(s))) for c in CLS] for m in ('PvE', 'PvP')] if i >= sets[s]['island'] else 0 for i in range(8)]) for s in sorted(best)],
               cost=[[r[0] for r in con.execute('select PieceCount from TbTreasureUpgradeInfo where Quality=? and Star<6 order by Star', (q,))] for q in Q], uni=[40, 60, 80, 120])
    json.dump(out, open(os.path.join(HERE, 'relics_page.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    sheet = Image.new('RGBA', (COLS * CELL, -(-len(relics) // COLS) * CELL))
    for r in relics:
        im = Image.open(os.path.join(ICONS, 'relics', f'{r["id"]}.png')).convert('RGBA'); im = im.crop(im.getchannel('A').point(lambda a: 255 if a > 40 else 0).getbbox())
        area = sum(im.getchannel('A').histogram()[41:]); k = min((CELL - 6) / max(im.size), (.52 * CELL * CELL / area) ** .5)      # same amount of picture for all
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); n = r['s']
        sheet.alpha_composite(im, (n % COLS * CELL + (CELL - im.width) // 2, n // COLS * CELL + (CELL - im.height) // 2))
    sheet.save(os.path.join(SPRITES, 'relic_sheet.webp'), quality=78, alpha_quality=70, method=6)
    return len(relics), len(best), sheet.size


def room(night):
    """The upper room of the house, with the wall made taller so five shelves fit. Desk in front."""
    pan = Image.open(os.path.join(HS, 'panorama' + ('_night' if night else '') + '_bare.png')).convert('RGBA')
    k = 2.0; cut = lambda x0, y0, x1, y1: pan.crop((3250 + x0, 1850 + y0, 3250 + x1, 1850 + y1)).resize((round((x1 - x0) * k), round((y1 - y0) * k)), Image.LANCZOS)
    W, H = 1440, 900; bg = Image.new('RGBA', (W, H)); top, floor = cut(82, 262, 292, 312), cut(82, 500, 275, 574)
    wall = pan.getpixel((3250 + 110, 1850 + 480)); bg.paste(wall, (0, 0, W, H))
    from PIL import ImageDraw
    for x in range(0, W, top.width): bg.alpha_composite(top if x // top.width % 2 == 0 else top.transpose(Image.FLIP_LEFT_RIGHT), (x, 0))
    for x in range(0, W, floor.width): bg.alpha_composite(floor if x // floor.width % 2 == 0 else floor.transpose(Image.FLIP_LEFT_RIGHT), (x, H - floor.height))
    d = Image.open(os.path.join(HS, 'pieces', 'Desk.png')).convert('RGBA'); d = d.resize((round(d.width * 1.2), round(d.height * 1.2)), Image.LANCZOS)
    if night:
        r, g, b, a = d.split(); d = Image.merge('RGBA', (r.point(lambda v: v * .52), g.point(lambda v: v * .58), b.point(lambda v: v * .82), a))
    bg.alpha_composite(d, (112, H - 34 - d.height)); bg.convert('RGB').save(os.path.join(SPRITES, f'relic_room_{"night" if night else "day"}.jpg'), quality=88, optimize=True)


if __name__ == '__main__':
    from p_setup import RELICS
    print(build(RELICS)); room(False); room(True)
    import shutil; T = os.path.join(os.environ['TEMP'], 'stars')
    for a, b in (('ImgRelic_Star', 'q_rstar'), ('ImgRelic_StarMul', 'q_rstar6')): Image.open(os.path.join(T, a + '.png')).save(os.path.join(SPRITES, b + '.webp'), quality=95, method=6)
