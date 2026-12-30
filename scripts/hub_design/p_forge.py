"""Gear page (24 Dec, layout agreed with the user, drafts gear8draft.js to gear13draft.js): bag or sets on the left, your five in a slowly turning ring, first swap and then upgrade in the middle, what it does to your stats on the right.
Another class needs data only: its own spread in D['spr'] (spread.mjs -> spread_fit.py) and the class of the player; rolls (sec), sets (sw) and pieces (fam) are there for all four. Your gear is kept by gear_store.js, shared with every page.
Room = the game's own painted forge (out/forge.png, ImgBg_Synthesis). Logic in forge.js. Character, worn pieces and backpack are examples; the arithmetic is the game's (gear_scaling.md section 0, checked on the user's staff, helmet and armor).
What counts as best: spread.json, thousands of possible stat sheets fought against the same foes; an estimate. 4 pieces of a set: set_worth.json."""
import core, released
import csv, json, math, os, random, sqlite3
from PIL import Image, ImageOps
import p_setup as S, p_shrine as A, p_armory as G
from p_one import url
from p_relics3 import HOME
from p_cabinet import F1, F2
HERE = G.HERE; ISL = 2; LV = 90; MINLV = 61; W4 = ('Attack', 'MaxHp', 'Defence', 'Speed')
STATS = [('Attack', 'ATK'), ('MaxHp', 'HP'), ('Defence', 'DEF'), ('Speed', 'SPD'), ('ElementMaster', 'Elemental Mastery'), ('ElementResistance', 'Elemental RES'), ('KongFuResistance', 'Physical RES'), ('CritRatePercent', 'Crit Rate'), ('CritPowerPercent', 'Crit DMG'), ('BlockPercent', 'Block Rate'), ('BlockAvoidPercent', 'Accuracy'), ('DmgAddPercent', 'DMG Boost'), ('DmgReducePercent', 'DMG RES')]
BASEP = {'BaseAttackPercent': 'Attack', 'BaseMaxHpPercent': 'MaxHp', 'BaseDefencePercent': 'Defence', 'BaseSpeedPercent': 'Speed'}
SLOT = [('Staff', 20500), ('Off-Hand', 24400), ('Helmet', 22000), ('Armor', 22500), ('Boots', 23000)]
SETS = {1: ('Repulsion', {'BaseAttackPercent': 2000, 'BaseDefencePercent': 2000}), 2: ('Barrier', {'BaseMaxHpPercent': 2000, 'BaseSpeedPercent': 2000}), 3: ('Repression', {'DmgAddPercent': 400, 'BaseAttackPercent': 2000}), 4: ('Heartsear', {'CritRatePercent': 800, 'BaseAttackPercent': 2000}), 5: ('Thunder Wrath', {'CritRatePercent': 800, 'CritPowerPercent': 1200})}
PLUS = [100, 65, 60, 65, 65]
# example backpack: slot, piece number after the slot base, item level, set
BAG = [(0, 35, 92, 0), (0, 103, 100, 3), (0, 100, 100, 0), (0, 34, 96, 0), (0, 31, 88, 0), (0, 33, 95, 0), (1, 35, 90, 0), (1, 31, 93, 0), (1, 34, 98, 0), (1, 101, 100, 1), (1, 33, 91, 0), (2, 34, 90, 0), (2, 103, 100, 4), (2, 35, 88, 0), (2, 39, 100, 0), (2, 31, 94, 0), (2, 33, 97, 0), (2, 101, 100, 1),
       (3, 35, 91, 0), (3, 103, 100, 3), (3, 34, 97, 0), (3, 31, 90, 0), (3, 100, 100, 0), (3, 33, 93, 0), (4, 35, 89, 0), (4, 103, 100, 4), (4, 34, 95, 0), (4, 39, 100, 0), (4, 31, 92, 0), (4, 104, 100, 5)]
WORN = [0, 9, 14, 19, 24]


