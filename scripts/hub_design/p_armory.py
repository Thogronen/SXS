"""Gear page, first picture (24 Dec): a stone armory. One steel stand per armor family of the island, with the class's own five pieces on it and the one or two sets it can carry; your own stand on the right.
Only Divine pieces carry a set (TbEquipInfo.SuitId), from Expert rank on; a family rolls one of its two sets. Sets are not rated yet, so no tiers here. Families named DNT are left out. Still a picture: nothing clicks."""
import released
import json, os, sqlite3
import numpy as np
from PIL import Image
import p_setup as S, p_shrine as A
from p_one import url
from p_relics3 import HOME
from p_cabinet import F1, F2
HERE = os.path.dirname(os.path.abspath(__file__)); SP = A.SPRITES
OFF = {'Sorcerer': 24400, 'Sage': 24900, 'Knight': 23400, 'Duelist': 23900}
# the game's own texts, shortened: set -> 2 pieces, 4 pieces
SETS = {21: ('Block Rate +10%<br>Base DEF +25%', 'A block has a 30% chance to heal you'), 22: ('Base HP +25%<br>Base SPD +25%', 'Start with a Voltjaw Beast for 5 turns'),
        23: ('Crit Rate +10%<br>Base ATK +25%', 'A deadly hit makes you strike back 3 times'), 24: ('Base ATK +25%<br>Base DEF +25%', 'You cannot be pushed or pulled'),
        25: ('Block Pen +10%<br>Base HP +25%', '40% a turn to remove a debuff'), 26: ('Crit Rate +10%<br>Base SPD +25%', 'You can move further'),
        27: ('Base HP +25%<br>Base SPD +25%', 'Healing an ally can speed up their turn'), 28: ('Crit Rate +10%<br>Base ATK +25%', 'A kill heals you, twice a turn'),
        29: ('Base DEF +25%<br>Base SPD +25%', '30% a turn to speed up your best ATK ally'), 30: ('Damage taken -5%<br>Base HP +25%', 'When a summon goes, a Technique is ready sooner'),
        33: ('Damage +5%<br>Damage taken -5%', 'Hits have a 60% chance to send a shark')}
STAT = {'EM': 'Elemental Mastery', 'bATK': 'Base ATK', 'KR': 'Physical RES', 'crit': 'Crit Rate', 'ATK': 'ATK', 'bHP': 'Base HP', 'ER': 'Elemental RES', 'HP': 'HP', 'DEF': 'DEF', 'SPD': 'SPD', 'KM': 'Physical Mastery', 'block': 'Block Rate', 'bDEF': 'Base DEF', 'bSPD': 'Base SPD', 'critPow': 'Crit DMG'}
SEC = {'Attack': 'ATK', 'Speed': 'SPD', 'ElementMaster': 'EM', 'KongFuMaster': 'KM', 'ElementResistance': 'ER', 'KongFuResistance': 'KR', 'MaxHp': 'HP', 'Defence': 'DEF', 'CritRatePercentValue': 'crit'}


def art(i):
    f = f'arm_{i}.webp'; o = os.path.join(SP, f)
    if not os.path.exists(o): im = Image.open(os.path.join(S.SXS, 'data', 'icons', 'equipment', f'{i}.png')).convert('RGBA'); im = im.crop(im.getchannel('A').point(lambda a: 255 if a > 40 else 0).getbbox()); im.thumbnail((232, 232), Image.LANCZOS); im.save(o, quality=88, alpha_quality=92, method=6)
    return url(f)


