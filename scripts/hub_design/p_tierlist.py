"""Tier list (user, 27 Dec): an overview. All four classes with all their playstyles for one island, every rating in the row, on plain temple stone with a little class art. Click a row or a rating: the card on the right has the ratings per kind of fight as tabs and, apart from them, the whole setup for the open one and why it works. Behaviour in tierlist.js.
Replaces Classes_Page once agreed. Ratings are examples until the unified engine runs."""
import json, os, re
import tiers, p_shrine as A, p_book as B, p_class as C, p_spell as P
from p_one import trim, url
from p_relics3 import HOME
from p_cabinet import F1, F2
from p_pray import C_each as each, C_when as when

CSS = """
.sh{user-select:none}.sh button{cursor:pointer}.sbar a{color:inherit;text-decoration:none}.sbar .ic{cursor:pointer}.sbar .ic span{text-align:left;white-space:nowrap}.sbar .ic:not(.on):hover,.sbar .sg button:hover{background:#3f3f3c}.sbar .sg button{padding:0 18px;border-radius:9px;font:700 14.5px/40px F2}.sbar .sg .on,.sbar .sg .on:hover{background:#e4e793;color:#2a2a2a}.sbar .exm{margin-left:auto;color:#e9c46a;font:600 14px/20px F2}.sbar .tb:hover{color:#f4f4ea}.sbar .tb.on:hover{color:#e4e793}
.sh .gd{left:@GXpx!important}
.stn,.crd{position:absolute;top:166px;border-radius:14px;color:#2b2a3c;background:linear-gradient(180deg,#eeedf5,#dcdbe8);box-shadow:inset 0 0 0 1px #fff,inset 0 0 0 5px #c5c3d8,0 12px 30px rgba(34,42,84,.32)}
.stn{left:40px;width:864px;padding:8px 15px 7px}.tlh,.tlr{display:grid;grid-template-columns:var(--g);align-items:center}.tlh{height:42px;padding:0 6px 0 140px;text-align:center;font:900 14.5px/20px F1}.tlh span:first-child{text-align:left}
.tlb{display:grid;grid-template-columns:126px 1fr;gap:14px;margin-bottom:8px;padding:0 6px 0 0;border-radius:11px;overflow:hidden;background:color-mix(in srgb,var(--c) 27%,#f3f2f9)}
.fc{position:relative;overflow:hidden}.fc i{position:absolute;inset:0;background:url(@CARDS) 0 22%/400% auto no-repeat}.fc:after{content:"";position:absolute;inset:auto 0 0;height:64px;background:linear-gradient(transparent,rgba(18,20,36,.85))}.fc b{position:absolute;left:11px;bottom:7px;z-index:1;color:#fff;font:900 16px/19px F1}.fc small{display:block;font:600 13px/15px F2;color:#e2e5ee}
.tlr{height:var(--h);margin:0 -6px 0 -14px;padding:0 6px 0 14px;font:700 16.5px/20px F2;cursor:pointer}.tlr+.tlr{border-top:1px solid color-mix(in srgb,var(--c) 45%,transparent)}.tlr:hover{background:rgba(255,255,255,.4)}.tlr.on{background:rgba(255,255,255,.72)}
.nm{display:flex;align-items:center;gap:10px;white-space:nowrap}.nm i,.rg .p{background:#24222e url(@SH) 0 0/2000% auto no-repeat;border-radius:50%}.nm i{width:32px;height:32px}
.sh .tlv{height:33px;margin:0 3px;border-radius:9px;display:flex;justify-content:center;align-items:center;gap:7px;font:inherit}.sh .tlv:not(:disabled):has(b){background:linear-gradient(#fff,#f3f2f9);box-shadow:0 1px 0 #fff inset,0 2px 0 color-mix(in srgb,var(--c) 45%,#8a8aa0),0 3px 6px rgba(34,42,84,.14);color:#3a394c}.sh .tlv:not(:disabled):has(.ltC,.ltF){background:rgba(255,255,255,.42);box-shadow:0 1px 0 color-mix(in srgb,var(--c) 40%,#a0a0b4);color:#5b5a70}.sh .tlv:not(:disabled):has(b):hover{background:#fff;translate:0 -1px}.tlv b,.crd .tg{width:27px;height:27px;border-radius:8px;background:#1f1f22;font:900 15px/27px F1;text-align:center;color:var(--i)}.sh .tlv b{width:16px;height:auto;background:none;font-size:20px;line-height:24px}.sh .tlv .ltS{color:#cc3f0a}.sh .tlv .ltA{color:#7a35c9}.sh .tlv .ltB{color:#1f6fc4}.sh .tlv .ltC,.sh .tlv .ltF{color:#626175}.tlv span{width:28px;text-align:left}.sh .crd .tv b{width:auto;height:auto;background:none;font-size:20px;line-height:24px}.sh .tv .ltS{color:#ffa36b}.sh .tv .ltA{color:#d3b0ff}.sh .tv .ltB{color:#9dd0ff}.sh .tv .ltC,.sh .tv .ltF{color:#d3d3de}.sh .md.on .ltS{color:#cc3f0a}.sh .md.on .ltA{color:#7a35c9}.sh .md.on .ltB{color:#1f6fc4}.sh .md.on .ltC,.sh .md.on .ltF{color:#626175}
/* the card: the class in its own colour, ratings per kind of fight as tabs, the whole setup of the open one under them */
.sh .crd{left:923px;top:169px;width:474px;padding:0;overflow:hidden;background:color-mix(in srgb,var(--c) 21%,#f6f5fb);box-shadow:0 0 0 3px #fff,0 12px 30px rgba(34,42,84,.4);animation:cin .2s both}@keyframes cin{from{opacity:0;translate:10px 0}}
.art{position:relative;height:273px;background:var(--a);overflow:hidden}.art .em{position:absolute;left:-26px;top:-22px;width:230px;height:230px;background:var(--e) 50%/contain no-repeat;opacity:.17}.art .ch{position:absolute;right:0;top:0;width:345px;height:100%;background:url(@CARDS) 0 -46px/400% auto no-repeat;-webkit-mask:linear-gradient(90deg,transparent,#000 32%);mask:linear-gradient(90deg,transparent,#000 32%)}.art:after{content:"";position:absolute;inset:auto 0 0;height:104px;background:linear-gradient(transparent,color-mix(in srgb,var(--c) 45%,#12131f) 52%)}
.art h3{position:absolute;left:22px;top:74px;z-index:1;margin:0;color:#fff;font:900 34px/36px F1;text-shadow:0 2px 0 rgba(20,24,50,.35),0 3px 14px rgba(20,24,50,.45)}.art h3 span{display:block;font-size:23px;line-height:28px}.art h3 small{display:block;margin-top:17px;font:600 15px/20px F2}
.sh .crd .x{position:absolute;right:11px;top:11px;z-index:3;width:32px;height:32px;border-radius:50%;background:rgba(18,20,36,.6);color:#fff;font:700 20px/30px F2}
.mds{position:absolute;z-index:2;left:10px;right:10px;bottom:0;display:grid;grid-template-columns:repeat(5,1fr);gap:4px}.sh .md{height:62px;border-radius:12px 12px 0 0;font:700 14.5px/19px F2;color:#fff}.md:hover{background:rgba(255,255,255,.14)}.sh .md.on{background:color-mix(in srgb,var(--c) 21%,#f6f5fb);color:#2b2a3c}.md .tv{display:flex;justify-content:center;align-items:center;gap:7px;margin-top:3px;font-size:16.5px}.crd .tg{background:#17171b}
.crd .in{position:relative;z-index:3;margin-top:-2px;padding:14px 20px 8px;background:color-mix(in srgb,var(--c) 21%,#f6f5fb)}.crd p{margin:0;min-height:72px;font:500 15.5px/24px F2}.crd p b{font-weight:800;white-space:nowrap}.crd p i{display:inline-block;width:24px;height:24px;margin:-4px 5px 0 1px;vertical-align:middle;border-radius:50%;background:#24222e url(@SH) 0 0/2000% auto no-repeat}
.crd h4{margin:10px 0 7px;font:900 14.5px/20px F1}.crd p+h4{margin-top:22px}.crd h4 a{float:right;font:700 14.5px/20px F2;color:color-mix(in srgb,var(--c) 62%,#14152a);text-decoration:underline;text-decoration-thickness:1.5px;text-underline-offset:3px}.crd h4 a:hover{color:#14152a}.crd .st{display:grid;grid-template-columns:repeat(4,1fr);gap:0 6px}.skl{text-align:center;font:700 14px/16px F2;min-height:93px}.crd .rg{position:relative;display:block;width:56px;height:56px;margin:0 auto 5px}.rw{position:relative;width:56px;margin:0 auto}.sh .alt{position:absolute;right:-20px;bottom:1px;width:34px;height:34px;border-radius:50%;background:#fff;box-shadow:0 2px 6px rgba(20,24,50,.45);transition:transform .15s}.alt:hover{transform:scale(1.18)}.crd .alt .rg{width:30px;height:30px;margin:2px}.rg i{position:absolute}.rg .q{inset:0;background-size:contain;background-position:50%;background-repeat:no-repeat}.rg .p{inset:10%}
.sh.n{background:linear-gradient(rgba(12,18,48,.66),rgba(12,18,48,.5)),url(SKY) 0 0/1440px 900px}.n .stn,.n .crd{filter:brightness(.82)}.n .gd{filter:brightness(.62) saturate(.8)!important}
"""