# fights to choose under Events: key, name, line, picture, measured as (line_worth key), from, to (local, from 08:00), repeat in days. Crucible phases (facts HUB010/HUB011) and the hunt count from server day 1 = 12 Dec 2026 (assumed); Chaos Invasion every 14 days; the Chaos Tyrant shares its hours (assumed); the guild boss rests from Sunday 22:00 to Monday 08:00
EVENTS = [('cru0', 'Storm Griffin', 'Crucible of Hieromon', 3703, 'cru0', '2026-12-23', '2026-12-28', 0), ('cru1', 'Flamoenix', 'Crucible of Hieromon', 3704, 'cru1', '2026-12-28', '2027-01-02', 0), ('cru2', 'Yamata no Orochi', 'Crucible of Hieromon', 3705, 'cru2', '2027-01-02', '2027-01-07', 0),
          ('starfrost', 'Gold Mimic', 'Starfrost Fete', 3651, 'starfrost', '2026-12-25', '2027-01-08', 0), ('conquest', 'Conquest', 'Guild boss', 3601, 'conquest', '2026-12-21', '2026-12-28', 7), ('invasion', 'Chaos Invasion', '8:00 to 22:00', 3281, 'invasion', '2026-12-27', '2026-12-28', 14), ('tyrant', 'Chaos Tyrant', 'During the Chaos Invasion', 3803, 'tyrant', '2026-12-27', '2026-12-28', 14)]
ALSO = [('Grand Treasure Hunt', '2026-12-19', '2026-12-26', 7), ('Witching Hours', '2026-12-23', '2027-01-27', 0)]          # running, but nothing to gear up for
CLS = [('Shushi', 20500, 24400), ('Xianzhe', 20500, 24900), ('Huwei', 20000, 23400), ('Doushi', 20000, 23900)]
FAM = {101: ([1, 2], 601, 'Rubyheart Shard', [6, 8]), 103: ([3, 4], 602, 'Sakura Shard', [6, 10]), 104: ([5], 603, 'Thor Shard', None)}
# the Nightmare dungeon whose shards make the pieces (facts GR005); Thor shards: no dungeon known
FROM = {101: 'Aquorigin Shrine', 103: 'Hellhold'}
import four_later
FOUR = {1: 'Take 18% less damage while you have a shield', 2: 'Start every fight with a shield of 9.5% of your HP', 3: 'Deal 22% more damage to frozen or stunned enemies', 4: 'When you are hit: 15% chance of a Fire Ring around you', 5: 'When an enemy near you moves: 34% chance of a Thunder Strike'}
GEMS = [('Ruby', 5000), ('Obsidian', 5100), ('Amethyst', 5200), ('Beryl', 5300), ('Sapphire', 5400), ('Moonstone', 5500), ('Citrine', 5600), ('Amber', 5700)]
POS = {'Weapon': 0, 'SecondWeapon': 1, 'Helmet': 2, 'Clothes': 3, 'Boot': 4}


def room(th=''):
    """1440 x 900: the painted forge at 1200 wide, its edges mirrored outwards so barrel and pillar stay whole."""
    o = os.path.join(A.SPRITES, 'forge_room.webp')
    if not os.path.exists(o):
        im = Image.open(os.path.join(HERE, 'out', 'forge.png')).convert('RGB'); h = round(im.height * 1200 / im.width); im = im.resize((1200, h), Image.LANCZOS); sh = Image.new('RGB', (1440, h)); sh.paste(im, (120, 0))
        sh.paste(ImageOps.mirror(im.crop((0, 0, 120, h))), (0, 0)); sh.paste(ImageOps.mirror(im.crop((1080, 0, 1200, h))), (1320, 0)); sh.crop((0, 78, 1440, 978)).save(o, quality=90, method=6)
    if th: import p_chest; return p_chest.moon(o, 'forge_room_night.webp')
    return url('forge_room.webp')


def later(con):
    """Website only: the sets above equipment level 100, {id: (name, what two pieces give)}. Two of them have no English name yet and go by the skill four pieces give."""
    if not core.MODE.get('site'): return {}
    return {i: ({31: 'Water Blast', 32: 'Scarecrow'}.get(i, n), {k: round(v * 1e4) for k, v in json.loads(p).items()}) for i, n, p in con.execute('select suit_id,name,stats2 from decoded_equip_suits where suit_id>6')}


