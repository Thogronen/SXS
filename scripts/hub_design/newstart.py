"""Website only: everybody starts as a level 1 character with nothing invested (user, 28 Dec). The example player belongs to the canvas boards, never to the site.
Level and rank live in me.js (ME.level, ME.ri, ME.base4) and every page reads them there. This file makes the tables me.js needs and changes the pages that carry an example.
python newstart.py   fetches the rank emblems that are missing (released game files only)"""
import csv, json, os, re, sqlite3
import released
HERE = os.path.dirname(os.path.abspath(__file__)); ICONS = os.path.join(released.SXS, 'data', 'icons'); OWNS = '(window.ME && window.ME.own())'
_C = {}


def caps():
    """Every released rank: key, highest level, highest gear level. The first is where a new character stands."""
    return [r[:3] for r in json.load(open(os.path.join(HERE, 'growth_all.json'), encoding='utf-8'))['caps']]


def names():
    n = {r[1]: r[2] for r in csv.reader(open(released.path('data/game_names.csv'), encoding='utf-8-sig')) if r[0] == 'rank'}; return [n[k] for k, *_ in caps()]


def ladder():
    if 'l' not in _C:
        con = sqlite3.connect('file:' + released.path('data/sxs_public.db').replace('\\', '/') + '?mode=ro', uri=True)
        _C['l'] = [dict(k=k, n=n, lv=lv, gear=g, icon=ic, it=json.loads(it) if it else {}) for (k, lv, g), n in zip(caps(), names()) for ic, it in [con.execute('select Icon, Items from TbPlayerSubRankInfo where SubRank=?', (k,)).fetchone()]]
        _C['name'] = {i: con.execute('select name from items where id=?', (int(i),)).fetchone()[0] for r in _C['l'] for i in r['it']}
    return _C['l']


# no English name in the client yet: translated here
ZH = {43081: 'Gale Jadeite', 43082: 'Dripping Crystal', 43083: 'Flame Ruby', 43084: 'Pure White Corundum'}
def item_name(i): ladder(); return ZH.get(int(i)) or _C['name'][str(i)]


def tables():
    """What me.js needs: the four base stats per level, what each rank adds to them, the XP from level to level, and the ranks."""
    P = ('BaseMaxHp', 'BaseAttack', 'BaseDefence', 'BaseSpeed'); L = ladder(); top = L[-1]['lv']; lv = {}; rk = {}
    for r in csv.reader(open(released.path('data/level_props.csv'), encoding='utf-8-sig')):
        if r[0] in ('1', '50') and r[2] in P: (lv if r[0] == '1' else rk).setdefault(int(r[1]), {})[r[2]] = int(r[3])
    xp = {int(r['level']): int(r['cumulative_exp']) for r in csv.DictReader(open(released.path('data/xp_thresholds.csv'), encoding='utf-8-sig'))}
    MB = {}; WHO = {'Expert': '451', 'Champion': '452', 'Master': '453', 'Paragon': '454', 'Saint': '455', 'Ethereal': '456'}; RG = lambda l: next(r['n'] for r in L if r['lv'] >= l).split()[0]      # the base Elemental Mastery is measured against: by rank and level (TbRolePropGroupInfo group 2)
    for r in csv.reader(open(released.path('data/level_props.csv'), encoding='utf-8-sig')):
        if r[2] == 'BaseElementMaster' and r[0] in ('450', *WHO.values()): MB[r[0], int(r[1])] = float(r[3])
    I = json.load(open(os.path.join(HERE, 'gear_income.json')))['ranks']; inc = [I[r['n'].split()[0] if r['n'].split()[0] in I else 'Elite' if r['lv'] < 50 else 'Master'] for r in L]
    return dict(mb=[MB[WHO.get(RG(l), '450'), l] for l in range(1, top + 1)], inc=inc, lv=[[lv[l][p] for p in P] for l in range(1, top + 1)], rk=[[rk.get(i + 1, {}).get(p, 0) for p in P] for i in range(len(L))], xp=[xp[l] for l in range(1, top + 1)], cap=[[r['lv'], r['gear'], r['n']] for r in L])


def skills():
    """Every technique and charm there is: a new character has learned none of them."""
    con = sqlite3.connect('file:' + released.path('data/sxs_public.db').replace('\\', '/') + '?mode=ro', uri=True)
    return [r[0] for r in con.execute('select id from items where id between 10000 and 10999 order by id')]


def goals(d, trim):
    """The goals of a new character: the first rank, then the numbered areas from the second one on. d = goals.data()."""
    pic = lambda k: f'background-image:url({trim(k)})'; L = ladder(); isl = json.load(open(os.path.join(HERE, 'map_data.json'), encoding='utf-8'))['isl']
    ranks = [dict(n=r['n'], lv=r['lv'], gear=r['gear'], im=pic('skills/' + r['icon']), it=[dict(id=int(k), q=v, st=pic(f'items/{k}'), t=f'{v:,} {item_name(k)}') for k, v in r['it'].items()]) for r in L[1:]]
    areas = [a['n'] for x in isl for a in x['areas'].values() if re.fullmatch(re.escape(x['n']) + ' [IVX]+', a['n'])]
    return {**d, 'ranks': ranks, 'areas': areas[1:], 'reg': '', 'base': dict(n=L[0]['n'], lv=L[0]['lv'], gear=L[0]['gear'])}


