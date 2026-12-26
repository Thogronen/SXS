"""DRAFTS (user, 26 Dec): My skills as the spell book, with a Setups side. Pictures only, nothing clicks. Scores are made-up examples.
python -X utf8 p_bookdraft.py  -> out/project/zz_Book_*.dc.html (local, never on the canvas)"""
import json, math, os, re
import core, tiers, p_setup as S, p_shrine as A, p_book as B, p_class as C
from core import board as wrap
from p_one import trim, url
from p_relics3 import HOME
from p_cabinet import F1, F2
HERE = B.HERE; I = 1
D, ONE, ISL, CAP, USED, GL = C.data(); N = {u[0]: u for u in USED}; L = D[0]
O = {int(i): v for i, v in json.load(open(os.path.join(HERE, 'skills_example.json')))['1|Shushi'].items()}
R = json.load(open(os.path.join(HERE, 'skills_mine.json'), encoding='utf-8'))['1|Shushi']; V = {int(k): v for k, v in {**R['tech'], **R['charm']}.items()}
Q = [(x, k) for x, k in L['q'] if k <= I]; TE = A.elements([x for x, _ in Q if x < 10500])
nm = lambda x: N[x][1]
MINE = ([10031, 10072, 10034, 10075], [10576, 10502, 10520, 10555])
EX = {'Fire': (90, 67, 63), 'Wind': (81, 72, 66), 'Light': (68, 67, 63), 'Water': (58, 61, 55)}; YOU = (74, 63, 60)      # Fire and Light from the class page's examples, the rest invented for the drawing
SETS = [(w['n'] + ' Sorcerer', [x[0] for x in w['b'][I][0][0][0]], [x[0] for x in w['b'][I][0][0][1]], w['b'][I][0][0][2], EX[w['n']]) for w in L['w']]; SETS.sort(key=lambda s: -s[4][0])
T = lambda v: 'S' if v >= 90 else 'A' if v >= 80 else 'B' if v >= 70 else 'C'
SAY = lambda t: re.sub(r'\*(.+?)\*', r'<b>\1</b>', t)

