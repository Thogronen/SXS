"""Three drafts of the relic card, side by side, on the cabinet's own logic (cabinet.js). Same relic in all three; the row on top swaps it."""
import json, os, re
import kit, wood
from p_one import css, url
from p_pets3 import OLD
from p_setup import STARS_OF
from p_relics3 import each, when
from p_cabinet import images, STYLE, EVS, HERE_, F1, F2
TRY = [61805, 61705, 61301, 61202, 61801, 61713, 61915, 61405, 61716, 62210, 62514]

CSS = """
.kr{height:100vh;min-height:900px;background:var(--kbg);color:var(--ink);position:relative;overflow:hidden;padding:0!important;display:block!important}.kr{--kbg:#d7d9d2;--ka:#2a2a2a;--kal:#e4e793;--red:#c0392f}.kr.dk{--kbg:#141714;--ka:#e4e793;--kal:#2a2a2a;--red:#ef8478}
.kr button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer;text-align:left}.kin{width:1380px;margin:0 auto}
.kty{display:flex;align-items:center;justify-content:center;gap:6px;height:96px}.kty button{width:76px;height:76px;border-radius:14px;display:flex;align-items:center;justify-content:center;transition:background-color .2s}.kty button:hover{background:rgba(128,128,120,.18)}.kty .kon,.kty .kon:hover{background:var(--panel);box-shadow:0 2px 8px rgba(0,0,0,.14)}.kty .im{width:62px;height:62px}.kty .kun .im{opacity:.5;filter:saturate(.5)}
.k3{display:grid;grid-template-columns:repeat(3,420px);justify-content:space-between}.k3>div>h2{margin:0 0 10px 4px;font:800 17px/24px F1}
.kc *{box-sizing:border-box}.kc{position:relative;width:420px;height:728px;border-radius:18px;background:var(--panel);overflow:hidden;box-shadow:0 6px 22px rgba(0,0,0,.16);display:flex;flex-direction:column}
.kc .im.rs{filter:drop-shadow(0 4px 4px rgba(0,0,0,.35))}.kpad{padding:0 22px}.kc h3{margin:0;font:800 15.5px/22px F1;display:flex;justify-content:space-between}.kc h3 em{font:600 14.5px/22px F2;color:var(--muted)}
.klt{flex:none;width:50px;height:50px;border-radius:13px;background:#2a2a2a;color:#cfcfca;font:900 22px/50px F1;text-align:center}.dk .klt{background:#0d0f0d}.klt.khi{color:#e4e793}
.kq0{background:linear-gradient(170deg,#24406f,#3f72bd)}.kq1{background:linear-gradient(170deg,#3a2560,#7048a8)}.kq2{background:linear-gradient(170deg,#55290d,#b0661f)}.kq3{background:linear-gradient(170deg,#54430c,#b3922a)}
.kid{display:flex;align-items:center;gap:12px}.kid>div{flex:1;min-width:0}.kid b.kname{display:block;font:900 20px/25px F1}.kid .im{width:22px;height:22px;flex:none}.kid span.ksub{display:flex;align-items:center;gap:6px;font:600 15px/20px F2;color:var(--muted)}
.kst{display:flex;align-items:center;gap:0}.kst button{width:36px;height:40px;display:flex;align-items:center;justify-content:center;border-radius:9px;transition:background-color .2s}.kst button:hover{background:var(--seg)}.kst .rsx{width:27px;height:27px;margin:0}.kst .rsx.p6{width:30px;height:30px}.kst .no{opacity:.75}
.kcost{font:600 14.5px/20px F2;color:var(--muted);white-space:nowrap}
.kbt{display:block;height:44px;width:100%;border-radius:12px;background:var(--ka)!important;color:var(--kal)!important;font:800 15px/44px F1!important;text-align:center!important}.kbt.kred{background:none!important;color:var(--red)!important;box-shadow:inset 0 0 0 1.5px var(--red)}.kbt.kred:hover{background:rgba(192,57,47,.1)!important}
.kisl{display:grid;grid-template-columns:repeat(8,1fr);margin:8px -6px 0}.kisl button{display:flex;flex-direction:column;align-items:center;gap:3px;height:62px;padding:5px 0 0;border-radius:10px;font:800 15px/20px F1!important;transition:background-color .2s}.kisl button:hover{background:var(--seg)}.kisl .im{width:28px;height:28px}.kisl .kon,.kisl .kon:hover{background:#2a2a2a;color:#e4e793}.kisl .kna{color:var(--muted)}
.kob{display:grid;grid-template-columns:58px 1fr;gap:0 12px;align-items:center}.kob .chi{width:58px;height:58px}.kob div>b{display:block;font:700 15px/20px F1}.kob div>span{display:block;font:600 14.5px/19px F2;color:var(--muted)}
.kln{height:1px;background:var(--line);margin:14px 0}
.kc .sstp{color:var(--muted)}.kc .sstp>b{color:var(--ink)}
/* fixed spot for the one action */
.kact{display:flex;align-items:center;justify-content:space-between;height:44px}.kc .kset button{min-width:0}.kc .kact .kbt{flex:none;width:auto;margin-left:auto;height:36px;line-height:36px!important;padding:0 16px!important;border-radius:10px}.kact .kbt.kred{background:none!important;box-shadow:none;padding:0 4px!important}.kact .kbt.kred:hover{text-decoration:underline}
.kr .kin{display:block;margin:0 auto;width:1380px;max-width:none}.kr .k3{width:1380px}.kc.ka,.kc.kb,.kc.kd{display:flex;flex-direction:column;align-items:stretch;gap:0;padding:0}.kc .im{margin:0}.kc .kisl .im{margin:0 auto}.kc button{flex-shrink:0}.kc .ktb button{flex:1 1 auto}.kc .kl{height:34px}.kc.kb .khd .kid,.khd .kid>div{min-width:0}.khd .vnr .kname{white-space:normal}.khd{padding:16px 22px 10px}.kc.kb .klh{padding-bottom:3px!important}
/* A: the set stands on a board */
.ka .ktop{position:relative;height:186px;flex:none}.ka .ktop .kit4{position:absolute;left:14px;right:14px;bottom:26px;height:160px;display:flex;align-items:flex-end;justify-content:space-between}.ka .bk{position:absolute;left:14px;right:14px;bottom:14px;height:14px;border-radius:3px;background:linear-gradient(#d8a56a,#a87440 45%,#7c5129);box-shadow:0 7px 9px rgba(0,0,0,.4)}
.ka .kit4 button{display:flex;align-items:flex-end;justify-content:center;width:78px;height:92px;transition:filter .2s}.ka .kit4 button:hover{filter:brightness(1.18)}.ka .kit4 .im{width:76px;height:76px}.ka .kit4 .know{width:138px;height:150px}.ka .kit4 .know.kun .im{opacity:.78;filter:saturate(.8)}.ka .kit4 .know .im{width:138px;height:138px}.ka .kit4 .kun .im{opacity:.42;filter:saturate(.4)}
.ka2{display:grid;grid-template-columns:1fr 1fr;gap:0 16px}.ka2 div>span{display:block;font:600 14.5px/18px F2;color:var(--muted)}.ka2 div>b{font:900 30px/38px F1}.ka2 div>i{display:block;font:700 14.5px/19px F1;color:var(--up);height:19px}
.ka .kln{margin:10px 0}.ka .kisl{margin-top:4px}
.dk .kl.kat,.dk .kl.kat:hover,.dk .kisl .kon,.dk .kisl .kon:hover{background:#e4e793;color:#2a2a2a}.dk .kl.kat>b:last-child{color:#2a2a2a}.dk .kty .kon,.dk .kty .kon:hover{background:#2c312d}
/* B: every star is a row */
.kb .khd{display:flex;align-items:center;gap:14px;padding:18px 22px 14px}.kb .khd .kpic{width:86px;height:86px;border-radius:16px;flex:none;display:flex;align-items:center;justify-content:center}.kb .khd .kpic .im{width:78px;height:78px}
.klh,.kl{display:grid!important;grid-template-columns:108px 1fr 1fr 92px;align-items:center;padding:0 12px!important}.klh{font:600 13.5px/17px F2;color:var(--muted);padding-bottom:5px!important;align-items:end}.klh>span:not(:first-child),.kl>b{text-align:right}
.kl{width:100%;height:37px;border-radius:9px;font:600 15px/37px F2!important;transition:background-color .2s}.kl:hover{background:var(--seg)}.kl>b{font:800 15.5px/37px F1}.kl>b:last-child{font:600 14.5px/37px F2;color:var(--muted)}.kl .ksr{display:flex;align-items:center}.kl .rsx{width:18px;height:18px;margin:0 -1px}.kl .rsx.p6{width:22px;height:22px}.kl.kpast{color:var(--muted)}.kl.kpast .rsx{opacity:.65}.kl.kat,.kl.kat:hover{background:#2a2a2a;color:#e4e793}.kl.kat>b:last-child{color:#e4e793}.kl.kpv2{box-shadow:inset 0 0 0 2px var(--ink)}
.kset{display:grid;grid-template-columns:repeat(4,1fr);margin:4px -4px 4px}.kset button{height:76px;display:flex;align-items:center;justify-content:center;border-radius:11px;transition:background-color .2s}.kset button:hover{background:var(--seg)}.kset .im{width:64px;height:64px}.kset .kun .im{opacity:.42;filter:saturate(.4)}.kset .know{background:var(--seg)}
/* C: a collectible card, details behind three tabs */
.kd .kart{position:relative;height:292px;flex:none;display:flex;justify-content:center}.kd .kart .im.rs{width:196px;height:196px;margin:20px auto 0}.kd .kart .klt{position:absolute;right:16px;top:16px}.kd .kart .kpv{position:absolute;left:16px;top:16px;height:30px;border-radius:9px;padding:0 12px;background:#e4e793;color:#2a2a2a;font:800 13.5px/30px F1}
.kd .kart:after{content:"";position:absolute;left:0;right:0;bottom:0;height:130px;background:linear-gradient(transparent,rgba(12,12,16,.72))}.kd .kcap{position:absolute;left:22px;right:22px;bottom:13px;z-index:1;color:#fff}.kd .kcap>b{display:block;font:900 23px/29px F1}.kd .kcap>span{display:flex;align-items:center;gap:6px;font:600 15px/20px F2;color:#e6e4e0}.kd .kcap .im{width:22px;height:22px}
.kpm{display:flex;align-items:center;justify-content:space-between}.kpm>button{width:42px;height:42px;border-radius:12px;background:var(--seg);font:800 23px/40px F1!important;text-align:center!important}.kpm>button:hover{background:var(--line)}.kpm .kmid{display:flex;align-items:center;height:42px}.kpm .rsx{width:29px;height:29px;margin:0 1px}.kpm .no{opacity:.75}
.kcm{display:grid;grid-template-columns:1fr 84px 22px 84px;align-items:center;height:34px;font:600 15px/34px F2}.kcm>b{font:800 16px/34px F1;text-align:right}.kcm>em{text-align:center;color:var(--muted)}.kcm>b.kgn{color:var(--up)}.kcm.khh{height:22px;font:600 14px/22px F2;color:var(--muted)}.kcm.khh>span:not(:first-child){text-align:right}
.ktb{display:flex;background:#2a2a2a;padding:0 12px}.dk .ktb{background:#0d0f0d}.ktb button{flex:1;height:44px;font:700 14.5px/44px F1!important;color:#bdbdb6;text-align:center!important;box-shadow:inset 0 0 0 #e4e793;transition:color .2s}.ktb button:hover{color:#fff}.ktb .kon{color:#e4e793;box-shadow:inset 0 -4px 0 #e4e793}
.R.kr.lt .kid .im,.R.kr.lt .klh .im{filter:brightness(.8) saturate(1.35)}
""".replace('F1', F1).replace('F2', F2)