YOU = [{'g': 'm', 'k': ['faceShape_M_01', 'body_0_M_01', 'hair_M_01', 'ethnicity_G_01', 'eye_M_01', 'brow_M_01', 'mouth_M_01'], 'w': '',
        'm': dict(body='body_0_M_01', hair='hair_M_01', ears='ethnicity_G_01', eye='eye_M_01', brow='brow_M_01', mouth='mouth_M_01'), 'f': dict(body='body_0_F_01', hair='hair_F_01', ears='ethnicity_G_01', eye='eye_F_01', brow='brow_F_01', mouth='mouth_F_01')}]      # the starter look, as the wardrobe keeps it


STATS = r"""
  // your stats from the ground up: level and rank, class, then only what you really have
  Component.prototype.stats = function (s) { const N = this.now(s), B = D.base4 = ME.base4(), o = { pw: 0 }, no = s.no || [], add = (n, v, p) => { if (p && n in B) { v = B[n] * v / 100; p = 0; } if (n in o) o[n] += v; o.pw += p ? v / 100 * (WEI[n] ?? 1) * FOUR() : v * (WEI[n] ?? (/Affinity|Aegis/.test(n) ? 1 : 2.5)); };
    D.mains.forEach(x => { o[x[0]] = 0; }); D.more.forEach(x => { o[x[0]] = 0; }); D.el.forEach(e => { o[e + ' Affinity'] = 0; o[e + ' Aegis'] = 0; });
    const CB = s.cls < 2 ? ['HP', 150] : ['ATK', 30]; for (const n in B) add(n, B[n]); D.fe[s.isl][s.cls].forEach(([n, v]) => add(n, v, 1)); add(...CB); o['Crit DMG'] += 50; o['Block Efficiency'] += 100;      // the last two everybody has, and Power leaves them out
    Object.entries(GSUM(GBAG(s), GBASE(s), GNO(s))).forEach(([k, v]) => { const n = GSET.n[k]; if (n && v) /Percent$/.test(k) ? add(n, v / 100, 1) : add(n, v); });
    const K = (k, id, j, w, l) => { const Q = KFOR(k, id, j), m = SMK(s, k, id); if (Q.t !== 'tech') Q.stats.forEach((n, t) => { const v = Q.f(l, m, t) * w; if (n in o && isFinite(v)) o[n] += v; }); if (Q.more) Q.more(m).forEach(e => { if (e.n in o) o[e.n] += e.z * w; }); const p = Q.pw(l, m) * w; if (isFinite(p)) o.pw += p; };
    N.techs.forEach((x, j) => { if (!no.includes(x)) K('t', x, j, 1, SLV(s, 't', j, x)); }); N.charms.forEach((x, j) => { if (!no.includes(x)) K('c', x, j, 1, SLV(s, 'c', j, x)); });
    N.rels.forEach((x, j) => { if (x) K('r', x, j, 1, SLV(s, 'r', j, x)); }); N.pets.forEach((x, j) => { if (x) K('p', x, j, 1, SLV(s, 'p', j, x)); });
    Object.keys(OWNR(s)).map(Number).forEach(x => { if (!N.rels.includes(x)) K('r', x, 0, 5 / 6, 1); }); Object.keys(OWNP(s)).map(Number).forEach(x => { if (!N.pets.includes(x)) K('p', x, 0, .2, 1); });
    return o; };
"""


TOP = 250      # highest equipment level that has been released
WEAPONS = [(20500, 24400), (20500, 24900), (20000, 23400), (20000, 23900)]      # main hand and off-hand per class path: Mage 0 and 1, Warrior 2 and 3


def gear():
    """Every piece up to equipment level 250, the first ones included: which levels it comes in, its stat curves from level 1, what a slot costs from +1. fl = comes in one level only, mx = highest level."""
    if 'g' in _C: return _C['g']
    con = sqlite3.connect('file:' + released.path('data/sxs_public.db').replace('\\', '/') + '?mode=ro', uri=True); MU = [0, 1000, 2500, 4200, 6200, 8000, 9000]; mu = lambda r: 1 + MU[r - 1210] / 1e4; use = set(); pool = {}
    for b in sorted({x for w in WEAPONS for x in w} | {22000, 22500, 23000}):
        L = pool[b] = []
        for i, n, q, mc, cc, m, c, st, q2, lv, mx, op in con.execute('select e.ClassId,i.name,e.MainRankPropId,e.MainPropId,e.SecPropId,e.MainPropType,e.SecPropTypes,e.SuitId,e.SecRankPropId,e.Level,e.LevelLimit,e.OtherPropId from TbEquipInfo e join items i on i.id=e.ClassId where e.ClassId between ? and ? order by e.ClassId desc', (b, b + 199)):
            if max(lv, mx) > TOP: continue
            q -= 1210; use |= {mc, cc}; L.append(dict(id=i, n=n, q=min(q, 5), mu=mu(q + 1210), mu2=mu(q2), mc=mc, cc=cc, m=m, c=[x for x in json.loads(c)], sets=[int(x) for x in json.loads(st or '{}')], k=[0, 2, 3, 4, 4, 4, 4][q], op=op, av=[.75, .8, .9, .975, 1.025, 1.025, 1.025][q], fl=max(lv, 0), mx=lv if lv > 0 else mx))
    cur = {}; ot = {}; keys = {'Attack', 'MaxHp', 'Defence', 'Speed', 'ElementMaster', 'ElementResistance', 'KongFuResistance'}
    for c, l, p, v, *_ in csv.reader(open(released.path('data/level_props.csv'), encoding='utf-8-sig')):
        if c.isdigit() and int(l) <= TOP:
            if int(c) in use and p in keys: cur.setdefault(c, {}).setdefault(p, {})[int(l)] = float(v)
            if c in ('1100', '1101', '1102', '1103', '1104', '1105', '1106', '1107') and p == 'Attack': ot.setdefault(c, {})[int(l)] = float(v)
    row = lambda d: [int(d[l]) if d[l] == int(d[l]) else round(d[l], 2) for l in range(1, max(d) + 1)]; ids = [p['id'] for L in pool.values() for p in L]
    far = {}      # each curve only as far as its highest piece
    for L in pool.values():
        for p in L:
            for c in (p['mc'], p['cc']): far[str(c)] = max(far.get(str(c), 0), p['mx'])
    # only second stats the page can count
    for L in pool.values():
        for p in L: p['c'] = [x for x in p['c'] if x in keys]
    cost = {l: [json.loads(it).get(k, 0) for k in ('41300', '41301', '1')] for l, it in con.execute('select UpgradeLevel,Items from TbEquipUpgradeMatInfo where UpgradeLevel between 1 and 250')}
    ry = {i: [[int(k), n] for k, n in json.loads(v or '{}').items()] for i, v in con.execute('select ClassId,RecycleReward from TbItemInfo where ClassId in (%s)' % ','.join(map(str, ids)))}
    _C['g'] = dict(p=pool, w=WEAPONS, cv={c: {p: row({l: v for l, v in d.items() if l <= far[c]}) for p, d in x.items()} for c, x in cur.items()}, ot={c: row(d) for c, d in ot.items()}, cost=cost, ry=ry); return _C['g']