CSS = """
.bi2{background-image:url(@SH);background-size:1000% @RO%!important}
.rg.w{width:var(--s);height:var(--s);margin:0}.rg.gr{filter:grayscale(1) opacity(.45)}
.pg .ph .r{margin-left:auto;display:flex;align-items:center;gap:8px}
.pg .cl{position:relative;display:flex;align-items:center;gap:8px;height:34px;margin:4px 6px 0;font:900 15px/34px F1;color:#3a2c18}.pg .cl .im{width:24px;height:24px;border-radius:50%}.pg .cl small{font:600 13.5px/34px F2;color:#66512f}
.gr.gx{grid-auto-rows:113px;padding-top:2px}.gr.gx .sk q{height:32px;margin-top:2px;font:700 13.5px/15px F2;align-items:flex-start}.gr.gx .rg{width:62px;height:62px}
.pg .fade{position:absolute;left:0;right:0;bottom:0;height:46px;background:linear-gradient(transparent,#cfc1a3)}.pg .bar{position:absolute;right:4px;top:66px;width:5px;height:380px;border-radius:3px;background:rgba(90,64,26,.4)}
.crb.v{top:206px}.crb.v div{width:70px;height:44px;justify-content:flex-start;padding:0 0 0 12px;gap:7px}.crb.v .on{width:76px}.crb.v s{height:16px}.crb.v .sm{width:44px;padding-left:7px}.crb.v .im{border-radius:50%}
.ttl.e{left:1034px;justify-content:flex-start;padding:0 14px}.ttl.e b{margin:0}.ttl.e span{margin-left:auto;color:#c9c9c4}
.nr.big.big.big.big{font:900 16px/26px F1!important;height:26px!important;min-width:28px!important;border-radius:8px!important}
.my.dr .rg{filter:none}.my.dr:before{content:"";position:absolute;left:12px;top:-7px;width:96px;height:96px;border-radius:50%;border:3px solid #e4e793;box-shadow:0 0 18px 4px rgba(228,231,147,.7)}.my.dr .rg{opacity:.5}
.gho{position:absolute;z-index:5;filter:drop-shadow(0 10px 10px rgba(20,28,60,.5))}.cur1{position:absolute;z-index:6;width:26px}
.pan{position:absolute;left:1034px;right:40px;top:168px;bottom:22px;border-radius:16px;background:#faf8f1;color:#23252b;padding:18px 20px;box-shadow:0 12px 34px rgba(20,28,60,.4)}.pan h2{margin:0;font:900 20px/26px F1}.pan .h{display:flex;align-items:center;gap:14px}.pan .x{position:absolute;right:14px;top:12px;font:700 22px/26px F2;color:#5d606a}.pan p{margin:12px 0 0;font:500 16px/22px F2}.pan .lrn{display:block;width:max-content;margin-top:14px;padding:0 16px;border-radius:16px;font:700 14.5px/32px F2;background:#d5eadd;color:#1f6d49}.pan hr{border:0;border-top:1px solid rgba(40,44,60,.14);margin:16px 0 4px}.pan .kv{display:flex;justify-content:space-between;font:600 15px/30px F2;color:#5d606a}.pan .kv b{color:#23252b;font-weight:700}
.btn{display:inline-block;height:38px;padding:0 18px;border-radius:10px;background:#38426f;color:#f6f1e2;font:700 15px/38px F2}.btn.o{background:none;color:#38426f;box-shadow:inset 0 0 0 2px #38426f}.btn.rd{background:#a8322b}.btn.no{background:rgba(90,64,26,.22);color:#5a4724}
/* A */.gx .el{top:38px;right:5px}.f4 small{display:block;margin-top:3px;font:600 13px/15px F2;color:#7a3c12}
.crb .rb{display:flex;align-items:center;gap:7px}
.li{position:relative;margin:7px 2px 0;padding:7px 12px 9px;border-radius:12px}.li.on{background:rgba(255,248,224,.75);box-shadow:0 0 0 2px #b98f3c,0 3px 8px rgba(80,54,14,.2)}.li .lt9{display:flex;align-items:center;gap:10px;font:900 16px/28px F1;color:#33260f}.li .lt9 em{margin-left:auto;font:700 15px/28px F2;font-style:normal;color:#66512f}.li .s,.ln8{display:flex;gap:4px;align-items:center;margin-top:5px}.li .s u{width:1px;height:30px;margin:0 6px;background:rgba(90,64,26,.35)}.li+.li:not(.on){border-top:0}
.sub{margin:10px 12px 0;font:800 13.5px/22px F2;color:#66512f;border-top:1px solid rgba(110,80,36,.35);padding-top:6px}.mk1{display:flex;align-items:center;gap:10px;margin:8px 2px 0;height:46px;padding:0 14px;border-radius:12px;border:2px dashed rgba(90,64,26,.5);font:800 15px/20px F2;color:#4b3a1b}
.sy{position:relative;margin:12px 8px 0;font:500 16px/22px F2;color:#33260f}.sy b{font-weight:800}
.h4{position:relative;margin:14px 8px 6px;font:900 15px/20px F1;color:#3a2c18}
.f4{position:relative;display:grid;grid-template-columns:repeat(4,1fr)}.f4 .c{text-align:center;font:700 14px/16px F2;color:#33260f}.f4 .rg{margin:0 auto 5px}
.fi{position:relative;display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:16px 4px 0}.fi>div{border-radius:10px;background:rgba(90,64,26,.12);padding:8px 10px;font:700 14.5px/20px F2;color:#33260f}.fi .n{display:flex;align-items:center;gap:7px;margin-top:4px}.fi .n i{font-style:normal;margin-left:auto;color:#2f6a34}.fi .n i.d{color:#a03a22}
.act{position:absolute;left:18px;right:18px;bottom:16px;display:flex;gap:10px;align-items:center}
/* B */
.bt{position:relative;display:flex;align-items:center;gap:14px;margin:20px 10px 0}.bt h1{margin:0;font:900 27px/34px F1;color:#33260f}.bt .huge.huge.huge.huge{font:900 26px/44px F1!important;height:44px!important;min-width:46px!important;border-radius:12px!important}
.g2{position:relative;display:grid;grid-template-columns:1fr 1fr;gap:16px 0;margin-top:12px}.g2 .c{text-align:center;font:800 15.5px/20px F2;color:#33260f}.g2 .rg{margin:0 auto 7px}
.nx{position:absolute;left:0;right:0;bottom:0;height:52px;padding:0 18px;display:flex;align-items:center;gap:10px;background:rgba(90,64,26,.14);border-top:2px solid rgba(110,80,36,.35);font:800 15px/20px F1;color:#4b3a1b}
/* C */
.rw{position:relative;display:flex;align-items:center;gap:12px;height:52px;margin:0 2px;padding:0 10px;border-radius:10px;font:700 16px/20px F2;color:#33260f}.rw.same{opacity:.55}.rw.df{background:rgba(255,248,224,.8);box-shadow:inset 0 0 0 1.5px rgba(185,143,60,.8)}.rw+.rw{margin-top:3px}.rw small{margin-left:auto;font:700 13px/18px F2;color:#66512f}
.ls{position:absolute;left:1034px;right:40px;top:168px;border-radius:16px;background:rgba(42,42,42,.95);color:#ededea;padding:8px;box-shadow:0 10px 26px rgba(20,28,60,.35)}.ls .o{display:flex;align-items:center;gap:11px;height:54px;padding:0 12px;border-radius:11px;font:700 16px/20px F2}.ls .o em{margin-left:auto;font-style:normal;color:#c9c9c4}.ls .o.on{background:#e4e793;color:#2a2a2a}.ls .o.on em{color:#2a2a2a}.ls .o u{width:26px;height:26px;border-radius:50%;background:#4a4a46;text-align:center;font:800 18px/25px F2;text-decoration:none}.ls h5{margin:4px 12px;font:700 13.5px/24px F2;color:#a9a9a4}
/* own */
.g6{position:relative;display:grid;grid-template-columns:repeat(6,1fr);grid-auto-rows:86px;padding-top:4px}.g6 .c{text-align:center;font:600 12.5px/13px F2;color:#33260f}.g6 .rg{margin:0 auto 3px}.g6 .us{opacity:.35}
.sg2{display:flex;gap:4px;margin-left:auto}.sg2 b{padding:0 13px;border-radius:9px;font:700 14px/30px F2;color:#4b3a1b}.sg2 .on{background:#38426f;color:#f6f1e2}
.emp{width:var(--s);height:var(--s);border-radius:50%;border:2.5px dashed rgba(90,64,26,.6);margin:0 auto 5px;background:rgba(90,64,26,.08)}.nmx{display:flex;align-items:center;height:34px;padding:0 12px;border-radius:9px;background:rgba(255,250,234,.8);box-shadow:inset 0 0 0 1.5px rgba(110,80,36,.45);font:900 17px/34px F1;color:#33260f;flex:1}
"""


