"""Pets as a small nature reserve: every pet in its own piece of the hillside, no stands, and under it what the first Pets page told you at a glance: rank, food, what the skill does, four class ratings, where it comes from. Best first. Deep green, not wood (each page has its own material). Pets you don't own hide in tall grass. The tree and your four pets are on the right; a pet's card opens over them and closes to edit them. Everything else is p_pets3; the card and its logic are p_meadow."""
import os
import hill, tiers, p_meadow as M
from core import SPRITES
from p_one import url
from p_pets3 import pets3, F1, F2
from p_relics3 import each, when

NICHE = each('nic', 'p', '<div class="{{p.cls}}"><button class="pcb" onClick="{{p.go}}" aria-label="{{p.n}}, {{p.word}}"><div class="hab" style="background-position:{{p.bx}} -104px"><u class="msh" style="width:{{p.w}}"></u><i class="im {{p.im}}" style="width:{{p.w}};height:{{p.ht}};--dl:{{p.dl}}"></i><u class="pcg"></u><b class="{{p.tc}}">{{p.t}}</b>'
             + when('p.ev', '<em title="From an event"><i class="im cal"></i></em>') + '</div><div class="pck"><b>{{p.rk}}</b></div><span class="pcn"><q>{{p.n}}</q><i class="im {{p.food}}"></i></span><p class="pcx">{{p.l1}}<br>{{p.l2}}</p>'
             + when('p.rated', '<div class="pcr">' + each('p.rates', 'r', '<span class="{{r.cls}}"><i class="im {{r.im}}"></i>{{r.t}}</span>') + '</div>') + when('p.late', '<div class="pcr"><span>{{p.arr}}</span></div>')
             + '<div class="pcw">' + each('p.where', 'w', '<span><i class="im {{w.im}}"></i>{{w.t}}</span>') + '</div></button>'
             + when('p.edit', '<div class="mdt">' + each('p.steps', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}" title="{{x.tip}}" aria-label="{{x.tip}}"><i></i></button>') + '</div>') + '</div>')
BODY = when('mea', '<section class="pca" onClick="{{offHill}}"><div class="pcs">' + NICHE + '</div></section>' + M.CARD)

A, B = M.JS.index('    const L = []' if '    const L = []' in M.JS else '    const pk = s.slot'), M.JS.index('    return V;\n  }\n}\n')
JS = M.JS[:A].replace("e.target.closest('.mp')", "e.target.closest('.pcb,.mdt')") + """    const pk = s.slot, LU = this.lineup(), la = D.pets.filter(p => p.late > s.isl && see(p)), list = all.filter(see).concat(la), SZ = Object.values(D.size), z = Math.min(1, 73 / Math.max(...SZ.map(a => a[1])), 124 / Math.max(...SZ.map(a => a[0])));
    V.nic = list.map((p, ix) => { const own = s.own[p.id], no = own == null, late = p.late > s.isl, t = late ? '–' : T(p), wide = D.size[p.id], K = this.card(p.id, {}), me = pk !== null ? LU[pk] === p.id : p.id === s.pet;
      return { n: p.n, rk: no ? 'Not owned' : RANKS[own], food: K.food, l1: K.l1, l2: K.l2, where: late ? [] : K.where || [], bx: -(330 + (ix * 397) % 1080) + 'px', word: no ? 'Not owned' : RANKS[own], im: 'p' + p.id, w: Math.round(wide[0] * z) + 'px', ht: Math.round(wide[1] * z) + 'px', dl: -((p.id * 7) % 36) / 10 + 's', ev: p.ev, t, tc: 'pct tv' + t + (late ? ' off' : ''), late, arr: late ? D.isl[p.late].n + ' (assumed)' : '', edit: s.edit, rated: !late,
        cls: 'pcc' + (no ? ' un' : ' c' + own) + (me ? ' sel' : '') + (pk !== null && no ? ' pno' : ''), rates: late ? [] : K.rates.map(r => ({ ...r, cls: 'lt' + r.t + (r.cls.includes(' on') ? ' on' : '') })),
        go: s.edit ? () => this.own(p.id, no ? p.c0 : null) : pk !== null ? no ? () => {} : me ? set({ slot: null }) : () => this.put(pk, p.id) : set({ pet: p.id === s.pet ? null : p.id, pv: null, more: false }),
        steps: s.edit ? [...Array(6 - p.c0)].map((_, q) => ({ cls: 'c' + (q + p.c0) + (own === q + p.c0 ? ' mi' : ''), tip: RANKS[q + p.c0], go: () => this.own(p.id, q + p.c0) })) : [] }; });
""" + M.JS[B:]

CSS = """
.pn.off,.pco .me2,.pco .bst{display:none!important}.R .bd.sky{display:none}.tr1.R{background:var(--sky2)!important;isolation:isolate}.tr1.R:before{content:"";position:absolute;inset:0;z-index:-1;background:var(--skb) 0 0/auto 100% repeat-x;transform:scaleX(-1)}
/* the tree, your four and a pet's card are on the right */
.tr1 .me2{left:auto;translate:50% 0}.tr1 .f0{right:199px}.tr1 .f1{right:426px}.tr1 .f2{right:332px}.tr1 .f3{right:67px}.tr1 .bst{left:auto;right:241px;translate:50% 0}
.R>.bd{display:none}
.pca{position:absolute;left:40px;right:500px;top:170px;max-height:700px;box-sizing:border-box;padding:14px 6px 14px 16px;border-radius:18px;background:PANEL;box-shadow:0 14px 34px rgba(10,30,22,.36);display:flex}.pcs{flex:1;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));grid-auto-rows:max-content;gap:11px;overflow-y:auto;overflow-x:hidden;padding:3px 8px 3px 3px;scrollbar-width:thin;scrollbar-color:SCR transparent}
.pcc{position:relative;border-radius:12px;background:TILE;transition:background-color .2s}.pcc:hover{background:TILE2}.pcb{display:block;width:100%;padding:0;text-align:left;border-radius:12px;color:#f1f5ea}.sel{box-shadow:0 0 0 3px #e4e793}
.hab{position:relative;height:82px;border-radius:12px 12px 0 0;overflow:hidden;background-image:var(--skb);background-size:auto 560px}.hab .im{position:absolute;left:50%;bottom:7px;translate:-50% 0;transform-origin:50% 100%;background-position:50% 100%;transition:scale .2s;animation:mbr 3.8s ease-in-out var(--dl) infinite}@keyframes mbr{50%{transform:scaleY(1.028) scaleX(.992)}}.pcb:hover .hab .im{scale:1.05}
.msh{position:absolute;left:50%;translate:-50% 0;bottom:1px;height:14px;border-radius:50%;background:radial-gradient(closest-side,rgba(14,48,36,.62),transparent)}.un .msh{display:none}.un .hab .im{filter:saturate(.75) brightness(.95);opacity:.8;bottom:1px}.un .pcg{position:absolute;left:50%;translate:-50% 0;bottom:-4px;width:104px;height:32px;background:GRASS 0 0/100% 100% no-repeat;filter:GRF}.pcc:nth-child(even).un .pcg{scale:-1 1}
.pct{position:absolute;left:7px;top:7px;min-width:27px;height:25px;padding:0 5px;box-sizing:border-box;border-radius:7px;background:rgba(22,30,25,.82);color:#e6e8dc;font:900 14.5px/25px F1;text-align:center}.pct.pgo{background:#e4e793;color:#2a2a2a}.pct.off{display:none}.hab em{position:absolute;right:7px;top:7px;width:20px;height:20px;border-radius:6px;background:rgba(15,15,17,.84);color:#e6e8dc}.hab em .im{position:static;translate:none;display:block;width:14px;height:14px;margin:3px;animation:none;filter:none!important;opacity:1!important;scale:1!important}
.pck{height:22px;padding:0 10px;font:700 13px/22px F2;color:#fff;background:linear-gradient(rgba(16,14,20,.3),rgba(16,14,20,.3)),var(--s);text-shadow:0 1px 1px rgba(0,0,0,.45)}.pck b{font-weight:700}.un .pck{background:RKN;color:#b9c6b8;text-shadow:none}
.pcn{display:flex;align-items:center;gap:6px;margin:6px 10px 0;font:800 14.5px/19px F1;white-space:nowrap}.pcn q{quotes:none}.pcn q:before,.pcn q:after{content:none}.pcn .im{width:17px;height:17px;flex:none}.sel .pcn q{color:#e4e793}
.pcx{margin:1px 10px 0;font:500 13px/15.5px F2;color:#c9d4c5;white-space:nowrap}.pcr{display:flex;margin:5px 5px 0;height:22px;justify-content:space-between}.pcr>span{display:flex;align-items:center;gap:3px;padding:0 3px;border-radius:7px;font:700 13.5px/22px F2;color:#e3eadc}.pcr .im{width:16px;height:16px;margin:0;flex:none}.pcr .on{background:rgba(8,18,13,.6)}
.pcw{display:flex;gap:10px;margin:4px 10px 0;height:22px;white-space:nowrap}.pcw>span{display:flex;align-items:center;gap:4px;font:500 12.5px/20px F2;color:#b9c6b8;height:20px}.pcw .im{width:16px;height:16px;flex:none}
.mdt{position:absolute;left:0;right:0;top:82px;height:22px;display:flex;justify-content:center;gap:2px;background:#1a231d;z-index:3}.mdt button{padding:4px}.mdt i{display:block;width:14px;height:14px;border-radius:50%;background:var(--s)}.mdt .mi i{box-shadow:0 0 0 2.5px #fff}.mdt button:hover i{scale:1.2}
.pno{pointer-events:none;opacity:.38}.tr1 .me2 .pl{background:radial-gradient(closest-side,rgba(12,48,34,.6),transparent)!important;box-shadow:none!important}.me2.pkd .pt b,.me2.pkd>b{text-decoration:none;background:#e4e793;color:#2a2a2a;text-shadow:none;border-radius:7px;padding:0 8px;width:fit-content;margin-left:auto;margin-right:auto}
/* the panels: the same deep green */
.pn,.mcd,.hwl{--panel:PANEL;--card:PANEL;--kcard:rgba(214,236,208,.1);--ink:#f1f5ea;--muted:#b9c6b8;--line:rgba(214,236,208,.17);--seg:rgba(214,236,208,.12);--flt:STRIP;--sel2:#e4e793;--seli:#2a2a2a;--lk:#d5e2d0;--no:rgba(214,236,208,.12);--nob:rgba(214,236,208,.2);--noi:#b9c6b8;--kno:rgba(214,236,208,.05);--ksh:none;--ln:#55695a;--dkb:#d2d67f;--up:#7fd39b;--bad:#ff9d8e;--red:#ff9d8e;--ob:rgba(8,18,13,.55);--tb:rgba(8,18,13,.55);--raised:rgba(214,236,208,.13);--chip:rgba(214,236,208,.2);--onLine:#e4e793;color:var(--ink)}
.pn{border-radius:16px!important;border-style:solid!important;border-width:22px 11px 10px!important;border-color:transparent!important;box-sizing:border-box;left:40px!important;right:484px!important;height:712px!important;WBORD}.ups .trv{height:524px!important}.uhv{white-space:nowrap}.ups .hd{gap:6px!important}.ups .uhv{gap:3px}.ups .bl.w{padding-top:6px!important;margin-top:6px!important}.ups .bl .cst{margin-top:3px!important}.ups .bl .lv{margin:5px 0!important}.ups .sg>*{line-height:21px!important;padding-top:0!important;padding-bottom:0!important}.mcd{left:auto!important;right:40px;border-radius:16px;border:solid transparent;border-width:26px 14px 12px!important;WBORD;padding:12px 14px 10px!important}.mrm{background:rgba(255,138,122,.16)!important;color:#ffab9e!important}.mrt .kx.on{background:#e4e793!important;color:#2a2a2a!important}.mrb{opacity:.42}.mcd .klt{background:rgba(12,8,8,.6)}.mcd .klt.hi{background:#e4e793!important;color:#2a2a2a!important;width:auto!important;padding:0 6px!important}.pn .kx.on{--i:#2a2a2a;color:#2a2a2a!important}
"""


def night():
    """The hillside after dark: the same picture, moonlit."""
    n = 'pets_hill_night.jpg'; f = os.path.join(SPRITES, n)
    if not os.path.exists(f):
        import numpy as np, random
        from PIL import Image, ImageDraw
        hill.field(); a = np.asarray(Image.open(os.path.join(SPRITES, 'pets_hill_day.jpg')).convert('RGB')).astype(float) / 255; g = a.mean(2, keepdims=True); a = (a * .72 + g * .28) * np.array([.40, .44, .72]) + np.array([.012, .016, .05])
        im = Image.fromarray((a.clip(0, 1) * 255).astype('uint8')); d = ImageDraw.Draw(im); R = random.Random(3); k = im.height / 900
        for _ in range(90): x, y, r = R.uniform(0, im.width), R.uniform(0, 165) * k, R.uniform(.6, 1.5) * k; d.ellipse([x - r, y - r, x + r, y + r], fill=(214, 216, 240) if r > k else (150, 154, 196))
        im.save(f, quality=88, optimize=True)
    return url(n)


def board(th=''):
    h = pets3(th)
    def sub(x, y, n=1):
        nonlocal h; assert h.count(x) == n, (x[:70], h.count(x)); h = h.replace(x, y)
    css = CSS + tiers.CSS + M.CSS[M.CSS.index('.mcd{'):].replace('.mpb .im{animation', '.pcb .im{animation').replace('background:var(--panel);box-shadow:0 10px 30px rgba(0,0,0,.32);', '')
    for k, v in {'WBORD': 'background:PANEL!important;box-shadow:0 14px 34px rgba(10,30,22,.36)!important', 'PANEL': '#1f2b2a' if th else '#2b3d33', 'TILE2': '#364846' if th else '#466051', 'TILE': '#2c3c3a' if th else '#3a5144', 'RKN': '#263432' if th else '#324639', 'SCR': '#5c716c' if th else '#6d8a77', 'STRIP': '#1f2b2a' if th else '#2b3d33', 'GRASS': f'url({hill.piece("Mid_Gras01")})', 'GRF': 'brightness(.62) saturate(.8) hue-rotate(6deg)' if th else 'hue-rotate(-18deg) saturate(.85) brightness(1.06)', 'F1': F1, 'F2': F2}.items(): css = css.replace(k, v)
    css += f'.R{{--skb:url({night() if th else hill.field()});--sky2:{"#2a2350" if th else "#a9cfe0"}}}'
    i = h.index('</style><div class="R '); h = h[:i] + css + h[i:]
    sub('<section class="pn">', BODY.replace('<section class="mcd">', '<section class="mcd dk">') + '<section class="pn dk {{pnc}}">'); sub('class Component extends DCLogic', 'class Pets extends DCLogic')
    x = '<sc-if value="{{edit}}"><span class="veh">Tap a rank on a card. Levels are under your pets.</span></sc-if>'; sub(x, when('hasHint', '<span class="veh">{{barHint}}</span>'))
    return h + JS


BOARDS = [(f'Pets_Case_{s}.dc.html', f'Pets · reserve · {t}', (lambda th=th: board(th)), 1440, 900) for th, s, t in (('', 'L', 'day'), ('dk', 'D', 'night'))]
