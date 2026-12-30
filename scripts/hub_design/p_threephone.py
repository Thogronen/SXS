"""You, Companions and Prayer on a phone (30 Dec). Each runs the desktop page's own code and data (p_life.py, p_people.py, p_pray.py) under a phone layout: you_phone.css, people_phone.css, pray_phone.css; shared parts in phonelist.py."""
import re
import p_life as Y, p_people as C, p_pray as R, phonelist as L, p_phonehome as P
from p_one import css
from p_relics3 import each, when

WF = when('wT', '<span>{{wF}}</span>'); X = '<button class="x" onClick="{{pkX}}" aria-label="Close">×</button>'
SOFT = lambda c: c.replace('.phl button{', ':where(.phl button){', 1).replace('.phl h2,.phl h3,.phl h4,.phl p{', ':where(.phl h2,.phl h3,.phl h4,.phl p){', 1)      # a page's own buttons keep their look


def you(th=''):
    h = Y.home(th, True); sty = ''.join(re.findall(r'<style>(.*?)</style>', h[:h.index('<!--SCRIPT-->')], re.S)); js = h[h.index('<!--SCRIPT-->') + 13:]
    s = h[h.index('<div class="wl">'):h.index('<div class="shw">')]
    m = s.index('<div class="mid">'); d = s.index('<div class="sid">'); wl, mid, sid = s[:s.rindex('<sc-if', 0, m)], s[m:d], s[d + 17:s.rindex('</div></sc-if>')]
    a = sid.index('<sc-if value="{{noSel}}">'); b = sid.index('<sc-for list="{{gcs}}"'); stat = sid[a + 25:b][:-8]; sid = sid[:a] + sid[b:]
    a = wl.index('<sc-if value="{{srvO}}">'); b = wl.index('<div class="youb">'); srp = wl[a:b].replace('<div class="srp">', '<section class="sht srp">').replace('</p></div></sc-if>', '</p></section></sc-if>'); wl = wl[:a] + wl[b:]
    assert 'sht srp' in srp and '</section>' in srp
    js = js.replace('class Component extends DCLogic {', 'class Page extends DCLogic {', 1).replace('Component.prototype', 'Page.prototype')
    for o, n in (('Gear_Forge_', 'Gear_Phone_'), ('Relics_Page_', 'Relics_CasePhone_'), ('Pets_Case_', 'Pets_Phone_'), ('Spell_Book_', 'Skills_Phone_')): js = js.replace(o, n)
    js += L.JS + """
// the phone: you with your gear and skills, then pets and relics, then the numbers. What you tap opens from the bottom
class Component extends Page {
  constructor(p) { super(p); Object.assign(this.state, { pg: 0, pan: false, sel: '', so: false }); }
  renderVals() {
    const V = super.renderVals(), s = this.state, im = x => ({ ...x, im: 'im ' + x.im }), F = V.fights.filter((_, i) => i !== 2).map((x, i) => ({ n: x.n, cls: s.f === [0, 1, 3][i] ? 'on' : x.cls === 'shut' ? 'shut' : '', go: x.go }));
    PHL(V, s, this, { isl: V.isls.map(im), cls: V.clss.map(im), views: [], open: s.sel || s.so, shut: { sel: '', so: false, open: '' },
      fights: [...F, ...V.events.map((x, i) => ({ n: x.n.replace('Crucible: ', ''), cls: s.f === 2 && s.ev === i ? 'on' : '', go: () => this.put({ f: 2, ev: i, open: '' }) }))] });
    V.pages = ['You', 'Pets and relics', 'Stats'].map((n, i) => ({ n, cls: s.pg === i ? 'on' : '', go: () => this.setState({ pg: i, sel: '', so: false }) })); [V.p0, V.p1, V.p2] = [0, 1, 2].map(i => s.pg === i);
    V.wT = true; V.canOwn = V.canEd = false; V.card = !!s.sel; V.wlc = V.whlc.replace('whl', 'whl pgy'); return V;
  }
}
"""
    c = SOFT(L.css('you_phone.css', th)); pick = L.PICK.replace('<h4>Rated</h4>' + L.TX('oR'), '')
    return (css() + f'<style>{sty}{c}</style><div class="R {th or "lt"} fh phl phy">{L.TOP}{L.TABS}' + when('p0', f'<div class="{{{{wlc}}}}">{wl}</div>') + when('p1', f'<div class="whl scp pgm">{mid}</div>') + when('p2', f'<div class="whl scp pgs2"><div class="sid">{stat}</div></div>')
            + f'{L.VEIL}{pick}{srp}' + when('card', f'<aside class="crd whl yus">{X}<div class="sid">{sid}</div></aside>') + P.rest('you', 'You_Phone', th) + '</div><!--SCRIPT-->' + P.FACEJS + js)


