"""Shared tokens, sprites and shell for the SxS hub design boards.

Generates static .dc.html artboards (no holes/loops: everything is expanded here),
in two themes from the same markup: light G (class R) and dark (class R dk).
Sprites: spr('relics/61405') -> local preview path or /_blob/<id> from blobs.json.
"""
import released
import json, os, sqlite3, html
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
SXS = os.path.abspath(os.path.join(ROOT, '..', '..'))
ICONS = os.path.join(SXS, 'data', 'icons')
SPRITES = os.path.join(ROOT, 'sprites')
BLOBS_FILE = os.path.join(ROOT, 'blobs.json')
MODE = {'canvas': False}
NEEDED = set()

def db():
    return sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)

def q(sql, *a):
    c = db(); r = c.execute(sql, a).fetchall(); c.close(); return r

def esc(s):
    return html.escape(str(s), quote=True)

def _flat(key):
    return key.replace('/', '_') + '.png'

def spr(key, size=112):
    """key = path under data/icons without .png"""
    flat = _flat(key)
    out = os.path.join(SPRITES, flat)
    if not os.path.exists(out):
        src = os.path.join(ICONS, key + '.png')
        im = Image.open(src).convert('RGBA')
        im.thumbnail((size, size), Image.LANCZOS)
        im.save(out, optimize=True)
    NEEDED.add(flat)
    if MODE['canvas']:
        blobs = json.load(open(BLOBS_FILE)) if os.path.exists(BLOBS_FILE) else {}
        if flat not in blobs:
            raise KeyError('not uploaded: ' + flat)
        return blobs[flat]
    return '../../sprites/' + flat

# ---------- names ----------
QNAME = {'White': 'Common', 'Blue': 'Rare', 'Purple': 'Epic', 'Orange': 'Legendary', 'Gold': 'Mythic', 'Red': 'Divine', 'Rainbow': 'Chroma',
         'Mythic': 'Mythic', 'Legendary': 'Legendary', 'Epic': 'Epic'}
QCLS = {'White': 'q0', 'Blue': 'q1', 'Purple': 'q2', 'Orange': 'q3', 'Gold': 'q4', 'Red': 'q5', 'Rainbow': 'q6',
        'Common': 'q0', 'Rare': 'q1', 'Epic': 'q2', 'Legendary': 'q3', 'Mythic': 'q4', 'Divine': 'q5', 'Chroma': 'q6'}
CLASSES = [('Mage', 'Fashi'), ('Warrior', 'Zhanshi'), ('Sorcerer', 'Shushi'), ('Sage', 'Xianzhe'), ('Duelist', 'Doushi'), ('Knight', 'Huwei')]
ISLANDS = ['Verdantglade', 'Cinder Ridge', 'Aqualis', 'Loong Haven', 'Aethyris', 'Harpadia', 'Ignis', 'Aeperis']
MODES = [('Packs', 'Packs'), ('Bosses', 'Bosses'), ('Events_DPS', 'Events'), ('PvP_Arena', 'Arena')]
ELEMENTS = ['Fire', 'Water', 'Wind', 'Light', 'Dark']

def item_name(i):
    r = q('select name from items where id=?', i)
    return r[0][0] if r else str(i)

# ---------- CSS ----------
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@500;700;800;900&amp;family=Asap+Condensed:wght@500;600;700&amp;display=swap">'

