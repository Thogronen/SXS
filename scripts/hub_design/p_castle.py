"""Gear page, second picture (24 Dec, user: show it worn, on a character or mannequin, medieval castle): a castle hall drawn in the game's outlined style. Six mannequins wear the island's armor families (`armory_dress.py`),
you stand in the middle in your own gear. Set texts and helpers come from p_armory. Still a picture: nothing clicks."""
import released
import json, math, os, random, sqlite3
import p_setup as S, p_shrine as A, p_armory as G
from p_one import url
from p_relics3 import HOME
from p_cabinet import F1, F2
INK = '#23212b'; X6 = [122, 308, 494, 946, 1132, 1318]; FLOOR = 536


def hall():
    """The room, 1440 x 900, drawn: block wall, six pointed niches, a tall window behind you, class banners, torches, the ledge everybody stands on."""
    R = random.Random(5); o = []; add = o.append; f = lambda v: f'{v:.0f}'
    def block(x, y, w, h, tones, sw=1.6):
        j = lambda: R.uniform(-1.6, 1.6); r = 5; t = R.choice(tones); p = f'M{f(x+r)} {f(y+j())}L{f(x+w-r+j())} {f(y+j())}Q{f(x+w)} {f(y)} {f(x+w+j())} {f(y+r)}L{f(x+w+j())} {f(y+h-r)}Q{f(x+w)} {f(y+h)} {f(x+w-r)} {f(y+h+j())}L{f(x+r)} {f(y+h+j())}Q{f(x)} {f(y+h)} {f(x+j())} {f(y+h-r)}L{f(x+j())} {f(y+r)}Q{f(x)} {f(y)} {f(x+r)} {f(y)}Z'
        add(f'<path d="{p}" fill="{t}" stroke="#4d4a56" stroke-width="{sw}"/><path d="M{f(x+6)} {f(y+4)}H{f(x+w-8)}" stroke="#fff" stroke-opacity=".17" stroke-width="3" stroke-linecap="round"/><path d="M{f(x+7)} {f(y+h-4)}H{f(x+w-6)}" stroke="#2b2834" stroke-opacity=".2" stroke-width="4" stroke-linecap="round"/>')
        if R.random() < .14: a, b = x + R.uniform(.3, .7) * w, y + 3; add(f'<path d="M{f(a)} {f(b)}l{f(R.uniform(-6,6))} 9 7 6 -3 8" fill="none" stroke="#4d4a56" stroke-width="1.4" stroke-linecap="round" stroke-opacity=".7"/>')
    add('<rect width="1440" height="900" fill="#5a5764"/>')
    wall = ['#8f8b94', '#96929a', '#88848e', '#9c979d', '#918c93']; y = 0; r = 0
    while y < FLOOR:
        x = -R.uniform(20, 90)
        while x < 1440: w = R.uniform(78, 132); block(x + 1, y + 1, w - 2, 42, wall); x += w
        y += 44; r += 1
    arch = lambda c, w, top, bot, k: f'M{f(c-w)} {bot}V{f(top+k)}Q{f(c-w)} {f(top+k*.38)} {c} {f(top)}Q{f(c+w)} {f(top+k*.38)} {f(c+w)} {f(top+k)}V{bot}Z'
    for i, c in enumerate(X6):
        add(f'<path d="{arch(c, 92, 172, FLOOR, 104)}" fill="#c0b9b4" stroke="{INK}" stroke-width="3"/><path d="{arch(c, 90, 175, FLOOR, 104)}" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="2"/>')
        for k in range(8): yy = 282 + k * 34; add(f'<path d="M{c-92} {yy}h13M{c+79} {yy}h13" stroke="#6d6871" stroke-width="2"/>')
        for a in (-.62, -.3, .3, .62): xx = c + a * 92; y0 = 172 + 104 * (abs(a) ** 1.5) * .8; add(f'<path d="M{f(xx)} {f(y0)}L{f(c+a*78)} {f(y0+15)}" stroke="#6d6871" stroke-width="2"/>')
        add(f'<path d="{arch(c, 78, 190, FLOOR, 94)}" fill="url(#nic)" stroke="{INK}" stroke-width="3"/><path d="{arch(c, 78, 190, FLOOR, 94)}" fill="url(#glow)"/>')
        add(f'<path d="M{c-76} {FLOOR}V284Q{c-76} 226 {c} 192L{c} 204Q{c-62} 236 {c-62} 290V{FLOOR}Z" fill="#17151f" fill-opacity=".32"/>')
    # the window behind you
    add(f'<path d="{arch(720, 118, 152, FLOOR, 128)}" fill="#c9c1ba" stroke="{INK}" stroke-width="3"/><path d="{arch(720, 100, 170, 470, 116)}" fill="url(#sky)" stroke="{INK}" stroke-width="3"/>')
    add(f'<clipPath id="wn"><path d="{arch(720, 100, 170, 470, 116)}"/></clipPath><g clip-path="url(#wn)"><path d="M600 430l50-38 34 22 42-46 46 40 36-20 40 32v60H600z" fill="#7fa7b8"/><path d="M600 452l60-24 60 18 58-22 60 20v40H600z" fill="#6b9a86"/><ellipse cx="672" cy="292" rx="44" ry="11" fill="#fff" fill-opacity=".75"/><ellipse cx="776" cy="336" rx="52" ry="12" fill="#fff" fill-opacity=".6"/>'
        + '<path d="M720 160V480M653 160V480M787 160V480" stroke="#23212b" stroke-width="9"/><path d="M720 160V480M653 160V480M787 160V480" stroke="#aaa39f" stroke-width="5"/>' + ''.join(f'<path d="M610 {v}H830" stroke="#23212b" stroke-width="3"/>' for v in (300, 380)) + '</g>'
        + '<path d="M596 470H844v18H596z" fill="#d6cec6" stroke="#23212b" stroke-width="3"/>')
    # torches between the niches
    for x in (215, 401, 1039, 1225):
        add(f'<g transform="translate({x} 206) scale(.82) translate({-x} -325)"><circle cx="{x}" cy="300" r="78" fill="url(#fire)"/><path d="M{x-5} 336h10l-2 46h-6z" fill="#5b4030" stroke="{INK}" stroke-width="2.4"/><path d="M{x-11} 324h22l-4 16h-14z" fill="#4a4d57" stroke="{INK}" stroke-width="2.4"/><path d="M{x-8} 362h16v7h-16z" fill="#6a6e79" stroke="{INK}" stroke-width="2.2"/>'
            f'<path d="M{x-10} 325C{x-19} 308 {x-7} 301 {x-5} 284C{x+3} 291 {x+3} 296 {x+6} 299C{x+8} 296 {x+8} 293 {x+7} 290C{x+18} 303 {x+16} 316 {x+10} 325Z" fill="#f08a2c" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/><path d="M{x-5} 325C{x-10} 314 {x-2} 310 {x-1} 301C{x+7} 309 {x+7} 318 {x+5} 325Z" fill="#ffe07a"/></g>')
    # ledge: carpet, flagstones, blocks below
    add(f'<path d="M0 {FLOOR-14}H1440V{FLOOR+26}H0Z" fill="#b5aeab" stroke="{INK}" stroke-width="3"/>'); x = -30
    while x < 1440: w = R.uniform(90, 140); add(f'<path d="M{f(x)} {FLOOR-14}L{f(720+(x-720)*1.03)} {FLOOR+14}" stroke="#77717a" stroke-width="2"/>'); x += w
    add(f'<path d="M0 {FLOOR+14}H1440V{FLOOR+28}H0Z" fill="#8e8890" stroke="{INK}" stroke-width="3"/><path d="M0 {FLOOR+17}H1440" stroke="#fff" stroke-opacity=".3" stroke-width="2"/>')
    y = FLOOR + 28; low = ['#77737e', '#7e7a84', '#716d78', '#827d86']
    while y < 900:
        x = -R.uniform(20, 90)
        while x < 1440: w = R.uniform(96, 150); block(x + 1, y + 1, w - 2, 48, low); x += w
        y += 50
    add(f'<path d="M604 {FLOOR+16}L624 {FLOOR-22}H816L836 {FLOOR+16}Z" fill="#cbc3bd" stroke="{INK}" stroke-width="3"/><path d="M604 {FLOOR+16}H836V{FLOOR+30}H604Z" fill="#a49da0" stroke="{INK}" stroke-width="3"/><path d="M646 {FLOOR+16}L658 {FLOOR-22}H782L794 {FLOOR+16}V{FLOOR+30}H646Z" fill="#3f5fae"/><path d="M652 {FLOOR+16}L663 {FLOOR-21}M788 {FLOOR+16}L777 {FLOOR-21}M652 {FLOOR+16}V{FLOOR+29}M788 {FLOOR+16}V{FLOOR+29}" stroke="#e2c168" stroke-width="3"/>')
    d = ('<defs><linearGradient id="nic" x2="0" y2="1"><stop stop-color="#3c3947"/><stop offset=".75" stop-color="#575363"/><stop offset="1" stop-color="#4a4655"/></linearGradient><radialGradient id="glow" cy=".45" r=".6"><stop stop-color="#ffcf8a" stop-opacity=".42"/><stop offset="1" stop-color="#ffcf8a" stop-opacity="0"/></radialGradient>'
         '<linearGradient id="sky" x2="0" y2="1"><stop stop-color="#7cc0e4"/><stop offset="1" stop-color="#e4f3ee"/></linearGradient><radialGradient id="fire"><stop stop-color="#ffc56a" stop-opacity=".7"/><stop offset="1" stop-color="#ffb04a" stop-opacity="0"/></radialGradient></defs>')
    return f'<svg class="hl" viewBox="0 0 1440 900" width="1440" height="900">{d}{"".join(o)}</svg>'


