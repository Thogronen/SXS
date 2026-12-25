"""Three ideas for the right side of the full setup (still pictures, not boards). python setup_ideas.py -> out/project/idea_*.html
Relic stats and pet skills are the game's (TbTreasureInfo, pets_words); every level, star and stat number is an example."""
import released
import csv, json, os, sqlite3
from p_one import *
import p_setup as SU, p_pets3 as P3, pets_words as PW

con = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)
N = {r[1]: r[2] for r in csv.reader(open(released.path('data/game_names.csv'), encoding='utf-8-sig')) if r[0] == 'stat'}
P, Rl = SU.picks(); PETS_ = P[1][0][0]; REL = Rl[1][0][0]; PN = {P3.PETS[n]['id']: n for n in SU.OWN}
name = lambda i: con.execute('select name from items where id=?', (i,)).fetchone()[0]
qual = lambda i: con.execute('select quality from items where id=?', (i,)).fetchone()[0]
def st(i):
    a, b = con.execute('select LevelPropTypes, StarPropTypes from TbTreasureInfo where ClassId=?', (i,)).fetchone(); return N[json.loads(a)[0]], N[json.loads(b)[0]]
STAR = '<svg viewBox="0 0 24 24"><path d="M12 2l3 6.6 7.200.8-5.300 4.900 1.500 7.100L12 17.800 5.600 21.400l1.500-7.100L1.800 9.400 9 8.600z"/></svg>'
sts = lambda n: f'<s class="st5">{STAR * n}</s>' if n else ''
lv = lambda l, n: f'<u>Lv {l}{sts(n)}</u>'
LV = [(6, 3), (5, 2), (5, 1), (4, 0)]
MAIN = [('ATK', '15.5K'), ('HP', '66.2K'), ('DEF', '13.2K'), ('SPD', '10.8K')]
MORE = [('Crit Rate', '1,240'), ('Crit DMG', '162%'), ('Crit RES', '610'), ('Accuracy', '480'), ('Block', '350'), ('Effect Hit Rate', '890'), ('Effect RES', '720'), ('Elemental Mastery', '1,460'), ('Elemental RES', '930'), ('Physical RES', '810')]
EL = {'Wind': (204, 144), 'Water': (266, 98), 'Fire': (174, 180), 'Light': (240, 120), 'Dark': (180, 144)}
im = lambda u, c='': f'<i class="{c}" style="background-image:url({u})"></i>'
rp = lambda i: im(trim(f'relics/{i}')); ep = lambda e: im(trim(f'elements/{e}', 96), 'el')
SHARE = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V3M7.500 7L12 2.800 16.500 7M5 12v8h14v-8"/></svg>'
MALE = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"><circle cx="10" cy="14" r="6"/><path d="M14.500 9.500L20.500 3.500M15 3.500h5.500V9"/></svg>'