CSS = r"""
body{margin:0}*{box-sizing:border-box}button{font:inherit;color:inherit;cursor:pointer;border:0;background:none;padding:0}a{color:inherit;text-decoration:none}
.R{--page:#dfdfdb;--panel:#ececea;--card:#fafaf7;--raised:#ffffff;--bar:#2a2a2a;--barInk:#f2f2f2;--barMuted:#a9a9a4;--ink:#2a2a2a;--muted:#62625f;--line:#d6d6d0;--lip:#c9c9c4;--chip:#e2e2dc;--sel:#e4e7c4;--selRing:#cdd06c;--lime:#dfe55a;--lime1:#e4e793;--lime2:#cdd06c;--limeLip:#a3a747;--good:#5f6a12;--bad:#a63d2a;--asInk:#7d5200;--asLine:#c98a12;--frame:radial-gradient(circle at 50% 35%,#ffffff,#e7e7e2);--ringOn:#b5ba3c;--ringOff:#d3d3cc;--disc:#2a2a2a;--shadow:0 6px 18px #00000021;--hair:transparent;
--tSSS:#7c4dce;--tSS:#b83280;--tS:#c8452d;--tA:#b97c0a;--tB:#3d7a5a;--tC:#3a6ea8;--tD:#77736a;--tInk:#fff;
--q0:#a7aeb4;--q1:#4f91dd;--q2:#9a63d8;--q3:#e08a35;--q4:#d8b23a;--q5:#d0493f;--eFire:#d9572f;--eWater:#3b86cc;--eWind:#2f9e6c;--eLight:#c79d17;--eDark:#7a55c2;
position:relative;overflow:hidden;color:var(--ink);font:500 14px 'M PLUS Rounded 1c',sans-serif;background:var(--page)}
.R.dk{--page:#111312;--panel:#1a1d1b;--card:#222623;--raised:#2c312d;--bar:#2c312d;--barInk:#e4e6df;--barMuted:#9a9e97;--ink:#e4e6df;--muted:#9a9e97;--line:#343a35;--lip:transparent;--chip:#2c312d;--sel:#353a26;--selRing:#b3b86a;--lime:#d2d67f;--lime1:#d2d67f;--lime2:#b3b86a;--limeLip:#7d8147;--good:#c6cb80;--bad:#f08a73;--asInk:#e8b04a;--asLine:#e8b04a99;--frame:radial-gradient(circle at 50% 35%,#343a35,#1d201e);--ringOn:#d2d67f;--ringOff:#d2d67f4d;--disc:#0f110f;--shadow:none;--hair:#ffffff14;
--tSSS:#b99bff;--tSS:#f07ab8;--tS:#f0735c;--tA:#e8b04a;--tB:#6cbd93;--tC:#72a8e0;--tD:#a29d93;--tInk:#151715}
.top{height:56px;background:var(--bar);color:var(--barInk);display:flex;align-items:center;padding:0 16px 0 20px;gap:18px;box-shadow:0 2px 8px #0003;border-bottom:1px solid var(--hair);position:relative;z-index:3}
.brand{display:flex;align-items:center;gap:9px;font:900 18px 'M PLUS Rounded 1c';white-space:nowrap}.brand i{width:14px;height:14px;transform:rotate(45deg);background:linear-gradient(var(--lime1),var(--lime2));border-radius:3px;box-shadow:0 0 0 2px #ffffff30}
.nav{display:flex;gap:2px;flex:1}.nav a{padding:8px 13px;border-radius:999px;font:700 14px 'M PLUS Rounded 1c';color:var(--barInk);opacity:.86;white-space:nowrap}.nav a:hover{background:#ffffff14;opacity:1}
.nav a.on,.lime{background:linear-gradient(var(--lime1),var(--lime2));color:#262626;opacity:1;box-shadow:inset 0 1.5px 0 #fff9,inset 0 -2px 0 var(--limeLip)}
.ts{display:flex;align-items:center;gap:8px;font:600 12px 'Asap Condensed';letter-spacing:.8px;text-transform:uppercase;color:var(--barMuted)}.ts .sw{width:44px;height:24px;border-radius:999px;background:#111;position:relative;box-shadow:inset 0 2px 3px #000a}.ts .kn{position:absolute;left:3px;top:3px;width:18px;height:18px;border-radius:50%;background:#f2f2f2}.dk .ts .kn{left:23px;background:linear-gradient(var(--lime1),var(--lime2))}
.pchip{display:flex;align-items:center;gap:9px;background:#ffffff12;border-radius:999px;padding:4px 14px 4px 4px;white-space:nowrap}.pchip .lv{display:flex;flex-direction:column;line-height:1.1}.pchip b{font:800 13.5px 'M PLUS Rounded 1c'}.pchip small{font:600 11.5px 'Asap Condensed';color:var(--barMuted)}
.disc{border-radius:50%;background:var(--disc);display:inline-flex;align-items:center;justify-content:center;flex:0 0 auto}.disc img{width:66%;height:66%;object-fit:contain}
.ctx{height:62px;display:flex;align-items:center;gap:14px;padding:0 24px;border-bottom:1px solid var(--line)}
.isl{display:flex;align-items:center;gap:10px;background:var(--bar);color:var(--barInk);border-radius:999px;padding:5px 6px 5px 16px;box-shadow:0 3px 10px #0003;border:1px solid var(--hair)}
.lab{font:600 11px 'Asap Condensed';letter-spacing:1px;text-transform:uppercase;color:var(--muted)}.isl .lab,.cap .lab{color:var(--barMuted)}
.isl b{font:800 17px 'M PLUS Rounded 1c'}.isl .dots{display:flex;gap:3px;margin:0 2px}.isl .dots i{width:7px;height:7px;border-radius:2px;background:#ffffff30;transform:rotate(45deg)}.isl .dots i.d{background:var(--lime2)}.isl .dots i.c{background:var(--lime1);box-shadow:0 0 0 2px #ffffff50}
.arw{width:28px;height:28px;border-radius:50%;background:#ffffff18;display:inline-flex;align-items:center;justify-content:center;font:800 14px 'M PLUS Rounded 1c';color:var(--barInk)}
.cls{display:flex;align-items:center;gap:4px;background:var(--card);border-radius:999px;padding:4px;box-shadow:0 2px 0 var(--lip);border:1px solid var(--hair)}
.cls button{display:flex;align-items:center;gap:6px;border-radius:999px;padding:2px;font:800 13px 'M PLUS Rounded 1c'}.cls button.on{background:var(--sel);box-shadow:inset 0 0 0 2px var(--selRing);padding-right:12px}
.kit{display:flex;align-items:center;gap:6px;border-left:1px solid var(--line);margin-left:4px;padding:0 10px 0 12px;font:700 13px 'M PLUS Rounded 1c'}.kit .lab{margin-right:2px}
.cap{display:flex;align-items:center;background:var(--bar);border-radius:999px;padding:4px;gap:2px;box-shadow:0 3px 10px #0003;border:1px solid var(--hair)}.cap .lab{padding:0 8px 0 12px}
.cap button{padding:7px 16px;border-radius:999px;color:var(--barInk);font:700 13.5px 'M PLUS Rounded 1c'}.cap button.on{background:linear-gradient(var(--lime1),var(--lime2));color:#262626;box-shadow:inset 0 1.5px 0 #fff9,inset 0 -2px 0 var(--limeLip)}
.main{position:absolute;left:0;right:0;top:118px;bottom:30px;padding:16px 24px;display:flex;flex-direction:column;gap:14px;overflow:hidden}
.foot{position:absolute;left:0;right:0;bottom:0;height:30px;display:flex;align-items:center;gap:16px;padding:0 24px;font:500 12px 'Asap Condensed';color:var(--muted);border-top:1px solid var(--line)}.foot .sp{flex:1}
.ph1{display:flex;align-items:center;gap:16px}.ph1 h1{margin:0;font:900 25px 'M PLUS Rounded 1c'}.ph1 .sub{font:500 13.5px 'Asap Condensed';color:var(--muted)}
.tabs{display:flex;gap:4px;background:var(--chip);border-radius:999px;padding:4px}.tabs button{padding:6px 16px;border-radius:999px;font:700 13.5px 'M PLUS Rounded 1c';color:var(--muted)}.tabs button.on{background:var(--bar);color:var(--lime1);box-shadow:0 2px 6px #0003}
.pan{position:relative;background:var(--panel);border-radius:14px;box-shadow:var(--shadow);border:1px solid var(--hair);display:flex;flex-direction:column;min-width:0}
.phd{position:relative;background:var(--bar);color:var(--barInk);border-radius:14px 14px 0 0;padding:9px 16px;display:flex;align-items:center;gap:10px}.phd h2{margin:0;font:800 16.5px 'M PLUS Rounded 1c'}.phd .lab{color:var(--barMuted)}.phd .sp{flex:1}
.cb{position:absolute;width:12px;height:12px;border:2.5px solid #f2f2f2;transform:rotate(45deg);background:var(--bar);z-index:2}.cb.c1{left:-5px;top:-5px}.cb.c2{right:-5px;top:-5px}.dk .cb{border-color:var(--lime2)}
.pbd{padding:12px 14px;display:flex;flex-direction:column;gap:10px;min-height:0}
.sh{display:flex;align-items:center;gap:8px}.sh h3{margin:0;font:800 14px 'M PLUS Rounded 1c'}.sh::before{content:'';width:8px;height:8px;transform:rotate(45deg);border-radius:2px;background:var(--lime2);box-shadow:0 0 0 2px var(--sel)}.sh .hint{font:500 12px 'Asap Condensed';color:var(--muted)}.sh .sp{flex:1}
.card{background:var(--card);border-radius:12px;box-shadow:0 2px 0 var(--lip);border:1px solid var(--hair)}
.t{display:inline-flex;align-items:center;justify-content:center;min-width:30px;height:30px;padding:0 6px;border-radius:9px;color:var(--tInk);font:900 15px 'M PLUS Rounded 1c';box-shadow:inset 0 -2px 0 #0003}
.tSSS{background:var(--tSSS)}.tSS{background:var(--tSS)}.tS{background:var(--tS)}.tA{background:var(--tA)}.tB{background:var(--tB)}.tC{background:var(--tC)}.tD{background:var(--tD)}
.q0{--qc:var(--q0)}.q1{--qc:var(--q1)}.q2{--qc:var(--q2)}.q3{--qc:var(--q3)}.q4{--qc:var(--q4)}.q5{--qc:var(--q5)}
.fq{position:relative;width:56px;height:56px;border-radius:13px;background:var(--frame);box-shadow:inset 0 0 0 2.5px var(--qc),0 2px 0 var(--lip);display:flex;align-items:center;justify-content:center;flex:0 0 auto}.fq>img{width:80%;height:80%;object-fit:contain}
.fq.q6{box-shadow:0 2px 0 var(--lip)}.fq.q6::before{content:'';position:absolute;inset:0;border-radius:13px;padding:2.5px;background:conic-gradient(#e5534b,#e0a33a,#d8d24a,#53b36b,#3d8fd6,#8a5bd6,#e5534b);-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude}
.fq .el{position:absolute;right:-5px;bottom:-5px;width:20px;height:20px}.fq .n{position:absolute;right:-4px;top:-6px;background:var(--bar);color:var(--barInk);font:700 11px/17px 'Asap Condensed';padding:0 5px;border-radius:999px}
.eFire{background:var(--eFire)}.eWater{background:var(--eWater)}.eWind{background:var(--eWind)}.eLight{background:var(--eLight)}.eDark{background:var(--eDark)}
.as{display:inline-flex;align-items:center;height:17px;padding:0 6px;border-radius:999px;border:1px dashed var(--asLine);color:var(--asInk);font:700 10.5px 'Asap Condensed';letter-spacing:.3px;vertical-align:middle;white-space:nowrap}
.chip{display:inline-flex;align-items:center;gap:6px;height:30px;padding:0 12px;border-radius:999px;background:var(--chip);font:700 12.5px 'M PLUS Rounded 1c';color:var(--ink);white-space:nowrap}.chip.on{background:var(--sel);box-shadow:inset 0 0 0 2px var(--selRing)}.chip img{width:18px;height:18px}
.rb{display:inline-flex;align-items:center;justify-content:center;gap:6px;height:38px;padding:0 20px;border-radius:12px;font:800 14px 'M PLUS Rounded 1c';color:#262626;background:linear-gradient(var(--lime1),var(--lime2));box-shadow:inset 0 2px 0 #fffa,inset 0 -3px 0 var(--limeLip),0 2px 0 #0003}
.gb{display:inline-flex;align-items:center;justify-content:center;gap:6px;height:38px;padding:0 18px;border-radius:12px;font:700 14px 'M PLUS Rounded 1c';color:var(--ink);background:transparent;box-shadow:inset 0 0 0 2px var(--line)}
.db{display:inline-flex;align-items:center;justify-content:center;gap:6px;height:38px;padding:0 18px;border-radius:12px;font:700 14px 'M PLUS Rounded 1c';color:var(--barInk);background:var(--bar);box-shadow:0 2px 0 #0004}
.stp{display:inline-flex;align-items:center;gap:4px;background:var(--chip);border-radius:999px;padding:3px}.stp button{width:26px;height:26px;border-radius:50%;background:var(--raised);font:800 15px/26px 'M PLUS Rounded 1c';box-shadow:0 1px 0 var(--lip)}.stp b{min-width:30px;text-align:center;font:800 14px 'M PLUS Rounded 1c'}
.lnk{font:700 12.5px 'M PLUS Rounded 1c';color:var(--good);white-space:nowrap}.mut{color:var(--muted)}.sm{font:500 12.5px 'Asap Condensed'}.xs{font:600 11.5px 'Asap Condensed';color:var(--muted)}.good{color:var(--good)}.bad{color:var(--bad)}.num{font:800 14px 'M PLUS Rounded 1c'}
.pbar{height:8px;border-radius:999px;background:var(--chip);overflow:hidden}.pbar i{display:block;height:100%;border-radius:999px;background:linear-gradient(var(--lime1),var(--lime2));box-shadow:inset 0 -1.5px 0 var(--limeLip)}
.tbl{width:100%;border-collapse:separate;border-spacing:0;font:500 13px 'Asap Condensed'}.tbl th{text-align:left;font:600 11px 'Asap Condensed';letter-spacing:.8px;text-transform:uppercase;color:var(--muted);padding:6px 10px;border-bottom:1px solid var(--line)}.tbl td{padding:7px 10px;border-bottom:1px solid var(--line)}.tbl tr.me td{background:var(--sel)}.tbl td b{font:800 13.5px 'M PLUS Rounded 1c'}
.row{display:flex;gap:14px;min-height:0}.col{display:flex;flex-direction:column;gap:10px;min-width:0}.g{display:grid;gap:10px}
"""