JS2 = """
class Component extends Cab {
  constructor(p) { super(p); this.state = { ...this.state, rel: TRY[0], ct: 0 }; }
  renderVals() {
    const s = this.state, V = super.renderVals(), x = s.rel, p = P[x], own = s.own[x], base = own == null ? 0 : own, k = s.pv == null ? base : s.pv, num = q => p.pc ? q.toFixed(1) + '%' : big(q), co = D.cost[p.q], G = q => this.gives(x, s.isl, q), t = this.tier(x, s.isl, s.f, s.cls, k), at = own == null ? -1 : own;
    const go = q => () => this.setState({ pv: q === own ? null : q }), to = Math.min(6, k + 1), a = G(k), b = G(to), mine = own != null && k === own;
    V.tries = TRY.map(q => ({ im: 'im rs r' + q, n: P[q].n, cls: (q === x ? 'kon' : '') + (s.own[q] == null ? ' kun' : ''), go: () => this.setState({ rel: q, pv: null, isl: Math.max(s.isl, this.reg(q)) }) }));
    V.k = { ob: V.d.cisl + ', ' + V.d.chN.toLowerCase().replace(/(rare|epic|legendary|mythic)/, c => c[0].toUpperCase() + c.slice(1)).replace(/^random/, 'random'), t, si: V.d.si.map((y, i) => ({ im: y.im, n: y.n, go: y.go, cls: (/ un/.test(y.cls) ? 'kun' : '') + (/ now/.test(y.cls) ? ' know' : '') })), fight: 'Rated ' + FG[s.f][1], tc: 'klt tv' + t, qc: 'kq' + p.q, stars: [1, 2, 3, 4, 5, 6].map(q => ({ tip: stars(q), im: 'rsx' + (q === 6 ? ' p6' : '') + ((k === 6 ? q === 6 : q <= k) ? '' : ' no'), go: go(q) })),
      s1: p.a, s2: p.b, v1: num(a[0]), v2: big(a[1]), n1: k < 6 ? '+' + num(b[0] - a[0]) + ' next star' : '', n2: k < 6 ? '+' + big(b[1] - a[1]) + ' next star' : '', b1: k < 6 ? num(b[0]) : '–', b2: k < 6 ? big(b[1]) : '–', hN: own == null && s.pv == null ? 'New' : stars(k), hX: k < 6 ? stars(to) : 'Highest',
      lad: [0, 1, 2, 3, 4, 5, 6].map(q => { const g = G(q); return { im: q ? row5(q) : [], z: q ? '' : own == null ? 'New' : 'No stars', a: num(g[0]), b: big(g[1]), c: q === at ? 'Yours' : q < at ? '' : q === 6 ? D.uni[p.q] + ' Universal' : fmt(co[q] - (at < 0 ? 0 : co[at])), cls: 'kl' + (q === at ? ' kat' : q < at ? ' kpast' : '') + (q === k && q !== at && (s.pv != null) ? ' kpv2' : ''), go: go(q) }; }),
      isl: D.isl.map((q, i) => { const z = this.tier(x, i, s.f, s.cls, k); return { im: 'im ki' + i, n: q.n, t: z, cls: (i === s.isl ? 'kon' : z === '–' ? 'kna' : '') + ' lt' + z, go: z === '–' ? NOP : () => this.setState({ isl: i }) }; }),
      cost: own == null && !k ? fmt(co[0]) + ' shards, or the relic itself' : k < 6 ? (k + 1 === 6 ? D.uni[p.q] + ' Universal Shards' : fmt(co[to] - co[k]) + ' shards') + ' to the next star' : 'All stars reached', btn: own == null ? 'I have it' + (k ? ' with ' + stars(k) : '') : mine ? 'Remove from my relics' : 'Mine has ' + stars(k), b2t: own == null ? 'I have it' : mine ? 'Remove' : 'Mine has ' + stars(k), bc: 'kbt' + (mine ? ' kred' : ''),
      act: () => { this.setOwn(x, mine ? null : k); this.setState({ pv: null, rel: x }); }, dn: go(Math.max(0, k - 1)), up: go(to), pv: !mine, pvt: own == null ? 'Not yours' : 'Preview', t0: s.ct === 0, t1: s.ct === 1, t2: s.ct === 2, tabs: ['Set', 'Ratings', 'How to obtain'].map((n, i) => ({ n, cls: s.ct === i ? 'kon' : '', go: () => this.setState({ ct: i }) })) };
    return V;
  }
}
"""

