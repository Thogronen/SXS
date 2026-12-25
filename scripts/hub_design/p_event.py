"""Event page, the template for every event: when it runs, what to do, the boss with your setup, and a shop where you plan your list.
First one: Starfrost Fete (activity 209). Quests TbActivityTaskInfo/TbTaskInfo, sign-in TbActivitySignDaysInfo, shop 508, boss TbActivityDomainBossInfo, party limit TbActivityAwardLimitInfo (750 Crests, 1,500 from its 8th day).
Art from the APK (data/icons/events/209). What you have and what is ticked are examples."""
import released
import json, sqlite3
from p_one import *
import p_setup as SU, p_pets3 as P3, kit

GOODS = [  # in priority order: name, item, price, how many, what it gives. Power first, by average Dawnium value per Crest (facts EV209b), then looks
    ('Starfrost Gift Card', 3007, 160, 5, 'Stellatie, Auroral Badges or Dawnium'), ('Wheel Ticket', 23, 100, 10, 'Companion gifts and Auroral Badges'), ('Mystery Coin', 24, 120, 10, 'Realm tools, gifts and a small chance at a Visage'),
    ('Reindeer Jingles', 36326, 600, 1, 'Main hand Visage'), ('Starwish Pine', 36226, 600, 1, 'Main hand Visage'), ('Redberry Shield', 36426, 600, 1, 'Off-Hand Visage'),
    ('Cozy Knits', 36526, 600, 1, 'Off-Hand Visage'), ('Wrapped Wonder', 36626, 600, 1, 'Off-Hand Visage'), ('Frosted Gingerbread', 36726, 600, 1, 'Off-Hand Visage'),
    ('Heart Shell', 3008, 200, 3, 'Fireworks'), ('Spiral Shell', 3009, 200, 3, 'Fireworks'), ('Rainbow Shell', 3010, 200, 3, 'Fireworks'), ('1,000 Rolla', 1, 20, 999, 'For what is left over')]
# text, Crests, first day it can be done (0 = from the start)
DAILY = [('Log in', 20, 0), ('Buy 6 things at the Vendor Booth', 20, 0), ('Pray once at the Goddess Statue', 20, 0), ('Draw once at the Gacha', 20, 0), ('Summon a pet once', 20, 0), ('Open a Wonder Box', 40, 7)]
ONCE = [('Reach the top 4 in Savage Epoch', 250, 0), ('Reach the top 4 twice', 330, 0), ('Guess right 10 times in Savage Epoch', 300, 0), ('Play Savage Epoch 4 times', 1000, 0), ('Join Starfrost Bash 14 times', 700, 7)]


def facts():
    con = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)
    sign = [(next(iter(json.loads(r).items()))) for _, r in con.execute('select Days,Rewards from TbActivitySignDaysInfo where Id=209 order by Days')]
    nm = lambda i: con.execute('select name from items where id=?', (int(i),)).fetchone()[0]
    return dict(goods=GOODS, daily=DAILY, once=ONCE, sign=[[int(i), n, nm(i)] for i, n in sign])


def images(sign):
    return SU.images() + ''.join(f'.i{i}{{background-image:url({trim(f"items/{i}")})}}' for i in {g[1] for g in GOODS} | {x[0] for x in sign})


