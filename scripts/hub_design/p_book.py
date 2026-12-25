"""Skills page, second picture (user, 24 Dec): a spell book, Techniques on the left page, Charms on the right, best first, 20 a page, so later regions turn a page instead of getting crowded; class ribbons on the edge. Stars and rarity on every skill.
Right: the Goddess Statue between the best four of each from what you own (skill_mine.mjs). Charm tiers go with those four Techniques. No arrows: the tier already counts the boss. Still a picture: nothing clicks."""
import released
import json, os, sqlite3
import tiers, p_setup as S, p_shrine as A
from p_one import trim, url
from p_relics3 import HOME
from p_cabinet import DOWN, F1, F2
HERE = os.path.dirname(os.path.abspath(__file__)); START = [1, 3, 6, 10, 16, 24]; CUT = [('S', .2), ('A', .06), ('B', -.03), ('C', -9)]

CSS = A.CSS[:A.CSS.index('/* the stone wall */')] + """
.bok{position:absolute;left:36px;top:166px;width:918px;height:712px;border-radius:14px 18px 18px 14px;background:linear-gradient(180deg,#3d4878,#2b335c);box-shadow:inset 0 0 0 2px #1d2445,inset 0 0 0 5px #c9a85a,inset 0 0 0 7px #2a3157,0 16px 34px rgba(24,32,66,.45)}
.bok>u{position:absolute;width:46px;height:46px;background:linear-gradient(135deg,#f0d68c,#b98f3c);clip-path:polygon(0 0,100% 0,82% 18%,38% 38%,18% 82%,0 100%)}.bok>.c1{left:0;top:0;border-radius:14px 0 0 0}.bok>.c2{right:0;top:0;transform:scaleX(-1)}.bok>.c3{left:0;bottom:0;transform:scaleY(-1)}.bok>.c4{right:0;bottom:0;transform:scale(-1)}
.pg{position:absolute;top:17px;bottom:19px;width:437px;padding:0 13px;background-color:#d9ccb0;overflow:hidden}.pg.l{left:20px;border-radius:7px 3px 3px 7px;background-image:linear-gradient(90deg,rgba(116,86,44,.26),transparent 7%,transparent 80%,rgba(92,66,30,.12) 92%,rgba(66,44,16,.5));box-shadow:-3px 2px 0 #bfae8b,-6px 4px 0 #a99772}.pg.r{right:20px;border-radius:3px 7px 7px 3px;background-image:linear-gradient(270deg,rgba(116,86,44,.26),transparent 7%,transparent 80%,rgba(92,66,30,.12) 92%,rgba(66,44,16,.5));box-shadow:3px 2px 0 #bfae8b,6px 4px 0 #a99772}
.pg:before{content:"";position:absolute;left:50%;top:50%;width:400px;height:400px;margin:-184px 0 0 -200px;background:var(--wm) 50% 50%/contain no-repeat;opacity:.09;filter:brightness(.4) sepia(1)}
.ph{position:relative;height:50px;display:flex;align-items:center;padding:4px 8px 0;border-bottom:2px solid rgba(110,80,36,.42);margin:0 2px}.ph h2{margin:0;font:900 20px/28px F1;color:#3a2c18}.ph span{margin-left:auto;font:600 14px/20px F2;color:#66512f}
.gr{position:relative;display:grid;grid-template-columns:repeat(5,1fr);grid-auto-rows:145px;padding-top:9px}
.sk{position:relative;text-align:center}.rg{position:relative;display:block;width:64px;height:64px;margin:4px auto 0;filter:drop-shadow(0 3px 2px rgba(50,32,8,.4))}.rg .im{position:absolute}.rg .q{inset:0}.rg .p{inset:8.5%;border-radius:50%;background-color:#24222e}.rg .s{width:27%;height:27%;translate:-50% -50%}
.sk .tb9{position:absolute;right:3px;top:0;z-index:2}.sk .nr{min-width:21px;height:20px;border-radius:6px;background:rgba(15,15,17,.84);color:#a8a8a4;font:800 12.5px/20px F1}
.el{position:absolute;right:4px;top:48px;width:25px;height:25px;z-index:2;border-radius:50%;background-color:#24222e;background-size:18px!important;box-shadow:0 0 0 1.5px #d9ccb0}
.sk q{quotes:none;display:flex;align-items:flex-end;padding:0 7px;justify-content:center;height:33px;margin-top:4px;font:700 14px/16px F2;color:#33260f}.sk small{display:block;font:700 13px/16px F2;color:var(--rc)}.sk.no .rg{filter:grayscale(1) opacity(.42)}.sk.no q,.sk.no small{color:#7d6b4c}
.sk.me:before{content:"";position:absolute;left:50%;top:1px;width:70px;height:70px;margin-left:-35px;border-radius:50%;box-shadow:0 0 0 2px #fff6d8,0 0 8px 3px rgba(255,205,80,.9)}
.pf{position:absolute;left:0;right:0;bottom:7px;text-align:center;font:700 14px/22px F2;color:#66512f}.cur{position:absolute;right:0;bottom:0;width:44px;height:44px;background:linear-gradient(135deg,#f1e7cf 0 48%,#8f7c56 50%,transparent 53%);box-shadow:-3px -3px 8px rgba(60,40,10,.25)}
/* class ribbons */
.crb{position:absolute;left:944px;top:226px;display:flex;flex-direction:column;gap:7px;z-index:1}.crb div{width:44px;height:46px;padding:0 6px 0 4px;border-radius:0 9px 9px 0;display:flex;align-items:center;justify-content:center;background:#38426f;color:#f0ead8;font:800 14px/46px F2;box-shadow:0 3px 6px rgba(20,26,54,.4)}.crb .on{width:52px;background:#c9a85a;color:#2b2108}.crb .im{width:30px;height:30px}
/* the statue and the best set */
.gd{left:1055px!important;top:232px!important;width:284px!important;height:360px!important}
.ttl{position:absolute;left:1012px;right:40px;top:168px;height:46px;border-radius:12px;background:#2a2a2a;color:#ededea;display:flex;align-items:center;justify-content:center;gap:8px;font:600 14.5px/20px F2;box-shadow:0 6px 18px rgba(20,28,60,.3)}.ttl b{font:800 15px/20px F2;color:#e4e793;margin-right:8px}.ttl .im{width:24px;height:24px}
.my{position:absolute;width:120px;margin-left:-60px;text-align:center}.my .rg{width:82px;height:82px;margin:0 auto;filter:drop-shadow(0 5px 6px rgba(20,28,60,.45))}.my span{display:inline-block;margin-top:4px;padding:2px 10px 3px;border-radius:9px;background:rgba(32,32,40,.86);color:#f3f3ee;font:700 14px/18px F2;white-space:nowrap}.my small{display:block;font:600 13px/15px F2;color:#c9c9c4}
.hd2{position:absolute;top:224px;width:120px;margin-left:-60px;text-align:center;font:900 16px/22px F1;color:#24314f}
"""