def sheet():
    from PIL import Image
    ids = [x for x, _ in Q]; rows = -(-len(ids) // 10); n = 'zz_bookdraft.webp'; o = Image.new('RGBA', (1120, rows * 112))
    for k, i in enumerate(ids):
        trim(f'items/{i}'); im = Image.open(os.path.join(A.SPRITES, f'trim_items_{i}.png')).convert('RGBA'); w, h = im.size
        if i > 10499: im = im.crop((round(w * .087), round(h * .087), round(w * .913), round(h * .913)))
        o.paste(im.resize((112, 112), Image.LANCZOS), (k % 10 * 112, k // 10 * 112))
    o.save(os.path.join(A.SPRITES, n), quality=88)
    return CSS.replace('@SH', url(n)).replace('@RO', str(rows * 100)) + ''.join(f'.sh .y{i}{{background-position:{k % 10 / 9 * 100:.3f}% {k // 10 / (rows - 1) * 100:.3f}%}}' for k, i in enumerate(ids))


def ring(i, s=62):
    own, rk = O.get(i, [0, 1]); q = max(k for k in range(6) if B.START[k] <= rk); n = rk - B.START[q] if own else 0; st = ''
    for k in range(n): a = math.radians(188 + (k - (n - 1) / 2) * 27); st += f'<i class="im s qs{q}" style="left:{50 + 46 * math.cos(a):.1f}%;top:{50 - 46 * math.sin(a):.1f}%"></i>'
    return f'<div class="rg w{"" if own else " gr"}" style="--s:{s}px"><i class="im q qr{q}"></i><i class="im p bi2 y{i}"></i>{st}</div>'


tv = lambda v, c='': f'<b class="nr tv{T(v)} {c}">{T(v)}</b>'
def cell(i):
    v = V.get(i, -.01); t = next(a for a, c in B.CUT if v >= c); e = (TE.get(i) or [None])[0] if i < 10500 else None
    return f'<div class="sk{"" if O.get(i, [0])[0] else " no"}"><b class="nr tv{t} tb9">{t}</b>{ring(i).replace("rg w gr", "rg w")}' + (f'<i class="im el z{S.ELEM[e]}"></i>' if e is not None else '') + f'<q>{nm(i)}</q></div>'
four = lambda L, s=58, rep={}: '<div class="f4">' + ''.join(f'<div class="c">{ring(i, s)}{nm(i)}{rep.get(i, "")}</div>' if i else f'<div class="c"><div class="emp" style="--s:{s}px"></div></div>' for i in L) + '</div>'
two = lambda L: '<div class="g2">' + ''.join(f'<div class="c">{ring(i, 104)}{nm(i)}</div>' for i in L) + '</div>'
eight = lambda t, c: '<div class="s">' + ''.join(ring(i, 40) for i in t) + '<u></u>' + ''.join(ring(i, 40) for i in c) + '</div>'
def fights(s, vs=None): return '<div class="fi">' + ''.join(f'<div>{n}<div class="n">{tv(v)}{v}' + (f'<i class="{"d" if v < vs[k] else ""}">{v - vs[k]:+d}</i>' if vs else '') + '</div></div>' for k, (n, v) in enumerate(zip(('Map', 'Bosses', 'Events'), s))) + '</div>'
def page(side, head, body): return f'<section class="pg {side}" style="--wm:url({url("skills_tech.webp" if side == "l" else "skills_charm.webp")})"><div class="ph">{head}</div>{body}</section>'


def loadout(hot=0):
    out = f'<div class="ttl e"><b>Equipped</b><span>Map</span>{tv(YOU[0], "big")}<b style="color:#ededea">{YOU[0]}</b></div>'
    for s, x in enumerate((1094, 1340)):
        for k, i in enumerate(MINE[s]): out += f'<div class="my{" dr" if hot == i else ""}" style="left:{x}px;top:{250 + k * 148}px">{ring(i, 82).replace("rg w", "rg")}<span>{nm(i)}</span></div>'
    return out


def frame(name, left, right, side, on=0, ribs=None, god=True):
    bg, gd = A.scene(); ic = lambda c, o='', t='': f'<div class="ic{" on" if o else ""}"><i class="im {c}"></i>{o and f"<span>{o}{t}</span>"}</div>'
    bar = ('<div class="sbar"><div><span class="hm">' + HOME + '</span><span class="tb">Prayer</span><span class="tb on">Spell book</span><span class="tb">Tier list</span><span style="margin-left:auto;color:#e9c46a;font:600 14px/20px Asap Condensed">Scores and sets are examples for now</span></div><div>'
           + ''.join(ic(f'ki{i}', ISL[i] if i == I else '', '<small>Level 40+</small>') for i in range(8)) + '<u class="ln"></u>' + ''.join(ic(f'kc{i}', 'Sorcerer' if i == 0 else '') for i in range(4))
           + '<u class="ln"></u><div class="sg">' + ''.join(f'<span{" class=on" if n == "Map" else ""}>{n}</span>' for n in ('Overall', 'Map', 'Bosses', 'Events')) + '</div></div></div>')
    rib = '<div class="crb v">' + ''.join(f'<div class="{"on" if k == on else ""}">{n}</div>' for k, n in enumerate(('Skills', 'Setups'))) + '<s></s>' + (ribs or '') + '</div>'
    st = (B.CSS + sheet()).replace('F1', F1).replace('F2', F2).replace('SKY', url(bg)).replace('GOD', url(gd))
    gdc = A.CSS[A.CSS.index('.gd{'):]; gdc = gdc[:gdc.index('\n')].replace('GOD', url(gd))
    html = f'<div class="sh">{bar}{rib}<div class="bok"><u class="c1"></u><u class="c2"></u><u class="c3"></u><u class="c4"></u>{left}{right}</div><div class="gd" style="left:1075px!important"></div>{side}</div>'
    f = f'zz_Book_{name}.dc.html'; open(os.path.join(HERE, 'out', 'project', f), 'w', encoding='utf-8').write(wrap(f, '<style>' + S.images() + tiers.CSS + gdc + st + '.sh{--r0:#2d5a9e}</style>' + html, 1440, 900)); print(f)


def skills(charm):
    out = ''
    for k, n, e in ((1, 'Sorcerer', 'kc0'), (0, 'Mage', 'kc4')):
        l = sorted((x for x, q in Q if q == k and (x >= 10500) == charm), key=lambda x: -V.get(x, -.01)); out += f'<div class="cl"><i class="im {e}"></i>{n}<small>{sum(O.get(x, [0])[0] for x in l)} of {len(l)}</small></div><div class="gr gx">' + ''.join(map(cell, l)) + '</div>'
    return out + '<div class="fade"></div>' + ('<div class="bar"></div>' if charm else '')


CLS = '<div class="sm"><i class="im kc0"></i></div><div class="sm"><i class="im kc4"></i></div>'
def main():
    sl, sr = page('l', '<h2>Techniques</h2>', skills(False)), page('r', '<h2>Charms</h2>', skills(True))
    cur = '<svg class="cur1" style="left:{}px;top:{}px" viewBox="0 0 24 28"><path d="M3 2v20l5.500-5 4 8.500 4-1.800-4-8.300 7.500-.6z" fill="#fff" stroke="#222" stroke-width="1.600"/></svg>'
    frame('1_skills', sl, sr, loadout(10075) + f'<div class="gho" style="left:1012px;top:672px">{ring(10028, 82)}</div>' + cur.format(1066, 728), 0, CLS)
    d = N[10028]; frame('2_details', sl, sr, loadout() + f'<div class="pan"><span class="x">×</span><div class="h">{ring(10028, 78)}<div><h2>{nm(10028)}</h2><span style="font:600 14.5px/20px F2;color:#5d606a">Technique</span></div></div><span class="lrn">Learned</span><p style="font-weight:700">{d[5]}</p><p style="margin-top:4px">{re.sub(chr(0xe001) + "[0-9]+" + chr(0xe002) + "|" + chr(0xe000), "", d[2])}</p><hr>'.replace('F2', 'Asap Condensed') + ''.join(f'<div class="kv">{a}<b>{b}</b></div>' for a, b in (d[3] and d[3][I] or [])) + '<hr><div class="kv">Used in<b>Fire Sorcerer</b></div></div>', 0, CLS)
    # A: the ranked list, the chosen one beside it
    row = lambda n, t, c, v, on='': f'<div class="li {on}"><div class="lt9">{tv(v, "big")}{n}<em>{v}</em></div>{eight(t, c)}</div>'; n, t, c, say, v = SETS[0]
    left = ''.join(row(a, b, d, x[0], '' if k else 'on') for k, (a, b, d, _, x) in enumerate(SETS)) + '<div class="sub">Yours</div>' + row('Equipped', *MINE, YOU[0]) + '<div class="mk1">+ Make your own</div>'
    det = f'<p class="sy">{SAY(say)}</p><div class="h4">Techniques</div>{four(t, 66)}<div class="h4">Charms</div>{four(c, 66, {10561: "<small>Replace with Elemental Mystery</small>"})}<div class="h4">Next to what you have equipped</div>{fights(v, YOU)}<div class="act"><span class="btn">Equip</span><span class="btn o">Copy and change</span></div>'
    frame('3_setups_A', page('l', '<h2>Setups</h2><span>Best first</span>', left), page('r', f'<h2>{n}</h2><div class="r">{tv(v[0], "big")}</div>', det), loadout(), 1)
    # B: a spread for every setup
    rb = ''.join(f'<div class="{"on" if not k else ""}" style="gap:6px;padding-left:8px"><i class="im bi2 y{(10031, 10036, 10075, 10038)[k]}" style="width:28px;height:28px"></i><b class="nr tv{T(s[4][0])}">{T(s[4][0])}</b></div>' for k, s in enumerate(SETS)) + '<div style="padding-left:22px;font-size:22px">+</div>'
    m = SETS[1]; bl = f'<div class="bt">{tv(v[0], "huge")}<h1>{n}</h1></div><p class="sy" style="min-height:44px">{SAY(say)}</p><div class="h4">Techniques</div>{two(t)}<div class="nx">{tv(m[4][0])}{m[0]}</div>'
    br = f'{fights(v)}<div class="h4" style="margin-top:22px">Charms</div>{two(c)}<div class="act" style="bottom:66px"><span class="btn">Equip</span><span class="btn o">Copy and change</span></div><div class="nx"></div>'
    b = lambda s, h: page(s, '', h).replace('<div class="ph"></div>', ''); frame('4_setups_B', b('l', bl), b('r', br), loadout(), 1, rb)
    # C: yours on the left page, the other on the right, row by row
    def pair(a, z):
        same = [x for x in a if x in z]; p = [(x, x) for x in same] + list(zip([x for x in a if x not in z], [x for x in z if x not in a])); return p
    pt, pc = pair(MINE[0], t), pair(MINE[1], c)
    def col(j): return ''.join(f'<div class="h4" style="margin:9px 8px 4px">{h}</div>' + ''.join(f'<div class="rw {"same" if x[0] == x[1] else "df"}">{ring(x[j], 42)}{nm(x[j])}{"" if O.get(x[j], [0])[0] else "<small>Not learned</small>"}</div>' for x in P) for h, P in (('Techniques', pt), ('Charms', pc)))
    ls = '<div class="ls">' + ''.join(f'<div class="o{"" if k else " on"}">{tv(s[4][0], "big")}{s[0]}<em>{s[4][0]}</em></div>' for k, s in enumerate(SETS)) + f'<h5>Yours</h5><div class="o">{tv(YOU[0], "big")}Equipped<em>{YOU[0]}</em></div><div class="o"><u>+</u>Make your own</div></div>'
    frame('5_setups_C', page('l', f'<h2>Equipped</h2><div class="r">{tv(YOU[0], "big")}</div>', col(0) + fights(YOU)), page('r', f'<h2>{n}</h2><div class="r"><span class="btn" style="height:32px;line-height:32px;color:#f6f1e2">Equip</span>{tv(v[0], "big")}</div>', col(1) + fights(v, YOU)), ls, 1)
    # make your own
    my = ([10031, 10028, 10034, 0], [10576, 10520, 0, 0]); used = {x for p in my for x in p}
    g = ''; 
    for k, a in ((1, 'Sorcerer'), (0, 'Mage')):
        l = sorted((x for x, q in Q if q == k and x < 10500), key=lambda x: -V.get(x, -.01)); g += f'<div class="cl"><i class="im {"kc0" if k else "kc4"}"></i>{a}</div><div class="g6">' + ''.join(f'<div class="c{" us" if x in used else ""}">{ring(x, 50)}{nm(x)}</div>' for x in l) + '</div>'
    r = f'<p class="sy">Drag a skill to a place, or double-click it.</p><div class="h4">Techniques</div>{four(my[0], 76)}<div class="h4" style="margin-top:22px">Charms</div>{four(my[1], 76)}<div class="fi" style="margin-top:26px">' + ''.join(f'<div>{x}<div class="n">–</div></div>' for x in ('Map', 'Bosses', 'Events')) + '</div><div class="act"><span class="btn no">Equip</span><span class="btn rd" style="margin-left:auto">Delete</span></div>'
    frame('6_make_your_own', page('l', '<h2>Skills</h2><div class="sg2"><b class="on">Techniques</b><b>Charms</b></div>', g), page('r', '<div class="nmx">My Fire setup</div>', r), loadout(), 1)


if __name__ == '__main__': main()