STYLE = """
.ebg{position:absolute;inset:0;background:url(EVB) 0 0/cover}.dk .ebg{filter:brightness(.62) saturate(.9)}
.evn{position:absolute;left:44px;top:400px;width:400px;color:#fff;text-shadow:0 2px 10px rgba(40,20,40,.65),0 1px 3px rgba(40,20,40,.7)}.evn h1{margin:0;font:900 44px/52px F1}.evn p{margin:4px 0 0;font:700 19px/26px F2}
.lc{position:absolute;left:44px;width:392px;background:var(--panel);border-radius:16px;box-shadow:0 10px 30px rgba(20,12,30,.32);padding:18px 22px 20px}
.lc h3{margin:0 0 10px;font:800 17px/24px F1}.tml{display:grid;grid-template-columns:18px 96px 1fr;gap:0 10px;font:600 15px/20px F2}.tml i{position:relative;width:12px;height:12px;border-radius:50%;margin:4px 0 0 3px;background:var(--line)}.tml i.dn{background:var(--ink)}.tml i:not(.z):after{content:'';position:absolute;left:5px;top:14px;width:2px;height:34px;background:var(--line)}.tml b{font:700 15px/20px F2}.tml span{color:var(--muted);padding-bottom:28px}.tml .e{padding-bottom:0}
.crs{display:flex;align-items:center;gap:12px}.crs .im{width:44px;height:44px;flex:none}.crs div{flex:1}.crs b{display:block;font:800 15.5px/20px F1}.crs p{margin:1px 0 0;font:600 14.5px/19px F2;color:var(--muted)}.crs .nf{width:84px;height:38px;font-size:18px}
.sc.evq{padding:20px 28px 26px}.two{display:grid;grid-template-columns:1fr 1fr;gap:36px}.sc.evq h3{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px}.sc.evq h3 span{font:600 14.5px/20px F2;color:var(--muted)}
.tk{display:grid;grid-template-columns:26px 1fr auto;align-items:center;gap:10px;width:100%;min-height:46px;border-top:1px solid var(--line);font:600 15.5px/20px F2;color:var(--ink);text-align:left}.tk:first-of-type{border:0}.tk .bx{width:22px;height:22px;border-radius:7px;box-shadow:inset 0 0 0 2px var(--nob);transition:background-color .15s}.tk:hover .bx{background:var(--seg)}.tk.on .bx,.tk.on:hover .bx{background:var(--pk) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23e4e793' stroke-width='3.6' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5.5 12.5l4.500 4.500 9-10'/%3E%3C/svg%3E") 50% 50%/17px no-repeat;box-shadow:none}.tk.on{color:var(--muted)}
.tk em{display:flex;align-items:center;gap:5px;font:800 14.5px/20px F1;font-style:normal}.tk em .im{width:23px;height:23px}.tk.wt{color:var(--muted);cursor:default}.tk.wt .bx,.tk.wt:hover .bx{background:none;box-shadow:none}.tk.wt .bx:after{content:'';display:block;width:16px;height:16px;margin:3px;background:var(--muted);-webkit-mask:LCK 50% 50%/contain no-repeat;mask:LCK 50% 50%/contain no-repeat}.tk small{display:block;font:600 13.5px/17px F2;color:var(--muted)}
.sg2{display:grid;grid-template-columns:repeat(8,1fr);gap:8px;margin-top:10px}.sg2 div{position:relative;border-radius:10px;background:var(--kcard);padding:7px 4px 8px;text-align:center;font:600 13px/16px F2;color:var(--muted)}.sg2 .im{display:block;width:44px;height:44px;margin:0 auto 3px}.sg2 .got .im{opacity:.35}.sg2 .now{box-shadow:0 0 0 2.5px var(--ink);color:var(--ink)}.sg2 em{position:absolute;right:5px;top:5px;font:800 12px/15px F1;font-style:normal;color:var(--ink)}
.bss{display:grid;grid-template-columns:200px 1fr;gap:26px;align-items:center}.bsp{height:190px;border-radius:14px;background:linear-gradient(160deg,#22334d,#48699c);display:grid;place-items:center}.bsp .im{width:164px;height:164px}.bss h2{margin:0;font:900 27px/34px F1}.bss p{margin:3px 0 0;font:600 15.5px/21px F2;color:var(--muted)}.bss p.ink{color:var(--ink);margin-top:10px}
.rws{display:flex;gap:44px;margin-top:20px;padding:16px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.rws b{display:block;font:700 15px/20px F2;margin-bottom:7px}.rws div div{display:flex;gap:16px;font:800 15px/30px F1}.rws span{display:flex;align-items:center;gap:6px}.rws .im{width:30px;height:30px}
.wrn{display:flex;align-items:center;justify-content:space-between;margin-top:20px}.wrn h3{margin:0!important}.run{display:grid;grid-template-columns:repeat(4,1fr);gap:10px 12px;margin-top:10px}.run div{display:flex;align-items:center;gap:10px;background:var(--kcard);border-radius:10px;padding:6px 10px;font:700 14.5px/18px F2;min-width:0}.run .im{width:42px;height:42px}.sc.evq h4{margin:14px 0 0;font:600 14px/18px F2;color:var(--muted)}
.lvs{display:grid;grid-template-columns:repeat(14,1fr);gap:8px;margin-top:10px}.lvs button{height:48px;border-radius:10px;background:var(--kcard);color:var(--ink);font:800 16px/48px F1;transition:background-color .2s}.lvs button:hover{background:var(--seg)}.lvs .on,.lvs .on:hover{background:var(--pk);color:#e4e793}.lvs .no,.lvs .no:hover{background:var(--kno);color:var(--muted);opacity:.6;cursor:default}.big1{display:block;margin:28px auto 0;width:300px;height:50px;border-radius:12px;background:var(--pk);color:#e4e793;font:800 16.5px/50px F1;transition:filter .2s}.big1:hover{filter:brightness(1.25)}
.gd{position:relative}.gd .nr{position:absolute;left:8px;top:6px;font:800 13px/18px F1;color:var(--muted)}
.sbar{flex:none;display:flex;align-items:center;gap:26px;padding:14px 28px;background:var(--flt);border-bottom:1px solid var(--line);font:600 14.5px/19px F2;color:var(--muted)}.sbar b{display:flex;align-items:center;gap:6px;font:800 20px/26px F1;color:var(--ink)}.sbar b .im{width:26px;height:26px}.sbar .bad b{color:var(--bad)}.sbar .rr{margin-left:auto;display:flex;gap:10px}.sbar .rr button{height:38px;padding:0 16px;border-radius:10px;background:var(--seg);color:var(--ink);font:700 14.5px/38px F2}.sbar .rr .pri{background:var(--pk);color:#e4e793}.sbar .rr button:hover{filter:brightness(1.12)}
.shp{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.gd{display:grid;grid-template-columns:52px 1fr;gap:0 12px;background:var(--kno);border-radius:11px;padding:12px 14px 11px}.gd.in{background:var(--kcard);box-shadow:var(--ksh)}.gd>.im{width:52px;height:52px;align-self:center}.gd b{font:800 15px/19px F1}.gd p{margin:2px 0 0;font:600 13.5px/17px F2;color:var(--muted);min-height:34px}.gd .ft{grid-column:1/3;display:flex;align-items:center;gap:7px;border-top:1px solid var(--line);margin-top:9px;padding-top:9px;font:800 14.5px/30px F1}.gd .ft .im{width:22px;height:22px}.gd .ft em{margin-left:auto;font-style:normal!important;font:600 14px/30px F2;color:var(--muted);min-width:44px;text-align:center}.gd .stp{width:30px;height:30px}.gd .stp.no{opacity:.35;pointer-events:none}
.sc.evq{color:var(--ink)}.tk span,.lc b span,.gd b span,.sbar b span,.run div span{font:inherit!important;color:inherit}
""".replace('LCK', '''url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M7.500 11V8a4.500 4.500 0 0 1 9 0v3' fill='none' stroke='%23000' stroke-width='2.600'/%3E%3Crect x='4.500' y='10.500' width='15' height='11' rx='2.500'/%3E%3C/svg%3E")''').replace('F1', "'M PLUS Rounded 1c'").replace('F2', "'Asap Condensed'")

