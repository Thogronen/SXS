"""Prayer: the Goddess Statue's page (user, 25 Dec), opened by the statue at home. The room for skills: Prayer, My skills, Tier list. Scene and timings from the game (extract_pray.py), drawing in pray.js.
Which skills: Standard = your class and the ones before it, Premium = only your class (notes/goddess_prayer.md). Nothing here changes what you marked as learned: it is a try-out."""
import released
import hashlib, json, os, re, sqlite3
from PIL import Image, ImageDraw
import tiers, p_class as C
from core import SPRITES
from p_one import trim, url
from p_relics3 import HOME
from p_cabinet import F1, F2
HERE = os.path.dirname(os.path.abspath(__file__)); COLS = 20


def data():
    out, one, isl, cap, used, gl = C.data(); plain = lambda t: re.sub('\ue001\\d+\ue002|\ue000', '', t)
    c = sqlite3.connect('file:' + os.path.join(HERE, '..', '..', 'data', 'sxs.db').replace('\\', '/') + '?mode=ro', uri=True); qual = dict(c.execute('select ClassId, Quality from TbItemInfo where ClassId between 10000 and 10999')); c.close()
    sk = {u[0]: [j, u[1], {'Orange': 'o', 'Purple': 'p', 'Blue': 'b'}[qual[u[0]]], plain(u[2])] for j, u in enumerate(used)}
    lines = [dict(k=l['k'], q=l['q'], e=[len(used) + l['a'] * 8 + i for i in range(8)]) for l in out]
    return sk, lines, isl, cap, [u[0] for u in used]


def steps():
    c = sqlite3.connect('file:' + os.path.join(HERE, '..', '..', 'data', 'sxs.db').replace('\\', '/') + '?mode=ro', uri=True); L = [p for p, in c.execute('select Piece from TbSkillRankInfo order by Rank')]; c.close(); return L


