"""Skills page, first picture: the Goddess Statue with your four Techniques beside her and your four Charms on the altar, and every skill of the class on pale stone shelves, best first. Material of this page: stone.
Tiers: skill_rate.mjs (how much more a random set does with the skill than without, on our own fight engine, not checked against the game). A still picture: nothing clicks yet."""
import json, os
from PIL import Image, ImageOps
import kit, tiers, p_setup as S
from core import SPRITES
from p_one import trim, url
from p_relics3 import HOME
from p_cabinet import DOWN, F1, F2
HERE = os.path.dirname(os.path.abspath(__file__)); SCR = r'C:\Users\Thomas\AppData\Local\Temp\claude\s\716218162786\scratchpad'
KEY, FIGHT = '1|Shushi', 'c0'
MINE = [10004, 10001, 10036, 10072], [10512, 10502, 10522, 10555]
NOTOWN = {10041, 10019, 10060, 10578, 10583}      # example
NORATE = {10003}      # the engine gives it no hits: not rated until that is looked at
CUT = [('S', .2), ('A', .06), ('B', -.03), ('C', -9)]


def scene():
    """The altar under the open sky, wide: the game's own painting, mirrored to both sides so it has no seams."""
    n = 'skills_shrine_day.jpg'; f = os.path.join(SPRITES, n)
    if not os.path.exists(f):
        a = Image.open(os.path.join(SCR, 'BG_Goddess.png')).convert('RGB'); w, h = 1016, 1344; m = ImageOps.mirror(a); o = Image.new('RGB', (2000, h))
        x = 1639 - 508
        for k in range(-2, 2): o.paste(a if k % 2 == 0 else m, (x + k * w, 0))
        o.crop((0, 94, 2000, 1344)).save(f, quality=88)
    g = 'skills_goddess.webp'; f = os.path.join(SPRITES, g)
    if not os.path.exists(f): i = Image.open(os.path.join(SCR, 'ImgGoddess.png')).convert('RGBA'); i.crop(i.getbbox()).save(f, quality=90)
    return n, g


def elements(ids):
    """The first element in a Technique's own text; Physical, heals and boosts have none."""
    import re
    tx = json.load(open(os.path.join(S.SXS, 'data', 'text', 'resolved_keys.json'), encoding='utf-8'))['keys']; o = {}
    for i in map(int, ids): o[i] = [S.ELEM.index(e) for e in re.findall(r'(Wind|Water|Fire|Light|Dark) (?:Doom )?DMG', re.sub('<[^>]+>', '', tx[f'item_{i}_func_desc']['5eaa2fd3']))][:1]
    return o