PM = lambda d: f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round"><path d="{d}"/></svg>'
CR = '<i class="im i3006"></i>'
TK = lambda lst: f'<sc-for list="{{{{{lst}}}}}" as="t"><button class="{{{{t.cls}}}}" onClick="{{{{t.go}}}}"><i class="bx"></i><span>{{{{t.n}}}}<sc-if value="{{{{t.wait}}}}"><small>{{{{t.w}}}}</small></sc-if></span><em>{CR}{{{{t.v}}}}</em></button></sc-for>'
RW = lambda t, a, b, c: f'<div><b>{t}</b><div><span>{CR}{a}</span><span><i class="im i3007"></i>{b}</span><span><i class="im i23"></i>{c}</span></div></div>'

BODY = f"""
<nav class="tools"><div class="tl"><a class="find" href="#" aria-label="Back to the home"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11.5 12 4.5l8 7"></path><path d="M6.5 10.5V19h11v-8.5"></path></svg></a><em>Home</em></div></nav>
<div class="evn"><h1>Starfrost Fete</h1><p>{{{{left}}}}</p></div>
<section class="lc" style="bottom:168px"><h3>Dates</h3><div class="tml"><i class="dn"></i><b>18 December</b><span>Quests, sign-in and shop</span><i class="{{{{mid}}}}"></i><b>25 December</b><span>Gold Mimic and Starfrost Bash</span><i class="z"></i><b>8 January</b><span class="e">It ends, and unused Crests and Gift Cards are lost</span></div></section>
<section class="lc" style="bottom:44px"><div class="crs">{CR}<div><b>Your Crests</b><p>{{{{earn}}}} more to earn, plus boss levels</p></div><input class="nf" inputmode="numeric" value="{{{{have}}}}" onChange="{{{{setHave}}}}" aria-label="Your Starfrost Crests"></div></section>
<section class="pn"><nav class="bar2 tb3"><button class="{{{{tab0}}}}" onClick="{{{{go0}}}}">To do</button><button class="{{{{tab1}}}}" onClick="{{{{go1}}}}">Boss</button><button class="{{{{tab2}}}}" onClick="{{{{go2}}}}">Shop</button></nav>
<sc-if value="{{{{isTodo}}}}"><div class="sc evq"><div class="two"><div><h3>Today<span>{{{{dSum}}}}</span></h3>{TK('daily')}</div><div><h3>Before 8 January<span>{{{{oSum}}}}</span></h3>{TK('once')}</div></div>
<h3 style="margin-top:22px">Sign in<span>Day {{{{day}}}}</span></h3><div class="sg2"><sc-for list="{{{{sign}}}}" as="g"><div class="{{{{g.cls}}}}" title="{{{{g.n}}}}"><i class="im {{{{g.im}}}}"></i>{{{{g.d}}}}<em>{{{{g.c}}}}</em></div></sc-for></div></div></sc-if>
<sc-if value="{{{{isBoss}}}}"><div class="sc evq"><div class="bss"><div class="bsp"><i class="im m3651"></i></div><div><h2>Gold Mimic</h2><p>{{{{bossW}}}}</p><p class="ink">You have 10 rounds. It only does physical damage and has no weak element, so bring your strongest hits.</p></div></div>
<div class="rws">{RW('For a fight, once a day', 50, 1, 1)}{RW('For each of its 14 levels, once', 100, 1, 1)}</div>
<h3 style="margin-top:22px">Levels beaten<span>{{{{lvT}}}}</span></h3><div class="lvs"><sc-for list="{{{{levels}}}}" as="l"><button class="{{{{l.cls}}}}" onClick="{{{{l.go}}}}">{{{{l.n}}}}</button></sc-for></div>
<button class="big1">Set up for this fight</button></div></sc-if>
<sc-if value="{{{{isShop}}}}"><div class="sbar"><div>Your list<b>{CR}{{{{cost}}}}</b></div><div>If you do it all<b>{CR}{{{{can}}}}</b></div><div class="{{{{rCls}}}}">{{{{rT}}}}<b>{CR}{{{{rest}}}}</b></div><div class="rr"><button onClick="{{{{none}}}}">Clear</button><button class="pri" onClick="{{{{fill}}}}">Fill my list</button></div></div>
<div class="sc evq"><div class="shp"><sc-for list="{{{{goods}}}}" as="g"><div class="{{{{g.cls}}}}"><i class="nr">{{{{g.r}}}}</i><i class="im {{{{g.im}}}}"></i><div><b>{{{{g.n}}}}</b><p>{{{{g.w}}}}</p></div><div class="ft">{CR}{{{{g.p}}}}<em>{{{{g.k}}}}</em><button class="{{{{g.dn}}}}" onClick="{{{{g.less}}}}" aria-label="One less">{PM('M5 12h14')}</button><button class="{{{{g.up}}}}" onClick="{{{{g.more}}}}" aria-label="One more">{PM('M5 12h14M12 5v14')}</button></div></div></sc-for></div></div></sc-if>
</section>"""