def sheet():
    """Every skill icon of the book in one picture, named after its contents. A Charm is cut to the part inside its frame."""
    import hashlib
    from PIL import Image
    ids = sorted({int(i) for d in json.load(open(os.path.join(HERE, 'skills_example.json'))).values() for i in d}); n = 10; C = 112; rows = -(-len(ids) // n); name = f'skills_book_{hashlib.md5(repr(ids).encode()).hexdigest()[:8]}.webp'; out = os.path.join(A.SPRITES, name)
    if not os.path.exists(out):
        sh = Image.new('RGBA', (n * C, rows * C))
        for k, i in enumerate(ids):
            trim(f'items/{i}'); im = Image.open(os.path.join(A.SPRITES, f'trim_items_{i}.png')).convert('RGBA'); w, h = im.size
            if i > 10499: im = im.crop((round(w * .087), round(h * .087), round(w * .913), round(h * .913)))
            sh.paste(im.resize((C, C), Image.LANCZOS), (k % n * C, k // n * C))
        sh.save(out, quality=88, alpha_quality=92, method=6)
    return f'.sh .bi{{background-image:url({url(name)});background-size:{n}00% {rows}00%!important}}' + ''.join(f'.sh .y{i}{{background-position:{k % n / (n - 1) * 100:.3f}% {k // n / (rows - 1) * 100:.3f}%}}' for k, i in enumerate(ids))


def page(key, isl, cls, late=0):
    bg, gd = A.scene(); R = json.load(open(os.path.join(HERE, 'skills_mine.json'), encoding='utf-8'))[key]; O = {int(i): v for i, v in json.load(open(os.path.join(HERE, 'skills_example.json')))[key].items()}
    f = S.facts(); foe = f['foe']['c'][0]; te = A.elements(R['tech']); con = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True); nm = lambda i: con.execute('select name from items where id=?', (i,)).fetchone()[0]; best = R['best']
    def ring(i):
        r = O[i][1]; q = max(k for k in range(6) if START[k] <= r); n = r - START[q] if O[i][0] else 0; st = ''
        import math
        for k in range(n): a = math.radians(188 + (k - (n - 1) / 2) * 27); st += f'<i class="im s qs{q}" style="left:{50 + 46 * math.cos(a):.1f}%;top:{50 - 46 * math.sin(a):.1f}%"></i>'
        return q, n, f'<div class="rg"><i class="im q qr{q}"></i><i class="im p bi y{i}"></i>{st}</div>'
    def cell(i, v, side):
        t = next(a for a, c in CUT if v >= c); e = (te.get(i) or [None])[0] if not side else None; q, n, r = ring(i); own = O[i][0]
        tag = '<b class="nr tb9">?</b>' if i in A.NORATE else f'<b class="tv{t} tb9">{t}</b>'
        return f'<div class="sk{"" if own else " no"}{" me" if i in best[side] else ""}" style="--rc:var(--r{q})">{tag}{r}' + (f'<i class="im el z{S.ELEM[e]}"></i>' if e is not None else '') + f'<q>{nm(i)}</q><small>{S.RARITY[q] if own else "Not owned"}</small></div>'
    def half(d, side, t, wm):
        l = sorted(((int(i), v) for i, v in d.items()), key=lambda x: (x[0] in A.NORATE, -x[1])); k = -(-len(l) // 20)
        return f'<section class="pg {"lr"[side]}" style="--wm:url({url(wm)})"><div class="ph"><h2>{t}</h2><span>{"Rated with your four Techniques" if side else f"{sum(O[i][0] for i, _ in l)} of {len(l)} owned"}</span></div><div class="gr">' + ''.join(cell(i, v, side) for i, v in l[:20]) + '</div>' + (f'<div class="pf">1 of {k}</div>' + ('<div class="cur"></div>' if side else '') if k > 1 else '') + '</section>'
    ic = lambda c, on='', t='': f'<div class="ic{" on" if on else ""}"><i class="im {c}"></i>{on and f"<span>{on}{t}</span>"}</div>'
    lv = [40, 70, 100, 130, 160, 190, 220, 250][isl]; emb = lambda c: f'kem ke{isl}{c}' if isl > 1 else f'kc{c}'
    bar = ('<div class="sbar"><div><span class="hm">' + HOME + '</span><span class="tb on">Skills</span><span class="tb">Best sets</span><span class="tb">Wishes</span><div class="en"><span><i></i>Owned only</span><button>Edit skills</button></div></div><div>'
           + ''.join(ic(f'ki{i}', S.P3.data()['isl'][i]['n'] if i == isl else '', f'<small>Level {lv}</small>') for i in range(8)) + '<u class="ln"></u>' + ''.join(ic(emb(i), cls if i == 0 else '') for i in range(4))
           + f'<u class="ln"></u><div class="sg"><span>Bosses</span><span>Packs</span><span>Arena</span><span class="on">{foe[1]} {DOWN}</span></div></div></div>')
    rib = '<div class="crb"><div class="on">All</div>' + ''.join(f'<div><i class="im {c}"></i></div>' for c in ['kc4', 'kc0'] + [f'kem ke{k}0' for k in range(2, isl + 1)]) + '</div>'
    my = ''.join(f'<div class="my" style="left:{x}px;top:{250 + k * 148}px">{ring(i)[2]}<span>{nm(i)}<small>Level {lv - (k * 7 + s * 3) % 5}</small></span></div>' for s, x in enumerate((1072, 1340)) for k, i in enumerate(best[s]))
    ttl = f'<div class="ttl"><b>Best with what you have</b>' + ''.join(f'{"Weak to" if v > 1 else "Resists"}<i class="im z{S.ELEM[e]}"></i>' for e, v in foe[2]) + '</div>'
    html = f'<div class="sh">{bar}{rib}<div class="bok"><u class="c1"></u><u class="c2"></u><u class="c3"></u><u class="c4"></u>{half(R["tech"], 0, "Techniques", "skills_tech.webp")}{half(R["charm"], 1, "Charms", "skills_charm.webp")}</div><div class="gd"></div>{ttl}{my}</div>'
    st = CSS.replace('F1', F1).replace('F2', F2).replace('SKY', url(bg)).replace('GOD', url(gd)); st += '.sh{--r0:#2d5a9e;--r1:#6b3aa6;--r2:#9c4a0c;--r3:#75600a;--r4:#a3271f;--r5:#176a4c}'
    gdc = A.CSS[A.CSS.index('.gd{'):]; gdc = gdc[:gdc.index('\n')].replace('GOD', url(gd))
    return '<style>' + S.images() + tiers.CSS + gdc + st + sheet() + '</style>' + html


BOARDS = [('Skills_Book_L.dc.html', 'Skills · spell book · day', lambda: page('1|Shushi', 1, 'Sorcerer'), 1440, 900), ('Skills_BookLate_L.dc.html', 'Skills · spell book in the last region · day', lambda: page('7|Shushi', 7, 'Entropist'), 1440, 900)]
