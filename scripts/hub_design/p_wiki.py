"""The Wiki (home door "Owl: Wiki"): a plain reference book, search first (user, 25 Dec: "grounded, data-backed foundation").
Eight topics, one page each, not one page per thing (user, 25 Dec: gems is one page with tiers, sources and stats; islands, then their regions; a little character).
Reads only released data: data/wiki/public, data/sxs_public.db and map_data.json. Only things with in-game text. The boards hold everything they list."""
import collections, csv, datetime, hashlib, json, os, re, sqlite3
import p_setup as S, p_one as ONE, p_shrine, released
from p_relics3 import HOME
from p_cabinet import F1, F2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..'); PUB = os.path.join(ROOT, 'data', 'wiki', 'public')
Q = {'White': 0, 'Blue': 1, 'Purple': 2, 'Orange': 3, 'Mythic': 4, 'Divine': 5, 'Rainbow': 6}
MAPS = [11, 12, 13, 14, 17, 19, 21, 23]; GEMS = [('Ruby', 5000), ('Obsidian', 5100), ('Amethyst', 5200), ('Beryl', 5300), ('Sapphire', 5400), ('Moonstone', 5500), ('Citrine', 5600), ('Amber', 5700)]
SLOT = {'Sword': 'Weapon', 'Wand': 'Weapon', 'Shield': 'Off-Hand', 'Glove': 'Off-Hand', 'Book': 'Off-Hand', 'Ball': 'Off-Hand', 'Helmet': 'Helmet', 'Clothes': 'Armor', 'Boot': 'Boots'}; SLOTS = ['Weapon', 'Off-Hand', 'Helmet', 'Armor', 'Boots']
POS = {'Weapon': 'Weapon', 'SecondWeapon': 'Off-Hand', 'Helmet': 'Helmet', 'Clothes': 'Armor', 'Boot': 'Boots'}
INSIDE = [('boss', 'boss', 'bosses'), ('elite', 'elite', 'elites'), ('camp', 'camp', 'camps'), ('chest', 'chest', 'chests'), ('cave', 'cave', 'caves'), ('beetle', 'Golden Beetle puzzle', 'Golden Beetle puzzles'), ('portal', 'portal', 'portals'), ('gold', 'gold mine', 'gold mines'), ('iron', 'iron mine', 'iron mines'), ('sand', 'sand mine', 'sand mines')]
WORD = [(r'\bbase (Speed|Attack|HP|Defence) % \+', r'Base \1 +'), (r'\bAttack\b', 'ATK'), (r'\bDefence\b', 'DEF'), (r'\bSpeed\b', 'SPD'), (r'\(s\)', 's'), (r'\b1 (\w+)s of joining', r'\1 of joining'), (r'\b1 levels up\b', 'level up'), (r'\b1 ([A-Z][\w ]+?) minings', r'\1 mining'), (r'\.0%', '%')]
SRC = {'island prayer': 'relic wish', 'other': 'other rewards'}; CELL, COLS = 60, 40


def tidy(t, names={}):
    t = re.sub(r'\{item_(\d+)_name\}', lambda m: names.get(int(m[1]), 'item'), t or '')
    for a, b in WORD: t = re.sub(a, b, t)
    t = ' '.join(t.split()); return t[:1].upper() + t[1:]


