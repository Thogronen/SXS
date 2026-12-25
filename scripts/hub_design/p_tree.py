"""Pets: you walk up to the tree. Three boards: the tier list (one card per pet, a skill colour slider moves the cards), Upgrades (a calculator) and Summon (try your luck).
Numbers: data/pet_bundle.json (fight model, Mage on Cinder Ridge) and the tables (PT017, PT036, PT039, LM016 in notes/facts.md). Owned pets and levels are examples."""
import released
import random
from p_one import *

B = json.load(open(released.path('data/pet_bundle.json'), encoding='utf-8'))
PETS = {p['name']: p for p in B['pets']}
RM = B['model']['by_region']['1']['Fashi']
RES = {n: {k: v[2] for k, v in o.items()} for n, o in RM['res'].items()}
INV = B['model']['by_class']['Fashi']['invest']
COL = ['Blue', 'Purple', 'Orange', 'Gold', 'Red', 'Rainbow']
CNAME = ['Rare', 'Epic', 'Legendary', 'Mythic', 'Divine', 'Chroma']
CCOL = ['#4f91dd', '#9a63d8', '#e08a35', '#d8b23a', '#d0493f', 'conic-gradient(#e5534b,#e0a33a,#d8d24a,#53b36b,#3d8fd6,#8a5bd6,#e5534b)']
QC_ = {'Epic': 'var(--q2)', 'Legendary': 'var(--q3)', 'Mythic': 'var(--q4)'}
SHARDS = {'Epic': [0, 30, 90, 210, 330, 570], 'Legendary': [None, 0, 60, 180, 300, 540], 'Mythic': [None, None, 0, 120, 240, 480]}
TYPES = [('Attacker', 'Attack', 'wool', 1540), ('Tank', 'Tank', 'eggs', 1550), ('Assistance', 'Support', 'essence', 1530)]
OWN = {'Terragon': 1, 'Kels': 2, 'Armopi': 1, 'Falko': 0, 'Boaro': 1, 'Mandragora': 0}      # example: pet -> its skill colour now
LINE = [('Terragon', 62), ('Kels', 58), ('Armopi', 50)]                                      # example lineup, level belongs to the slot (LM016)
EXP = json.loads(q('select Exp from TbLevelExp where Id=2')[0][0])
first = lambda n: COL.index(next(iter(RES[n])))
BEST = max(o[COL[first(n)]] for n, o in RES.items())                                        # yardstick: the best pet as you first get it. Fixed, so cards can only climb
TIERS = [('S', .75), ('A', .5), ('B', .25), ('C', -1)]
score = lambda n, c: RES[n][COL[c]]
tier_ = lambda n, c: next(t for t, k in TIERS if score(n, c) >= k * BEST)
now = lambda n: OWN.get(n, first(n))
pic = lambda n, s=200: trim(f'companions/pets/{PETS[n]["id"]}', s)

PX, PY, PW, PH = 286, 76, 1134, 808                    # main panel
CW, CH, GX, GY = 112, 109, 7, 8
X0, Y0 = 54, 98                                        # first card inside the panel
COLW = 360


def backdrop(night):
    """The home, seen from close by the tree. Built from the full-size panorama so it stays sharp."""
    flat = f'pets_tree_{"night" if night else "day"}.jpg'; out = os.path.join(SPRITES, flat)
    if not os.path.exists(out):
        k = .8; w, h = round(W / k), round(H / k)
        tx0, ty0, tx1, ty1 = LAYOUT['pieces']['FruitTree']['box']
        x0, y0 = round((tx0 + tx1) / 2 - 165 / k), ty1 + 60 - h
        pan = Image.open(os.path.join(HS, 'panorama' + ('_night' if night else '') + '_bare.png')).convert('RGBA').crop((x0, y0, x0 + w, y0 + h))
        tree = Image.open(os.path.join(HS, 'pieces', 'FruitTree.png')).convert('RGBA').resize((tx1 - tx0, ty1 - ty0), Image.LANCZOS)
        if night:
            r, g, b, a = tree.split(); tree = Image.merge('RGBA', (r.point(lambda v: v * .52), g.point(lambda v: v * .58), b.point(lambda v: v * .82), a))
        bg = Image.new('RGBA', pan.size); top, bot = SKY_NIGHT if night else SKY_DAY
        for y in range(h):
            t = min(1, y / (h * .8)); bg.paste(tuple(int(a + (b - a) * t) for a, b in zip(top, bot)) + (255,), (0, y, w, y + 1))
        bg.alpha_composite(pan); bg.alpha_composite(tree, (tx0 - x0, ty0 - y0))
        bg.convert('RGB').resize((W, H), Image.LANCZOS).save(out, quality=88, optimize=True)
    return url(flat)


