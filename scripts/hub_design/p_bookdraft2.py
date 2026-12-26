"""Second round of the spell book DRAFTS (user, 26 Dec): setups as one list across both pages with every content, swaps in one place; styled detail card; saving and equipping your own. Pictures only, scores are examples."""
import re
import p_bookdraft as P
from p_bookdraft import *
OV = lambda s: round(sum(s) / 3); ALL = lambda s: (OV(s), *s); CO = ('Overall', 'Map', 'Bosses', 'Events')
P.CSS += """
.sk.me:before{display:none}.gx .rg.w,.my .rg{margin-left:auto!important;margin-right:auto!important}.sk.me .rg{border-radius:50%;box-shadow:0 0 0 4px #fff3c4,0 0 0 7px #c98a12,0 0 16px 9px rgba(255,205,80,.9)}.ph .kh span{margin:0;font-size:15px}.nopick .sg,.nopick .sbar .ln:last-of-type{display:none}.sk.me q{color:#7a3c12}
.crd{position:absolute;left:1034px;right:36px;top:166px;bottom:22px;border-radius:16px;background:linear-gradient(180deg,#3d4878,#2b335c);box-shadow:inset 0 0 0 2px #1d2445,inset 0 0 0 5px #c9a85a,inset 0 0 0 7px #2a3157,0 16px 34px rgba(24,32,66,.45)}
.crd .in{position:absolute;inset:16px;border-radius:7px;background:#d9ccb0 linear-gradient(180deg,rgba(255,250,232,.5),transparent 40%);padding:16px 18px;color:#33260f}
.crd .h{display:flex;gap:14px;align-items:center}.crd h2{margin:0;font:900 21px/25px F1}.crd .h span{display:block;font:600 14.5px/20px F2;color:#66512f}.crd .x{position:absolute;right:14px;top:8px;font:700 24px/28px F2;color:#66512f}
.crd .lr{position:absolute;right:18px;top:58px;height:30px;padding:0 14px;border-radius:15px;background:#2f6a4a;color:#f2f7ee;font:700 14px/30px F2}
.crd p{margin:0;font:500 16px/22px F2}.crd .sec{border-top:1px solid rgba(110,80,36,.4);margin-top:14px;padding-top:12px}.crd h4{margin:0 0 8px;font:900 14.5px/18px F1;color:#3a2c18}
.crd .num{display:flex;justify-content:space-between;font:600 16px/24px F2;color:#66512f}.crd .num b{color:#33260f}
.c4{display:grid;grid-template-columns:repeat(4,1fr);text-align:center;font:600 13.5px/18px F2;color:#66512f;gap:5px 0;justify-items:center}
.uin{display:flex;align-items:center;gap:10px;font:700 15.5px/32px F2}.uin em{margin-left:auto;font-style:normal;color:#66512f}
.crd .btn{position:absolute;left:18px;right:18px;bottom:16px;text-align:center}
/* the list */
.rl{position:relative;display:flex;align-items:center;height:54px;margin:0 -2px;padding:0 8px;border-top:1px solid rgba(110,80,36,.28);font:700 15.5px/20px F2;color:#33260f}.rl .na{width:112px;flex:none;line-height:17px}.rl .na small{display:block;font:600 13px/15px F2;color:#66512f}.rl .s8{display:flex;gap:2px;margin-left:auto;align-items:center}.rl .s8 u{width:9px}
.rl.me2{background:#38426f;color:#f6f1e2;border:0;border-radius:9px 0 0 9px;margin-right:-13px;padding-right:23px}.pg.r .rl.me2{border-radius:0 9px 9px 0;margin:0 -2px 0 -13px;padding-left:19px}.rl.me2 .na small{color:#c9cfe8}
.rl.op{background:rgba(255,248,224,.85);border:0;margin-right:-13px;padding-right:23px}.pg.r .rl.op{margin:0 -2px 0 -13px;padding-left:19px}
.ob{position:relative;height:216px;background:rgba(255,248,224,.85);margin:0 -13px 0 -2px;padding:4px 20px 0 10px}.pg.r .ob{margin:0 -2px 0 -13px;padding:4px 14px 0 21px}.ob h5{margin:0 0 3px;font:800 13.5px/22px F2;color:#66512f}
.sw{display:grid;grid-template-columns:32px 1fr 26px 32px 1fr;gap:0 8px;align-items:center;height:44px;font:700 15px/16px F2;color:#33260f}.sw .old{color:#7d6b4c}.sw i.ar{font:900 18px/20px F1;color:#b0761a;text-align:center}.sw small{display:block;font:600 13px/14px F2;color:#a03a22}.sw .old+i{}
.k4{display:grid;grid-template-columns:repeat(4,1fr);width:100%}.k4>span{display:flex;align-items:center;justify-content:center;gap:7px;font:700 15.5px/22px F2}.k4 .hi{position:relative}
.kh{width:100%;display:grid;grid-template-columns:repeat(4,1fr);text-align:center;font:700 15px/26px F2;color:#66512f;padding:0 6px}.kh .on{color:#33260f;font-weight:700;box-shadow:inset 0 -3px #c98a12}
.df{font:900 21px/28px F1!important;color:#2f6a34}.df.d{color:#a03a22}
.hdg{position:relative;height:28px;padding:8px 8px 0;font:800 13.5px/20px F2;color:#66512f}
/* own, bigger */
.g5{position:relative;display:grid;grid-template-columns:repeat(5,1fr);grid-auto-rows:104px;padding-top:4px}.g5 .c{text-align:center;font:700 13.5px/14px F2;color:#33260f}.g5 .rg{margin:0 auto 4px}.g5 .us{opacity:.35}
.f4.xl .c{font:700 14.5px/16px F2}.ks{position:relative;border-radius:10px;background:rgba(90,64,26,.12);margin:22px 0 0;padding:9px 4px 10px}
.eq{position:absolute;left:1034px;right:40px;top:168px;border-radius:12px;background:#2a2a2a;color:#ededea;box-shadow:0 6px 18px rgba(20,28,60,.3);font:700 15.5px/20px F2;z-index:4}.eq .hh{display:flex;align-items:center;gap:9px;height:46px;padding:0 14px}.eq .hh em{margin-left:auto;font-style:normal;color:#c9c9c4;font-weight:600}.eq .it{display:flex;align-items:center;gap:10px;height:44px;margin:0 6px;padding:0 8px;border-radius:9px}.eq .it.on{background:#e4e793;color:#2a2a2a}.eq .it i.bi2{width:30px;height:30px}.eq .it em{margin-left:auto;font-style:normal}.eq .al{border-top:1px solid #4a4a46;margin:6px 14px 0;padding:0;font:700 14.5px/42px F2;color:#e4e793}
.sv{position:absolute;left:1034px;right:40px;bottom:14px;display:flex;gap:8px;z-index:4}.sv .btn{flex:1;text-align:center;background:#2a2a2a;padding:0}.sv .btn.y{background:#e4e793;color:#2a2a2a}.em2{width:78px;height:78px;margin:0 auto;border-radius:50%;border:3px dashed rgba(255,255,255,.85);background:rgba(32,38,70,.45)}
"""
AR = '<i class="ar">→</i>'
s8 = lambda t, c: '<div class="s8">' + ''.join(ring(i, 33) for i in t) + '<u></u>' + ''.join(ring(i, 33) for i in c) + '</div>'
k4 = lambda s: '<div class="k4">' + ''.join(f'<span>{tv(v)}{v}</span>' for v in ALL(s)) + '</div>'
def row(n, t, c, v, cl='', sub=''): return (f'<div class="rl {cl}"><div class="na">{n}{f"<small>{sub}</small>" if sub else ""}</div>{s8(t, c)}</div>', f'<div class="rl {cl}">{k4(v)}</div>')
def swaps(a, z): return list(zip([x for x in a if x not in z], [x for x in z if x not in a]))