CSS = """*{box-sizing:border-box}body{margin:0;width:1440px;height:900px;background:url(BG) 50%/cover;font:600 14px/18px F2;color:#2a2a2a;overflow:hidden}i{display:block;background:50%/contain no-repeat;flex:none}h3{margin:0;font:800 16px/22px F1}
.w{position:absolute;left:67px;top:44px;width:1306px;height:812px;border-radius:16px;overflow:hidden;background:#e4e4e0;box-shadow:0 14px 44px #0a0e1a73;display:grid;grid-template:62px 750px/520px 1fr}
.b{grid-column:1/3;background:#2a2a2a;color:#cfcfca;display:flex;align-items:center;gap:4px;padding:0 14px}.b span{display:flex;align-items:center;gap:7px;height:40px;padding:0 7px;border-radius:9px;font:700 14.5px/40px F2;white-space:nowrap}.b i{width:27px;height:27px}.b .on{background:#e4e793;color:#2a2a2a;padding-right:12px}.b hr{width:1px;height:28px;border:0;background:#4a4a48;margin:0 8px}.b .x{background:#3d3d3b;color:#f2f2ea;padding:0 15px}.b .t{padding:0 12px}
.l{position:relative;color:#f2f2ea;background:radial-gradient(ellipse 300px 310px at 50% 45%,#4f6ea6,transparent),#2a2a2a;padding:18px 22px 18px;display:flex;flex-direction:column}.n{display:flex;align-items:center;gap:10px;font:900 25px/32px F1}.n svg{color:#a9b9d8}.n em{margin-left:auto;font:900 25px/32px F1;color:#e4e793}.p{display:flex;justify-content:space-between;margin-top:2px;color:#bdbdb8;font:600 15px/20px F2}
.y{flex:1;display:grid;grid-template-columns:86px 1fr 86px;margin:0 -6px}.y>div{display:flex;flex-direction:column;justify-content:center;gap:20px}.y .g{text-align:center}.y .g i{width:70px;height:70px;margin:0 auto 4px}.g b{display:block;font:700 14px/18px F2}.g em{font:800 14px/18px F1;color:#e4e793}.y .c{width:100%;height:440px;background-position:50% 60%}
.k{display:grid;grid-template-columns:1fr 1fr;gap:24px}.k>div>div{display:grid;grid-template-columns:repeat(4,1fr);margin-top:8px;text-align:center}.k i{width:50px;height:50px;margin:0 auto 5px}
u{display:flex;align-items:center;justify-content:inherit;gap:5px;text-decoration:none;font:700 13.5px/17px F2;color:#62625f;white-space:nowrap}.l u{color:#f2f2ea;flex-direction:column;gap:2px;align-items:center}.st5{display:inline-flex;gap:0;text-decoration:none;height:13px}.st5 svg{width:13px;height:13px;fill:#c8881c}.l .st5 svg{fill:#f0b544}.l .st5{min-height:13px}
.r{padding:18px 26px;min-width:0}.el{filter:brightness(.8) saturate(1.35)}
/* 1 */
.m{display:grid;grid-template-columns:repeat(4,1fr);gap:0 24px;padding-bottom:12px}.m div{font:900 24px/30px F1}.m small{display:block;font:600 14px/18px F2;color:#62625f}.o{display:grid;grid-template-columns:repeat(5,1fr);gap:8px 20px;padding:12px 0 14px;border-top:1px solid #cfcfc9}.o div{font:800 14.5px/19px F1}.o small{display:block;font:600 13.5px/17px F2;color:#62625f}
.q{display:grid;grid-template-columns:96px repeat(4,1fr);gap:0 8px;align-items:center;border-top:1px solid #cfcfc9;height:87px}.q>span{display:grid;grid-template-columns:50px 1fr;gap:9px;align-items:center;min-width:0}.q span>i{width:50px;height:50px}.q b{font:700 14px/16px F2;display:block;margin-bottom:2px}.q .h{grid-template-columns:30px 1fr;gap:8px;font:600 13px/17px F2;color:#62625f}.q .h i{width:30px;height:30px}.q .h b{font:800 14px/17px F1;color:#2a2a2a;margin:0}
/* 2 */
.two{padding:0;display:grid;grid-template-columns:1fr 306px}.two .z{padding:18px 22px 14px 26px}.gd{display:grid;grid-template-columns:repeat(5,1fr);gap:0}.gd .e{display:flex;flex-direction:column;align-items:center;gap:3px;color:#62625f;font:700 14px/18px F2;padding:6px 0 4px}.gd .e i{width:28px;height:28px}.t2{display:flex;flex-direction:column;align-items:center;padding:10px 0 9px;border-radius:12px;justify-content:center}.t2 i{width:62px;height:62px;margin-bottom:5px}.pt4 .t2 i{width:74px;height:74px}.t2 u{justify-content:center}.t2.s{background:#2a2a2a}.t2.s u{color:#e4e793}.t2.s .st5 svg{fill:#f0b544}.pt4{display:grid;grid-template-columns:repeat(4,1fr);margin:4px 0 14px}
.d{background:#d9d9d4;padding:20px 22px}.d .m{grid-template-columns:1fr 1fr;gap:12px 20px;margin-top:10px}.d .ln{display:flex;justify-content:space-between;font:600 15px/20px F2;padding:6px 0;border-top:1px solid #c6c6c0}.d .ln b{font:800 14.5px/20px F1}.d>i{width:120px;height:120px;margin:12px auto 10px}.d h2{margin:0;text-align:center;font:900 20px/26px F1}.d>u{justify-content:center;font-size:15.5px;line-height:22px;margin:3px 0 16px}.d>u .st5 svg{width:17px;height:17px}.d>u .st5{height:17px}.d p{margin:14px 0 0;font:500 15px/21px F2}.btn{display:block;margin-top:18px;background:#2a2a2a;color:#e4e793;border-radius:10px;font:800 14.5px/42px F1;text-align:center}.el5{display:grid;grid-template-columns:28px 1fr 1fr;gap:0 10px;align-items:center;padding:5px 0;font:800 14.5px/20px F1}.el5 i{width:24px;height:24px}.el5.hd{font:600 13.5px/18px F2;color:#62625f;margin-top:12px}
/* 3 */
.tb{display:flex;gap:6px;margin-bottom:14px}.tb span{padding:0 20px;border-radius:10px;font:800 15px/42px F1;background:#d6d6d1}.tb .on{background:#2a2a2a;color:#e4e793}.g3{display:grid;grid-template-columns:1fr 1fr;gap:0 30px}.sec{break-inside:avoid}.col{columns:2;column-gap:30px}.sec h4{display:flex;align-items:center;gap:8px;margin:0;padding:6px 0 3px;font:800 15px/20px F1}.sec h4 i{width:24px;height:24px}.sec h4 small{margin-left:auto;font:600 13.5px/18px F2;color:#62625f}.rw{display:grid;grid-template-columns:42px 1fr auto;gap:10px;align-items:center;height:42px;border-top:1px solid #cfcfc9}.rw i{width:38px;height:38px}.rw b{display:block;font:700 14.5px/17px F2}.rw small{font:500 13.5px/17px F2;color:#62625f}.rw u{flex-direction:column;align-items:flex-end;gap:1px}
""".replace('F1', "'M PLUS Rounded 1c'").replace('F2', "'Asap Condensed'")


