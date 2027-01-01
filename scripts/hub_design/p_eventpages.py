"""Event pages built from the game's event tables, on the look of p_eventphone.py. One reader per kind of event:
  hunt    TbActivePayInfo (tasks, a level shop): Grand Treasure Hunt, one activity a week of the server
  season  TbSevenDayTask* + TbActivitySignDaysInfo (sign-in gifts, goals, reward steps): Witching Hours
Every week and every season of the released data is in the website's pages, and the page takes the one of today; the design boards hold only today's season.
A new week or season of a known kind needs nothing by hand. A task or goal it cannot word stops the build: add it to WORDS_* below.
A tab without content is left out. What you have and what is ticked are examples."""
import released, core
import json, os, sqlite3, datetime
from p_one import css, trim, url
from p_relics3 import each, when
import links
import p_calendar as K
import p_setup as S, phonelist as L, p_phonehome as P
import p_eventphone as EP
from event_backdrop import backdrop, paper

SD_EXAMPLE = 19      # the server day shown when today falls outside what was built


def db():
    return sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)


def one(c, sql, *a):
    r = c.execute(sql, a).fetchone(); assert r, (sql, a); return r


def item(c, i):
    r = c.execute('select name from items where id=?', (int(i),)).fetchone(); assert r and r[0], ('no name for item', i); return r[0]


def rewards(c, text):
    """{item: count}; a list per class takes the Sorcerer's, the example of every page"""
    j = json.loads(text); j = j.get('Fashi', j) if any(not k.isdigit() for k in j) else j
    return [[int(k), v, item(c, k)] for k, v in j.items()]


def signs(c, i):
    return [rewards(c, r)[0] for r, in c.execute('select Rewards from TbActivitySignDaysInfo where Id=? order by Days', (i,))]


# ---------------------------------------------------------------- hunt
def words_hunt(f):
    k = set(f) - {'Jumpable', 'IncludeHomeVisitShop'}
    if k == {'ShopIds', 'Count'}: return f'Buy {f["Count"]} things at the Vendor Booth'
    if k == {'StageType', 'Count'} and f['StageType'] == 'LegionBoss': return 'Take part in Conquest once' if f['Count'] == 1 else f'Take part in Conquest {f["Count"]} times'
    if k == {'Dungeons', 'Count', 'IsAll'}: return f'Explore Material Realms {f["Count"]} times'
    if k == {'Times'}: return 'Do a Destiny Exploration' if f['Times'] == 1 else f'Do {f["Times"]} Destiny Explorations'
    if k == {'Step'}: return f'Claim the Crucible of Hieromon T{f["Step"]} rewards'
    if k == {'ClassId', 'Count', 'ExcludeSource'} and f['ClassId'] == 57: return f'Spend {f["Count"]:,} Stamina'
    raise ValueError(f'no words for hunt task {f}')


# the two counts whose condition does not say what is counted, by task id
HUNT_BY_ID = {11007: 'Log in', 11009: 'Clear the Daily Dungeon twice'}


def hunt(c, n):
    """one week of the hunt: tasks, levels, goods"""
    tasks, group = one(c, 'select TaskIdList, ShopLevelGroupId from TbActivePayInfo where ActivityId=?', n)
    daily, once = [], []
    for t in json.loads(tasks):
        f, r = one(c, 'select FinishCondition, Reward from TbTaskInfo where ClassId=?', t)
        v = json.loads(r).get('17', 0)
        if not v: continue
        (once if v >= 200 else daily).append([HUNT_BY_ID.get(t) or words_hunt(json.loads(f)), v])
    goods, levels = [], []
    for lv, shop, at in c.execute('select Level, ShopId, ExpBoundary from TbShopLevelGroupInfo where ShopId between ? and ? order by Level', (group, group + 9)).fetchall():
        levels.append(at)
        for g in json.loads(one(c, 'select FixedGoodsList from TbShopInfo where Id=?', shop)[0]):
            i, k, price, stock = one(c, 'select ItemId, Count, OriginalPrice, Inventory from TbShopGoodsInfo where Id=? and Currency=17', g)
            assert stock == 1, ('a hunt good with more than one in stock', g)
            chest = c.execute('select OptionCount, OptionalRewards from TbChestInfo where ClassId=?', (i,)).fetchone()
            pick = f'Pick {chest[0]} of {len(json.loads(chest[1]))}' if chest and chest[0] and chest[1] and len(json.loads(chest[1])) > 1 else ''
            goods.append([item(c, i), i, price, lv, k, pick or (f'×{k:,}' if k > 1 else '')])
    return dict(daily=daily, once=once, levels=levels, goods=goods)


