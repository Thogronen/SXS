"""The home on a big screen (user's choice, 22 Dec: the strip). One setup for the whole hub sits over both cards: island, class, fight, and which event.
Pets and relics really change (pets_modes.json, relic_values), from an example collection. Techniques and Charms are the best the fight engine found (sets.json); gear is an example.
Also here: the event button top right with its panel. Names, bosses, rewards and dates are the game's (TbActivityInfo 209: 18 December, 503 hours; boss and party 335 hours from 25 December)."""
import released
import csv, glob, json, math, os, re
from p_one import *
from core import MODE
import p_calendar, p_house, p_pets3 as P3, kit

HERE_ = os.path.dirname(os.path.abspath(__file__))
OWN = {'Terragon': 1, 'Kels': 2, 'Armopi': 1, 'Falko': 0, 'Boaro': 1, 'Mandragora': 0, 'Cabbage Dog': 1, 'Herbote': 1, 'Sylvaerie': 1, 'Zeioletus': 1}      # an example collection, large enough that the classes really want different pets
RVAL = json.load(open(glob.glob(os.path.join(SXS, 'site', 'public', 'data', 'relic_values.*.json'))[0], encoding='utf-8'))
ELEM = ['Wind', 'Water', 'Fire', 'Light', 'Dark']      # 4 relic slots each, 20 in all (facts LM015)


def example_relics():
    """Eight per element, so four can be picked on every island: from Verdantglade 1 Gold, 2 Orange, 3 Purple, and from Cinder Ridge 1 Gold, 1 Orange."""
    o = {e: [] for e in ELEM}
    for q, reg, n in (('Gold', 0, 1), ('Orange', 0, 2), ('Purple', 0, 3), ('Gold', 1, 1), ('Orange', 1, 1)):
        for e in ELEM: o[e] += [int(r) for r, x in sorted(RVAL['relics'].items()) if x['element'] == e and x['quality'] == q and x['region'] == reg][:n]
    return o


BYEL = example_relics(); RELICS = [r for e in ELEM for r in BYEL[e]]
GEARS = {'main': {'Shushi': 20527, 'Xianzhe': 20527, 'Huwei': 20027, 'Doushi': 20027, 'Fashi': 20527, 'Zhanshi': 20027}, 'off': {'Shushi': 24427, 'Xianzhe': 24927, 'Huwei': 23427, 'Doushi': 23927}, 'worn': [22027, 22527, 23027]}      # example: the Gold set of Level 70. Off-hand per class: TbEquipTypeInfo (a Mage or Warrior has none)
ORDER = [c for c, _ in P3.CL] + ['Fashi', 'Zhanshi']      # the order of the class icons in kit.js
TINT = {'Shushi': '#5981ca', 'Fashi': '#5981ca', 'Xianzhe': '#5eaa96', 'Huwei': '#c39054', 'Doushi': '#d9645d', 'Zhanshi': '#d9645d'}      # TbProfessionBaseInfo.BgColor
# rarities of Techniques, Charms and pet skills (TbSkillRankInfo; names Quality.*, colorful_skill_gacha_panel_tab) and how many stars each has; relics: 6 stars (TbTreasureInfo.StarMax)
RARITY = ['Rare', 'Epic', 'Legendary', 'Mythic', 'Divine', 'Chroma']; STARS = [1, 2, 3, 5, 7, 10]
QI = {'Blue': 0, 'Purple': 1, 'Orange': 2, 'Gold': 3, 'Red': 4, 'Rainbow': 5}
# examples: rarity, stars, level
XP = {'Terragon': (1, 70), 'Kels': (2, 70), 'Armopi': (0, 64), 'Falko': (1, 60), 'Boaro': (0, 60), 'Mandragora': (1, 66), 'Cabbage Dog': (1, 70), 'Herbote': (0, 66), 'Sylvaerie': (1, 65), 'Zeioletus': (0, 68)}      # stars, level; the skill's rarity is OWN
XR = [(7, 6), (6, 3), (6, 1), (5, 2), (5, 0), (6, 4), (4, 1), (5, 0)]
STARS_OF = {r: XR[(7 * j + i) % 8] for i, e in enumerate(ELEM) for j, r in enumerate(BYEL[e])}      # example level and stars of every relic you own, the same on the home and the relics page
# every stat the game's stats page always shows (TbPropCfgInfo Main and Addition without HideWhenNoValue); numbers are examples
MAINS = [('ATK', '15,482'), ('HP', '66,230'), ('DEF', '13,164'), ('SPD', '10,815')]      # of the first setup (Sorcerer, Cinder Ridge, bosses); any other is worked out from it
MORE = [('Crit Rate', '24.6%'), ('Crit DMG', '162%'), ('Crit RES', '12.1%'), ('Accuracy', '19.4%'), ('Block Rate', '7.2%'), ('Block Efficiency', '35%'), ('DMG Boost', '8.5%'), ('DMG RES', '6.0%'), ('Healing Boost', '3.0%'),
        ('Effect Hit Rate', '890'), ('Effect RES', '720'), ('Elemental Mastery', '1,460'), ('Elemental RES', '930'), ('Physical Mastery', '640'), ('Physical RES', '810')]
ELST = [(204, 144), (266, 98), (174, 180), (240, 120), (180, 144)]      # Affinity, Aegis
SLOTS = ['Main', 'Off-Hand', 'Helmet', 'Armor', 'Boots']      # game_names.csv gear_slot
# The best 4 Techniques and 4 Charms per island, class and fight, found by trying them in the rules fight engine (sets_search.py). Replaces the hand-set loadouts, which won 1.7 to 8 times less.
SETS = json.load(open(os.path.join(HERE_, 'sets.json'), encoding='utf-8'))['sets']
TECHS, CHARMS = (sorted({x for v in SETS.values() for x in v[k]}) for k in (0, 1))
# an example of each skill as you own it: all Legendary, as in the search; stars and level differ
XT, XCH = ({x: (2, (j * 7 + 2) % 3, 70 - 2 * (j * 5 % 4)) for j, x in enumerate(ids)} for ids in (TECHS, CHARMS))
def sets():
    """[island][class][fight]: 0 bosses, 1 packs, 2 events (a boss), 3 arena"""
    return [[[SETS[f'{i}|{c}|{f}'] for f in ('boss', 'packs', 'boss', 'arena')] for c in (ORDER[:4] if i else ORDER[4:])] for i in range(8)]
SERVER = '2026-12-12'      # the day your server opened (the user's own; Storm Griffin on 23 December fits it). Everything that follows the server's day counts from it
BOSSES = {'ShiJiu': ('Storm Griffin', 3703), 'FengHuang': ('Flamoenix', 3704), 'DaShe': ('Yamata no Orochi', 3705), 'Long': ('Primordial Loong', 3706), 'YinHeJiShen': ('Galactic Mecha', 3707), 'YueErDeLa': ('Yoldra', 3708), 'HongLing': ('Arcuryx', 3709)}      # one per island (facts RF001)
def csets():
    """[island][class][Crucible boss]: the best set against that very boss, its weakness counted (crucible_fights.py, sets_search.py, then crucible_pick.mjs: the general boss set stays unless another is 3% better)"""
    return [[[SETS[f'{i}|{c}|c{b}'] for b in range(7)] for c in (ORDER[:4] if i else ORDER[4:])] for i in range(8)]
def foes():
    """What a boss is weak to and resists (data/monster_resistances.csv, monster_resist.py). c: the Crucible bosses; q: the two of Conquest's four bosses that have a weakness (stages 4101-4104). Row: picture, name, [[element, damage it takes from it]] where that is 5% or more off."""
    rows = list(csv.DictReader(open(released.path('data/monster_resistances.csv'), encoding='utf-8'))); R = {(int(r['monster_id']), int(r['group_no'])): r for r in rows}
    def row(m, g):
        r = R.get((m, g)) or R[(m, 0)]; return [m, r['name'], sorted([[ELEM.index(e), float(r[e.lower() + '_taken'])] for e in ELEM if abs(float(r[e.lower() + '_taken']) - 1) >= .05], key=lambda x: -x[1])]
    return dict(c=[row(b[1], 3) for b in BOSSES.values()], q=[row(m, 2) for m in (3601, 3608)])
def tech_elements():
    """The elements a Technique deals, from its own text. Two or more: each is listed. Physical is not in a weakness, so it stays out."""
    tx = json.load(open(released.path('data/text/resolved_keys.json'), encoding='utf-8'))['keys']
    say = {t: re.sub('<[^>]+>', '', tx[f'item_{t}_func_desc']['5eaa2fd3'] or '') for t in TECHS}
    return {t: sorted({ELEM.index(e) for e in re.findall(r'(Wind|Water|Fire|Light|Dark)(?= (?:Doom )?DMG|,? (?:and|or) \w+ DMG)', v)}) for t, v in say.items()}
def crucible():
    """Per server rank: how many days the server keeps it (TbRankKeepTimeInfo, OpenTest) and which boss stands in the Crucible for how long (TbSecretAreaPhaseInfo). The client counts days within the rank (SelectSecretAreaInfo)."""
    con = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True); ks = list(BOSSES); o = []
    for r, d in con.execute("select Rank, RankKeepDays from TbRankKeepTimeInfo where ReleaseType='OpenTest'"):
        p = [[ks.index(k), n] for k, n in con.execute('select SecretStyle, OpenDays from TbSecretAreaPhaseInfo where Rank=? order by "Index"', (r,))]
        if p: o.append([d, p])
    return dict(rk=o, n=[b[0] for b in BOSSES.values()], im=[b[1] for b in BOSSES.values()])
# One list for everything. The same task in the dailies, the event and the pass is one row with the highest count (TbTaskInfo Daily, Weekly, BattlePass 1, ActivityTask 209).
# text, what it pays for (i2 Dawnium, i58 Pilgrimage Pass, i3006 Starfrost Crest, i17 Auroradrasil Energy), first event day it can be done
TODAY = [('Buy 6 things at the Vendor Booth', ['i2', 'i3006'], 0), ('Pray twice at the Goddess Statue', ['i58', 'i3006'], 0), ('Draw once at the Gacha', ['i3006'], 0), ('Summon a pet once', ['i3006'], 0), ('Spend 30 Stamina', ['i2'], 0),
         ('Challenge Fantasia Ascent once', ['i2'], 0), ('Clear the Daily Dungeon once', ['i2'], 0), ('Explore Material Realms 5 times', ['i2'], 0), ('Clear wave 3 in Split Mirage', ['i2'], 0), ('Take part in Conquest once', ['i2'], 0), ('Fight in the Arena once', ['i2'], 0),
         ('Claim the Crucible of Hieromon', ['i2'], 0), ('Finish 1 Vista Dispatch', ['i2'], 0), ('Finish 2 Commissions', ['i58'], 0), ('Do 3 Destiny Explorations', ['i58'], 0), ('Fight the Gold Mimic', ['i3006'], 7), ('Open a Wonder Box', ['i3006'], 7), ('Log in and claim your login rewards', ['i3006'], 0)]
# Witching Hours (TbAstrologicalSeasonActivityInfo): 14 login rewards from the first day of the season; its goals (TbSevenDayTaskGroupInfo 100, Witching Emblems) open 336 hours in, on day 15 of the season, and stay until it ends.
# day: the row that also counts for a goal then; goals: the last step of each line that everyday play fills
SEASON = dict(sign=('Claim your season login reward', ['i261']), day=[4, 11, 14], goals=[('Spend 3,000 Stamina', ['i261']), ('Do 240 Destiny Explorations', ['i261']), ('Challenge Hieromons on 16 days', ['i261']), ('Take part in Guild Clash 6 times', ['i261']), ('Reach 80% exploration in Whaleback', ['i261'])])
WEEK = [('Buy 15 things at the Vendor Booth', ['i2'], 0), ('Spend 400 Stamina', ['i2'], 0), ('Do 30 Destiny Explorations', ['i2', 'i58'], 0), ('Claim Daily Dungeon rewards 8 times', ['i2', 'i58'], 0), ('Sign in on 4 days', ['i2', 'i58'], 0), ('Take part in Conquest 7 times', ['i58'], 0), ('Explore Material Realms 50 times', ['i58'], 0)]
# Grand Treasure Hunt (TbActivePayInfo tasks 11007-11013 daily, 11141-11142 once a hunt): the same tasks are one row with the higher count. Row number: its text then, or '' to keep it
HUNT = {'today': {0: '', 6: 'Clear the Daily Dungeon twice', 7: 'Explore Material Realms 10 times', 9: '', 11: 'Claim the Crucible of Hieromon T3 rewards', 14: '', 17: ''}, 'week': {0: 'Buy 25 things at the Vendor Booth', 1: 'Spend 600 Stamina'}}
PASS = [('Claim Daily Dungeon rewards 30 times', ['i58'], 0), ('Pray 40 times at the Goddess Statue', ['i58'], 0), ('Draw 50 times at the Gacha', ['i58'], 0), ('Summon 25 pets', ['i58'], 0), ('Claim your pass rewards', ['i58'], 0)]
EVT = [('Reach the top 4 in Savage Epoch twice', ['i3006'], 0), ('Guess right 10 times in Savage Epoch', ['i3006'], 0), ('Play Savage Epoch 4 times', ['i3006'], 0), ('Join Starfrost Bash 14 times', ['i3006'], 7), ('Spend your Crests and Gift Cards', ['i3006'], 0)]
MODES = ['starfrost', 'crucible', 'conquest', 'tyrant', 'invasion']      # the order of EVENTS
FIGHTS = ['Bosses', 'Map', 'Events', 'Arena']
# in-game event names and their boss (TbActivityDomainBossInfo, TbActivityDifficultyChallengeInfo, client text)
# only what you can fight now: the running event, then the ones that keep coming back
# picture, name, when, which fight (MODES), island of the boss (the Crucible's rotating boss brings its own), short name for the button.
# the two Crucible rows are filled in on the page from the day your server opened (crucible())
# {chaos}: every 14 days from 12 January 2025, 08:00 for 14 hours (TbPeriodicActivityInfo, DemonInvade)
EVENTS = [(3651, 'Starfrost Fete', '25 December to 8 January', 0, -1, 'Starfrost Fete'), (3704, 'Crucible: Flamoenix', 'Every day until {next}', 1, 1, 'Crucible'), (3703, 'Crucible: Storm Griffin', '{next} to {end}', 1, 0, 'Crucible'), (3601, 'Conquest', 'Every day', 2, -1, 'Conquest'), (3803, 'Chaos Tyrant', '{chaos}', 3, -1, 'Chaos Tyrant'), (3281, 'Chaos Invasion', '{chaos}', 4, -1, 'Chaos Invasion')]