CSS = """
.sh{position:relative;width:1440px;height:900px;overflow:hidden;background:#8fb9e6 url(SKY) 0 0/1440px 900px;font-family:F2;color:#2f2d3a}
.sh *{box-sizing:border-box}.sh .im{display:block;background-position:50% 50%;background-size:contain;background-repeat:no-repeat}.sh button{border:0;background:none;padding:0;font:inherit;color:inherit}
.sbar{position:absolute;left:40px;right:40px;top:22px;height:126px;border-radius:18px;background:#2a2a2a;color:#ededea;box-shadow:0 4px 16px rgba(12,16,22,.34)}.sbar>div{display:flex;align-items:center;padding:0 16px;height:58px}.sbar>div+div{border-top:1px solid #3b3b39;height:67px}
.sbar .hm{width:38px;height:38px;border-radius:50%;margin-right:12px;display:flex;align-items:center;justify-content:center;background:rgba(255,255,255,.13)}.sbar .tb{padding:0 20px;font:800 17px/58px F1;color:#c4c4bf}.sbar .tb.on{color:#e4e793;background:linear-gradient(#dfe55a,#dfe55a) 0 100%/100% 4px no-repeat}
.sbar .en{margin-left:auto;display:flex;align-items:center;gap:22px;font:700 14.5px/34px F2}.sbar .en i{display:inline-block;width:32px;height:18px;border-radius:9px;background:#55554f;vertical-align:-4px;margin-right:9px;position:relative}.sbar .en i:after{content:"";position:absolute;left:3px;top:3px;width:12px;height:12px;border-radius:50%;background:#ededea}.sbar .en button{padding:0 16px;border-radius:9px;background:#434343}
.sbar .ic{display:flex;align-items:center;height:44px;padding:0 6px;border-radius:10px}.sbar .ic .im{width:34px;height:34px;border-radius:50%}.sbar .ic.on{background:#e4e793;color:#2a2a2a;padding:0 12px 0 6px;gap:8px;font:800 14px/17px F2}.sbar .ic small{display:block;font:600 13px/15px F2}.sbar .ln{width:1px;height:28px;background:#4a4a47;margin:0 18px}
.sbar .sg{display:flex;gap:2px;height:40px;border-radius:10px;background:#3a3a38;font:700 14.5px/40px F2}.sbar .sg span{padding:0 15px;border-radius:9px;display:flex;align-items:center;gap:6px;white-space:nowrap}.sbar .sg .on{background:#e4e793;color:#2a2a2a}
/* the stone wall */
.wal{position:absolute;left:40px;top:170px;width:908px;height:700px;border-radius:16px;padding:14px 18px 0;background:linear-gradient(180deg,#c3c1d1,#aeacc1);box-shadow:inset 0 0 0 3px #d9d8e3,inset 0 0 0 5px #9391a8,0 14px 34px rgba(30,40,70,.34)}
.hd{display:flex;align-items:center;height:32px;gap:10px;padding:0 4px}.hd h2{margin:0;font:900 18px/32px F1}.hd span{font:600 14.5px/32px F2;color:#4d4a5e}.hd .wk{margin-left:auto;display:flex;align-items:center;gap:7px;font:700 14.5px/28px F2;color:#2f2d3a}.hd .wk .im{width:26px;height:26px;border-radius:50%;background-color:#24222e;background-size:19px!important}.hd .wk .im+em{margin-right:14px}.hd .wk em{font-style:normal;font-weight:800}.up{color:#37610c!important}.dn{color:#a3271f!important}
.shf{position:relative;height:146px;margin-bottom:6px;display:grid;grid-template-columns:repeat(10,1fr);padding:0 6px;background:linear-gradient(180deg,#8c8aa3 0,#a3a1b7 26px,#b1afc3 92px);border-radius:8px 8px 4px 4px}
.shf:before{content:"";position:absolute;left:-4px;right:-4px;top:88px;height:58px;border-radius:4px;background:linear-gradient(180deg,#f0eff5 0,#e3e2eb 9px,#8f8da6 10px,#cfcdda 12px,#c2c0d0 100%);box-shadow:0 4px 6px rgba(40,38,62,.3)}
.sk{position:relative;text-align:center}.sk .rg{position:absolute;left:50%;top:13px;width:76px;height:76px;margin-left:-38px;filter:drop-shadow(0 4px 3px rgba(35,32,56,.42))}.sk .rg .im{position:absolute}.sk .rg .q{inset:0}.sk .rg .p{inset:9px;border-radius:50%;background-color:#24222e;overflow:hidden}
.sk b.tvS,.sk b.tvA,.sk b.tvB,.sk b.tvC,.sk b.nr{position:absolute;left:3px;top:8px;z-index:2}.sk b.nr{min-width:21px;height:20px;border-radius:6px;background:rgba(15,15,17,.84);color:#a8a8a4;font:800 12.5px/20px F1}
.sk .el{position:absolute;right:3px;top:67px;width:26px;height:26px;z-index:2;border-radius:50%;background-color:#24222e;background-size:19px!important;box-shadow:0 0 0 1.5px #d9d8e3}.sk .ar{position:absolute;right:2px;top:7px;z-index:2;padding:0 5px;border-radius:6px;background:rgba(246,246,250,.94);font:800 12.5px/19px F1}
.sk q{quotes:none;position:absolute;left:1px;right:1px;top:101px;height:36px;display:flex;align-items:center;justify-content:center;font:700 14px/17px F2;color:#2f2d3a}.sk.no .rg{filter:grayscale(1) opacity(.5)}.sk.no q{color:#5f5c72}.sk.me:before{content:"";position:absolute;left:50%;top:12px;width:78px;height:78px;margin-left:-39px;border-radius:50%;box-shadow:0 0 0 2px #fff,0 0 12px 4px rgba(255,255,255,.7)}
/* the statue and your set */
.gd{position:absolute;left:1021px;top:196px;width:318px;height:403px;background:url(GOD) 50% 100%/contain no-repeat;filter:drop-shadow(0 6px 10px rgba(50,60,100,.35))}
.my{position:absolute;width:108px;margin-left:-54px;text-align:center}.my .rg{position:relative;display:block;width:84px;height:84px;margin:0 auto;filter:drop-shadow(0 5px 6px rgba(20,28,60,.45))}.my .rg .im{position:absolute}.my .q{inset:0}.my .p{inset:10px;border-radius:50%;background-color:#24222e}.my span{display:inline-block;margin-top:3px;padding:0 9px;border-radius:8px;background:rgba(32,32,40,.84);color:#f3f3ee;font:700 14px/22px F2;white-space:nowrap}.my.c .rg{width:66px;height:66px}.my.c .p{inset:8px}.my.c span{font-size:13px;white-space:normal;line-height:16px;padding:3px 7px}
.tip{position:absolute;left:978px;right:40px;bottom:30px;height:50px;border-radius:12px;padding:0 14px;display:flex;align-items:center;gap:9px;background:#2a2a2a;color:#ededea;font:600 14.5px/20px F2;box-shadow:0 6px 18px rgba(20,28,60,.35)}.tip b{font-weight:800;color:#e4e793}.tip .im{width:32px;height:32px;border-radius:50%}
"""


