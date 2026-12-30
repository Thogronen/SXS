"""Third round of the spell book DRAFTS (user, 26 Dec): make your own on the right page as two columns of slots, ranked against every build of the class; Techniques / Charms named on the statue. Pictures only, scores are examples."""
import re
import p_bookdraft2 as P2
from p_bookdraft2 import *
P.CSS += """
.lbs{position:absolute;z-index:3;top:228px;width:120px;text-align:center;font:900 14.5px/28px F1;color:#fff;background:#38426f;border-radius:8px;box-shadow:0 0 0 1.5px #c9a85a,0 4px 10px rgba(20,28,60,.3)}
.m3{position:absolute;z-index:2;width:130px;text-align:center}.m3 span{display:inline-block;margin-top:3px;padding:0 9px;border-radius:7px;background:rgba(38,40,48,.88);color:#fff;font:700 14.5px/23px F2;white-space:nowrap}.m3 .rg{margin:0 auto!important}
.gx .sk.us .rg{border-radius:50%;box-shadow:0 0 0 1.5px #d9ccb0,0 0 0 4px #38426f}.gx .sk .ck{position:absolute;left:4px;top:-3px;width:22px;height:22px;border-radius:50%;background:#38426f;color:#f6e3a6;font:900 14px/22px F2;text-align:center;z-index:4;box-shadow:0 0 0 1.5px #d9ccb0}
.inl{position:absolute;left:4px;right:4px;top:8px;bottom:8px;border-radius:12px;background:linear-gradient(180deg,#3d4878,#2b335c);box-shadow:inset 0 0 0 2px #1d2445,inset 0 0 0 4px #c9a85a,0 5px 14px rgba(60,40,10,.4);color:#f6f1e2;padding:16px 18px;box-sizing:border-box}
.inl .nm3{display:flex;align-items:center;gap:9px;font:900 19px/30px F1}.inl .nm3 em{margin-left:auto;font:600 14.5px/30px F2;color:#cdd3ec}
.inl .wm{position:absolute;left:50%;top:172px;width:120px;height:120px;margin-left:-60px;opacity:.13;border-radius:50%}
.two3{position:relative;display:grid;grid-template-columns:1fr 1fr;gap:0 10px;margin-top:8px}.two3 h4{margin:0 0 4px;font:900 14.5px/28px F1;color:#f0d48c;border-bottom:1.5px solid rgba(201,168,90,.6)}.two3 .z h4{text-align:right}
.st3{display:flex;align-items:center;gap:10px;height:69px;font:700 15px/17px F2}.st3 .rg,.st3 .e3{flex:none;margin:0!important}.z .st3{flex-direction:row-reverse;text-align:right}.e3{width:58px;height:58px;box-sizing:border-box;border-radius:50%;border:2.5px dashed #c9a85a;background:rgba(15,20,45,.45)}.st3.hot .e3{border:3px solid #f6e3a6;box-shadow:0 0 14px 4px rgba(246,227,166,.65)}.st3.hot{color:#f6e3a6}
.tb3{position:relative;margin-top:10px;font:700 15px/29px F2}.tb3>div{display:grid;grid-template-columns:142px repeat(4,1fr);height:29px;border-radius:7px;padding:0 4px 0 10px}.tb3 .hd3{color:#b9c1e2;font-size:14px}.tb3 .hd3 .on{color:#fff;box-shadow:inset 0 -2.5px #e4b95a}.tb3 span{display:flex;align-items:center;justify-content:center;gap:6px}.tb3 span:first-child{justify-content:flex-start}.tb3 .yo{background:#f3e3b4;color:#33260f}.tb3 .now{background:rgba(255,255,255,.1)}
.inl .act{left:18px;right:18px;bottom:16px}.inl .btn{background:#e4e793;color:#2a2a2a}.inl .btn.o{background:none;color:#f6f1e2;box-shadow:inset 0 0 0 2px #aab3da}.inl .btn.rd{background:#a8322b;color:#fff}.inl .btn.dim{opacity:.4}
"""
NOP = '<style>.sbar .sg,.sbar>div:last-child>u:last-of-type{display:none!important}</style>'
NMS = ('Techniques', 'Charms')
def statue():
    out = f'<div class="ttl e"><b>Equipped</b><span>Map</span>{tv(YOU[0], "big")}<b style="color:#ededea">{YOU[0]}</b></div>'
    for s, x in enumerate((1034, 1270)):
        out += f'<div class="lbs" style="left:{x + 5}px">{NMS[s]}</div>' + ''.join(f'<div class="m3" style="left:{x}px;top:{274 + k * 134}px">{ring(i, 72)}<span>{nm(i)}</span></div>' for k, i in enumerate(MINE[s]))
    return out
