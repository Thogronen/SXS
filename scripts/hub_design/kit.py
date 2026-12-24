"""The hub's shared kit: one card, one filter block, one set of buttons and colours. Every list page and the design system boards use this file and kit.js, so a change here changes them all."""
import os
import tiers
from core import ISLANDS
from p_one import trim, url
from core import NEEDED

HERE = os.path.dirname(os.path.abspath(__file__))
JS = lambda: open(os.path.join(HERE, 'kit.js'), encoding='utf-8').read()

def images():
    o = {}
    for k, n in enumerate((354, 355, 352, 353, 351, 350)): o[f'kc{k}'] = url(f'kit_class_{n}.png')          # Sorcerer, Sage, Knight, Duelist, and on Verdantglade Mage and Warrior
    for k, n in enumerate((1, 2, 3, 4, 7, 9, 11, 12)): o[f'ki{k}'] = url(f'kit_isl_{n}.png')
    o['rsx'] = url('q_rstar.webp'); o['rsx.p6'] = url('q_rstar6.webp')
    for i in (2, 7, 25, 107, 1530, 1540, 1550): o[f'i{i}'] = trim(f'items/{i}')
    return ''.join(f'.{k}{{background-image:url({u})}}' for k, u in o.items())

def more_images():      # only the design system shows these
    o = {f'ge{k}': trim(f'items/{n}') for k, n in enumerate((20027, 23427, 22027, 22527, 23027))}
    o['ex_relic'] = trim('relics/61713'); o['ex_skill'] = trim('items/10009')
    return ''.join(f'.{k}{{background-image:url({u})}}' for k, u in o.items())