def page():
    bg, gd = scene(); f = S.facts(); R = json.load(open(os.path.join(HERE, 'skills_rate.json'), encoding='utf-8'))[f'{KEY}|{FIGHT}']; foe = f['foe']['c'][0]; te = elements(R['tech']); eff = dict(map(tuple, foe[2]))
    import sqlite3; con = sqlite3.connect('file:' + os.path.join(S.SXS, 'data', 'sxs.db') + '?mode=ro', uri=True); nm = lambda i: con.execute('select name from items where id=?', (i,)).fetchone()[0]
    E = S.ELEM; q0 = {'Blue': 0, 'Purple': 1, 'Orange': 2}; css = {}
    def pic(i):
        q = 2 if i in MINE[0] + MINE[1] else q0[con.execute('select quality from items where id=?', (i,)).fetchone()[0]]
        if i in S.XT or i in S.XCH: c = f'x{i}'
        else: c = f'y{i}'; css[c] = trim(f'items/{i}')
        return f'<div class="rg"><i class="im q qr{q}"></i><i class="im p {c}"></i></div>'
    def cell(i, v, charm):
        t = next(a for a, c in CUT if v >= c); e = (te.get(i) or [None])[0]; k = eff.get(e)
        return (f'<div class="sk{" no" if i in NOTOWN else ""}{" me" if i in MINE[charm] else ""}">' + ('<b class="nr" title="Not rated yet">?</b>' if i in NORATE else f'<b class="tv{t}">{t}</b>')
                + (f'<em class="ar {"up" if k > 1 else "dn"}" style="font-style:normal">{"▲" if k > 1 else "▼"}</em>' if k else '') + pic(i) + (f'<i class="im el z{E[e]}"></i>' if e is not None else '') + f'<q>{nm(i)}</q></div>')
    def shelves(d, charm):
        l = sorted(((int(i), v) for i, v in d.items()), key=lambda x: (x[0] in NORATE, -x[1]))
        return ''.join('<div class="shf">' + ''.join(cell(i, v, charm) for i, v in l[a:a + 10]) + '</div>' for a in range(0, len(l), 10)), len(l)
    T, nt = shelves(R['tech'], 0); C, nc = shelves(R['charm'], 1); own = lambda d: sum(int(i) not in NOTOWN for i in d)
    wk = ''.join(f'<span>{"Weak to" if v > 1 else "Resists"}</span><i class="im z{E[e]}"></i><em>{E[e]}</em>' for e, v in foe[2])
    ic = lambda c, on='', t='': f'<div class="ic{" on" if on else ""}"><i class="im {c}"></i>{on and f"<span>{on}{t}</span>"}</div>'
    bar = ('<div class="sbar"><div><span class="hm">' + HOME + '</span><span class="tb on">Skills</span><span class="tb">Best sets</span><span class="tb">Wishes</span><div class="en"><span><i></i>Owned only</span><button>Edit skills</button></div></div><div>'
           + ''.join(ic(f'ki{i}', 'Cinder Ridge' if i == 1 else '', '<small>Level 70</small>') for i in range(8)) + '<u class="ln"></u>' + ''.join(ic(f'kc{i}', 'Sorcerer' if i == 0 else '') for i in range(4))
           + f'<u class="ln"></u><div class="sg"><span>Bosses</span><span>Packs</span><span>Arena</span><span class="on">{foe[1]} {DOWN}</span></div></div></div>')
    pos = [(1018, 262), (1018, 408), (1342, 262), (1342, 408)]
    my = ''.join(f'<div class="my" style="left:{x}px;top:{y}px">{pic(i)}<span>{nm(i)}</span></div>' for i, (x, y) in zip(MINE[0], pos)) + ''.join(f'<div class="my c" style="left:{1012 + k * 112}px;top:636px">{pic(i)}<span>{nm(i)}</span></div>' for k, i in enumerate(MINE[1]))
    out, inn = 10004, 10000
    tip = f'<div class="tip"><span>Best swap here:</span><i class="im x{out}"></i>{nm(out)}<span>→</span><i class="im x{inn}"></i><b>{nm(inn)}</b></div>'
    html = (f'<div class="sh">{bar}<section class="wal"><div class="hd"><h2>Techniques</h2><span>{own(R["tech"])} of {nt}</span><div class="wk">{wk}</div></div>{T}<div class="hd"><h2>Charms</h2><span>{own(R["charm"])} of {nc}</span></div>{C}</section><div class="gd"></div>{my}{tip}</div>')
    st = CSS.replace('F1', F1).replace('F2', F2).replace('SKY', url(bg)).replace('GOD', url(gd))
    # a Charm outside the set sheet still has its square frame: show the part inside it
    return '<style>' + S.images() + tiers.CSS + st + ''.join(f'.sh .{k}{{background-image:url({u});{"background-size:122%" if int(k[1:]) > 10499 else ""}}}' for k, u in css.items()) + '</style>' + html


BOARDS = [('Skills_Shrine_L.dc.html', 'Skills · goddess statue · day', page, 1440, 900)]