# ---------------------------------------------------------------- season
def words_goal(f, nav, place):
    """-> (line, the step's label)"""
    k = set(f) - {'Jumpable'}
    if k == {'MapClassId', 'Region'}: return f'Open areas of {place}', None
    if k == {'MapGroupId', 'Progress'}: return f'Explore {place}', f'{f["Progress"] // 100}%'
    if k == {'Times'}: return 'Destiny Explorations', f'{f["Times"]}'
    if k == {'ClassId', 'Count', 'ExcludeSource'} and f['ClassId'] == 57: return 'Spend Stamina', f'{f["Count"]:,}'
    if k == {'Level', 'Op'}: return 'Reach level', f'{f["Level"]}'
    if k == {'Level', 'Count'} and nav == 'EquipPromotePanel': return f'{f["Count"]} pieces of gear at level', f'{f["Level"]}'
    if k == {'Level', 'ElementType'} and nav == 'TreasurePanel': return 'A relic at level', f'{f["Level"]}'
    if k == {'SkillType', 'Count', 'Level'} and nav == 'SkillPromotePanel': return f'{f["Count"]} skills at level', f'{f["Level"]}'
    if k == {'Level'} and nav == 'PetPanel': return 'Pets at level', f'{f["Level"]}'
    if k == {'DungeonId', 'Difficulty', 'GradeType'}: return f'{f["GradeType"]} rank in the Daily Dungeon', f'{f["DungeonId"] % 10} {f["Difficulty"]}'
    if k == {'EntryIndex', 'TargetLayer'}: return 'Fantasia Ascent floor', f'{f["TargetLayer"]}'
    if k == {'Count'} and nav == 'SecretAreaPanel': return 'Days challenging Hieromons', f'{f["Count"]}'
    if k == {'Count'} and nav == 'Legion': return 'Guild Clash fights', f'{f["Count"]}'
    if k == {'Count'} and nav == 'JointStrikePanel': return 'Days in Joint Expulsion', f'{f["Count"]}'
    if k == {'MapGroupId', 'RegionId', 'NodeId'}: return 'Clear island stages', f'{f["RegionId"]}-{f["NodeId"]}'
    raise ValueError(f'no words for season goal {f} {nav}')


# what the tables do not name: (event name, its map). A season not listed here still builds, under a plain name
NAMES = {1: ('Witching Hours', 'Whaleback'), 2: ('Crossed Paths', 'the season map')}


def season_days(c):
    """{season: (first, last server day)}: a rank lasts its keep days, and season n is the n-th rank after Bronze"""
    ranks = dict(c.execute('select Season, Rank from TbAstrologicalSeasonConfig where Season>0').fetchall())
    at, start = 1, {}
    for rank, keep in c.execute("select Rank, RankKeepDays from TbRankKeepTimeInfo where ReleaseType='OpenTest' order by rowid"):
        start[rank] = (at, at + keep - 1); at += keep
    return {n: start[r] for n, r in ranks.items() if r in start}


