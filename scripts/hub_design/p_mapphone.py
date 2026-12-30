"""The map and the recipes on a phone (30 Dec): the desktop page's own code and data (p_map.py, map.js) under a phone layout, map_phone.js and .css. The map fills the screen, what to do next stands in a sheet you can pull up."""
import json, os, re
import p_map as M, phonelist as L, p_phonehome as P
from core import MODE
from p_map import CROSS, STAR, TICK, STEP, LINES, WROW
from p_one import css
from p_relics3 import each, when

CH = lambda d: f'<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="{d}"/></svg>'
GRIP = '<button class="mgr" onPointerDown="{{gd}}" onPointerUp="{{gu}}" onClick="{{gk}}" aria-label="Slide the list up or down" aria-expanded="{{upA}}"><u></u></button>'
SW = lambda l: '<div class="op2">' + each(l, 'x', '<button class="{{x.c}}" onClick="{{x.go}}" aria-pressed="{{x.on}}">' + when('x.im', '<i class="{{x.im}}" style="{{x.st}}"></i>') + '{{x.n}}</button>') + '</div>'
SEG = '<div class="ysg">' + each('x.seg', 'y', '<button class="{{y.cls}}" onClick="{{y.go}}" title="{{y.tip}}"><u><i style="{{y.w}}"></i><s style="{{y.g}}"></s></u>{{y.t}}</button>') + '</div>'


def light(js):
    """Canvas only: one outfit, so the board stays under what the canvas takes."""
    m = re.search(r'^const YOUSTART = (.*);$', js, re.M); n = re.search(r"^(const LIVEAT = '[^']*', LIVEPACK = )(\{.*\});$", js, re.M); st, pack = json.loads(m[1])[:1], json.loads(n[2]); o = st[0]; g = o['g']
    keep = {g + '/core', g + '/map_01', *(f'{g}/{k}' for k in o['k']), 'wing/' + (o['w'] or '')}
    return js.replace(m[0], f'const YOUSTART = {json.dumps(st)};').replace(n[0], n[1] + json.dumps({k: v for k, v in pack.items() if k in keep}, separators=(',', ':'), ensure_ascii=False) + ';')


