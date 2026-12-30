"""Fourth round of the spell book DRAFTS (user, 26 Dec): smaller setup card in other colours, plain statue headers, Techniques / Charms as the page's own two headings, ways to mark a picked skill, unlearned skills allowed. Pictures only."""
import re
import p_bookdraft3 as P3
from p_bookdraft3 import *
COL = {'leather': ('#5c4229', '#3b2817', '#24170c', '#f0d48c'), 'green': ('#2f5c4b', '#1d3d32', '#11261f', '#f0d48c'), 'wine': ('#6a3040', '#451c29', '#2a0f18', '#f0d48c')}
P.CSS += """
.lbs{background:none;box-shadow:none;color:#232b52;font:900 16.5px/26px F1;text-shadow:0 0 6px #fff,0 0 10px #fff,0 0 3px #fff}
.inl{left:24px;right:14px;top:16px;bottom:16px;padding:13px 16px}.inl .act{left:16px;right:16px;bottom:15px}.st3{height:66px}.st3 .rg{--s:54px!important}.e3{width:54px;height:54px}.tb3{margin-top:8px;font-size:14.5px;line-height:28px}.tb3>div{height:28px;grid-template-columns:112px repeat(4,1fr)}.inl .btn{padding:0 14px}
.inl .nm3 em,.tb3 .hd3{color:rgba(255,245,220,.75)}.inl .btn.o{box-shadow:inset 0 0 0 2px rgba(255,245,220,.55)}
.st3.nol .rg{filter:grayscale(1) opacity(.6)}.st3.nol{color:rgba(255,245,220,.6)}
.two3 .off{opacity:.32}
.hd4{display:flex;width:100%;gap:22px}.hd4 h2{opacity:.42;position:relative}.hd4 h2.on{opacity:1}.hd4 h2.on:after{content:"";position:absolute;left:0;right:0;bottom:-3px;height:4px;border-radius:2px;background:#b98f3c}
.gx .sk.us .rg{box-shadow:none}.gx .sk .ck{display:none}
.gx .sk.k1 .rg{border-radius:50%;box-shadow:0 0 0 2px #d9ccb0,0 0 0 5px #c98a12}
.gx .sk.k2 .rg:after{content:"";position:absolute;inset:-1px;border-radius:50%;background:rgba(40,26,10,.55) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23ffe9ad' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M6 12.500l4 4 8-9'/%3E%3C/svg%3E") center/52% no-repeat;z-index:3}
.gx .sk.k3 .rg>*{opacity:0}.gx .sk.k3 .rg{border-radius:50%;filter:none;background:rgba(90,64,26,.16);box-shadow:inset 0 3px 7px rgba(70,46,14,.5),inset 0 0 0 1.5px rgba(90,64,26,.35)}.gx .sk.k3 .el,.gx .sk.k3 .nr{display:none}.gx .sk.k3 q{opacity:.6}
"""
def lib4(charm, used, k):
    h = lib(charm, used).replace('class="sk us', f'class="sk us {k}')
    a, b = h.index('<div class="ph">'), h.index('</div></div>') + 12
    return h[:a] + '<div class="ph"><div class="hd4">' + ''.join(f'<h2{" class=on" if j == charm else ""}>{x}</h2>' for j, x in enumerate(NMS)) + '</div></div>' + h[b:]
def card(my, mv, col, eq=True):
    a, b, c, g = COL[col]; h = sheet3(my, mv).replace('My Fire setup', 'My setup')
    for i in (i for p in my for i in p if i and not O.get(i, [0])[0]):
        h, n = re.subn(r'<div class="st3">(?=(?:(?!<div class="st3).)*?<span>' + re.escape(nm(i)) + '</span>)', '<div class="st3 nol">', h); assert n == 1
        h = h.replace('class="btn o"', 'class="btn o dim"')
    return h.replace('<div class="inl">', f'<div class="inl" style="background:linear-gradient(180deg,{a},{b});box-shadow:inset 0 0 0 2px {c},inset 0 0 0 4px #c9a85a,0 5px 14px rgba(60,40,10,.4)">')


def main():
    full = ([10031, 10028, 10034, 10072], [10576, 10520, 10502, 10554]); part = (full[0], [10576, 10520, 10502, 0]); flam = 10561
    assert not O.get(flam, [0])[0], nm(flam)
    for n, (col, k) in enumerate((('leather', 'k2'), ('green', 'k2'), ('wine', 'k2')), 1):
        frame(f'r4_{n}_{col}', lib4(False, full[0], k), card(full, (84, 66, 62), col), statue() + NOP, 1)
    for n, k in ((4, 'k1'), (5, 'k3')): frame(f'r4_{n}_mark_{k}', lib4(False, full[0], k), card(full, (84, 66, 62), 'leather'), statue() + NOP, 1)
    cur = '<svg class="cur1" style="left:{}px;top:{}px" viewBox="0 0 24 28"><path d="M3 2v20l5.500-5 4 8.500 4-1.800-4-8.300 7.500-.6z" fill="#fff" stroke="#222" stroke-width="1.600"/></svg>'
    drag = card(part, None, 'leather').replace('<div class=""><h4>Techniques', '<div class="off"><h4>Techniques'); assert 'class="off"' in drag
    frame('r4_6_drag_charm', lib4(True, part[1][:3], 'k2'), drag, statue() + NOP + f'<div class="gho" style="left:770px;top:490px">{ring(flam, 62)}</div>' + cur.format(810, 530), 1)
    frame('r4_7_unlearned', lib4(True, part[1][:3] + [flam], 'k2'), card((full[0], part[1][:3] + [flam]), (87, 66, 62), 'leather'), statue() + NOP, 1)


if __name__ == '__main__': main()