def data():
    con = sqlite3.connect('file:' + released.path('data/sxs_public.db') + '?mode=ro', uri=True); C = json.load(open(released.path('sim_port/data/gear_curves.json')))['curves']; other, base, cur = {}, {}, {}
    for r in csv.DictReader(open(released.path(released.path('data/level_props.csv')), encoding='utf-8-sig')):
        if r['class_id'] == '1102' and MINLV <= int(r['level']) <= 100: other[(int(r['level']), r['prop'])] = float(r['value_raw'])
        if r['class_id'] in ('1005', '1006', '1055', '1056', '1505', '1506', '1555', '1556') and MINLV <= int(r['level']) <= 100: cur[(int(r['class_id']), int(r['level']), r['prop'])] = float(r['value_raw'])
        if r['class_id'] == '81' and r['level'] == str(LV) and r['prop'].startswith('Base'): base[r['prop'][4:]] = float(r['value_raw'])
    up = lambda p: C['1200'][str(p)]['Attack'] / 1e4; R = random.Random(12); keys = {k for k, _ in STATS}; can = set(json.loads(con.execute("select OtherPropTypes from TbEquipTypeInfo where ItemType='Wand'").fetchone()[0])); kinds = [k for k in {p for _, p in other} if k in can and (k in keys or k in BASEP)]; kinds.sort(); items = []
    for s, f, lv, st in BAG:
        i = SLOT[s][1] + f; row = con.execute('select MainPropType,MainPropId,SecPropId,MainRankPropId,SecPropTypes,SecRankPropId from TbEquipInfo where ClassId=?', (i,)).fetchone(); name, = con.execute('select name from items where id=?', (i,)).fetchone()
        # the second stat of a Divine piece grows with the lower quality step
        q = row[3] - 1210; mult, mu2 = (1 + [0, 1000, 2500, 4200, 6200, 8000, 9000][z - 1210] / 1e4 for z in (row[3], row[5])); sec = R.choice([x for x in json.loads(row[4]) if x in keys]); n = [0, 2, 3, 4, 4, 4, 4][q]; lo, hi = [(.7, .8), (.7, .9), (.8, 1), (.8, 1.15), (.8, 1.25), (.8, 1.25), (.8, 1.25)][q]
        cv = lambda c, p, m=mult: cur[c, lv, p] * m
        lines = [(k, other[(lv, k)] * R.uniform(lo, hi)) for k in R.sample(kinds, n)]
        items.append(dict(mu=mult, mu2=mu2, mc=row[1], cc=row[2], id=i, s=s, n=name, q=min(q, 5), lv=lv, set=st, m=[row[0], cv(row[1], row[0])], c=[sec, cv(row[2], sec, mu2)], l=[[k, round(v)] for k, v in lines]))
    rest = {k: base[k] * m for k, m in zip(W4, (2.0, 1.75, 1.6, 1.7))}       # everything but gear: level, class, companions, relics (usual share of the level's own stats)
    rest.update(ElementMaster=2100, ElementResistance=1650, KongFuResistance=1500, CritRatePercent=1450, CritPowerPercent=6200, BlockPercent=900, BlockAvoidPercent=1500, DmgAddPercent=600, DmgReducePercent=500)
    SWO = json.load(open(os.path.join(HERE, 'set_worth.json'))); lo = lambda x: [max(0, x[0] - x[1]), x[1]]
    # what a stat sheet is worth per fight and the best spread (spread.mjs -> spread_fit.py, Archmage only)
    spr = json.load(open(os.path.join(HERE, 'spread.json')))
    # sets: worth in percent of 2 and of 4 pieces per class and fight, the measuring error taken off (set_worth.mjs)
    sw = {c: {f: [[round(lo(SWO[f'2|{k}|{f}'][f'{n}|{s}'])[0], 1) for s in SETS] for n in (2, 4)] for f in ['packs', 'boss'] + [e[0] for e in EVENTS]} for c, (k, *_) in enumerate(CLS)}
    avg = {k: other[(LV, k)] * 1.02 for k in ('ElementMaster', 'ElementResistance', 'KongFuResistance', 'CritRatePercent', 'CritPowerPercent', 'BlockPercent', 'BlockAvoidPercent')}; con2 = {int(a): json.loads(b) for a, b in con.execute('select UpgradeLevel,Items from TbEquipUpgradeMatInfo where UpgradeLevel between 50 and 101')}; TOP = 250 if core.MODE.get('site') else 100
    res = [[r['equip_level'], r['prop'], r['value']] for r in json.load(open(released.path('sim_port/data/gear_curves.json')))['resonance'] if r['equip_level'] <= TOP]
    # gems: which slots a kind fits, what it gives per tier 1-15, and what a certain merge to the next tier takes (facts GSUP008/009)
    gem = lambda i: (lambda pos, p: ([POS[x] for x in json.loads(pos)], json.loads(con.execute('select Props from TbEquipAttributesPropsInfo where Id=?', (p,)).fetchone()[0])[0]))(*con.execute('select InlayEquipPos,SpecialPropId from TbGemPartInfo where ClassId=?', (i,)).fetchone())
    gems = [dict(n=n, id=i, on=gem(i + 1)[0], v=[sorted([[k, v] for k, v in gem(i + r)[1].items()], key=lambda x: x[0] not in BASEP) for r in range(1, 16)]) for n, i in GEMS]
    gmg = [[r - 1, 1, m, c * (miss + 1 if rate < 10000 else 1), rate / 100] if hi else [r - 1, 1, m, c, 100] for r, c, m, hi, rate, miss in con.execute('select Rank,RequireCount,NeedMaterialRank,IsHighRankMerge,BaseRate,PercentMininum from TbGemMergeInfo order by Rank')]
    inc = json.load(open(os.path.join(HERE, 'gear_income.json')))['ranks']['Expert']; fam = [dict(f=f, **{'from': FROM.get(f)}, nk={101: 'Rubyheart', 103: 'Sakura', 104: 'Thor'}[f], sets=s, sh=sh, sn=sn, run=run, ids=[b + f for _, b in SLOT], cid=[[w + f, o + f] + [b + f for _, b in SLOT[2:]] for _, w, o in CLS], cn=[[con.execute('select name from items where id=?', (b + f,)).fetchone()[0] for b in (w, o, 22000, 22500, 23000)] for _, w, o in CLS], nm=[con.execute('select name from items where id=?', (b + f,)).fetchone()[0] for _, b in SLOT]) for f, (s, sh, sn, run) in FAM.items()]
    k20 = json.loads(con.execute("select OtherPropTypes from TbEquipTypeInfo where ItemType='Wand'").fetchone()[0]); av = {k: round(other[(100, k)] * 1.025) for k in k20}          # one line of a level 100 Mythic or Divine piece, average roll
    # the second stats a slot can roll per class, with their weight (facts GR004)
    sec = [[(lambda r: [[k, w] for k, w in zip(json.loads(r[0]), json.loads(r[1]))])(con.execute('select SecPropTypes,SecPropWeights from TbEquipInfo where ClassId=?', (b + 103,)).fetchone()) for b in (w, o, 22000, 22500, 23000)] for _, w, o in CLS]
    mb, = {float(r['value_raw']) for r in csv.DictReader(open(released.path(released.path('data/level_props.csv')), encoding='utf-8-sig')) if r['class_id'] == '451' and r['level'] == str(LV) and r['prop'] == 'BaseElementMaster'}
    mult = [0, 1000, 2500, 4200, 6200, 8000, 9000]; pool = [[dict(id=r[0], n=r[1], q=min(r[2] - 1210, 5), mu=1 + mult[r[2] - 1210] / 1e4, mu2=1 + mult[r[8] - 1210] / 1e4, mc=r[3], cc=r[4], m=r[5], c=[x for x in json.loads(r[6]) if x in keys], sets=[int(x) for x in json.loads(r[7] or '{}')], k=[0, 2, 3, 4, 4, 4, 4][r[2] - 1210]) for r in con.execute('select e.ClassId,i.name,e.MainRankPropId,e.MainPropId,e.SecPropId,e.MainPropType,e.SecPropTypes,e.SuitId,e.SecRankPropId from TbEquipInfo e join items i on i.id=e.ClassId where e.ClassId between ? and ? and e.MainPropId in (1006,1506) order by e.ClassId desc', (b, b + 104))] for _, b in SLOT]
    # scrapping a piece: Raw and Refined Ore, or 20 shards of its set (facts GSUP001); what one such shard trades for at the standard price (TbTradingPostItemInfo, lots of 10)
    ids = {p['id'] for q in pool for p in q} | {t['id'] for t in items} | {b + f for f in FAM for _, w, o in CLS for b in (w, o, 22000, 22500, 23000)}
    ry = {i: [[int(k), n] for k, n in json.loads(v or '{}').items()] for i, v in con.execute('select ClassId,RecycleReward from TbItemInfo where ClassId in (%s)' % ','.join(map(str, ids)))}
    unit = {i: p / n for i, p, n in con.execute('select ClassId,StandardPrice,TradeFixedCount from TbTradingPostItemInfo')}; shp = {i: unit[y[0][0]] for i, y in ry.items() if len(y) == 1 and y[0][0] in unit and y[0][1] == 20}
    return dict(ry=ry, shp=shp, k20=k20, av=av, sec=sec, pool=pool, av2={k: other[(LV, k)] * 1.02 for k in ('Attack', 'MaxHp', 'Defence')}, mb=mb, gems=gems, gmg=gmg, inc=inc, fam=fam, four={**FOUR, **(four_later.FOUR if TOP > 100 else {})}, stats=STATS, basep=BASEP, base=base, rest=rest, items=items, worn=WORN, plus=PLUS, gem0=[dict(g=0, t=2), None, None, None, None], up=[0] + [up(p) for p in range(1, TOP + 1)], spr={0: spr}, avg=avg, kinds=kinds, minlv=MINLV, cv={c: {p: [round(cur[c, l, p], 2) for l in range(MINLV, 101)] for (c1, l1, p) in cur if c1 == c and l1 == 100 and p in keys} for c in {c for c, _, _ in cur}}, sw=sw, events=[[k, n, t, a, b, r] for k, n, t, _, _, a, b, r in EVENTS], also=ALSO, sets={**SETS, **later(con)}, slots=[s for s, _ in SLOT], cost={k: [v.get('41300', 0), v.get('41301', 0), v.get('1', 0)] for k, v in con2.items()}, res=res)