CSS = A.CSS[A.CSS.index('.sh *'):A.CSS.index('/* the stone wall */')] + """
.cas{position:relative;width:1440px;height:900px;overflow:hidden;font-family:F2;color:#efece6}.hl{position:absolute;inset:0}
.ray{position:absolute;inset:0;background:linear-gradient(180deg,rgba(24,20,34,.36) 0,transparent 26%),radial-gradient(34% 60% at 50% 36%,rgba(255,250,226,.34),transparent 76%),linear-gradient(180deg,transparent 58%,rgba(20,17,28,.3))}
.fg{position:absolute;background-size:100% 100%;background-repeat:no-repeat}.shd{position:absolute;height:15px;border-radius:50%;background:rgba(24,20,32,.42)}
.bnr{position:absolute;top:150px;width:62px;height:250px;filter:drop-shadow(0 4px 4px rgba(20,16,28,.45))}.bnr svg{position:absolute;inset:0}.bnr .im{position:absolute;left:12px;top:78px;width:38px;height:38px}
.pl{position:absolute;top:576px;height:226px;width:178px;border-radius:9px;background:linear-gradient(176deg,#3c3e49,#2c2d37 60%,#33343f);border:2.5px solid #1d1b25;box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.13),0 5px 0 rgba(24,20,32,.35);padding:9px 11px 0}
.pl:before,.pl:after{content:"";position:absolute;top:7px;width:7px;height:7px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#f3dc9a,#a37b34 70%);box-shadow:0 0 0 1px #1d1b25}.pl:before{left:7px}.pl:after{right:7px}
.pl h3{margin:0 0 5px;font:900 16px/20px F1;text-align:center;color:#f2dfa9}.set+.set{margin-top:7px;padding-top:7px;border-top:1.5px solid #51535f}
.bn{display:grid;grid-template-columns:19px 1fr;gap:7px;font:600 13px/16px F2;margin-bottom:5px}.bn b{width:19px;height:19px;border-radius:5px;background:#565966;color:#fff;font:800 13px/19px F1;text-align:center}.bn.on b{background:#dfe55a;color:#23240c}.bn.on{font-weight:800;color:#f1f4b4}
.pl.me{width:236px}.big{font:900 17px/22px F1;color:#fff;text-align:center;margin:0 0 9px}.wn{display:grid;grid-template-columns:1fr auto;font:800 15px/20px F1;color:#f2dfa9;margin-top:8px}.wn em{font-style:normal;color:#dfe55a}.wn+p{margin:1px 0 5px;font:600 14px/18px F2}.me .wn+p+.bn{color:#b9bac4}.me .big{margin-bottom:6px}
.ft{position:absolute;left:33px;right:33px;top:816px;height:72px;border-radius:12px;background:#262630;border:2.5px solid #1d1b25;box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.1);display:grid;grid-template-columns:repeat(5,163px) 1fr;align-items:center;padding:0 18px 0 8px}
.it{display:grid;grid-template-columns:46px 1fr;gap:7px;align-items:center;white-space:nowrap;font:600 13px/17px F2;color:#b9bac4}.it .im{width:46px;height:46px}.it b{display:block;color:#fff;font:800 14px/19px F1}
.bl{border-left:1.5px solid #474955;padding-left:16px;display:grid;grid-template-columns:auto 1fr 1fr 1fr;grid-auto-flow:column;grid-template-rows:22px 22px;column-gap:13px;font:600 13px/22px F2;white-space:nowrap}.bl span{display:flex;justify-content:space-between;gap:6px}.bl b{color:#a9d886;font-weight:700}.bl strong{font:900 15px/22px F1;color:#fff}.est{padding:0 7px;border:1px dashed #e8b04a;border-radius:999px;font:700 12px/16px F2;font-style:normal;color:#e8b04a;align-self:center;justify-self:start}
"""