LOGIC = """
const D = @DATA;
@DAYS
const N = n => String(Math.round(n)).replace(/\\B(?=(\\d{3})+$)/g, ',');
class Component extends DCLogic {
  constructor(p) { super(p); this.state = { tab: 0, have: 420, day: { 0: 1, 1: 1 }, once: {}, list: { 0: 5, 1: 10 }, lv: 0 }; }
  // everything you can still earn: quests, one boss fight a day and the party. Boss levels come on top
  earn() { const s = this.state, late = 21 - Math.max(7, EDAY), d = D.daily.reduce((a, q, i) => a + q[1] * (q[2] ? late : LEFT) - (s.day[i] ? q[1] : 0), 0), o = D.once.reduce((a, q, i) => a + (s.once[i] ? 0 : q[1]), 0); return d + o + 50 * late + 1500; }
  // ticking a quest moves its Crests from "to earn" to "yours"
  tick(k, i, v) { const s = this.state, m = { ...s[k] }; m[i] = m[i] ? 0 : 1; this.setState({ [k]: m, have: Math.max(0, +s.have + (m[i] ? v : -v)) }); }
  renderVals() {
    const s = this.state, earn = this.earn(), can = +s.have + earn, cost = D.goods.reduce((a, g, i) => a + g[2] * (s.list[i] || 0), 0), rest = can - cost, R = D.goods.length - 1;
    const quests = (L, k) => L.map((q, i) => { const wait = EDAY < q[2]; return { n: q[0], v: N(q[1]), wait, w: wait ? 'Opens ' + inDays(q[2] - EDAY) : '', cls: 'tk' + (wait ? ' wt' : s[k][i] ? ' on' : ''), go: wait ? () => {} : () => this.tick(k, i, q[1]) }; });
    const open = D.daily.filter(q => EDAY >= q[2]), sum = (L, k) => L.reduce((a, q, i) => a + (s[k][i] ? q[1] : 0), 0), put = (i, v) => this.setState({ list: { ...s.list, [i]: Math.max(0, Math.min(D.goods[i][3], v)) } });
    // best buys first, as far as your Crests go; what is left becomes Rolla
    const best = () => { let left = can; const L = {}; D.goods.forEach((g, i) => { if (g[4] === 'Fireworks') return; const k = Math.min(g[3], Math.floor(left / g[2])); if (k) { L[i] = k; left -= k * g[2]; } }); this.setState({ list: L }); };
    const tab = n => () => this.setState({ tab: n });
    return { left: LEFTS[0].toUpperCase() + LEFTS.slice(1), mid: EDAY >= 7 ? 'dn' : '', earn: N(earn), have: String(s.have), setHave: e => this.setState({ have: Math.min(99999, +String(e.target.value).replace(/\\D/g, '')) }),
      tab0: s.tab === 0 ? 'on' : '', tab1: s.tab === 1 ? 'on' : '', tab2: s.tab === 2 ? 'on' : '', go0: tab(0), go1: tab(1), go2: tab(2), isTodo: s.tab === 0, isBoss: s.tab === 1, isShop: s.tab === 2,
      daily: quests(D.daily, 'day'), once: quests(D.once, 'once'), dSum: sum(D.daily, 'day') + ' of ' + open.reduce((a, q) => a + q[1], 0) + ' today', oSum: N(sum(D.once, 'once')) + ' of ' + N(D.once.reduce((a, q) => a + q[1], 0)),
      day: EDAY + 1, sign: D.sign.map((g, i) => ({ im: 'i' + g[0], n: g[2], c: g[1] > 1 ? '×' + g[1] : '', d: i < EDAY ? 'Got it' : i === EDAY ? 'Today' : 'Day ' + (i + 1), cls: i < EDAY ? 'got' : i === EDAY ? 'now' : '' })),
      bossW: EDAY < 7 ? 'Opens on 25 December, ' + inDays(7 - EDAY) : 'Open until 8 January',
      lvT: EDAY < 7 ? 'Opens ' + inDays(7 - EDAY) : s.lv + ' of 14', levels: Array.from({ length: 14 }, (_, i) => ({ n: String(i + 1), cls: EDAY < 7 ? 'no' : i < s.lv ? 'on' : '', go: EDAY < 7 ? () => {} : () => { const v = i + 1 === s.lv ? i : i + 1; this.setState({ lv: v, have: Math.max(0, +s.have + 100 * (v - s.lv)) }); } })),
      cost: N(cost), can: N(can), rT: rest < 0 ? 'You are short' : 'Left over', rest: N(Math.abs(rest)), rCls: rest < 0 ? 'bad' : '', none: () => this.setState({ list: {} }), fill: best,
      goods: D.goods.map((g, i) => { const k = s.list[i] || 0, endless = i === R; return { r: i < 3 ? String(i + 1) : '', n: g[0], w: g[4], im: 'i' + g[1], p: N(g[2]), k: endless ? N(k) : k + ' of ' + g[3], cls: 'gd' + (k ? ' in' : ''), dn: 'stp' + (k ? '' : ' no'), up: 'stp' + (k < g[3] ? '' : ' no'), less: () => put(i, k - 1), more: () => put(i, k + 1) }; }) };
  }
}
"""


def page(theme=''):
    F = facts(); new = P3.NEW.replace('FXS', '').replace('SHT', '1').replace('SKY', '#2a2030')
    return css() + P3.OLD.replace('REEL', '') + f'<style>{kit.CSS}{new}{STYLE.replace("EVB", url("event_209_bg.jpg"))}{images(F["sign"])}</style>' + (
        f'<div class="R {theme or "lt"}" style="width:1440px;height:900px"><div class="ebg"></div>{BODY}</div>') + '<!--SCRIPT-->' + LOGIC.replace('@DAYS', SU.DAYS).replace('@DATA', json.dumps(F, ensure_ascii=False, separators=(',', ':')))


ROWS = [('Event page', [(f'Event_Page_{s}.dc.html', f'Event page · {t}', (lambda th=th: page(th)), 1440, 900) for s, t, th in (('L', 'day', L), ('D', 'night', D))])]