def _el(e, size=20):
    return f'<span class="disc e{e}" style="width:{size}px;height:{size}px"><img src="{spr("elements/" + e, 48)}" alt="{e}"></span>'

def el_disc(e, size=20):
    return _el(e, size)

def class_disc(file, size=30, alt=''):
    return f'<span class="disc" style="width:{size}px;height:{size}px"><img src="{spr("classes/" + file, 80)}" alt="{esc(alt)}"></span>'

def frame(key, quality, alt='', size=56, el=None, n=None, cls=''):
    qc = QCLS.get(quality, 'q0')
    extra = ''
    if el:
        extra += f'<span class="el">{_el(el, 20)}</span>'
    if n is not None:
        extra += f'<span class="n">{esc(n)}</span>'
    st = '' if size == 56 else f' style="width:{size}px;height:{size}px;border-radius:{max(8, size // 4)}px"'
    return f'<span class="fq {qc} {cls}"{st}><img src="{spr(key)}" alt="{esc(alt)}">{extra}</span>'

def tier(t, size=None):
    st = '' if not size else f' style="min-width:{size}px;height:{size}px;font-size:{int(size * .5)}px;border-radius:{int(size * .3)}px"'
    return f'<span class="t t{t}"{st}>{t}</span>'

ASSUMED = '<span class="as" title="Assumed figure: not from game tables">assumed</span>'