def picks():
    """Best lineup and top relics from the example collection, per island, fight and class."""
    d = P3.data(); byid = {p['id']: p for p in d['pets']}; ids = [p['id'] for p in d['pets'] if p['n'] in OWN]
    V = RVAL['values']; M = json.load(open(os.path.join(HERE_, 'relics_modes.json')))      # relics_modes.py: packs and each event
    shown = lambda r: (-QI[RVAL['relics'][str(r)]['quality']], -STARS_OF[r][1], -r)      # the order of the game's own relic page: rarity, stars, newest first (TreasureComparer.TreasurePanelComparerQualityPriorityList); elements Wind, Water, Fire, Light, Dark (TreasureTabCatalog)
    best = lambda v: [sorted(sorted((r for r in BYEL[e] if str(r) in v), key=lambda r: -v[str(r)][STARS_OF[r][1]])[:4], key=shown) for e in ELEM]
    pets, rel = [], []
    for i in range(0, 8):
        pets.append([]); rel.append([])
        for f in range(4):
            pets[-1].append([]); rel[-1].append([])
            if f == 3 and not i: continue      # the Arena opens on Cinder Ridge
            for c, _ in P3.CL:
                def team(R):
                    def sc(x): r = R[str(x)]; r = r[OWN[byid[x]['n']]] or r[byid[x]['c0']]; return r[0] if f == 2 else r[2]
                    first = max(ids, key=sc); left = sorted((x for x in ids if x != first), key=lambda x: (-byid[x]['q'], -sc(x)))
                    got, rest = {byid[first]['t']}, []
                    for x in left:
                        if byid[x]['t'] not in got: got.add(byid[x]['t']); rest.append(x)
                    rest += [x for x in left if x not in rest]
                    return [first] + rest[:3]
                pets[-1][-1].append([team(t[str(i)][c]) for t in d['evr']] if f == 2 else team((d['res'][f] or d['res'][0])[str(i)][c]))      # events: one line-up each, as on the Pets page
                k = c if i else 'Fashi' if c in ('Shushi', 'Xianzhe') else 'Zhanshi'
                rel[-1][-1].append([best(M[str(i)][m][k]['r']) for m in MODES] if f == 2 else best(M[str(i)]['packs'][k]['r'] if f == 1 else V[str(i)]['PvP' if f == 3 else 'PvE'][k]))
    return pets, rel


# what a class adds to your own level and rank stats (class_stats.csv, checked against TbProfessionBaseInfo); a Mage or Warrior on Verdantglade
def features():
    con = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True); T = {r[0]: r[1:] for r in con.execute('select class_name, base_hp_pct, base_atk_pct, base_def_pct, base_spd_pct, block_pct, crit_pct, block_pierce_pct, crit_res_pct, cure_add_pct from decoded_class_stats')}
    L = {}
    for l in open(released.path(released.path('data/level_props.csv')), encoding='utf-8'):
        a = l.split(',')
        if (a[0], a[1]) in (('1', '70'), ('50', '7')) and a[2] in ('BaseMaxHp', 'BaseAttack', 'BaseDefence', 'BaseSpeed'): L[a[2]] = L.get(a[2], 0) + int(a[3])
    base = [L[k] for k in ('BaseMaxHp', 'BaseAttack', 'BaseDefence', 'BaseSpeed')]; names = ['HP', 'ATK', 'DEF', 'SPD', 'Block Rate', 'Crit Rate', 'Accuracy', 'Crit RES', 'Healing Boost']
    return dict(zip(names, base)), [[[[n, float(v)] for n, v in zip(names, T[c]) if float(v)] for c in x['cls']] for x in P3.data()['isl']]


def facts():
    pets, rel = picks(); isl = [dict(n=x['n'], cls=x['cls']) for x in P3.data()['isl']]
    con = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)
    nm = {r: con.execute('select name from items where id=?', (r,)).fetchone()[0] for r in RELICS + CHARMS}
    nm.update({g: item_name(g) for g in {*GEARS['main'].values(), *GEARS['off'].values(), *GEARS['worn']}}); nm.update({s: item_name(s) for s in TECHS}); nm.update({P3.PETS[n]['id']: n for n in OWN})
    dt_ = json.load(open(os.path.join(HERE_, 'setup_details.json'), encoding='utf-8')); gone = [x for k, l in (('tech', TECHS), ('charm', CHARMS), ('rel', RELICS)) for x in l if str(x) not in dt_[k]]; assert not gone, f'the sets are newer than setup_details.json: run setup_details.py ({gone[:5]})'
    tx = json.load(open(released.path('data/text/resolved_keys.json'), encoding='utf-8'))['keys']
    say = {x: re.sub('<[^>]+>', '', tx[f'item_{x}_func_desc']['5eaa2fd3'] or '') for x in [*CHARMS, *TECHS]}
    st = {r[0]: r[1] for r in ((a, b) for a, b in ((x[1], x[2]) for x in csv.reader(open(released.path('data/game_names.csv'), encoding='utf-8-sig')) if x[0] == 'stat'))}
    gives = {}
    for r in RELICS:
        a, b, q = con.execute('select t.LevelPropTypes, t.StarPropTypes, i.quality from TbTreasureInfo t join items i on i.id=t.ClassId where t.ClassId=?', (r,)).fetchone(); gives[r] = [st[json.loads(a)[0]], st[json.loads(b)[0]], QI[q]]
    gmain = {g: st[con.execute('select MainPropType from TbEquipInfo where ClassId=?', (g,)).fetchone()[0]] for g in {*GEARS['main'].values(), *GEARS['off'].values(), *GEARS['worn']}}
    pp = {P3.PETS[p['n']]['id']: dict(sk=p['skill'], tx=p['text'], c=OWN[p['n']], s=XP[p['n']][0], lv=XP[p['n']][1], t=['Attack', 'Tank', 'Support'][p['t']]) for p in P3.data()['pets'] if p['n'] in OWN}
    base4, fe = features()
    more = json.load(open(os.path.join(HERE_, 'setup_details.json'), encoding='utf-8'))      # setup_details.py
    gr = json.load(open(os.path.join(HERE_, 'growth_all.json'), encoding='utf-8'))      # growth_all.py
    return dict(gr=gr, base4=base4, fe=fe, own=[P3.PETS[n]['id'] for n in OWN], say=say, dt=more, gives=gives, gmain=gmain, pp=pp, xt=XT, xc=XCH, xr=STARS_OF, rar=RARITY, smax=STARS, mains=MAINS, more=MORE, elst=ELST, pets=pets, rel=rel, isl=isl, sets=sets(), csets=csets(), foe=foes(), te=tech_elements(), cru=crucible(), season=SEASON, srv=SERVER, ev=[list(e) for e in EVENTS], names=nm, el=ELEM, gear=[[GEARS['main'][c], GEARS['off'].get(c, 0)] + GEARS['worn'] for c in ORDER], slots=SLOTS, today=TODAY, week=WEEK, passes=PASS, evt=EVT, hunt=HUNT)


