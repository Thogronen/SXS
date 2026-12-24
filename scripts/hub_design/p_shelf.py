"""The chosen relic card (every star a row), standing beside a real shelf: how the two work together. Cabinet logic (cabinet.js) plus the card's own (p_cards.JS2)."""
import json, os
import kit, wood
from p_one import css, url
from p_pets3 import OLD
from p_setup import STARS_OF
from p_relics3 import each, when
from p_cabinet import images, STYLE, EVS, HERE_, F1, F2
from p_cards import CSS as CARD, JS2, TRY, ISL, SI, ID

CSS = """
.kr .kin{padding-top:36px}.shw{display:grid;grid-template-columns:916px 420px;gap:0 44px}
.shp{height:828px;border-radius:18px;background:var(--panel);box-shadow:0 6px 22px rgba(0,0,0,.16);padding:12px 24px 0 14px}
.shr{display:grid;grid-template-columns:130px 1fr;height:161px;align-items:center}
.shr .ehd{display:grid!important;grid-template-columns:44px 1fr;align-items:center;gap:0 6px;height:60px;padding:0 6px!important;border-radius:12px;transition:background-color .2s;margin-top:-10px}.shr .ehd:hover{background:var(--seg)}.shr .ehd .im{width:44px;height:44px;margin:0}.shr .ehd b{font:800 16.5px/22px F1;white-space:nowrap}.shr .ehd b:after{content:" \\203A";font-weight:900;color:var(--muted)}
.shb{position:relative;height:150px}.shb .kldg{position:absolute;left:0;right:0;top:95px;height:17px;margin:0;filter:drop-shadow(0 6px 5px rgba(0,0,0,.28))}
.shg{position:absolute;inset:0;display:grid;grid-template-columns:repeat(8,1fr);padding:0 14px}
.shg button{position:relative;height:150px}.shg .im{position:absolute;left:50%;top:14px;width:84px;height:84px;margin:0 0 0 -42px;transition:transform .2s;filter:drop-shadow(0 3px 3px rgba(0,0,0,.3))}.shg button:hover .im{transform:translateY(-4px)}
.shg .un .im{opacity:.38;filter:saturate(.45)}.shg .now .im{transform:translateY(-4px)}.shg .now:before{content:"";position:absolute;left:50%;top:0;width:116px;height:106px;margin-left:-58px;background:radial-gradient(closest-side,rgba(255,206,84,.85),rgba(255,206,84,.32) 55%,transparent)}.dk .shg .now:before{background:radial-gradient(closest-side,rgba(228,231,147,.6),rgba(228,231,147,.2) 55%,transparent)}
.shg .rs6{position:absolute;left:0;right:0;top:119px;height:22px;display:flex;align-items:center;justify-content:center}.shg .rsx{width:17px;height:17px;margin:0 -1.5px}.shg .rsx.p6{width:22px;height:22px}
.kc.kb{height:828px}.kc .kshut{position:absolute;right:10px;top:10px;width:34px;height:34px;border-radius:10px;font:700 21px/32px F1!important;text-align:center!important;color:var(--muted);transition:background-color .2s}.kc .kshut:hover{background:var(--seg);color:var(--ink)}.kc.kb .khd{padding:18px 56px 10px 22px}
.klw{position:relative}.kb .klh,.kb .kl{grid-template-columns:88px 1fr 1fr 114px}.kc .kl{height:36px}.kl.kpv2{background:var(--seg)}.klw .kgo{position:absolute;right:5px;top:4px;height:28px;padding:0 12px;border-radius:8px;background:var(--ka);color:var(--kal);font:800 13.5px/28px F1!important;white-space:nowrap}.klw .kgo:hover{filter:brightness(1.15)}
.kob{grid-template-columns:44px 1fr auto;min-height:48px}.kob .chi,.kob .gac{width:44px;height:44px}.kob .bdg{display:flex;gap:5px}.kob .bdg .im{width:33px;height:33px}
.kr .krm{position:absolute;right:16px;bottom:8px;height:32px;padding:0 6px!important;color:var(--red);font:700 14px/32px F1!important}.krm:hover{text-decoration:underline}
.ttp{padding:26px 24px}.ttp h2{margin:0 0 14px;font:900 20px/26px F1}.ttp .tr{display:flex;justify-content:space-between;align-items:center;height:34px;border-bottom:1px solid var(--line);font:600 15.5px/33px F2}.ttp .tr b{white-space:pre;font:800 16px/33px F1}.ttp .te{display:grid;grid-template-columns:40px 1fr 1fr;align-items:center;height:38px;font:800 16px/38px F1;text-align:right}.ttp .te .im{width:28px;height:28px;margin:0}.ttp .te.h{font:600 14.5px/26px F2;color:var(--muted);height:28px;margin-top:16px}
""".replace('F1', F1).replace('F2', F2)