def bar():
    isl = [x['n'] for x in P3.data()['isl']]; import kit
    ic = kit.images()
    a = ''.join(f'<span{" class=on" if i == 1 else ""}><i class="ki{i}"></i>{n if i == 1 else ""}</span>' for i, n in enumerate(isl))
    b = ''.join(f'<span{" class=on" if i == 0 else ""}><i class="kc{i}"></i>{n if i == 0 else ""}</span>' for i, (_, n) in enumerate(P3.CL))
    c = ''.join(f'<span class="{"on t" if i == 0 else "t"}">{n}</span>' for i, n in enumerate(SU.FIGHTS))
    return f'<style>{ic}</style><div class="b">{a}<hr>{b}<hr>{c}<span style="flex:1"></span><span class="x">{SHARE}Share</span><span class="x">Close</span></div>'


def left():
    g = SU.GEARS; gear = [g['main']['Shushi'], g['off']['Shushi']] + g['worn']
    gg = lambda a: '<div>' + ''.join(f'<div class="g">{im(trim(f"equipment/{gear[i]}"))}<b>{SU.SLOTS[i]}</b><em>+48</em></div>' for i in a) + '</div>'
    k = lambda t, us, l: f'<div><h3>{t}</h3><div>' + ''.join(f'<div>{im(u)}{lv(a, b)}</div>' for u, (a, b) in zip(us, l)) + '</div></div>'
    return (f'<div class="l"><div class="n">Sorcerer {MALE}<em>254K</em></div><div class="p"><span>Level 70, Elite III</span><span>Power</span></div>'
            f'<div class="y">{gg((0, 1))}<div>{im(url("role_Shushi_m.webp"), "c")}</div>{gg((2, 3, 4))}</div>'
            f'<div class="k">{k("Techniques", [trim(f"items/{s}") for s in SU.KIT["Shushi"]], [(70, 2), (70, 1), (70, 1), (68, 0)])}{k("Charms", [spr(f"skills/{s}") for s in SU.CHARMS], [(68, 1), (66, 1), (66, 0), (65, 2)])}</div></div>')