def people(th=''):
    h = C.board(th); sty = h[7:h.index('</style>')]; js = h[h.index('<!--SCRIPT-->') + 13:].replace('class Component extends DCLogic', 'class Page extends DCLogic', 1) + L.JS + """
// the phone: the wall of portraits, whom to raise, who gets which gift. A companion opens from the bottom
class Component extends Page {
  constructor(p) { super(p); Object.assign(this.state, { card: 0, pan: false }); }
  // wherever you tap a companion, their card opens over the page you are on
  setState(o, f) { if (o && typeof o === 'object' && 'pick' in o) { const { tab, ...r } = o; o = { ...r, card: 1 }; } return super.setState(o, f); }
  renderVals() {
    const V = super.renderVals(), s = this.state, ic = x => ({ n: x.n, im: x.i, cls: x.sel ? 'on' : '', go: x.go });
    PHL(V, s, this, { isl: V.isls.map(ic), cls: V.clss.map(ic), fights: [], views: [], open: s.card, shut: { card: 0 } });
    V.oB = V.bys.map(x => ({ n: x.n, c: x.c, go: x.go })); V.pages = ['Companions', 'Gifting order', 'Gifts'].map((n, i) => ({ n, cls: s.tab === i ? 'on' : '', go: () => super.setState({ tab: i, edit: 0, card: 0 }) })); [V.p0, V.p1, V.p2] = [0, 1, 2].map(i => s.tab === i);
    V.canOwn = V.p0 && !s.edit; V.owC = s.met ? 'own' : ''; V.owG = V.metgo; V.owP = String(!!s.met); V.canEd = V.p0; V.edC = s.edit ? 'dn' : ''; V.edT = s.edit ? 'Done' : 'Edit'; V.goEd = V.edgo; V.card = !!s.card; V.sum = !s.edit;
    V.groups = V.groups.map(g => ({ ...g, l: g.l.map(p => ({ ...p, ...(s.edit && { go: p.inc }), off: (p.off || '').split(' · ').join(String.fromCharCode(10)) })) })); V.steps = V.steps.map(o => ({ ...o, lk: !!o.lv, bt: o.has ? o.x : o.far })); V.hasE = !!V.els.v; return V;
  }
}
"""
    tile = '<div class="{{p.cls}}"><button class="cn" onClick="{{p.go}}" aria-label="{{p.n}}"><i class="{{p.pt}}"></i><i class="{{p.fr}}"></i></button><div class="{{p.pl}}"><q>{{p.n}}' + when('p.st', '<u class="stg"></u>') + '<b class="{{p.tv}}">{{p.t}}</b></q>' + when('p.no', '<span>{{p.off}}</span>') + '</div>' + when('p.ed', '<div class="es2"><button onClick="{{p.dec}}" aria-label="{{p.n}} down">' + L.MIN + '</button><input inputmode="numeric" value="{{p.l}}" onChange="{{p.typ}}" aria-label="Affinity of {{p.n}}"><button onClick="{{p.inc}}" aria-label="{{p.n}} up">' + L.PLUS + '</button></div>') + '</div>'
    est = '<em class="est">estimate</em>'; mini = lambda v: f'<span class="mn"><i class="{{{{{v}.pt}}}}"></i><i class="{{{{{v}.fr}}}}"></i></span>'
    tot = when('sum', f'<section class="tl3"><h3>What your companions give you {est}</h3><div class="t3 h"><span>{{{{fora}}}}</span><span>Now</span><span>After this island</span></div>' + each('all', 'a', '<div class="t3"><b>{{a.n}}</b><span>{{a.a}}</span><strong>{{a.b}}</strong></div>') + '</section>')
    wal = when('p0', '<div class="scp">' + each('groups', 'g', when('g.hd', '<div class="ih3"><b>{{g.n}}</b><span>{{g.c}}</span></div>') + '<div class="g3">' + each('g.l', 'p', tile) + '</div>') + tot + '</div>')
    order = when('p1', f'<div class="scp"><p class="ed3">Counted with free gifts only {est}</p><section class="tl3 od">' + each('steps', 'o', '<button class="st3" onClick="{{o.go}}"><em>{{o.i}}</em><span class="{{o.mn}}"><i class="{{o.pt}}"></i><i class="{{o.fr}}"></i></span><span class="so"><span class="s1"><b>{{o.n}}' + when('o.st', '<u class="stg"></u>') + '</b><span class="ab">' + when('o.a', '<small>Level</small> {{o.a}}') + '<i>{{o.ar}}</i>' + when('o.b', '<small>Level</small> <b>{{o.b}}</b>') + '</span></span>' + when('o.lk', '<small>{{o.lv}}</small>') + when('o.has', '<span class="gn">' + each('o.g', 'k', '<span>{{k.n}} <b>{{k.v}}</b></span>') + '</span>') + '<small class="pc">{{o.bt}}</small>' + when('o.has', '<span class="s1 cs"><span><i class="im" style="{{o.im}}"></i>{{o.c}} Affinity</span><strong>{{o.pw}} Power</strong></span>') + '</span></button>')
                 + when('hasE', '<div class="st3"><em></em><span></span><span class="so"><span class="s1"><b>Everyone else</b><span class="ab"><small>Level</small> <b>{{els.v}}</b></span></span></span></div>') + '</section></div>')
    gift = when('p2', '<div class="scp">' + each('gifts', 'g', '<section class="tl3 gf3"><h3>{{g.n}}</h3><div class="g6">' + each('g.six', 'x', '<i class="im" style="{{x.im}}" aria-label="{{x.t}}"></i>') + '</div><div class="v3"><span>+200</span><span>+1,000</span><span>+3,000</span></div>' + when('g.has', '<button class="to3" onClick="{{g.go}}">' + mini('g') + '<span><small>Give to</small><b>{{g.to}}</b><small class="{{g.wc}}">{{g.why}}</small></span></button>') + when('g.none', '<p class="kp">Keep them for now</p>')
                + when('g.hr', '<div class="al3"><small>Also likes these gifts</small>' + each('g.rest', 'r', '<button onClick="{{r.go}}" aria-label="{{r.n}}">' + mini('r') + '<b>{{r.n}}</b></button>') + '</div>') + '</section>') + '</div>')
    card = when('card', f'<aside class="crd pcr">{X}<div class="c1"><span class="{{{{cmn}}}}"><i class="{{{{cpt}}}}"></i><i class="{{{{cfr}}}}"></i></span><div><h2>{{{{name}}}}' + when('st', '<u class="stg"></u>') + '<b class="{{tv}}">{{t}}</b></h2><p><i class="im" style="{{gim}}"></i>{{likes}}</p><p class="goal">{{goal}} ' + when('est', est) + '</p></div></div><div class="pbd">'
                + when('met', '<div class="lv3"><b>Affinity</b><span class="stp"><button onClick="{{dec}}" aria-label="Affinity down">' + L.MIN + '</button><input inputmode="numeric" value="{{l}}" onChange="{{typ}}" aria-label="Affinity level"><button onClick="{{inc}}" aria-label="Affinity up">' + L.PLUS + '</button></span>' + when('room', '<label><input inputmode="numeric" value="{{xv}}" onChange="{{xtyp}}" aria-label="Affinity in this level"><em>{{xfull}}</em></label>') + '</div>')
                + when('un', '<div class="lv3"><b>{{jl}}</b><span class="jr">' + each('jn', 'j', '<button class="{{j.c}}" onClick="{{j.go}}" aria-label="{{j.t}}"><i class="im" style="{{j.im}}"></i></button>') + '</span></div>')
                + '<div class="pr"><u><i style="{{bar}}"></i></u><div><span>{{say}}</span><button class="{{undo}}" onClick="{{ungo}}">Undo</button></div></div>'
                + when('met', '<small class="gvt">Gave a gift or did a commission</small><div class="gv4">' + each('gives', 'g', '<button onClick="{{g.go}}" aria-label="{{g.t}}"><i class="im" style="{{g.im}}"></i><b>{{g.v}}</b></button>') + '</div>') + when('un', '<p class="hw3">{{how}}</p>')
                + '<div class="tbx"><div class="tr th"><span>Level</span><span>ATK</span><span>HP</span><span>DEF</span><span>SPD</span><span>Reward</span></div>' + when('met', '<div class="tr nw"><span>Now</span>' + each('now.g', 'c', '<span class="up">{{c.v}}</span>') + '<span class="nwr">' + each('now.a', 'q', '<i>{{q.v}}</i>') + '</span></div>')
                + each('rows', 'r', '<div class="{{r.c}}"><span>{{r.l}}</span>' + each('r.g', 'c', '<span class="up">{{c.v}}</span>') + '<span class="rwd"><span class="{{r.rc}}">' + each('r.a', 'q', '<i>{{q.v}}</i>') + '</span>' + when('r.it', '<i class="im" style="{{r.im}}"></i>') + '</span></div>') + '</div></div></aside>')
    pick = when('pick', '<section class="sht pks"><h4>Island</h4>' + L.IC('oI') + '<h4>Class</h4>' + L.IC('oC') + '<h4>Order</h4>' + L.TX('oB') + '</section>')
    return css() + f'<style>{sty}{SOFT(L.css("people_phone.css", th))}</style><div class="gal phl ppl fh{" n dk" if th else ""}"><div class="lit"></div>{L.TOP.replace(WF, "")}{L.TABS}{wal}{order}{gift}{L.VEIL}{pick}{card}{P.rest("", "Companions_Phone", th)}</div><!--SCRIPT-->' + P.FACEJS + js