JS3 = JS2.replace('class Component extends Cab', 'class Card extends Cab') + """
const BADGE = [[301], [301, 302], [301, 302, 303], [302, 303, 304]], BNAME = { 301: 'Rare Auroral Badge', 302: 'Epic Auroral Badge', 303: 'Legendary Auroral Badge', 304: 'Mythic Auroral Badge', 311: 'Auroral Elemental Badge' };
class Component extends Card {
  renderVals() {
    const V = super.renderVals(), s = this.state, x = s.rel, own = x == null ? null : s.own[x];
    V.shelf = EL.map((n, e) => ({ n, im: 'im el' + e, items: D.relics.filter(p => p.e === e && p.r <= s.isl).map(p => p.id).sort((a, b) => this.rate(b, s.isl, s.f, s.cls, 0) - this.rate(a, s.isl, s.f, s.cls, 0)).filter((q, i) => i < 8).map(q => ({ n: P[q].n, im: 'im rs r' + q, cls: (s.own[q] == null ? 'un' : '') + (q === x ? ' now' : ''), st: s.own[q] == null ? [] : row5(s.own[q]), go: () => this.setState({ rel: q, pv: null }) })) }));
    if (V.t) { const m = {}; V.t.main.forEach(y => { (m[y.n] = m[y.n] || []).push(y.v); }); V.t.main = Object.keys(m).map(n => ({ n, v: m[n].join('  and  ') })); }
    V.open = x != null; V.closed = !V.open; V.close = () => this.setState({ rel: null, pv: null });
    if (V.open) {
      const p = P[x], sel = s.pv != null ? s.pv : own == null ? 0 : -1;
      V.k.lad.forEach((r, i) => { r.on = i === sel && i !== own; r.set = own == null && !i ? 'I have it' : 'Set ' + (i ? stars(i) : 'no stars'); if (r.on) { r.c = ''; if (!r.cls.includes('kpv2')) r.cls += ' kpv2'; } });
      V.k.mine = own != null; V.k.drop = () => { this.setOwn(x, null); this.setState({ pv: null, rel: x }); };
      V.k.bdg = [...BADGE[p.q], ...(p.q ? [311] : [])].map(b => ({ im: 'im bg' + b, n: BNAME[b] })); V.k.isn = D.isl[p.r].n; V.k.chs = V.k.isn + (p.pk ? ', or a chest where you choose' : '');
    }
    return V;
  }
}
"""
# with nothing open the card's own values must not be asked for
JS3 = JS3.replace("const s = this.state, V = super.renderVals(), x = s.rel, p = P[x]", "const s = this.state, V = super.renderVals(), x = s.rel; if (x == null) { V.k = { stars: [], lad: [], si: [], isl: [], tabs: [], bdg: [] }; V.tries = []; return V; } const p = P[x]")