def panel(title, body, right='', diamonds=True, style='', bstyle='', lab=''):
    cb = '<i class="cb c1"></i><i class="cb c2"></i>' if diamonds else ''
    labh = f'<span class="lab">{lab}</span>' if lab else ''
    return f'<section class="pan" style="{style}"><header class="phd">{cb}<h2>{title}</h2>{labh}<span class="sp"></span>{right}</header><div class="pbd" style="{bstyle}">{body}</div></section>'

def sh(title, hint='', right=''):
    h = f'<span class="hint">{hint}</span>' if hint else ''
    return f'<div class="sh"><h3>{title}</h3>{h}<span class="sp"></span>{right}</div>'

NAV = ['Classes', 'Relics', 'Pets', 'Gear', 'Skills', 'Map & Dishes', 'Wishes & Gachas']

def topbar(active, theme):
    tabs = ''.join(f'<a href="#" class="{"on" if n == active else ""}">{esc(n)}</a>' for n in NAV)
    on = ' style="box-shadow:0 0 0 2px var(--lime2)"' if active == 'Profile' else ''
    return (f'<header class="top"><div class="brand"><i></i>SxS Hub</div><nav class="nav" aria-label="Pages">{tabs}</nav>'
            f'<div class="ts" role="switch" aria-checked="{"true" if theme == "dk" else "false"}" aria-label="Dark theme">{"Dark" if theme == "dk" else "Light"}<span class="sw"><span class="kn"></span></span></div>'
            f'<a href="#" class="pchip"{on} aria-label="Open profile">{class_disc("Shushi", 32, "Sorcerer")}<span class="lv"><b>Sorcerer · Fire</b><small>Profile · Aqualis</small></span></a></header>')