ST = each('d.ss', 'y', '<div class="{{y.cls}}"><span>{{y.t}}</span><b>{{y.b}}</b></div>')
SI = each('k.si', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}" title="{{x.n}}" aria-label="{{x.n}}"><i class="{{x.im}}"></i></button>')
ISL = '<div class="kisl">' + each('k.isl', 'i', '<button class="{{i.cls}}" onClick="{{i.go}}" title="{{i.n}}"><i class="{{i.im}}"></i><span>{{i.t}}</span></button>') + '</div>'
ID = '<div><b class="kname">{{d.n}}</b><span class="ksub"><i class="{{d.el}}"></i>{{d.sub}}</span></div>'
OB = '<div class="kob"><i class="{{d.chIm}}"></i><div><b>{{d.coll}}</b><span>{{k.ob}}</span></div></div>'
STR = each('k.stars', 'y', '<button onClick="{{y.go}}" title="{{y.tip}}" aria-label="{{y.tip}}"><i class="{{y.im}}"></i></button>')
BS = '<button class="{{k.bc}}" onClick="{{k.act}}">{{k.b2t}}</button>'
BT = '<button class="{{k.bc}}" onClick="{{k.act}}">{{k.btn}}</button>'


def board(th):
    P = json.load(open(os.path.join(HERE_, 'relics_cab.json'), encoding='utf-8')); IMG = images(P); own = {str(k): v[1] for k, v in STARS_OF.items()}
    keep = set(own) | set(map(str, TRY)); P['sets'] = [s for s in P['sets'] if any(str(q) in keep for q in s['p'])]
    for s in P['sets']: keep |= set(map(str, s['p']))
    P['relics'] = [r for r in P['relics'] if str(r['id']) in keep]; P['vals'] = {k: v for k, v in P['vals'].items() if k in keep}
    js = open(os.path.join(HERE_, 'cabinet.js'), encoding='utf-8').read().replace('class Component extends', 'class Cab extends')
    js = js.replace('@KIT', kit.JS()).replace('@DATA', json.dumps(P, ensure_ascii=False, separators=(',', ':'))).replace('@OWN', json.dumps(own)).replace('@EVS', json.dumps([e[:3] for e in EVS])) + '\nconst TRY = ' + json.dumps(TRY) + ';' + JS2
    A = ('<article class="kc ka"><div class="ktop {{k.qc}}"><div class="kit4">' + SI + '</div><i class="bk"></i></div><div class="kpad"><div class="kid" style="padding-top:16px">' + ID + '<b class="{{k.tc}}">{{k.t}}</b></div>'
         '<div class="ka2" style="margin-top:14px"><div><span>{{k.s1}}</span><b>{{k.v1}}</b><i>{{k.n1}}</i></div><div><span>{{k.s2}}</span><b>{{k.v2}}</b><i>{{k.n2}}</i></div></div>'
         '<div class="kact" style="margin:6px 0 0 -5px"><div class="kst">' + STR + '</div>' + BS + '</div><p class="kcost" style="margin:0">{{k.cost}}</p><div class="kln"></div><h3><span>{{d.sn}}</span><em>{{d.sh}}</em></h3>' + ST + '<div class="kln"></div><h3>{{k.fight}}</h3>' + ISL + '<div class="kln" style="margin:8px 0"></div>' + OB + '</div></article>')
    B = ('<article class="kc kb"><div class="khd"><div class="kpic {{k.qc}}"><i class="{{d.im}}"></i></div><div class="kid" style="flex:1">' + ID + '<b class="{{k.tc}}">{{k.t}}</b></div></div><div class="kpad" style="padding:0 12px"><div class="klh"><span></span><span>{{k.s1}}</span><span>{{k.s2}}</span><span>Shards</span></div>'
         + each('k.lad', 'y', '<button class="{{y.cls}}" onClick="{{y.go}}"><span class="ksr">{{y.z}}' + each('y.im', 'w', '<i class="{{w.cls}}"></i>') + '</span><b>{{y.a}}</b><b>{{y.b}}</b><b>{{y.c}}</b></button>') + '</div><div class="kpad"><div class="kact" style="margin-top:4px">' + BS + '</div><div class="kln" style="margin:6px 0 12px"></div><h3><span>{{d.sn}}</span><em>{{d.sh}}</em></h3><div class="kset">' + SI + '</div><div class="kln" style="margin:6px 0 10px"></div>' + ISL + '<div class="kln" style="margin:8px 0 10px"></div>' + OB + '</div></article>')
    C = ('<article class="kc kd"><div class="kart {{k.qc}}"><i class="{{d.im}}"></i><b class="{{k.tc}}">{{k.t}}</b>' + when('k.pv', '<span class="kpv">{{k.pvt}}</span>') + '<div class="kcap"><b>{{d.n}}</b><span><i class="{{d.el}}"></i>{{d.sub}}</span></div></div><div class="kpad" style="padding-top:14px;padding-bottom:14px"><div class="kpm"><button onClick="{{k.dn}}" aria-label="One star less">−</button><span class="kmid">' + each('k.stars', 'y', '<i class="{{y.im}}"></i>') + '</span><button onClick="{{k.up}}" aria-label="One star more">+</button></div>'
         '<div class="kcm khh" style="margin-top:8px"><span></span><span>{{k.hN}}</span><span></span><span>{{k.hX}}</span></div><div class="kcm"><span>{{k.s1}}</span><b>{{k.v1}}</b><em>›</em><b class="kgn">{{k.b1}}</b></div><div class="kcm"><span>{{k.s2}}</span><b>{{k.v2}}</b><em>›</em><b class="kgn">{{k.b2}}</b></div></div>'
         '<div class="ktb">' + each('k.tabs', 'y', '<button class="{{y.cls}}" onClick="{{y.go}}">{{y.n}}</button>') + '</div><div class="kpad" style="padding-top:12px">' + when('k.t0', '<h3><span>{{d.sn}}</span><em>{{d.sh}}</em></h3><div class="kset">' + SI + '</div>') + when('k.t1', '<h3>{{k.fight}}</h3>' + ISL) + when('k.t2', OB + when('d.hasPick', '<div class="kob" style="margin-top:10px"><i class="{{d.pkIm}}"></i><div><b>{{d.pkN}}</b><span>You choose the relic yourself</span></div></div>')) + '</div><div class="kpad" style="margin-top:auto;padding-bottom:16px">' + BT + '</div></article>')
    return css() + OLD.replace('REEL', '') + f'<style>{kit.CSS}{IMG}{STYLE}{CSS}</style><div class="R {th or "lt"} kr" style="width:100%;min-width:1440px"><div class="kin"><div class="kty">' + each('tries', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}" title="{{x.n}}" aria-label="{{x.n}}"><i class="{{x.im}}"></i></button>') + f'</div><div class="k3"><div><h2>A. The set stands together</h2>{A}</div><div><h2>B. Every star is a row</h2>{B}</div><div><h2>C. Collector’s card</h2>{C}</div></div></div></div><!--SCRIPT-->' + js


BOARDS = [('Relics_Cards_L.dc.html', 'Relic card · three drafts · day', lambda: board(''), 1440, 900), ('Relics_Cards_D.dc.html', 'Relic card · three drafts · night', lambda: board('dk'), 1440, 900)]
