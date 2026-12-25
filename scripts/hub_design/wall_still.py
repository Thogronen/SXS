"""One still of the companions page: framed portraits on a wall. Writes out/wall.html (a fragment put over the pets page's bar). Not a board yet."""
import released
import csv, collections, json, tiers
hue = {int(k): v for k, v in json.load(open('npc_hue.json')).items()}
cv = collections.defaultdict(dict)
for r in csv.reader(open(released.path('data/level_props.csv'))):
    if r[0].isdigit() and 5000 <= int(r[0]) <= 5018: cv[int(r[0])].setdefault(int(r[1]), {})[r[2]] = int(r[3])
TOT = {'Attack': 6630, 'MaxHp': 25600, 'Defence': 4290, 'Speed': 3690}; SH = 1880 / 6630
def eff(c, l):
    s = cv[c][l]; v = lambda k: s.get(k, 0); rel = lambda a, b: (v(a) + v(b) / 1e4 * TOT[a] * SH) / TOT[a]
    return 100 * (1.4 * rel('Attack', 'BaseAttackPercent') + .5 * rel('Speed', 'BaseSpeedPercent') + v('DmgAddPercent') / 1e4), 100 * (rel('MaxHp', 'BaseMaxHpPercent') + .5 * rel('Defence', 'BaseDefencePercent') + v('DmgReducePercent') / 1e4)
W = {'Shushi': (1, .3), 'Xianzhe': (.7, .7), 'Huwei': (.4, 1), 'Doushi': (1, .3)}       # assumed, as in companion_priority.py
# id, name, class, stat curve, gift, special, affinity level (example; None = not met)
P = [(8401, 'Reina', 'Doushi', 5015, 'Flowers', 1, None), (8402, 'Akane', 'Shushi', 5000, 'Flowers', 0, 17), (8404, 'Chief', 'Xianzhe', 5001, 'Daily goods', 0, 12), (8406, 'Hermes', 'Shushi', 5008, 'Valuables', 0, 24), (8407, 'Carol', 'Shushi', 5002, 'Books', 0, None), (8408, 'Qin', 'Doushi', 5009, 'Daily goods', 0, 20), (8409, 'Killian', 'Xianzhe', 5010, 'Books', 0, 22), (8411, 'Molly', 'Huwei', 5003, 'Valuables', 1, None), (8416, 'Mysterious Merchant', 'Xianzhe', 5004, 'Flowers', 1, 8), (8421, 'Karlos', 'Doushi', 5005, 'Daily goods', 0, 6), (8422, 'Micaela', '', 5006, 'Valuables', 0, None), (8423, 'Naira', 'Doushi', 5015, 'Flowers', 1, 20), (8424, 'Mateo', 'Shushi', 5016, 'Books', 1, None), (8427, 'Braulio', '', 5011, 'Valuables', 0, 10)]
import sqlite3
db = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True); prof = dict(db.execute('select Id, TravelProfession from TbNpcInfo'))
GI = {'Flowers': 1130, 'Books': 1100, 'Valuables': 1110, 'Daily goods': 1120}
sc = lambda c, k, l=30: sum(a * b for a, b in zip(eff(c, l), W[k])); best = {k: max(sc(p[3], k) for p in P) for k in W}
def T(c, k): r = sc(c, k) / best[k]; return 'S' if r >= .95 else 'A' if r >= .85 else 'B' if r >= .65 else 'C'
SAY = {'BaseAttackPercent': 'ATK', 'BaseMaxHpPercent': 'HP', 'BaseDefencePercent': 'DEF', 'BaseSpeedPercent': 'SPD', 'DmgAddPercent': 'DMG Boost', 'DmgReducePercent': 'DMG RES'}
say = lambda c, l=30: ', '.join(f'{SAY[k]} +{v // 100}%' for k, v in cv[c][l].items() if k in SAY)
SP = '../../sprites/'; ic = lambda k, z: f'<img src="{SP}classes_{k}.png" width="{z}" height="{z}" alt="">'
HEART = '<svg width="13" height="13" viewBox="0 0 24 24" fill="#e58a96"><path d="M12 21S3 14.6 3 8.6A5 5 0 0 1 12 6a5 5 0 0 1 9 2.6C21 14.6 12 21 12 21z"/></svg>'
order = sorted(P, key=lambda p: -sc(p[3], 'Shushi')); SEL = 8423
def paint(i): h = hue[i]; return f'background:radial-gradient(75% 85% at 38% 30%,hsl({h} 26% 52%),hsl({h} 30% 27%) 75%,hsl({h} 32% 19%))'
def tile(p):
    i, n, _, c, g, sp, lv = p; k = prof[i]
    return (f'<div class="wt{" un" if lv is None else ""}{" sel" if i == SEL else ""}"><div class="fr{" gd" if sp else ""}"><div class="cv" style="{paint(i)}"><img src="{SP}npc_t{i}.webp" alt=""><b class="tv{T(c, "Shushi")}">{T(c, "Shushi")}</b></div></div>'
            f'<p class="wn"><b{" class=ln" if len(n) > 14 else ""}>{n}</b></p><p class="wx">{say(c)}</p><div class="wr">' + ''.join(f'<span class="lt{T(c, q)}">{ic(q, 16)}<b>{T(c, q)}</b></span>' for q in W)
            + f'</div><div class="wg"><span>{HEART}{"Not met" if lv is None else "Level " + str(lv)}</span><span><img src="{SP}npc/item_{GI[g]}.png" width="18" height="18" alt="">{g}</span></div></div>')