def board(th, shelf=None, css2='', js=lambda s: s, extra=''):
    P = json.load(open(os.path.join(HERE_, 'relics_cab.json'), encoding='utf-8')); own = {str(k): v[1] for k, v in STARS_OF.items()}
    fix = js; js = open(os.path.join(HERE_, 'cabinet.js'), encoding='utf-8').read().replace('class Component extends', 'class Cab extends')
    js = js.replace('@KIT', kit.JS()).replace('@DATA', json.dumps(P, ensure_ascii=False, separators=(',', ':'))).replace('@OWN', json.dumps(own)).replace('@EVS', json.dumps([e[:3] for e in EVS])) + '\nconst TRY = ' + json.dumps(TRY) + ';' + fix(JS3)
    IMG = images(P) + ''.join(f'.bg{b}{{background-image:url({url(f"items_{b}.png")})}}' for b in (301, 302, 303, 304, 311)); c = wood.NIGHT if th else wood.DAY
    IMG += f'.gac{{display:block;background:url({url("home_piece_GachaChest.png")}) center/contain no-repeat}}' + ''.join(f'.shr:nth-child({i + 1}) .kldg{{background:{wood.uri(wood.plank(748, 17, c, seed=40 + i))}}}' for i in range(5))
    shelf = shelf or '<section class="shp">' + each('shelf', 'e', '<div class="shr"><button class="ehd"><i class="{{e.im}}"></i><b>{{e.n}}</b></button><div class="shb"><i class="kldg"></i><div class="shg">' + each('e.items', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}" title="{{x.n}}" aria-label="{{x.n}}"><i class="{{x.im}}"></i><span class="rs6">' + each('x.st', 'w', '<i class="{{w.cls}}"></i>') + '</span></button>') + '</div></div></div>') + '</section>'
    card = ('<article class="kc kb"><div class="khd"><div class="kpic {{k.qc}}"><i class="{{d.im}}"></i></div><div class="kid" style="flex:1">' + ID + '<b class="{{k.tc}}">{{k.t}}</b></div></div><button class="kshut" onClick="{{close}}" aria-label="Close">×</button><div class="kpad" style="padding:0 12px"><div class="klh"><span></span><span>{{k.s1}}</span><span>{{k.s2}}</span><span>Shards</span></div>'
            + each('k.lad', 'y', '<div class="klw"><button class="{{y.cls}}" onClick="{{y.go}}"><span class="ksr">{{y.z}}' + each('y.im', 'w', '<i class="{{w.cls}}"></i>') + '</span><b>{{y.a}}</b><b>{{y.b}}</b><b>{{y.c}}</b></button>' + when('y.on', '<button class="kgo" onClick="{{k.act}}">{{y.set}}</button>') + '</div>') + '</div><div class="kpad"><div class="kln" style="margin:12px 0 12px"></div><h3><span>{{d.sn}}</span><em>{{d.sh}}</em></h3><div class="kset">' + SI + '</div><div class="kln" style="margin:8px 0 12px"></div><h3>{{k.fight}}</h3>' + ISL
            + '<div class="kln" style="margin:10px 0 10px"></div><h3>How to obtain</h3><div class="kob"><i class="gac"></i><div><b>Aeonic Gacha</b><span>{{k.isn}}</span></div><div class="bdg">' + each('k.bdg', 'b', '<i class="{{b.im}}" title="{{b.n}}"></i>') + '</div></div><div class="kob"><i class="{{d.chIm}}"></i><div><b>{{d.chN}}</b><span>{{k.chs}}</span></div></div></div>' + when('k.mine', '<button class="krm" onClick="{{k.drop}}">Remove</button>') + '</article>')
    tot = '<article class="kc ttp" style="height:828px"><h2>{{t.title}}</h2>' + ''.join(each(f't.{n}', 'y', '<div class="tr"><span>{{y.n}}</span><b>{{y.v}}</b></div>') for n in ('main', 'rest')) + '<div class="te h"><i></i><span>Affinity</span><span>Aegis</span></div>' + each('t.els', 'y', '<div class="te"><i class="{{y.im}}" title="{{y.n}}"></i><b>{{y.a}}</b><b>{{y.b}}</b></div>') + '</article>'
    return css() + OLD.replace('REEL', '') + f'<style>{kit.CSS}{IMG}{STYLE}{CARD}{CSS}{css2}</style><div class="R {th or "lt"} kr" style="width:100%;min-width:1440px"><div class="kin"><div class="shw">{shelf}<div class="{"dk cdk" if css2 else ""}">' + when('open', card) + when('closed', tot) + extra + '</div></div></div></div><!--SCRIPT-->' + js


BOARDS = [('Relics_Shelf_L.dc.html', 'Relic card and shelf · day', lambda: board(''), 1440, 900), ('Relics_Shelf_D.dc.html', 'Relic card and shelf · night', lambda: board('dk'), 1440, 900)]