def pray(th=''):
    h = R.board(th); sty = h[7:h.index('</style>')]; js = h[h.index('<!--SCRIPT-->') + 13:]
    def sub(a, b, k=1): nonlocal js; assert js.count(a) == k, (a, js.count(a)); js = js.replace(a, b)
    sub('class Component extends DCLogic', 'class Page extends DCLogic'); sub('const s = Math.max(H * .92 / 900, W * .72 / 1440), ox = W / 2 - 508 * s, oy = 150 - 212 * s,', 'const s = Math.max(W * 1.02 / 565, H / 1310), ox = W / 2 - 508 * s, oy = Math.min(0, 122 - 212 * s),')
    sub("'beam', 508, 560.5, 761,", "'beam', 508, 500, 960,"); sub('(W - 90) / C', '(W - 22) / C'); sub("if (W > 860) x.fillText(SK[g.id][1], X, Y + z * .5 + 32);", "x.fillText(SK[g.id][1], X, Y + z * .5 + 26, 116);"); sub('return { n: q.k[s.i], sel: on,', "return { n: q.k[s.i], sel: on, im: 'im pem pe' + q.e[s.i],")
    js += L.JS + """
// the phone: the statue fills the screen, what you got opens from the bottom
class Component extends Page {
  renderVals() {
    const V = super.renderVals(), s = this.state; PHL(V, s, this, { isl: V.isl.map(x => ({ ...x, cls: x.c })), cls: V.cls.map(x => ({ ...x, cls: x.c })), fights: [], views: [], open: s.haul, shut: { haul: false } });
    V.pages = V.kinds.map(x => ({ n: x.n, cls: x.c, go: x.go })); V.canOwn = V.canEd = false; V.quiet = !s.busy && !s.res; return V;
  }
}
"""
    cols, rows = R.COLS, int(re.search(r'SH = (\d+)', js)[1]); n0 = min(int(x) for x in re.findall(r'"e":\[(\d+)', js)); pe = ''.join(f'.pe{i}{{background-position:{i % cols * 100 / (cols - 1):.3f}% {i // cols * 100 / (rows - 1):.3f}%}}' for i in range(n0, n0 + 40) if i // cols < rows)
    top = L.TOP.replace(WF, '').replace('<span class="gr1"></span>', '<span class="gr1"></span><button onClick="{{open}}">{{rn}}</button>')
    pick = when('pick', '<section class="sht pks"><h4>Island</h4>' + L.IC('oI') + '<h4>Class</h4>' + L.IC('oC') + '</section>')
    haul = when('haul', '<section class="crd hw2">' + X + '<h2>{{hh}}</h2><div class="hl2">' + each('rows', 'x', '<div class="hr2"><div class="hh2"><b style="{{x.st}}">{{x.n}}</b><span>{{x.o}}</span><strong>{{x.c}}</strong></div>' + when('x.w', '<p>{{x.say}}</p>') + '<div class="hg2">' + each('x.L', 'y', '<span class="{{y.c}}"><i style="{{y.st}}"></i><u>{{y.g}}</u><em>{{y.t}}</em></span>') + '</div></div>') + '</div><div class="hf2"><span>A Rare or better at least every 10 prayers, an Epic every 30, a Legendary every 70.</span>' + when('has', '<button onClick="{{again}}">Start over</button>') + '</div></section>')
    body = ('<canvas ref="{{scene}}" onClick="{{tap}}" aria-label="The Goddess Statue"></canvas>' + when('quiet', top + L.TABS) + when('one', '<div class="pon"><div class="pa"><b>{{r.n}}</b><em style="{{r.c}}">{{r.k}}</em></div><div class="pb"><span>{{r.t}}</span><p>{{r.d}}</p></div></div>')
            + '<div class="{{wrap}}">' + each('btns', 'x', '<button class="{{x.c}}" onClick="{{x.go}}"><i class="{{x.im}}"></i>{{x.n}}</button>') + '</div>')
    return css() + f'<style>{sty}{pe}{SOFT(L.css("pray_phone.css", th))}</style><div class="pry phl ppy fh{" n dk" if th else ""}">{body}{L.VEIL}{pick}{haul}{P.rest("", "Prayer_Phone", th)}</div><!--SCRIPT-->' + P.FACEJS + js


BOARDS = [(f'{b}_{s}.dc.html', f'{t} · phone · {n}', (lambda th=th, fn=fn: fn(th)), 390, 844) for b, t, fn in (('You_Phone', 'You', you), ('Companions_Phone', 'Companions', people), ('Prayer_Phone', 'Prayer', pray)) for th, s, n in (('', 'L', 'day'), ('dk', 'D', 'night'))]