def wall():
    """Cut stone, one tile of 480 x 384: four courses, blocks half a block apart, chiselled edges."""
    n = 'armory_wall.webp'; f = os.path.join(SP, n)
    if not os.path.exists(f):
        rng = np.random.default_rng(11); W, H, bw, bh = 960, 768, 320, 192; o = np.zeros((H, W, 3)); y, x = np.mgrid[0:H, 0:W]
        def soft(s):
            g = rng.normal(0, 1, (H // s, W // s)); g = np.pad(g, 1, mode='wrap'); im = Image.fromarray(g.astype('float32')).resize(((W // s + 2) * s, (H // s + 2) * s), Image.BICUBIC); return np.asarray(im)[s:s + H, s:s + W]
        big, mid, fine = soft(64), soft(12), rng.normal(0, 1, (H, W))
        for r in range(H // bh):
            for c in range(W // bw):
                X = (x - c * bw - (r % 2) * bw // 2) % W; Y = y - r * bh; m = (X < bw) & (Y >= 0) & (Y < bh); t = rng.uniform(-9, 9); d = np.minimum(np.minimum(X, bw - 1 - X), np.minimum(Y, bh - 1 - Y)) + mid * 1.1
                v = 134 + t + big * 5 + mid * 2.6 + fine * 2.2 + np.where((Y < 11) & (d > 4), 13, 0) + np.where((bh - Y < 11) & (d > 4), -15, 0) + np.where(d <= 4, -42, 0)
                for k, q in enumerate((.96, 1.0, 1.05)): o[..., k][m] = (v * q)[m]
        Image.fromarray(np.clip(o, 0, 255).astype('uint8')).save(f, quality=86)
    return url(n)


CSS = A.CSS[A.CSS.index('.sh *'):A.CSS.index('/* the stone wall */')] + """
.arm{position:relative;width:1440px;height:900px;overflow:hidden;font-family:F2;color:#23282f;background:#868c93 url(WALL) 0 0/480px 384px}
.lit{position:absolute;inset:0;background:radial-gradient(48% 74% at 32% 30%,rgba(255,240,212,.4),transparent 74%),radial-gradient(26% 60% at 86% 34%,rgba(255,238,206,.42),transparent 74%),linear-gradient(180deg,transparent 60%,rgba(22,28,38,.34))}
.nic{position:absolute;width:304px;height:348px}
.hol{position:absolute;left:7px;right:7px;top:0;height:214px;border-radius:152px 152px 0 0/96px 96px 0 0;background:radial-gradient(60% 62% at 50% 34%,rgba(255,232,190,.5),transparent 78%),linear-gradient(180deg,#4a525d,#6d757f 74%,#565e69);box-shadow:inset 0 14px 22px rgba(12,16,24,.6),inset 9px 0 14px rgba(12,16,24,.34),inset -9px 0 14px rgba(12,16,24,.34),0 0 0 6px #a5abb2,0 0 0 7px #5e666f,0 3px 0 7px rgba(255,255,255,.2)}
.pole{position:absolute;left:50%;width:10px;margin-left:-5px;border-radius:4px;background:linear-gradient(90deg,#4a525c,#dfe5eb 38%,#99a2ac 60%,#434b55)}.arml{position:absolute;height:8px;border-radius:4px;background:linear-gradient(180deg,#e1e7ec,#8b949e 55%,#454d57);box-shadow:0 3px 4px rgba(12,16,24,.4)}.foot{position:absolute;left:50%;height:12px;border-radius:7px 7px 2px 2px;background:linear-gradient(180deg,#cfd6dd,#69727d 60%,#3f4751);box-shadow:0 5px 7px rgba(12,16,24,.5)}
.g{position:absolute;filter:drop-shadow(0 5px 4px rgba(12,16,24,.5))}
.stl{position:absolute;color:#1f252c;background:repeating-linear-gradient(90deg,rgba(255,255,255,.07) 0 1px,transparent 1px 3px),linear-gradient(178deg,#e6eaee,#b9c0c8 48%,#ccd2d9 53%,#a2aab4);border:1px solid #424a54;border-radius:5px;box-shadow:inset 0 0 0 1px rgba(255,255,255,.55),0 4px 7px rgba(12,16,24,.45)}
.stl:before,.stl:after{content:"";position:absolute;top:7px;width:7px;height:7px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#fff,#59626d 75%)}.stl:before{left:6px}.stl:after{right:6px}
.pla{left:0;right:0;top:220px;height:128px;display:flex}.st{flex:1;min-width:0;padding:7px 10px 0 12px}.st+.st{border-left:1px solid rgba(40,48,58,.4);box-shadow:inset 1px 0 0 rgba(255,255,255,.5)}.st h3{margin:0 0 5px;font:900 16px/20px F1;text-align:center;white-space:nowrap}
.bn{display:grid;grid-template-columns:20px 1fr;gap:6px;font:600 13px/16px F2;margin-bottom:5px}.bn b{width:20px;height:20px;border-radius:5px;background:#4b545f;color:#fff;font:800 13px/20px F1;text-align:center;margin-top:1px}.bn.on b{background:#dfe55a;color:#23240c;box-shadow:0 0 0 1.5px #23240c}.bn.on{font-weight:800}
.st.one .bn{width:250px;margin-left:auto;margin-right:auto}
/* your own stand */
.you{position:absolute;left:1000px;top:172px;width:400px;height:302px}.you .hol{height:302px;border-radius:200px 200px 4px 4px/110px 110px 4px 4px}
.pan{position:absolute;left:1000px;top:492px;width:400px;height:390px;border-radius:14px;background:#262b32;color:#eceff2;box-shadow:0 10px 24px rgba(12,16,24,.45);padding:12px 20px}
.pan h2{margin:0;font:900 18px/26px F1}.pan h2+div{margin-top:3px}.lnr{display:grid;grid-template-columns:140px 1fr 54px;align-items:center;height:27px;font:600 14.5px/20px F2}.lnr u{height:8px;border-radius:4px;background:#3c434c;overflow:hidden}.lnr u i{display:block;height:100%;border-radius:4px;background:linear-gradient(90deg,#8fa3b6,#d7e1ea)}.lnr b{text-align:right;color:#a9d886;font-weight:700}
.sec{margin-top:10px;padding-top:10px;border-top:1px solid #414953}.scr{display:grid;grid-template-columns:28px 78px 58px 1fr;align-items:center;height:30px;font:600 14.5px/20px F2;color:#c3cad1}.scr .im{width:22px;height:22px}.scr b{color:#fff;font-weight:700}.scr em{font:800 14.5px/20px F1;color:#e4e793}.scr b:last-child{text-align:right}.sec h2 small{float:right;font:600 13.5px/26px F2;color:#aab2ba}.est{display:inline-block;margin-left:10px;padding:0 7px;border:1px dashed #e8b04a;border-radius:999px;font:700 12px/16px F2;font-style:normal;color:#e8b04a;vertical-align:2px}
"""


def page(isl, row, cls, line, fight):
    con = sqlite3.connect('file:' + released.path('data/sxs_public.db') + '?mode=ro', uri=True); lv = S.P3.data()['isl'][isl]; cap = lv['cap']; off = OFF[row]
    main = 20500 if row in ('Sorcerer', 'Sage') else 20000; worth = json.load(open(os.path.join(HERE, 'line_worth.json')))[f'{isl}|{line}|{fight}']; fam = []
    for i, su in con.execute('select ClassId,SuitId from TbEquipInfo where SuitId is not null and LevelLimit=? and ClassId between ? and ? order by ClassId', (cap, main, main + 499)):
        s = [int(k) for k in json.loads(su)]
        if all(k in SETS for k in s): fam.append((i - main, s))
    names = dict(con.execute('select SuitId,SuitName_en from TbEquipSuitInfo')); used = set()
    def g(i, x, y, w, h, rot=0): used.add(i); return f'<i class="im g e{i}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px{f";rotate:{rot}deg" if rot else ""}"></i>'
    worn = {fam[5][0]: 2, fam[1][0]: 2}; on = {33, 23}
    def bon(s):
        a, b = SETS[s]; return f'<div class="bn{" on" if s in on else ""}"><b>2</b><span>{a}</span></div><div class="bn"><b>4</b><span>{b}</span></div>'
    def niche(n, f, s):
        x, y = 40 + n % 3 * 316, 172 + n // 3 * 362
        return (f'<section class="nic" style="left:{x}px;top:{y}px"><div class="hol"></div><div class="pole" style="top:44px;height:156px"></div><div class="arml" style="left:52px;top:92px;width:200px"></div><div class="foot" style="top:196px;width:236px;margin-left:-118px"></div>'
                + g(main + f, 14, 64, 92, 128) + g(off + f, 206, 84, 82, 76) + g(22000 + f, 118, 14, 68, 62) + g(22500 + f, 104, 66, 96, 88) + g(23000 + f, 118, 146, 68, 54)
                + '<div class="stl pla">' + ''.join(f'<div class="st{" one" if len(s) == 1 else ""}"><h3>{names[k]}</h3>{bon(k)}</div>' for k in s) + '</div></section>')
    A1, B1, C1 = fam[5][0], fam[1][0], fam[4][0]; mine = [main + A1, off + A1, 22000 + B1, 22500 + B1, 23000 + C1]
    you = ('<section class="you"><div class="hol"></div><div class="pole" style="top:50px;height:232px"></div><div class="arml" style="left:66px;top:120px;width:268px"></div><div class="foot" style="top:278px;width:330px;margin-left:-165px"></div>'
           + g(mine[0], 20, 82, 122, 160) + g(mine[1], 270, 102, 110, 106) + g(mine[2], 153, 12, 94, 80) + g(mine[3], 134, 82, 132, 122) + g(mine[4], 153, 207, 94, 76)
           + '</section>')
    top = sorted(((v[0], k) for k, v in worth.items() if isinstance(v, list)), reverse=True)[:5]
    best = lambda i: max((SEC[k] for k in json.loads(con.execute('select SecPropTypes from TbEquipInfo where ClassId=?', (i,)).fetchone()[0]) if k in SEC), key=lambda k: worth[k][0])
    pan = ('<div class="pan"><h2>Best lines for packs<em class="est">estimate</em></h2><div>' + ''.join(f'<div class="lnr"><span>{STAT[k]}</span><u><i style="width:{v / top[0][0] * 100:.0f}%"></i></u><b>+{v}%</b></div>' for v, k in top) + '</div><div class="sec"><h2>Your gear<small>Best second stat</small></h2><div>'
           + ''.join(f'<div class="scr"><i class="im e{i}"></i><span>{n}</span><em>+{v}</em><b>{STAT[best(i)]}</b></div>' for i, n, v in zip(mine, ('Staff', 'Off-Hand', 'Helmet', 'Armor', 'Boots'), (158, 155, 152, 155, 150))) + '</div></div></div>')
    ic = lambda c, on='', t='': f'<div class="ic{" on" if on else ""}"><i class="im {c}"></i>{on and f"<span>{on}{t}</span>"}</div>'; ci = ('Sorcerer', 'Sage', 'Knight', 'Duelist').index(row)
    bar = ('<div class="sbar"><div><span class="hm">' + HOME + '</span><span class="tb on">Gear</span><span class="tb">What next</span><span class="tb">Gems</span><div class="en"><button>Edit gear</button></div></div><div>'
           + ''.join(ic(f'ki{i}', S.P3.data()['isl'][i]['n'] if i == isl else '', f'<small>Level {cap}</small>') for i in range(8)) + '<u class="ln"></u>' + ''.join(ic(f'kem ke{isl}{i}', cls if i == ci else '') for i in range(4))
           + '<u class="ln"></u><div class="sg"><span>Bosses</span><span class="on">Packs</span><span>Arena</span></div></div></div>')
    body = ''.join(niche(n, f, s) for n, (f, s) in enumerate(fam))
    css = S.images() + CSS.replace('F1', F1).replace('F2', F2).replace('WALL', wall()) + ''.join(f'.e{i}{{background-image:url({art(i)})}}' for i in sorted(used))
    return f'<style>{css}</style><div class="arm sh"><div class="lit"></div>{bar}{body}{you}{pan}</div>'


BOARDS = [('Gear_Armory_L.dc.html', 'Gear · armory · day', lambda: page(4, 'Sorcerer', 'Magister', 'Shushi', 'packs'), 1440, 900)]