def bags(): return json.load(open(os.path.join(HERE, 'gear_bags.json'), encoding='utf-8'))      # gear_bags.py
def bag_ids(): return sorted({t['id'] for b in bags()['bags'] for t in b['items']} | {q['id'] for p in bags()['pool'] for s in p for q in s} | (__import__('newstart').gear_ids() if core.MODE.get('site') else set()))


def more(D):
    """The bags of the other classes, and the example bag of the Archmage in the form gear_store.js keeps."""
    B = bags(); D['cv'] = {**{int(k): v for k, v in B.pop('cv').items()}, **D['cv']}; D['bags'] = B; D['bag0'] = bag0(D)
    con = sqlite3.connect('file:' + released.path('data/sxs_public.db') + '?mode=ro', uri=True); D['ry'].update({i: [[int(k), n] for k, n in json.loads(v or '{}').items()] for i, v in con.execute('select ClassId,RecycleReward from TbItemInfo where ClassId in (%s)' % ','.join(map(str, bag_ids())))})
    D['cost'].update({k: [v.get('41300', 0), v.get('41301', 0), v.get('1', 0)] for k, v in ((int(a), json.loads(b)) for a, b in con.execute('select UpgradeLevel,Items from TbEquipUpgradeMatInfo where UpgradeLevel<50'))}); D.pop('items'); return D