p = next(p for p in P if p[0] == SEL); i, n, _, c, g, sp, lv = p
rows = [('HP', 'MaxHp', 0), ('ATK', 'Attack', 0), ('DEF', 'Defence', 0), ('SPD', 'Speed', 0), ('SPD', 'BaseSpeedPercent', 1), ('DMG Boost', 'DmgAddPercent', 1), ('Crit Rate', 'CritRatePercent', 1)]
val = lambda k, l, pc: (f'+{cv[c][l].get(k, 0) // 100}%' if cv[c][l].get(k) else '–') if pc else f'+{cv[c][l].get(k, 0):,}'
CARD = (f'<section class="wc"><div class="fr gd big"><div class="cv" style="{paint(i)}"><img src="{SP}npc_f{i}.webp" alt=""></div></div><button class="wx9" aria-label="Close">×</button><header><h2>{n}</h2><b class="tv{T(c, "Shushi")}">{T(c, "Shushi")}</b><span>{ic(prof[i], 20)}Duelist</span></header>'
        + '<div class="wk">' + ''.join(f'<span class="{"on" if q == "Shushi" else "lt" + T(c, q)}">{ic(q, 22)}<b>{T(c, q)}</b></span>' for q in W) + '</div>'
        + f'<h3>Affinity</h3><div class="wl"><i>−</i><b>20</b><i>+</i><em>→</em><strong>30</strong></div><div class="wgf">' + '<s>or</s>'.join(f'<span><img src="{SP}npc/item_{q}.png" width="26" height="26" alt=""><b>{-(-9150 // int(v * 1.25))}</b>{nm}</span>' for q, v, nm in ((1130, 2400, 'Violet'), (1132, 800, 'Mandrake'), (1134, 160, 'Sunflower'))) + '</div>'
        + f'<h3>What {n} gives you</h3><table><tr><th></th><th>Level 20</th><th>30</th><th>50</th></tr>' + ''.join(f'<tr><td>{a}</td>' + ''.join(f'<td>{val(k, l, pc)}</td>' for l in (20, 30, 50)) + '</tr>' for a, k, pc in rows) + '</table></section>')