def sheet(ids):
    """Every skill at 112 px (the class pages use 80), then the 32 class emblems."""
    n = 'pray_skills_' + hashlib.sha256(json.dumps([ids, C.EMBLEMS]).encode()).hexdigest()[:8] + '.webp'; f = os.path.join(SPRITES, n); rows = -(-(len(ids) + len(C.EMBLEMS)) // COLS)
    if not os.path.exists(f):
        o = Image.new('RGBA', (COLS * 112, rows * 112))
        for j, s in enumerate(ids): trim(f'items/{s}'); m = Image.open(os.path.join(SPRITES, f'trim_items_{s}.png')).convert('RGBA'); m = m.resize((110, round(110 * m.height / m.width)), Image.LANCZOS); o.paste(m, (j % COLS * 112 + 1, j // COLS * 112 + (112 - m.height) // 2))
        for j, (e, col) in enumerate(C.EMBLEMS, len(ids)):
            d = Image.new('RGBA', (312, 312)); ImageDraw.Draw(d).ellipse((0, 0, 311, 311), fill=col); m = Image.open(os.path.join(HERE, '..', '..', 'data', 'icons', 'classes', f'{e}.png')).convert('RGBA'); m = m.crop(m.getbbox()); m.thumbnail((216, 216), Image.LANCZOS); d.alpha_composite(m, ((312 - m.width) // 2, (312 - m.height) // 2)); o.paste(d.resize((110, 110), Image.LANCZOS), (j % COLS * 112 + 1, j // COLS * 112 + 1))
        o.save(f, quality=84, method=6)
    return n, rows


CSS = """
.pry{--panel:#f6f5f0;--txt:#23252b;--mu:#5d606a;--hr:rgba(40,44,60,.14)}.pry.n{--panel:#262a36;--txt:#f1f1ee;--mu:#b4b8c4;--hr:rgba(220,226,255,.15)}.clp.pry{background:#26305a}.pry canvas{position:absolute;inset:0;width:100%;height:100%}.pry .sbar{z-index:4}
.sbar .pks{margin-left:auto;display:flex;gap:4px}.sbar .pks button{height:42px;padding:0 16px;border-radius:10px;font:600 15px/42px F2;color:#c4c4bf}.sbar .pks button:hover{background:#3b3b38}.sbar .pks .on,.sbar .pks .on:hover{background:#e4e793;color:#2a2a2a;font-weight:700}.sbar .psp{width:1px;height:30px;margin:0 8px;background:rgba(255,255,255,.16)}.pem{display:inline-block;width:34px;height:34px;border-radius:50%;background:url(@SK) 0 0/2000% auto}
.sbar .prs{margin-left:auto;height:36px;padding:0 16px;border-radius:10px;font:700 15px/36px F2;background:#3b3b38;color:#f2f2ea}.sbar .prs:hover{background:#4a4a46}
.pry .prb{position:absolute;left:0;right:0;bottom:34px;z-index:3;display:flex;justify-content:center;gap:14px;pointer-events:none;transition:opacity .15s}.pry .prb.off{opacity:0}.pry .prb.off .pbt{pointer-events:none}.pry .pbt{pointer-events:auto;display:flex;align-items:center;justify-content:center;gap:8px;width:176px;height:52px;border-radius:26px;background:#2a2a2a;color:#f4f4f0;font:800 17px/52px F1;box-shadow:0 4px 14px rgba(10,14,30,.4)}.pry .pbt:hover{background:#3a3a38}.pry .pbt:active{translate:0 1px}.pry .pbt.s1{background:#f4f4f0;color:#2a2a2a}.pry .pbt.s1:hover{background:#fff}.pry .pbt i{width:28px;height:28px;background-size:contain;background-position:50%;background-repeat:no-repeat}.pry .pco0{background-image:url(@C0)}.pry .pco1{background-image:url(@C1)}
.pry .pon{position:absolute;left:50%;top:43%;z-index:2;width:760px;margin-left:-380px;height:0;text-align:center;color:#f4f4f6;pointer-events:none}.pry .pon>div{position:absolute;left:0;right:0}.pry .pon .pa{bottom:128px;animation:pin .35s ease-out both}.pry .pon b{display:block;font:900 30px/38px F1}.pry .pon em{display:block;font:700 16px/22px F2;font-style:normal}.pry .pon .pb{top:140px;animation:pin .35s .2s ease-out both}.pry .pon .pb>span{display:block;font:600 15px/20px F2;color:#c3c7d6}.pry .pon p{margin:8px auto 0;width:600px;font:500 17px/24px F2;text-wrap:balance}@keyframes pin{from{opacity:0;translate:0 -8px}}
.pry .phs{position:absolute;inset:0;z-index:20;background:rgba(14,16,28,.55);display:grid;place-items:center}.pry .phw{width:900px;max-height:800px;box-sizing:border-box;display:flex;flex-direction:column;background:var(--panel);color:var(--txt);border-radius:18px;padding:22px 28px 18px;box-shadow:0 18px 50px rgba(10,12,28,.45)}.pry .phh{display:flex;align-items:center;justify-content:space-between;margin-bottom:6px}.pry .phh h2{margin:0;font:900 22px/30px F1}.pry .phh button,.pry .phf button{height:34px;padding:0 15px;border-radius:10px;background:var(--hr);color:var(--txt);font:700 14.5px/34px F2}
.pry .phl{overflow-y:auto;scrollbar-width:thin}.pry .phr{display:grid;grid-template-columns:104px 1fr 64px 44px;gap:14px;align-items:start;padding:11px 0;border-top:1px solid var(--hr);font:600 15.5px/36px F2}.pry .phr>b{font:800 16px/36px F1}.pry .phr>strong{text-align:right;font:800 17px/36px F1}.pry .phr>span{text-align:right;color:var(--mu)}.pry .phg{display:flex;flex-wrap:wrap;gap:7px 9px}.pry .phg>em{font-style:normal;color:var(--mu)}.pry .psk{position:relative;width:40px;height:40px}.pry .psk i{display:block;width:40px;height:40px;background:url(@SK) 0 0/2000% auto}.pry .psk.no i{filter:grayscale(1);opacity:.32}.pry .psk u{position:absolute;right:-5px;bottom:-3px;padding:0 5px;border-radius:7px;background:#2a2a2a;color:#e4e793;font:700 12px/15px F2;text-decoration:none}.pry .psk i{border-radius:50%}.pry .psk u:empty{display:none}.pry .sx u:before{content:'';display:inline-block;width:12px;height:12px;margin-right:2px;background:var(--s) 50%/contain no-repeat;vertical-align:-2px}
.pry .phf{display:flex;align-items:center;justify-content:space-between;gap:20px;min-height:34px;padding-top:12px;border-top:1px solid var(--hr);font:500 15px/20px F2;color:var(--mu)}
"""


def board(th=''):
    sk, lines, isl, cap, ids = data(); sh, rows = sheet(ids); js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')); each = C_each; when = C_when
    bar = ('<div class="sbar"><div><a class="hm" href="#" aria-label="Back to the home">' + HOME + '</a><button class="tb on" aria-pressed="true">Prayer</button><a class="tb" href="#" aria-label="My skills">Spell book</a><a class="tb" href="#" aria-label="Tier list">Tier list</a><button class="prs" onClick="{{open}}">{{rn}}</button></div><div>'
           + each('isl', 'x', '<button class="{{x.c}}" onClick="{{x.go}}" title="{{x.n}}" aria-label="{{x.n}}"><i class="{{x.im}}"></i>' + when('x.sel', '<span>{{x.n}}<small>{{x.lv}}</small></span>') + '</button>') + '<i class="psp"></i>'
           + each('cls', 'x', '<button class="{{x.c}}" onClick="{{x.go}}" title="{{x.n}}" aria-label="{{x.n}}"><i class="pem" style="{{x.st}}"></i>' + when('x.sel', '<span>{{x.n}}</span>') + '</button>')
           + '<div class="pks">' + each('kinds', 'x', '<button class="{{x.c}}" onClick="{{x.go}}" aria-pressed="{{x.on}}">{{x.n}}</button>') + '</div></div></div>')
    body = ('<canvas ref="{{scene}}" onClick="{{tap}}" aria-label="The Goddess Statue"></canvas>' + bar
            + when('one', '<div class="pon"><div class="pa"><b>{{r.n}}</b><em style="{{r.c}}">{{r.k}}</em></div><div class="pb"><span>{{r.t}}</span><p>{{r.d}}</p></div></div>')
            + '<div class="{{wrap}}">' + each('btns', 'x', '<button class="{{x.c}}" onClick="{{x.go}}"><i class="{{x.im}}"></i>{{x.n}}</button>') + '</div>'
            + when('haul', '<div class="phs" onClick="{{shut}}"><section class="phw" role="dialog" aria-label="Results" onClick="{{stay}}"><div class="phh"><h2>{{hh}}</h2><button onClick="{{shut}}">Close</button></div><div class="phl">'
                   + each('rows', 'x', '<div class="phr"><b style="{{x.st}}">{{x.n}}</b><div class="phg">' + when('x.w', '<em>{{x.say}}</em>') + each('x.L', 'y', '<span class="{{y.c}}" title="{{y.t}}"><i style="{{y.st}}"></i><u>{{y.g}}</u></span>') + '</div><span>{{x.o}}</span><strong>{{x.c}}</strong></div>')
                   + '</div><div class="phf"><span>A Rare or better at least every 10 prayers, an Epic every 30, a Legendary every 70.</span>' + when('has', '<button onClick="{{again}}">Start over</button>') + '</div></section></div>'))
    c = (C.CSS[:C.CSS.index('.ctb{')] + CSS).replace('F1', F1).replace('F2', F2)
    for k, f in (('@SK', sh), ('@HALL', 'wd_bg_hall.jpg'), ('@TREE', 'class_tree.webp')): c = c.replace(k, url(f))
    c += ''.join(f'.pry .sx{i}{{--s:url({url(f"q_star{i}.webp")})}}' for i in range(6))
    c = c.replace('@C0', trim('items/110')).replace('@C1', trim('items/118'))
    ki = ''.join(f'.ki{k}{{background-image:url({url(f"kit_isl_{n}.png")})}}' for k, n in enumerate((1, 2, 3, 4, 7, 9, 11, 12)))
    art = {k: url(f) for k, f in (*((f'q{a}{i}', f'q_{b}{i}.webp') for a, b in (('r', 'ring'), ('s', 'star')) for i in range(6)), ('bg1', 'pray_bg1.jpg'), ('bg2', 'pray_bg2.jpg'), ('her1', 'pray_her1.webp'), ('her2', 'pray_her2.webp'), ('fx', 'pray_fx.webp'), ('sk', sh))}
    j = open(os.path.join(HERE, 'pray.js'), encoding='utf-8').read()
    for k, o in (('@STEP', steps()), ('@ISL', isl), ('@CAP', cap), ('@LINES', lines), ('@SK', sk), ('@AT', json.load(open(os.path.join(HERE, 'pray.json')))), ('@SH', rows), ('@ART', art), ('@NIGHT', bool(th))): j = j.replace(k, js(o), 1)
    return f'<style>{tiers.CSS}.im{{display:inline-block;background-size:cover}}{ki}{c}</style><div class="clp sh pry {"n" if th else ""}">{body}</div><!--SCRIPT-->' + j.strip()


C_each = lambda l, a, h: f'<sc-for list="{{{{{l}}}}}" as="{a}">{h}</sc-for>'
C_when = lambda c, h: f'<sc-if value="{{{{{c}}}}}">{h}</sc-if>'
BOARDS = [(f'Prayer_Page_{s}.dc.html', f'Prayer · {t}', (lambda th=th: board(th)), 1440, 900) for th, s, t in (('', 'L', 'day'), ('dk', 'D', 'night'))]