GX = 1039      # the statue stands in the middle of the altar in the painting


def board(th=''):
    D, one, isl, cap, used, _ = C.data(); ids = [u[0] for u in used]; sh, rows = P.sheet(ids); bg, gd = A.scene(); js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    cut = lambda L: [{k: d[k] for k in ('n', 'c', 'a', 'k', 'p')} | {'w': [dict(n=w['n'], s=w['s'], b=[b and [[t[0], t[1], t[2], [a[:3] for a in (t[3] if len(t) > 3 else [])]] for t in b[0]] for b in w['b']], g=[b and b[1] for b in w['b']]) for w in d['w']]} for d in L]
    import sqlite3, p_setup as S
    db = sqlite3.connect('file:' + C.released.path('data/sxs.db') + '?mode=ro', uri=True); qual = {k: S.QI[q] for k, q in db.execute('select ClassId, Quality from TbItemInfo where ClassId between 10000 and 10999')}; db.close()
    bar = ('<div class="sbar"><div><a class="hm" href="#" aria-label="Back to the home">' + HOME + '</a><a class="tb" href="#" aria-label="Prayer">Prayer</a><a class="tb" href="Spell_Book_' + ('D' if th else 'L') + '.dc.html">Spell book</a>'
           + each('tabs', 'x', '<button class="{{x.c}}" onClick="{{x.go}}" aria-pressed="{{x.on}}">{{x.n}}</button>') + '<span class="exm">Scores and sets are examples for now</span></div><div>'
           + when('one', each('isl', 'x', '<button class="{{x.c}}" onClick="{{x.go}}" title="{{x.n}}" aria-label="{{x.n}}"><i class="{{x.im}}"></i>' + when('x.sel', '<span>{{x.n}}<small>{{x.lv}}</small></span>') + '</button>'))
           + when('all', '<div class="sg">' + each('fi', 'x', '<button class="{{x.c}}" onClick="{{x.go}}" aria-pressed="{{x.on}}">{{x.n}}</button>') + '</div>') + '</div></div>')
    ref = 'Spell_Book_' + ('D' if th else 'L') + '.dc.html'; ring = lambda v: '<span class="rg"><i class="{{' + v + '.q}}"></i><i class="p" style="{{' + v + '.p}}"></i></span>'
    face = lambda v: '<div class="fc"><i style="{{' + v + '.pic}}"></i><b>{{' + v + '.n}}<small>{{' + v + '.sub}}</small></b></div>'
    col = lambda t, l, x='': f'<h4>{t}{x}</h4><div class="st">' + each(l, 'y', '<div class="skl"><div class="rw">' + ring('y') + when('y.alt', '<button class="alt" onClick="{{y.sw}}" title="{{y.r.n}}" aria-label="Use {{y.r.n}}">' + ring('y.r') + '</button>') + '</div><span>{{y.n}}' + '</span></div>') + '</div>'
    body = ('<div class="gd"></div><div class="stn" style="{{g}}"><div class="tlh"><span>Playstyle</span>' + each('cols', 'x', '<span style="{{x.st}}">{{x.n}}</span>') + '</div>'
            + each('blocks', 'b', '<div class="tlb" style="{{b.st}}">' + face('b') + '<div>' + each('b.rows', 'r', '<div class="{{r.c}}" onClick="{{r.go}}"><div class="nm"><i style="{{r.ic}}"></i>{{r.n}}</div>' + each('r.v', 'x', '<button class="{{x.c}}" onClick="{{x.go}}">' + when('x.has', '<b class="{{x.k}}">{{x.t}}</b>') + '<span>{{x.v}}</span></button>') + '</div>') + '</div></div>') + '</div>'
            + when('pk', '<aside class="crd" style="{{d.st}}"><div class="{{d.art}}"><i class="em"></i><i class="ch" style="{{d.pic}}"></i><h3>{{d.n}}<span>{{d.k}}</span><small>{{d.sub}}</small></h3><div class="mds">' + each('d.M', 'm', '<button class="{{m.c}}" onClick="{{m.go}}" aria-pressed="{{m.on}}">{{m.n}}<span class="tv"><b class="{{m.k}}">{{m.t}}</b>{{m.v}}</span></button>') + '</div></div><button class="x" onClick="{{d.x}}" aria-label="Close">×</button><div class="in"><p>'
                   + each('d.say', 'w', when('w.p', '{{w.t}}') + when('w.b', '<b><i style="{{w.ic}}"></i>{{w.t}}</b>')) + '</p>' + col('Techniques', 'd.T', f'<a href="{ref}" onClick="{{{{d.open}}}}">Open in the spell book</a>') + col('Charms', 'd.C') + '</div></aside>'))
    gdc = A.CSS[A.CSS.index('.gd{'):]; gdc = gdc[:gdc.index('\n')]
    c = (B.CSS + gdc + CSS).replace('F1', F1).replace('F2', F2).replace('@GX', str(GX)).replace('SKY', url(bg)).replace('GOD', url(gd)).replace('@SH', url(sh)).replace('@CARDS', url('class_faces.webp'))
    c += ''.join(f'.ki{k}{{background-image:url({url(f"kit_isl_{n}.png")})}}' for k, n in enumerate((1, 2, 3, 4, 7, 9, 11, 12))) + ''.join(f'.rg .qr{i}{{background-image:url({url(f"q_ring{i}.webp")})}}' for i in range(3))
    c += ''.join(f'.a{k}{{--a:{h};--e:url({url(f"trim_classes_{n}.png")})}}' for k, (n, h) in enumerate(zip(('Shushi', 'Xianzhe', 'Doushi', 'Huwei'), ('#59a5de', '#5fc9ad', '#e87476', '#e6a65b'))))
    j = open(os.path.join(P.HERE, 'tierlist.js'), encoding='utf-8').read()
    for k, o in (('@DATA', cut(D)), ('@ONE', cut(one)), ('@ISL', isl), ('@CAP', cap), ('@USED', [u[:2] for u in used]), ('@QUAL', {x: qual[x] for x in ids})): assert k in j, k; j = j.replace(k, js(o), 1)
    return f'<style>{tiers.CSS}{c}</style><div class="sh{" n" if th else ""}">{bar}{body}</div><!--SCRIPT-->' + j.strip()