def gear_ids(): return {p['id'] for L in gear()['p'].values() for p in L}


def apply(html, page):
    def once(a, b, n=1):
        nonlocal html
        if html.count(a) != n: raise SystemExit(f'{page}: {html.count(a)} times: {a[:70]}')
        html = html.replace(a, b)
    if page in ('gear', 'index', 'profile'):
        # one character, one bag: the Archmage on Aqualis keeps it too; slots go as high as your rank allows
        once("isl === 2 && !cls ? K0 : K0 + '.' + (isl ? cls : cls < 2 ? 0 : 2)", "K0 + '.' + (isl ? cls : cls < 2 ? 0 : 2)")
        once("own = key === 'sxs.gear', c = own", 'own = isl === 2 && !cls, c = own'); once('CAP = own ? 100 : B.cap;', 'CAP = ME.cap()[1];')
        once('if (fixG(n) && n.lv !== CAP && D.cv) { n.lv = CAP; for (const w of [\'m\', \'c\']) n[w][1] = curveOf(n, w); }', '')
        once('v: GEAR.get(key) || (own ? D.bag0 : B.bags[c]) }', 'v: GEAR.get(key) || ME.bag0() }')
        once('Object.assign(D, own ? { ...OWN0, rest: rest || OWN0.rest } : { base: B.base, mb: B.mb, rest: rest || B.rest,', 'Object.assign(D, own ? { ...OWN0, base: ME.gbase(), mb: ME.mb(), inc: ME.inc(), rest: rest || ME.rest0() } : { base: ME.gbase(), mb: ME.mb(), rest: rest || ME.rest0(),'); once('inc: B.inc', 'inc: ME.inc()'); once('w[1][s - 1] - w[0][s - 1]', '(w[1][s - 1] || 0) - (w[0][s - 1] || 0)')      # what four pieces of the later sets do is not measured: only their stats count
    if page in ('index', 'profile'):
        once("(v / 1000).toFixed(1) + 'K'", "v >= 1e6 ? (v / 1e6).toFixed(2) + 'M' : (v / 1000).toFixed(1) + 'K'")
        # k: g gear, r relic, t technique, c charm, p pet pages, anything else a pet's stars
        once('const EXAT = (k, id) => ', "const EXAT = (k, id) => k === 'g' ? [0, 0] : k === 'r' ? [1, 0] : k === 't' || k === 'c' ? [1, GROW.START[(k === 't' ? D.xt : D.xc)[id][0]]] : k === 'p' ? [1, 1] : [1, GROW.START[D.pp[id].c]], EXAT0 = (k, id) => ")
        once('l.forEach(x => { if (h[k + x] !== 0) o[x] = 1; });', '')
        once('GEXB = s => { const k = GKEY(s); return', 'GEXB = s => { return ME.bag0(); const k = GKEY(s); return'); once("GBASE = s => GKEY(s) === 'sxs.gear' ? GDATA.base : GDATA.bags.base", 'GBASE = s => ME.gbase()')
        once("if (GKEY(s) !== 'sxs.gear') return o;", 'return o;')
        a = html.index('FOUR = D.base4.ATK'); b = html.index(';', a); body = html[a + 7:b]; html = html[:a] + '@FOUR@' + html[b:]; html = re.sub(r'\bFOUR\b(?!@)', 'FOUR()', html).replace('@FOUR@', 'FOUR = () => ' + body)
        once('pick0(s) { const n = this.pickEx(s);', 'pick0(s) { const n = this.pickEx(s); if (!Object.values(s.has || {}).some(Boolean)) return { ...n, rels: Array(20).fill(0), pets: [0, 0, 0, 0] };')
        once('MORE.load(() => this.forceUpdate()); return n; }', 'MORE.load(() => this.forceUpdate()); return { ...n, rels: Array(20).fill(0), pets: [0, 0, 0, 0] }; }')      # while the list loads: nothing, never the example
        once('rk: GROW.CI,', 'rk: ME.ri(),'); once("isl: 1, cls: 0, f: 0, ev: 0, open: ''", "isl: 0, cls: 0, f: 0, ev: 0, open: ''")
        # an empty gear slot, and nothing empty in the list of what you could wear
        once("lv: '+' + OWN.plus[j] }); });", "lv: '+' + OWN.plus[j] }); if (j === 1 && GNO()) Object.assign(w, { n: '', cls: 'nil', box: 'no off', lv: '', gm: '', gmc: 'nil', gmn: '' }); else if (!t.id) Object.assign(w, { n: 'Empty slot', cls: 'nil', box: 'gq gq0', lv: '' }); });")
        once("filter(x => x.t.s === j).map(({ t, i }) => row(", "filter(x => x.t.s === j && x.t.id).map(({ t, i }) => row("); once('...face(t0), nums: lines(t0),', "...(t0.id ? face(t0) : { st: [], lt: '' }), nums: t0.id ? lines(t0) : [],")
        once("R2 = R.map((q, i) => {", "R2 = R.map((q, i) => { if (!N.rels[i]) return { ...q, id: 0, n: 'Empty slot', cls: 'e0', lv: '', one: 'nil', num: '', stars: [], box: on('r' + i, ''), go: pick('r' + i) };")
        once("P2 = show('pets').map((q, j) => {", "P2 = show('pets').map((q, j) => { if (!N.pets[j]) return { ...q, n: 'Empty slot', cls: 'e0', p: D.pp[0], ring: 'nil', pic: 'nil', stars: [], lv: '', box: on('p' + j, ''), go: pick('p' + j) };")
        once("cls: 'nil', box: 'gq gq0', lv: '' })", "cls: 'e0', box: 'gq gq0', lv: '' })")
        once("KSH = v => ", "KSH = v => v < 1e4 ? TH(v) : ")
        html = re.sub(r'(<button class="pt2" ref="\{\{petRef\}\}".*?</button>)', r'<sc-if value="{{hasPet}}">\1</sc-if>', html, flags=re.S); once('petN: D.pp[N.pets[0]].n,', 'petN: D.pp[N.pets[0]].n, hasPet: !!N.pets[0], nxA: GL.areas[s.gl.m] || GL.areas[GL.areas.length - 1], nxI: `background-image:url(start/isle${Math.max(0, D.isl.findIndex(x => (GL.areas[s.gl.m] || GL.areas[GL.areas.length - 1]).startsWith(x.n)))}.avif)`,')
        html = re.sub(r"\(e && !this\.pp_\) this\.pp_ = window\.__pet = new Stroller", "(e && !this.pp_ && this.now(this.state).pets[0]) this.pp_ = window.__pet = new Stroller", html)
        # what you hold and what hangs on the rack at home: the very pieces you wear; no off-hand before Elite, whichever island you look at
        A = json.load(open(os.path.join(HERE, 'arms.json')))
        once('GNO = s => !s.isl;', "GNO = () => ME.cap()[1] < 70;\nconst ALOOK = " + json.dumps(A['look'], separators=(',', ':')) + ", AID = " + json.dumps(A['id'], separators=(',', ':')) + ", APIC = {}, armPic = k => APIC[k] ??= (() => { const o = { ok: false, im: new Image() }; o.im.src = 'arms/' + k + '.webp'; o.im.decode().then(() => { o.ok = true; }, () => { delete APIC[k]; }); return o; })();\n"
             "const ARMOF = s => { const B = GBAG(s); return [0, 1].map(j => j && GNO() ? null : AID[B.items[B.worn[j]].id] || null); }, RACK = (s, j) => (k => k ? `background-image:url(arms/r_${k}.webp)` : 'display:none')(ARMOF(s)[j]);")
        html, n = re.subn(r"ARMS\[\+CLSIM\(this\.state\.isl, this\.state\.cls\)\.slice\(2\)\]", '(l => l.length ? Object.assign(l, { how: +CLSIM(this.state.isl, this.state.cls).slice(2) < 2 ? "staff" : "sword" }) : null)(ARMOF(this.state).filter(Boolean))', html); assert n == 1, 'arms'
        once("arms ? arms[0] + '1' : 'front1'", "arms ? arms.how + '1' : 'front1'"); once("arms[0] === 'sword'", "arms.how === 'sword'"); once("W.filter(w => w.box !== 'no')", "W.filter(w => !w.box.startsWith('no'))")
        html = re.sub(r"const ARMPIC = '[^']*';", "const ARMPIC = '';", html); once('q = RIG.wp[k], [bone, slot]', 'q = Object.assign(ALOOK[k], { uv: [0, 0, 1, 0, 1, 1, 0, 1] }), [bone, slot]'); once('!armSheet().ok', '!armPic(k).ok'); once("this.use('wp', ARMS_.im)", "this.use('a:' + k, armPic(k).im)")
        once('<i class="{{rackC}}"></i>', '<i class="wrk" style="{{rackA}}"></i><i class="wrk" style="{{rackB}}"></i>'); html, n = re.subn(r"rackC: '[^']*' \+ \(\+CLSIM\(s\.isl, s\.cls\)\.slice\(2\)\)", 'rackA: RACK(s, 0), rackB: RACK(s, 1)', html); assert n == 1, 'rack'
        html = re.sub(r'(\.wrk\{[^}]*?)background:url\([^)]*\) 0 0/600% 100%', r'\1background:50%/100% 100% no-repeat', html); html = re.sub(r'\.wrk\.k\d\{[^}]*\}', '', html)
        once("box: 'no', lv: 'Cinder Ridge'", "box: 'no off', lv: ''")
        html = re.sub(r'<img src="[^"]*" alt=""><h2><span>Push to</span><span>[^<]*</span></h2></div>(<div class="st"[^>]*>)[^<]*</div>', r'<i class="nxi" style="{{nxI}}"></i><h2><span>Open</span><span>{{nxA}}</span></h2></div>\1Your next area</div>', html)
        # goals: the bag of the island you are on, no goal for something you do not have, and the next rank first
        once('({ ...s, isl: 1 }), sk = [', '(s), sk = ['); once('id ? SLV(z,', 'id && GBAG(z).items[GBAG(z).worn[j]].id ? SLV(z,'); once("G: { ...s, isl: 1 } }", 'G: s }'); once('GBAG({ ...z, isl: 1 })', 'GBAG(z)')
        once("['t' + j, SLV(s, 't', j, id)])", "['t' + j, s.no.includes(id) ? 999 : SLV(s, 't', j, id)])"); once("['c' + j, SLV(s, 'c', j, id)])", "['c' + j, s.no.includes(id) ? 999 : SLV(s, 'c', j, id)])")
        once('sT = Math.max(71, ', 'sT = Math.max(2, '); once('if (sT <= (ri ? cap.lv : 80))', 'if (sT <= cap.lv)'); once(': { lv: 70, gear: 70 }', ': GL.base'); once("w: ri ? 'At level ' + cap.lv : 'Rank up'", "w: 'At level ' + cap.lv"); once("steps: ri ? [st('Reach level '", "steps: true ? [st('Reach level '"); once('if (rank) ri ? L.push(rank) : L.unshift(rank);', 'if (rank) L.unshift(rank);')
        once("GL.ranks[s.gl.r].n : 'Elite III', swPage", 'GL.ranks[s.gl.r].n : GL.base.n, swPage')
        # statues, crates and the Bed: nothing built, and the Bed fills the level you are on
        once(': { g: CT.g, l: CT.l, p: true }', ': { g: 0, l: 0, p: false }'); html = html.replace('{ ...CT.own, ...JSON', '{ ...JSON').replace('return { ...CT.own }', 'return {}'); once('?? c.lv', '?? 1', 2); once("t: col.c0 ? '2 h 14 m' : LEFT_H", 't: LEFT_H')
        once("({ c: full ? 36 : 34, b: 36, c0: !full,", '({ c: 0, b: 0, c0: false,')
        once('const hb = CT.hand[0],', 'const hb = CT.hand[0], LV = ME.level(), CX_ = ME.xpto(), UP = LV < ME.cap()[0], RUF = LV >= ME.top ? \'Highest level\' : \'Rank up first\','); once('CT.xp.filter(x => x <= v).length + 69', 'CX_.filter(x => x <= v).length + LV - 1'); once('left = CT.xp[10] - col.xp', 'left = CX_[CX_.length - 1] - ME.xp()'); once('now = at(col.xp), to = at(col.xp + held)', 'now = LV, to = at(ME.xp() + held)')
        a = html.index("const clB = { ...hrs('b', 'ub')"); b = html.index('\n', a)
        html = html[:a] + "const clB = { ...hrs('b', 'ub'), t: UP ? 'Collect' : RUF, can: UP && held > 0, un: !!col.ub, go: () => { const was = ME.J('sxs.start', {}); ME.gain(held); putC(c => ({ b: 0, ub: { b: c.b, was } })); }, undo: () => { ME.start(col.ub.was); putC(c => ({ b: c.ub.b, ub: null })); } };" + html[b:]
        once("bdT = { t: col.up ? LEFT_H(col.b) : 'Rank up first', k: col.up && col.b < 36, c: 'tmr' + (col.up && col.b >= 36", "bdT = { t: UP ? LEFT_H(col.b) : RUF, k: UP && col.b < 36, c: 'tmr' + (UP && col.b >= 36"); once("bdE: col.up ? 'Expert I' : 'The limit for Elite III'", 'bdE: UP ? ME.cap()[2] : \'The limit for \' + ME.cap()[2]')
        once("bdS: col.up ? to > now", 'bdS: UP ? to > now')
        # your level is a number you can type
        once('<span>Level 70, server day {{srvD}}</span>', '<span>Level {{myLv}}, server day {{srvD}}</span>')
        once('<span>Level 70, {{rankN}}</span>', '<span><label class="lvn">Level <input type="text" inputmode="numeric" maxlength="3" value="{{lvT}}" onChange="{{lvCh}}" onFocus="{{lvFo}}" onBlur="{{lvBl}}" onKeyDown="{{lvKey}}"></label>, {{rankN}}</span>')
        once('</head>', '<style>.im.e0{background:none!important;border-radius:50%;outline:2px dashed #9a988f;outline-offset:-5px}.sma .rgi.emp{box-sizing:border-box;width:34px!important;height:34px!important;padding:0!important;margin:0!important;border-radius:50%;outline:2px dashed #9a988f;outline-offset:-3px}.wl .rd2.wrd{top:128px}.wl .rd2.trn{top:184px}.sid .mns.mns{font-size:20px;gap:0 6px}.whl .gsl .im.e0{outline:0}.whl .gsl .gq0:before{background:none;border:3px solid #a9a9a4;border-radius:50%}.whl .gsl .gq0:has(.e0),.whl .gsl .gq0:has(.e0):hover{background:rgba(20,20,24,.35);box-shadow:none}.whl .gsl .gq0:has(.e0):before{border:2px dashed #8e8c84}.gsl .off{visibility:hidden}.nxi{position:absolute;left:0;top:0;width:430px;height:187px;background-size:cover;background-position:50%}.lvn{display:inline;cursor:text}.lvn input{width:34px;height:24px;padding:0;border:0;border-bottom:2px dotted currentColor;background:none;color:inherit;font:inherit;text-align:center}.lvn input:focus{outline:0;border-bottom-style:solid}</style></head>')
    # the fight "Map" is called Packs, as on home, profile and gear
    PACKS = {'skills': (("['Overall', 'Map',", "['Overall', 'Packs',"), ("'', 'the map', 'bosses'", "'', 'packs', 'bosses'"), ("' for the map'", "' for packs'"), ("'on the map', 'against bosses'", "'against packs', 'against bosses'")),
             'tier-list': (("['Overall', 'Map',", "['Overall', 'Packs',"),),
             'pets': (("'On the map'", "'Against packs'"), ("['Bosses', 'Map',", "['Bosses', 'Packs',"), ("'on the map'", "'against packs'")),
             'relics': (("['Map', V.goF1", "['Packs', V.goF1"), ('goF1}}">Map</button>', 'goF1}}">Packs</button>'), ("['Map', 'on the map']", "['Packs', 'against packs']"), ("s.f === 1 ? 'Map'", "s.f === 1 ? 'Packs'"))}
    for a, b in PACKS.get(page, ()):
        if a not in html: raise SystemExit(f'{page}: not found: {a}')
        html = html.replace(a, b)
    if page == 'index': once('<a href="#" style="left:0px;top:231px;width:404px;height:288px"', '<a href="map.html" style="left:0px;top:231px;width:404px;height:288px"')
    if page == 'gear':
        once("+(v / 100).toFixed(1) + '%' : th(v)", "+(v / 100).toFixed(1) + '%' : v >= 1e6 ? (v / 1e6).toFixed(2) + 'M' : th(v)")
        # no off-hand before Elite: not in the ring, the bag, the gems or your stats
        once('sort().join() + JSON.stringify(GEM)), was =', 'sort().join() + JSON.stringify(GEM) + CAP), was ='); once('this.swaps = ALL.filter(i => this.bst[i] !== s.worn[i]);', 'this.swaps = RS().filter(i => this.bst[i] !== s.worn[i] && IT[this.bst[i]].id);'); once('this.todo = this.wk.ord.filter(i =>', 'this.todo = this.wk.ord.filter(i => RS().includes(i) &&'); once('l = this.spare(), k = l.filter', 'l = this.spare().filter(i => IT[i].id), k = l.filter'); once('five.forEach((i, s) => { const t = IT[i], u =', 'five.forEach((i, s) => { if (s === 1 && NO2()) return; const t = IT[i], u ='); once('return ALL.map(k => { const l = of(k)', 'return RS().map(k => { const l = of(k)'); once('<div class="cds">${ALL.map(k => { const x = GEM[k]', '<div class="cds">${RS().map(k => { const x = GEM[k]')
        once('near(-s.slot * T / 5)', 'near(-RI(s.slot) * T / RS().length)'); once('near(Math.round(s.a / (T / 5)) * T / 5)', 'near(Math.round(s.a / (T / RS().length)) * T / RS().length)'); once("for (const i of ALL) { const a = s.a + i * T / 5,", "this.el.classList.toggle('no1', NO2()); for (const i of RS()) { const a = s.a + RI(i) * T / RS().length,")
        # your level or rank changed on another page: what you can wear changes here
        once("z = window.ME && ME.on('setup', () => ME.fresh())", "nw = () => { ME.fresh(); if (ME.cap()[1] !== CAP) { const l = this.s.slot; this.ctx(this.where()); this.s.slot = NO2() && l === 1 ? 0 : l; this.calc(); } }, z = window.ME && (a => { const b = ME.on('start', nw); return () => { a(); b(); }; })(ME.on('setup', nw))")
        # storage follows: an upgrade takes its ore and Rolla, scrap goes in, Undo takes it back out
        once('raise(l) { l.forEach(i => D.plus[i] =', "raise(l) { const c = [0, 0, 0]; l.forEach(i => costTo(D.plus[i], Math.max(D.plus[i], this.wk.pl[i])).forEach((v, j) => c[j] += v)); ME.take({ 41300: c[0], 41301: c[1], 1: c[2] }); l.forEach(i => D.plus[i] =")
        once('s.was = [...s.del]; s.was.forEach(i => this.drop(i));', 's.was = [...s.del]; this.got = {}; s.was.filter(i => !this.sells(i)).forEach(i => (D.ry[IT[i].id] || []).forEach(([k, n]) => { this.got[k] = (this.got[k] || 0) + n; })); ME.back(this.got); s.was.forEach(i => this.drop(i));')
        once('else if (d.del) { this.drop(+d.del);', 'else if (d.del) { this.got = {}; if (s0 === null && !this.sells(+d.del)) { (D.ry[IT[+d.del].id] || []).forEach(([k, n]) => { this.got[k] = n; }); ME.back(this.got); } this.drop(+d.del);'); once('const d = b.dataset, x = GEM[s.slot];', 'const d = b.dataset, x = GEM[s.slot], s0 = s.edit;')      # a piece you are still typing in was never yours
        once('else if (d.du) { s.was.forEach(', 'else if (d.du) { ME.take(this.got || {}); this.got = null; s.was.forEach(')
        G = json.dumps(gear(), ensure_ascii=False, separators=(',', ':'))
        once('fm = D.fam.find(f => f.sets.includes(t.set))', 'fm = PI(t)')      # a piece can carry one of its own two sets
        html = html.replace('Object.keys(D.sets).map(Number)', '[1, 2, 3, 4, 5]')      # the Sets tab is about the Aqualis sets
        once("const IT = [], KS", "const GS = " + G + "; { const P = GS.w.map(([w, o]) => [w, o, 22000, 22500, 23000].map(b => GS.p[b])); Object.assign(D, { cv: GS.cv, minlv: 1, cost: GS.cost, pool: P[0], ry: { ...D.ry, ...GS.ry } }); D.bags.pool = P; D.slots[0] = 'Weapon'; }\n"
             "const PI = t => D.pool[t.s].find(p => p.id === t.id), NO2 = () => CAP < 70, RS = () => NO2() ? [0, 2, 3, 4] : ALL, RI = i => NO2() && i > 1 ? i - 1 : i, LVMAX = p => Math.min(p.mx, CAP), CANW = p => p.mx <= CAP, TIERS = s => { const m = [...new Set(D.pool[s].map(p => p.mx))].sort((a, b) => b - a), up = m.filter(x => x > CAP).at(-1); return m.filter(x => x <= CAP || x === up).map(x => [x, D.pool[s].filter(p => p.mx === x).reverse()]); }, FL = t => (PI(t) || {}).fl, AVL = (t, k) => { const p = PI(t); return Math.round((/Percent$/.test(k) ? D.av[k] / 1.025 : GS.ot[p.op][Math.min(t.lv, GS.ot[p.op].length) - 1] * D.av[k] / D.av.Attack) * p.av); };\nconst IT = [], KS")
        once('const z = this.gh[s + \'_\' + k] ??= (() => { const t = { s, lv: CAP,', 'const z = this.gh[s + \'_\' + k] ??= (() => { const t = { s, lv: 100,'); once('[k][CAP - D.minlv] * p.mu2', '[k][p.mx - 1] * p.mu2')
        once('l[1] = Math.round(D.av[E.value]);', 'l[1] = AVL(t, E.value);'); once('t.l.push([k, Math.round(D.av[k])]);', 't.l.push([k, AVL(t, k)]);')
        once("if (fixd(t)) t.lv = CAP; t.m =", "t.lv = p.fl || Math.max(1, Math.min(p.mx, t.lv)); t.m =")
        # another level: the stats follow, and so do the lines you left at their average
        once("t.lv = Math.max(D.minlv, Math.min(CAP, n)); for (const w of ['m', 'c']) t[w][1] = curve(t, w);", "const as = t.l.map(([k, v]) => v === AVL(t, k)); t.lv = Math.max(1, Math.min(LVMAX(PI(t)), n)); for (const w of ['m', 'c']) t[w][1] = curve(t, w); t.l.forEach((x, i) => { if (as[i]) x[1] = AVL(t, x[0]); });")
        # a new piece: the kind you find at your level; what your rank cannot wear is grey
        once("P = D.pool[s.slot], t = { s: s.slot, lv: CAP, l: [], add: true }; this.piece(t, P.find(p => p.id % 100 === 3 && p.q === 5) || P[P.length - 1]);", "lv = ME.level(), P = D.pool[s.slot].filter(CANW), t = { s: s.slot, lv, l: [], add: true }; if (!P.length) return; const W = P.filter(p => p.q < 4 && p.mx >= lv), mn = Math.min(...W.map(p => p.mx)), C = W.length ? W.filter(p => p.mx === mn) : P; this.piece(t, C[C.length - 1]);")
        once('${D.pool[t.s].map(p => `<option value="${p.id}"${p.id === t.id ? \' selected\' : \'\'}>${p.n} · ${QN[p.q]}</option>`).join(\'\')}', '${TIERS(t.s).map(([m, l]) => `<optgroup label="Level ${m}">${l.map(p => `<option value="${p.id}"${p.id === t.id ? \' selected\' : CANW(p) ? \'\' : \' disabled\'}>${p.n} · ${QN[p.q]}</option>`).join(\'\')}</optgroup>`).join(\'\')}')
        once('<option value="${k}"${k === t.s ? \' selected\' : \'\'}>${n}</option>', '<option value="${k}"${k === t.s ? \' selected\' : D.pool[k].some(CANW) ? \'\' : \' hidden disabled\'}>${n}</option>')
        once('${ed ? (fixd(t) ?', '${ed ? (fixd(t) || FL(t) ?')
        once('card = (i, own) => { const t = IT[i]; return `', 'card = (i, own) => { const t = IT[i]; if (!t.id) return \'<div class="box pcc"><div class="hh2"><q class="sh2"></q>Wearing</div><h3>Nothing yet</h3></div>\'; return `')
        once("else if (d.add) { s.tab = 0;", "else if (d.add || d.new) { if (d.new) s.slot = +d.new; s.tab = 0;"); once("const IT = [], KS", "D.art[0] = 'data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=='; const IT = [], KS")
        once("if (to === p) return;", 'if (to === p || !IT[s.worn[i]].id || i === 1 && NO2()) return;')
        once("of = k => BY[k].slice()", 'of = k => BY[k].filter(i => IT[i].id)'); once("...new Set([s.worn[k],", "...new Set([...(IT[s.worn[k]].id ? [s.worn[k]] : []),") if '...new Set([s.worn[k],' in html else once("new Set([s.worn[k], ...", "new Set([...(IT[s.worn[k]].id ? [s.worn[k]] : []), ...")
        once("${o.map(i => this.tile(i)).join('')}</div></div>`; }).join(''); }", "${o.map(i => this.tile(i)).join('') || `<button class=\"tl2 non0\" data-new=\"${k}\" aria-label=\"Add ${D.slots[k]}\">+</button>`}</div></div>`; }).join(''); }")
        once("b.children[2].innerHTML = A ? mis", "b.classList.toggle('no0', !A && !t.id); b.children[2].innerHTML = !A && !t.id ? D.slots[i] : A ? mis")
        once("${this.mine ? '' : '<i class=\"est\">example</i>'}", '')
        once("if (st === 1) return `<div class=\"box stc\">", "if (st < 3 && !s.worn.some(i => IT[i].id)) return `<div class=\"box stc\"><div class=\"cds\"><p class=\"ok2\">Nothing on yet. Add your first piece.</p></div></div>`; if (st === 1) return `<div class=\"box stc\">")
        once('</head>', '<style>.no1 button.it[data-r="1"],.no1 .rgw .sd:nth-child(3){display:none}.it.no0 .im,.it.no0 u{visibility:hidden}.it.no0 b{font-size:15px;opacity:.75}.tl2.non0{display:grid;place-items:center;background:none;border:2px dashed #8a7284;color:#cdb9c8;font:800 26px/1 "M PLUS Rounded 1c";cursor:pointer}.tl2.non0:hover{border-color:#e4e793;color:#e4e793}</style></head>')
    if page in ('map', 'recipes', 'gather'): once('if (MINE) Object.assign(this.state,', 'Object.assign(this.state,'); once("}, kept());", "}, MINE ? kept() : {});")
    if page == 'profile': once('power: KSH(ST.pw), mains', 'power: (window.ME && ME.setPw(ST.pw), KSH(ST.pw)), mains')
    # the map goes by your level and Power, not the board's example character
    if page in ('map', 'recipes'):
        once('ME = { lv: 56, pw: 190000 };', 'ME = { get lv() { return window.ME.level(); }, get pw() { return window.ME.pw(); } };')
        if page == 'map': once("this.keep('next', ek, ", "this.keep('next', ek + '|' + ME.lv + '|' + ME.pw, ")
    if page == 'companions': once('exLv = (id, isl) => {', 'exLv = (id, isl) => { return 0;'); once('JR = { 8401: 2 }', 'JR = {}'); once('xp: { 8402: 420, 8423: 240 }', 'xp: {}')
    if page == 'wardrobe': once('const OWN = Object.fromEntries(', 'const OWN = { m: {}, f: {} }, OWN_EX = () => Object.fromEntries('); a = html.index('const LOOKS = '); b = html.index('\n', a); html = html[:a] + 'const LOOKS = { m: [plain("m")], f: [plain("f")] };' + html[b:]; once("sx: ['m', 'f', 'm']", "sx: ['m']")
    return html