def island_pill(i=2):
    dots = ''.join(f'<i class="{"c" if k == i else ("d" if k < i else "")}"></i>' for k in range(8))
    return (f'<div class="isl" role="group" aria-label="Island"><span class="lab">Island</span><b>{ISLANDS[i]}</b>'
            f'<span class="dots" aria-hidden="true">{dots}</span><button class="arw" aria-label="Previous island">‹</button><button class="arw" aria-label="Next island">›</button></div>')

def class_picker(active='Sorcerer', kit='Fire'):
    bs = ''
    for name, f in CLASSES:
        on = name == active
        bs += f'<button class="{"on" if on else ""}" aria-pressed="{"true" if on else "false"}" aria-label="{name}">{class_disc(f, 30, name)}{name if on else ""}</button>'
    kitp = f'<span class="kit"><span class="lab">Kit</span>{kit}<span class="mut">▾</span></span>' if kit else ''
    return f'<div class="cls" role="group" aria-label="Class">{bs}{kitp}</div>'

def mode_switch(active='Packs', label=True):
    bs = ''.join(f'<button class="{"on" if k == active else ""}">{v}</button>' for k, v in MODES)
    lab = '<span class="lab">Mode</span>' if label else ''
    return f'<div class="cap" role="group" aria-label="Mode">{lab}{bs}</div>'