def phone(th='', tab=0, me='Map_Phone'):
    n = 'night' if th else 'day'; html = M.board(th, tab)
    if not MODE['canvas']: html = M.public(html.replace(M.txt('live_map.js') + '\n', ''))
    sty = html[html.index('<style>') + 7:html.index('</style>')]; js = html[html.index('<!--SCRIPT-->') + 13:]
    if MODE['canvas']: js = light(js)
    def sub(a, b, k=1): nonlocal js; assert js.count(a) == k, (a, js.count(a)); js = js.replace(a, b)
    sub('class Component extends DCLogic', 'class Page extends DCLogic'); sub('Math.max(.4, Math.min((s.vw - 500)', 'Math.max(.2, Math.min((s.vw - 14)'); sub('(s.vh - 214) / ((I.h - 12)', '(s.vh - 480) / ((I.h - 12)')
    sub('(I.w * K * Z - (s.vw - 500)) / 2', 'I.w * K * Z / 2 - 40'); sub('(I.h * K * Z - (s.vh - 214)) / 2', 'I.h * K * Z / 2 - 40'); sub('Math.min(4, s.z * f)', 'Math.min(8, s.z * f)')
    sub('let a = 0; return { n: d.n, st: pos(d.c)', 'let a = 0; return { id: d.id, n: d.n, st: pos(d.c)'); js = re.sub(r"Relics_Page_([LD])\.dc", r'Relics_CasePhone_\1.dc', js)
    top = ('<div class="tpp"><button class="wh" onClick="{{pkG}}" aria-label="Island and what to show"><i class="{{wI}}"></i><span>{{isN}}</span></button><span class="gr1"></span>'
           + when('canUndo', '<button onClick="{{goUndo}}">Undo</button>') + when('noEdit', '<button class="{{edC}}" onClick="{{goEdit}}">{{edT}}</button>') + when('menu', '<button class="{{fiC}}" onClick="{{pkG}}">{{fiT}}</button>') + '</div>')
    pick = when('pick', '<section class="sht pks"><h4>Island</h4>' + L.IC('oI') + when('noMenu', '<h4>Show on the map</h4>' + SW('oS')) + when('menu', '<h4>Rarity</h4>' + SW('oQ') + '<h4>Recipes</h4>' + SW('oL')) + '</section>')
    ex = when('list', '<button class="mh" onPointerDown="{{gd}}" onPointerUp="{{gu}}" onClick="{{gk}}"><h2>{{isN}}</h2><span>{{nOpen}} of {{nAll}} areas open</span><u class="wbar"><i style="width:{{pOpen}}"></i></u></button><div class="msc" ref="{{mbox}}">'
              + when('goal', '<button class="wgo" onClick="{{gl.go}}"><i class="wi" style="{{gl.st}}"></i><span class="wn"><small>Next big statue</small><b>{{gl.n}}</b><small>{{gl.t}}</small></span></button>')
              + '<div class="wtot">' + each('tot', 'x', '<span><i class="wi" style="{{x.st}}"></i><b>{{x.a}}</b> of {{x.b}}</span>') + '</div>'
              + when('hasIt', '<div class="wun">' + each('items', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}" aria-label="{{x.n}}" aria-pressed="{{x.on}}"><i class="wi" style="{{x.st}}"></i><b>{{x.c}}</b></button>') + '</div>') + when('itOn', '<p class="wut"><b>{{itN}}</b>{{itT}}</p>')
              + '<div class="wls">' + WROW('g1', 'h1', 'Ready to open') + WROW('g2', 'h2', 'Needs an item') + WROW('g3', 'h3', 'Later') + when('full', '<p class="wem">Every area here is open.</p>') + '</div></div>')
    edit = when('edit', '<div class="mh"><h2>Unlock areas</h2><span>{{nOpen}} of {{nAll}} open</span><u class="wbar"><i style="width:{{pOpen}}"></i></u></div><p class="wem">Tap an area to open it. Tap it again to close it.</p><div class="wal"><button onClick="{{allOpen}}">Open all areas</button><button onClick="{{allShut}}">Close all</button></div>')
    nxt = when('nx', '<button class="mnx" onClick="{{nxG}}"><i class="wi" style="{{nxS}}"></i><span class="wn"><small>{{nxK}}</small><b>{{nxN}}</b><small>{{nxA}}</small></span><strong>Picked</strong></button>')
    ga = when('ga', M.GATHER.replace('<div class="yll">', nxt + '<div class="yll">', 1))
    ask = when('ask', '<p class="mask">{{askT}}</p>')
    zoom = M.ZOOM.replace(when('teach', '<p class="wed">Hold an area to open it</p>'), '').replace(M.POP, '')
    # the recipes: what you eat on the card, all the rest one tap away
    card = ('<div class="mdc"><div class="mdh"><button class="mdb" onClick="{{x.det}}" aria-label="More about {{x.n}}"><span class="ypt {{x.qc}}"><i class="wi" style="{{x.st}}"></i></span><span class="mdn"><b>{{x.n}}</b><small><em class="{{x.qc}}">{{x.qn}}</em> {{x.vs}}</small><span class="mdi">' + each('x.ga', 'y', '<i class="wi" style="{{y.st}}"></i><q>{{y.k}}</q>') + '</span></span></button><button class="{{x.fc}}" onClick="{{x.fav}}" aria-pressed="{{x.fo}}" aria-label="{{x.ft}}">' + STAR + '</button></div>'
            + when('x.perm', '<div class="ye1"><span><b>{{x.sofar}}</b> {{x.who}}</span>' + STEP('x', 'Eaten') + '</div>' + SEG) + when('x.aimd', '<div class="{{x.tc}} mtg"><span>{{x.tn}} <b>{{x.t.k}}</b></span><b>{{x.tv}}</b></div>') + '</div>')
    menu = when('menu', '<div class="wkt"></div><section class="wmn wp mrc"><div class="mvs">' + each('rvs', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}" aria-pressed="{{x.on}}">{{x.n}} <b>{{x.v}}</b></button>') + '</div><div class="wms"><div class="mgs"><h3>Gained from dishes</h3>' + M.CHIP('stats') + '</div>' + when('rNone', '<p class="wem">{{none}}</p>') + each('recs', 'g', '<h3>{{g.n}}</h3>' + each('g.d', 'x', card)) + '<p class="wem">Prices are our estimates, except in shops and at the merchant.</p></div></section>')
    src = lambda: each('y.src', 'z', '<div class="msr"><i class="wi" style="{{z.at}}"></i><span><b>{{z.t}}</b>{{z.b}}</span>' + when('z.map', '<button class="{{z.mc}}" onClick="{{z.go}}" aria-pressed="{{z.on}}">{{z.mt}}</button>') + '</div>')
    det = when('det', '<aside class="crd mdt2"><button class="x" onClick="{{pkX}}" aria-label="Close">×</button>' + each('dd1', 'x', '<div class="mth"><span class="ypt {{x.qc}}"><i class="wi" style="{{x.st}}"></i></span><div><h2>{{x.n}}</h2><small><em class="{{x.qc}}">{{x.qn}}</em> {{x.v}}</small></div></div><div class="mtb">'
        + when('x.perm', '<div class="ye1"><span>Eaten</span>' + STEP('x', 'Eaten') + '</div>') + when('x.hasT', '<div class="ye1"><span>{{x.tn}} <b>{{x.tv}}</b></span>' + STEP('x.t', 'Target') + '</div>') + when('x.perm', SEG + '<p class="mso">So far <b>{{x.sofar}}</b> {{x.who}}</p>')
        + '<div class="sec"><h3>In your next fight</h3><p>{{x.fx}} {{x.fy}}</p></div>' + when('x.hasG', '<div class="sec"><h3>Ingredients</h3>' + each('x.ga', 'y', '<div class="mig"><i class="{{y.rq}}"><i class="wi" style="{{y.st}}"></i></i><b>{{y.t}}</b></div>' + src()) + '</div>')
        + '<div class="sec"><h3>The recipe' + when('x.hasR', '<button class="{{x.rcc}}" onClick="{{x.own}}" aria-pressed="{{x.ro}}">{{x.rt}}</button>') + '</h3>' + LINES('x.ways') + '</div>' + when('x.canS', '<div class="sec"><h3>Sells for</h3>' + LINES('x.sells') + '</div>') + '</div>') + '</aside>')
    c2 = L.css('map_phone.css', th, **{'@DARK': 'rgba(16,24,34,.86)' if th else 'rgba(20,34,42,.84)'})
    c2 = c2.replace('.phl button{', ':where(.phl button){', 1)      # the map's own buttons keep their look
    cloud = M.MAP.replace('@CLOUD', M.pic(f'cloud_{n}.webp'))
    area = M.AREA
    body = (f'<div class="phl mph wR fh {{{{root}}}}{" dk" if th else ""}" style="--sh:{{{{sh}}}}">' + cloud + when('noMenu', zoom + ask + '<section class="{{shc}}" style="{{pnS}}">' + GRIP + edit + ex + area + ga + '</section>') + menu + top + L.TABS + L.VEIL + when('vei', '<button class="vlp" onClick="{{veiX}}" aria-label="Close"></button>') + M.POP + det + pick + P.rest('map', me, th) + '</div>')
    return css() + f'<style>{sty}{c2}</style>{body}<!--SCRIPT-->' + P.FACEJS + js + open(os.path.join(L.HERE, 'map_phone.js'), encoding='utf-8').read()


BOARDS = [(f'{f}_{s}.dc.html', f'{t} · phone · {n}', (lambda th=th, a=a, f=f: phone(th, a, f)), 390, 844) for f, t, a in (('Map_Phone', 'Map', 0), ('Gather_Phone', 'Map, gather', 1), ('Dishes_Phone', 'Recipes', 2)) for th, s, n in (('', 'L', 'day'), ('dk', 'D', 'night'))]
