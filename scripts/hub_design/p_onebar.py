"""The top of the Relics page. B (chosen): tabs plus one slim row where every island and class stays visible as an icon. A (not used): one bar, every filter is a button that opens.
Both are always dark, keep Owned only and Edit relics at the right end, and give the height they save to the relics. Everything else is p_vault."""
import p_vault as V
from p_relics3 import HOME, each, when
from p_cabinet import DOWN, F1, F2
import own
from bar import SHUT, TABS, CHIP, LINE, RATED, bar

JS = """
const RKEEP = () => { try { return JSON.parse(localStorage.getItem('sxs.income')) || {}; } catch { return {}; } };
class Component extends Vault {
  constructor(p) { super(p); this.state = { ...this.state, menu: '', edit: false, @START }; this.was = {};
    // stars of the income relics are shared with the Cart, the Bed and Today; coming from there, that relic is already open
    const kept = RKEEP(), own = { ...this.state.own }; Object.keys(kept).forEach(x => { if (kept[x] == null) delete own[x]; else own[x] = kept[x]; }); this.state.own = own;
    const q = +(/relic=(\\d+)/.exec(location.hash) || [])[1]; if (P[q]) Object.assign(this.state, { at: q, rel: q, el: P[q].e, mine: own[q] != null, pg: 0 }); }
  setOwn(x, v) { super.setOwn(x, v); if (P[x].ob) try { localStorage.setItem('sxs.income', JSON.stringify({ ...RKEEP(), [x]: v })); } catch {} }
  // it stays at its own place in the order; the case scrolls to it once
  best(l) { const o = super.best(l), i = this.jump ? o.indexOf(this.state.at) : -1; if (i >= 0) this.cap = Math.max(this.cap, i + 25); return o; }
  componentDidMount() { if (super.componentDidMount) super.componentDidMount(); if (this.state.at) { this.jump = 1; this.forceUpdate(); setTimeout(() => { const b = this.box, e = b && b.querySelector('.lit'); if (e) b.scrollTop += e.getBoundingClientRect().top - b.getBoundingClientRect().top - (b.clientHeight - e.offsetHeight) / 2; this.jump = 0; }, 60); } }
  tap(q, e) { const s = this.state, b = e.currentTarget, r = b.getBoundingClientRect(), y = (e.clientY - r.top) / r.height, k = Math.ceil(((e.clientX - r.left) / r.width * b.offsetWidth - b.offsetWidth / 2) / 19 + 3), o = s.own[q];
    if (o != null && y > .7 && k > 0 && k < 7) return this.setOwn(q, k === o ? k - 1 : k); if (o == null) this.setOwn(q, this.was[q] || 0); else { this.was[q] = o; this.setOwn(q, null); } }
  renderVals() {
    const V = super.renderVals(), s = this.state, set = o => () => this.setState(o), m = k => () => this.setState({ menu: s.menu === k ? '' : k, drop: false }), shut = g => () => { this.setState({ menu: '' }); g(); };
    V.isl.forEach((x, i) => { x.lv = 'Level ' + D.isl[i].rl; x.go = shut(x.go); }); V.classes = V.classes.filter(x => x.n); V.classes.forEach(x => { x.go = shut(x.go); }); V.evs.forEach(x => { x.go = shut(x.go); }); V.views.forEach(x => { x.go = shut(x.go); });
    V.cI = V.isl.find(x => x.sel); V.cC = V.classes.find(x => x.sel) || V.classes[0]; V.cF = s.f === 0 ? 'Bosses' : s.f === 1 ? 'Map' : s.f === ARENA ? 'Arena' : V.evN; V.cR = V.views[s.view].n;
    V.main = [['Bosses', V.goF0, V.f0], ['Map', V.goF1, V.f1], ['Arena', V.goF3, V.f3]].map(([n, g, cls]) => ({ n, cls, go: cls.includes('shut') ? NOP : shut(g) }));
    ['I', 'C', 'F', 'R'].forEach(k => { V['m' + k] = s.menu === k; V['go' + k] = m(k); V['k' + k] = 'vch' + (s.menu === k ? ' vup' : ''); }); V.mAny = !!s.menu; V.mShut = set({ menu: '' });
    V.edit = !!s.edit; V.edCls = 'ved' + (s.edit ? ' on' : ''); V.edN = s.edit ? 'Done' : 'Edit relics'; V.goEd = () => { this.cap = 40; if (this.box) this.box.scrollTop = 0; this.setState(s.edit ? { edit: false, mine: s.kept } : { edit: true, kept: s.mine, mine: false, rel: null, pv: null, menu: '', drop: false, pg: s.pg === 2 ? 0 : s.pg }); };
    if (s.edit) { V.mineCls = 'otg vno2'; V.flipMine = NOP; V.pages[2].go = set({ pg: 2, edit: false, mine: s.kept, rel: null, pv: null });
      const ed = x => { const a = / r(\\\\d+)/.exec(x.im); if (!a) return x; const q = +a[1], o = s.own[q]; return { ...x, cls: x.cls + ' ved2', go: e => this.tap(q, e), st: o == null ? [] : [1, 2, 3, 4, 5, 6].map(k => ({ cls: 'rsx' + (k === 6 ? ' p6' : '') + ((k === 6 ? o === 6 : k <= o) ? '' : ' voff') })) }; };
      V.niches = V.niches.map(ed); V.sets7.forEach(r => { r.items = r.items.map(ed); }); }
    return V;
  }
}
"""
MINE = when('casep', '<button class="{{mineCls}}" onClick="{{flipMine}}" aria-pressed="{{minePr}}"><i></i>Owned only</button>') + '<button class="{{edCls}}" onClick="{{goEd}}">{{edN}}</button>'
BAGS = '<div class="vb5">' + each('bags', 'x', '<div class="{{x.cls}}"><button class="vbb" onClick="{{x.go}}" title="{{x.n}}" aria-label="{{x.n}}"><i class="{{x.im}}"></i></button><input inputmode="numeric" value="{{x.v}}" onChange="{{x.set}}" onFocus="{{x.go}}" aria-label="{{x.n}}"></div>') + '</div>'
TILE = lambda l, sm='': each(l, 'x', '<button class="{{x.cls}}" onClick="{{x.go}}"><i class="{{x.im}}"></i><b>{{x.n}}</b>' + sm + '</button>')
EVL = '<div class="vel">' + each('evs', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}"><i class="{{x.im}}"></i><b>{{x.n}}</b><span>{{x.d}}</span></button>') + '</div>'
A = ('<div class="dk vdk">' + SHUT + '<header class="vhd vA"><nav class="bar2 tb3 vtabs">' + TABS + '<u class="vln"></u>'
     + CHIP('I', '<i class="{{cI.im}}"></i><b>{{cI.n}}</b>', TILE('isl', '<small>{{x.lv}}</small>'), 'vm4') + CHIP('C', '<i class="{{cC.im}}"></i><b>{{cC.n}}</b>', TILE('classes'), 'vm4')
     + when('casep', CHIP('F', '<b>{{cF}}</b>', '<div class="vtk">' + each('main', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}">{{x.n}}</button>') + '</div><h5>Events</h5>' + EVL, 'vmf') + CHIP('R', '<em>Rated</em><b>{{cR}}</b>', '<div class="vml">' + each('views', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}">{{x.n}}</button>') + '</div>', 'vmr'))
     + when('p2', BAGS) + '<span class="vend">' + MINE + '</span></nav></header></div>')
B = bar(MINE, LINE + when('casep', '<div class="vtk"><button class="{{f0}}" onClick="{{goF0}}">Bosses</button><button class="{{f1}}" onClick="{{goF1}}">Map</button><button class="{{f3}}" onClick="{{goF3}}" title="{{f3t}}">Arena</button><div class="vwr"><button class="{{f2}}" onClick="{{goF}}"><b>{{evN}}</b>' + DOWN + '</button>' + when('mF', '<div class="vmn vmf">' + EVL + '</div>') + '</div></div>' + RATED) + when('p2', BAGS))

CSS = """
.chi2{width:44px;height:44px}
.vkc .own1,.vkc .own2{align-self:flex-start;margin-top:3px}
.vdk .vhd{background:#2a2a2a;color:#f3f3ee;border-radius:16px}.R.dk .vdk .vhd{background:#262c2a}.vdk{--panel:#333331;--seg:#3b3b38;--sel2:#e4e793;--seli:#2a2a2a;--lk:#d6d6d0;--ink:#f3f3ee;--muted:#b5b5ae;--line:rgba(255,255,255,.17);--kcard:#4a4a46;position:relative;z-index:8}
.vdk .vtabs{background:none!important;border:0!important}.vsh9{position:fixed;inset:0;z-index:5}.vdk .vtabs .vln,.vdk .vrw .vln{flex:none;margin:0 14px}.vdk .vrw .vln{margin:0 20px}.vrw .vwr:has(.vmr),.vrw .vwr:last-child{margin-left:auto}.vtk .vwr{margin:0!important}
.vend{margin-left:auto;display:flex;align-items:center;gap:14px}.kr .vend .otg{margin:0!important}.kr .vtabs .vend button{height:36px;font:700 14.5px/36px F2!important}.kr .vtabs .vend .otg{padding:0!important;font:600 15px/36px F2!important}.vno2{opacity:.4;cursor:default!important}.kr .vtabs .vend .ved{padding:0 15px;border-radius:10px;background:#43433f!important;color:#f3f3ee!important;font:700 14px/36px F1!important;transition:background-color .2s}.kr .vtabs .vend .ved:hover{background:#53534e!important}.kr .vtabs .vend .ved.on{background:#e4e793!important;color:#2a2a2a!important}
.vwr{position:relative;flex:none}.kr .vdk .vch{display:flex;align-items:center;gap:8px;height:42px!important;padding:0 11px 0 9px!important;border-radius:11px;background:#3b3b38!important;color:#f3f3ee!important;font:600 15.5px/42px F2!important;transition:background-color .2s}.kr .vdk .vch:hover,.kr .vdk .vch.vup{background:#4c4c48!important}.vch .im{width:30px;height:30px;margin:0}.vch b{font:inherit;font-weight:700;white-space:nowrap}.vch em{font-style:normal;color:#b5b5ae}.vch svg{opacity:.7}
.vA .vwr+.vwr{margin-left:8px}.vmn{position:absolute;left:0;top:52px;z-index:9;padding:12px;border-radius:14px;background:#333331;box-shadow:0 18px 44px rgba(8,8,10,.55),0 0 0 1px rgba(255,255,255,.08)}.vm4{display:grid;grid-template-columns:repeat(4,96px);gap:8px}
.kr .vm4 .cp{height:auto!important;display:flex;flex-direction:column;align-items:center;gap:0;padding:8px 2px 8px!important;border-radius:11px;color:#f3f3ee!important;transition:background-color .2s}.kr .vm4 .cp:hover{background:#454541!important}.kr .vm4 .cp.on{background:#e4e793!important;color:#2a2a2a!important}.vm4 .cp .im{width:44px;height:44px;margin:0 0 5px}.vm4 .cp b{font:700 14.5px/19px F2;white-space:nowrap}.vm4 .cp small{font:600 13px/17px F2;opacity:.75}
.kr .vdk .vtabs .vmf .vtk .fbt.on{color:#2a2a2a!important}.vmf{width:330px}.vmf>.vtk{display:grid;grid-template-columns:1fr 1fr 1fr}.kr .vdk .vmf .vtk .fbt{padding:0;text-align:center}.vmf h5{margin:12px 8px 4px;font:700 14px/20px F2;color:#b5b5ae}.kr .vel button{display:grid!important;grid-template-columns:44px 1fr;gap:0 12px;align-items:center;width:100%;height:auto!important;padding:6px 8px!important;border-radius:10px;text-align:left;color:#f3f3ee!important}.kr .vel button:hover{background:#454541!important}.kr .vel .on,.kr .vel .on:hover{background:#e4e793!important;color:#2a2a2a!important}.vel .im{width:42px;height:42px;grid-row:1/3;margin:0}.vel b{font:700 15px/20px F1}.vel button>span{font:600 13.5px/17px F2;opacity:.75}
.kr .vdk .vmr{padding:7px;min-width:150px;left:auto;right:0}.kr .vml .fbt{display:block;width:100%;height:40px!important;padding:0 14px!important;border-radius:9px;text-align:left;font:600 15px/40px F2!important;color:#f3f3ee!important}.kr .vml .fbt:hover{background:#454541!important}.kr .vml .fbt.on{background:#e4e793!important;color:#2a2a2a!important}
.vb5{display:flex;gap:7px}.vb5 .vbc{height:42px;padding:0 6px 0 2px}.vb5 .vbb{padding:0 4px!important;height:42px!important}.vb5 .vbb .im{width:32px;height:32px}.vb5 input{width:46px;height:30px;border:0;outline:0;border-radius:7px;background:#50504b;color:#fff;font:800 14.5px/30px F1;text-align:center;padding:0}.vb5 .vbc.on input{background:#fbfbe9;color:#2a2a2a}.vb5 input:focus{box-shadow:0 0 0 2px #a9ad3f}.vA .vb5{margin-left:14px}
.vA .vtabs{height:64px;padding:0 14px!important}.kr .vA .vtabs>button{height:64px;padding:0 13px;font:800 16px/64px F1!important}.vA .vhm{margin-right:8px}
.vB .vtabs{height:58px;border-bottom:1px solid rgba(255,255,255,.1)!important}.kr .vB .vtabs>button{height:58px;font:800 16.5px/58px F1!important}.vrw{display:flex;align-items:center;height:68px;padding:0 16px}.vic{display:flex;align-items:center;gap:4px}.kr .vic .cp{display:flex;align-items:center;gap:8px;height:44px;padding:0 5px;border-radius:11px;transition:background-color .2s}.kr .vic .cp:hover{background:#454541}.kr .vic .cp.on,.kr .vic .cp.on:hover{background:#e4e793;color:#2a2a2a;padding:0 12px 0 6px}.vic .cp .im{width:34px;height:34px;margin:0}.vic .cp b{display:block;font:700 15px/18px F2;white-space:nowrap}.vic .cp small{display:block;font:600 13px/15px F2;opacity:.75;text-align:left}.kr .vB .vtk{height:42px;padding:3px}.kr .vB .vtk .fbt{height:36px;font:600 15px/36px F2!important;padding:0 13px}.kr .vB .vtk .ev2{width:132px;padding:0 8px}.vB .vmf{top:48px;left:auto;right:0}
.nch.ved2.un .im{opacity:.42}.nch.ved2 .fst{gap:1px!important}.nch.ved2 .rsx{width:18px!important;height:18px!important;margin:0!important;transition:scale .15s}.nch .voff{opacity:.28;filter:grayscale(1)}.nch.ved2:not(.un):hover .rsx{scale:1.12}
"""


def size(row, top, gap):
    d = row - 149; h = 682 + 4 * d; im = 94 + round(d * .85)
    return (f'.kr .kin{{padding:{top}px 0 0!important}}.shw{{margin-top:{gap}px!important}}.tc,.vkc{{height:{h}px!important}}.tin{{height:{596 + 4 * d}px!important}}.tgr{{grid-auto-rows:{row}px!important}}.kr .nch,.vsn{{height:{row}px}}.nch .im{{width:{im}px!important;height:{im}px!important;margin-left:-{im // 2}px!important}}'
            f'.nch .spt{{height:{122 + d}px!important}}.nch .srf{{top:{98 + d}px!important}}.nch .lip{{top:{130 + d}px!important}}.nch .fst{{top:{108 + d}px!important}}.vsn{{padding-top:{10 + d // 2}px}}.shw .vkc .khd{{padding-top:{10 + d // 2}px!important}}.shw .vkc .kl,.shw .vkc .kl .ksr,.shw .vkc .kl>b{{height:{31 + d // 8}px;line-height:{31 + d // 8}px}}.vkc .kln{{margin:{9 + d // 3}px 0 {8 + d // 3}px!important}}'
            f'.vtx{{grid-template-rows:{290 + 2 * d - 4}px {374 + 2 * d}px;gap:22px}}.vfr{{height:{286 + 2 * d}px}}.vpc{{height:{246 + 2 * d}px}}.vsh2{{height:{374 + 2 * d}px!important}}.vsh2 .tin{{height:{298 + 2 * d}px!important}}').replace('F1', F1)


def board(kind, th='', start=''):
    h = V.board(th); assert V.TOP in h; h = h.replace(V.TOP, dict(A=A, B=B)[kind])
    a = '</style><div class="R '; assert h.count(a) == 1; h = h.replace(a, (own.CSS + CSS).replace('F1', F1).replace('F2', F2) + (size(165, 28, 26) if kind == 'A' else size(154, 22, 22)) + a)
    a = '</article>' ; b = '<div class="te h"><i></i><span>Affinity</span>'; assert h.count(b) == 1; i = h.index(a, h.index(b)); h = h[:i] + when('edit', '<p class="vmo">Click a relic to add or remove it. Click its stars to set them.</p>') + h[i:]
    for x, y in (('class Component extends Shelf', 'class Vault extends Shelf'), ("best(l) { const s = this.state, v = {}; l.forEach(x => { v[x] = this.val(x, s.isl, s.f, s.cls, this.seen(x)); });", "best(l) { const s = this.state, v = {}; l.forEach(x => { v[x] = this.val(x, s.isl, s.f, s.cls, s.edit ? 0 : this.seen(x)); });"),
                 ("else { const l = EL.map((_, e) => this.best(all(e)).slice(0, 4)); V.niches = [0, 1, 2, 3].flatMap(i => EL.map((_, e) => l[e][i] == null ? none(e) : it(l[e][i]))); }", "else { const l = EL.map((_, e) => this.best(all(e))), n = Math.max(4, ...l.map(x => x.length)), R = s.edit ? Math.min(n, Math.ceil(this.cap / 5)) : 4; if (s.edit) this.len = n * 5; V.niches = [...Array(R).keys()].flatMap(i => EL.map((_, e) => l[e][i] == null ? (s.edit ? gone : none(e)) : it(l[e][i]))); }")):
        assert h.count(x) == 1, x; h = h.replace(x, y)
    return h + JS.replace('\\\\', '\\').replace('@START', start)


def phone(th=''):
    """The same page on a phone (30 Dec): relic_phone.js and .css, shared parts in phonelist.py."""
    import os, kit, tiers, wood, phonelist as L, p_phonehome as P
    from p_one import url, css
    from p_vault import SI, ISL
    c = wood.NIGHT if th else wood.DAY; face, back, plq, mt = ('#5d4450', '#251b26', '#4c3341', '#c5b3bd') if th else ('#94594b', '#3b2424', '#6d3f38', '#d9beb2')
    html = board('B', th); data = html[:html.index('-->') + 3]; js = html.split('<!--SCRIPT-->')[1].replace('class Component extends Vault', 'class Page extends Vault') + L.JS + open(os.path.join(L.HERE, 'relic_phone.js'), encoding='utf-8').read()
    sty = L.css('relic_phone.css', th, **{'@PLANK': wood.uri(wood.plank(390, 122, c, cap=False, seed=5, edge=9)).replace('viewBox', "preserveAspectRatio='none' viewBox", 1), '@PLAQ': plq, '@FACE': face, '@BACK': back, '@HI': c['hi'], '@F1C': c['f1'], '@F2C': c['f2'], '@LO': c['lo'], '@OUT': c['o'], '@MT': mt})
    IMG = V.pics(V.relics()) + ''.join(f'.kq{i}{{background:linear-gradient(170deg,{a},{b})}}' for i, (a, b) in enumerate((('#24406f', '#3f72bd'), ('#3a2560', '#7048a8'), ('#55290d', '#b0661f'), ('#54430c', '#b3922a')))) + ''.join(f'.pl{i}{{background-image:url({url(f"relic_place{i}.jpg")})}}' for i in range(8))
    st = lambda l: each(l, 'y', '<div class="{{y.cls}}"><span>{{y.t}} {{y.a}}<i class="{{y.im}}"></i></span><b>{{y.b}}</b></div>')
    grid = lambda l, k='': f'<div class="tgr{k}">' + each(l, 'x', V.NICHE) + '</div>'
    els = when('wT', '<div class="els">' + each('bays', 'b', '<button class="{{b.cls}}" onClick="{{b.go}}"><i class="{{b.im}}"></i>{{b.n}}</button>') + '</div>')
    tot = when('sum', '<section class="tot"><h3>{{t.title}}</h3><div class="t2">' + ''.join('<div>' + each(f't.{n}', 'y', '<div class="tr"><span>{{y.n}}</span><b>{{y.v}}</b></div>') + '</div>' for n in ('ca', 'cb')) + '</div><div class="te h"><i></i><span>Affinity</span><span>Aegis</span></div>' + each('t.els', 'y', '<div class="te"><i class="{{y.im}}"></i><b>{{y.a}}</b><b>{{y.b}}</b></div>') + '</section>')
    sets = when('p1', each('sets7', 'r', '<section class="st7"><div class="plq"><div>{{r.n}}<b class="{{r.tc}}">{{r.t}}</b><em>{{r.h}}</em></div><div class="s3">' + st('r.steps') + '</div></div>' + grid('r.items', ' g4') + '</section>'))
    pull = when('p2', '<div class="bgs">' + each('bags', 'x', '<div class="{{x.cls}}"><button class="vbb" onClick="{{x.go}}" aria-label="{{x.n}}"><i class="{{x.im}}"></i></button><input inputmode="numeric" value="{{x.v}}" onChange="{{x.set}}" onFocus="{{x.go}}" aria-label="{{x.n}}"></div>') + '</div>'
                '<div class="{{g.pic}}"><div class="vsy"><span class="vs1">{{g.say}}</span><b>{{g.i}}</b><span class="vs2">{{g.n}}</span>' + when('g.hasEl', '<span class="vs3"><i class="{{g.el}}"></i>{{g.elN}}</span>') + '</div><div class="vs4"><strong>{{g.w}}</strong>for every 10 pulls</div><div class="vs5"><i class="{{g.bim}}"></i>{{g.pulls}}</div></div>'
                '<div class="hdr">Best relics you’re missing there</div>' + grid('niches') + '<div class="hdr">{{g.h}}<span class="sgm"><button class="{{g.c0}}" onClick="{{g.g0}}">Power</button><button class="{{g.c1}}" onClick="{{g.g1}}">Chances</button></span></div>'
                + when('g.t0', each('g.rows', 'y', '<button class="{{y.cls}}" onClick="{{y.go}}"><i class="{{y.im}}"></i><span class="vrn"><b>{{y.n}}</b><em>{{y.c}}</em></span><i class="{{y.el}} vre"></i><span class="vbar"><u style="width:{{y.bar}}"></u></span><strong>{{y.w}}</strong></button>') + when('g.more', '<p class="vmo">{{g.more}}</p>'))
                + when('g.t1', '<div class="vtl vth"><span>{{g.bn}}</span><b>Relic</b><b>Shards</b></div>' + each('g.odds', 'y', '<div class="vtl"><span><i class="{{y.im}}"></i>{{y.n}}</span><b>{{y.a}}</b><b>{{y.c}}</b></div>') + '<div class="hdr">Guaranteed</div>' + each('g.sure', 'y', '<div class="vtl vt2"><span>{{y.n}}</span><b>{{y.v}}</b></div>') + '<p class="vmo">{{g.sh}}</p>'))
    card = when('open', '<aside class="crd"><button class="x" onClick="{{pkX}}" aria-label="Close">×</button><div class="khd"><div class="kpic {{k.qc}}"><i class="{{d.im}}"></i></div><div class="kid"><div><h2>{{d.n}}</h2><b class="{{k.tc}}">{{k.t}}</b></div><span class="ksub"><i class="{{d.el}}"></i>{{d.sub}}</span></div><div class="kow">' + own.CTL('k') + when('wear', '<button class="{{k.wc}}" onClick="{{k.wear}}">{{k.wt}}</button>') + '</div></div>'
                '<div class="kbd"><div class="klh"><span></span><span>{{k.s1}}</span><span>{{k.s2}}</span><span>Shards</span></div>' + each('k.lad', 'y', '<button class="{{y.cls}}" onClick="{{y.go}}"><span class="ksr">{{y.z}}' + each('y.im', 'w', '<i class="{{w.cls}}"></i>') + '</span><b>{{y.a}}</b><b>{{y.b}}</b><b>{{y.c}}</b></button>')
                + when('d.hasSet', '<div class="sec"><h3>{{d.sn}}<em>{{d.sh}}</em></h3><div class="kset">' + SI + '</div><div class="s3">' + st('k.sb') + '</div></div>') + '<div class="sec"><h3>{{k.fight}}</h3>' + ISL + '</div><div class="sec"><h3>How to obtain</h3>'
                + when('k.gac', '<div class="kob"><i class="gac"></i><div><b>Aeonic Gacha</b><span>{{k.isn}}</span></div><div class="bdg">' + each('k.bdg', 'b', '<i class="{{b.im}}"></i>') + '</div></div>') + '<div class="kob"><i class="{{d.chIm}}"></i><div><b>{{k.chn}}</b><span>{{k.isn}}</span></div></div></div></div></aside>')
    return (data + css() + f'<style>{IMG}{kit.images()}{tiers.CSS}{own.CSS.replace("F1", F1).replace("F2", F2)}{sty}</style><div class="phl phr fh {{{{root}}}}{" dk" if th else ""}"><div class="roof"></div>{L.TOP}{L.TABS}{els}<div class="{{{{tkc}}}}" ref="{{{{box}}}}" onScroll="{{{{more}}}}">' + when('empty', '<p class="vno">{{empty}}</p>') + when('p0', grid('niches')) + tot + sets + pull
            + f'</div>{L.HINT}{L.VEIL}{L.PICK}{card}{P.rest("", "Relics_CasePhone", th)}</div><!--SCRIPT-->' + P.FACEJS + js)


BOARDS = [(f'Relics_CasePhone_{s}.dc.html', f'Relics · phone · {t}', (lambda th=th: phone(th)), 390, 844) for th, s, t in (('', 'L', 'day'), ('dk', 'D', 'night'))] + [(f'Relics_{f}_{s}.dc.html', f'Relics · {n}{t}', (lambda th=th, st=st: board('B', th, st)), 1440, 900) for f, n, st in (('Page', '', ''), ('Case_Sets', 'sets · ', 'pg: 1, rel: null'), ('Case_Tickets', 'tickets · ', 'pg: 2, isl: 3, rel: null')) for th, s, t in (('', 'L', 'day'), ('dk', 'D', 'night'))]
