"""The trophy case: your twenty slots (four per element) on lit shelves, one bay per element. Two materials, same page. Card and logic from p_shelf."""
import wood
from p_relics3 import each, when
from p_cabinet import F1, F2
from p_shelf import board as shelf_board

JS = """
class Component extends Shelf {
  renderVals() {
    const V = super.renderVals(), s = this.state, one = s.el >= 0, has = q => s.own[q] || 0, now = q => this.rate(q, s.isl, s.f, s.cls, has(q)), mark = q => { const t = this.tier(q, s.isl, s.f, s.cls, has(q)); return { t, tc: 'tmk tv' + t }; }, it = q => ({ n: P[q].n, im: 'im rs r' + q, cls: 'nch' + (s.own[q] == null ? ' un' : '') + (q === s.rel ? ' lit' : ''), st: s.own[q] == null ? [] : row5(s.own[q]), ...mark(q), go: () => this.setState({ rel: q, pv: null }) });
    V.bays = EL.map((n, e) => ({ n, im: 'im el' + e, cls: 'bhd' + (s.el === e ? ' on' : one ? ' off' : ''), go: () => this.setState({ el: s.el === e ? -1 : e }) }));
    const none = e => ({ n: 'Empty ' + EL[e] + ' slot', im: 'nil', cls: 'nch mty', t: '', tc: 'nil', st: [], go: () => this.setState({ el: e }) });
    if (one) V.niches = D.relics.filter(p => p.e === s.el && p.r <= s.isl).map(p => p.id).sort((a, b) => now(b) - now(a)).map(it);
    else { const l = EL.map((_, e) => this.four(e)); V.niches = [0, 1, 2, 3].flatMap(i => EL.map((_, e) => l[e][i] == null ? none(e) : it(l[e][i]))); }
    while (V.niches.length % 5 || V.niches.length < 20) V.niches.push({ n: '', im: 'nil', cls: 'nch gone', t: '', tc: 'nil', st: [], go: NOP });
    return V;
  }
}
"""
HTML = ('<section class="tc"><div class="tcr">' + each('bays', 'b', '<button class="{{b.cls}}" onClick="{{b.go}}"><i class="{{b.im}}"></i><b>{{b.n}}</b></button>') + '</div><div class="tin"><div class="tgr">'
        + each('niches', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}" title="{{x.n}}" aria-label="{{x.n}}"><u class="spt"></u><u class="srf"></u><u class="lip"></u><i class="{{x.im}}"></i><b class="{{x.tc}}">{{x.t}}</b><span class="fst">' + each('x.st', 'w', '<i class="{{w.cls}}"></i>') + '</span></button>') + '</div></div><u class="gls"></u></section>')

CSS = """
.shw{grid-template-columns:780px 420px!important;gap:0 48px!important;justify-content:center}
.tc{position:relative;height:828px;border-radius:16px;padding:12px 16px 16px;box-sizing:border-box}.tc u{text-decoration:none;pointer-events:none}
.tcr{display:grid;grid-template-columns:repeat(5,1fr);height:62px;align-items:center}.kr .bhd{display:flex;align-items:center;justify-content:center;gap:7px;height:48px;margin:0 5px;border-radius:11px;color:#f1efe6;transition:background-color .2s,opacity .2s}.bhd .im{width:34px;height:34px;margin:0}.bhd b{font:800 15.5px/22px F1}.bhd b:after{content:" \\203A";opacity:.6}.kr .bhd:hover{background:rgba(255,255,255,.1)}.bhd.off{opacity:.5}.kr .bhd.on,.kr .bhd.on:hover{background:#e4e793;color:#2a2a2a}.bhd.on b:after{content:" \\00D7";opacity:1}
.tin{height:738px;border-radius:8px;overflow:hidden auto;scrollbar-width:none;box-shadow:inset 0 0 0 1px rgba(0,0,0,.5)}.tgr{display:grid;grid-template-columns:repeat(5,1fr);grid-auto-rows:184.5px}
.kr .nch{position:relative;overflow:hidden;display:block}.nch u{position:absolute;display:block}.nch .im{position:absolute;left:50%;top:22px;width:112px;height:112px;margin:0 0 0 -56px;filter:drop-shadow(0 7px 5px rgba(0,0,0,.55));transition:transform .2s}.nch:hover .im{transform:scale(1.05)}
.nch .spt{left:0;right:0;top:0;height:152px;background:radial-gradient(67px 140px at 50% 0,var(--sp),transparent);opacity:.55;transition:opacity .25s}.nch:hover .spt{opacity:.9}.nch.lit .spt{opacity:1;background:radial-gradient(67px 150px at 50% 0,var(--sl),transparent)}
.nch .srf{left:0;right:0;top:124px;height:38px}.nch .lip{left:0;right:0;top:162px;height:9px}
.nch .srf:after{content:"";position:absolute;left:50%;top:0;width:104px;height:30px;margin-left:-52px;background:radial-gradient(closest-side,var(--sp),transparent);opacity:.6}.nch.lit .srf:after{background:radial-gradient(closest-side,var(--sl),transparent);opacity:1}
.nch .fst{position:absolute;left:0;right:0;top:137px;height:22px;display:flex;align-items:center;justify-content:center;filter:drop-shadow(0 2px 2px rgba(0,0,0,.6))}.nch .rsx{width:21px;height:21px;margin:0 -2px}.nch .rsx.p6{width:27px;height:27px}
.nch.un .im{opacity:.34;filter:saturate(.3)}.nch.un .spt{opacity:.22}.nch.un.lit .spt{opacity:.8}.nch.un.lit .im{opacity:.75}.nch.mty .spt,.nch.gone .spt{opacity:.16}.nch.mty:hover .spt{opacity:.5}.nch.gone{cursor:default!important}
.nch .tmk{position:absolute;left:9px;top:9px;min-width:27px;height:25px;padding:0 5px;box-sizing:border-box;border-radius:7px;background:rgba(12,12,12,.62);color:#d9d6cc;font:900 14.5px/25px F1;text-align:center}.nch .tmk.hi7{background:#e4e793;color:#2a2a2a}.nch.un .tmk{opacity:.8}
/* the card is made of the same stuff as the case */
.shw .kc{box-sizing:border-box;border:11px solid transparent;border-radius:16px;--panel:var(--in);--ink:#f3f0e8;--ka:#e4e793;--kal:#2a2a2a;--up:#8fd694;color:var(--ink)}.shw .cdk{background:none!important}
.shw .kc.kb .khd{padding:14px 48px 8px 16px}.shw .kc .kpad{padding:0 14px}.shw .kc .kpad:nth-of-type(2){padding:0 4px!important}.shw .kc .kshut{right:7px;top:7px}.shw .kc .krm{right:9px;bottom:5px}.shw .kc .kl{height:34px}.shw .kc .kl .ksr{height:34px}.shw .kgo{top:3px}.shw .kset button{height:70px}.shw .ttp{padding:20px 18px}
.R.kr.lt .shw .kid .im,.R.kr.lt .shw .klh .im{filter:none}
.gls{position:absolute;inset:74px 16px 16px;border-radius:8px;z-index:2}
""".replace('F1', F1).replace('F2', F2)
# graphite and glass, the website's own dark
GLASS = """.tc{--sp:rgba(255,226,170,.42);--sl:rgba(255,232,170,.95);background:linear-gradient(#383a37,#262825);box-shadow:0 14px 34px rgba(0,0,0,.34),inset 0 1px 0 rgba(255,255,255,.16)}
.tin{background:linear-gradient(#22251f,#191b18)}.nch .srf{background:linear-gradient(rgba(214,232,222,.05),rgba(214,232,222,.17))}.nch .lip{height:6px;background:linear-gradient(rgba(226,244,234,.85),rgba(150,184,168,.5));box-shadow:0 8px 12px rgba(0,0,0,.45)}
.gls{background:linear-gradient(115deg,transparent 12%,rgba(255,255,255,.045) 12% 24%,transparent 24% 29%,rgba(255,255,255,.03) 29% 33%,transparent 33%)}.dk .tc{background:linear-gradient(#30332f,#1f211e)}
.shw .kc{--in:#1d1f1c;--muted:#b3b4ab;--line:rgba(255,255,255,.13);--seg:rgba(255,255,255,.09);--red:#ef8478;background:linear-gradient(#1f221d,#191b18) padding-box,linear-gradient(#383a37,#262825) border-box;box-shadow:0 14px 34px rgba(0,0,0,.34)}.R.dk .shw .kc{background:linear-gradient(#1f221d,#191b18) padding-box,linear-gradient(#30332f,#1f211e) border-box}"""
# the wood of the room on the home, dark inside
def woodcss(th):
    c = wood.NIGHT if th else wood.DAY; face, back, hi = ('#5d4450', '#251b26', '#7d6070') if th else ('#94594b', '#3b2424', '#c98d78')
    return f""".tc{{--sp:rgba(255,206,140,.46);--sl:rgba(255,224,150,.95);background:{wood.uri(wood.plank(780, 74, c, seed=5))} 0 0/780px 74px no-repeat,linear-gradient(90deg,{hi},{face} 1.2%,{face} 98.8%,{c['lo']});box-shadow:0 14px 34px rgba(0,0,0,.36),inset 0 0 0 2.4px {c['o']}}}
.tin{{background:repeating-linear-gradient(90deg,rgba(0,0,0,.2) 0 2px,transparent 2px 49.9px),linear-gradient({back},{back})}}.nch .srf{{background:linear-gradient({c['lo']},{face})}}.nch .lip{{background:linear-gradient({c['hi']} 0 2px,{c['f1']} 2px,{c['f2']} 7px,{c['o']} 7px);box-shadow:0 9px 12px rgba(0,0,0,.5)}}.tcr{{padding:0 32px}}.kr .bhd{{margin:0 3px;height:44px;background:rgba(34,20,20,.72)}}.kr .bhd:hover{{background:rgba(34,20,20,.92)}}.kr .bhd.on,.kr .bhd.on:hover{{background:#e4e793}}.tin{{height:734px;margin-top:4px}}.gls{{display:none}}
.shw .kc{{--in:{back};--muted:#d0b5aa;--line:rgba(255,220,195,.17);--seg:rgba(255,220,195,.11);--red:#ff9d8e;border-top-width:26px;background:linear-gradient({back},{back}) padding-box,{wood.uri(wood.plank(420, 26, c, seed=9))} 0 0/420px 26px no-repeat border-box,linear-gradient(90deg,{hi},{face} 1.6%,{face} 98.4%,{c['lo']}) border-box;box-shadow:0 14px 34px rgba(0,0,0,.36);outline:2.4px solid {c['o']};outline-offset:-2.4px}}"""


def board(th, m):
    return shelf_board(th, HTML, CSS + (GLASS if m == 'A' else woodcss(th)), lambda s: s.replace('class Component extends Card', 'class Shelf extends Card') + JS)


BOARDS = [(f'Relics_Case{m}_{s}.dc.html', f'Trophy case {m} · {n} · {t}', (lambda th=th, m=m: board(th, m)), 1440, 900) for m, n in (('A', 'graphite and glass'), ('B', 'wood')) for th, s, t in (('', 'L', 'day'), ('dk', 'D', 'night'))]