def css_t():
    return css() + f"""<style>
.bd{{position:absolute;inset:0;width:1440px;height:900px}}
.pn{{position:absolute;left:{PX}px;top:{PY}px;width:{PW}px;height:{PH}px;background:var(--panel);border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.32)}}
.pn>.bar2{{height:54px;border-radius:16px 16px 0 0;display:flex;align-items:center;gap:14px;padding:0 18px}}
.tabs3{{position:absolute;left:{PX}px;top:16px;display:flex;gap:6px;align-items:center}}
.tabs3 a{{font:900 16px/42px 'M PLUS Rounded 1c';padding:0 22px;border-radius:999px;background:var(--bar);color:#f2f2f2;box-shadow:0 3px 10px rgba(0,0,0,.25)}}
.tabs3 a.on{{background:linear-gradient(var(--lime1),var(--lime2));color:#262626}}
.who{{position:absolute;right:20px;top:16px;display:flex;align-items:center;gap:8px;height:42px;padding:0 18px;border-radius:999px;background:var(--card);color:var(--ink);font:800 14px 'M PLUS Rounded 1c';box-shadow:0 3px 10px rgba(0,0,0,.2)}}.who span{{font:600 13.5px 'Asap Condensed';color:var(--muted)}}
/* lineup */
.lu{{position:absolute;left:20px;top:{PY}px;width:250px;height:{PH}px;display:flex;flex-direction:column;gap:12px}}
.lu h2,.lu .slot{{color:#fff;text-shadow:0 1px 3px rgba(20,26,34,.9),0 0 10px rgba(20,26,34,.55)}}
.lu h2{{margin:0;font:900 19px/26px 'M PLUS Rounded 1c'}}
.slot{{position:relative;display:flex;align-items:center;gap:12px;height:112px}}.slot.first{{height:212px;flex-direction:column;align-items:flex-start;gap:4px}}
.slot .pc{{position:relative;width:104px;height:104px;border-radius:50%;background:radial-gradient(circle at 50% 38%,rgba(255,255,255,.95),rgba(255,255,255,.62));box-shadow:0 0 0 3px var(--qc),0 6px 16px rgba(0,0,0,.3);display:flex;align-items:center;justify-content:center;flex:0 0 auto}}
.slot.first .pc{{width:156px;height:156px}}.slot .pc img{{width:74%;height:74%;object-fit:contain}}
.slot .pc i{{position:absolute;left:2px;top:2px;width:28px;height:28px;border-radius:50%;background:#262626;color:#fff;font:900 15px/28px 'M PLUS Rounded 1c';text-align:center;text-shadow:none}}
.slot b{{display:block;font:900 17px/1.2 'M PLUS Rounded 1c'}}.slot span{{display:block;font:700 14px/1.25 'Asap Condensed'}}
.slot.no .pc{{background:rgba(20,26,34,.35);box-shadow:inset 0 0 0 2px rgba(255,255,255,.55);}}
/* slider */
.sl{{position:relative;display:flex;align-items:center;gap:0;height:34px;border-radius:999px;background:rgba(255,255,255,.13);padding:3px}}
.sl label{{position:relative;font:800 13.5px/28px 'M PLUS Rounded 1c';padding:0 15px 0 13px;border-radius:999px;cursor:pointer;display:flex;align-items:center;gap:7px;color:#e9e9e6;transition:background-color .2s}}
.sl label:hover{{background:rgba(255,255,255,.14)}}
.sl em{{width:11px;height:11px;border-radius:50%;box-shadow:0 0 0 1.5px rgba(255,255,255,.75)}}
.say{{flex:1;font:600 14px/1.2 'Asap Condensed';color:#d5d5d0}}.say span{{display:none}}
.hdc{{position:absolute;top:60px;display:flex;align-items:center;gap:8px;height:34px}}.hdc img{{width:28px;height:28px;object-fit:contain}}.hdc b{{font:900 16px 'M PLUS Rounded 1c'}}.hdc span{{font:600 13.5px 'Asap Condensed';color:var(--muted)}}
.tb{{position:absolute;left:0;top:0;width:{PW}px;transform:translateY(var(--ty));height:var(--th);transition:transform .7s cubic-bezier(.3,.9,.3,1),height .7s cubic-bezier(.3,.9,.3,1)}}
.tb::before{{content:'';position:absolute;left:10px;right:10px;top:-5px;bottom:3px;border-radius:12px;background:var(--card);opacity:.75}}
.tb b{{position:absolute;left:17px;top:calc(50% - 16px);width:30px;height:30px;border-radius:9px;font:900 18px/30px 'M PLUS Rounded 1c';text-align:center;color:var(--tInk);background:var(--c)}}
.pt{{position:absolute;left:0;top:0;width:{CW}px;height:{CH}px;translate:var(--x) var(--y);transition:translate .7s cubic-bezier(.3,.9,.3,1);z-index:1}}
.pt:hover,.pt:focus-within{{z-index:9}}
.pt>a{{position:absolute;inset:0;border-radius:13px;background:linear-gradient(var(--raised),var(--tint));box-shadow:inset 0 0 0 2px var(--qc),0 2px 0 var(--lip);display:flex;flex-direction:column;align-items:center;transition:filter .2s}}
.pt>a:hover{{filter:brightness(1.05)}}
  .pt>a img{{width:78px;height:66px;margin-top:5px;object-fit:contain}}
.pt b{{font:800 12.5px/16px 'M PLUS Rounded 1c';white-space:nowrap}}.pt small{{font:600 12px/14px 'Asap Condensed';color:var(--muted);white-space:nowrap}}
.pt.not>a img{{opacity:.62;filter:grayscale(.55)}}.pt.not>a b{{color:var(--muted)}}.pt.not>a{{box-shadow:inset 0 0 0 2px color-mix(in srgb,var(--qc) 45%,transparent)}}
.pt>a::before{{content:var(--t);position:absolute;left:-3px;top:-4px;min-width:23px;height:21px;border-radius:7px;background:var(--tc);color:var(--tInk);font:900 13.5px/21px 'M PLUS Rounded 1c';text-align:center}}
.pt>a::after{{content:'▲ from ' var(--f);position:absolute;left:24px;white-space:nowrap;top:-4px;opacity:var(--mv);border-radius:7px;padding:0 6px;background:#2e6b2c;color:#fff;font:800 11px/19px 'M PLUS Rounded 1c';transition:opacity .3s .4s}}
.gem{{position:absolute;right:7px;top:8px;width:11px;height:11px;border-radius:50%;background:var(--g);box-shadow:0 0 0 1.5px var(--raised),0 0 0 2.5px rgba(0,0,0,.25)}}
.pop{{position:absolute;top:var(--py);width:328px;background:var(--raised);color:var(--ink);border-radius:14px;box-shadow:0 14px 40px rgba(0,0,0,.42);opacity:0;visibility:hidden;transition:opacity .15s .1s,visibility .15s .1s;overflow:hidden}}
.pt:hover .pop,.pt:focus-within .pop{{opacity:1;visibility:visible}}
.pop header{{display:flex;align-items:baseline;gap:8px;padding:9px 14px}}.pop header b{{font-size:16px;line-height:22px}}.pop header span{{font:600 13px 'Asap Condensed';color:#c4c4bf}}
.pop div{{padding:9px 14px 0}}.pop p{{margin:2px 0 0;font:600 13px/1.28 'Asap Condensed'}}.pop h4{{margin:0;font:800 13.5px 'M PLUS Rounded 1c'}}
.ladder{{display:grid;grid-template-columns:repeat(6,1fr);gap:3px}}.ladder span{{display:flex;flex-direction:column;align-items:center;gap:2px;font:600 11.5px/13px 'Asap Condensed';color:var(--muted);border-radius:8px;padding:4px 0}}.ladder span.me{{background:var(--sel)}}
.ladder u{{text-decoration:none;min-width:24px;height:22px;border-radius:7px;font:900 13px/22px 'M PLUS Rounded 1c';color:var(--tInk);background:var(--c);text-align:center}}
.four{{display:grid;grid-template-columns:repeat(4,1fr);margin-top:9px;border-top:1px solid var(--line);padding:8px 14px 10px!important}}.four span{{font:600 12px 'Asap Condensed';color:var(--muted)}}.four b{{display:block;font-size:13.5px;color:var(--ink)}}
@media (prefers-reduced-motion:reduce){{.pt,.tb{{transition:none}}}}
</style>"""