def even(ids, folder, lo, hi):
    """Pictures fill their box by the longest side, so wide or thin ones look small. Scale each by how much of it you see."""
    from PIL import Image
    seen = {}
    for i in ids:
        im = Image.open(os.path.join(P3.SPRITES, f'trim_{folder}_{i}.png')).convert('RGBA'); w, h = im.size
        seen[i] = (sum(im.getchannel('A').histogram()[41:]) / max(w, h) ** 2) ** .5
    mid = sorted(seen.values())[len(seen) // 2]
    return ''.join(f':is(.mid,.nmr) .x{i}{{scale:{min(hi, max(lo, mid / v)):.2f}}}' for i, v in seen.items())


# Width, height, left, top of each character between the gear: the largest size where the pose stays clear of every gear item
POSE = {'Doushi_f': (315, 410, 98, 2), 'Doushi_m': (429, 356, 0, 30), 'Fashi_f': (257, 410, 128, 2), 'Fashi_m': (331, 410, 90, 2), 'Huwei_f': (286, 410, 112, 2), 'Huwei_m': (343, 404, 84, 6), 'Shushi_f': (287, 410, 112, 2), 'Shushi_m': (365, 362, 68, 0), 'Xianzhe_f': (345, 386, 84, 14), 'Xianzhe_m': (370, 410, 58, 2), 'Zhanshi_f': (250, 410, 130, 2), 'Zhanshi_m': (309, 410, 102, 2)}


def skill_sheet():
    """Every Technique, Charm and Crucible boss in one picture. A Charm is cut to the part inside its frame. The file is named after its contents, so other skills make another picture."""
    import hashlib
    from PIL import Image
    ids = [('items', x) for x in [*TECHS, *CHARMS]] + [('monsters', b[1]) for b in BOSSES.values()]; n = math.ceil(len(ids) ** .5); C = 116; rows = math.ceil(len(ids) / n); name = f'skill_sheet_{hashlib.md5(repr(ids).encode()).hexdigest()[:8]}.webp'; out = os.path.join(P3.SPRITES, name); sh = Image.new('RGBA', (n * C, rows * C)); o = ''
    for i, (d, x) in enumerate(ids):
        try: trim(f'{d}/{x}')      # makes the cut-out; only the sheet itself goes on the canvas
        except KeyError: pass
        im = Image.open(os.path.join(P3.SPRITES, f'trim_{d}_{x}.png')).convert('RGBA')
        if x in CHARMS: w, h = im.size; im = im.crop((round(w * .087), round(h * .087), round(w * .913), round(h * .913)))
        k = 112 / max(im.size); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); sh.paste(im, (i % n * C + (C - im.width) // 2, i // n * C + (C - im.height) // 2))
        o += f'.{"m" if d == "monsters" else "x"}{x}{{background-image:url({url(name)});background-size:{n}00% {rows}00%!important;background-position:{i % n / (n - 1) * 100:.3f}% {i // n / (rows - 1) * 100:.3f}%!important}}'
    if not os.path.exists(out): sh.save(out, quality=88, alpha_quality=92, method=6)
    return o


def images():
    o = {f'x{r}': trim(f'relics/{r}') for r in RELICS}
    o.update({f'x{P3.PETS[n]["id"]}': P3.pic(n) for n in OWN})
    o.update({f'm{e[0]}': trim(f'monsters/{e[0]}') for e in [*EVENTS, (3608,)] if e[0] not in (3703, 3704)})
    o.update({'ev': trim('items/3006'), 'i23': trim('items/23'), 'i3006': trim('items/3006'), 'i3007': trim('items/3007'), 'i2': trim('items/2'), 'i58': trim('items/58'), 'i17': trim('items/17'), 'i261': trim('items/261'), **{f'i{i}': trim(f'items/{i}') for i in (262, 3000, 3002, 74003)}, **({f'i{i}': trim(f'items/{i}') for i in (1, 50, 57, 1500, 41300, 41400, 42000, 42001, 42200)} | {f'i{r}': trim(f'relics/{r}') for r, _ in p_house.REL.values()} if p_house.ON else {})})
    o.update({f'z{e}': trim(f'elements/{e}', 96) for e in ELEM})
    o.update({f'x{g}': trim(f'equipment/{g}') for g in {*GEARS['main'].values(), *GEARS['off'].values(), *GEARS['worn']}})
    o.update({f'k{P3.PETS[n]["id"]}': trim(f'items/{P3.PETS[n]["id"] - 1600 + 16000}') for n in OWN})
    o.update({f'qr{i}': url(f'q_ring{i}.webp') for i in range(6)}); o.update({'qry': url('q_rstar.webp'), 'qr6': url('q_rstar6.webp')}); o.update({f'qs{i}': url(f'q_star{i}.webp') for i in [*range(6), 'x']})
    o.update({f'{p}{i}{x}': url(f'{f}_{c}_{x}.webp') for i, c in enumerate(ORDER) for x in 'mf' for p, f in (('ro', 'role'), ('fa', 'face'))})
    em = f'.im.kem.kem{{background-image:url({url("class_emblems.webp")});background-size:400% 600%!important}}' + ''.join(f'.im.ke{r + 2}{c}{{background-position:{c / 3 * 100:.3f}% {r * 20}%!important}}' for r in range(6) for c in range(4))
    return em + kit.images() + skill_sheet() + ''.join(f'.{k}{{background-image:url({u})}}' for k, u in o.items()) + ''.join(f'.tn{i}{{--tn:{TINT[c]}}}' for i, c in enumerate(ORDER)) + ''.join(f'.bod .ro{i}{x}{{width:{w}px;height:{h}px;left:{a}px;top:{b}px}}' for i, c in enumerate(ORDER) for x in 'mf' for w, h, a, b in [POSE[f'{c}_{x}']]) + even(RELICS, 'relics', .87, 1.14) + even([P3.PETS[n]['id'] for n in OWN], 'companions_pets', .9, 1.1)


STYLE = """
.skl h3{display:flex;align-items:center;gap:6px}.skl .foe{display:flex;align-items:center;gap:5px;margin-left:auto;font:600 14px/20px F2;color:#d5d5cf}.skl .foe .im{width:22px;height:22px}.skl .foe .bim{width:30px;height:30px;margin:-5px 1px -5px 0}.skl .foe .ftx{font-style:normal;margin-left:3px}.fup{color:#e4e793;font:700 14px/20px F2;font-style:normal}.fdn{color:#ff9d8c;font:700 14px/20px F2;font-style:normal}
.skl .lvs{display:grid}.skl .lvs em{font:700 13px/16px F2}.skl .lvs .fno{display:none}.gk>small .up,.gk>small .dn{display:inline-flex;align-items:center;gap:1px;margin-left:5px;vertical-align:-3px}.gk>small .im{width:16px!important;height:16px!important}.gk>small .up:after,.gk>small .dn:after{content:'';border:4px solid transparent}.gk>small .up:after{border-top:0;border-bottom:6px solid #5f7a00}.gk>small .dn:after{border-bottom:0;border-top:6px solid #c0392b}.R.dk:not(:has(#nt:checked)) .gk>small .up:after,.R.lt:has(#nt:checked) .gk>small .up:after{border-bottom-color:#e4e793}.R.dk:not(:has(#nt:checked)) .gk>small .dn:after,.R.lt:has(#nt:checked) .gk>small .dn:after{border-top-color:#ff9d8c}
.nms .srv{display:flex;align-items:center;gap:5px;height:26px;margin:-3px auto -3px 10px;padding:0 9px;border-radius:8px;background:rgba(52,52,54,.94);color:#f3f3ea;font:700 14px/26px F2;text-shadow:none;transition:background-color .2s}.nms .srv:hover{background:#5c5c60}.nms .srv.op{background:#e4e793;color:#2a2a2a}.nms .srv:after{content:"";width:7px;height:7px;margin:-4px 1px 0 2px;border:solid currentColor;border-width:0 2px 2px 0;rotate:45deg}
.wl>.srp{position:absolute;z-index:8;left:20px;right:20px;top:84px;padding:14px 16px;border-radius:14px;background:#2f2f31;color:#f3f3ea;box-shadow:0 14px 36px rgba(10,12,20,.5);animation:up .18s both}.srp label{display:flex;align-items:center;justify-content:space-between;font:600 15px/36px F2}.srp input{height:36px;padding:0 10px;border:0;border-radius:9px;background:#48484b;color:#f3f3ea;font:700 15px/36px F2;color-scheme:dark}.srp h4{margin:12px 0 2px;font:800 15px/22px F1}.cru{display:flex;align-items:center;gap:10px;height:42px;border-top:1px solid #48484b;font:600 14.5px/20px F2}.cru .im{width:34px;height:34px}.cru b{font:700 15px/20px F2}.cru span{margin-left:auto;color:#c9c9c4}.srp p{margin:8px 0 0;font:500 14px/19px F2;color:#c9c9c4}
.pf2{width:596px;height:184px;display:grid;grid-template-columns:122px 1fr;overflow:visible}.pf2.tall{height:228px}.pf2 .pic{border-radius:14px 0 0 14px}.pf2 .pfr{overflow:visible}.pf2 .pfr>.bar2:first-child{border-radius:0 14px 0 0}
.under{align-items:flex-end}.path{width:694px}
.pf2 .bar2 .im{width:24px;height:24px}
.bar2 .yl{display:flex;gap:6px;margin-left:2px;cursor:default}.bar2 .yp{position:relative;display:flex;align-items:center;gap:5px;height:28px;padding:0 9px;border-radius:8px;background:#48484b;color:#d9d9d2;font:600 14px/28px F2;white-space:nowrap;cursor:pointer;transition:background-color .2s}.bar2 .yp:hover,.bar2 .yp:focus-within{background:#5c5c60}.pf2 .bar2 .yp b,.pf2 .bar2 .yp b span{margin:0;font:700 14.5px/28px F2!important;color:#fff!important}.yp .pen{flex:none;opacity:.7}.yp input[type=text]{width:26px;height:24px;padding:0;border:0;background:none;color:#fff;font:700 14.5px/24px F2;text-align:center;cursor:text}.yp input[type=text]:focus{outline:0;border-radius:5px;background:#2a2a2a}.yp input[type=date],.yb input[type=date]{position:absolute;inset:0;width:100%;height:100%;padding:0;border:0;opacity:0;cursor:pointer}.rowk{display:flex;flex-direction:column;justify-content:space-between;padding:9px 16px 11px;flex:1}.rowk>div{display:flex;justify-content:space-between}.pf2 .bar2 b span{font:inherit!important;color:inherit!important;flex:none}
.gk small{display:block;font:600 13px/15px F2;color:var(--muted);margin-bottom:2px}.gk div{display:flex;gap:9px}.gk a{width:38px;height:38px;display:flex;align-items:center;justify-content:center;border-radius:10px;transition:background-color .2s}.gk a:hover{background:var(--seg)}
.gk .im{width:37px;height:37px}.sma .gk div{gap:6px}.sma .gk a{width:30px;height:30px}.sma .gk .im{width:30px;height:30px}
.gk .na{animation:popa .45s both}.gk .nb{animation:popb .45s both}@keyframes popa{0%{scale:.6;opacity:0}60%{scale:1.12}100%{scale:1;opacity:1}}@keyframes popb{0%{scale:.6;opacity:0}60%{scale:1.12}100%{scale:1;opacity:1}}
/* the choices */
.pop{position:absolute;z-index:12;bottom:calc(100% + 10px);left:0;background:var(--panel);color:var(--ink);border-radius:14px;box-shadow:0 14px 40px rgba(10,14,26,.42);padding:10px;animation:up .18s both}@keyframes up{0%{opacity:0;translate:0 6px}}
.pop.big{padding:18px 20px 20px;width:560px}.pop h5{margin:0 0 8px;font:600 13.5px/18px F2;color:var(--muted)}.pop h5+*+h5,.pop .ti+h5,.pop .sw+h5{margin-top:16px}
.li{display:flex;flex-direction:column;gap:2px;min-width:190px}.li button{display:flex;align-items:center;gap:10px;height:42px;padding:0 16px 0 8px;border-radius:9px;font:600 15.5px/20px F2;color:var(--ink);white-space:nowrap;text-align:left;transition:background-color .2s}.li button:hover{background:var(--seg)}.li .im{width:30px;height:30px}.li .on,.li .on:hover{background:var(--sel2);color:var(--seli)}.li.p button{padding-left:14px}
.el{border-top:1px solid var(--line);margin-top:8px;padding-top:10px}.el>h5{padding-left:8px}
.li small{margin-left:auto;padding-left:22px;font:500 14px/20px F2;color:var(--muted)}.li .on small{color:var(--sels)}
.big .ti button{width:72px;height:74px}.big .ti button:not(.on),.big .sw button:not(.on){color:var(--ink)}.big .ti .im{width:36px;height:36px}.two{display:flex;gap:28px;margin-top:16px}.two .ti{margin:0;gap:2px;justify-content:flex-start}.two .ti button{width:60px;height:70px}
.R.lt:has(#nt:checked),.R.dk:not(:has(#nt:checked)){--seg:#303431}.R.lt:not(:has(#nt:checked)),.R.dk:has(#nt:checked){--seg:#e2e2df}.pfw{position:relative}.pf2 .bar2 .chb,.pf2 .bar2 .chb span{font:600 15px/34px 'Asap Condensed'!important;color:#f2f2ea!important;margin-top:0}.pf2 .bar2 .chb.op,.pf2 .bar2 .chb.op span,.chb.op span{color:#2a2a2a!important}.pf2 .bar2 .chb.wide{margin-left:auto}
/* C: one strip over both cards */
.und2{position:absolute;left:0;right:0;bottom:22px;display:flex;flex-direction:column;align-items:center;gap:12px}.und2 .under{position:static}
.stp2{position:relative;width:1306px;display:flex;align-items:center;justify-content:space-between;gap:2px;height:54px;padding:0 8px;border-radius:14px;background:#2a2a2a;color:#f2f2ea;box-shadow:0 8px 24px rgba(0,0,0,.3)}.R.dk:not(:has(#nt:checked)) .stp2,.R.lt:has(#nt:checked) .stp2{background:#2c312d}
.stp2>div{display:flex;gap:2px}.stp2>div+div{border-left:1px solid #4a4a48;padding-left:9px}.stp2 button{display:flex;align-items:center;gap:5px;height:38px;padding:0 6px 0 4px;border-radius:9px;font:600 13.5px/38px F2;color:#cfcfca;white-space:nowrap;transition:background-color .2s}.stp2 button:hover{background:#3d3d3b}.stp2 .im{width:23px;height:23px}.stp2 .on,.stp2 .on:hover{background:#e4e793;color:#2a2a2a}.stp2 .fts button{padding:0 8px}.stp2 .shut,.stp2 .shut:hover{opacity:.42;background:none;cursor:default}
.stp2 .pop{display:block;left:auto;right:0;border:0;padding:12px 10px 10px}.stp2 .pop h5{padding-left:8px}.stp2 .pop .li{display:flex;gap:2px}.stp2 .pop .li button{height:42px;padding:0 16px 0 8px;gap:10px;font-size:15.5px;color:var(--ink)}.stp2 .pop .li button:hover{background:var(--seg)}.stp2 .pop .li .im{width:30px;height:30px}.stp2 .pop .li .on,.stp2 .pop .li .on:hover{background:var(--sel2);color:var(--seli)}.li .on small,.li .on span{color:inherit!important}
/* what is running: a button with a picture per event, and its panel */
.evw{position:absolute;right:78px;top:20px;z-index:7;display:flex;gap:10px}.cal1{flex:none;display:flex;align-items:center;gap:8px;height:44px;padding:0 16px 0 8px;border-radius:22px;background:var(--card);color:var(--ink);box-shadow:0 2px 0 var(--lip),0 6px 16px rgba(0,0,0,.22);font:800 14.5px/18px 'M PLUS Rounded 1c';white-space:nowrap;cursor:pointer;transition:filter .2s}.cal1:hover{filter:brightness(1.07)}.cal1 i{width:32px;height:34px;background:50%/contain no-repeat}.cal1 em,.cal1 em span{font:600 14px/18px 'Asap Condensed';color:var(--muted)}.evb{display:flex;align-items:center;gap:10px;height:44px;padding:0 16px 0 7px;border-radius:22px;background:var(--card);color:var(--ink);box-shadow:0 2px 0 var(--lip),0 6px 16px rgba(0,0,0,.22);font:800 14.5px/44px F1;transition:filter .2s}.evb:hover{filter:brightness(1.08)}.evb u{display:flex;gap:4px;text-decoration:none}.evb .im{width:31px;height:31px}.evb span{font:600 14px/44px F2;color:var(--muted)}
.evp{position:absolute;right:20px;top:76px;z-index:14;width:460px;background:var(--panel);color:var(--ink);border-radius:16px;overflow:hidden;box-shadow:0 18px 50px rgba(10,14,26,.45);animation:up .18s both}
.evt{display:flex;align-items:baseline;gap:10px;padding:14px 20px 10px}.evt h2{margin:0;font:900 20px/26px F1}.evt p{margin:0 0 0 auto;font:600 14px/20px F2;color:var(--muted)}
.evs3{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:8px;padding:0 14px 12px}.ec{display:grid;grid-template:34px 20px 18px/36px 1fr;column-gap:8px;align-items:center;padding:9px 10px 8px;border-radius:12px;background:var(--seg);text-align:left;color:var(--ink);transition:background-color .2s}.ec:hover{background:var(--line)}.ec .im{width:36px;height:36px}.ec em{font:800 15px/20px F1;font-style:normal}.ec b{grid-column:1/-1;font:700 14.5px/20px F2;white-space:nowrap}.ec small{grid-column:1/-1;font:600 13px/18px F2;color:var(--muted);white-space:nowrap}.ec.on,.ec.on:hover{background:var(--sel2);color:var(--seli)}.ec.on small{color:inherit;opacity:.8}
.evw{display:flex;align-items:center;gap:10px;margin:8px 20px 0;height:32px;font:600 14px/20px F2;color:var(--muted)}.evw a{margin-left:auto;padding:0 12px;border-radius:8px;background:var(--seg);color:var(--ink);font:700 14px/32px F2;text-decoration:none;transition:background-color .2s}.evw a:hover{background:var(--line)}
.bos{border-top:1px solid var(--line);padding:12px 14px 14px}.bos h5{margin:0 6px 8px;font:800 15px/20px F1}.bos>div{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.bc{display:grid;grid-template:20px 18px/36px 1fr;column-gap:8px;align-items:center;padding:7px 8px;border-radius:12px;background:var(--seg);color:var(--ink);text-align:left;transition:background-color .2s}.bc:hover{background:var(--line)}.bc .im{grid-row:1/3;width:36px;height:36px}.bc b{font:700 13.5px/20px F2;white-space:nowrap}.bc small{font:600 13px/18px F2;color:var(--muted);white-space:nowrap}.bc.wt .im{opacity:.55}.bc.wt b{color:var(--muted)}
.evc{padding:16px 20px 20px}.evc h3{margin:0 0 3px;font:800 16px/22px F1}.evc p{margin:0;font:500 14.5px/20px F2;color:var(--muted)}.evc .rw3{display:flex;gap:18px;margin:10px 0 16px;font:600 14.5px/28px F2}.evc .rw3 span{display:flex;align-items:center;gap:6px}.evc .rw3 .im{width:28px;height:28px}
.evc{padding-top:6px}.evc .ln{display:flex;align-items:center;gap:11px;border-top:1px solid var(--line);padding:9px 0;font:600 15px/20px F2}.evc .ln:first-child{border:0}.evc .ln .im{width:34px;height:34px}.evc .ln b{font:700 15.5px/20px F2}.evc .ln span{margin-left:auto;color:var(--muted);font-weight:500}
.evc .bs{display:flex;gap:10px;margin-top:8px}.evc .bs button{flex:1;height:40px;border-radius:10px;background:#2a2a2a;color:#e4e793;font:800 14.5px/40px F1;transition:background-color .2s}.evc .bs button:hover{background:#434343}.evc .bs .q{background:var(--seg);color:var(--ink)}.evc .bs .q:hover{background:var(--line)}.dk .evc .bs button:not(.q){background:#3b423c}
.gk>div{display:flex}.gk .im{display:block;flex:none}.pf2{text-align:left;cursor:pointer;transition:filter .2s;padding:0}.pf2:hover{filter:brightness(1.07)}.pf2 .pfr,.pf2 .bar2{display:flex}.gk>small{white-space:nowrap}
.rowk>div:first-child .gk:first-child>div{gap:5px}.rowk>div:first-child .gk:first-child .im{width:30px;height:30px}
.tdt{display:flex;gap:4px;padding:10px 12px 0}.tdt button{flex:1;height:36px;border-radius:9px;font:700 14.5px/36px F2;color:var(--muted);transition:background-color .2s}.tdt button:hover{background:var(--seg)}.tdt .on,.tdt .on:hover{background:var(--sel2);color:var(--seli)}.tdt em{font:800 13px/36px F1;font-style:normal;margin-left:7px;opacity:.75}
.tdl{height:296px;overflow-y:auto;padding:6px 12px 8px;scrollbar-width:thin;scrollbar-color:var(--line) transparent}.tdl h5{display:flex;justify-content:space-between;margin:12px 8px 4px;font:600 14px/20px F2;color:var(--muted)}.tdl h5 b{font:800 15px/20px F1;color:var(--ink)}
.td{display:flex;align-items:center;gap:7px;width:100%;height:37px;padding:0 8px;border-radius:9px;text-align:left;color:var(--ink);transition:background-color .2s}.td:hover{background:var(--seg)}.td b{font:600 15px/20px F2;white-space:nowrap}.td small{margin-left:auto;font:600 13px/18px F2;color:var(--muted);white-space:nowrap}.td .im{width:22px;height:22px;flex:none}.td .bx{width:20px;height:20px;border-radius:6px;box-shadow:inset 0 0 0 2px var(--nob);flex:none;margin-right:4px}.td.yes b{color:var(--muted);text-decoration:line-through;text-decoration-thickness:1px}.td.yes .im{opacity:.4}.td.yes .bx{background:#2a2a2a url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23e4e793' stroke-width='3.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5.5 12.5l4.5 4.5 9-10'/%3E%3C/svg%3E") 50% 50%/16px no-repeat;box-shadow:none}.R.dk:not(:has(#nt:checked)) .td.yes .bx,.R.lt:has(#nt:checked) .td.yes .bx{background-color:#46504a}.td.wt,.td.wt:hover{background:none;cursor:default;color:var(--muted)}.td.wt .bx{box-shadow:none;background:var(--muted);-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M7.5 11V8a4.5 4.5 0 0 1 9 0v3' fill='none' stroke='%23000' stroke-width='2.6'/%3E%3Crect x='4.5' y='10.500' width='15' height='11' rx='2.500'/%3E%3C/svg%3E") 50% 50%/17px no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M7.5 11V8a4.5 4.5 0 0 1 9 0v3' fill='none' stroke='%23000' stroke-width='2.6'/%3E%3Crect x='4.5' y='10.500' width='15' height='11' rx='2.500'/%3E%3C/svg%3E") 50% 50%/17px no-repeat}.td.wt .im{opacity:.5}
.evp .bs{display:flex;gap:10px;padding:12px 20px 18px;border-top:1px solid var(--line)}.evp .bs button,.evp .bs .q{flex:1;text-align:center;height:40px;border-radius:10px;background:#2a2a2a;color:#e4e793;font:800 14.5px/40px F1;transition:background-color .2s}.evp .bs button:hover{background:#434343}.evp .bs a.q{background:var(--seg);color:var(--ink)}.evp .bs a.q:hover{background:var(--line)}.R.dk:not(:has(#nt:checked)) .evp .bs button:not(.q),.R.lt:has(#nt:checked) .evp .bs button:not(.q){background:#3b423c}
/*CAL*/
/* the full setup */
.whl{position:relative;width:1400px;height:772px;margin-bottom:9px;display:grid;grid-template:58px 714px/540px 1fr 424px;background:var(--mid);color:var(--ink);border-radius:16px;box-shadow:0 14px 44px rgba(10,14,26,.45);animation:up .22s both}.whl b span,.whl h2 span,.whl h3 span,.whl em span{font:inherit!important;color:inherit!important}.whl h2,.whl h3{margin:0}.whl h3{font:800 16px/22px F1}
.R{--mid:#e6e6e2;--sid:#d8d8d3}.R.lt:has(#nt:checked),.R.dk:not(:has(#nt:checked)){--mid:#1d211e;--sid:#151816}
.whl header{grid-column:1/4;position:relative;z-index:3;display:flex;align-items:center;gap:7px;padding:0 14px;background:#2a2a2a;border-radius:16px 16px 0 0}.whl header>div:not(.pop){display:flex;gap:3px}.whl header>div+div:not(.pop){border-left:1px solid #4a4a48;padding-left:10px;margin-left:3px}.whl header>div:not(.pop) button{display:flex;align-items:center;gap:7px;height:42px;padding:0 7px;border-radius:10px;font:700 15px/42px F2;color:#cfcfca;white-space:nowrap;transition:background-color .2s}.whl header>div:not(.pop) button:hover{background:#3d3d3b}.whl header>div .im{width:29px;height:29px}.icb button span{display:none}.whl header>.icb{align-items:center}.icb .icn{width:92px;margin-left:7px;font:700 15px/42px F2;color:#e4e793;white-space:nowrap}.icb.icc{width:283px}.icb.icc .icn{margin-right:auto}.whl header>div:not(.pop):not(.icb) button{padding:0 13px}.whl header>div:not(.pop) .on,.whl header>div:not(.pop) .on:hover{background:#e4e793;color:#2a2a2a}.whl header .shut,.whl header .shut:hover{opacity:.42;background:none!important;cursor:default}
.wx{display:flex;align-items:center;gap:8px;height:42px;padding:0 17px;border-radius:10px;background:#3d3d3b;color:#f2f2ea;font:700 15px/42px F2;transition:background-color .2s}.wx:hover{background:#50504d}.sh1{margin-left:auto}.evq.pop{bottom:auto;top:calc(100% + 8px);left:640px;right:auto}
.wl{position:relative;display:flex;flex-direction:column;padding:18px 22px 20px;border-radius:0 0 0 16px;color:#f2f2ea;background:radial-gradient(ellipse 300px 310px at 50% 45%,color-mix(in srgb,var(--tn) 78%,#2a2a2a),transparent),#2a2a2a}.nme{display:flex;align-items:center;gap:8px}.nme h2{font:900 26px/34px F1}.nme button{display:flex;align-items:center;justify-content:center;width:34px;height:34px;border-radius:9px;color:#c3cde0;transition:background-color .2s}.nme button:hover{background:rgba(255,255,255,.14)}.nme em{margin-left:auto;font:900 26px/34px F1;font-style:normal;color:#e4e793}.nms{display:flex;justify-content:space-between;font:600 15px/20px F2;color:#bdbdb8}
.youb{position:relative;flex:1;min-height:0;display:grid;grid-template-columns:84px 1fr 84px;margin:0 -8px}.gsl{position:relative;z-index:1;display:flex;flex-direction:column;justify-content:flex-end;gap:12px;padding-bottom:17px}.gsl button{display:flex;flex-direction:column;align-items:center;padding:7px 0 6px;border-radius:12px;color:#f2f2ea;transition:background-color .2s}.gsl button:hover{background:rgba(255,255,255,.1)}.gsl .im{width:66px;height:66px;filter:drop-shadow(0 3px 5px rgba(0,0,0,.4))}.gsl b{margin-top:4px;font:700 14.5px/18px F2}.gsl em{font:800 14px/18px F1;font-style:normal;color:#e4e793}.gsl .no,.gsl .no:hover{background:none;cursor:default;color:#a9a9a4}.gsl .no .im{background:#a9a9a4;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M7.5 11V8a4.5 4.5 0 0 1 9 0v3' fill='none' stroke='%23000' stroke-width='2.6'/%3E%3Crect x='4.5' y='10.500' width='15' height='11' rx='2.500'/%3E%3C/svg%3E") 50% 50%/34px no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M7.5 11V8a4.5 4.5 0 0 1 9 0v3' fill='none' stroke='%23000' stroke-width='2.6'/%3E%3Crect x='4.5' y='10.500' width='15' height='11' rx='2.500'/%3E%3C/svg%3E") 50% 50%/34px no-repeat;filter:none}.gsl .no em{font:600 13px/18px F2;color:#a9a9a4}
.bod .im{position:absolute;background-size:contain;filter:drop-shadow(0 8px 12px rgba(0,0,0,.35))}.bod .ria{animation:ina .32s both}.bod .rib{animation:inb .32s both}@keyframes ina{0%{opacity:0;translate:0 10px}}@keyframes inb{0%{opacity:0;translate:0 10px}}
.skls{display:grid;gap:10px}.skl>div{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;margin:4px -8px 0}.skl button{display:flex;align-items:center;gap:8px;padding:6px 0 6px 11px;border-radius:12px;color:#f2f2ea;transition:background-color .2s}.skl button:hover{background:rgba(255,255,255,.1)}.skl b{font:700 14.5px/18px F2;white-space:nowrap}.skl .rgi{width:60px;height:60px}
/* a ring in the rarity's colour with the stars on its left edge */
.rgi{position:relative;display:block;width:52px;height:52px;flex:none;background-size:contain;background-position:50% 50%;background-repeat:no-repeat}.rgi>.ico{position:absolute;inset:8.5%;border-radius:50%;background-size:cover;background-position:50% 50%}.rgi>.sta{position:absolute;width:26%;height:26%;translate:-50% -50%;background-size:contain;background-position:50% 50%;background-repeat:no-repeat}

.a1_0{left:3.0%;top:50.0%}.a2_0{left:4.1%;top:60.2%}.a2_1{left:4.1%;top:39.8%}.a3_0{left:7.4%;top:69.9%}.a3_1{left:3.0%;top:50.0%}.a3_2{left:7.4%;top:30.1%}.a4_0{left:12.7%;top:78.6%}.a4_1{left:4.1%;top:60.2%}.a4_2{left:4.1%;top:39.8%}.a4_3{left:12.7%;top:21.4%}.a5_0{left:19.8%;top:86.0%}.a5_1{left:7.4%;top:69.9%}.a5_2{left:3.0%;top:50.0%}.a5_3{left:7.4%;top:30.1%}.a5_4{left:19.8%;top:14.0%}.a6_0{left:28.3%;top:91.7%}.a6_1{left:12.7%;top:78.6%}.a6_2{left:4.1%;top:60.2%}.a6_3{left:4.1%;top:39.8%}.a6_4{left:12.7%;top:21.4%}.a6_5{left:28.3%;top:8.3%}.a7_0{left:37.8%;top:95.4%}.a7_1{left:19.8%;top:86.0%}.a7_2{left:7.4%;top:69.9%}.a7_3{left:3.0%;top:50.0%}.a7_4{left:7.4%;top:30.1%}.a7_5{left:19.8%;top:14.0%}.a7_6{left:37.8%;top:4.6%}.a8_0{left:37.8%;top:95.4%}.a8_1{left:22.1%;top:87.8%}.a8_2{left:10.2%;top:75.0%}.a8_3{left:3.8%;top:58.7%}.a8_4{left:3.8%;top:41.3%}.a8_5{left:10.2%;top:25.0%}.a8_6{left:22.1%;top:12.2%}.a8_7{left:37.8%;top:4.6%}.a9_0{left:37.8%;top:95.4%}.a9_1{left:23.9%;top:89.1%}.a9_2{left:12.7%;top:78.6%}.a9_3{left:5.5%;top:65.1%}.a9_4{left:3.0%;top:50.0%}.a9_5{left:5.5%;top:34.9%}.a9_6{left:12.7%;top:21.4%}.a9_7{left:23.9%;top:10.9%}.a9_8{left:37.8%;top:4.6%}.a10_0{left:37.8%;top:95.4%}.a10_1{left:25.3%;top:90.0%}.a10_2{left:14.9%;top:81.2%}.a10_3{left:7.4%;top:69.9%}.a10_4{left:3.5%;top:56.8%}.a10_5{left:3.5%;top:43.2%}.a10_6{left:7.4%;top:30.1%}.a10_7{left:14.9%;top:18.8%}.a10_8{left:25.3%;top:10.0%}.a10_9{left:37.8%;top:4.6%}
.mid{padding:16px 20px 14px 24px;min-width:0;display:flex;flex-direction:column}.whl .wsel,.whl .wsel:hover{background:#2a2a2a!important;color:#e4e793!important}.R.dk:not(:has(#nt:checked)) .mid .wsel,.R.lt:has(#nt:checked) .mid .wsel{background:#3b423c!important}.wl .wsel,.wl .wsel:hover{background:rgba(255,255,255,.2)!important}
.pt4{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:4px -8px 28px}.pt4 button{display:flex;flex-direction:column;align-items:center;justify-content:flex-end;padding:8px 0 7px;border-radius:12px;color:var(--ink);transition:background-color .2s}.pt4 button:hover,.rcol button:hover{background:var(--sid)}.pt4 button>.im{width:86px;height:86px;background-position:50% 100%;transform-origin:50% 100%}.psk{display:flex;align-items:center;gap:8px;margin-top:9px}.psk .rgi{width:42px;height:42px}.psk b{font:700 14.5px/18px F2}
.rg5{flex:1;display:grid;grid-template-columns:repeat(5,1fr);gap:4px;margin:4px -8px 0}.rcol{display:flex;flex-direction:column;justify-content:space-between}.rhd{display:flex;align-items:center;justify-content:center;gap:6px;height:30px;font:700 14.5px/20px F2;color:var(--muted)}.rhd .im{width:23px;height:23px}.rcol button{display:flex;flex-direction:column;align-items:center;padding:7px 0 6px;border-radius:12px;color:var(--ink);transition:background-color .2s}.rpi{position:relative;display:block}.rpi .im{display:block;width:57px;height:57px}.rlv{display:flex;align-items:center;gap:4px;margin-top:4px}.rlv i{width:17px;height:17px;margin:0 -1px 0 4px;background-size:contain;background-position:50% 50%;background-repeat:no-repeat}.rlv i:not([class]),.rlv .nil{display:none}.rlv b{font:800 14px/18px F1}.rst{display:flex;height:16px}.rst i{width:16px;height:16px;background-size:contain;background-position:50% 50%;background-repeat:no-repeat}
.R.lt:not(:has(#nt:checked)) .rhd .im,.R.dk:has(#nt:checked) .rhd .im,.R.lt:not(:has(#nt:checked)) .els .im,.R.dk:has(#nt:checked) .els .im,.R.lt:not(:has(#nt:checked)) .nmh .im,.R.dk:has(#nt:checked) .nmh .im{filter:brightness(.8) saturate(1.35)}
.sid{padding:16px 22px 14px;background:var(--sid);border-radius:0 0 16px 0;min-width:0}.mns{display:grid;grid-template-columns:1fr 1fr;gap:4px 20px;margin:6px 0 10px;font:900 23px/29px F1}.mns small,.ots small{display:block;font:600 14px/18px F2;color:var(--muted)}.lns{display:flex;align-items:center;justify-content:space-between;height:25px;border-top:1px solid var(--lin2);font:600 14.5px/18px F2}.lns b{font:800 14.5px/18px F1}.lns .rst{margin:0}.R{--lin2:#c5c5bf}.R.lt:has(#nt:checked),.R.dk:not(:has(#nt:checked)){--lin2:#343a35}
.els{display:grid;grid-template-columns:76px 44px 76px;justify-content:center;justify-items:center;align-items:center;height:24px;font:800 14.5px/20px F1}.els .im{width:21px;height:21px}.els.hdr{height:22px;margin-top:18px;font:600 14px/18px F2;color:var(--muted)}
.bck{display:flex;align-items:center;gap:5px;height:34px;margin:-6px 0 0 -10px;padding:0 13px 0 8px;border-radius:9px;color:var(--ink);font:800 15.5px/34px F1;transition:background-color .2s}.bck:hover{background:var(--mid)}.dpc{display:flex;justify-content:center;margin:16px 0 12px}.dpc .im{width:132px;height:132px}.dpc .rgi{width:124px;height:124px}.sid h2{text-align:center;font:900 21px/27px F1}.sid p{margin:16px 0 0;font:500 15px/21px F2}.sid .dsu{margin:2px 0 18px;text-align:center;font:600 15px/20px F2;color:var(--muted)}.sid .dpc~.lns{height:36px;font-size:15px}.dsk{display:flex;align-items:center;gap:13px;border-top:1px solid var(--lin2);padding:14px 0 0}.dsk .rgi{width:58px;height:58px}.dsk b{display:block;font:800 15.5px/20px F1}.dsk small{font:600 14px/19px F2;color:var(--muted)}
.rst .qno{filter:grayscale(1) brightness(1.25);opacity:.34}.R.lt:has(#nt:checked) .rst .qsx,.R.dk:not(:has(#nt:checked)) .rst .qsx{filter:brightness(2.6)}
.sid{overflow-y:auto;scrollbar-width:none}.dgr{margin:14px 0 4px;font:800 15px/20px F1}.lns.big3{height:32px!important;font-size:15px}.lns.big3 b{font:900 18px/24px F1}.lns.sbh{border-top:0;height:28px!important;margin-top:8px;color:var(--muted)}.sid .dpc{margin:4px 0 8px!important}.sid .dpc .im{width:76px;height:76px}.sid .dpc .rgi{width:96px;height:96px}.sid .dsk{padding:9px 0 0}.sid .dpc~.lns{height:29px;font-size:14.5px}.sid p{margin-top:10px}.sid .dsu{margin:0 0 10px}
.evx{width:112px;padding:0 6px!important;display:inline-flex!important;align-items:center;justify-content:center;gap:5px;flex:none}.evx:after{content:'';width:11px;height:11px;flex:none;background:currentColor;-webkit-mask:CHV 50% 50%/contain no-repeat;mask:CHV 50% 50%/contain no-repeat}.stp2 .fts .evx{width:100px;padding:0 4px!important;gap:4px}.stp2 .fts .evx:after{width:9px;height:9px}.stp2>div:not(.fts):not(.pop) button{padding:0 5px 0 3px;gap:4px}.stp2>div:not(.fts):not(.pop) .im{width:22px;height:22px}.stp2>div:not(.pop){gap:1px}
/* everything on one picture, to share */
.shw{grid-column:2/4;padding:14px 26px 10px;display:flex;flex-direction:column}.shw .mns{grid-template-columns:repeat(4,1fr);margin:0 0 8px}.ots{display:grid;grid-template-columns:repeat(5,1fr);gap:4px 14px;padding:9px 0 10px;border-top:1px solid var(--lin2);font:800 14.5px/18px F1}.ots small{font-size:13.5px;line-height:17px}.rwq{flex:1;display:grid;grid-template-columns:112px repeat(4,1fr);gap:0 8px;align-items:center;border-top:1px solid var(--lin2)}.nmr{display:grid;grid-template-columns:54px 1fr;gap:9px;align-items:center;min-width:0}.nmr>.im{width:54px;height:54px}.nmr b{display:block;font:700 14px/16px F2}.nmr small{display:block;font:600 13.5px/17px F2;color:var(--muted)}.nmr .rst{margin-top:1px}.nmr .rst i{width:14px;height:14px}.nmh{display:flex;align-items:center;gap:9px}.nmh .im{width:28px;height:28px}.nmh small{display:block;font:600 13.5px/18px F2;color:var(--muted);white-space:nowrap}
.pf2 .fpc{display:block;width:122px;height:184px;border-radius:14px 0 0 14px;background-size:cover;background-color:var(--tn);background-blend-mode:normal}
.und2{z-index:6}.R:has(.whl) .sw1{opacity:0;pointer-events:none}.sma .gk>div{gap:4px}.sma .gk .im{width:28px;height:28px}.pf2{width:626px;height:206px;grid-template-columns:104px 1fr}.pf2 .fpc{width:104px;height:206px;background-position:50% 0}.under .path{width:664px;height:206px}.sma .gk>div{gap:3px}.sma .gk .im{width:34px;height:34px}.rowk{padding:8px 16px 8px}.hc{position:relative;display:grid;justify-items:center;gap:1px}.hc>b{font:700 13px/15px F2;color:var(--ink);white-space:nowrap}.hc .rgi{width:34px;height:34px}.hc>u{position:absolute;left:-5px;top:-3px;width:19px;height:19px;background-size:contain;background-position:50% 50%;background-repeat:no-repeat;filter:drop-shadow(0 1px 1px rgba(0,0,0,.45))}.hc>.nil,.gsl .nil,.hrs .nil{display:none}.gk.gr5>div{gap:9px}.gr5>div>span{display:grid;grid-template-columns:26px 26px;gap:2px}.gr5 .hc,.gr5 .hc>.im{width:26px;height:26px}.hrs{display:flex;align-items:center;gap:1px}.hrs b{font:700 13px/15px F2;color:var(--ink)}.hrs i{width:11px;height:11px;background-size:contain;background-position:50% 50%;background-repeat:no-repeat}
.whl .gsl u.gmp{position:absolute;left:-5px;top:-4px;width:32px;height:32px;background-size:contain;background-position:50% 50%;background-repeat:no-repeat;filter:drop-shadow(0 2px 2px rgba(0,0,0,.5))}.path .pic4{display:block;flex:0 0 auto;background-size:contain;background-position:50%;background-repeat:no-repeat}
.whl .na{animation:popa .45s both}.whl .nb{animation:popb .45s both}.stp2.low .pop{bottom:auto;top:calc(100% + 10px)}
.veil{position:absolute;inset:0;z-index:4}
/* what the last change did to your stats */
.dup,.ddn,.dno{font-style:normal}i.dup,i.ddn{margin-left:4px;font:800 13px/18px F1}.dup{color:#55690a}.ddn{color:#b0402c}.R.lt:has(#nt:checked) :is(.sid,.shw) .dup,.R.dk:not(:has(#nt:checked)) :is(.sid,.shw) .dup,.wl .dup{color:#dfe55a}.R.lt:has(#nt:checked) :is(.sid,.shw) .ddn,.R.dk:not(:has(#nt:checked)) :is(.sid,.shw) .ddn,.wl .ddn{color:#ff9a84}
.lead{display:block;height:38px;margin:0;padding:0 16px;border-radius:10px;background:#2a2a2a;color:#e4e793;font:800 14.5px/38px F1;transition:background-color .2s}.lead:hover{background:#434343}
.sid:has(.lc){padding:0;overflow:hidden}.sid .lc{display:flex;flex-direction:column;width:100%;height:100%;padding:14px 22px 14px;border-radius:0 0 16px 0;box-shadow:none;background:none;--gc:var(--sid);--g2:#c9c9c3;--gl:#bdbdb7}.R.lt:has(#nt:checked) .sid .lc,.R.dk:not(:has(#nt:checked)) .sid .lc{--g2:#262b27;--gl:#363c37}
.sid .gh>.im{width:62px;height:62px;filter:none}.sid .gh>.rgi{width:64px;height:64px}.sid .gh>div{flex:1;min-width:0}.sid .gh b{font:800 18px/23px F1}.sid .gh small{display:block;color:var(--mut);font:600 14.5px/18px F2}.sid .gh .bck{align-self:flex-start;margin:0 -8px 0 0;flex:none}.sid .lc .bck{display:flex;padding:0 13px 0 8px;font:800 15px/34px F1}.sid .lc .bck:hover{background:var(--g2)}
.sid .lc .ow{margin-top:10px}.sid .lc .tb{display:flex;flex-direction:column;flex:0 1 auto;min-height:0;margin-top:6px}.sid .lc .ls{flex:0 1 auto;min-height:0;max-height:none}.sid .lc .tr{flex:none}
.ptb{display:flex;gap:4px;margin:8px 0 -2px}.sid .lc .ptb button{height:32px;padding:0 14px;border-radius:9px;font:700 15px/32px F2;color:var(--mut)}.sid .lc .ptb button:hover{background:var(--g2)}.sid .lc .ptb .on,.sid .lc .ptb .on:hover{background:var(--rb);color:var(--ri)}
.rlt{display:inline-block;margin-left:8px;padding:0 8px;border-radius:8px;background:var(--g2);color:var(--mut);font:800 12.5px/20px F1;vertical-align:1px}.rlt.mn{background:var(--met);color:var(--gc)}.sid .lc .ptb .mkm{margin-left:auto;height:28px;margin-top:2px;padding:0 11px;background:var(--g2);color:var(--ink);font:700 13.5px/28px F2}.sid .lc .ptb .mkm:hover{background:var(--gl)}.xtr{flex:none;margin-top:10px;padding-top:9px;border-top:1px solid var(--gl)}.sid .xtr p{margin:0;font:500 14.5px/19px F2}.xt2{display:grid;grid-template-columns:1fr 1fr;gap:0 24px;font:600 14.5px/23px F2}.xt2 div{display:flex;justify-content:space-between}.xt2 b{font:800 14.5px/23px F1}.sid .lc .lead{padding:0 16px;background:var(--rb);color:var(--ri);font:800 14.5px/38px F1}.sid .lc .lead:hover{filter:brightness(1.5)}.xt2+p,p+.lead{margin-top:8px!important}
.sid .mns{grid-template-columns:repeat(4,1fr);gap:0 8px;margin:6px 0 4px;font:900 22px/28px F1}.sid .mns small{white-space:nowrap}.sid h4{margin:12px 0 3px;font:700 14.5px/20px F2;color:var(--muted)}.sid .lns{height:26px;font-size:15px}
.el5{display:grid;grid-template-columns:76px repeat(5,1fr);align-items:center;justify-items:end;margin-top:14px;font:800 14.5px/25px F1}.el5>span{justify-self:start;font:600 15px/25px F2}.el5 .im{width:22px;height:22px;margin-right:6px}
.R.lt:not(:has(#nt:checked)) .el5 .im,.R.dk:has(#nt:checked) .el5 .im{filter:brightness(.8) saturate(1.35)}
.vt{position:absolute;left:20px;top:78px;color:#fff;font:800 15px/20px F1;text-shadow:0 1px 4px rgba(20,26,34,.8)}
""".replace('CHV', '''url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 8l8 8 8-8'/%3E%3C/svg%3E")''').replace('F1', "'M PLUS Rounded 1c'").replace('F2', "'Asap Condensed'")

CH = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"><path d="M5 9l7 7 7-7"/></svg>'
loop = lambda lst, inner: f'<sc-for list="{{{{{lst}}}}}" as="q"><button class="{{{{q.cls}}}}" onClick="{{{{q.go}}}}" title="{{{{q.t}}}}">{inner}</button></sc-for>'
IM, NAME, SUB = '<i class="im {{q.im}}"></i>', '{{q.n}}', '<small>{{q.s}}</small>'
EVLIST = f'<div class="li">{loop("events", IM + NAME + SUB)}</div>'


PEN = '<svg class="pen" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20l1-5L16.500 3.500l4 4L9 19z"/></svg>'      # you can change this
DAYIN = '<input type="date" aria-label="The day your server opened" title="The day your server opened" value="{{srvV}}" max="{{srvT}}" ref="{{srvIn}}">'      # the same day as on the profile


def card():
    """The character card: what to run for the chosen fight. A click anywhere opens everything."""
    group = lambda t, lst, pic, side='': f'<div class="gk"><small>{t}{side}</small><div><sc-for list="{{{{{lst}}}}}" as="q"><span class="hc" title="{{{{q.n}}}}">{pic}</span></sc-for></div></div>'
    im, lv = '<i class="im {{q.cls}}"></i>', '<b>{{q.lv}}</b>'; r = ring() + lv
    body = ('<div class="rowk"><div>' + group('Gear', 'worn', im + '<u class="{{q.gmc}}" style="{{q.gm}}"></u>' + lv) + '<div class="gk gr5"><small>Relics</small><div><sc-for list="{{relics}}" as="e"><span title="{{e.n}}"><sc-for list="{{e.list}}" as="q"><span class="hc" title="{{q.n}} {{q.lv}}">' + im + '</span></sc-for></span></sc-for></div></div>' + '</div><div class="sma">' + group('Techniques', 'techs2', r, '<sc-for list="{{tiny}}" as="e"><span class="{{e.c}}" title="{{e.t}}"><i class="{{e.im}}"></i></span></sc-for>')
            + group('Charms', 'charms2', r) + group('Pets', 'pets2', im + lv) + '</div></div>')
    return (f'<div class="bk pf2" role="button" tabindex="0" onClick="{{{{openMe}}}}" onKeyDown="{{{{openKey}}}}" aria-label="Open your full setup"><span class="{{{{facec}}}}"></span>'
            f'<span class="pfr"><span class="bar2"><i class="im {{{{clsIm}}}}"></i><b>{{{{clsN}}}}</b><span class="yl" onClick="{{{{stp}}}}"><label class="yp">Level <b>70</b>{PEN}</label><label class="yp">Server day <b>{{{{srvD}}}}</b>{PEN}{DAYIN}</label></span><sc-if value="{{{{foO}}}}"><span class="ffo"><i class="{{{{foI}}}}"></i>{{{{foN}}}}</span></sc-if><em>{{{{power}}}}</em></span>{body}</span></div>')


SHARE = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 15V3M7.5 7L12 2.8 16.5 7M5 12v8h14v-8"/></svg>'
SEX = ['<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="10" cy="14" r="6"/><path d="M14.5 9.5l6-6M15 3.5h5.5V9"/></svg>',
       '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="8.5" r="6"/><path d="M12 14.5v7.5M8.500 18.500h7"/></svg>']


def ring(v='q'):
    """A Technique, Charm or pet skill the way the game draws it: ring in the rarity's colour, stars on its left edge."""
    return f'<span class="{{{{{v}.ring}}}}"><i class="{{{{{v}.pic}}}}"></i><sc-for list="{{{{{v}.stars}}}}" as="w"><i class="{{{{w}}}}"></i></sc-for></span>'


def whole():
    """Everything to run. One bar for the choices; you with gear, Techniques and Charms; pets and relics; the stats, which make room for whatever you click."""
    import p_growth as PG      # that file reads this one too
    each = lambda lst, inner: f'<sc-for list="{{{{{lst}}}}}" as="q">{inner}</sc-for>'
    btn = lambda inner: f'<button class="{{{{q.box}}}}" onClick="{{{{q.go}}}}" title="{{{{q.n}}}}">{inner}</button>'
    gear = lambda lst: f'<div class="gsl">{each(lst, btn(IM.replace("q.im", "q.cls") + '<b>{{q.slot}}</b><em>{{q.lv}}</em><u class="{{q.gmc}}" style="{{q.gm}}" title="{{q.gmn}}"></u>'))}</div>'
    four = lambda t, lst, side='', more='': f'<div class="skl"><h3>{t}{side}</h3><div>{each(lst, btn(ring() + "<span class=\"lvs\"><b>{{q.lv}}</b>" + more + "</span>"))}</div></div>'
    foe = '<sc-if value="{{foeOn}}"><span class="foe"><sc-for list="{{foes}}" as="e"><i class="{{e.c}}" title="{{e.t}}">{{e.x}}</i></sc-for></span></sc-if>'
    rstars = lambda v: f'<span class="rst"><sc-for list="{{{{{v}}}}}" as="w"><i class="{{{{w}}}}"></i></sc-for></span>'
    bar = (f'<header><div class="icb">{loop("isls", IM + NAME)}<b class="icn">{{{{islN}}}}</b></div><div class="icb icc">{loop("clss", IM + NAME)}<b class="icn">{{{{clsN}}}}</b></div><div>{loop("fights", NAME)}</div><button class="wx sh1" onClick="{{{{share}}}}"><sc-if value="{{{{noSh}}}}">{SHARE}</sc-if>{{{{shareN}}}}</button><button class="wx" onClick="{{{{shutMe}}}}">Close</button>'
           f'<sc-if value="{{{{evs}}}}"><div class="pop evq"><h5>Which event</h5>{EVLIST}</div></sc-if></header>')
    you = (f'<div class="wl"><div class="nme"><h2>{{{{clsN}}}}</h2><button onClick="{{{{sexGo}}}}" title="{{{{sexT}}}}"><sc-if value="{{{{isM}}}}">{SEX[0]}</sc-if><sc-if value="{{{{isF}}}}">{SEX[1]}</sc-if></button><em>{{{{power}}}}</em></div><div class="nms"><span>Level 70, Elite III</span><button class="{{{{srvC}}}}" onClick="{{{{srvGo}}}}" aria-expanded="{{{{srvO}}}}">Server day {{{{srvD}}}}</button><span>Power</span></div>'
           '<sc-if value="{{srvO}}"><div class="srp"><label>Your server opened on<input type="date" value="{{srvV}}" max="{{srvT}}" ref="{{srvIn}}"></label><h4>In the Crucible</h4><sc-for list="{{crus}}" as="q"><div class="cru"><i class="{{q.im}}"></i><b>{{q.n}}</b><span>{{q.w}}</span></div></sc-for><p>A new boss comes in at 08:00.</p></div></sc-if>'
           f'<div class="youb">{gear("hands")}<div class="bod"><i class="{{{{rolec}}}}"></i></div>{gear("armor")}</div><div class="skls">{four("Techniques", "techs2", foe, "<em class=\"{{q.fc}}\">{{q.fv}}</em>")}{four("Charms", "charms2")}</div></div>')
    mid = ('<div class="mid"><h3>Pets</h3><div class="pt4">' + each('pets2', btn(IM.replace('q.im', 'q.cls') + '<span class="psk">' + ring() + '<b>{{q.lv}}</b></span>')) + '</div><h3>Relics</h3><div class="rg5">'
           + '<sc-for list="{{relics}}" as="e"><div class="rcol"><span class="rhd"><i class="im {{e.im}}"></i>{{e.n}}</span>' + '<sc-for list="{{e.list}}" as="q">' + btn('<span class="rpi">' + IM.replace('q.im', 'q.cls') + '</span><span class="rlv"><b>{{q.lv}}</b>' + '<i class="{{q.one}}"></i><b>{{q.num}}</b></span>') + '</sc-for></div></sc-for></div></div>')
    dd = '<i class="{{q.dc}}">{{q.dv}}</i>'
    stats = ('<sc-if value="{{noSel}}"><h3>Stats</h3><div class="mns">' + each('mains', '<div><small>{{q.n}} ' + dd + '</small>{{q.v}}</div>') + '</div>'
             + '<sc-for list="{{groupsS}}" as="g"><h4>{{g.n}}</h4><sc-for list="{{g.l}}" as="q"><div class="lns"><span>{{q.n}} ' + dd + '</span><b>{{q.v}}</b></div></sc-for></sc-for>'
             + '<div class="el5"><span></span>' + each('elst', '<i class="{{q.im}}" title="{{q.t}}"></i>') + '<span>Affinity</span>' + each('elst', '<b class="{{q.ac}}">{{q.a}}</b>') + '<span>Aegis</span>' + each('elst', '<b class="{{q.bc}}">{{q.b}}</b>') + '</div></sc-if>')
    # what you clicked: its growth card (growth_card.js), then what only this thing has
    back = '<button class="bck" onClick="{{c.shut}}" title="Back to your stats">' + '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>' + 'Stats</button>'
    lst = PG.LIST.replace('<div class="gh"><i style="{{c.pic}}"></i>', '<div class="gh"><sc-if value="{{c.isR}}">' + ring('c.h') + '</sc-if><sc-if value="{{c.isP}}"><i class="{{c.img}}"></i></sc-if>', 1).replace('<small>{{c.sub}}</small></div></div>', '<small>{{c.sub}}</small></div>' + back + '</div>', 1)
    lst = lst.replace('@ROL', '<sc-if value="{{c.role}}"><em class="{{c.rolc}}">{{c.role}}</em></sc-if>').replace('@MID', '<sc-if value="{{c.isPet}}"><nav class="ptb"><sc-for list="{{c.tabs}}" as="q"><button class="{{q.cls}}" onClick="{{q.go}}">{{q.n}}</button></sc-for><sc-if value="{{c.canLead}}"><button class="mkm" onClick="{{c.lead}}">Make main</button></sc-if></nav></sc-if>')
    assert lst.endswith('</section>'); lst = lst[:-10] + '<sc-if value="{{c.xtra}}"><div class="xtr"><div class="xt2"><sc-for list="{{c.xl}}" as="q"><div>{{q.a}}<b>{{q.b}}</b></div></sc-for></div><sc-if value="{{c.say}}"><p>{{c.say}}</p></sc-if></div></sc-if></section>'
    info = '<sc-for list="{{gcs}}" as="c">' + lst + '</sc-for>'
    shr = ('<div class="shw"><div class="mns">' + each('mains', '<div><small>{{q.n}}</small>{{q.v}}</div>') + '</div><div class="ots">' + each('more', '<div><small>{{q.n}}</small>{{q.v}}</div>') + '</div>'
           '<div class="rwq"><h3>Pets</h3>' + each('pets2', '<span class="nmr">' + IM.replace('q.im', 'q.cls') + '<span><b>{{q.n}}</b><small>{{q.lv}}</small></span></span>') + '</div>'
           '<sc-for list="{{relics}}" as="e"><div class="rwq"><span class="nmh"><i class="im {{e.im}}"></i><span><small>Affinity {{e.a}}</small><small>Aegis {{e.b}}</small></span></span><sc-for list="{{e.list}}" as="q"><span class="nmr">' + IM.replace('q.im', 'q.cls') + '<span><b>{{q.n}}</b><small>{{q.lv}}</small>' + rstars('q.stars') + '</span></span></sc-for></div></sc-for></div>')
    return f'<section class="{{{{whlc}}}}" aria-label="Your full setup">{bar}{you}<sc-if value="{{{{noSh}}}}">{mid}<div class="sid">{stats}{info}</div></sc-if><sc-if value="{{{{isSh}}}}">{shr}</sc-if></section>'


def event():
    """The to-do list. One list for the dailies, the pass and the event; the event dresses the button and the top while it runs."""
    return ('<div class="evw"><button class="cal1" onClick="{{calGo}}" aria-label="Calendar" title="{{nxT}}"><i style="background-image:url(' + trim('events/209/Activity_ServerPreview') + ')"></i>{{nxN}}<em>{{nxW}}</em></button><button class="evb" onClick="{{oev}}" aria-label="Your to-do list"><u><sc-for list="{{running}}" as="r"><i class="{{r.im}}" title="{{r.n}}"></i></sc-for></u>Today<span>{{done}}</span></button></div>'
            + p_calendar.panel().replace('<!--STAM-->', p_house.stamina() if p_house.ON else ''))


# the event's own calendar. Outside those dates the boards show 22 December
DAYS = """const D0 = Date.UTC(2026, 11, 18), DAY_ = Math.floor((Date.now() - D0) / 864e5), EDAY = DAY_ >= 0 && DAY_ < 21 ? DAY_ : 4, LEFT = 21 - EDAY, inDays = n => n === 1 ? 'tomorrow' : 'in ' + n + ' days', LEFTS = LEFT === 1 ? 'last day' : LEFT + ' days left', DATE = n => new Date(D0 + n * 864e5).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', timeZone: 'UTC' }), CHAOS = (() => { const a = Date.UTC(2025, 0, 12) - D0, d = 14 * 864e5; let n = Math.ceil((EDAY * 864e5 - a) / d); return Math.round((a + n * d) / 864e5); })(), WHEN = s => s.replace('{next}', DATE(EDAY + 2)).replace('{end}', DATE(EDAY + 5)).replace('{chaos}', DATE(CHAOS) + ', 08:00 to 22:00');"""
LOGIC = """
const D = @DATA;
@KIT
@DAYS
// a class has its own emblem on every island from Aqualis on (class_emblems.webp: a row per island, a column per class)
const CLSEM = (isl, c) => CLSIM(isl, c) + (isl > 1 ? ' kem ke' + isl + c : '');
const F = ['Bosses', 'Map', 'Events', 'Arena'];
// Your stats for a setup. The first setup shows the example sheet; every other one is that sheet with what changes taken off and put on:
// the class bonus on your own level stats, its weapon and off-hand, Charms, pets (main counts in full, the next three half, the rest of your collection a fifth) and the fifth extra a relic gives while you wear it.
const NUM = t => +String(t).replace(/[+,%]/g, ''), PC = t => /%$/.test(t), KSH = v => (v / 1000).toFixed(1) + 'K', TH = v => Math.round(v).toLocaleString('en-US');
const WEI = { ATK: 2.5, DEF: 2.5, HP: .5, SPD: 3.125, 'Crit Rate': .625, 'Crit RES': .625, 'Block Rate': .625, Accuracy: .625, 'Crit DMG': .416, 'Block Efficiency': .416, 'DMG Boost': 1.25, 'DMG RES': 1.25, 'Healing Boost': .3125 }, WEP = { ATK: .45, DEF: .45, HP: .3, SPD: .563 }, FOUR = D.base4.ATK * 2.5 + D.base4.DEF * 2.5 + D.base4.HP * .5 + D.base4.SPD * 3.125;
const PARTS = (s, N) => { const o = { pw: 0 }, add = (n, t, k, pet) => { let v = NUM(t) * k, w; const adv = !(n in D.base4) && PC(t); if (n in D.base4 && PC(t)) v = D.base4[n] * v / 100; o[n] = (o[n] || 0) + v; w = pet && n in WEP ? WEP[n] : WEI[n] ?? (/Affinity|Aegis/.test(n) ? 1 : 2.5); o.pw += adv ? v / 100 * w * FOUR : v * w; }, K = +CLSIM(s.isl, s.cls).slice(2);
  D.fe[s.isl][s.cls].forEach(([n, v]) => add(n, v + '%', 1)); D.gear[K].forEach(g => { if (g) { const q = D.dt.gear[g]; [q.main, q.sec, ...q.subs].forEach(x => add(x[0], x[1], 1)); } });
  N.charms.forEach(c => D.dt.charm[c].now.forEach(x => { if (/^[+]/.test(x[1])) add(x[0], x[1], 1); })); D.own.forEach(p => { const i = N.pets.indexOf(p), k = i ? i > 0 ? .5 : .2 : 1; D.dt.pet[p].now.forEach(x => add(x[0], x[1], k, true)); }); N.rels.forEach(r => D.dt.rel[r].now.forEach(x => add(x[0], x[1], 1 / 6))); return o; };
// The day your server opened decides its rank, and with it which boss stands in the Crucible. One entry per boss: number of the boss, first and last day.
const DAYMS = 864e5, TODAY_ = Math.floor(Date.now() / DAYMS), DSAY = (d, y) => new Date(d * DAYMS).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', ...(y ? { year: 'numeric' } : {}), timeZone: 'UTC' }), SDAY = v => Date.parse(v + 'T00:00:00Z') / DAYMS;
@CAL
const CRUC = v => { let d = SDAY(v), o = []; for (const [keep, P] of D.cru.rk) { const end = d + keep; let a = d; for (const [b, n] of P) { if (a >= end) break; const z = Math.min(a + n, end) - 1, l = o[o.length - 1]; if (l && l[0] === b) l[2] = z; else o.push([b, a, z]); a = z + 1; } d = end; } return o.filter(x => x[2] >= TODAY_); };
const NOW_ = { c: 'ftx', t: '', x: 'No weakness' }, FPC = v => v === 0 ? 'immune' : (v > 1 ? '+' : '−') + Math.round(Math.abs(v - 1) * 100) + '%';
const SKEY = 'sxs.server.start', SGET = () => { try { const v = localStorage.getItem(SKEY); return /^\\d{4}-\\d\\d-\\d\\d$/.test(v || '') && SDAY(v) <= TODAY_ ? v : D.srv; } catch { return D.srv; } };
const GCFG = { caps: D.gr.caps, rar: D.rar, rank: 'Bronze3', isl: @ISLR, star: @STAR, rstar: @RST, nost: @NST };
@GROW
class Component extends DCLogic {
  constructor(p) { super(p); this.state = { sl: {}, sk: SKGET(), vw: {}, ptab: 0, rk: GROW.CI, main: -1, was: null, isl: 1, cls: 0, f: 0, ev: 0, open: '', ct: {}, @STU me: false, sex: 0, sel: '', sh: false, srv: SGET(), so: false, tab: 0, evf: '', got: { '0.0': 1, '0.4': 1, '0.7': 1, '1.4': 1 }, old: null, n: 0 }; const N0 = this.pick(this.state); [['t', N0.techs], ['c', N0.charms], ['r', N0.rels], ['p', N0.pets]].forEach(([k, l]) => l.forEach((id, j) => { SL0[k + j] = EXAT(k, id)[0]; })); }
  // the events, with the Crucible's boss of today and the one after it
  evs(s) { if (this.evK !== s.srv) { this.evK = s.srv; const C = CRUC(s.srv); this.evL = D.ev.map((e, i) => { const c = i === 1 ? C[0] : i === 2 ? C[1] : 0; return c ? [D.cru.im[c[0]], 'Crucible: ' + D.cru.n[c[0]], i === 1 ? 'Every day until ' + DSAY(c[2]) : DSAY(c[1]) + ' to ' + DSAY(c[2]), 1, c[0], 'Crucible'] : e; }); } return this.evL; }
  srvIn = e => { if (!e || e.srv_) return; e.srv_ = 1; e.addEventListener('click', () => { try { e.showPicker(); } catch {} }); e.addEventListener('change', () => { if (!/^\\d{4}-\\d\\d-\\d\\d$/.test(e.value) || SDAY(e.value) > TODAY_) { e.value = this.state.srv; return; } try { localStorage.setItem(SKEY, e.value); } catch {} this.setState({ srv: e.value }); }); };
  // what to run: from the player's own collection, for the chosen island, class and fight
  now(s) { const n = this.pick(s); if (s.main > 0) n.pets = [n.pets[s.main], ...n.pets.filter((_, i) => i !== s.main)]; return n; }
  pick(s) { return { pets: s.f === 2 ? D.pets[s.isl][2][s.cls][this.evs(s)[s.ev][3]] : D.pets[s.isl][s.f][s.cls], rels: (s.f === 2 ? D.rel[this.evs(s)[s.ev][4] < 0 ? s.isl : this.evs(s)[s.ev][4]][2][s.cls][this.evs(s)[s.ev][3]] : D.rel[s.isl][s.f][s.cls]).flat(), techs: this.set(s)[0], charms: this.set(s)[1] }; }
  // the Crucible boss you fight, or null
  foe(s) { const e = s.f === 2 && this.evs(s)[s.ev]; return e && e[4] >= 0 ? D.foe.c[e[4]] : null; }
  set(s) { const c = s.isl ? s.cls : s.cls < 2 ? 0 : 1, e = s.f === 2 && this.evs(s)[s.ev]; return e && e[4] >= 0 ? D.csets[s.isl][c][e[4]] : D.sets[s.isl][c][s.f]; }
  // a new island, class or fight. What you have open stays open: the same thing if the new setup has it, else what now sits in that spot. Your main pet stays main while it is in the lineup.
  // Another island, class or fight is another setup, not a change to you, so it shows its stats without a plus or minus. Clicking what is already chosen changes nothing.
  put(o) { const s = this.state; if (['isl', 'cls', 'f', 'ev'].every(k => o[k] === undefined || o[k] === s[k])) return this.setState(o);
    const a = this.now(s), z = { ...s, main: -1, ...o }; if (s.main > 0 && o.main === undefined) { const m = this.pick(z).pets.indexOf(a.pets[0]); if (m > 0) z.main = m; }
    const b = this.now(z), L = { t: 'techs', c: 'charms', r: 'rels', p: 'pets' }[s.sel[0]], same = L ? b[L].indexOf(a[L][+s.sel.slice(1)]) : -1; let sel = s.sel, vw = {}; if (same >= 0) { sel = s.sel[0] + same; vw = s.vw; }
    if (s.sel[0] === 'g') { if (!D.gear[+CLSIM(z.isl, z.cls).slice(2)][+s.sel.slice(1)]) sel = ''; else vw = { ...s.vw, pick: null }; }
    this.setState({ ...o, main: z.main, sel, vw, old: a, was: null, n: s.n + 1 }); }
  // [name, value, is a percentage]
  stats(s) { const z = { isl: 1, cls: 0, f: 0, ev: 0, main: -1, sl: {}, sk: {} }, a = this.zero ??= PARTS(z, this.now(z)), b = PARTS(s, this.now(s)), o = { pw: 254000 + b.pw - a.pw }; const put = (n, t) => { o[n] = Math.max(0, NUM(t) - (a[n] || 0)) + (b[n] || 0); }; D.mains.forEach(x => put(...x)); D.more.forEach(x => put(...x)); D.el.forEach((e, i) => { put(e + ' Affinity', D.elst[i][0]); put(e + ' Aegis', D.elst[i][1]); }); return ADJ(s, this.now(s), o); }
  renderVals() {
    const s = this.state, EV = this.evs(s), CR = CRUC(s.srv), SD = TODAY_ - SDAY(s.srv) + 1, I = D.isl[s.isl], N = this.now(s), ST = this.stats(s), DIF = (n, p) => { const d = s.was ? ST[n] - s.was[n] : 0; return !s.was || Math.abs(d) < (p ? .05 : .5) ? { dv: '', dc: 'dno' } : { dv: (d > 0 ? '+' : '−') + (p ? Math.abs(d).toFixed(1) + '%' : TH(Math.abs(d))), dc: d > 0 ? 'dup' : 'ddn' }; }, old = s.old, t = k => () => this.setState({ open: s.open === k ? '' : k });
    // only what changed pops in
    const show = k => N[k].map((id, j) => ({ n: D.names[id], cls: 'x' + id + (old && old[k][j] !== id ? (s.n % 2 ? ' na' : ' nb') : '') }));
    const row = (a, k, extra) => a.map((x, i) => ({ ...x, s: x.s || '', t: x.n, im: x.im || '', cls: s[k] === i ? 'on' : '', go: () => this.put({ [k]: i, ...(extra ? extra(i) : {}) }) }));
    // to do: a row counts as left when it is open and not ticked
    // the home card beside the panel shows it at once; a second tap goes back to your everyday setup
    const ONB = i => s.f === 2 && s.ev === i, SETB = i => () => this.put(ONB(i) ? { f: 0 } : { f: 2, ev: i });
    const mk = (L, g) => L.map((q, i) => { const k = g + '.' + i, wait = EDAY < q[2], y = !!s.got[k], c_ = wait ? ' wt' : y ? ' yes' : ''; return { n: q[0], pays: q[1], w: wait ? 'Opens ' + inDays(q[2] - EDAY) : q[3] || '', left: !wait && !y, y, cls: 'td' + c_, tw: 'tw' + c_, go: wait ? () => {} : () => this.setState({ got: { ...s.got, [k]: !y } }) }; });
    // what is running on your server today. The hunt comes back every seventh day from day 8 (33 of them), the season runs from day 12 to day 46
    const HL = SD >= 8 && SD < 8 + 33 * 7 ? 7 - (SD - 1) % 7 : 0, dl = n => n === 1 ? 'last day' : n + ' days left', HT = (L, m) => !HL ? L : L.map((q, i) => i in m ? [m[i] || q[0], [...q[1], 'i17'], q[2]] : q);
    // the season: a login reward on each of its first days, then goals that everyday play fills
    const SX = SD - 11, SON = SX >= 1 && SX <= 35, SGO = SON && SX >= 15, ST_ = (L, on) => !on ? L : L.map((q, i) => D.season.day.includes(i) ? [q[0], [...q[1], 'i261'], q[2]] : q), SR = SON && SX <= 14 ? [[...D.season.sign, 0]] : [];
    // every event that is on: what it is, how long, and a line for when it is picked. Any number fits: the tiles share the row
    const RUN = [{ n: 'Starfrost Fete', im: 'i3006', w: LEFTS, say: 'Ends 8 January' }, ...(HL ? [{ n: 'Grand Treasure Hunt', im: 'i17', w: dl(HL), say: '240 energy a day' }] : []), ...(SON ? [{ n: 'Witching Hours', im: 'i261', w: dl(36 - SX), say: SGO ? 'Season goals, until the season ends' : 'Season goals open ' + inDays(15 - SX) }] : [])], PK = RUN.find(r => r.im === s.evf);
    const day = [...(CHAOS === EDAY ? mk([['Fight the Chaos Tyrant', [], 0, 'Today only'], ['Join the Chaos Invasion', [], 0, 'Today only']], 7) : []), ...mk(ST_(HT(D.today, D.hunt.today), SGO), 0), ...mk(SR, 3.5)], T0 = day;
    // what is running, first to end on top. A row opens its own goals; the everyday list stands below
    const CX = this.cx && this.cxs === s.srv + s.cls ? this.cx : (this.cxs = s.srv + s.cls, this.cx = CALX(s.srv, s.cls)), GOALS = { i58: mk(D.passes, 2), i3006: mk(D.evt, 3), i261: SGO ? mk(D.season.goals.map(q => [...q, 0]), 4) : [] }, R = show('rels'), week = [...(CX.ev.some(e => e.im === 'im i3000' && e.a <= TODAY_ && e.b >= TODAY_) ? mk([['Use 80 Destiny Fruit in Lucky Bingo', ['i3000'], 0]], 8) : []), ...mk(HT(D.week, D.hunt.week), 1)];
    const running = CX.ev.filter(e => e.a <= TODAY_ && e.b >= TODAY_).sort((a, b) => a.b - b.b).map(e => { const im = e.im.slice(3), on = s.evf === im, r = RUN.find(q => q.im === im), rows = GOALS[im] || []; return { n: e.n, im: e.im, d: LEFTD(e.b - TODAY_ + 1), w: RNG(e), s: e.tip.replace(/^Save/, 'Use'), ti: e.ti || 'nil', rows: [...rows].sort((a, b) => a.y - b.y), ...EVPG(e.im), sel: on, cls: 'rt' + (on ? ' on' : ''), on: on ? 'true' : 'false', go: () => this.setState({ evf: on ? '' : im }) }; }),
      // the everyday tasks pay Dawnium and never end: last in the list, so every icon in the to-do list is named here. Not in the pill, that one is for events
      dOn = s.evf === 'i2', tiles = [...running, { n: 'Daily Quests', im: 'im i2', d: 'Every day', w: 'Every day', s: '170 Dawnium a day', ti: 'nil', rows: [], ...EVPG(''), sel: dOn, cls: 'rt' + (dOn ? ' on' : ''), on: dOn ? 'true' : 'false', go: () => this.setState({ evf: dOn ? '' : 'i2' }) }], evo = tiles.filter(r => r.sel).map(r => r.im === 'im i2' ? { ...r, w: '' } : r);
    const cntL = L => L.filter(r => r.y).length + ' of ' + L.filter(r => r.y || r.left).length, DONE_ = L => [...L].sort((a, b) => (a.y ? 2 : a.left ? 0 : 1) - (b.y ? 2 : b.left ? 0 : 1)), groups = [{ n: 'Today', w: cntL(day), rows: DONE_(day) }, { n: 'This week', w: cntL(week), rows: DONE_(week) }],
      bosses = [...(CHAOS === EDAY ? [[4, 'Chaos Tyrant'], [5, 'Chaos Invasion']] : []), [3, 'Conquest'], [1, 'Crucible'], [0, 'Gold Mimic']].map(([i, n]) => ({ n, t: 'Your setup for ' + n, im: 'im m' + EV[i][0], cls: ONB(i) ? 'on' : '', go: SETB(i) }));
    const seen = {}, soon = [...CX.big, ...CX.ev.map(e => ({ ...e, s: e.tip }))].filter(e => e.a > TODAY_).sort((a, b) => a.a - b.a).filter(e => !seen[e.n] && (seen[e.n] = 1));
    const row_ = e => ({ ...e, t: '', ti: e.ti || 'nil', d: (e.b ? RNG(e) : SHD(e.a)) + (e.a - TODAY_ > 370 ? ' ' + new Date(e.a * DAYMS).getUTCFullYear() : ''), w: INN(e.a - TODAY_), c: '', cls: 'er' + (e.s ? '' : ' o1') }), // the next Crucible boss and the next Chaos day are in Upcoming only: they change too often for the calendar
      ups = [...soon, ...(CR[1] ? [{ n: EV[2][1].replace('Crucible: ', ''), im: 'im m' + EV[2][0], a: CR[1][1], b: CR[1][2], s: 'Crucible of Hieromon' }] : []), { n: 'Chaos Tyrant', im: 'im m' + EV[4][0], a: TODAY_ + (CHAOS > EDAY ? CHAOS - EDAY : 14), b: TODAY_ + (CHAOS > EDAY ? CHAOS - EDAY : 14), s: 'With the Chaos Invasion' }].sort((a, b) => a.a - b.a), mons = [...new Set(ups.map(e => MON(e.a, new Date(e.a * DAYMS).getUTCFullYear() > new Date((TODAY_ + 31) * DAYMS).getUTCFullYear())))];
    const coming = [...mons.map(m => ({ n: m, rows: ups.filter(e => m.startsWith(MON(e.a)) && (m === MON(e.a) || m === MON(e.a, true))).map(row_).map(e => ({ ...e, ti: 'nil' })) }))]; // words only here, the calendar keeps the icons 
    const goW = d => () => { const el = document.querySelector('.wk[data-w="' + (d - (d + 3) % 7) + '"]'); if (el) el.parentNode.parentNode.scrollTo({ top: el.offsetTop - 156, behavior: 'smooth' }); }, path = soon.map(e => ({ ...row_(e), xs: e.xs || [], hx: !!e.xs, go: goW(e.a) }));
    const NX = CX.ev.filter(e => e.a > TODAY_).sort((a, b) => a.a - b.a)[0], calOn = s.open === 'cal', months = calOn ? WEEKS(CX) : [];
    // the class decides the picture, the weapon and the off-hand
    const K = +CLSIM(s.isl, s.cls).slice(2), X = 'mf'[s.sex], W = D.gear[K].map((id, j) => id ? { gm: '', gmc: 'nil', gmn: '', n: D.names[id], slot: D.slots[j], cls: 'x' + id, box: '', lv: '+' + SLV(s, 'g', j, id) } : { gm: '', gmc: 'nil', gmn: '', n: 'Opens when you choose a class', slot: D.slots[j], cls: '', box: 'no', lv: 'Cinder Ridge' });
    // clicking anything shows it in place of the stats
    const pick = k => () => this.setState({ sel: s.sel === k ? '' : k, open: '', vw: {}, ptab: 0, ...(s.sel === k ? {} : { was: ST }) }), on = (k, c) => c + (s.sel === k ? ' wsel' : ''), arc = (q, n) => [...Array(n)].map((_, i) => 'sta qs' + q + ' a' + n + '_' + i), rare = (q, n) => D.rar[q] + (n ? ', ' + n + ' of ' + D.smax[q] + (D.smax[q] > 1 ? ' stars' : ' star') : '');
    const skl = (ids, X, k, cha) => ids.map((id, j) => ({ n: D.names[id], pic: 'ico x' + id + (cha ? ' cha' : ''), ring: 'rgi qr' + X[j][0], stars: arc(X[j][0], X[j][1]), lv: 'Lv ' + X[j][2], box: on(k + j, ''), go: pick(k + j), id, sub: rare(X[j][0], X[j][1]) }));
    const FO = this.foe(s), FL = s.f !== 2 ? [] : FO ? [FO] : EV[s.ev][3] === 2 ? D.foe.q : [], hit = id => FO ? D.te[id].map(e => (FO[2].find(x => x[0] === e) || [e, 1])) : [], one = L => L.length === 1 && L[0][1] !== 1 ? { fv: FPC(L[0][1]), fc: L[0][1] > 1 ? 'fup' : 'fdn' } : { fv: '', fc: 'fno' };
    const T2 = skl(N.techs, N.techs.map((i, j) => [...GROW.rk(SMK(s, 't', i)), SLV(s, 't', j, i)]), 't', 0).map(q => ({ ...q, ...one(hit(q.id)) })), C2 = skl(N.charms, N.charms.map((i, j) => [...GROW.rk(SMK(s, 'c', i)), SLV(s, 'c', j, i)]), 'c', 1), P2 = show('pets').map((q, j) => { const p0 = D.pp[N.pets[j]], [pc_, ps_] = GROW.rk(SMK(s, 's', N.pets[j])), p = { ...p0, c: pc_, s: ps_, lv: SLV(s, 'p', j, N.pets[j]) }; return { ...q, p, ring: 'rgi qr' + p.c, pic: 'ico k' + N.pets[j], stars: arc(p.c, p.s), lv: 'Lv ' + p.lv, box: on('p' + j, ''), go: pick('p' + j) }; });
    const R2 = R.map((q, i) => { const x = [SLV(s, 'r', i, N.rels[i]), SMK(s, 'r', N.rels[i])]; return { ...q, id: N.rels[i], lv: '+' + x[0], one: x[1] ? x[1] === 6 ? 'qr6' : 'qry' : 'nil', num: x[1] || '', stars: x[1] === 6 ? ['qr6'] : Array(x[1]).fill('qry'), box: on('r' + i, ''), go: pick('r' + i) }; });
    W.forEach((w, j) => { if (!w.box) { w.box = on('g' + j, ''); w.go = pick('g' + j); } else w.go = () => {}; });
    // the card of what you clicked. What you set in it is yours everywhere on the page
    const gcs = []; if (s.sel && !s.sh) { const k = s.sel[0], j = +s.sel.slice(1), id = +{ t: N.techs, c: N.charms, r: N.rels, p: N.pets, g: D.gear[K] }[k][j], sk = k === 'p' && s.ptab, kk = sk ? 's' : k, q = { t: T2, c: C2, r: R2, p: P2, g: W }[k][j]; Object.assign(NOWST, ST);
      const mine = z => ({ mx: SLV(z, k, j, id), mk: SMK(z, kk, id), d: 0, pick: null, lk: 0, ...z.vw, ci: Math.max(z.rk, GROW.ISL[z.isl][1]), at: GROW.ISL[z.isl][1] >= z.rk ? I.n : '' }), put = f => () => this.setState(z => { const m = mine(z), n = { ...m, ...f(m) }; return { vw: { d: n.d, pick: n.pick, lk: n.lk }, rk: Math.max(z.rk, GROW.rankOf(KFOR(kk, id, j), n)), ...(n.mx !== m.mx ? { sl: { ...z.sl, [k + j]: n.mx } } : {}), ...(n.mk !== m.mk ? { sk: SKPUT(z.sk, kk, id, n.mk) } : {}) }; });
      const dt = k === 't' ? D.dt.tech[id] : k === 'c' ? D.dt.charm[id] : sk ? D.dt.pet[id].sk : null, cd = dt && (dt.now.find(x => x[0] === 'Cooldown') || [])[1], sub = sk ? 'Skill of ' + q.n : k === 't' ? 'Technique' : k === 'c' ? 'Charm' : k === 'r' ? D.el[j >> 2] + ' relic, ' + D.rar[D.gives[id][2]] : k === 'g' ? (j ? q.slot : 'Weapon') + ', Mythic' : q.p.t;
      const xl = (k === 't' ? hit(id).filter(x => x[1] !== 1).map(x => ({ a: D.el[x[0]] + ' on ' + FO[1], b: FPC(x[1]) })) : k === 'g' ? D.dt.gear[id].subs.map(x => ({ a: x[0], b: '+' + x[1] })) : []), say = sk ? q.p.tx : k === 't' || k === 'c' ? D.say[id] : '', canLead = k === 'p' && !sk && j > 0, bare = !KFOR(kk, id, j).stats.length;
      gcs.push({ ...GROW.card({ ...KFOR(kk, id, j), n: sk ? q.p.sk : q.n, sub: sub + (cd ? ', cooldown ' + cd : '') }, mine(s), put), h: q, isR: k === 't' || k === 'c' || !!sk, isP: k !== 't' && k !== 'c' && !sk, img: 'im x' + id, shut: () => this.setState({ sel: '' }), isPet: k === 'p', tabs: ['Pet', 'Skill'].map((n, i) => ({ n, cls: s.ptab === i ? 'on' : '', go: () => this.setState({ ptab: i, vw: {} }) })), xl, say: say + (KFOR(kk, id, j).note ? ' ' + KFOR(kk, id, j).note : '') + (bare ? (say ? ' ' : '') + 'We have no figures for this one yet.' : ''), canLead, xtra: !!(xl.length || say), role: k !== 'p' ? '' : j ? 'Sub' : 'Main', rolc: 'rlt' + (j ? '' : ' mn'),
        lead: () => this.setState({ was: this.stats(s), old: N, n: s.n + 1, main: s.main > 0 ? this.pick(s).pets.indexOf(N.pets[j]) : j, sel: 'p0', vw: {} }) }); }
    const LN = n => { const x = D.more.find(y => y[0] === n), p = PC(x[1]); return { n, v: p ? ST[n].toFixed(1) + '%' : TH(ST[n]), ...DIF(n, p) }; };
    return { gcs, groupsS: [['Attack', ['Crit Rate', 'Crit DMG', 'Accuracy', 'DMG Boost', 'Elemental Mastery', 'Physical Mastery']], ['Defense', ['Crit RES', 'Block Rate', 'Block Efficiency', 'DMG RES', 'Elemental RES', 'Physical RES', 'Healing Boost']], ['Effects', ['Effect Hit Rate', 'Effect RES']]].map(([n, l]) => ({ n, l: l.map(LN) })), power: KSH(ST.pw), mains: D.mains.map(([n]) => ({ n, v: TH(ST[n]), ...DIF(n) })), more: D.more.map(([n, t]) => ({ n, v: PC(t) ? ST[n].toFixed(1) + '%' : TH(ST[n]), ...DIF(n, PC(t)) })), elst: D.el.map(e => ({ im: 'im z' + e, t: e, a: TH(ST[e + ' Affinity']), b: TH(ST[e + ' Aegis']), ac: DIF(e + ' Affinity').dc, bc: DIF(e + ' Aegis').dc })), nextBoss: CR[1] ? 'From ' + DSAY(CR[1][1]) : 'Every day', bossA: CR[0] ? D.cru.n[CR[0][0]] : '', bossB: CR[1] ? D.cru.n[CR[1][0]] : '', srvD: SD, srvV: s.srv, srvT: TODAY_ > 0 ? new Date(TODAY_ * DAYMS).toISOString().slice(0, 10) : '', stp: e => e.stopPropagation(), openKey: e => { if (e.target === e.currentTarget && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); this.setState({ me: true, open: '', old: null, sel: '', sh: false }); } }, srvO: s.so, srvC: 'srv' + (s.so ? ' op' : ''), srvGo: () => this.setState({ so: !s.so }), srvIn: this.srvIn, crus: CR.slice(0, 3).map((c, i) => ({ im: 'im m' + D.cru.im[c[0]], n: D.cru.n[c[0]], w: i ? DSAY(c[1]) + ' to ' + DSAY(c[2]) : 'now, until ' + DSAY(c[2]) })), foeOn: s.f === 2, foes: !FL.length ? [NOW_] : FL.flatMap(q => [{ c: 'im bim m' + q[0], t: q[1], x: '' }, ...(q[2].length ? [] : [NOW_]), ...[1, 0].flatMap(w => { const L = q[2].filter(x => x[1] > 1 === !!w); return L.length && (w || FO) ? [{ c: 'ftx', t: '', x: w ? 'Weak to' : 'Resists' }, ...L.map(x => ({ c: 'im z' + D.el[x[0]], t: D.el[x[0]], x: '' }))] : []; })]), tiny: FO ? FO[2].map(x => ({ c: x[1] > 1 ? 'up' : 'dn', im: 'im z' + D.el[x[0]], t: (x[1] > 1 ? 'Weak to ' : 'Resists ') + D.el[x[0]] })) : [], noSel: !s.sel, hasSel: !!s.sel, unsel: () => this.setState({ sel: '' }), isSh: s.sh, noSh: !s.sh, share: () => this.setState({ sh: !s.sh, sel: '' }), shareN: s.sh ? 'Back' : 'Share', techs2: T2, charms2: C2, pets2: P2,
      isM: !s.sex, isF: !!s.sex, sexT: s.sex ? 'Switch to male' : 'Switch to female', sexGo: () => this.setState({ sex: 1 - s.sex }), whlc: 'whl tn' + K, facec: 'fpc tn' + K + ' fa' + K + X, rolec: 'im ro' + K + X + ((K + s.sex) % 2 ? ' rib' : ' ria'), worn: W.filter(w => w.box !== 'no'), hands: W.slice(0, 2), armor: W.slice(2), me: s.me, notMe: !s.me, openMe: () => this.setState({ me: true, open: '', old: null, sel: '', sh: false }), shutMe: () => this.setState({ me: false, open: '' }), stpc: 'stp2' + (s.me ? ' low' : ''), whatFor: (s.f === 2 ? EV[s.ev][2] : F[s.f]) + (s.f === 2 ? ' in ' + EV[s.ev][1] : ' on ' + I.n), relics: D.el.map((e, i) => ({ n: e, im: 'z' + e, a: TH(ST[e + ' Affinity']), b: TH(ST[e + ' Aegis']), list: R2.slice(i * 4, i * 4 + 4) })), charms: show('charms'), tops: [0, 4, 8, 12, 16].map(i => R2[i]), gearIm: 'im ' + W[0].cls, skillIm: 'im ' + show('techs')[0].cls,
      nxN: NX ? NX.n : 'Calendar', nxW: NX ? INN(NX.a - TODAY_) : '', nxD: NX ? NX.a - TODAY_ === 1 ? '1 day' : NX.a - TODAY_ + ' days' : '', nxT: 'Calendar' + (NX ? '. Next: ' + NX.n + ' ' + INN(NX.a - TODAY_) : ''), done: T0.filter(r => r.y).length + ' of ' + T0.filter(r => r.y || r.left).length + ' done', groups, tabs: ['Running', 'Upcoming'].map((n, i) => ({ n, cls: 'tb' + (s.tab === i ? ' on' : ''), go: () => this.setState({ tab: i }) })), tabR: !s.tab, tabU: s.tab === 1, coming, calOn, months, path, calGo: e => { e && e.preventDefault && e.preventDefault(); this.setState({ open: 'cal' }); },@HOUSE
      pets: show('pets'), techs: show('techs'), clsN: I.cls[s.cls], islN: I.n, clsIm: CLSEM(s.isl, s.cls),
      isls: row(D.isl.map((x, i) => ({ n: x.n, im: 'ki' + i })), 'isl', i => i === 0 && s.f === 3 ? { f: 0 } : {}), clss: CLSON(s.isl).map(c => ({ n: I.cls[c], s: '', im: CLSEM(s.isl, c), cls: c === CLSAT(s.isl, s.cls) ? 'on' : '', go: () => this.put({ cls: c }) })),
      fights: F.map((n, i) => ({ n: i === 2 && s.f === 2 ? EV[s.ev][5] : n, im: '', s: '', t: i === 3 && !s.isl ? 'Opens on Cinder Ridge' : n, cls: (i === 2 ? 'evx ' : '') + (i === 3 && !s.isl ? 'shut' : s.f === i ? 'on' : ''), go: i === 3 && !s.isl ? () => {} : () => this.put({ f: i, open: i === 2 && s.open !== 'fig' ? 'fig' : '' }) })), events: row(EV.map((e, i) => ({ n: e[1], im: 'm' + e[0], s: WHEN(e[2]) })), 'ev', () => s.open === 'fig' ? { open: '' } : {}),
      running, tiles, bosses, foN: s.f !== 2 ? '' : s.ev ? EV[s.ev][5] : 'Gold Mimic', foI: s.f === 2 ? 'im m' + EV[s.ev][0] : 'nil', foO: s.f === 2, any: !!s.open, shut: () => this.setState({ open: '' }), oev: t('ev'), pev: s.open === 'ev', evs: s.open === 'fig' && s.f === 2, left: LEFTS, evo };
  }
}
"""


HOUSE = " pbd: s.open === 'bed', pct_: s.open === 'cart', bedGo: e => { e && e.preventDefault && e.preventDefault(); this.setState({ open: s.open === 'bed' ? '' : 'bed' }); }, cartGo: e => { e && e.preventDefault && e.preventDefault(); this.setState({ open: s.open === 'cart' ? '' : 'cart' }); }, ...CRATES(s, this),"


def world2():
    """The home with the running event and the next Crucible boss on the airship."""
    w = world([air.c_push(12), air.FETE, air.msg('red', 'boss', 'New boss in', 'the Crucible', '{{nextBoss}}')])
    # these open a panel here instead of a page: the telescope the calendar, the Bed and the Cart their own
    for a, go in (('Astral Destiny: Calendar', 'calGo'), *((('Bed: Level', 'bedGo'), ('Cart: Resources', 'cartGo')) if p_house.ON else ())):
        assert w.count(f'aria-label="{a}"') == 1, a; w = w.replace(f'aria-label="{a}"', f'role="button" onClick="{{{{{go}}}}}" aria-label="{a}"')
    if p_house.ON: w, n = re.subn(r'(<label class="tmr .*?</label>)+', lambda m: p_house.tags(), w); assert n == 1, n
    return w


def plan():
    """The targets, with the weapon and the Technique of the class you picked."""
    p = path()
    for old, new in (('equipment/20600', 'gearIm'), ('skills/10028', 'skillIm')):
        p, n = re.subn(rf'<img src="{re.escape(trim(old))}" alt="" style="([^"]*)">', rf'<i class="{{{{{new}}}}} pic4" style="\1"></i>', p); assert n == 1, old
    return p


bgi = lambda f: f'background-image:url({url(f)})'


def home2(theme=''):
    import p_growth as PG
    strip = (f'<div class="{{{{stpc}}}}"><div>{loop("isls", IM + NAME)}</div><div>{loop("clss", IM + NAME)}</div><div class="fts">{loop("fights", NAME)}</div>'
             f'<sc-if value="{{{{evs}}}}"><div class="pop"><h5>Which event</h5>{EVLIST}</div></sc-if></div>')
    return css() + f'<style>{kit.CSS}{PG.CARD}{STYLE.replace('/*CAL*/', (p_calendar.CSS + (p_house.CSS if p_house.ON else '')).replace('MA0', f'url({url("poster_fete.jpg")})').replace('MA1', f'url({url("poster_isle14.jpg")})').replace('MA2', f'url({url("poster_rank.jpg")})').replace('WHALE', f'url({url("isle_whaleback.png")})').replace('SHEET', f'url({url("calendar_sheet.webp")})')).replace("EVH", url("event_209_head.jpg"))}{images()}</style>' + (
        f'<div class="R {theme or "lt"}{" full" if theme else ""}" style="width:1440px;height:900px">{SWITCHES}<div class="hw">{world2()}</div>{sun()}{tools()}<div class="shade"></div>'
        f'<sc-if value="{{{{any}}}}"><div class="veil" onClick="{{{{shut}}}}"></div></sc-if><div class="und2"><sc-if value="{{{{me}}}}">{whole()}</sc-if><sc-if value="{{{{notMe}}}}">{strip}<div class="under">{card()}{plan()}</div></sc-if></div>{event()}{p_house.panels() if p_house.ON else ""}</div>'
    ) + '<!--SCRIPT-->' + (LOGIC.replace('@KIT', kit.JS()).replace('@DAYS', DAYS).replace('@CAL', p_calendar.JS + (p_house.js().replace("'@RPAGE'", f"'Relics_Page_{'D' if theme else 'L'}.dc.html'" + ('' if MODE['canvas'] and not MODE.get('site') else " + '#relic=' + id")) if p_house.ON else '')).replace('@HOUSE', HOUSE if p_house.ON else '').replace('@STU', f'stu: STGET(), rst: RSTARS(), col: COL0({str(bool(theme)).lower()}),' if p_house.ON else '')).replace('@GROW', ''.join(open(os.path.join(HERE_, f), encoding='utf-8').read() + '\n' for f in ('growth_card.js', 'growth_me.js'))).replace('@ISLR', json.dumps(island_ranks())).replace('@STAR', json.dumps([bgi('q_rstar.webp'), bgi('q_rstar6.webp')])).replace('@RST', json.dumps([bgi(f'q_star{i}.webp') for i in range(6)])).replace('@NST', json.dumps(bgi('q_starx.webp'))).replace('@DATA', json.dumps(facts(), ensure_ascii=False, separators=(',', ':')))


def island_ranks():
    """[island, the highest rank you can reach there]: a rank opens on the first island that has all of its items (TbPlayerSubRankInfo.Items, TbItemEntityLocationInfo)."""
    import sqlite3
    c = sqlite3.connect('file:' + released.path('data/sxs.db').replace('\\', '/') + '?mode=ro', uri=True); MAPS = [11, 12, 13, 14, 17, 19, 21, 23]
    loc = {i: json.loads(m or '[]') for i, m in c.execute('select ItemId,MapClassIds from TbItemEntityLocationInfo')}; at, top = 0, {}
    for r, its in c.execute('select SubRank,Items from TbPlayerSubRankInfo where LevelLimit<=250 order by LevelLimit'):
        at = max([at] + [min(MAPS.index(m) for m in loc[int(k)] if m in MAPS) for k in json.loads(its or '{}') if k != '1']); top[at] = r
    return [[x['n'], top[i]] for i, x in enumerate(P3.data()['isl'])]


ROWS = [('Home one screen', [(f'Home_Path_{s}.dc.html', f'Home · {t}', (lambda th=th: home2(th)), 1440, 900) for s, t, th in (('L', 'day', L), ('D', 'night', D))])]
