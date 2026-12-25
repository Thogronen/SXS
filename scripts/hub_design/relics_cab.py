"""Everything the relic cabinet shows -> relics_cab.json + sprites (relic sheet, chests, island banners). Values: relics_modes.json (bosses, packs, five events) and the site's Arena values; simulated."""
import released
import csv, glob, json, os, re, sqlite3, subprocess, sys, tempfile
from PIL import Image
from core import ICONS, SPRITES
from relics_data import ELEM, CLS, Q, load, line, CN
HERE = os.path.dirname(os.path.abspath(__file__)); SXS = os.path.dirname(os.path.dirname(HERE))
MODES = ['bosses', 'packs', 'starfrost', 'crucible', 'conquest', 'tyrant', 'invasion', 'arena']; CELL, COLS = 92, 24
GOLD = [6560, 6561, 6562, 6563, 6564, 6565, 6566, 6567, 6573, 6574, 6575, 6579, 6580, 6581, 6585, 6586, 6587]; ORANGE = [6550, 6551, 6552, 6553, 6554, 6555, 6556, 6557, 6570, 6571, 6572, 6576, 6577, 6578, 6582, 6583, 6584]
ABC = ''.join(chr(c) for c in range(35, 127) if c not in (34, 92, 60, 38)); B = len(ABC)