CSS = """.wall{position:absolute;inset:0;z-index:-1;isolation:isolate}
.wall:before{content:"";position:absolute;inset:0;background:radial-gradient(900px 520px at 34% 14%,rgba(255,226,180,.2),transparent),radial-gradient(520px 480px at 83% 20%,rgba(255,226,180,.17),transparent),repeating-linear-gradient(90deg,rgba(255,255,255,.028) 0 34px,transparent 34px 68px),WALL}
.wg0{position:absolute;left:40px;top:172px;width:900px;display:grid;grid-template-columns:repeat(5,1fr);gap:18px 20px}
.wt{color:#f0f1f3}.fr{padding:7px;border-radius:5px;background:linear-gradient(135deg,#8d949f,#545b67 45%,#767d89 60%,#40464f);box-shadow:0 9px 14px rgba(8,10,20,.42),0 1px 0 rgba(255,255,255,.25) inset}.fr.gd{background:linear-gradient(135deg,#dbbb7d,#8d6b38 45%,#c29d5d 60%,#6b4e26)}
.cv{position:relative;height:108px;overflow:hidden;border-radius:2px;box-shadow:inset 0 0 0 1px rgba(0,0,0,.45),inset 0 5px 12px rgba(0,0,0,.4)}.cv img{position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover;object-position:50% 30%}.cv>b{position:absolute;left:5px;top:5px}
.wt p{margin:0;white-space:nowrap}.wn b{font:800 15px/20px F1}.wn .ln{font-size:13px}.wn{margin-top:9px!important}.wx{font:500 13px/18px F2;color:#cdd1dc}.wr{display:flex;justify-content:space-between;margin-top:4px}.wr span,.wk span{display:flex;align-items:center;gap:4px}.wr b{font:700 13.5px/20px F2;color:var(--i)}
.wg{display:flex;justify-content:space-between;margin-top:3px;font:500 12.5px/20px F2;color:#c2c7d4}.wg span{display:flex;align-items:center;gap:4px}
.un .cv img{filter:grayscale(1) brightness(.62) contrast(.9)}.un .cv{background:#2c313c!important}.sel .fr{outline:3px solid #e4e793;outline-offset:3px}.sel .wn b{color:#e4e793}
.wc{position:absolute;left:964px;top:170px;width:436px;height:700px;box-sizing:border-box;padding:18px 20px;border-radius:16px;background:PANEL;box-shadow:0 14px 34px rgba(8,10,20,.4);color:#f0f1f3}.big{padding:10px}.big .cv{height:228px}.big .cv img{object-fit:cover;object-position:50% 6%}
.wx9{position:absolute;right:38px;top:36px;width:30px;height:30px;border-radius:50%;background:rgba(15,15,17,.7);color:#fff;font:600 20px/28px F1;border:0}.wc header{display:flex;align-items:center;gap:10px;margin-top:12px}.wc h2{margin:0;font:900 25px/32px F1}.wc header span{margin-left:auto;display:flex;align-items:center;gap:6px;font:600 14.5px/20px F2;color:#cdd1dc}
.wk{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:8px}.wk span{justify-content:center;height:36px;border-radius:9px;background:rgba(220,226,245,.09)}.wk b{font:800 15px/20px F1;color:var(--i)}.wk .on{background:#e4e793}.wk .on b{color:#2a2a2a}
.wc h3{margin:12px 0 0;font:800 16px/22px F1}.wl{position:absolute;right:20px;display:flex;align-items:center;gap:8px;margin-top:-25px}.wl i{width:28px;height:28px;border-radius:50%;background:rgba(220,226,245,.14);text-align:center;font:700 17px/27px F1}.wl b{width:46px;height:28px;border-radius:8px;background:rgba(10,12,22,.45);text-align:center;font:800 15px/28px F1}.wl em{font-style:normal;color:#aeb4c4}.wl strong{font:800 19px/28px F1}
.wgf{display:flex;align-items:center;justify-content:space-between;margin-top:8px}.wgf span{display:flex;align-items:center;gap:6px;font:500 13.5px/20px F2;color:#cdd1dc}.wgf b{font:800 15px/20px F1;color:#fff}.wgf s{text-decoration:none;font:500 13px/20px F2;color:#aeb4c4}
.wc table{width:100%;border-collapse:collapse;margin-top:2px}.wc td,.wc th{font:600 13.5px/19.5px F2;text-align:right;padding:0;border-bottom:1px solid rgba(220,226,245,.12);width:22%}.wc td{font-weight:700}.wc th{color:#aeb4c4}.wc td:first-child{text-align:left;color:#cdd1dc;width:34%;font-weight:600}.wc td:nth-child(3){color:#e4e793}
""".replace('F1', "'M PLUS Rounded 1c'").replace('F2', "'Asap Condensed'")
for th, wall, panel in (('L', 'linear-gradient(#56627f,#465069)', '#2c3347'), ('D', 'linear-gradient(#2d3450,#232940)', '#1d2233')):
    open(f'out/wall_{th}.html', 'w', encoding='utf-8').write('<style>' + CSS.replace('WALL', wall).replace('PANEL', panel) + tiers.CSS + '</style><div class="wall"></div><div class="wg0">' + ''.join(map(tile, order)) + '</div>' + CARD)
print([(p[1], prof[p[0]], [T(p[3], k) for k in W], say(p[3])) for p in order])