def sheet(ids):
    from PIL import Image
    im = Image.new('RGBA', (COLS * CELL, -(-len(ids) // COLS) * CELL))
    for k, i in enumerate(ids):
        a = Image.open(os.path.join(ONE.ICONS, 'items', f'{i}.png')).convert('RGBA'); box = a.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox()
        if not box: continue
        a = a.crop(box); z = (CELL - 4) / max(a.size); a = a.resize((max(1, round(a.width * z)), max(1, round(a.height * z))), Image.LANCZOS); im.alpha_composite(a, (k % COLS * CELL + (CELL - a.width) // 2, k // COLS * CELL + (CELL - a.height) // 2))
    flat = f'wiki_sheet_{hashlib.sha256(im.tobytes()).hexdigest()[:8]}.webp'; o = os.path.join(ONE.SPRITES, flat)
    if not os.path.exists(o): im.save(o, quality=70, alpha_quality=75, method=6)
    return [ONE.url(flat), COLS, im.height // CELL]


_D = None
def data():
    global _D
    if _D: return _D
    rd = lambda *p: json.load(open(os.path.join(*p), encoding='utf-8'))
    E = [e for e in rd(PUB, 'entities.json') if e['name'] != 'Default']; L = rd(PUB, 'edges.json'); by = {e['key']: e for e in E}; L = [l for l in L if l['from'] in by or l['from'].startswith('region')]
    out, inn = collections.defaultdict(list), collections.defaultdict(list)
    for l in L:
        if l['from'] in by: out[l['from']].append(l)
        inn[l['to']].append(l)
    con = sqlite3.connect('file:' + released.path('data/sxs_public.db') + '?mode=ro', uri=True)
    num = lambda k: int(k.split(':')[1].split('/')[0]); names = {num(e['key']): e['name'] for e in E if e['key'].startswith('item:')}; ids = {}
    for e in E:
        if e['key'].startswith('item:'): ids.setdefault(e['name'], num(e['key']))
    imgs, at = [], {}
    def pic(i):
        if i is None: return None
        if i not in at:
            at[i] = len(imgs) if os.path.exists(os.path.join(ONE.ICONS, 'items', f'{i}.png')) else None
            if at[i] is not None: imgs.append(i)
        return at[i]
    of = lambda k: sorted((e for e in E if e['kind'] == k), key=lambda e: (-Q.get(e.get('quality'), 0), e['name'], e['key']))
    words = lambda e: [SRC.get(x, x) for x in e.get('sources', [])]
    stat = {x[1]: x[2] for x in csv.reader(open(released.path('data/game_names.csv'), encoding='utf-8-sig')) if x[0] == 'stat'}
    sn = lambda k: tidy(stat.get(k, k), names); pct = lambda v: f'{v / 100:,.2f}'.rstrip('0').rstrip('.') + '%'
    props = lambda p: [(sn(k), f'+{pct(v)}' if 'Percent' in k or 'Scale' in k else f'+{v:,}') for d in json.loads(p) for k, v in d.items()]

    # islands, their numbered regions, and under each the side areas reached from it
    M = rd(HERE, 'map_data.json'); caps = [x['cap'] for x in S.P3.data()['isl']]; cls = [x['cls'] for x in S.P3.data()['isl']]
    rel = {e['key']: e for e in of('relic')}; drops = collections.defaultdict(list)
    for l in L:
        if l['rel'] == 'drops_in' and l['from'] in rel: drops[l['to']].append(l['from'])
    ISL = []
    for i, I in enumerate(M['isl']):
        A = I['areas']; mains = sorted((r for r in A if A[r]['main']), key=lambda r: (A[r]['lv'], int(r))); home = {r: r for r in mains}; q = list(mains)
        while q:
            r = q.pop(0)
            for b in map(str, A[r]['adj']):
                if b in A and b not in home: home[b] = home[r]; q.append(b)
        def area(r):
            a = A[r]; it = [f'{a["s"][k]} {w if a["s"][k] > 1 else one}' for k, one, w in INSIDE if a['s'].get(k)]
            if a.get('boss'): it = [('Boss: ' + a['boss']) if x.endswith(('boss', 'bosses')) else x for x in it]
            rq = [f'From level {x[1]}' if x[0] == 'lv' else f'Finish {A[str(x[1])]["n"]} first' if x[0] == 'clear' else x[1] for x in a['rq']]
            return dict(id=r, n=a['n'], lv=a['lv'], it=it, rq=rq, d=drops.get(f'region:{MAPS[i]}/{r}', []))
        ISL.append(dict(n=I['n'], cap=caps[i], cls=cls[i], r=[dict(area(m), sub=[area(r) for r in sorted(A, key=lambda r: (A[r]['lv'], int(r))) if home.get(r) == m and r != m]) for m in mains] + ([dict(n='Elsewhere', lv=0, it=[], rq=[], d=[], id='x', sub=[area(r) for r in A if r not in home])] if len(home) < len(A) else [])))

    # relics and their sets; a relic's island is the one whose relic wish holds it
    sets, setat = [], {}
    for e in of('relic_set'):
        setat[e['key']] = len(sets); sets.append(dict(n=e['name'], q=Q[e['quality']], b=[[b['need'][:1].upper() + b['need'][1:], ', '.join(f'{x[:1].upper() + x[1:]} +{v * 100:g}%' for x, v in b['stats'].items())] for b in e.get('bonus', [])]))
    shard = {l['to']: l['from'] for l in L if l['rel'] == 'unlocks'}; R, relat = [], {}
    for e in of('relic'):
        k = e['key']; pool = sorted(MAPS.index(num(l['to'].replace('map:', 'map:'))) for l in out[k] if l['rel'] == 'in_prayer_pool' and num(l['to']) in MAPS); eff = [tidy(v, names) for v in e.get('effect', {}).values()]
        where = [by[l['to']]['name'] for l in out[k] if l['rel'] == 'drops_in' and l['to'] in by]; sh = by.get(shard.get(k))
        relat[k] = len(R); R.append(dict(n=e['name'], q=Q[e['quality']], a=pic(num(k)), i=pool[0] if pool else 8, t=next((setat[l['to']] for l in out[k] if l['rel'] == 'member_of' and l['to'] in setat), -1),
                                          e=eff, s=words(e), w=where, h=words(sh) if sh else [], m=e.get('star_max')))
    for I in ISL:
        for m in I['r']:
            for a in [m, *m['sub']]: a['d'] = [relat[k] for k in a['d'] if k in relat]

    # gear: one row per name and level; the level says which island it belongs to
    att = lambda i: con.execute('select Type, Desc_en from TbEquipAttributeInfo where Id=?', (i,)).fetchone()
    def bonus(i):
        p = con.execute('select Props from TbEquipAttributesPropsInfo where Id=?', (i,)).fetchone()
        if p: return ', '.join(f'{a} {b}' for a, b in props(p[0]))
        t = (att(i) or ('', ''))[1] or ''; s = con.execute('select SkillId, Props from TbEquipAttributesPassiveSkillInfo where Id=?', (i,)).fetchone()
        if s:
            t = t.replace('{Skill}', names.get(s[0]) or (con.execute('select name from items where id=?', (s[0],)).fetchone() or ['an effect'])[0])
            for n, x in enumerate(json.loads(s[1] or '[]'), 1):
                v = x['Values'][0]; t = t.replace('{PropValue%d}' % n, f'{v}' if abs(v) < 100 else pct(v))
        return ' '.join(re.sub(r'\s*\{[^}]*\}', '', t).split()).replace('up to time(s)', 'a limited number of times').replace('up to 1 time(s)', 'once').replace('up to 1 times', 'once')
    suits = {s: (n, json.loads(a)) for s, n, a in con.execute('select SuitId, SuitName_en, SuitAttributes from TbEquipSuitInfo')}
    info = {r[0]: r[1:] for r in con.execute('select e.ClassId, e.Level, e.SuitId, e.MainPropType, e.SecPropTypes, i.type from TbEquipInfo e join items i on i.id=e.ClassId')}
    G, gsets = {}, collections.defaultdict(dict)
    for e in of('gear'):
        i = num(e['key']); row = info.get(i)
        if not row or row[4] not in SLOT: continue
        lv, suit, main, sec, kind = row; isl = next((n for n, c in enumerate(caps) if lv <= c), 7) if lv > 0 else 8
        key = (isl, e['name'], kind); g = G.get(key)
        if not g: g = G[key] = dict(n=e['name'], i=isl, sl=SLOTS.index(SLOT[kind]), ty=kind, lv=lv, q=[], m=sn(main) if main else '', c=[sn(x) for x in json.loads(sec or '[]')], s=words(e), a=pic(i))
        if Q[e['quality']] not in g['q']: g['q'] = sorted(g['q'] + [Q[e['quality']]])
        g['s'] = sorted(set(g['s']) | set(words(e)))
        for x in json.loads(suit or '{}'):
            if int(x) in suits and lv > 0: n, a = suits[int(x)]; gsets[isl][int(x)] = [n, bonus(a['2']) if '2' in a else '', bonus(a['4']) if '4' in a else '']
    gear = sorted(G.values(), key=lambda g: (g['i'], g['sl'], g['ty'], g['n']))
    gshard = [dict(n=e['name'], a=pic(num(e['key'])), q=Q[e['quality']], u=e.get('desc', ''), s=words(e)) for e in of('gear_shard')]

    # gems: eight kinds, fifteen tiers, merge rules (facts GSUP008/009), and the chests that hold each tier
    gems = []
    for n, b in GEMS:
        vals, pos = [], None
        for t in range(1, 16):
            on, p = con.execute('select InlayEquipPos, SpecialPropId from TbGemPartInfo where ClassId=?', (b + t,)).fetchone(); pos = pos or [POS[x] for x in json.loads(on)]
            vals.append(props(con.execute('select Props from TbEquipAttributesPropsInfo where Id=?', (p,)).fetchone()[0]))
        e = by[f'item:{b + 1}']
        gems.append(dict(n=n, a=[pic(b + t) for t in range(1, 16)], on=sorted(pos, key=SLOTS.index), st=[s for s, _ in vals[0]], v=[[v for _, v in x] for x in vals], d=e.get('desc', '')))
    merge = [[r, c, m, rate / 100 if hi else 100, miss + 1 if hi and rate < 10000 else 0] for r, c, m, hi, rate, miss in con.execute('select Rank, RequireCount, NeedMaterialRank, IsHighRankMerge, BaseRate, PercentMininum from TbGemMergeInfo order by Rank')]
    chests = []
    for t in range(1, 16):
        c = sorted({by[l['to']]['name'] for n, b in GEMS for l in out[f'item:{b + t}'] if l['rel'] == 'in_chest' and l['to'] in by}); w = sorted({x for n, b in GEMS for x in words(by[f'item:{b + t}'])} - {'chest'})
        chests.append([c, w])

    ty = dict(con.execute('select id, type from items'))
    simple = lambda e: dict(n=e['name'], q=Q.get(e.get('quality'), 0), a=pic(num(e['key'])), u=tidy(e.get('use') or e.get('desc') or '', names), s=words(e))
    tech = [simple(e) for e in of('skill') if ty.get(num(e['key'])) == 'ActiveSkill']; charm = [simple(e) for e in of('skill') if ty.get(num(e['key'])) == 'PassiveSkill']
    pets = []
    for e in of('pet'):
        x = simple(e); m = re.match(r'(DPS|Tank|Support|Control)\s+', x['u'])
        x['r'] = m[1] if m else ''; x['u'] = x['u'][m.end():] if m else x['u']; x['h'] = words(by.get(shard.get(e['key']), {})); pets.append(x)

    # dishes, from the map's data: what one gives, what goes in, where the recipe comes from
    ING = {}; qof = {e['name']: Q.get(e.get('quality'), 0) for e in E if e['key'].startswith('item:') and e['kind'] in ('material', 'other', 'currency')}
    for n, v in M['ing'].items():
        isl = sorted({int(k) for k in (v.get('shop') or {})} | ({v['node'][0]} if v.get('node') else set()))
        ING[n] = dict(n=n, q=qof.get(n, Q.get(v['q'], 3)), a=pic(ids.get(n)), u=v['src'], i=isl)
    ITEMQ = {e['name']: Q.get(e.get('quality'), 0) for e in E if e['kind'] == 'dish'}
    dishes = []
    for d in M['dish']:
        if d['n'] not in ITEMQ: continue
        rc = d.get('rc') or {}; how = []
        if 'b' in rc: how.append(f'Shop, level {rc["b"][1]}')
        if 'c' in rc: how.append('commissions')
        if 'm' in rc: how.append('Traveling Merchant')
        if 'a' in rc: how.append('Auction House')
        if 'e' in rc: how.append('events')
        gives = ', '.join(f'{k} +{v:g}%' for k, v in d['v'].items()) if d['v'] else ', '.join(f'{k} {"+" if v > 0 else ""}{v}%' for k, v in d.get('f', []))
        isl = sorted({i for n, _ in d['ing'] for i in ING.get(n, {}).get('i', [])} | ({rc['i']} if rc.get('i', -1) >= 0 else set()))
        dishes.append(dict(n=d['n'], q=ITEMQ[d['n']], a=pic(d['id']), g=gives, forever=bool(d['v']), at=d.get('at', [''])[0], times=d.get('at', ['', 0])[1], ing=d['ing'], how=how, i=isl))
    dishes.sort(key=lambda d: (not d['forever'], d['i'] or [9], -d['q'], d['n']))
    mats = [simple(e) for e in of('material')]; cur = [simple(e) for e in of('currency')]
    box = {}
    for e in of('chest'):
        inside = sorted({by[l['from']]['name'] for l in inn[e['key']] if l['rel'] == 'in_chest' and l['from'] in by})
        x = simple(e); x['in'] = inside[:30]; x['more'] = max(0, len(inside) - 30); box.setdefault((x['n'], x['q'], x['u']), x)
    day = datetime.date.fromisoformat(rd(PUB, 'meta.json')['built'][:10])
    _D = dict(sh=sheet(imgs), day=f'{day.day} {day:%B %Y}', isl=ISL, R=R, sets=sets, gear=gear, gsets={k: [v[x] for x in sorted(v)] for k, v in gsets.items()}, gshard=gshard, slots=SLOTS, gems=gems, merge=merge, chests=chests,
              tech=tech, charm=charm, pets=pets, dishes=dishes, ing=sorted(ING.values(), key=lambda x: (x['i'] or [9], -x['q'], x['n'])), mats=mats, cur=cur, box=list(box.values()), kind=M['kind'])
    return _D


def page(theme='', start=None, phone=False):
    D = data(); u, c, n = D['sh']; css = S.kit.images() + p_shrine_bar() + open(os.path.join(HERE, 'wiki.css'), encoding='utf-8').read(); css = css.replace('F1', F1).replace('F2', F2) + f'.wk .pic{{background-image:url({u});background-size:{c * 100}% {n * 100}%}}'
    lens = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m20 20-4.7-4.7"/></svg>'
    head = f'<div class="sbar one"><div><a class="hm" href="#" aria-label="Back to the home">{HOME}</a><button class="tb" data-go="front">Wiki</button><label class="fnd">{lens}<input type="search" placeholder="Search the wiki" aria-label="Search the wiki"></label></div></div>'
    return f'<style>{css}</style><div class="R {theme} wk{" ph" if phone else ""}">{head}<div class="in" ref="{{{{root}}}}"></div></div><!--SCRIPT-->const D = {json.dumps(D, ensure_ascii=False, separators=(",", ":"))}, START = {json.dumps(start or {})};\n' + open(os.path.join(HERE, 'wiki.js'), encoding='utf-8').read()


def p_shrine_bar():
    """The bar's own rules, taken from the skills page so there is one copy."""
    src = open(p_shrine.__file__, encoding='utf-8').read(); return '\n'.join(l for l in src.splitlines() if l.startswith('.sbar')).replace('{{', '{').replace('}}', '}') + '.sbar.one{height:58px;z-index:5}'


GEM, ISLE, REL, GEAR = dict(v='gems'), dict(v='isles', isl=1), dict(v='relics', isl=1), dict(v='gear', isl=3)
B = lambda f, t, th, st, ph=False: (f, t, lambda: page(th, st, ph), *((390, 844) if ph else (1440, 900)))
BOARDS = [B('Wiki_L.dc.html', 'Wiki · day', '', None), B('Wiki_D.dc.html', 'Wiki · night', 'dk', None),
          B('Wiki_List_L.dc.html', 'Wiki · gems · day', '', GEM), B('Wiki_List_D.dc.html', 'Wiki · relics · night', 'dk', REL),
          B('Wiki_Entry_L.dc.html', 'Wiki · islands and regions · day', '', ISLE), B('Wiki_Entry_D.dc.html', 'Wiki · gear · night', 'dk', GEAR),
          B('Wiki_Phone_L.dc.html', 'Wiki on a phone', '', None, True), B('Wiki_PhoneList_L.dc.html', 'Wiki on a phone · gems', '', GEM, True), B('Wiki_PhoneEntry_L.dc.html', 'Wiki on a phone · islands', '', ISLE, True)]