def page(isl, row, cls, line, fight):
    con = sqlite3.connect('file:' + released.path('data/sxs_public.db') + '?mode=ro', uri=True); lv = S.P3.data()['isl'][isl]; cap = lv['cap']; off = G.OFF[row]; main = 20500 if row in ('Sorcerer', 'Sage') else 20000
    worth = json.load(open(os.path.join(G.HERE, 'line_worth.json')))[f'{isl}|{line}|{fight}']; names = dict(con.execute('select SuitId,SuitName_en from TbEquipSuitInfo'))
    fam = [(f, [int(k) for k in json.loads(con.execute('select SuitId from TbEquipInfo where ClassId=?', (22000 + f,)).fetchone()[0])]) for f in (131, 132, 133, 134, 135, 137)]; on = {33, 23}
    def bon(s): a, b = G.SETS[s]; return f'<div class="bn{" on" if s in on else ""}"><b>2</b><span>{a}</span></div><div class="bn"><b>4</b><span>{b}</span></div>'
    def fig(n, c, k, floor): w, h = 380 * k, 430 * k; return f'<i class="shd" style="left:{c-62*k:.0f}px;top:{floor-8}px;width:{150*k:.0f}px"></i><i class="fg" style="left:{c-w/2:.0f}px;top:{floor-h*404/430:.0f}px;width:{w:.0f}px;height:{h:.0f}px;background-image:url({url(f"arm_fig_{n}.webp")})"></i>'
    figs = ''.join(fig(f, c, .75, FLOOR - 6) for (f, _), c in zip(fam, X6)) + fig('you', 716, .9, FLOOR - 9)
    pl = ''.join(f'<section class="pl" style="left:{c-89}px">' + ''.join(f'<div class="set"><h3>{names[k]}</h3>{bon(k)}</div>' for k in s) + '</section>' for (_, s), c in zip(fam, X6))
    me = f'<section class="pl me" style="left:602px"><div class="big">You are wearing</div>' + ''.join(f'<div class="wn"><span>{names[k]}</span><em>2 of 4</em></div><p>{G.SETS[k][0].replace("<br>", ", ")}</p><div class="bn"><b>4</b><span>{G.SETS[k][1]}</span></div>' for k in (33, 23)) + '</section>'
    mine = (main + 137, off + 137, 22132, 22632, 23135); top = sorted(((v[0], k) for k, v in worth.items() if isinstance(v, list)), reverse=True)[:5]
    best = lambda i: max((G.SEC[k] for k in json.loads(con.execute('select SecPropTypes from TbEquipInfo where ClassId=?', (i,)).fetchone()[0]) if k in G.SEC), key=lambda k: worth[k][0])
    ft = '<div class="ft">' + ''.join(f'<div class="it"><i class="im e{i}"></i><span><b>{n} +{v}</b>{G.STAT[best(i)]}</span></div>' for i, n, v in zip(mine, ('Staff', 'Off-Hand', 'Helmet', 'Armor', 'Boots'), (158, 155, 152, 155, 150))) + '<div class="bl"><strong>Best lines</strong><em class="est">estimate</em>' + ''.join(f'<span>{G.STAT[k]}<b>+{v}%</b></span>' for v, k in top) + '</div></div>'
    ic = lambda c, on='', t='': f'<div class="ic{" on" if on else ""}"><i class="im {c}"></i>{on and f"<span>{on}{t}</span>"}</div>'; ci = ('Sorcerer', 'Sage', 'Knight', 'Duelist').index(row)
    ban = ''.join(f'<div class="bnr" style="left:{x}px"><svg viewBox="0 0 62 250"><path d="M4 6H58V226L31 204L4 226Z" fill="#3f5fae" stroke="{INK}" stroke-width="3"/><path d="M11 6V211M51 6V211" stroke="#e2c168" stroke-width="3"/><path d="M0 4H62" stroke="{INK}" stroke-width="9" stroke-linecap="round"/><path d="M0 4H62" stroke="#c9a14c" stroke-width="4" stroke-linecap="round"/></svg><i class="im ke{isl}{ci}"></i></div>' for x in ())
    bar = ('<div class="sbar"><div><span class="hm">' + HOME + '</span><span class="tb on">Gear</span><span class="tb">What next</span><span class="tb">Gems</span><div class="en"><button>Edit gear</button></div></div><div>'
           + ''.join(ic(f'ki{i}', S.P3.data()['isl'][i]['n'] if i == isl else '', f'<small>Level {cap}</small>') for i in range(8)) + '<u class="ln"></u>' + ''.join(ic(f'kem ke{isl}{i}', cls if i == ci else '') for i in range(4))
           + '<u class="ln"></u><div class="sg"><span>Bosses</span><span class="on">Packs</span><span>Arena</span></div></div></div>')
    css = S.images() + CSS.replace('F1', F1).replace('F2', F2) + ''.join(f'.e{i}{{background-image:url({G.art(i)})}}' for i in mine)
    return f'<style>{css}</style><div class="cas sh">{hall()}<div class="ray"></div>{ban}{figs}{pl}{me}{ft}{bar}</div>'


BOARDS = [('Gear_Castle_L.dc.html', 'Gear · castle · day', lambda: page(4, 'Sorcerer', 'Magister', 'Shushi', 'packs'), 1440, 900)]