def enc(v): v = max(0, min(B * B - 1, v + 400)); return ABC[v // B] + ABC[v % B]


def build(owned):
    page, A = load('relics')['page'], load('relic_values'); R = A['relics']
    if os.environ.get('STANDIN'): M = {i: {m: {c: dict(r=r, sets=x['sets'] if 'sets' in x else A['sets'][i]['PvE'][c]) for c, r in x['PvE'].items()} for m in MODES[:-1]} for i, x in A['values'].items()}      # layout tests only
    else: M = json.load(open(os.path.join(HERE, 'relics_modes.json')))
    val = lambda i, m, c: A['values'][str(i)]['PvP'][line(i, c)] if m == 'arena' else M[str(i)][m][line(i, c)]['r']
    sval = lambda i, m, c, s: A['sets'][str(i)]['PvP'][line(i, c)].get(s) if m == 'arena' else M[str(i)][m][line(i, c)]['sets'].get(s)
    keep, best, tops, count = set(map(str, owned)), set(), [], []
    for i in range(8):
        tops.append([]); count.append([sum(1 for r in R.values() if r['element'] == e and r['region'] % 99 <= i) for e in ELEM])
        for m in MODES:
            tops[-1].append([]);
            for c in CLS:
                if m == 'arena' and not i: tops[-1][-1].append(None); continue
                v = val(i, m, c); row = []
                for e in ELEM:
                    ids = [x for x in v if R[x]['element'] == e]
                    for k in (0, 6): keep |= set(sorted(ids, key=lambda x: -v[x][k])[:9])
                    own = [x for x in ids if R[x]['region'] != 99]; row.append([max(1, max(v[x][k] for x in own)) for k in (0, 6)])
                tops[-1][-1].append(row)
                S = {s: sval(i, m, c, s) for s in (str(x['id']) for x in page['sets'])}; best |= set(sorted((s for s in S if S[s] and s != '0'), key=lambda s: -S[s][1])[:6])
    sets = {str(s['id']): s for s in page['sets']}; mine = {s for s, x in sets.items() if len(set(x['pieces']) & set(owned)) > 1}; best = sorted((s for s, x in sets.items() if all(R.get(str(q), {'region': 99})['region'] != 99 for q in x['pieces'])), key=int); keep |= {x for x in R if R[x]["region"] != 99}      # all 1,330; the four old event relics have one special stat and no rating
    for s in best: keep |= set(map(str, sets[s]['pieces']))
    keep = sorted((x for x in keep if x in R), key=lambda x: (R[x]['region'], ELEM.index(R[x]['element']), x))
    con = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)
    st = {x[1]: x[2] for x in csv.reader(open(released.path('data/game_names.csv'), encoding='utf-8-sig')) if x[0] == 'stat'}
    coll = [dict(id=a, m=b, t=t, s=json.loads(x)) for a, b, x, t in con.execute('select ChestGachaId,MapClassId,ChestGachaItems,Subtitle_en from TbTreasureGachaInfo order by ChestGachaId')]
    pick = {}
    for x, ch, n in con.execute("select f.item_id,f.row_id,i.name from item_flows f join items i on i.id=f.row_id where f.source_table='TbChestInfo' and f.item_id between 61000 and 63000 order by f.row_id desc"): pick[str(x)] = [int(ch), n]
    # Power: the game's own rating rules (scripts/rating.py) on this relic's stats
    sys.path.insert(0, os.path.join(SXS, 'scripts')); os.chdir(SXS); import rating, region_characters
    reg = region_characters.build(); t = tempfile.mktemp('.json'); json.dump({str(k): v for k, v in reg.items()}, open(t, 'w')); EFF = json.loads(subprocess.run(['node', os.path.join(HERE, 'relics_eff.mjs'), t], capture_output=True, text=True, check=True).stdout); os.remove(t)
    import tier_page; RL = [x[4][2] for x in tier_page.ISLANDS]      # top relic level per island
    base = [[round(sum(EFF[str(i)][line(i, c)][p] * w for p, w in (('BaseAttack', 2.5), ('BaseDefence', 2.5), ('BaseMaxHp', .5), ('BaseSpeed', 3.125)))) for c in CLS] for i in range(8)]
    relics, vals = [], {}
    for n, x in enumerate(keep):
        r = R[x]; a, b = (json.loads(z)[0] for z in con.execute('select LevelPropTypes, StarPropTypes from TbTreasureInfo where ClassId=?', (int(x),)).fetchone()); p = page['relics'][x]
        num = [[re.search(r'\+[\d.,]+%?', y).group(0)[1:] for y in re.split(r', (?=[A-Za-z])', q)] for q in p['s']]; pc = num[0][0].endswith('%'); num = [[float(y.replace(',', '').rstrip('%')) for y in s] for s in num]
        w, ref, sort = rating.CFG[a][0], rating.CFG[a][1], rating.CFG[a][2]
        # weight of the main stat: a number per point, or a share of (one or all of) your base stats per percent
        pw = [0, w * rating.CFG[ref[0]][0] if ref and len(ref) == 1 else 0, a] if ref and len(ref) == 1 else [1, w, a] if ref else [2, w, a]
        task = ''
        if p.get('task'): task = re.sub(r'\s*\ufffd', ' ', re.sub(r', [^,]*\+[\d.,]+%?\.?$', '', p['task'][1].split('. ', 1)[1])).replace('day(s)', 'day').replace('level(s) up for', 'level gained on').replace('(s)', '').replace('  ', ' ').replace('1 Rolla mining', 'time you mine Rolla').replace('1 Raw Ore mining', 'time you mine Raw Ore').replace('1 Chrono Sand mining', 'time you mine Chrono Sand').replace('4 exploration completed', '4 explorations completed').replace('2 skill ascension completed', '2 skill ascensions').replace('1 day of', 'day of').replace('1 level gained', 'level gained')
        g = next((k for k, q in enumerate(coll) if int(x) in q['s']), 0)
        relics.append(dict(id=int(x), n=r['name'], q=Q.index(r['quality']), e=ELEM.index(r['element']), r=r['region'], a=st[a], b=st[b], v=num, pc=int(pc), pw=pw, task=task, s=n, g=g, ch=GOLD[g] if r['quality'] == 'Gold' else ORANGE[g], pk=pick.get(x, 0)))
        rows = []
        for i in range(8):
            rows.append('' if i < r['region'] % 99 else ''.join('' if m == 'arena' and not i else ''.join(enc(z) for z in (val(i, m, c).get(x) or [0] * 7)) for m in MODES for c in (CLS if i else ('Shushi', 'Huwei'))))
        vals[x] = rows
    for r in relics:      # share of a base stat needs that stat's own size per island and class
        if r['pw'][0] == 0: k = 'Base' + re.sub('^Base|Rate$|Percent$', '', r['pw'][2]); r['pw'] = [0, r['pw'][1], ['BaseAttack', 'BaseDefence', 'BaseMaxHp', 'BaseSpeed'].index(k)]
        else: r['pw'] = r['pw'][:2]
    eff = [[[EFF[str(i)][line(i, c)][p] for p in ('BaseAttack', 'BaseDefence', 'BaseMaxHp', 'BaseSpeed')] for c in CLS] for i in range(8)]
    out = dict(relics=relics, vals=vals, abc=ABC, top=tops, count=count, eff=eff, base=base, isl=[dict(n=q['name'], lv=q['level'], rl=RL[z], cls=c) for z, (q, c) in enumerate(zip(page['islands'], CN))],
               coll=[dict(m=q['m'], t=q['t']) for q in coll], cost=[[r[0] for r in con.execute('select PieceCount from TbTreasureUpgradeInfo where Quality=? and Star<6 order by Star', (q,))] for q in Q], uni=[40, 60, 80, 120],
               sets=[dict(id=int(s), n=sets[s]['name'], e=ELEM.index(sets[s]['el']) if sets[s]['el'] in ELEM else -1, r=sets[s]['island'], p=sets[s]['pieces'], b=[[st[k] + ' +' + f'{100 * v:.1f}%' for k, v in z.items()] for z in sets[s]['steps']],
                          v=[[[(lambda w: w[1] if w else 0)(None if m == 'arena' and not i else sval(i, m, c, s)) for c in CLS] for m in MODES] if i >= sets[s]['island'] else 0 for i in range(8)]) for s in best])
    json.dump(out, open(os.path.join(HERE, 'relics_cab.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    sheet = Image.new('RGBA', (COLS * CELL, -(-len(relics) // COLS) * CELL))
    for r in relics:
        im = Image.open(os.path.join(ICONS, 'relics', f'{r["id"]}.png')).convert('RGBA'); im = im.crop(im.getchannel('A').point(lambda a: 255 if a > 40 else 0).getbbox())
        area = sum(im.getchannel('A').histogram()[41:]); k = min((CELL - 6) / max(im.size), (.52 * CELL * CELL / area) ** .5); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); n = r['s']
        sheet.alpha_composite(im, (n % COLS * CELL + (CELL - im.width) // 2, n // COLS * CELL + (CELL - im.height) // 2))
    sheet.save(os.path.join(SPRITES, 'relic_sheet2.webp'), quality=78, alpha_quality=70, method=6)
    ch = sorted({r['ch'] for r in relics} | {r['pk'][0] for r in relics if r['pk']}); s2 = Image.new('RGBA', (8 * 132, -(-len(ch) // 8) * 132))
    for n, c in enumerate(ch):
        im = Image.open(os.path.join(ICONS, 'items', f'{c}.png')).convert('RGBA'); im = im.crop(im.getchannel('A').getbbox()); im.thumbnail((130, 130), Image.LANCZOS); s2.alpha_composite(im, (n % 8 * 132 + (132 - im.width) // 2, n // 8 * 132 + (132 - im.height) // 2))
    s2.save(os.path.join(SPRITES, 'relic_chests.webp'), quality=85, method=6)
    b2 = Image.new('RGB', (560, 8 * 190))
    for n, m in enumerate((11, 12, 13, 14, 17, 19, 21, 23)): im = Image.open(os.path.join(os.environ['TEMP'], 'cb', f'ImgBg_CollectBook_Map_{m}.png')).convert('RGB').crop((12, 12, 745, 246)); im = im.resize((595, 190), Image.LANCZOS).crop((0, 0, 560, 190)); b2.paste(im, (0, n * 190))
    b2.save(os.path.join(SPRITES, 'relic_banners.jpg'), quality=86)
    json.dump(ch, open(os.path.join(HERE, 'out', 'chests.json'), 'w'))
    return len(relics), len(best), sheet.size, os.path.getsize(os.path.join(HERE, 'relics_cab.json')) // 1024, {f: os.path.getsize(os.path.join(SPRITES, f)) // 1024 for f in ('relic_sheet2.webp', 'relic_chests.webp', 'relic_banners.jpg')}


if __name__ == '__main__':
    from p_setup import RELICS
    print(build(RELICS))