def main():
    sl, sr = page('l', '<h2>Techniques</h2>', skills(False)), page('r', '<h2>Charms</h2>', skills(True))
    sl = re.sub(r'<div class="sk"(>(?:(?!<div class="sk).)*?<q>Fireball</q>)', r'<div class="sk me"\1', sl); assert 'sk me' in sl
    d = N[10028]; txt = re.sub(chr(0xe001) + '[0-9]+' + chr(0xe002) + '|' + chr(0xe000), '', d[2])
    card = (f'<div class="crd"><div class="in"><span class="x">×</span><div class="h">{ring(10028, 82)}<div><h2>Fireball</h2><span>Epic Technique</span></div></div><b class="lr">Learned</b><div class="sec"><p style="font-weight:700">{d[5]}</p><p style="margin-top:5px">{txt}</p></div>'
            + '<div class="sec">' + ''.join(f'<div class="num">{a}<b>{b}</b></div>' for a, b in d[3][I]) + '</div><div class="sec"><h4>How good it is</h4><div class="c4">' + ''.join(f'<span>{n}</span>' for n in CO) + ''.join(f'<span>{tv(v, "big")}</span>' for v in (68, 74, 66, 64)) + f'</div></div><div class="sec"><h4>Best in</h4><div class="uin">{tv(90)}Fire Sorcerer<em>on the map</em></div></div><span class="btn">Equip</span></div></div>')
    frame('r2_1_details', sl, sr, card, 0, CLS)
    # one list over both pages: everything you can fight, yours on top, swaps under the one you open
    n, t, c, say, v = SETS[0]; L_, R_ = [], []
    def add(x): L_.append(x[0]); R_.append(x[1])
    add(row('Equipped', *MINE, YOU, 'me2', 'What you use now'))
    add(row(n, t, c, v, 'op'))
    line = lambda a, b: f'<div class="sw">{ring(a, 32)}<span class="old">{nm(a)}</span>{AR}{ring(b, 32)}<span>{nm(b)}{"" if O.get(b, [0])[0] else "<small>Not learned yet</small>"}</span></div>'
    L_.append('<div class="ob"><h5>Swap four skills</h5>' + ''.join(line(a, b) for a, b in swaps(MINE[0], t) + swaps(MINE[1], c)) + '</div>')
    R_.append('<div class="ob"><h5 style="text-align:center">Compared with yours</h5><div class="k4">' + ''.join(f'<span class="df{" d" if a < b else ""}">{a - b:+d}</span>' for a, b in zip(ALL(v), ALL(YOU))) + f'</div><p class="sy" style="margin:16px 2px 0">{SAY(say)}</p><div class="act" style="left:21px;bottom:14px"><span class="btn">Equip</span><span class="btn o">Copy and change</span></div></div>')
    for s in sorted(SETS[1:], key=lambda s: -s[4][0]): add(row(s[0], s[1], s[2], s[4]))
    L_.append('<div class="hdg">Your own</div>'); R_.append('<div class="hdg"></div>')
    add(row('My Fire setup', [10031, 10028, 10034, 10072], [10576, 10520, 10502, 10605 if 10605 in N and 0 else 10554], (84, 66, 62)))
    L_.append('<div class="rl"><b>+ Make your own</b></div>'); R_.append('<div class="rl"></div>')
    kh = '<div class="kh">' + ''.join(f'<span{" class=on" if x == "Map" else ""}>{x}</span>' for x in CO) + '</div>'
    lb, rb = page('l', '<h2>Setups</h2><span>Best first</span>', '<div style="height:4px"></div>' + ''.join(L_)), page('r', kh, '<div style="height:4px"></div>' + ''.join(R_))
    frame('r2_2_setups', lb, rb, loadout() + '<style>.sbar .sg,.sbar .sg:last-child{display:none!important}</style>', 1)
    # quick switch above the statue
    item = lambda nme, ic, val, on='': f'<div class="it {on}"><i class="im bi2 y{ic}"></i>{nme}<em>{val}</em></div>'
    drop = f'<div class="eq"><div class="hh">{tv(YOU[0], "big")}My Light mix<em>Switch ▴</em></div>' + item('My Light mix', 10075, YOU[0], 'on') + item('My Fire setup', 10031, 84) + item('Boss setup', 10072, 69) + '<div class="al">All setups</div></div>'
    frame('r2_3_switch', sl.replace('sk me', 'sk'), sr, loadout().replace('class="ttl e"', 'class="ttl e" style="display:none"') + drop, 0, CLS)
    # make your own, two ways
    my = ([10031, 10028, 10034, 10072], [10576, 10520, 10502, 10554]); used = {x for p in my for x in p}; mv = (84, 66, 62); g = ''
    for k, a in ((1, 'Sorcerer'), (0, 'Mage')):
        l = sorted((x for x, q in Q if q == k and x < 10500), key=lambda x: -V.get(x, -.01)); g += f'<div class="cl"><i class="im {"kc0" if k else "kc4"}"></i>{a}</div><div class="g5">' + ''.join(f'<div class="c{" us" if x in used else ""}">{ring(x, 64)}{nm(x)}</div>' for x in l) + '</div>'
    r = f'<div class="h4" style="margin-top:20px">Techniques</div>{four(my[0], 88).replace("f4", "f4 xl")}<div class="h4" style="margin-top:24px">Charms</div>{four(my[1], 88).replace("f4", "f4 xl")}<div class="ks">{kh}{k4(mv)}<div class="k4" style="margin-top:2px">' + ''.join(f'<span style="color:{"#a03a22" if a < b else "#2f6a34"}">{a - b:+d}</span>' for a, b in zip(ALL(mv), ALL(YOU))) + '</div></div><p class="sy" style="margin-top:8px;font-size:14px;color:#66512f">Compared with what you have equipped</p><div class="act"><span class="btn">Save</span><span class="btn o">Save and equip</span><span class="btn rd" style="margin-left:auto">Delete</span></div>'
    frame('r2_4_own_in_book', page('l', '<h2>Skills</h2><div class="sg2"><b class="on">Techniques</b><b>Charms</b></div>', g + '<div class="fade"></div>'), page('r', '<div class="nmx">My Fire setup</div>', r), loadout(), 1)
    out = f'<div class="eq"><div class="hh"><span>My Fire setup</span><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#c9c9c4" stroke-width="2.4"><path d="M4 20l1-4.500L16.500 4 20 7.500 8.500 19z"/></svg><em>Fill 2 more</em></div></div>'
    for s, x in enumerate((1094, 1340)):
        for k, i in enumerate(my[s]):
            e = i in (10072, 10554); out += f'<div class="my" style="left:{x}px;top:{236 + k * 142}px">{"<div class=em2></div>" if e else ring(i, 82)}<span>{"Drop here" if e else nm(i)}</span></div>'
    frame('r2_5_own_on_statue', sl.replace('sk me', 'sk'), sr, out.replace('<div class="my"', '<div class="my zz"') + '<div class="sv"><span class="btn y">Save</span><span class="btn">Save and equip</span><span class="btn" style="background:#a8322b">Delete</span></div>', 0, CLS)


if __name__ == '__main__': main()