def bag0(F): return dict(items=[{k: t[k] for k in ('id', 's', 'n', 'q', 'lv', 'set', 'mu', 'mu2', 'mc', 'cc', 'm', 'c', 'l')} for t in F['items']], worn=F['worn'], plus=list(F['plus']), gems=F['gem0'], weeks={}, mine=False)


CSS = A.CSS[A.CSS.index('.sh *'):A.CSS.index('/* the stone wall */')] + open(os.path.join(HERE, 'forge.css'), encoding='utf-8').read()


def page(th='', phone=False):
    D = data(); more(D); D['art'] = {t['id']: G.art(t['id']) for t in D['bag0']['items']}; D['art'].update({i: G.art(i) for f in D['fam'] for q in f['cid'] for i in q}); D['art'].update({p['id']: G.art(p['id']) for q in D['pool'] for p in q}); D['ga'] = [[S.trim(f"items/{g['id'] + t + 1}") for t in range(15)] for g in D['gems']]; D['sh'] = {f['sh']: S.trim(f"items/{f['sh']}") for f in D['fam']}; D['em'] = {k: S.trim(f'monsters/{m}') for k, _, _, m, *_ in EVENTS}; D['cls'] = S.P3.data()['isl'][ISL]['cls']; D['clsn'] = [x['cls'] for x in S.P3.data()['isl']]; D['art'].update({i: G.art(i) for i in bag_ids()}); D['mat'] = [S.trim(f'items/{i}') for i in (41300, 41301, 1, 2)]; D['yi'] = {k: S.trim(f'items/{k}') for y in D['ry'].values() for k, _ in y}; css = S.images() + CSS.replace('ROOM', room(th)).replace('GFX', url('gear_fx.webp')).replace('BETTER', url('gear_better.png')).replace('SHIRT', url('wd_shirt.png')).replace('CHECK', url('game_check.png')).replace('HOLEON', url('hole_on.png')).replace('HOLEOFF', url('hole_off.png')).replace('F1', F1).replace('F2', F2)
    ic = lambda c, on='', t='': f'<div class="ic{" on" if on else ""}"><i class="im {c}"></i>{on and f"<span>{on}{t}</span>"}</div>'; I = S.P3.data()['isl']
    head = ('<div class="sbar"><div><a class="hm" href="#" aria-label="Back to the home">' + HOME + '</a>' + '<span class="tb on">My gear</span>' + '<div class="en"><button data-add="1">Add gear</button></div></div><div>'
            + ''.join(f'<button class="ic il" data-isl="{i}" title="{I[i]["n"]}" aria-label="{I[i]["n"]}"><i class="im ki{i}"></i><span>{I[i]["n"]}<small>Level {I[i]["cap"]}</small></span></button>' for i in range(8)) + '<u class="ln"></u>' + ''.join(f'<button class="ic cl" data-c="{i}" aria-label="{I[ISL]["cls"][i]}"><i class="im kem ke{ISL}{i}"></i><span>{I[ISL]["cls"][i]}</span></button>' for i in range(4)) + '<u class="ln"></u><div class="sg" id="sg"></div></div></div>')
    if phone: return phone_page(th, css, D, I)
    return f'<style>{css}</style><div class="frg sh {th}">{head}<div class="stg" ref="{{{{root}}}}"></div></div><!--SCRIPT-->const D = {json.dumps(D, ensure_ascii=False, separators=(",", ":"))};\n' + open(os.path.join(HERE, 'gear_store.js'), encoding='utf-8').read() + open(os.path.join(HERE, 'forge.js'), encoding='utf-8').read().replace('//CORE', open(os.path.join(HERE, 'gear_core.js'), encoding='utf-8').read())