def phone(th=''):
    """The tier list on a phone (30 Dec): the desktop's class blocks (the user's pick of 27 Dec: classes as rows, every rating in the row, no tier rows); tap a playstyle or a rating and its card slides up. Data and card are the desktop's."""
    import phonelist as L, p_phonehome as H
    h = board(th); k = h.index('</style>'); sty = h[7:k]; js = h[h.index('<!--SCRIPT-->') + 13:].replace('class Component extends', 'class Tiers extends'); assert 'class Tiers' in js
    card = h[h.index('<sc-if value="{{pk}}"'):h.index('</aside>')] + '</aside></sc-if>'; ref = f'Spell_Book_{"D" if th else "L"}.dc.html'
    link = f'<a href="{ref}" onClick="{{{{d.open}}}}">Open in the spell book</a>'; assert link in card
    card = card.replace(link, '').replace('</div></aside>', f'<a class="opn" href="Skills_Phone_{"D" if th else "L"}.dc.html" onClick="{{{{d.open}}}}">Open in Skills</a></div></aside>')
    sh = re.search(r"\.nm i,\.rg \.p\{background:#24222e url\(([^)]*)\)", sty)[1]
    top = '<div class="tpp"><button class="wh" onClick="{{pkG}}" aria-label="Pick an island"><i class="{{wI}}"></i><span>{{wN}}</span></button><span class="gr1"></span><h1>Tier list</h1></div>'.replace('<button class="wh"', '<sc-if value="{{one}}"><button class="wh"').replace('</button>', '</button></sc-if>')
    body = (top + L.TABS + '<section class="{{gC}}">' + when('all', '<div class="fgs">' + each('fgs', 'x', '<button class="{{x.c}}" onClick="{{x.go}}" aria-pressed="{{x.on}}">{{x.n}}</button>') + '</div>')
            + '<div class="hds">' + when('one', each('f6', 'x', '<span>{{x.n}}</span>')) + when('all', each('i7', 'x', '<i class="{{x.im}}" title="{{x.n}}"></i>')) + '</div><div class="lst scp">'
            + each('blocks', 'b', '<section class="cbk" style="{{b.st}}"><header><i style="{{b.pic}}"></i><b>{{b.n}}</b><small>{{b.sub}}</small></header>' + each('b.rows', 'r', '<div class="prw"><button class="pnm" onClick="{{r.go}}"><i style="{{r.ic}}"></i><span>{{r.n}}</span></button><div class="rts">' + each('r.v', 'x', '<button onClick="{{x.go}}" disabled="{{x.no}}" aria-label="{{x.al}}">' + when('x.has', '<b class="{{x.k}}">{{x.t}}</b>') + '<span>{{x.v}}</span></button>') + '</div></div>') + '</section>')
            + '<p class="exs">Scores and sets are examples for now</p></div></section>')
    pick = when('pick', '<section class="sht pks"><h4>Island</h4>' + L.IC('oI') + '</section>')
    return f'<style>{sty}{L.css("tier_phone.css", th).replace("@SH", sh).replace("@CARDS", url("class_faces.webp"))}</style><div class="sh phl tlp fh{" n dk" if th else ""}">{body}{L.VEIL}{pick}{card}{H.rest("", "Tier_Phone", th)}</div><!--SCRIPT-->' + H.FACEJS + js + open(os.path.join(P.HERE, 'tier_phone.js'), encoding='utf-8').read()


BOARDS = [(f'Tier_Phone_{s}.dc.html', f'Tier list · phone · {t}', (lambda th=th: phone(th)), 390, 844) for th, s, t in (('', 'L', 'day'), ('dk', 'D', 'night'))] + [(f'Tier_List_{s}.dc.html', f'Tier list · {t}', (lambda th=th: board(th)), 1440, 900) for th, s, t in (('', 'L', 'day'), ('dk', 'D', 'night'))]