def ctxbar(island=2, cls='Sorcerer', kit='Fire', mode='Packs', extra=''):
    parts = []
    if island is not None: parts.append(island_pill(island))
    if cls: parts.append(class_picker(cls, kit))
    if mode: parts.append(mode_switch(mode))
    return f'<div class="ctx">{"".join(parts)}<span style="flex:1"></span>{extra}</div>'

def footer(note=''):
    return (f'<footer class="foot"><span>Planning tool · in-game names</span><span>{ASSUMED} = assumed figure, not from game tables</span>'
            f'<span class="sp"></span><span>{note}</span><span>Data: decoded client tables, 2026-12</span></footer>')

def shell(active, theme, main, ctx=None, note='', h=900):
    ctxh = ctx if ctx is not None else ctxbar()
    top = 118 if ctxh else 56
    return (f'<div class="R {theme}" style="width:1440px;height:{h}px">{topbar(active, theme)}{ctxh}'
            f'<main class="main" style="top:{top}px">{main}</main>{footer(note)}</div>')

def board(title, body, w=1440, h=900):
    extra = head = ''
    if '<!--DATA:' in body: a, b = body.split('<!--DATA:', 1); src, b = b.split('-->', 1); body = a + b; head = f'<script src="{src}"></script>\n'      # big tables live in one shared file, not in every board
    body, _, logic = body.partition('<!--SCRIPT-->')
    import phonefit      # phone pages fit every phone and tablet
    phone = phonefit.on(body, w)
    if phone: head = phonefit.JS + head
    logic = logic or 'class Component extends DCLogic {\nrenderVals() {\nreturn {};\n}\n}'
    body = body.lstrip()
    while body.startswith('<style>'):
        end = body.index('</style>') + 8
        extra += body[7:end - 8]; body = body[end:].lstrip()
    if phone: extra += phonefit.css()
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{esc(title)}</title>
<script src="./support.js"></script>
{head}</head>
<body>
<x-dc>
<helmet>
{FONTS}
<style>{CSS}{extra}</style>
</helmet>
{body}
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{w},"height":{h}}}}}'>
{logic}
</script>
</body>
</html>
'''