def phone_page(th, css, D, I):
    """The forge on a phone (30 Dec, forge_phone.js and .css): same gear, goals and prices as the desktop page."""
    import p_phonehome as P
    rd = lambda n: open(os.path.join(HERE, n), encoding='utf-8').read(); css += rd('forge_phone.css').replace('F1', F1).replace('F2', F2)
    top = '<div class="tpp"><button class="wh" data-pk="1" aria-label="Island, class and fight"></button><button class="ad" data-add="1">Add gear</button></div>'
    pick = ('<button class="vlp pkv" data-vx="1" aria-label="Close" tabindex="-1"></button><section class="pks"><h4>Island</h4><div class="op2">' + ''.join(f'<button class="il" data-isl="{i}" aria-label="{I[i]["n"]}"><i class="im ki{i}"></i><span>{I[i]["n"]}</span></button>' for i in range(8))
            + '</div><h4>Class</h4><div class="op2">' + ''.join(f'<button class="cl" data-c="{i}" aria-label="{I[ISL]["cls"][i]}"><i class="im kem ke{ISL}{i}"></i><span>{I[ISL]["cls"][i]}</span></button>' for i in range(4)) + '</div><h4>Fight</h4><div class="sg"></div></section>')
    js = rd('gear_store.js') + rd('forge.js').replace('//CORE', rd('gear_core.js')).replace('class Component extends', 'class Forge extends') + rd('forge_phone.js')
    return f'<style>{css}{P.shell_css(th)}</style><div class="frg sh fh phf {th}"><div class="stg" ref="{{{{root}}}}"></div>{top}{pick}{P.rest("", "Gear_Phone", th)}</div><!--SCRIPT-->{P.FACEJS}const D = {json.dumps(D, ensure_ascii=False, separators=(",", ":"))};\n' + js


BOARDS = [('Gear_Phone_L.dc.html', 'Gear · phone · day', lambda: page('', True), 390, 844), ('Gear_Phone_D.dc.html', 'Gear · phone · night', lambda: page('dk', True), 390, 844), ('Gear_Forge_L.dc.html', 'Gear · forge · day', page, 1440, 900), ('Gear_Forge_D.dc.html', 'Gear · forge · night', lambda: page('dk'), 1440, 900)]