F1, F2 = "'M PLUS Rounded 1c'", "'Asap Condensed'"
CSS = """
.im{display:inline-block;background-position:50% 50%;background-size:contain;background-repeat:no-repeat;flex:none}
.R{--sel2:#2a2a2a;--seli:#e4e793;--sels:#c4c4bf;--flt:#fafaf8;--seg:#e7e7e3;--ob:#262626;--no:#dcddd8;--nob:#cacbc6;--noi:#4d4d49;--kcard:#fff;--kno:#f1f1ee;--ksh:0 1px 3px rgba(30,34,40,.2);--lk:#4a4a47}
.R.dk{--sel2:#0f1210;--seli:#e4e793;--sels:#a9ada5;--flt:#1f2320;--seg:#2a2f2b;--ob:#0f1210;--no:#2b302c;--nob:#363c37;--noi:#b9bdb5;--kcard:#262b27;--kno:#1f2320;--ksh:none;--lk:#c4c8c0}
.flt{background:var(--flt);border-bottom:1px solid var(--line)}.flt h5{margin:0 0 9px;font:600 13.5px/18px F2;color:var(--muted)}
.fa{display:flex;padding:22px 24px 20px}.fa>div:first-child{flex:0 1 790px;min-width:0}.fa>div+div{margin-left:22px;padding-left:22px;border-left:1px solid var(--line)}
.ti{display:flex;justify-content:space-between;margin:0 -6px}.ti button{width:80px;height:88px;border-radius:9px;display:flex;flex-direction:column;align-items:center;justify-content:center;font:600 13px/16px F2;color:var(--lk);white-space:nowrap;transition:background-color .2s}.ti .im{width:36px;height:36px;margin-bottom:6px}.ti small{font:500 12.5px/15px F2;color:var(--muted)}.ti.c button{width:60px}.ti button:hover{background:var(--seg)}.ti .on,.ti .on:hover{background:var(--sel2);color:var(--seli)}.ti .on small{color:var(--sels)}
.fb{display:flex;justify-content:space-between;padding:15px 24px 16px;border-top:1px solid var(--line)}.fb>div{display:flex;align-items:center;gap:12px}.fb h5{margin:0}
.sw{display:flex;gap:2px;background:var(--seg);border-radius:9px;padding:3px}.sw button{font:600 14.5px/29px F2;color:var(--lk);padding:0 13px;border-radius:7px;white-space:nowrap;transition:background-color .2s}.sw button:hover{background:var(--kcard)}.sw .on,.sw .on:hover{background:var(--sel2);color:var(--seli)}.sw .shut,.sw .shut:hover{opacity:.45;background:none;cursor:default}
.bd2{display:grid;grid-template-columns:46px 1fr;padding:0 24px;margin-top:28px}.bd2>b,.tt{display:block;width:36px;height:36px;border-radius:9px;background:var(--tb);color:var(--i);font:800 19px/36px F1;text-align:center}.R{--tb:#2a2a2a;--i:#e4e793}.R.dk{--tb:#0f1210}@TIERS.bd2.wd{display:block}.bd2.wd h3{margin:0 0 3px}.bd2.wd p{margin:0 0 14px!important}
.kg{display:grid;grid-template-columns:repeat(auto-fill,minmax(186px,1fr));gap:18px}
.k{border-radius:9px;background:var(--kno);display:flex;flex-direction:column;overflow:hidden;text-align:left;min-width:0}.k.own{background:var(--kcard);box-shadow:var(--ksh)}.k.tap{cursor:pointer;transition:translate .15s}.k.tap:hover{translate:0 -2px}.k.sld{box-shadow:0 0 0 2.5px var(--ink)}
.kp{height:106px;position:relative;display:flex;align-items:center;justify-content:center;background:var(--no)}.kp>.im{width:116px;height:90px;filter:drop-shadow(0 2px 2px rgba(0,0,0,.28))}
.g0{background:linear-gradient(160deg,#22334d,#3c5f94)}.g1{background:linear-gradient(160deg,#2c2140,#66479a)}.g2{background:linear-gradient(160deg,#3a2618,#a35f22)}.g3{background:linear-gradient(160deg,#38300f,#a08220)}.g4{background:linear-gradient(160deg,#3a1a18,#98382f)}.g5{background:linear-gradient(160deg,#3b2a4a,#3f69a8,#3f8a5c,#a5842c)}
.kt{position:absolute;left:0;top:0;display:flex;align-items:center;gap:6px;padding:0 9px 0 6px;background:#2a2a2a;color:var(--i);font:700 15px/28px F1;border-radius:9px 0 8px 0;z-index:1}.kt .im{width:19px;height:19px}
.ko{background:var(--nob);color:var(--noi)}.own .ko{background:var(--ob);color:#fff}.ko>div:first-child{display:flex;align-items:center;justify-content:space-between;padding:0 13px;height:32px;white-space:nowrap}.ko b{font:600 14px/18px F2}.ko .rm{font:500 14px/18px F2;color:#c4c4bf;text-decoration:underline;text-underline-offset:2px}.ko .rm:hover{color:#fff}
.kd{display:flex;align-items:center;gap:6px}.kd i{font-style:normal}.c0{--s:#4f7fc4}.c1{--s:#8a5fc0}.c2{--s:#d07a2c}.c3{--s:#c9a227}.c4{--s:#c4473c}.c5{--s:linear-gradient(90deg,#c4473c,#c9a227,#3f9a68,#4f7fc4,#8a5fc0)}
.dot{width:12px;height:12px;border-radius:50%;background:var(--s);opacity:.55}.dot.mi{opacity:1;box-shadow:0 0 0 2px #fff}
.rsx{display:block;width:16px;height:16px;margin-right:-4px;background-size:contain;background-position:50% 50%;background-repeat:no-repeat}.rsx.p6{width:19px;height:19px}.rsx.no{filter:grayscale(1) brightness(1.25);opacity:.34}.rsx.p6.no{filter:none;opacity:.42}
.gic{width:21px;height:22px;margin-right:-2px;filter:grayscale(1);opacity:.4}.gic.mi{filter:none;opacity:1}.gic.gap{margin-left:5px}
.kb{display:flex;gap:7px;padding:3px 13px 12px}.kb button{flex:1;min-width:0;height:26px;border-radius:7px;display:flex;align-items:center;justify-content:center}
.kb .big{background:var(--s);opacity:.66;transition:opacity .15s}.kb .big:hover{opacity:1}.kb .big.mi{opacity:1;box-shadow:0 0 0 2px var(--ob),0 0 0 4px #fff}
.kb .bst2 .rsx{width:23px;height:23px;margin:0}.kb .bst2:hover .rsx{filter:none;opacity:1}.kb .bz{font:600 15px/26px F2;background:rgba(127,127,127,.28)}.kb .bz.mi{background:#fff;color:#2a2a2a}
.kb .bg2{background:rgba(127,127,127,.22);height:32px;margin:-1px 0 -5px}.kb .bg2 .im{width:28px;height:26px;filter:grayscale(1);opacity:.5}.kb .bg2.mi{box-shadow:0 0 0 2px #fff}.kb .bg2.mi .im{filter:none;opacity:1}.kb .bg2.gap{margin-left:7px}
.kn{display:flex;align-items:center;gap:6px;padding:11px 13px 1px;font:700 15px/18px F1;white-space:nowrap}.kn .im{width:17px;height:17px}.kl{padding:0 13px;font:500 13.5px/17px F2;color:var(--muted);white-space:nowrap;height:34px}
.kr{display:grid;grid-template-columns:repeat(4,1fr);gap:2px;padding:9px 9px 10px;height:71px}.kr .kx{border-radius:8px;padding:6px 0 4px;text-align:center;font:500 14px/17px F2;color:var(--muted)}.kr .im{display:block;width:19px;height:19px;margin:0 auto 2px}.kr .on{background:var(--sel2);color:var(--i);font-weight:700}.kr .na{opacity:.4}.kz{height:71px;display:flex;align-items:center;justify-content:center;font:500 14px/18px F2;color:var(--muted)}
.kw{border-top:1px solid var(--line);height:35px;display:flex;align-items:center;gap:14px;padding:0 13px;font:500 13.5px/17px F2;color:var(--muted);white-space:nowrap}.kw span{display:flex;align-items:center;gap:5px}.kw .im{width:18px;height:18px}.kw .im:not([class*=" i"]):not(.cal):not(.cv){display:none}
.cv{width:13px!important;height:13px!important;background:currentColor;-webkit-mask:var(--cv) 50% 50%/contain no-repeat;mask:var(--cv) 50% 50%/contain no-repeat;color:var(--up);--cv:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='4.500' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 16l8-8 8 8'/%3E%3C/svg%3E")}.cv.lo{color:var(--bad);rotate:180deg}.cv.no{display:none!important}.R{--up:#2f8a4c}.R.dk{--up:#6cc98a}
.kb .big.yrs:after{content:"";width:8px;height:8px;border-radius:50%;background:#fff;box-shadow:0 0 0 2px rgba(0,0,0,.35)}
.tbtn{display:inline-flex;align-items:center;gap:7px;margin-left:auto;align-self:center;font:600 15px/32px F2!important;padding:0 16px;border-radius:8px;background:#434343;color:#e4e793!important;box-shadow:none!important;transition:background-color .2s}.tbtn:hover{background:#525252}.tbtn.dn{background:#e4e793;color:#2a2a2a!important}.tbtn.dn:hover{background:#f0f2ae}
.ebar{display:flex;justify-content:space-between;padding:0 24px;background:#363636;color:#ededea;font:500 15px/42px F2;flex:none}.dk .ebar{background:#343a35}
""".replace('F1', F1).replace('F2', F2)

