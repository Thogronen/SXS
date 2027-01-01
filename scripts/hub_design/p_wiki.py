"""The Wiki (home door "Owl: Wiki"): the data behind the hub, made to browse (user, 25 Dec: a plain wiki, packed with information, fun to read, everything linked).
Everything is one "thing" with a card: what it is, its facts, and the things it belongs with, all clickable both ways. Topic pages only list things. Islands, then their regions.
Reads only released data: data/wiki/public, wiki_links.py (released tables) and map_data.json. Only things with in-game text. The boards hold everything they list."""
import collections, csv, datetime, hashlib, json, os, re
import p_setup as S, p_one as ONE, p_shrine, released, wiki_links as W, wiki_scaling as SC, game_sources, wiki_news
from p_relics3 import HOME
from p_cabinet import F1, F2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..'); PUB = os.path.join(ROOT, 'data', 'wiki', 'public')
Q = {'White': 0, 'Blue': 1, 'Purple': 2, 'Orange': 3, 'Mythic': 4, 'Divine': 5, 'Rainbow': 6}
MAPS = W.MAPS; GEMS = [('Ruby', 5000), ('Obsidian', 5100), ('Amethyst', 5200), ('Beryl', 5300), ('Sapphire', 5400), ('Moonstone', 5500), ('Citrine', 5600), ('Amber', 5700)]
SLOT = {'Sword': 'Weapon', 'Wand': 'Weapon', 'Shield': 'Off-Hand', 'Glove': 'Off-Hand', 'Book': 'Off-Hand', 'Ball': 'Off-Hand', 'Helmet': 'Helmet', 'Clothes': 'Armor', 'Boot': 'Boots'}; SLOTS = ['Weapon', 'Off-Hand', 'Helmet', 'Armor', 'Boots']
POS = {'Weapon': 'Weapon', 'SecondWeapon': 'Off-Hand', 'Helmet': 'Helmet', 'Clothes': 'Armor', 'Boot': 'Boots'}
WORD = [(r'\bbase (Speed|Attack|HP|Defence) % \+', r'Base \1 +'), (r'\bAttack\b', 'ATK'), (r'\bDefence\b', 'DEF'), (r'\bSpeed\b', 'SPD'), (r'\(s\)', 's'), (r'\b1 (\w+)s of joining', r'\1 of joining'), (r'\b1 levels up\b', 'level up'), (r'\b1 ([A-Z][\w ]+?) minings', r'\1 mining'), (r'\.0%', '%')]
# other item types worth a page: things you hold and use. Looks and titles stay out
TOOLS = {'Badge', 'DoorKey', 'NpcGift', 'Prop', 'PetFood', 'BlessItem', 'ExploreToken', 'PromotePlant', 'FastHangUp', 'CommonItemPiece', 'GeneralPetPiece', 'RandomTreasurePiece', 'TreasureChest', 'RandomTreasureChest', 'EquipAttributeReplaceItem', 'KnotRope', 'NpcTalentTreePoint', 'NpcTalentTreeExp', 'LegionResource', 'GoddessCard'}
BOX = [('Gems', {'gem'}), ('Skills', {'skill', 'skill_shard'}), ('Relics', {'relic', 'relic_shard'}), ('Gear', {'gear', 'gear_shard'}), ('Pets', {'pet', 'pet_shard'}), ('Materials', {'material', 'currency', 'dish', 'recipe'}), ('Looks', {'other'})]
TOPIC = ['isles', 'monsters', 'relics', 'gear', 'gems', 'skills', 'pets', 'dishes', 'items']; CELL, COLS = 60, 44


def tidy(t, names={}):
    t = re.sub(r'\{item_(\d+)_name\}', lambda m: names.get(int(m[1]), 'item'), t or '')
    for a, b in WORD: t = re.sub(a, b, t)
    t = ' '.join(t.split()); return t[:1].upper() + t[1:]


def tint(a, p):
    """A class emblem is drawn in white: give it the class colour the game writes that class in."""
    from PIL import Image
    c = W.con.execute('select TextColor from TbProfessionBaseInfo where Profession=? and TextColor is not null', (p,)).fetchone(); out = Image.new('RGBA', a.size, '#' + c[0]); out.putalpha(a.getchannel('A')); return out