PLV = [(70, 2), (70, 3), (66, 1), (64, 0)]
def one():
    rel = ''.join(f'<div class="q"><span class="h">{ep(e)}<span><b>{EL[e][0]}</b>Affinity<b>{EL[e][1]}</b>Aegis</span></span>' + ''.join(f'<span>{rp(r)}<span><b>{name(r)}</b>{lv(*LV[j])}</span></span>' for j, r in enumerate(l)) + '</div>' for e, l in zip(SU.ELEM, REL))
    pets = '<div class="q"><h3>Pets</h3>' + ''.join(f'<span>{im(P3.pic(PN[p]))}<span><b>{PN[p]}{", main" if j == 0 else ""}</b>{lv(*PLV[j])}</span></span>' for j, p in enumerate(PETS_)) + '</div>'
    return ('<div class="r"><div class="m">' + ''.join(f'<div><small>{a}</small>{b}</div>' for a, b in MAIN) + '</div><div class="o">' + ''.join(f'<div><small>{a}</small>{b}</div>' for a, b in MORE) + f'</div>{pets}{rel}</div>')


def two(pick):
    cols = ''.join(f'<div class="e">{ep(e)}{e}</div>' for e in SU.ELEM) + ''.join(f'<div class="t2{" s" if pick and REL[e][j] == pick else ""}">{rp(REL[e][j])}{lv(*LV[j])}</div>' for j in range(4) for e in range(5))
    pets = '<div class="pt4">' + ''.join(f'<div class="t2">{im(P3.pic(PN[p]))}{lv(*PLV[j])}</div>' for j, p in enumerate(PETS_)) + '</div>'
    if pick:
        a, b = st(pick); d = (f'<h3>Relic</h3>{im(trim(f"relics/{pick}"))}<h2>{name(pick)}</h2>{lv(6, 3)}<div class="ln">{a}<b>+312</b></div><div class="ln">{b}<b>+48</b></div>'
                              f'<p>Next: level 7, for Rare Chrono Sand and Rolla.</p><span class="btn">Open in Relics</span>')
    else:
        d = ('<h3>Stats</h3><div class="m">' + ''.join(f'<div><small>{x}</small>{y}</div>' for x, y in MAIN) + '</div>' + ''.join(f'<div class="ln">{x}<b>{y}</b></div>' for x, y in MORE)
             + '<div class="el5 hd"><span></span><span>Affinity</span><span>Aegis</span></div>' + ''.join(f'<div class="el5">{ep(e)}<span>{EL[e][0]}</span><span>{EL[e][1]}</span></div>' for e in SU.ELEM))
    return f'<div class="r two"><div class="z"><h3>Pets</h3>{pets}<h3>Relics</h3><div class="gd">{cols}</div></div><div class="d">{d}</div></div>'


def three():
    sec = ''.join(f'<div class="sec"><h4>{ep(e)}{e}<small>Affinity {EL[e][0]}, Aegis {EL[e][1]}</small></h4>' + ''.join(f'<div class="rw">{rp(r)}<div><b>{name(r)}</b><small>{", ".join(st(r))}</small></div>{lv(*LV[j])}</div>' for j, r in enumerate(l)) + '</div>' for e, l in zip(SU.ELEM, REL))
    return f'<div class="r"><div class="tb"><span>Stats</span><span>Pets</span><span class="on">Relics</span></div><div class="col">{sec}</div></div>'


if __name__ == '__main__':
    FONT = re.search(r'<link[^>]*css2[^>]*>|@import[^;]*;', css() + open('out/project/Home_Path_L.dc.html', encoding='utf-8').read())
    f = FONT.group(0) if FONT else ''; print('font', f[:90])
    for k, r in (('1', one()), ('2a', two(None)), ('2b', two(REL[1][0])), ('3', three())):
        h = f'<!doctype html><meta charset="utf-8">{f if f.startswith("<") else "<style>" + f + "</style>"}<style>{CSS.replace("BG", url("home_full_day.jpg"))}</style><div class="w">{bar()}{left()}{r}</div>'
        open(f'out/project/idea_{k}.html', 'w', encoding='utf-8').write(h)