def clothes(out):
    """Everything the wardrobe lists, as the files your character is drawn from: loaded one by one when worn."""
    import shutil
    src = os.path.join(HERE, 'sprites', 'live'); text = open(os.path.join(out, 'wardrobe.html'), encoding='utf-8').read() + ''.join(open(os.path.join(out, 'd', f), encoding='utf-8').read() for f in os.listdir(os.path.join(out, 'd'))); listed = set(re.findall(r'[\w-]+', text)); n = 0
    for d in ('m', 'f', 'wing'):
        os.makedirs(os.path.join(out, 'live', d), exist_ok=True)
        for f in os.listdir(os.path.join(src, d)):
            if f[:-5] in listed or f[:-5] == 'core' or f.startswith(('map_', 'faceShape')): shutil.copy2(os.path.join(src, d, f), os.path.join(out, 'live', d, f)); n += 1
    os.makedirs(os.path.join(out, 'arms'), exist_ok=True); A = json.load(open(os.path.join(HERE, 'arms.json')))['look']
    for k in A:
        for q in ('', 'r_'): shutil.copy2(os.path.join(HERE, 'sprites', 'arms', q + k + '.webp'), os.path.join(out, 'arms', q + k + '.webp'))
    return n


if __name__ == '__main__':
    import UnityPy, gacha
    raw = open(os.path.join(gacha.ROOT, 'data', 'manifests', 'PackageManifest_DefaultPackage_160_157112.v3.bytes'), 'rb').read(); want = {r['icon'] for r in ladder()} - {f[:-4] for f in os.listdir(os.path.join(ICONS, 'skills'))}
    for b in sorted({x.decode() for x in re.findall(rb'defaultpackage_assets_(?:image|prefabs_ui)_[\w-]*(?:rank|common|skill|icon)[\w-]*\.bundle', raw)}, key=lambda b: 'rank' not in b):
        if not want: break
        try: T = gacha.images(b, {w.lower() for w in want})
        except Exception: continue
        for n, im in T.items(): im.save(os.path.join(ICONS, 'skills', n + '.png')); print(n, im.size, b); want.discard(n)
    print('missing', want)
    # the airship's poster of each island, from the game's collection book
    from PIL import Image
    T = gacha.images('defaultpackage_assets_image_ui_collectbook.bundle', {f'imgbg_collectbook_map_{n}' for n in (11, 12, 13, 14, 17, 19, 21, 23)}); os.makedirs(os.path.join(HERE, 'start_site', 'start'), exist_ok=True)
    for i, n in enumerate((11, 12, 13, 14, 17, 19, 21, 23)): T[f'ImgBg_CollectBook_Map_{n}'].convert('RGB').crop((190, 12, 726, 245)).resize((688, 299), Image.LANCZOS).save(os.path.join(HERE, 'start_site', 'start', f'isle{i}.avif'), 'AVIF', quality=60)