def card(v):
    p = lambda k: '{{' + v + '.' + k + '}}'
    f = lambda lst, as_, body: f'<sc-for list="{p(lst)}" as="{as_}">{body}</sc-for>'
    i = lambda c, body: f'<sc-if value="{p(c)}">{body}</sc-if>'
    return (f'<div class="{p("cls")}" onClick="{p("go")}"><div class="{p("pic")}">{i("rated", "<span class=" + chr(34) + "kt " + p("tc") + chr(34) + "><i class=" + chr(34) + "im " + p("tabIm") + chr(34) + "></i>" + p("tab") + "</span>")}<i class="im {p("im")}"></i></div>'
            f'<div class="ko"><div><b>{p("word")}</b>{i("shut", "<span class=kd>" + f("dots", "x", "<i class=" + chr(34) + "{{x.cls}}" + chr(34) + ">{{x.t}}</i>") + "</span>")}{i("canRemove", "<button class=rm onClick=" + chr(34) + p("remove") + chr(34) + ">Remove</button>")}</div>'
            + i('edit', '<div class="kb">' + f('steps', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}" title="{{x.tip}}" aria-label="{{x.tip}}"><i class="{{x.im}}"></i>{{x.t}}</button>') + '</div>') + '</div>'
            f'<div class="kn">{p("n")}<i class="im {p("food")}"></i></div>{i("shut", "<div class=kl>" + p("l1") + "<br>" + p("l2") + "</div>")}'
            + i('rated', '<div class="kr">' + f('rates', 'r', '<span class="{{r.cls}}"><i class="im {{r.im}}"></i>{{r.t}}</span>') + '</div>') + i('unrated', f'<div class="kz">{p("note")}</div>')
            + i('hasWhere', '<div class="kw">' + f('where', 'w', '<span><i class="im {{w.im}}"></i>{{w.t}}</span>') + '</div>') + '</div>').replace('class=kt', 'class="kt"').replace('class=kd', 'class="kd"').replace('class=rm', 'class="rm"').replace('class=kl', 'class="kl"')

TOP = ('<div class="fa"><div><h5>Island</h5><div class="ti"><sc-for list="{{islands}}" as="i"><button class="{{i.cls}}" onClick="{{i.go}}"><i class="im {{i.im}}"></i>{{i.n}}<small>{{i.max}}</small></button></sc-for></div></div>'
       '<div><h5>Class</h5><div class="ti c"><sc-for list="{{classes}}" as="c"><button class="{{c.cls}}" onClick="{{c.go}}"><i class="im {{c.im}}"></i>{{c.n}}</button></sc-for></div></div></div>')
LOW = ('<div class="fb"><div><h5>Fight</h5><div class="sw"><sc-for list="{{fights}}" as="f"><button class="{{f.cls}}" onClick="{{f.go}}" title="{{f.tip}}">{{f.n}}</button></sc-for></div></div>'
       '<div><h5>Rated</h5><div class="sw"><sc-for list="{{views}}" as="f"><button class="{{f.cls}}" onClick="{{f.go}}">{{f.n}}</button></sc-for></div></div></div>')

# one switch for every page: only show what you own. In the filter bar
OWNED = '<sc-if value="{{canMine}}"><button class="{{mineCls}}" onClick="{{flipMine}}" aria-pressed="{{minePr}}"><i></i>Owned only</button></sc-if>'
CSS += """.otg{display:inline-flex!important;align-items:center;gap:9px;margin-left:auto;align-self:center;height:32px;padding:0 4px!important;font:600 15px/32px F2!important;color:#cfcfca!important;box-shadow:none!important;background:none!important}.otg:hover{color:#fff!important}.otg i{width:32px;height:18px;border-radius:9px;background:#55554f;position:relative;transition:background-color .2s}.otg i:after{content:"";position:absolute;left:3px;top:3px;width:12px;height:12px;border-radius:50%;background:#e9e9e4;transition:translate .2s}.otg.on{color:#e4e793!important}.otg.on i{background:#e4e793}.otg.on i:after{translate:14px 0;background:#2a2a2a}.own9{position:relative}.own9 .otg{position:absolute;left:350px;bottom:20px;margin:0;color:var(--ink)!important}.own9 .otg:hover{color:var(--ink)!important}.own9 .otg i{background:var(--nob)}.own9 .otg.on i{background:#2a2a2a}.own9 .otg.on i:after{background:#e4e793}.dk .own9 .otg.on i{background:#e4e793}.dk .own9 .otg.on i:after{background:#2a2a2a}.own9 .ti.c{width:240px;flex:none;justify-content:flex-start}.emp{padding:40px 24px 10px;margin:0;font:500 16px/22px F2}""".replace('F2', F2)

# selected tab: a drawn line instead of an inset shadow, which left a hairline at some zoom levels
CSS += '.tb3 .on,.tb3 .on:hover,.bt .tb.on{box-shadow:none!important;background:linear-gradient(#dfe55a,#dfe55a) 0 100%/100% 4px no-repeat}'
CSS = CSS.replace('@TIERS', tiers.CSS)      # the one tier scale