def rules():
    """Where every card and tier band sits, for each slider position."""
    out = ''
    for st in range(6):
        col = {n: max(now(n), st) if st else now(n) for n in PETS}
        sel = '.R' if st == 0 else f'.R:has(#p{st}:checked)'
        y = Y0
        plan = []
        for t, _ in TIERS:
            cells = [sorted([n for n in PETS if PETS[n]['type'] == ty[0] and tier_(n, col[n]) == t], key=lambda n: -score(n, col[n])) for ty in TYPES]
            lines = max(1, max(-(-len(c) // 3) for c in cells)); empty = not any(cells)
            plan.append((t, cells, 46 if empty else lines * (CH + GY)))
        slack = (PH - 6 - Y0 - sum(h for *_, h in plan)) / 4; assert slack >= 0, st
        for t, cells, h0 in plan:
            h = h0 + slack
            out += f'{sel} .tb{t}{{--ty:{y:.0f}px;--th:{h:.0f}px}}'
            for ci, c in enumerate(cells):
                for i, n in enumerate(c):
                    cx, cy = X0 + ci * COLW + (i % 3) * (CW + GX), round(y + slack / 2) + (i // 3) * (CH + GY)
                    base = tier_(n, now(n)); mv = int(base != t)
                    out += (f'{sel} .k{PETS[n]["id"]}{{--x:{cx}px;--y:{cy}px;--t:"{t}";--tc:var(--t{t});--g:{CCOL[col[n]]};--mv:{mv};--f:"{base}";--py:{min(0, PH - 392 - cy)}px}}')
            y += h
    return '<style>' + out + '</style>'


SOURCE = {'Kels': 'Arena shop: 10 shards for 7,000 Arena Tokens', 'Pandarial': 'Summon shop from server day 92', 'Prismora': 'Summon shop from server day 159', 'Hexitty': 'Summon shop from server day 260'}


def source(p):
    if p['name'] in SOURCE: return SOURCE[p['name']]
    if p['event']: return 'Event only'
    return {'Epic': 'Summon, or 2 Summon Crystals', 'Legendary': 'Summon, or 18 Summon Crystals', 'Mythic': '60 Summon Crystals'}[p['quality']]


def pet_card(n):
    p = PETS[n]; own = n in OWN; ty = [t for t in TYPES if t[0] == p['type']][0]; ci = TYPES.index(ty)
    c0 = now(n); sh_ = SHARDS[p['quality']]
    lad = ''.join(f'<span class="{"me" if c == c0 else ""}">' + (f'<u style="--c:var(--t{tier_(n, c)})">{tier_(n, c)}</u>' if COL[c] in RES[n] else '<u style="background:var(--chip)">&nbsp;</u>')
                  + f'{CNAME[c]}<br>{"" if sh_[c] is None or c <= c0 else format(sh_[c] - sh_[c0], ",")}</span>' for c in range(6))
    s = B['model']['curve'][p['quality']]['70']
    text = p['text'] if len(p['text']) < 330 else p['text'][:p['text'].rfind('. ', 0, 330) + 1]
    pop = (f'<div class="pop" style="padding:0;{"left:" + str(CW + 8) + "px" if ci < 2 else "right:" + str(CW + 8) + "px"}"><header class="bar2"><b>{n}</b><span>{p["quality"]} · {ty[1]} · {"yours" if own else "not yours yet"}</span></header>'
           f'<div><h4>{esc(p["skill"])}</h4><p>{esc(text)}</p></div><div><h4>Where it lands, and the shards it takes</h4><div class="ladder" style="padding:5px 0 0">{lad}</div></div>'
           f'<div><h4>{"More shards" if own else "Where to get it"}</h4><p>{source(p)}</p></div>'
           f'<div class="four">' + ''.join(f'<span>{l}<b>{s[k]:,}</b></span>' for l, k in (('ATK', 'Attack'), ('HP', 'MaxHp'), ('DEF', 'Defence'), ('SPD', 'Speed'))) + '<span style="grid-column:1/5;margin-top:3px">at level 70, the same for every ' + p["quality"] + ' pet</span></div></div>')
    return (f'<div class="pt k{p["id"]}{"" if own else " not"}" style="--qc:{QC_[p["quality"]]};--tint:color-mix(in srgb,{QC_[p["quality"]]} 20%,var(--card))"><a href="#" aria-label="{n}"><img src="{pic(n)}" alt=""><b>{n}</b><small>{esc(p["skill"])}</small><i class="gem"></i></a>{pop}</div>')


def lineup():
    s = ''
    for i, (n, lv) in enumerate(LINE):
        p = PETS[n]
        s += (f'<div class="slot{" first" if not i else ""}" style="--qc:{QC_[p["quality"]]}"><a class="pc" href="#" aria-label="Change slot {i + 1}"><img src="{pic(n)}" alt=""><i>{i + 1}</i></a>'
              f'<div><b>{n}</b><span>Level {lv} · {"skill and full stats" if not i else "half stats"}</span></div></div>')
    s += '<div class="slot no"><div class="pc"><i>4</i></div><div><b>Slot 4</b><span>opens at level 100</span></div></div>'
    return f'<aside class="lu" aria-label="Your lineup"><h2>Your lineup</h2>{s}</aside>'


def shell(theme, on, body):
    tabs = ''.join(f'<a href="#" class="{"on" if t == on else ""}">{t}</a>' for t in ('Pets', 'Upgrades', 'Summon'))
    home_ = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11.5 12 4.5l8 7"/><path d="M6.5 10.5V19h11v-8.5"/></svg>'
    top = tools(); top = top[:top.index('<div class="tools" style')].replace('<nav class="tools" aria-label="Search, wiki and map">', f'<nav class="tools" aria-label="Home, search, wiki and map" style="top:16px;gap:9px"><div class="tl"><a class="find" href="#" aria-label="Back to the home">{home_}</a><em>Home</em></div>')
    return (f'<div class="R {theme or "lt"}" style="width:1440px;height:900px"><img class="bd" src="{backdrop(bool(theme))}" alt="">{top}<nav class="tabs3" aria-label="Pets pages">{tabs}</nav>'
            f'<a class="who" href="#">Mage <span>Cinder Ridge · bosses</span></a>{lineup()}{body}</div>')


def tiers(theme):
    ins = ''.join(f'<input type="radio" class="hid" name="pcol" id="p{i}">' for i in range(6))
    lab = ''.join(f'<label for="p{i}">' + (f'<em style="background:{CCOL[i]}"></em>' if i else '') + f'{"Now" if not i else CNAME[i]}</label>' for i in range(6))
    say = '<span class="s0">Your pets as they are. Faded ones aren\'t yours yet and show their starting colour.</span>' + ''.join(f'<span class="s{i}">Every pet with at least a {CNAME[i]} skill. Green tags show who climbed.</span>' for i in range(1, 6))
    act = ''.join(f'.R:has(#p{i}:checked) .sl label[for=p{i}],' for i in range(1, 6)) + '.R:not(:has([name=pcol]:checked)) .sl label[for=p0],.R:has(#p0:checked) .sl label[for=p0]'
    sh_ = ''.join(f'.R:has(#p{i}:checked) .say .s{i},' for i in range(6)) + '.R:not(:has([name=pcol]:checked)) .say .s0'
    st = f'<style>{act}{{background:#fafaf7;color:#262626}}{sh_}{{display:block}}</style>'
    heads = ''.join(f'<div class="hdc" style="left:{X0 + i * COLW}px"><img src="{trim("items/" + str(m))}" alt=""><b>{t}</b><span>eats {f}</span></div>' for i, (_, t, f, m) in enumerate(TYPES))
    bands = ''.join(f'<div class="tb tb{t}" style="--c:var(--t{t})"><b>{t}</b></div>' for t, _ in TIERS)
    return css_t() + rules() + st + shell(theme, 'Pets', f'<section class="pn">{ins}<div class="bar2"><b style="font:900 15px \'M PLUS Rounded 1c\'">Skill colour</b><div class="sl">{lab}</div><div class="say">{say}</div></div>{heads}{bands}{"".join(pet_card(n) for n in PETS)}</section>')


# ---------- upgrades: a calculator ----------
GOALS = [70, 80, 90, 100]
CAPS = {70: 'Elite III', 80: 'Expert I', 90: 'Expert II', 100: 'Expert III'}
BUD = [250, 500, 1000, 2000, 3000]
SHORT = {'Attack': ('ATK', '#d9572f'), 'Defence': ('DEF', '#3b86cc'), 'MaxHp': ('HP', '#2f9e6c'), 'Speed': ('SPD', '#c79d17')}


def upgrades(theme):
    st = """<style>
.half{position:absolute;top:54px;bottom:0;padding:18px 20px;display:flex;flex-direction:column;gap:14px}
.half h3{margin:0;font:900 18px 'M PLUS Rounded 1c'}.half p{margin:0;font:600 14px/1.3 'Asap Condensed';color:var(--muted)}
.pk{display:flex;gap:6px;align-items:center;flex-wrap:wrap}.pk label{font:800 13.5px/32px 'M PLUS Rounded 1c';padding:0 14px;border-radius:999px;background:var(--chip);cursor:pointer;transition:filter .2s}.pk label:hover{filter:brightness(1.06)}.pk>span{font:700 14px 'Asap Condensed';margin-right:4px}
.fd{display:grid;grid-template-columns:64px 1fr auto;gap:2px 14px;align-items:center;background:var(--card);border-radius:14px;padding:12px 16px;box-shadow:0 2px 0 var(--lip)}
.fd>img{grid-row:span 2;width:60px;height:60px;object-fit:contain}.fd b{font:900 16px 'M PLUS Rounded 1c'}.fd span{font:600 13.5px 'Asap Condensed';color:var(--muted)}
.fd .amt{grid-column:3;grid-row:1/3;display:flex;gap:14px}.amt i{font-style:normal;display:flex;align-items:center;gap:4px;font:900 16px 'M PLUS Rounded 1c'}.amt img{width:34px;height:34px;object-fit:contain}
.lvt{display:grid;grid-template-columns:1fr repeat(5,58px);margin-top:6px}.lvt>*{padding:6px 0;text-align:right;font:700 14px 'Asap Condensed';font-style:normal}.lvt>span{text-align:left;color:var(--muted)}.lvt>b{font:900 14px 'M PLUS Rounded 1c'}.lvt>i,.lvt>b{padding-right:8px}
.sum{background:var(--sel)!important}.gg,.bb,.aa{display:none!important}
.nodes2{display:grid;grid-template-columns:repeat(9,1fr);gap:6px}
.nd{position:relative;height:46px;border-radius:10px;display:flex;flex-direction:column;align-items:center;justify-content:center;background:var(--card);box-shadow:inset 0 0 0 1.5px var(--line);color:var(--muted);transition:background-color .3s,color .3s}
.nd b{font:900 13px/15px 'M PLUS Rounded 1c'}.nd small{font:600 11.5px/13px 'Asap Condensed'}
.res{display:flex;gap:10px}.res div{flex:1;background:var(--card);border-radius:12px;padding:9px 14px;box-shadow:0 2px 0 var(--lip)}.res span{display:block;font:600 13px 'Asap Condensed';color:var(--muted)}.res b{font:900 19px 'M PLUS Rounded 1c'}
"""
    dg, db, da = 0, 1, 1           # shown first: goal 70, 500 materials, Kels
    def on(group, i, d): return [f'.R:has(#{group}{i}:checked)'] + ([f'.R:not(:has([name={group}]:checked))'] if i == d else [])
    pick = lambda group, i, d, what: ','.join(s + ' ' + what for s in on(group, i, d))
    for i in range(4): st += pick('g', i, dg, f'.g{i}') + '{display:flex!important}' + pick('g', i, dg, f'label[for=g{i}]') + '{background:linear-gradient(var(--lime1),var(--lime2));color:#262626}'
    for i in range(4): st += pick('g', i, dg, f'.lvt .l{i}') + '{background:var(--sel)}'
    for i in range(3): st += pick('a', i, da, f'.a{i}') + '{display:flex!important}' + pick('a', i, da, f'label[for=a{i}]') + '{background:var(--ink);color:var(--panel)}'
    for i in range(5):
        st += pick('b', i, db, f'.b{i}') + '{display:block!important}' + pick('b', i, db, f'label[for=b{i}]') + '{background:linear-gradient(var(--lime1),var(--lime2));color:#262626}'
        st += pick('b', i, db, f'.nd.u{i}') + '{background:var(--nc);color:#fff;box-shadow:none}'
    st += '</style>'
    ins = ''.join(f'<input type="radio" class="hid" name="{g}" id="{g}{i}">' for g, k in (('g', 4), ('a', 3), ('b', 5)) for i in range(k))
    def food(x):
        big, mid, small = x // 2000, x % 2000 // 400, -(-(x % 400) // 50)
        return ''.join(f'<i><img src="{trim("items/" + str(i))}" alt="{esc(item_name(i))}">{n:,}</i>' for i, n in ((1502, big), (1501, mid), (1500, small)) if n)
    feed, tot = '', [0] * 4
    for n, lv in LINE:
        am = ''
        for i, g in enumerate(GOALS):
            x = EXP[g] - EXP[lv]; tot[i] += x; am += f'<div class="amt gg g{i}">{food(x)}</div>'
        feed += f'<div class="fd"><img src="{pic(n)}" alt=""><b>Slot {LINE.index((n, lv)) + 1}</b>{am}<span style="grid-column:2">{n} · level {lv} now</span></div>'
    feed += f'<div class="fd sum"><b style="grid-column:1/3">All three</b>' + ''.join(f'<div class="amt gg g{i}">{food(t)}</div>' for i, t in enumerate(tot)) + '<span style="grid-column:1/3">leftovers rounded up</span></div>'
    cv = B['model']['curve']['Legendary']; lv5 = (60, 70, 80, 90, 100)
    feed += ('<div class="lvt"><span>A Legendary pet at level</span>' + ''.join(f'<b class="l{GOALS.index(l) if l in GOALS else "x"}">{l}</b>' for l in lv5)
             + ''.join(f'<span>{t}</span>' + ''.join(f'<i class="l{GOALS.index(l) if l in GOALS else "x"}">{cv[str(l)][k]:,}</i>' for l in lv5) for t, k in (('Attack and Defence', 'Attack'), ('HP', 'MaxHp'), ('Speed', 'Speed'))) + '</div>')
    left = (f'<div class="half" style="left:0;width:500px"><h3>Feeding</h3><p>Levels belong to the slot, not the pet. Swap a pet and it takes over the level.</p>'
            f'<div class="pk"><span>Up to level</span>{"".join(f"<label for=g{i}>{g}</label>" for i, g in enumerate(GOALS))}</div>'
            + ''.join(f'<p class="gg g{i}">Level {g} opens at {CAPS[g]}.</p>' for i, g in enumerate(GOALS)) + feed + '</div>')
    right = ''
    for ai, (n, _) in enumerate(LINE):
        p = PETS[n]; ty = [t for t in TYPES if t[0] == p['type']][0]
        steps = INV['apt_plan'][p['type']]['Orange']; nodes = B['model']['apt_nodes'][str(p['abil'])]
        S = INV['aptitude_type'][p['type']]['Orange']['score']['1.0' if ai == 0 else '0.5']['0']
        tiles = ''
        for i, (nd, lo, hi, cum, _s) in enumerate(steps):
            k = nodes[str(nd)][0]; lab, c = SHORT.get(k, ('CRIT' if 'Crit' in k else 'DMG' if 'Dmg' in k else 'BLK', '#7a55c2'))
            tiles += f'<div class="nd {" ".join(f"u{j}" for j, b in enumerate(BUD) if cum <= b)}" style="--nc:{c}"><b>{lab}</b><small>{i + 1}</small></div>'
        res = ''.join(f'<div class="bb b{j}"><span>Fight score in {"slot 1" if ai == 0 else "a half-stat slot"} (estimate)</span><b>{S["0"]:.0f} → {S[str(b)]:.0f}</b></div>' for j, b in enumerate(BUD))
        done = ''.join(f'<div class="bb b{j}"><span>Steps you can fill</span><b>{sum(1 for x in steps if x[3] <= b)} of {len(steps)}</b></div>' for j, b in enumerate(BUD))
        right += (f'<div class="aa a{ai}" style="flex-direction:column;gap:14px"><div class="res">{done}{res}</div>'
                  f'<p>Fill them in this order, each to level 10. {n} eats {ty[2]}. One Epic counts as 4 Rare.</p><div class="nodes2">{tiles}</div></div>')
    icons = ''.join(f'<label for="a{i}">{n}</label>' for i, (n, _) in enumerate(LINE))
    mats = ''.join(f'<label for="b{i}">{b:,}</label>' for i, b in enumerate(BUD))
    rt = (f'<div class="half" style="left:500px;right:0;border-left:1px solid var(--line)"><h3>Aptitude</h3><div class="pk">{icons}</div><div class="pk"><span>If I have</span>{mats}<span>Rare materials</span></div>{right}</div>')
    return css_t() + st + shell(theme, 'Upgrades', f'<section class="pn">{ins}<div class="bar2"><b style="font:900 17px \'M PLUS Rounded 1c\'">What would it take?</b><span class="say">Pick a goal and see what it costs, before you spend anything in the game.</span></div>{left}{rt}</section>')


# ---------- summon ----------
ODDS = [('Legendary pet', 1.96, 'companions/pets/1604', 'Zeioletus, Terragon, Sylvaerie, Armopi or Herbote', '--q3'), ('Epic pet', 6.37, 'companions/pets/1600', 'Falko, Boaro or Mandragora', '--q2'),
        ('3 Legendary shards', 13.27, 'items/1703', '60 make a pet', '--q3'), ('3 Epic shards', 7.96, 'items/1700', '30 make a pet', '--q2'), ('Summon Crystal', 12.04, 'items/25', '18 buy a Legendary pet', '--q3'),
        ('Epic materials', 14.16, 'items/1541', 'for aptitude', '--q2'), ('Rare materials', 44.24, 'items/1540', 'for aptitude', '--q1')]
CELL, NC = 96, 50


def reel():
    """Five strips of 50 prizes at the real odds. Each of the ten windows runs over one of them; the moment you press decides where it stops."""
    out = os.path.join(SPRITES, 'summon_reels.png')
    if not os.path.exists(out):
        rnd = random.Random(7); im = Image.new('RGBA', (CELL * 5, CELL * NC), (0, 0, 0, 0))
        pool = [(1, [1603, 1604, 1605, 1607, 1608], 'companions/pets/', '#e08a35'), (3, [1600, 1601, 1602], 'companions/pets/', '#9a63d8'), (7, [1703, 1704, 1705, 1707, 1708], 'items/', '#e08a35'), (4, [1700, 1701, 1702], 'items/', '#9a63d8'),
                (6, [25], 'items/', '#e08a35'), (7, [1541, 1551, 1531], 'items/', '#9a63d8'), (22, [1540, 1550, 1530], 'items/', '#4f91dd')]
        from PIL import ImageDraw
        for s in range(5):
            cells = [(folder + str(rnd.choice(ids)), c, 'pets' in folder) for k, ids, folder, c in pool for _ in range(k)]; assert len(cells) == NC; rnd.shuffle(cells)
            for i, (key, c, pet) in enumerate(cells):
                t = Image.new('RGBA', (CELL * 2, CELL * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
                d.rounded_rectangle((6, 6, CELL * 2 - 7, CELL * 2 - 7), 34, fill=(250, 250, 247, 255) if not pet else (255, 243, 205, 255), outline=c, width=10 if pet else 6)
                g = Image.open(os.path.join(ICONS, key + '.png')).convert('RGBA'); g = g.crop(g.getbbox()); m = 150 if pet else 116; g.thumbnail((m, m), Image.LANCZOS)
                t.alpha_composite(g, ((CELL * 2 - g.width) // 2, (CELL * 2 - g.height) // 2)); im.paste(t.resize((CELL, CELL), Image.LANCZOS), (s * CELL, i * CELL))
        im.save(out, optimize=True)
    return url('summon_reels.png')


def summon(theme):
    r = reel(); H_ = CELL * NC
    st = f"""<style>
.pull{{position:absolute;left:0;top:54px;width:600px;bottom:0;padding:56px 26px 26px;display:flex;flex-direction:column;align-items:center;gap:30px}}
.wins{{display:grid;grid-template-columns:repeat(5,{CELL}px);gap:12px}}
.win{{position:relative;width:{CELL}px;height:{CELL}px;border-radius:18px;overflow:hidden}}
.win i{{position:absolute;inset:0;background:url({r}) var(--bx) 0/{CELL * 5}px {H_}px;animation:reel var(--d) steps({NC}) var(--dl) infinite}}
@keyframes reel{{to{{background-position:var(--bx) -{H_}px}}}}
.win u{{position:absolute;inset:0;border-radius:18px;background:linear-gradient(#f3b7cf,#dd86ac);box-shadow:inset 0 0 0 4px rgba(255,255,255,.45);display:flex;align-items:center;justify-content:center;transition:transform .45s cubic-bezier(.5,-.4,.7,1) var(--o),opacity .2s calc(var(--o) + .3s)}}
.win u img{{width:58px;height:58px;object-fit:contain}}
.R:has(#go:checked) .win i{{animation-play-state:paused}}
.R:has(#go:checked) .win u{{transform:scale(1.25) rotate(14deg);opacity:0}}
.R:not(:has(#go:checked)) .win u{{transition:none}}
.btn{{font:900 19px/54px 'M PLUS Rounded 1c';padding:0 34px 0 26px;border-radius:16px;background:linear-gradient(var(--lime1),var(--lime2));color:#262626;box-shadow:inset 0 2px 0 #fffa,inset 0 -4px 0 var(--limeLip);cursor:pointer;display:flex;align-items:center;gap:10px}}.btn:hover{{filter:brightness(1.05)}}.btn:active{{translate:0 2px}}.btn img{{width:34px;height:34px;object-fit:contain}}
.R:has(#go:checked) .b1,.R:not(:has(#go:checked)) .b2{{display:none}}
.pull p{{margin:0;font:600 14px/1.35 'Asap Condensed';color:var(--muted);text-align:center}}
.ex{{margin-top:auto;display:grid;grid-template-columns:1fr repeat(4,84px);width:548px;background:var(--card);border-radius:14px;padding:6px 18px;box-shadow:0 2px 0 var(--lip);}}.ex>*{{padding:8px 0;border-bottom:1px solid var(--line);font:700 14.5px 'Asap Condensed'}}.ex>b{{font:900 14.5px 'M PLUS Rounded 1c';text-align:right}}.ex>.h{{font:800 13px 'M PLUS Rounded 1c';color:var(--muted)}}.ex>:nth-last-child(-n+5){{border:0}}
.odds{{position:absolute;left:600px;right:0;top:54px;bottom:0;padding:18px 24px;border-left:1px solid var(--line);display:flex;flex-direction:column;gap:8px}}.odds h3{{margin:0 0 2px;font:900 18px 'M PLUS Rounded 1c'}}
.od{{position:relative;display:grid;grid-template-columns:54px 1fr auto;gap:0 14px;align-items:center;height:76px;border-radius:14px;background:var(--card);box-shadow:0 2px 0 var(--lip);padding:0 18px 0 14px;overflow:hidden}}
.od::before{{content:'';position:absolute;left:0;bottom:0;height:6px;width:var(--w);background:var(--qc);border-radius:0 4px 0 0}}
.od img{{width:52px;height:52px;object-fit:contain}}.od b{{display:block;font:900 15.5px/1.25 'M PLUS Rounded 1c'}}.od span{{font:600 13.5px 'Asap Condensed';color:var(--muted)}}.od em{{font:900 20px 'M PLUS Rounded 1c'}}
.odds>p{{margin:4px 0 0;font:600 14px/1.35 'Asap Condensed';color:var(--muted)}}
</style>"""
    tk = trim('items/107')
    wins = ''.join(f'<div class="win"><i style="--bx:-{(i % 5) * CELL}px;--d:{4.1 + (i * 7 % 10) * .37:.2f}s;--dl:-{i * 1.73 % 5:.2f}s"></i><u style="--o:{i * .11:.2f}s"><img src="{tk}" alt=""></u></div>' for i in range(10))
    ns = (10, 50, 80, 200)
    at = lambda f: ''.join(f'<b>{f(n)}</b>' for n in ns)
    ex = ('<div class="h">After this many pulls</div>' + ''.join(f'<b class="h">{n}</b>' for n in ns)
          + '<div>At least one Legendary pet</div>' + at(lambda n: f'{(1 - (1 - .0196) ** n) * 100:.0f}%')
          + '<div>Legendary shards, on average</div>' + at(lambda n: f'{n * .1327 * 3:.0f}') + '<div>Summon Crystals, on average</div>' + at(lambda n: f'{n * .1204:.0f}'))
    rows = ''.join(f'<div class="od" style="--w:{p / 44.24 * 100:.1f}%;--qc:var({c})"><img src="{trim(k)}" alt=""><div><b>{n}</b><span>{s}</span></div><em>{p:g}%</em></div>' for n, p, k, s, c in ODDS)
    return css_t() + st + shell(theme, 'Summon', f'<section class="pn"><input type="checkbox" class="hid" id="go"><div class="bar2"><b style="font:900 17px \'M PLUS Rounded 1c\'">Try your luck</b><span class="say">Practice pulls at the real odds. Nothing is spent.</span><span style="display:flex;align-items:center;gap:6px;font:900 16px \'M PLUS Rounded 1c\'"><img src="{tk}" alt="" style="width:28px;height:28px;object-fit:contain">100 Bond Trinkets</span></div>'
                 f'<div class="pull"><div class="wins">{wins}</div><label class="btn b1" for="go"><img src="{tk}" alt="">Summon 10</label><label class="btn b2" for="go"><img src="{tk}" alt="">Again</label><p>Ten Bond Trinkets a go. When you press decides what you get.</p>'
                 f'<div class="ex">{ex}</div></div>'
                 f'<div class="odds"><h3>What\'s inside</h3>{rows}<p>Kels and the Mythic pets aren\'t in here. These rates include the guaranteed pulls.</p></div></section>')


ROWS = [('Pets', [(f'{f}_{s}.dc.html', f'{t} · {"day" if s == "L" else "night"}', (lambda fn=fn, th=th: fn(th)), 1440, 900)
                  for f, t, fn in (('Pets_Tiers', 'Pets', tiers), ('Pets_Invest', 'Pets · Upgrades', upgrades), ('Pets_Summon', 'Pets · Summon', summon)) for s, th in (('L', L), ('D', D))])]
