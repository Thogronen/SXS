"""Gear page, third picture (24 Dec, user: the armory wall, all five pieces of each family on display, readable; no mannequins): castle wall with six displays, on the right your own five pieces, large.
Pieces as clothes on the character (`armory_dress.py`, `armory_clothes.py`) were tried and dropped by the user. Set texts and helpers come from p_armory. Still a picture: nothing clicks."""
import released
import json, math, os, random, sqlite3
import p_setup as S, p_shrine as A, p_armory as G
from p_one import url
from p_relics3 import HOME
from p_cabinet import F1, F2
INK = '#23212b'; CW, CH = 316, 210; CELLS = [(30 + i % 3 * 328, 166 + i // 3 * 364) for i in range(6)]


def hall():
    """The room, 1440 x 900, drawn: block wall, six pointed niches, a tall window behind you, class banners, torches, the ledge everybody stands on."""
    R = random.Random(5); o = []; add = o.append; f = lambda v: f'{v:.0f}'
    def block(x, y, w, h, tones, sw=1.6):
        j = lambda: R.uniform(-1.6, 1.6); r = 5; t = R.choice(tones); p = f'M{f(x+r)} {f(y+j())}L{f(x+w-r+j())} {f(y+j())}Q{f(x+w)} {f(y)} {f(x+w+j())} {f(y+r)}L{f(x+w+j())} {f(y+h-r)}Q{f(x+w)} {f(y+h)} {f(x+w-r)} {f(y+h+j())}L{f(x+r)} {f(y+h+j())}Q{f(x)} {f(y+h)} {f(x+j())} {f(y+h-r)}L{f(x+j())} {f(y+r)}Q{f(x)} {f(y)} {f(x+r)} {f(y)}Z'
        add(f'<path d="{p}" fill="{t}" stroke="#4d4a56" stroke-width="{sw}"/><path d="M{f(x+6)} {f(y+4)}H{f(x+w-8)}" stroke="#fff" stroke-opacity=".17" stroke-width="3" stroke-linecap="round"/><path d="M{f(x+7)} {f(y+h-4)}H{f(x+w-6)}" stroke="#2b2834" stroke-opacity=".2" stroke-width="4" stroke-linecap="round"/>')
        if R.random() < .14: a, b = x + R.uniform(.3, .7) * w, y + 3; add(f'<path d="M{f(a)} {f(b)}l{f(R.uniform(-6,6))} 9 7 6 -3 8" fill="none" stroke="#4d4a56" stroke-width="1.4" stroke-linecap="round" stroke-opacity=".7"/>')
    add('<rect width="1440" height="900" fill="#5a5764"/>')
    wall = ['#8f8b94', '#96929a', '#88848e', '#9c979d', '#918c93']; y = 0; r = 0
    while y < 900:
        x = -R.uniform(20, 90)
        while x < 1440: w = R.uniform(78, 132); block(x + 1, y + 1, w - 2, 42, wall); x += w
        y += 44; r += 1
    arch = lambda c, w, top, bot, k: f'M{f(c-w)} {bot}V{f(top+k)}Q{f(c-w)} {f(top+k*.38)} {c} {f(top)}Q{f(c+w)} {f(top+k*.38)} {f(c+w)} {f(top+k)}V{bot}Z'
    for x, y in CELLS:
        c = x + CW // 2; w = CW // 2 - 4; low = lambda w, t, k: f'M{c-w} {y+CH}V{t+k}Q{c-w} {t} {c} {t}Q{c+w} {t} {c+w} {t+k}V{y+CH}Z'
        add(f'<path d="{low(w, y, 74)}" fill="#c0b9b4" stroke="{INK}" stroke-width="3"/><path d="{low(w-14, y+13, 70)}" fill="url(#nic)" stroke="{INK}" stroke-width="3"/><path d="{low(w-14, y+13, 70)}" fill="url(#glow)"/>')
        for k in range(4): add(f'<path d="M{c-w+1} {y+92+k*34}h12M{c+w-13} {y+92+k*34}h12" stroke="#6d6871" stroke-width="2"/>')
        for a in (-.7, -.36, .36, .7): xx = c + a * w; yy = y + 74 * a * a * .52; add(f'<path d="M{f(xx)} {f(yy+2)}l{f(-a*9)} 13" stroke="#6d6871" stroke-width="2"/>')
    d = ('<defs><linearGradient id="nic" x2="0" y2="1"><stop stop-color="#3c3947"/><stop offset=".75" stop-color="#575363"/><stop offset="1" stop-color="#4a4655"/></linearGradient><radialGradient id="glow" cy=".45" r=".6"><stop stop-color="#ffcf8a" stop-opacity=".42"/><stop offset="1" stop-color="#ffcf8a" stop-opacity="0"/></radialGradient>'
         '<linearGradient id="sky" x2="0" y2="1"><stop stop-color="#7cc0e4"/><stop offset="1" stop-color="#e4f3ee"/></linearGradient><radialGradient id="fire"><stop stop-color="#ffc56a" stop-opacity=".7"/><stop offset="1" stop-color="#ffb04a" stop-opacity="0"/></radialGradient></defs>')
    return f'<svg class="hl" viewBox="0 0 1440 900" width="1440" height="900">{d}{"".join(o)}</svg>'


CSS = A.CSS[A.CSS.index('.sh *'):A.CSS.index('/* the stone wall */')] + """
.cas{position:relative;width:1440px;height:900px;overflow:hidden;font-family:F2;color:#efece6}.hl{position:absolute;inset:0}
.ray{position:absolute;inset:0;background:linear-gradient(180deg,rgba(24,20,34,.36) 0,transparent 26%),radial-gradient(34% 60% at 50% 36%,rgba(255,250,226,.34),transparent 76%),linear-gradient(180deg,transparent 58%,rgba(20,17,28,.3))}
.fg{position:absolute;background-size:100% 100%;background-repeat:no-repeat}.shd{position:absolute;height:15px;border-radius:50%;background:rgba(24,20,32,.42)}
.g{position:absolute;filter:drop-shadow(0 5px 3px rgba(15,12,22,.55))}
.pl{position:absolute;width:316px;height:140px;border-radius:9px;background:linear-gradient(176deg,#3c3e49,#2c2d37 60%,#33343f);border:2.5px solid #1d1b25;box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.13),0 5px 0 rgba(24,20,32,.35);display:flex;padding:9px 0 0}
.set{flex:1;min-width:0;padding:0 9px 0 11px}.set+.set{border-left:1.5px solid #51535f}.pl h3{margin:0 0 5px;font:900 17px/22px F1;text-align:center;color:#f2dfa9}
.bn{display:grid;grid-template-columns:20px 1fr;gap:7px;font:600 14px/17px F2;margin-bottom:6px}.bn b{width:20px;height:20px;border-radius:5px;background:#565966;color:#fff;font:800 13px/20px F1;text-align:center}.bn.on b{background:#dfe55a;color:#23240c}.bn.on{color:#f1f4b4}.one .bn{width:236px;margin-left:auto;margin-right:auto}
.pan{position:absolute;left:1014px;top:166px;width:396px;height:714px;border-radius:12px;background:linear-gradient(178deg,#34353f,#262630 30%);border:2.5px solid #1d1b25;box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.12),0 5px 0 rgba(24,20,32,.35);padding:14px 20px}
.pan h2{margin:0 0 10px;font:900 20px/26px F1;color:#fff}.act{padding:0 0 6px;border-bottom:1.5px solid #474955}.pan h3{display:flex;align-items:center;margin:0 0 7px;font:900 16px/22px F1;color:#f2dfa9}.act em{margin-left:auto;font-style:normal;color:#dfe55a}
.r{display:grid;grid-template-columns:78px 1fr auto;align-items:center;height:87px;border-bottom:1.5px solid #3b3d48;font:600 14px/20px F2;color:#b9bac4}.r .im{width:64px;height:64px;filter:drop-shadow(0 3px 3px rgba(10,8,16,.5))}.r b{display:block;color:#fff;font:800 17px/23px F1}.r span:last-child{text-align:right;color:#fff}.r .lv{color:#dfe55a}
.bl{margin-top:11px}.bl{display:grid;grid-template-columns:1fr 1fr;column-gap:26px;font:600 14px/21px F2}.bl h3{grid-column:1/3;color:#fff;margin-bottom:3px}.bl div{display:flex;justify-content:space-between}.bl b{color:#a9d886;font-weight:700}.est{margin-left:7px;padding:0 7px;border:1px dashed #e8b04a;border-radius:999px;font:700 12px/16px F2;font-style:normal;color:#e8b04a}
"""


def page(isl, row, cls, line, fight):
    con = sqlite3.connect('file:' + released.path('data/sxs_public.db') + '?mode=ro', uri=True); lv = S.P3.data()['isl'][isl]; cap = lv['cap']; off = G.OFF[row]; main = 20500 if row in ('Sorcerer', 'Sage') else 20000
    worth = json.load(open(os.path.join(G.HERE, 'line_worth.json')))[f'{isl}|{line}|{fight}']; names = dict(con.execute('select SuitId,SuitName_en from TbEquipSuitInfo'))
    fam = [(f, [int(k) for k in json.loads(con.execute('select SuitId from TbEquipInfo where ClassId=?', (22000 + f,)).fetchone()[0])]) for f in (131, 132, 133, 134, 135, 137)]; on = {23}; full = {23}
    def bon(s): a, b = G.SETS[s]; return f'<div class="bn{" on" if s in on else ""}"><b>2</b><span>{a}</span></div><div class="bn{" on" if s in full else ""}"><b>4</b><span>{b}</span></div>'
    used = set()
    def g(i, x, y, w, h): used.add(i); return f'<i class="im g e{i}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"></i>'
    body = ''.join(g(main + f, x + 22, y + 40, 88, 156) + g(22000 + f, x + 222, y + 46, 76, 64) + g(23000 + f, x + 128, y + 138, 76, 66) + g(22500 + f, x + 102, y + 18, 124, 118) + g(off + f, x + 216, y + 122, 84, 74)
                   + f'<section class="pl{" one" if len(s) == 1 else ""}" style="left:{x}px;top:{y+CH}px">' + ''.join(f'<div class="set"><h3>{names[k]}</h3>{bon(k)}</div>' for k in s) + '</section>' for (f, s), (x, y) in zip(fam, CELLS))
    mine = (main + 137, off + 132, 22132, 22632, 23132); used.update(mine)
    top = sorted(((v[0], k) for k, v in worth.items() if isinstance(v, list)), reverse=True)[:5]
    best = lambda i: max((G.SEC[k] for k in json.loads(con.execute('select SecPropTypes from TbEquipInfo where ClassId=?', (i,)).fetchone()[0]) if k in G.SEC), key=lambda k: worth[k][0])
    n2 = G.SETS[23]
    ft = (f'<div class="pan"><h2>Your gear</h2><div class="act"><h3>{names[23]}<em>4 of 4</em></h3><div class="bn on"><b>2</b><span>{n2[0].replace("<br>", ", ")}</span></div><div class="bn on"><b>4</b><span>{n2[1]}</span></div></div>'
          + ''.join(f'<div class="r"><i class="im e{i}"></i><span><b>{n}</b>Best second stat</span><span><b class="lv">+{v}</b>{G.STAT[best(i)]}</span></div>' for i, n, v in zip(mine, ('Staff', 'Off-Hand', 'Helmet', 'Armor', 'Boots'), (158, 155, 152, 155, 150)))
          + '<div class="bl"><h3>Best lines for packs<em class="est">estimate</em></h3>' + ''.join(f'<div>{G.STAT[k]}<b>+{v}%</b></div>' for v, k in top) + '</div></div>')
    ic = lambda c, on='', t='': f'<div class="ic{" on" if on else ""}"><i class="im {c}"></i>{on and f"<span>{on}{t}</span>"}</div>'; ci = ('Sorcerer', 'Sage', 'Knight', 'Duelist').index(row)
    bar = ('<div class="sbar"><div><span class="hm">' + HOME + '</span><span class="tb on">Gear</span><span class="tb">What next</span><span class="tb">Gems</span><div class="en"><button>Edit gear</button></div></div><div>'
           + ''.join(ic(f'ki{i}', S.P3.data()['isl'][i]['n'] if i == isl else '', f'<small>Level {cap}</small>') for i in range(8)) + '<u class="ln"></u>' + ''.join(ic(f'kem ke{isl}{i}', cls if i == ci else '') for i in range(4))
           + '<u class="ln"></u><div class="sg"><span>Bosses</span><span class="on">Packs</span><span>Arena</span></div></div></div>')
    css = S.images() + CSS.replace('F1', F1).replace('F2', F2) + ''.join(f'.e{i}{{background-image:url({G.art(i)})}}' for i in sorted(used))
    return f'<style>{css}</style><div class="cas sh">{hall()}<div class="ray"></div>{body}{ft}{bar}</div>'


BOARDS = [('Gear_Wall_L.dc.html', 'Gear · armory wall · day', lambda: page(4, 'Sorcerer', 'Magister', 'Shushi', 'packs'), 1440, 900)]