def lib(charm, used):                                                       # the same skill page, with a blue mark on what is in the setup
    h = skills(charm)
    for i in used:
        h, n = re.subn(r'<div class="sk( no)?">(?=(?:(?!<div class="sk).)*?<q>' + re.escape(nm(i)) + '</q>)', '<div class="sk us\\1"><u class="ck" style="text-decoration:none">✓</u>', h); assert n == 1, nm(i)
    return page('l', '<h2>Skills</h2><div class="sg2">' + ''.join(f'<b{" class=on" if k == charm else ""}>{x}</b>' for k, x in enumerate(NMS)) + '</div>', h)
def sheet3(my, mv):
    left = sum(not i for p in my for i in p); hot = [True]
    def slot(i):
        if i: return f'<div class="st3">{ring(i, 58)}<span>{nm(i)}</span></div>'
        h = hot and hot.pop(); return f'<div class="st3{" hot" if h else ""}"><div class="e3"></div>{"" if h else "<span>Empty</span>"}</div>'
    cols = ''.join(f'<div class="{"z" if s else ""}"><h4>{NMS[s]}</h4>{"".join(map(slot, my[s]))}</div>' for s in (0, 1))
    rows = [(s[0], s[4], '') for s in SETS] + [('Equipped', YOU, 'now')] + ([('My Fire setup', mv, 'yo')] if mv else [])
    rows.sort(key=lambda r: -r[1][0])
    tb = '<div class="hd3"><span></span>' + ''.join(f'<span{" class=on" if x == "Map" else ""}>{x}</span>' for x in CO) + '</div>' + ''.join(f'<div class="{c}"><span>{n}</span>' + ''.join(f'<span>{tv(x)}{x}</span>' for x in ALL(v)) + '</div>' for n, v, c in rows)
    if not mv: tb += f'<div class="yo"><span>My Fire setup</span><span style="grid-column:span 4">Fill {left} more</span></div>'
    pen = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#cdd3ec" stroke-width="2.4"><path d="M4 20l1-4.500L16.500 4 20 7.500 8.500 19z"/></svg>'; d = '' if mv else ' dim'
    return f'<section class="pg r"><div class="inl"><i class="im wm kc0"></i><div class="nm3">My Fire setup{pen}<em>Not equipped</em></div><div class="two3">{cols}</div><div class="tb3">{tb}</div><div class="act"><span class="btn">Save</span><span class="btn o{d}">Save and equip</span><span class="btn rd" style="margin-left:auto">Delete</span></div></div></section>'


def main():
    full = ([10031, 10028, 10034, 10072], [10576, 10520, 10502, 10554]); part = (full[0], [10576, 10520, 10502, 0])
    frame('r3_1_make_your_own', lib(False, full[0]), sheet3(full, (84, 66, 62)), statue() + NOP, 1)
    cur = '<svg class="cur1" style="left:{}px;top:{}px" viewBox="0 0 24 28"><path d="M3 2v20l5.500-5 4 8.500 4-1.800-4-8.300 7.500-.6z" fill="#fff" stroke="#222" stroke-width="1.600"/></svg>'
    frame('r3_2_dragging', lib(True, [i for i in part[1] if i]), sheet3(part, None), statue() + NOP + f'<div class="gho" style="left:790px;top:505px">{ring(10554, 62)}</div>' + cur.format(830, 545), 1)
    frame('r3_3_statue', page('l', '<h2>Techniques</h2>', skills(False)), page('r', '<h2>Charms</h2>', skills(True)), statue(), 0, CLS)


if __name__ == '__main__': main()