def season(c, n):
    i, off = one(c, "select Id, OpenTimeOffset from TbAstrologicalSeasonActivityInfo where Season=? and ActivityType='SevenDayTask'", n)
    name, place = NAMES.get(n, (f'Season {n} goals', 'the season map'))
    rows = c.execute('select TaskGroupType, Tasks from TbSevenDayTaskGroupInfo where ActivityId=?', (i,)).fetchall()
    keys = [set(json.loads(one(c, 'select Reward from TbTaskInfo where ClassId=?', t)[0])) for g, ts in rows for t in json.loads(ts)]
    token = max((k for k in set.intersection(*keys)), key=int)
    groups = []
    for g, tasks in rows:
        title = {'MapExplore': 'The map' if place == 'the season map' else place, 'SeasonCultivation': 'Growing stronger', 'SeasonGameplay': 'Fights'}[g]
        lines = {}
        for t in json.loads(tasks):
            f, r, nav = one(c, 'select FinishCondition, Reward, NavigateKey from TbTaskInfo where ClassId=?', t)
            line, lab = words_goal(json.loads(f), nav, place)
            L_ = lines.setdefault(line, []); L_.append([lab or str(len(L_) + 1), json.loads(r).get(token, 0)])
        groups.append([title, [[k, v] for k, v in lines.items()]])
    ids = []
    for s, in c.execute('select Scores from TbSevenDayTaskPhaseInfo where ActivityId=? order by Phase', (i,)).fetchall(): ids += json.loads(s)
    steps = []
    for x in ids:
        score, r = one(c, 'select Score, Rewards from TbSevenDayTaskScoreRewardInfo where Id=?', x); steps.append([score, rewards(c, r)])
    cur = item(c, token)
    w = cur.split()[-1]
    return dict(name=name, cur=int(token), curn=cur, short=w.lower() + 's' if w in ('Emblem', 'Seal', 'Crest', 'Token') else 'tokens', days=list(season_days(c)[n]), groups=groups, steps=steps, sign=signs(c, i), opens=off // 24)


# ---------------------------------------------------------------- the events
def events():
    c = db()
    start = datetime.date.fromisoformat(S.SERVER); sd = (datetime.date.today() - start).days + 1
    _, _, _, f, every, n, _ = next(r for r in K.repeats() if r[1] == 'i17'); assert (f, every) == (8, 7), 'the hunt no longer starts on server day 8, weekly'
    have = range(1, n + 1)
    hunt_ = dict(key='Hunt', name='Grand Treasure Hunt', kind='hunt', cur=17, curn='Auroradrasil Energy', short='energy', screen=('ActivePay', 0),
                 weeks={n: hunt(c, n) for n in have})
    days = season_days(c); n = next((n for n, (a, b) in sorted(days.items()) if a <= sd <= b), 1)      # the season running today
    known = {n for n, in c.execute("select Season from TbAstrologicalSeasonActivityInfo where ActivityType='SevenDayTask'")} & set(days)
    sn = [dict(key='Season', kind='season', screen=('SevenDayTask', k), **season(c, k)) for k in [n] + sorted(known - {n})]
    return [[hunt_], sn]


def shown(Es):
    """what a page holds: every season on the website, on the design boards only the one of today (each brings two pictures)"""
    if core.MODE.get('site') or not core.MODE['canvas']: return Es
    E = dict(Es[0])
    if E['kind'] == 'hunt': w = max(1, (datetime.date.today() - datetime.date.fromisoformat(S.SERVER)).days // 7); E['weeks'] = {k: v for k, v in E['weeks'].items() if w <= int(k) < w + 8}      # this week and the next seven
    return [E]


ICON_IDS = lambda E: sorted({E['cur']} | ({g[1] for w in E['weeks'].values() for g in w['goods']} if E['kind'] == 'hunt' else {x[0] for x in E['sign']} | {i[0] for s in E['steps'] for i in s[1]}))

JS = """
const ALL = @E, SDX = @SDX, SERVER = (() => { let v = ''; try { v = localStorage.getItem('sxs.server.start') || ''; } catch {} return /^\\d{4}-\\d\\d-\\d\\d$/.test(v) && Date.parse(v) <= Date.now() ? v : '@SERVER'; })();
const FROM = (() => { try { return localStorage.getItem('sxs.from'); } catch { return ''; } })();
const N = n => String(Math.round(n)).replace(/\\B(?=(\\d{3})+$)/g, ','), num = (v, m) => Math.min(m, +String(v).replace(/\\D/g, '') || 0), inDays = n => n === 1 ? 'tomorrow' : 'in ' + n + ' days';
const REAL = Math.floor((Date.now() - Date.parse(SERVER + 'T00:00:00Z')) / 864e5) + 1;
// the season of today; before the first one or after the last known one, the example
const E = ALL.find(e => e.days && REAL >= e.days[0] && REAL <= e.days[1]) || ALL[0], HUNT = E.kind === 'hunt';
const SD = HUNT ? (E.weeks[Math.floor((REAL - 1) / 7)] ? REAL : SDX) : (REAL >= E.days[0] && REAL <= E.days[1] ? REAL : E.days[0] + 7);
const WEEK = HUNT ? E.weeks[Math.floor((SD - 1) / 7)] : null;
const LEFT = HUNT ? 7 - (SD - 1) % 7 : E.days[1] - SD + 1, LEFTS = LEFT === 1 ? 'Last day' : LEFT + ' days left';
const DAY = HUNT ? 0 : SD - E.days[0];      // day of the season, from 0
class Component extends DCLogic {
  constructor(p) { super(p); this.state = { pg: HUNT || DAY < E.sign.length ? 0 : 1, have: HUNT ? 560 : 0, day: HUNT ? { 0: 1, 3: 1 } : {}, once: {}, got: HUNT ? { 0: 1 } : {}, paid: {}, star: [], step: {} }; }
  go(pg) { return () => { this.setState({ pg }); setTimeout(() => { const e = document.querySelector('.scp,.evq'); if (e) e.scrollTop = 0; }, 0); }; }
  // hunt: what is still to earn if you do everything
  earn() { const s = this.state; return WEEK.daily.reduce((a, q, i) => a + q[1] * LEFT - (s.day[i] ? q[1] : 0), 0) + WEEK.once.reduce((a, q, i) => a + (s.once[i] ? 0 : q[1]), 0); }
  // hunt: what a sum buys. A level opens once enough has been spent; a starred thing is bought first, and saved for once its level is open
  reach(money) {
    const s = this.state, got = { ...s.got }, R = {}, spent = () => WEEK.goods.reduce((a, g, i) => a + (got[i] ? g[2] : 0), 0);
    const order = [...s.star, ...WEEK.goods.map((_, i) => i).filter(i => !s.star.includes(i))];
    for (;;) {
      const sp = spent(), open = order.filter(i => !got[i] && WEEK.levels[WEEK.goods[i][3] - 1] <= sp);
      if (!open.length || (s.star.includes(open[0]) && WEEK.goods[open[0]][2] > money)) break;
      const i = open.find(i => WEEK.goods[i][2] <= money); if (i === undefined) break;
      got[i] = 1; R[i] = 1; money -= WEEK.goods[i][2];
    }
    return R;
  }
  tick(k, i, v) { const s = this.state, m = { ...s[k], [i]: s[k][i] ? 0 : 1 }; this.setState({ [k]: m, have: Math.max(0, s.have + (m[i] ? v : -v)) }); }
  had(i, on) { const s = this.state, g = WEEK.goods[i], was = s.paid[i]; this.setState({ got: { ...s.got, [i]: on }, paid: { ...s.paid, [i]: on ? was : 0 }, have: s.have + (!on && was ? g[2] : 0) }); }
  buy(i) { const s = this.state, g = WEEK.goods[i]; this.setState({ got: { ...s.got, [i]: 1 }, paid: { ...s.paid, [i]: 1 }, have: s.have - g[2] }); }
  renderVals() {
    const s = this.state, V = {}, pic = i => 'im i' + i;
    V.left = LEFTS; V.evT = E.name; V.curI = pic(E.cur); V.skin = 'sk' + E.id; V.nowT = 'Your ' + E.short + ' now'; V.have = String(s.have); V.setHave = e => this.setState({ have: num(e.target.value, 99999) });
    V.fromC = FROM === 'calendar'; V.fromH = !V.fromC;
    const names = HUNT ? ['Today', 'Shop'] : ['Today', 'Goals', 'Rewards'];
    V.pages = names.map((n, i) => ({ n, i, cls: s.pg === i ? 'on' : '', go: this.go(i) })).filter(x => HUNT || x.i || DAY < E.sign.length); [V.p0, V.p1, V.p2] = [0, 1, 2].map(i => s.pg === i);
    const row = (L, k) => L.map((q, i) => { const on = !!s[k][i]; return { n: q[0], v: N(q[1]), hw: false, pr: String(on), cls: 'tkr' + (on ? ' on' : ''), go: () => this.tick(k, i, q[1]) }; });
    const sum = (L, k) => L.reduce((a, q, i) => a + (s[k][i] ? q[1] : 0), 0) + ' of ' + N(L.reduce((a, q) => a + q[1], 0));
    let end, buys;
    if (HUNT) {
      end = s.have + this.earn(); const R = this.reach(end), spent = WEEK.goods.reduce((a, g, i) => a + (s.got[i] ? g[2] : 0), 0);
      V.daily = row(WEEK.daily, 'day'); V.dS = sum(WEEK.daily, 'day'); V.once = row(WEEK.once, 'once'); V.hasS = false; V.sign = [];
      buys = WEEK.goods.map((g, i) => i).filter(i => R[i]).sort((a, b) => WEEK.goods[b][3] - WEEK.goods[a][3]).map(i => ({ im: pic(WEEK.goods[i][1]), k: '', n: WEEK.goods[i][0] }));
      V.buysT = 'Buys you';
      const line = i => {
        const g = WEEK.goods[i], done = !!s.got[i], st = s.star.includes(i), at = WEEK.levels[g[3] - 1], shut = at > spent, short = Math.max(0, g[2] - s.have), can = !done && !shut && !short;
        return { n: g[0], w: g[5], im: pic(g[1]), p: N(g[2]), pc: 'prc' + (!done && !shut && short ? ' ov' : ''), un: shut ? 'after ' + N(at) + ' spent' : short ? N(short) + ' short' : '', hu: shut || !!short, done,
          c: 'gdr' + (done ? ' dn' : !R[i] ? ' far' : ''), row: true, many: false, one: true, step: false, hb: !done, open: !done, ht: false, hs: !done, ns: done,
          by: 'byb' + (can ? '' : ' no'), dis: !can, buy: () => this.buy(i), flip: () => this.had(i, done ? 0 : 1), bc: 'bgt' + (done ? ' on' : ''), bp: String(done),
          sc: 'str' + (st ? ' on' : ''), sp: String(st), sg: () => this.setState({ star: st ? s.star.filter(x => x !== i) : [...s.star, i] }) };
      };
      V.lv = WEEK.levels.map((at, l) => ({ t: 'Level ' + (l + 1), s: at <= spent ? '' : 'Opens after ' + N(at) + ' spent', l: WEEK.goods.map((g, i) => i).filter(i => WEEK.goods[i][3] === l + 1).map(line) }));
      [V.lv1, V.lv2, V.lv3, V.lv4, V.lv5] = V.lv.map(x => x.l); [V.h1, V.h2, V.h3, V.h4, V.h5] = V.lv.map(x => x.t); [V.o1, V.o2, V.o3, V.o4, V.o5] = V.lv.map(x => x.s);
    } else {
      const open = DAY >= E.opens, got = k => s.step[k] || 0;
      let rest = 0; E.groups.forEach(([t, L], a) => L.forEach(([n, steps], b) => steps.forEach((q, i) => { if (i >= got(a + '.' + b)) rest += q[1]; })));
      const signLeft = E.sign.length - DAY > 0;
      end = s.have + rest;
      const max = E.steps[E.steps.length - 1][0];
      V.daily = []; V.once = []; V.dS = '';
      const last = E.sign.length - 1, sg = [...new Set([DAY, DAY + 1, last])].filter(i => i <= last && i >= DAY);
      V.hasS = sg.length > 0; V.sign = sg.map(i => ({ im: pic(E.sign[i][0]), n: E.sign[i][2] + (E.sign[i][1] > 1 ? ' ×' + N(E.sign[i][1]) : ''), d: i === DAY ? 'Today' : i === DAY + 1 ? 'Tomorrow' : 'Day ' + (i + 1), c: 'sgt' + (i === DAY ? ' now' : '') }));
      V.wait = !open; V.waitT = 'Goals open ' + inDays(E.opens - DAY);
      V.groups = E.groups.map(([t, L], a) => ({ t, l: L.map(([n, steps], b) => {
        const k = a + '.' + b, d = got(k);
        return { n, s: N(steps.slice(0, d).reduce((x, q) => x + q[1], 0)) + ' of ' + N(steps.reduce((x, q) => x + q[1], 0)), c: steps.some(q => q[0].length > 6) ? 'lad wide' : 'lad',
          l: steps.map((q, i) => ({ n: q[0], al: n + ' ' + q[0], cls: !open ? 'no' : i < d ? 'on' : i === d ? 'nx' : '', go: !open ? () => {} : () => {
            const to = i + 1 === d ? i : i + 1, delta = steps.slice(0, to).reduce((x, q) => x + q[1], 0) - steps.slice(0, d).reduce((x, q) => x + q[1], 0);
            this.setState({ step: { ...s.step, [k]: to }, have: Math.max(0, s.have + delta) }); } })) };
      }) }));
      const get = E.steps.filter(x => x[0] <= end), tot = {};
      get.forEach(x => x[1].forEach(([i, v, n]) => { tot[i] = [(tot[i] ? tot[i][0] : 0) + v, n]; }));
      buys = Object.keys(tot).reverse().map(i => ({ im: pic(i), k: tot[i][0] > 1 ? '×' + N(tot[i][0]) : '', n: tot[i][0] + ' ' + tot[i][1] }));
      V.buysT = 'Gets you';
      const next = E.steps.findIndex(x => x[0] > s.have);
      V.steps = E.steps.map(([sc, L], i) => ({ v: N(sc), c: 'rwd' + (s.have >= sc ? ' dn' : i === next ? ' nx' : sc > end ? ' far' : ''), l: L.map(([id, v, n]) => ({ im: pic(id), n: n + (v > 1 ? ' ×' + N(v) : '') })) }));
      V.gS = N(Math.min(s.have, max)) + ' of ' + N(max);
    }
    V.end = N(end); V.goMore = this.go(HUNT ? 1 : 2);
    const wide = buys.slice(0, 6).filter(b => b.k).length > 4 ? 5 : 6; V.buys = buys.slice(0, buys.length > wide ? wide - 1 : wide); V.hr = buys.length > wide; V.rest = '+' + (buys.length - wide + 1);
    return V;
  }
}
"""

CUR = lambda Es: f'<i class="im i{Es[0]["cur"]}"></i>' if len(Es) == 1 else '<i class="{{curI}}"></i>'
TITLE = lambda Es: Es[0]['name'] if len(Es) == 1 else '{{evT}}'
SKIN = lambda Es: '' if len(Es) == 1 else ' {{skin}}'
AR = EP.AR


def parts(Es, th):
    E = Es[0]; cur = CUR(Es); c = lambda s: s.replace(EP.CR, cur)
    ic = ''.join(f'.i{i}{{background-image:url({trim(f"items/{i}")})}}' for i in sorted({i for e in Es for i in ICON_IDS(e)}))
    js = JS.replace('@E', json.dumps([{**{k: v for k, v in e.items() if k != 'screen'}, 'id': n} for n, e in enumerate(Es)], ensure_ascii=False, separators=(',', ':'))).replace('@SERVER', S.SERVER).replace('@SDX', str(SD_EXAMPLE))
    prs = (f'<section class="prs"><div class="pr2"><label><span class="pnw">{cur}<input inputmode="numeric" value="{{{{have}}}}" onChange="{{{{setHave}}}}" aria-label="What you have now"></span><small>{'Your ' + E['short'] + ' now' if len(Es) == 1 else '{{nowT}}'}</small></label>{AR.format("M4 12h15M13 6l6 6-6 6")}<div><b>{cur}{{{{end}}}}</b><small>If you do it all</small></div></div>'
           + '<button class="buy" onClick="{{goMore}}" aria-label="What that gets you"><span>{{buysT}}</span>' + each('buys', 'b', '<span class="by1" title="{{b.n}}"><i class="{{b.im}}"></i><b>{{b.k}}</b></span>') + when('hr', '<span class="by1">{{rest}}</span>') + '</button></section>')
    day = c('<h3>Today<span>{{dS}}</span></h3>' + EP.TICK('daily'))
    once = c('<h3 class="m">Once a week</h3>' + EP.TICK('once'))
    sign = when('hasS', '<h3 class="m">Sign-in gifts</h3><div class="sgs">' + each('sign', 'g', '<div class="{{g.c}}"><small>{{g.d}}</small><i class="{{g.im}}"></i><b>{{g.n}}</b></div>') + '</div>')
    out = dict(ic=ic, js=js, prs=prs)
    if E['kind'] == 'hunt':
        shop = [f'<h3 class="m">{{{{h{i}}}}}<span>{{{{o{i}}}}}</span></h3><div class="shp">' + c(EP.good(f'lv{i}')) + '</div>' for i in range(1, 6)]
        out.update(tabs=['today', 'shop'], today=day + once, two=(day, once), shop=''.join(shop))
    else:
        goals = when('wait', '<p class="gwt">{{waitT}}</p>') + each('groups', 'g', '<h3>{{g.t}}</h3><div class="shp">' + each('g.l', 'q', '<section class="gl"><h4>{{q.n}}<span>' + cur + '{{q.s}}</span></h4><div class="{{q.c}}">'
                + each('q.l', 'z', '<button class="{{z.cls}}" onClick="{{z.go}}" aria-label="{{z.al}}">{{z.n}}</button>') + '</div></section>') + '</div>')
        rew = '<h3>Rewards<span>{{gS}}</span></h3><div class="rws">' + each('steps', 'r', '<div class="{{r.c}}"><b>' + cur + '{{r.v}}</b>' + each('r.l', 'i', '<span><i class="{{i.im}}"></i>{{i.n}}</span>') + '</div>') + '</div>'
        out.update(tabs=['today', 'goals', 'rewards'], today=sign, goals=goals, rewards=rew)
    return out


def pic(E):
    """(computer, phone) background, out of the game's own screen for this event: see event_backdrop.py"""
    return backdrop(*E['screen'])


def skins(Es, th, big):
    """each season's own picture and paper, when a page holds more than one"""
    if len(Es) == 1: return paper(pic(Es[0]), th)
    at = '.ebg' if big else '.epc'
    return ''.join(paper(pic(E), th).replace('.R.evp', f'.R.sk{n}.evp') + (f'.sk{n} {at}{{background-image:url({url(pic(E)[0 if big else 1])})}}' if n else '') for n, E in enumerate(Es))


def board(Es, th=''):
    Es = shown(Es); E = Es[0]; A = parts(Es, th)
    head = '<div class="epc"></div><div class="tpp">' + EP.BACK + '<span class="gr1"></span></div>' + L.TABS + f'<div class="ent"><h2>{TITLE(Es)}</h2><span>{{{{left}}}}</span></div>' + A['prs']
    body = ''.join(when(f'p{i}', f'<div class="scp esh">{A[t]}</div>') for i, t in enumerate(A['tabs']))
    c = L.css('event_phone.css', th, EPIC=url(pic(E)[1]), ESNOW='') + open(os.path.join(L.HERE, 'event_pages.css'), encoding='utf-8').read().replace('F1', L.F1).replace('F2', L.F2)
    return css() + f'<style>{A["ic"]}{c}{skins(Es, th, False)}</style><div class="R {th or "lt"} fh phl evp evg{SKIN(Es)}">{head}{body}' + P.rest('', f'{E["key"]}_Phone', th) + '</div><!--SCRIPT-->' + P.FACEJS + A['js']


def desk(Es, th=''):
    import kit, p_pets3 as P3
    Es = shown(Es); E = Es[0]; A = parts(Es, th); read = lambda f: open(os.path.join(L.HERE, f), encoding='utf-8').read(); sc = lambda t: f'<div class="sc evq">{t}</div>'
    c = read('event_phone.css') + read('event_desk.css') + read('event_pages.css')
    for a, b in (('EPIC', url(pic(E)[1])), ('ESNOW', ''), ('EVB', url(pic(E)[0])), ('F1', L.F1), ('F2', L.F2)): c = c.replace(a, b)
    tabs = dict(A)
    if E['kind'] == 'hunt': tabs['today'] = '<div class="two"><div>' + A['two'][0] + '</div><div>' + A['two'][1].replace(' class="m"', '') + '</div></div>'
    body = (EP.HOME + f'<div class="evn"><h1>{TITLE(Es)}</h1><p>{{{{left}}}}</p></div><div class="lc">' + A['prs'] + '</div><section class="pn"><nav class="bar2 tb3">' + each('pages', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}">{{x.n}}</button>') + '</nav>'
            + ''.join(when(f'p{i}', sc(tabs[t])) for i, t in enumerate(A['tabs'])) + '</section>')
    new = P3.NEW.replace('FXS', '').replace('SHT', '1').replace('SKY', '#22404d')
    return css() + P3.OLD.replace('REEL', '') + f'<style>{kit.CSS}{new}{A["ic"]}{c}{skins(Es, th, True)}</style><div class="R {th or "lt"} evp evd evg{SKIN(Es)}" style="width:1440px;height:900px"><div class="ebg"></div>{body}</div><!--SCRIPT-->' + A['js']


EVENTS = events()
FACE_AT = '78% 30%'      # where the character stands in the phone picture, for a small thumbnail
REPEAT = K.repeats()      # the calendar's repeating events: name, icon, lane, first server day, every, how often, days
for E, *_ in EVENTS:      # an event page nothing leads to stops the build: give it a door in links.json
    assert any(p.get('phone') == E['key'] + '_Phone' and p.get('events') for p in links.D['pages'].values()), ('no door in links.json for', E['key'])
THEMES = (('', 'L', 'day'), ('dk', 'D', 'night'))
PHONE = [(f'{E[0]["key"]}_Phone_{s}.dc.html', f'{E[0]["name"]} · phone · {n} (new)', (lambda E=E, th=th: board(E, th)), 390, 844) for E in EVENTS for th, s, n in THEMES]
DESK = [(f'{E[0]["key"]}_Page_{s}.dc.html', f'{E[0]["name"]} · {n} (new)', (lambda E=E, th=th: desk(E, th)), 1440, 900) for E in EVENTS for th, s, n in THEMES]