def sheet(ids):
    from PIL import Image
    im = Image.new('RGBA', (COLS * CELL, -(-len(ids) // COLS) * CELL))
    for k, i in enumerate(ids):
        a = Image.open(os.path.join(ONE.ICONS, i)).convert('RGBA')
        if i.startswith('classes/'): a = tint(a, i[8:-4])
        box = a.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox()
        if not box: continue
        a = a.crop(box); z = (CELL - 4) / max(a.size); a = a.resize((max(1, round(a.width * z)), max(1, round(a.height * z))), Image.LANCZOS); im.alpha_composite(a, (k % COLS * CELL + (CELL - a.width) // 2, k // COLS * CELL + (CELL - a.height) // 2))
    flat = f'wiki_sheet_{hashlib.sha256(im.tobytes()).hexdigest()[:8]}.webp'; o = os.path.join(ONE.SPRITES, flat)
    if not os.path.exists(o):          # the day and night pages are built side by side: never leave a half written sheet to be read
        t = f'{o}.{os.getpid()}'; im.save(t, 'WEBP', quality=70, alpha_quality=75, method=6)
        try: os.replace(t, o)
        except PermissionError: os.remove(t)
    import strips; u, per = strips.cut(flat, im.height // CELL, 4); return [u, COLS, per]


PICS = []      # the picture file behind each cell of the sheet
_D = None
def data():
    global _D
    if _D: return _D
    rd = lambda *p: json.load(open(os.path.join(*p), encoding='utf-8')); con = W.con
    E = [e for e in rd(PUB, 'entities.json') if e['name'] != 'Default']; by = {e['key']: e for e in E}; L = [l for l in rd(PUB, 'edges.json') if l['from'] in by and l['to'] in by]
    num = lambda k: int(k.split(':')[1].split('/')[0]); names = {num(e['key']): e['name'] for e in E if e['key'].startswith('item:')}; ty = dict(con.execute('select id, type from items'))
    of = lambda k: sorted((e for e in E if e['kind'] == k), key=lambda e: (-Q.get(e.get('quality'), 0), e['name'], num(e['key'])))
    imgs, at = [], {}
    def pic(f):
        if f not in at:
            at[f] = len(imgs) if os.path.exists(os.path.join(ONE.ICONS, f)) else None
            if at[f] is not None: imgs.append(f)
        return at[f]
    ip = lambda i: pic(f'items/{i}.png')
    stat = {x[1]: x[2] for x in csv.reader(open(released.path('data/game_names.csv'), encoding='utf-8-sig')) if x[0] == 'stat'}
    sn = lambda k: tidy(stat.get(k, k), names); pct = lambda v: f'{v / 100:,.2f}'.rstrip('0').rstrip('.') + '%'
    props = lambda p: [(sn(k), f'+{pct(v)}' if 'Percent' in k or 'Scale' in k else f'+{v:,}') for d in json.loads(p) for k, v in d.items()]

    # T: every thing. A link is stored on both sides, each with its own words
    T, idx = [], {}
    def add(key, topic, kind, n, a=None, q=-1, u='', f=(), **x):
        if key not in idx: idx[key] = len(T); T.append(dict(n=n, t=TOPIC.index(topic), k=kind, a=a, q=q, u=u, f=[list(r) for r in f if r and r[1]], l={}, x=x))
        return idx[key]
    def link(a, there, b, back=None, note='', rnote=''):
        for p, w, r, c in ((a, there, b, note), (b, back, a, rnote)):
            if w and p != r: T[p]['l'].setdefault(w, {}).setdefault(r, c)
    fact = lambda i, a, b: b and T[i]['f'].append([a, b])
    words = lambda e: tidy(e.get('use') or e.get('desc') or '', names); basic = lambda e, topic, kind, **x: add(e['key'], topic, kind, e['name'], ip(num(e['key'])), Q.get(e.get('quality'), 0), words(e), **x)

    # islands, their numbered regions, and under each the side areas reached from it. An area without a name in the game stays out
    M = rd(HERE, 'map_data.json'); P3 = S.P3.data()['isl']; caps = [x['cap'] for x in P3]; ISL, unnamed = [], 0
    for i, I in enumerate(M['isl']):
        A = I['areas']; name = {r: W.text(f'region_{MAPS[i]}_{r}') for r in A}; unnamed += sum(not n for n in name.values()); mains = sorted((r for r in A if A[r]['main'] and name[r]), key=lambda r: (A[r]['lv'], int(r))); home = {r: r for r in mains}; q = list(mains)
        while q:
            r = q.pop(0)
            for b in map(str, A[r]['adj']):
                if b in A and b not in home: home[b] = home[r]; q.append(b)
        def area(r, side):
            a = A[r]; rq = [f'Reach level {x[1]}' if x[0] == 'lv' else f'Finish {name[str(x[1])]}' if x[0] == 'clear' and name.get(str(x[1])) else x[1] for x in a['rq'] if x[0] != 'clear' or name.get(str(x[1]))]
            return add(f'region:{MAPS[i]}/{r}', 'isles', 'Side area' if side else 'Region', name[r], None, f=[['Level', a['lv'] or ''], ['To get in', ', '.join(rq)]], i=[i], lv=a['lv'], at=r)
        rows = [[area(m, 0), [area(r, 1) for r in sorted(A, key=lambda r: (A[r]['lv'], int(r))) if home.get(r) == m and r != m and name[r]]] for m in mains]; lost = [area(r, 1) for r in A if r not in home and name[r]]
        ISL.append(dict(n=I['n'], cap=caps[i], cls=P3[i]['cls'], r=rows + ([[None, lost]] if lost else [])))

    # monsters: where they live, what they drop
    mats = [basic(e, 'items', 'Material') for e in of('material')]; cur = [basic(e, 'items', 'Currency') for e in of('currency')]; mons, hunters = [], []
    for n, e in sorted(W.monsters().items(), key=lambda x: (min((MAPS.index(m) for m, _ in x[1]['at']), default=9), x[0])):
        reg = [idx[f'region:{m}/{r}'] for (m, r), _ in e['at'].most_common() if f'region:{m}/{r}' in idx]; isl = sorted({MAPS.index(m) for m, _ in e['at']})
        k = 'Boss' if 'NormalBoss' in e['kind'] else 'Elite' if 'Elite' in e['kind'] else 'Monster'
        m = add('mon:' + n, 'monsters', k, n, pic(f'monsters/{e["icon"]}.png') if e['icon'] else None, f=[['Weak to', e['weak']], ['Resists', e['resist']], ['Immune to', e.get('immune')]], i=isl, wk=e['weak']); mons.append(m)
        big = k != 'Monster'
        for r in reg: link(m, 'Lives in', r, 'Monsters here', f'Lv {T[r]["x"]["lv"]}' if big and T[r]['x'].get('lv') else '')
        hunters.append((m, e['used']))
        if big:
            for d, note in W.monster_drops(e['used'], {MAPS[x] for x in isl}).items():
                key = f'item:{d}'
                if key not in idx and key in by and by[key]['kind'] in ('currency', 'other'): basic(by[key], 'items', 'Item')
                if key in idx: link(m, 'Drops', idx[key], 'Dropped by', note, note)
        for d in [] if big else sorted(e['drops']):
            if f'item:{d}' in idx and d not in W.COINS: link(m, 'Drops', idx[f'item:{d}'], 'Dropped by')

    # relics and their sets; a relic's island is the one whose relic wish holds it
    sets, main = [], {l['from']: l['to'] for l in L if l['rel'] == 'unlocks'}                # a shard stands for the thing it unlocks
    for e in of('relic_set'): sets.append(add(e['key'], 'relics', 'Relic set', e['name'], None, Q[e['quality']], f=[[b['need'][:1].upper() + b['need'][1:], ', '.join(f'{x[:1].upper() + x[1:]} +{v * 100:g}%' for x, v in b['stats'].items())] for b in e.get('bonus', [])]))
    pool, wish = collections.defaultdict(list), {v: k for k, v in main.items()}
    for l in L:
        if l['rel'] == 'in_prayer_pool' and num(l['to']) in MAPS: pool[l['from']].append(MAPS.index(num(l['to'])))
    for e in of('relic'):
        eff = [tidy(v, names) for v in e.get('effect', {}).values()]; i = min(pool[e['key']], default=8); shard = W.ways(num(wish[e['key']])) if e['key'] in wish else set()
        r = add(e['key'], 'relics', 'Relic', e['name'], ip(num(e['key'])), Q[e['quality']], eff[-1] if eff else '', f=[['At slot level 1', eff[0] if len(eff) > 1 and eff[0] != eff[1] else ''], ['Stars', f'Up to {e["star_max"]}' if e.get('star_max') else ''], ['Relic wish', ISL[i]['n'] if i < 8 else ''], ['Its shards', ', '.join(sorted(shard))]], i=[i])
    for l in L:
        if l['rel'] == 'member_of': link(idx[l['from']], 'Set', idx[l['to']], 'Relics of the set'); T[idx[l['to']]]['x'].setdefault('i', T[idx[l['from']]]['x']['i']); T[idx[l['to']]]['a'] = T[idx[l['to']]]['a'] or T[idx[l['from']]]['a']
        if l['rel'] == 'drops_in' and l['to'] in idx: link(idx[l['from']], 'Drops in', idx[l['to']], 'Relics that drop here')

    # gear: one thing per name; where it drops says which island it belongs to
    att = lambda i: ('', W.text(f'equip_attributes_{i}_desc'))          # the key the game itself uses (LanguageUtils)
    def bonus(i):
        p = con.execute('select Props from TbEquipAttributesPropsInfo where Id=?', (i,)).fetchone()
        if p: return ', '.join(f'{a} {b}' for a, b in props(p[0]))
        t = (att(i) or ('', ''))[1] or ''; s = con.execute('select SkillId, Props from TbEquipAttributesPassiveSkillInfo where Id=?', (i,)).fetchone()
        if s:
            t = t.replace('{Skill}', names.get(s[0]) or (con.execute('select name from items where id=?', (s[0],)).fetchone() or ['an effect'])[0])
            for n, x in enumerate(json.loads(s[1] or '[]'), 1):
                v = x['Values'][0]; t = t.replace('{PropValue%d}' % n, f'{v}' if abs(v) < 100 else pct(v))
        return ' '.join(re.sub(r'\s*\{[^}]*\}', '', t).split()).replace('up to time(s)', 'a limited number of times').replace('up to 1 time(s)', 'once').replace('up to 1 times', 'once')
    suits = {s: (W.text(f'equip_suit_{s}') or n, json.loads(a)) for s, n, a in con.execute('select SuitId, SuitName_en, SuitAttributes from TbEquipSuitInfo') if W.text(f'equip_suit_{s}') or n}; info = {r[0]: r[1:] for r in con.execute('select ClassId, Level, SuitId, MainPropType, SecPropTypes from TbEquipInfo')}
    found = W.gear_found({num(e['key']) for e in of('gear')}); main_stat = W.gear_stats(); G = collections.OrderedDict(); gshard = [basic(e, 'gear', 'Gear shard') for e in of('gear_shard')]
    for e in of('gear'):
        i = num(e['key'])
        if i in info and ty.get(i) in SLOT: G.setdefault((e['name'], ty[i], max(info[i][0], 0)), []).append((Q[e['quality']], i, e))
    gear, gsets, glv = [], [], {}
    for (n, kind, lv), l in G.items():
        l.sort(key=lambda x: x[0]); ids = [x[1] for x in l]; isl = {k for k, c in enumerate(caps) if lv <= c and (not k or lv > caps[k - 1])} if lv > 3 else set().union(*(set().union(*found[i].values()) if i in found else set() for i in ids)); where = {p for i in ids for p in found.get(i, ())} | {p for i in ids for p in W._direct.get(i, ())}
        isl = sorted(isl); top = lv if lv > 3 else caps[isl[-1]] if isl else 0; _, suit, mp, sec = info[ids[-1]]; val = [main_stat(i, top) for i in (ids[0], ids[-1])] if top else [None]; tl = ty[ids[0]]
        show = lambda v: f'{v:,}' if 'Percent' not in mp else pct(v); num2 = '' if None in val else show(val[0]) if val[0] == val[1] else f'{show(val[0])} to {show(val[1])}'
        g = add(f'gear:{n}/{kind}/{lv}', 'gear', {'Clothes': 'Armor', 'Boot': 'Boots'}.get(tl, tl), n, ip(ids[-1]), max(x[0] for x in l), f=[['Slot', SLOTS[SLOTS.index(SLOT[kind])] if SLOT[kind] != {'Clothes': 'Armor', 'Boot': 'Boots'}.get(tl, tl) else ''], ['Level', lv if lv > 0 else ''],
                ['Main stat', f'{sn(mp)} {num2} at level {top}' if num2 else sn(mp)], ['Second stat', 'One of ' + ', '.join(sn(x) for x in json.loads(sec or '[]')) if sec and len(json.loads(sec)) > 1 else ', '.join(sn(x) for x in json.loads(sec or '[]'))], ['Where from', ', '.join(sorted({x for x in where if 'Chest (' not in x} | ({f'Treasure Chests ({", ".join(z for z in ("S", "M", "L", "XL") if f"Treasure Chest ({z})" in where)})'} if any('Chest (' in x for x in where) else set())))]], i=isl or [8], sl=SLOTS.index(SLOT[kind]), qs=sorted({x[0] for x in l}), m=sn(mp), v=num2); gear.append(g)
        glv[g] = ([(x[0], x[1]) for x in l], top)
        for i in ids: idx[f'item:{i}'] = g
        for i in ids:
            for x, w in json.loads(info[i][1] or '{}').items():
                if int(x) in suits and w and isl:
                    nm, a = suits[int(x)]; s = add(f'suit:{x}', 'gear', 'Gear set', nm, None, f=[['2 pieces', bonus(a['2']) if '2' in a else ''], ['4 pieces', bonus(a['4']) if '4' in a else '']], i=[]); link(g, 'Can come with the set', s, 'Pieces that can have it'); T[s]['x']['i'] = sorted({*T[s]['x']['i'], *isl}); T[s]['a'] = T[s]['a'] or T[g]['a']
                    if s not in gsets: gsets.append(s)
    for s, l in con.execute('select Id, EquipIdList from TbEquipPieceMergeInfo'):
        for i in json.loads(l or '[]'):
            if f'item:{s}' in idx and f'item:{i}' in idx: link(idx[f'item:{s}'], '100 of these make one of', idx[f'item:{i}'], 'Made from 100'); x = T[idx[f'item:{s}']]['x']; x['i'] = sorted({*x.get('i', []), *T[idx[f'item:{i}']]['x']['i']})

    # gems: eight things of fifteen tiers, the merge rules (facts GSUP008/009), and the chests that hold each tier
    gems = []; tier = {}
    for n, b in GEMS:
        vals, pos = [], None
        for t in range(1, 16):
            on, p = con.execute('select InlayEquipPos, SpecialPropId from TbGemPartInfo where ClassId=?', (b + t,)).fetchone(); pos = pos or [POS[x] for x in json.loads(on)]
            vals.append(props(con.execute('select Props from TbEquipAttributesPropsInfo where Id=?', (p,)).fetchone()[0]))
        st = [s for s, _ in vals[0]]; on = sorted(pos, key=SLOTS.index); rng = [f'{s} {vals[0][k][1]} at tier 1, {vals[-1][k][1]} at tier 15' for k, s in enumerate(st)]
        g = add('gem:' + n, 'gems', 'Gem', n, ip(b + 10), 3, by[f'item:{b + 1}'].get('desc', ''), f=[['Gives', '; '.join(rng)], ['Fits', ', '.join(on)]]); gems.append(dict(i=g, on=on, st=st, v=[[v for _, v in x] for x in vals]))
        for t in range(1, 16): idx[f'item:{b + t}'] = g; tier[f'item:{b + t}'] = t
    merge = [[r, c, m, rate / 100 if hi else 100, miss + 1 if hi and rate < 10000 else 0] for r, c, m, hi, rate, miss in con.execute('select Rank, RequireCount, NeedMaterialRank, IsHighRankMerge, BaseRate, PercentMininum from TbGemMergeInfo order by Rank')]

    # skills, and the effects they name: the game's own glossary
    terms = {}
    ids = {num(e['key']) for e in of('skill')}; SK, FX = W.skills(ids); tech, charm = [], []; fx = [add('fx:' + n, 'skills', 'Effect', n, None, u=w) for n, w in sorted(FX.items())]
    for e in of('skill'):
        i = num(e['key']); k = SK.get(i, {}); el = re.search(r'\b(Fire|Water|Wind|Light|Dark|Physical) (?:\w+ )?DMG', e.get('use', '')); act = ty.get(i) == 'ActiveSkill'
        if ty.get(i) not in ('ActiveSkill', 'PassiveSkill'): continue
        s = basic(e, 'skills', 'Technique' if act else 'Charm', f=[['Class', ', '.join(k.get('cls', []))], ['Element', el[1] if el else ''], ['Cooldown', (f'{k["cd"]} turn' + 's' * (k['cd'] > 1)) if k.get('cd') and act else ''], ['Kind', ', '.join(k.get('tags', []))]], cls=k.get('cls', []), el=el[1] if el else '', cd=k.get('cd', 0), tg=k.get('tags', []))
        (tech if act else charm).append(s)
        for f in k.get('fx', []): link(s, None, idx['fx:' + f], 'Skills that use it')
        w = W.linked(i, terms)
        if w and '{' not in w: T[s]['u'] = tidy(w, names)
    pets = []
    for e in of('pet'):
        t = words(e); m = re.match(r'(DPS|Tank|Support|Control)\s+', t); pets.append(add(e['key'], 'pets', 'Pet', e['name'], ip(num(e['key'])), Q[e['quality']], t[m.end():] if m else t, f=[['Role', m[1] if m else '']], r=m[1] if m else ''))

    # dishes: what goes in from the recipe table, the rest from the map's data
    ing = []
    for n, v in M['ing'].items():
        k = next((e['key'] for e in E if e['name'] == n and e['key'] in idx and e['kind'] in ('material', 'currency')), None)
        if not k: continue
        t = T[idx[k]]; t.update(t=TOPIC.index('dishes'), k='Ingredient'); t['x'].update(i=sorted({int(k) for k in (v.get('shop') or {})} | ({v['node'][0]} if v.get('node') else set())), how=v['src']); t['f'].append(['How you get it', v['src']]); ing.append(idx[k])
    dishes = []
    for d in M['dish']:
        e = by.get(f'item:{d["id"]}')
        if not e: continue
        rc = d.get('rc') or {}; how = [w for k, w in (('b', f'the shop from level {rc["b"][1]}' if 'b' in rc else ''), ('c', 'commissions'), ('m', 'the Traveling Merchant'), ('a', 'the Auction House'), ('e', 'events')) if k in rc]
        gives = ', '.join(f'{k} +{v:g}%' for k, v in d['v'].items()) if d['v'] else ', '.join(f'{k} {"+" if v > 0 else ""}{v}%' for k, v in d.get('f', [])); at_, times = (d.get('at') or ['', 0])[:2]
        need = [(f'item:{k}', n) for k, n in json.loads(con.execute('select Materials from TbCookingInfo where Id=?', (d['id'],)).fetchone()[0]).items()]; isl = sorted({i for k, _ in need if k in idx for i in T[idx[k]]['x'].get('i', [])} | ({rc['i']} if rc.get('i', -1) >= 0 else set()))
        s = add(e['key'], 'dishes', 'Dish', e['name'], ip(d['id']), Q[e['quality']], e.get('desc', ''), f=[['Each time eaten' if d['v'] else 'Gives', gives], ['Works in', '' if d['v'] else at_], ['Lasts', f'{times} fight' + 's' * (times > 1) if times and not d['v'] else ''], ['Recipe from', ', '.join(how)[:1].upper() + ', '.join(how)[1:]]], i=isl, g=gives, fv=bool(d['v'])); dishes.append(s)
        for k, n in need:
            if k in idx: link(s, 'Goes in it', idx[k], 'Used in these dishes', f'×{n}', f'×{n}')
    dishes.sort(key=lambda i: (not T[i]['x']['fv'], T[i]['x']['i'] or [9], -T[i]['q'], T[i]['n'])); ing.sort(key=lambda i: (T[i]['x']['i'] or [9], -T[i]['q'], T[i]['n']))
    tools = [basic(e, 'items', 'Item') for e in of('other') if ty.get(num(e['key'])) in TOOLS]

    # everything else that ties items together: shards stand for what they unlock, recipes for their dish, gem tiers for their gem
    dish = {T[i]['n']: i for i in dishes}
    def thing(k):
        """-> (thing, note)"""
        e = by[k]
        if e['kind'] in ('relic_shard', 'pet_shard', 'skill_shard'): return idx.get(main.get(k)) if k in main else next((idx[x['key']] for x in E if x['kind'] == e['kind'][:-6] and x['name'] == re.sub(r'\s*Shards?$', '', e['name']).replace('Shard: ', '') and x['key'] in idx), None), 'shards'
        if e['kind'] == 'recipe': return dish.get(e['name'].replace('Recipe: ', '')), 'recipe'
        return idx.get(k), f'T{tier[k]}' if k in tier else ''
    inn = collections.defaultdict(list); box = {}
    for l in L:
        if l['rel'] == 'in_chest' and (num(l['to']), num(l['from'])) not in W.NOTREAL: inn[l['to']].append(l['from'])
    for e in of('chest'):
        cnt = collections.Counter(by[k]['kind'] for k in inn[e['key']]); g = max(range(len(BOX)), key=lambda n: sum(cnt[x] for x in BOX[n][1])) if cnt else next((n for n, w in enumerate(('Gem', 'Skill|Charm', 'Relic', 'Gear|Weapon', 'Fantomon|Pet', 'Material|Ore|Ingredient', 'Outfit|Gift Box|Appearance|Hair|Hat')) if re.search(w, e['name'])), 7)
        same = (e['name'], Q[e['quality']], words(e), tuple(sorted(inn[e['key']])))
        if same in box: idx[e['key']] = box[same]; continue
        c = box[same] = basic(e, 'items', 'Chest', g=g); plain = []
        for k in inn[e['key']]:
            i, note = thing(k)
            if i is None: plain.append(by[k]['name'])
            else: link(c, 'Inside', i, 'Found in', note, note)
        plain = sorted(set(plain)); fact(c, 'Also inside' if len(plain) < len(inn[e['key']]) else 'Inside', ', '.join(plain[:40]) + (f' and {len(plain) - 40} more' if len(plain) > 40 else ''))
    for l in L:
        if l['rel'] in ('sold_for', 'merges_into'):
            (a, n), (b, _) = thing(l['from']), thing(l['to'])
            if a is None or b is None: continue
            if l['rel'] == 'sold_for': link(a, 'Bought with', b, 'Buys', n, n)
            else: link(a, 'Merges into', b, 'Merged from', f'{l["qty"]} make one', f'×{l["qty"]}')
    shops = [{} for _ in MAPS]; coin = [None] * 8; sold = collections.defaultdict(list)
    for i, lv, it, n, cu, price, stock in W.island_shops():
        k, c = f'item:{it}', f'item:{cu}'
        if k not in by or c not in idx: continue
        t, note = thing(k)
        if t is None: continue
        coin[i] = idx[c]; shops[i].setdefault(lv, []).append([t, n, price, note]); sold[t].append(f'{ISL[i]["n"]} shop level {lv}: {str(n) + (" " + note if note else "")} for {price:,} {T[idx[c]]["n"]}')
    for t, l in sold.items(): fact(t, 'Island shops', '; '.join(dict.fromkeys(l)))
    for i, l in W.promotions().items():
        if f'item:{i}' in idx: fact(idx[f'item:{i}'], 'Needed for ranks', ', '.join(f'{r} ({n:,})' for r, n in l))
    for i, d in enumerate(W.COINS):                                             # every monster of an island pays its coin
        if f'item:{d}' in idx: fact(idx[f'item:{d}'], 'Where from', f'Monsters and camps on {ISL[i]["n"]}, ' + ', '.join(sorted(x[0].lower() + x[1:] for x in W.ways(d))))
    # what the game gives through its own code, which no reward table shows
    for d, in con.execute("select ClassId from TbItemInfo where ItemType='Badge'"):   # the badge's game text: "Earn more badges as you master ... skills"
        if f'item:{d}' in idx: fact(idx[f'item:{d}'], 'Where from', f'Learning and upgrading {names[int(d)].removesuffix(" Badge")} skills')
    for d, w in ((109, 'Refills over time'), (61, 'End of season reward')):   # 109: TbItemInfo regen; 61: seen in game, in no table
        if f'item:{d}' in idx: fact(idx[f'item:{d}'], 'Where from', w)
    # places in words, for whatever is not a link
    for e in E:
        k = e['key']
        if k not in idx or e['kind'] in ('gear', 'gem', 'region', 'relic_set') or not k.startswith('item:'): continue
        i = idx[k]; w = W.ways(num(k)) | ({'Shops'} if 'shop' in e.get('sources', []) and i not in sold else set())
        if e['kind'] == 'relic' and T[i]['x']['i'] != [8]: w -= {'Relic wish'}
        if not any(f[0] == 'Where from' for f in T[i]['f']): fact(i, 'Where from', ', '.join(sorted(w)))
        T[i]['x']['un'] = not w and i not in sold and not any(x in T[i]['l'] for x in ('Found in', 'Dropped by', 'Merged from', 'Drops in', 'Bought with')) and not any(f[0] in ('How you get it', 'Relic wish', 'Where from') and f[1] for f in T[i]['f'])
    for i in gear: T[i]['x']['un'] = not any(f[0] == 'Where from' for f in T[i]['f']) and not any(x in T[i]['l'] for x in ('Made from 100', 'Found in'))
    # what the game itself lists under an item, joined to what the reward tables showed
    for d, places in game_sources.build(con, W.text).items():
        i = idx.get(f'item:{d}')
        if i is None: continue
        old = next((f for f in T[i]['f'] if f[0] == 'Where from'), None)
        have = [x for x in (old[1].split(', ') if old else []) if x]
        if 'Quests and commissions' in have: places = places - {'Commissions'}
        if T[i]['k'] == 'Relic' and T[i]['x'].get('i') != [8]: places = places - {'Relic wish'}
        new = ', '.join(have + sorted(x for x in places if x.lower() not in {y.lower() for y in have}))
        if old: old[1] = new
        elif new: fact(i, 'Where from', new)
        T[i]['x']['un'] = False
    # gear with no known source: name the set box it comes in (what hands the box out is in no table)
    boxes = collections.defaultdict(set)
    for r, l in con.execute('select Id, IdList from TbRandomRewardInfo'):
        n = re.match(r'\[\w+\] (.+ Set)$', names.get(r) or (con.execute('select name from items where id=?', (r,)).fetchone() or [''])[0])
        if n:
            for x in json.loads(l or '[]'): boxes[x].add(n[1])
    for g, (l, _) in glv.items():
        if not T[g]['x']['un']: continue
        b = sorted(set().union(*(boxes.get(i, set()) for _, i in l)))
        if b: fact(g, 'Where from', ', '.join(f'{x} box' for x in b)); T[g]['x']['un'] = False
    # what clearing a region pays once (XP and resources, the planner's rule), and what else is found there. A main region counts its side areas
    named = {t['n']: n for n, t in enumerate(T) if t['k'] in ('Material', 'Currency', 'Ingredient')}
    pay = W.clear_pay()
    FIRST = ['Rolla', 'Battle Essence', 'Alloy Gear', 'Abundance Leaf', 'Shimmer Scale', 'Blade Coin', 'Aethyrine Crest', 'Points', 'Frostflame Coin', 'Raw Ore', 'Refined Ore', 'Chrono Sand', 'Dawnium', 'Stone', 'Wood']
    short = lambda v: f'{v / 1e6:.3g}M' if v >= 1e6 else f'{v / 1e3:.3g}k' if v >= 1e3 else f'{v:.0f}'
    def thing_of(d):
        k = f'item:{d}'
        if k not in idx and k in by and by[k]['kind'] in ('currency', 'material', 'other'): basic(by[k], 'items', 'Item')
        return idx.get(k)
    for i, I in enumerate(M['isl']):
        ore = {r: [w for k, w in (('gold', 'Rolla'), ('iron', 'Raw Ore'), ('sand', 'Chrono Sand')) if any(str(p[2]) == r for p in I['pins'].get(k, []))] for r in I['areas']}
        grow = collections.defaultdict(list)
        for _, _, kind, r in I['nodes']: grow[str(r)] += M['kind'][i][kind]
        total, vague = collections.Counter(), set()          # vague: things whose amount is not certain somewhere on the island
        for main, sub in ISL[i]['r']:
            for group in ([[main, *sub]] if main is not None else []) + [[s] for s in sub]:
                areas = [str(T[r]['x']['at']) for r in group]; mo = list(dict.fromkeys(m for r in group for m in T[r]['l'].get('Monsters here', {})))
                got, maybe, at_rank = collections.Counter(), set(), None
                for a in areas:
                    n, items, rank, unsure = pay.get((MAPS[i], int(a)), (0, {}, None, set()))
                    if rank: got.update(items); maybe |= unsure; at_rank = at_rank or rank
                rows = []
                for d, v in got.items():
                    t = thing_of(d) if (v >= 1 or d in maybe) and d != 50 else None          # EXP: which objects pay it is in no table
                    if t is not None and T[t]['k'] != 'Ingredient': rows.append((FIRST.index(T[t]['n']) if T[t]['n'] in FIRST else len(FIRST), -v, t, '' if d in maybe else short(v)))
                    if t is not None and d in maybe: vague.add(t)
                rows.sort()
                if group[0] == main: total.update({t: -v for _, v, t, _ in rows})
                for _, _, t, v in rows: link(group[0], 'Reward for clearing', t, None, v)
                also = dict.fromkeys(named[w] for r in areas for w in ore[r] + grow[r] if w in named); also.update(dict.fromkeys(d for m in mo for d in T[m]['l'].get('Drops', {})))
                for d in also:
                    if d not in T[group[0]]['l'].get('Reward for clearing', {}): link(group[0], 'Also found here', d)
                if at_rank: T[group[0]]['f'].insert(1, ['Rank', W.GAME[('rank', at_rank)]]); T[group[0]]['x']['rk'] = W.GAME[('rank', at_rank)]
        ISL[i]['r'] = [[m, []] for m, _ in ISL[i]['r'] if m is not None]
        t_ok = lambda t: t not in vague
        ISL[i]['tot'] = [[t, short(v)] for t, v in sorted(total.items(), key=lambda x: (FIRST.index(T[x[0]]['n']) if T[x[0]]['n'] in FIRST else len(FIRST), -x[1])) if v and t_ok(t)]
        # the columns of the island's table: what most of its regions pay, where at least one amount is certain
        often = collections.Counter(t for m, _ in ISL[i]['r'] for t in T[m]['l'].get('Reward for clearing', {}))
        known = {t for m, _ in ISL[i]['r'] for t, v in T[m]['l'].get('Reward for clearing', {}).items() if v}
        ISL[i]['rc'] = sorted((t for t in often if t in known and T[t]['n'] in FIRST and often[t] * 2 >= len(ISL[i]['r'])), key=lambda t: FIRST.index(T[t]['n']))[:10]
    for i, t in enumerate(T): t['l'] = [[w, [[r, c] if c else r for r, c in l.items()]] for w, l in t['l'].items()]; t['x'] = {k: v for k, v in t['x'].items() if v is not None and v is not False and v != ''}
    mine = lambda keep: {int(k.split(':')[1]): i for k, i in idx.items() if k.startswith('item:') and i in keep}
    scale = SC.build(mine({i for i, t in enumerate(T) if t['k'] == 'Relic'}), mine(set(tech) | set(charm)), glv, {T[i]['n']: i for i in pets}, lambda x: tidy(x, names))
    # a relic's numbers: each stat at level 1, level 25 and level 25 with all stars, under the name the game's own line gives it ("Base HP", not "HP").
    # What fills it up bit by bit ("For every Boots x2 dismantled") is one fact on the card (user, 1 Jan)
    odd = []
    for i, (kind, *l) in scale['by'].items():
        if kind != 'r': continue
        u = T[i]['u']; grow = re.match(r'At max: (.*?)\. (?:For every|Every time you spend) (.*), [^,]*? \+[\d.,]+%?\.?$', u); names_ = [x[0].strip() for x in re.findall(r'(?:^|, )([^+,]+?) \+([\d.,]+%?)', grow[1] if grow else u)]
        main_ = [r for r in l[0] if r[0].split()[-1] not in ('Affinity', 'Aegis')]
        if len(main_) == len(names_):
            for r, n in zip(main_, names_): r[0] = n
        else: odd.append((T[i]['n'], u, [r[0] for r in l[0]])); continue
        top = next((int(b.split()[-1]) for a, b in T[i]['f'] if a == 'Stars'), 6); val = lambda r, k, s: scale['cv'][r[2]][k] * scale['cv'][r[3]][s]
        T[i]['x']['rs'] = [[r[0], r[1], *[round(val(r, k, s), 4) for k, s in ((0, 0), (24, 0), (24, top))]] for r in l[0]]; T[i]['x']['st'] = top
        T[i]['u'] = ''; T[i]['f'] = ([['Grows for every', grow[2].replace('ascension s', 'ascensions') + (' spent' if 'Every time you spend' in u else '')]] if grow else []) + [f for f in T[i]['f'] if f[0] not in ('At slot level 1', 'Stars')]
    print('relics shown in numbers', sum('rs' in t['x'] for t in T), 'of', sum(t['k'] == 'Relic' for t in T), 'stars', collections.Counter(t['x'].get('st') for t in T if 'rs' in t['x']), 'not matched', odd[:12], len(odd))
    # where a text says "base chance" without the game linking it (relic effects and the like), it is the same word
    base = (W.text('entry_58_name'), W.text('entry_58_desc'))
    def say(s):
        if '\ue000' in s or 'base chance' not in s.lower(): return s
        return re.sub(r'(?i)base chance', lambda m: f'\ue000{m[0]}\ue001{terms.setdefault(base, len(terms))}\ue002', s)
    for t in T:
        if t['k'] != 'Effect': t['u'] = say(t['u']); t['f'] = [[a, say(b) if isinstance(b, str) else b] for a, b in t['f']]
    ci = {nm: pic(f'classes/{p}.png') for (g, p), nm in W.GAME.items() if g == 'class' and p != 'None'}; ei = [pic(f'elements/{x}.png') for x in ('Fire', 'Water', 'Wind', 'Light', 'Dark', 'KongFu')]
    day = datetime.date.fromisoformat(rd(PUB, 'meta.json')['built'][:10]); gear.sort(key=lambda i: (T[i]['x']['i'][0], T[i]['x']['sl'], T[i]['n'])); gsets.sort(key=lambda i: T[i]['n'])
    KIND = sorted({t['k'] for t in T}); print('things', len(T), 'links', sum(len(l[1]) for t in T for l in t['l']), 'areas without a name left out', unnamed, 'no source', collections.Counter(t['k'] for t in T if t['x'].get('un')))
    print('scaling tables', len(scale['by']), collections.Counter(T[i]['k'] for i in scale['by']), 'curves', len(scale['cv']))
    _D = dict(sks=[], gl=[list(k) for k in terms], ci=ci, ei=ei, sc=scale, rar=S.RARITY, sh=(PICS.clear(), PICS.extend(imgs), sheet(imgs))[2], day=f'{day.day} {day:%B %Y}', K=KIND, T=[[t['n'], t['t'], KIND.index(t['k']), t['a'], t['q'], t['u'], t['f'], t['l'], t['x']] for t in T], isl=ISL, shops=shops, coin=coin, mons=mons, sets=sets, gear=gear, gsets=gsets, gshard=gshard, slots=SLOTS, gems=gems, merge=merge,
              tech=tech, charm=charm, fx=fx, pets=pets, dishes=dishes, ing=ing, mats=sorted((i for i in mats if i not in set(ing)), key=lambda i: (T[i]['a'] is None, not T[i]['u'])), cur=cur, tools=tools, box=sorted(box.values(), key=lambda i: T[i]['a'] is None), boxes=[b for b, _ in BOX] + ['Other'])
    news = wiki_news.build(T, idx)
    if news: _D['news'] = news
    return _D


def page(theme='', start=None, phone=False):
    D = data(); u, c, n = D['sh']; art = ''.join(f'.wk .isle{k}{{background-image:url({ONE.url("map_isle%d_%s.webp" % (m, "night" if theme else "day"))})}}' for k, m in enumerate(MAPS)); css = art + S.kit.images() + p_shrine_bar() + open(os.path.join(HERE, 'wiki.css'), encoding='utf-8').read(); css = css.replace('F1', F1).replace('F2', F2) + f'.wk .pic{{background-size:{c * 100}% {n * 100}%}}'
    import wiki_looks; css += wiki_looks.css(lambda p: art_of(D, p), theme).replace('F1', F1).replace('F2', F2)
    if phone: import p_phonehome as H; css += open(os.path.join(HERE, 'wiki_phone.css'), encoding='utf-8').read().replace('F1', F1).replace('F2', F2) + H.shell_css(theme)
    lens = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m20 20-4.7-4.7"/></svg>'
    surprise = '<button class="any" data-any="1">Surprise me</button>' if not phone else '<button class="any" data-any="1" aria-label="Surprise me"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7h3.5c5 0 6 10 11 10H21M3 17h3.5c1.8 0 3-1.200 4-2.800M13.500 9.800c1-1.600 2.200-2.800 4-2.800H21M18 4l3 3-3 3M18 14l3 3-3 3"/></svg></button>'
    home = '' if phone else f'<a class="hm" href="#" aria-label="Back to the home">{HOME}</a>'; back = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>' if phone else ''
    head = f'<div class="sbar one"><div>{home}<button class="tb" data-go="front">{back}Wiki</button><label class="fnd">{lens}<input type="search" placeholder="Search the wiki" aria-label="Search the wiki"></label>{surprise}</div></div>'
    return f'<style>{css}</style><div class="R {theme} wk{" ph fh" if phone else ""}">{head}<div class="in" ref="{{{{root}}}}"></div>{H.rest("", "Wiki_Phone", theme) if phone else ""}</div><!--SCRIPT-->{H.FACEJS if phone else ""}const D = {json.dumps(D, ensure_ascii=False, separators=(",", ":"))}, START = {json.dumps(start or {})};\n' + __import__("strips").JS + open(os.path.join(HERE, 'wiki.js'), encoding='utf-8').read()


def art_of(D, p):
    """The full-size picture of an entry, 'topic:Name'; None for a painted scene piece."""
    if ':' not in p: return None
    k, n = p.split(':'); t = next(t for t in D['T'] if t[0] == n and t[3] is not None and (k != 'relics' or D['K'][t[2]] == 'Relic')); return os.path.join(ONE.ICONS, PICS[t[3]])


def p_shrine_bar():
    """The bar's own rules, taken from the skills page so there is one copy."""
    src = open(p_shrine.__file__, encoding='utf-8').read(); return '\n'.join(l for l in src.splitlines() if l.startswith('.sbar')).replace('{{', '{').replace('}}', '}') + '.sbar.one{height:58px;z-index:5}'


GEM, ISLE, MON, SKL = dict(v='gems'), dict(v='isles', isl=1), dict(v='monsters', isl=1), dict(v='skills')
B = lambda f, t, th, st, ph=False: (f, t, lambda: page(th, st, ph), *((390, 844) if ph else (1440, 900)))
BOARDS = [B('Wiki_L.dc.html', 'Wiki · day', '', None), B('Wiki_D.dc.html', 'Wiki · night', 'dk', None),
          B('Wiki_List_L.dc.html', 'Wiki · gems · day', '', GEM), B('Wiki_List_D.dc.html', 'Wiki · monsters · night', 'dk', MON),
          B('Wiki_Entry_L.dc.html', 'Wiki · islands and regions · day', '', ISLE), B('Wiki_Entry_D.dc.html', 'Wiki · skills · night', 'dk', SKL),
          B('Wiki_Phone_L.dc.html', 'Wiki · phone · day', '', None, True), B('Wiki_Phone_D.dc.html', 'Wiki · phone · night', 'dk', None, True)]
