"""Pets, the calm version. One board: the tree with your pets under it, and one panel that shows one thing at a time (list, one pet, upgrades, summon).
Data and helpers come from p_tree.py (the busy first version, no longer on the canvas)."""
from p_tree import *
from p_tree import tier_, now, pic, score

PX, PY, PW, PH = 500, 46, 916, 830


LATER = {'Pandarial': 3, 'Prismora': 4, 'Hexitty': 5}         # PT031 + the era windows: first island whose days include the shop date (reading of the date is assumed)
EVENT = [n for n in PETS if PETS[n]['event']]
ISL = range(1, 8)                                             # pets open at level 50 on Cinder Ridge (PT025)
WHO = 'Shushi'
def _scores(i): return {n: o[COL[first(n)]][2] for n, o in B['model']['by_region'][str(i)][WHO]['res'].items()}
def itier(i):
    """Tier per pet on one island, each at the skill colour it comes with; measured against the best pet you can get there (event pets are not the yardstick)."""
    sc = _scores(i); m = max(v for n, v in sc.items() if LATER.get(n, 1) <= i and n not in EVENT)
    return sc, {n: next(t for t, k in TIERS if v >= k * m) for n, v in sc.items() if LATER.get(n, 1) <= i}
DOES = {'Falko': 'Extra hit around one enemy', 'Boaro': 'Shield per 15% HP you lose', 'Mandragora': 'Heals when you cast on an ally', 'Zeioletus': 'Light hit that lifts enemies', 'Terragon': 'Extra hit, may cut ATK by 25%',
        'Sylvaerie': 'ATK and SPD up after your turn', 'Kels': 'Water hit, removes one buff', 'Armopi': 'Shield every third turn', 'Herbote': 'Heals you below 80% HP', 'Nyxarchon': 'Wide Dark hit, cuts DEF', 'Aegiswing': 'Late heal and a power boost',
        'Pandarial': 'Shorter cooldowns, more DMG', 'Chomusuke': 'Extra area hit, may cut DEF by 15%', 'Cabbage Dog': 'Builds up Sleep, then Pava', 'Prismora': 'Clear Heart after 4 support casts', 'Luminarch Steed': 'Less damage taken, more Block', 'Brave Duck': 'Area hit from a giant duck',
        'Hexitty': 'Fire hit every turn, more DMG', 'Mumpkin': 'Area hit that also heals you'}
FOOD = {t[0]: t[3] for t in TYPES}
MINE = sorted(OWN, key=lambda n: -_scores(1)[n])
SLOTS = [('Terragon', 62), ('Kels', 58), ('Armopi', 50), (None, 100)]


def backdrop2(night):
    flat = f'pets_calm2_{"night" if night else "day"}.jpg'; out = os.path.join(SPRITES, flat)
    if not os.path.exists(out):
        k = .8; w, h = round(W / k), round(H / k)
        tx0, ty0, tx1, ty1 = LAYOUT['pieces']['FruitTree']['box']
        x0, y0 = round((tx0 + tx1) / 2 - 240 / k), ty1 + round(190 / k) - h
        pan = Image.open(os.path.join(HS, 'panorama' + ('_night' if night else '') + '_bare.png')).convert('RGBA').crop((x0, y0, x0 + w, y0 + h))
        tree = Image.open(os.path.join(HS, 'pieces', 'FruitTree.png')).convert('RGBA').resize((tx1 - tx0, ty1 - ty0), Image.LANCZOS)
        if night:
            r, g, b, a = tree.split(); tree = Image.merge('RGBA', (r.point(lambda v: v * .52), g.point(lambda v: v * .58), b.point(lambda v: v * .82), a))
        bg = Image.new('RGBA', pan.size); top, bot = SKY_NIGHT if night else SKY_DAY
        for y in range(h):
            t = min(1, y / (h * .8)); bg.paste(tuple(int(a + (b - a) * t) for a, b in zip(top, bot)) + (255,), (0, y, w, y + 1))
        bg.alpha_composite(pan); bg.alpha_composite(tree, (tx0 - x0, ty0 - y0))
        bg.convert('RGB').resize((W, H), Image.LANCZOS).save(out, quality=88, optimize=True)
        print(flat, 'tree', tx1 - tx0, ty1 - ty0)
    return url(flat)


STYLE = f"""<style>
.R{{--pk:#2a2a2a;--onH:#3a3a38;--onLine:#2a2a2a}}.R.dk{{--pk:#3a413b;--onH:#48504a;--onLine:#e4e793}}
.bd{{position:absolute;inset:0;width:1440px;height:900px}}
.me{{position:absolute;translate:-50% 0;text-align:center;color:#fff;text-shadow:0 0 3px rgba(20,26,34,.95),0 1px 2px rgba(20,26,34,.9),0 0 9px rgba(20,26,34,.6);cursor:pointer}}
.me img{{display:block;margin:0 auto 4px;object-fit:contain;object-position:50% 100%;filter:drop-shadow(0 5px 3px rgba(20,26,34,.35));transition:filter .2s}}.me:hover img{{filter:drop-shadow(0 5px 3px rgba(20,26,34,.35)) brightness(1.12)}}
.me b{{display:block;font:800 15px/19px 'M PLUS Rounded 1c'}}.me span{{font:600 13.5px/16px 'Asap Condensed'}}
.pn{{position:absolute;left:{PX}px;top:{PY}px;width:{PW}px;background:var(--panel);border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.28);overflow:hidden}}
.tb3{{height:54px;display:flex;gap:30px;padding:0 28px}}.tb3 label{{font:800 16px/54px 'M PLUS Rounded 1c';color:#c4c4bf;cursor:pointer;transition:color .2s}}.tb3 label:hover{{color:#fff}}
.vw{{padding:24px 28px;min-height:330px;display:none;flex-direction:column}}
.vw p{{margin:0;font:600 14.5px/1.4 'Asap Condensed';color:var(--muted)}}.vw h3{{margin:0;font:800 17px/24px 'M PLUS Rounded 1c'}}
.isl2{{display:flex;align-items:center;gap:2px;margin:-10px 0 12px}}.isl2>span{{font:600 14.5px 'Asap Condensed';color:var(--muted);margin-left:auto}}.isl2 label{{font:700 14.5px/30px 'M PLUS Rounded 1c';font-size:13.5px;padding:0 12px;border-radius:8px;cursor:pointer;color:var(--muted)}}.isl2 label:first-child{{margin-left:-12px}}.isl2 label:hover{{background:var(--chip)}}
.list,.one{{height:{PH-54}px}}.il{{display:none;flex-direction:column;flex:1;min-height:0;overflow-y:auto;margin-right:-20px;padding-right:20px;scrollbar-width:thin;scrollbar-color:var(--line) transparent}}.cols{{position:sticky;top:0;z-index:2;background:var(--panel)}}
.cols,.band{{display:grid;grid-template-columns:42px repeat(3,minmax(0,1fr))}}
.cols>span{{font:800 15px/28px 'M PLUS Rounded 1c';padding-left:12px;border-left:1px solid var(--line)}}.cols>span:first-child{{border:0;padding:0}}
.band{{border-top:1px solid var(--line);}}.band>b{{margin-top:22px;width:28px;height:28px;border-radius:8px;font:900 16px/28px 'M PLUS Rounded 1c';text-align:center;background:var(--c);color:var(--tInk)}}
.band>div{{border-left:1px solid var(--line);padding:8px;display:flex;flex-direction:column;gap:6px}}
.pp{{display:grid;grid-template-columns:var(--pz,58px) 1fr;gap:0 10px;align-items:center;height:var(--ch,66px);padding:0 8px 0 3px;border-radius:10px;cursor:pointer;box-shadow:inset 0 0 0 1px var(--line);transition:background-color .2s}}.pp:hover{{background:var(--raised)}}
.pp.own{{background:var(--card)}}.pq{{width:var(--pz,58px);height:var(--pz,58px);border-radius:8px;box-shadow:inset 0 0 0 2px var(--qc);background:color-mix(in srgb,var(--qc) 9%,var(--card));display:flex;align-items:center;justify-content:center}}.pq img{{width:84%;height:84%;object-fit:contain}}
.pp>div{{min-width:0}}.pp .lv{{display:none}}.pp b{{display:flex;align-items:center;gap:5px;font:800 13.5px/19px 'M PLUS Rounded 1c';white-space:nowrap}}.pp b img{{width:16px;height:16px;object-fit:contain}}.pp em{{margin-left:auto;font:700 12.5px 'Asap Condensed';color:var(--ink)}}
.pp span{{font:600 13px/16px 'Asap Condensed';color:var(--muted);white-space:nowrap}}.pp small{{display:none;font:600 13px/17px 'Asap Condensed';color:var(--muted);white-space:nowrap}}.tall .pp small,.pick .pp small{{display:block}}.tall .pp span,.pick .pp span{{color:var(--ink)}}
.more{{border-top:1px solid var(--line);padding-top:8px;display:flex;align-items:center;gap:6px 14px;font:600 13.5px/22px 'Asap Condensed';color:var(--muted);flex-wrap:wrap}}.more b{{color:var(--ink);font-weight:700}}.more label{{cursor:pointer}}.more label:hover{{color:var(--ink);text-decoration:underline}}.more i{{font-style:normal;font-weight:700;color:var(--ink)}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:0 44px}}.itr{{display:grid;grid-template-columns:repeat(7,1fr);margin-top:8px}}.itr span{{font:600 13.5px/22px 'Asap Condensed';color:var(--muted)}}.itr b{{display:block;font:900 17px/22px 'M PLUS Rounded 1c';color:var(--ink)}}
.pick{{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:18px}}.pick .pp{{--ch:76px;--pz:68px}}.pick em{{color:var(--muted);display:none}}
.gs{{position:absolute;translate:-50% 0}}.gs .gp{{display:none}}.gs .ring{{width:70px;height:26px;margin:0 auto 6px;border-radius:50%;border:2px dashed rgba(255,255,255,.8);background:rgba(20,26,34,.18);font:800 16px/21px 'M PLUS Rounded 1c'}}
.gs>i{{display:block;font:700 13px/16px 'Asap Condensed';font-style:normal;opacity:.9}}
.back{{font:700 15px/22px 'Asap Condensed';color:var(--muted);cursor:pointer;align-self:flex-start}}.back:hover{{color:var(--ink)}}
.hero{{display:flex;align-items:center;gap:26px;margin:10px 0 18px}}.hero img{{width:150px;height:140px;object-fit:contain}}.hero h2{{margin:0 0 4px;font:900 28px/34px 'M PLUS Rounded 1c'}}
.sec{{border-top:1px solid var(--line);padding:16px 0}}.sec p{{margin-top:4px}}.sec .bodyt{{color:var(--ink);font-size:15.5px}}
.kv{{display:grid;grid-template-columns:130px 1fr;font:600 15px/28px 'Asap Condensed';margin-top:6px}}.kv b{{font:900 15px/28px 'M PLUS Rounded 1c'}}.kv i{{font-style:normal;color:var(--muted)}}
.st4{{display:flex;gap:44px;font:600 14px/20px 'Asap Condensed';color:var(--muted)}}.st4 b{{font:800 15px/20px 'M PLUS Rounded 1c';color:var(--ink);margin-left:7px}}
.ch{{display:flex;align-items:center;gap:4px;margin:12px 0 10px}}.ch>span{{font:600 15px 'Asap Condensed';margin-right:8px}}.ch>span+span{{margin:0 0 0 8px}}.ch label{{font:800 14px/32px 'M PLUS Rounded 1c';padding:0 14px;border-radius:999px;cursor:pointer;color:var(--muted);transition:background-color .2s}}.ch label:hover{{background:var(--chip)}}
.fr{{display:flex;align-items:center;gap:14px;height:54px;border-top:1px solid var(--line)}}.fr>img{{width:42px;height:40px;object-fit:contain}}.fr>b{{flex:1;font:700 16px 'Asap Condensed'}}.fr>b i{{font-style:normal;font-weight:600;color:var(--muted);margin-left:8px}}
.am{{display:none;gap:18px}}.am span{{display:flex;align-items:center;gap:6px;font:800 15px 'M PLUS Rounded 1c'}}.am img{{width:28px;height:28px;object-fit:contain}}
.bb,.aa{{display:none}}.ns{{display:grid;grid-template-columns:repeat(6,1fr);gap:6px;margin-top:14px}}
.ns span{{display:none;font:700 13.5px/32px 'Asap Condensed';text-align:center;border-radius:8px;background:var(--card)}}
.sm2 .go{{display:flex;flex-direction:column;align-items:center}}.split{{display:grid;flex:1}}.split>*+*{{border-left:1px solid var(--line);padding-left:28px;margin-left:28px}}.wins{{display:grid;grid-template-columns:repeat(5,96px);gap:12px;margin:10px 0 26px}}
.win{{position:relative;width:96px;height:96px;border-radius:18px;overflow:hidden}}
.win i{{position:absolute;inset:0;background:url(REEL) var(--bx) 0/480px 4800px;animation:reel var(--d) steps(50) var(--dl) infinite}}@keyframes reel{{to{{background-position:var(--bx) -4800px}}}}
.win u{{position:absolute;inset:0;border-radius:18px;background:var(--chip);display:flex;align-items:center;justify-content:center;transition:opacity .35s var(--o)}}.win u img{{width:46px;height:46px;object-fit:contain;opacity:.75}}
.R:has(#go:checked) .win i{{animation-play-state:paused}}.R:has(#go:checked) .win u{{opacity:0}}.R:not(:has(#go:checked)) .win u{{transition:none}}
.btn{{font:900 17px/48px 'M PLUS Rounded 1c';padding:0 34px;border-radius:14px;background:var(--pk);color:#e4e793;cursor:pointer;transition:background-color .2s}}.btn:hover{{background:var(--onH)}}.R:has(#go:checked) .b1,.R:not(:has(#go:checked)) .b2{{display:none}}
.od2{{margin-top:10px}}.od2 div{{display:flex;justify-content:space-between;border-top:1px solid var(--line);font:600 15.5px/36px 'Asap Condensed'}}.od2 b{{font:800 15px/36px 'M PLUS Rounded 1c'}}
</style>"""


def card(n, how='k', extra=''):
    p = PETS[n]
    tag = extra
    return (f'<label class="pp{" own" if n in OWN else ""} c{p["id"]}" for="{how}{p["id"]}" style="--qc:{QC_[p["quality"]]}"><i class="pq"><img src="{pic(n)}" alt=""></i><div><b>{n}<img src="{trim("items/" + str(FOOD[p["type"]]))}" alt="">{tag}</b><span>{DOES[n]}</span></div></label>')


def pets(theme):
    names_ = list(PETS); IT = {i: itier(i) for i in ISL}
    def pick(g, i, d, what): return f'.R:has(#{g}{i}:checked) {what}' + (f',.R:not(:has([name={g}]:checked)) {what}' if i == d else '')
    lit = '{background:var(--pk);color:#e4e793}'; css2 = ''
    gold = '{color:#e4e793;box-shadow:inset 0 -4px 0 #dfe55a}'
    for i in range(3): css2 += pick('v', i, 0, f'label[for=v{i}]') + gold
    css2 += '.R:has(#v3:checked,#v4:checked,#v5:checked,#v6:checked) .tb3 label.t0' + gold
    # inside a pet's page the Pets tab leads back to the list
    css2 += '.t0b{display:none}.R:has([name=k]:checked):not(:has(#k0:checked)):not(:has(#v1:checked,#v2:checked,#v3:checked,#v4:checked,#v5:checked,#v6:checked)) .t0{display:none}.R:has([name=k]:checked):not(:has(#k0:checked)):not(:has(#v1:checked,#v2:checked,#v3:checked,#v4:checked,#v5:checked,#v6:checked)) .t0b{display:block;color:#e4e793;box-shadow:inset 0 -4px 0 #dfe55a}'
    away = ','.join(f'#v{i}:checked' for i in range(1, 7))
    css2 += f'.R:not(:has({away})):not(:has([name=k]:not(#k0):checked)) .list,.R:has(#v1:checked) .upg,.R:has(#v2:checked) .sm2{{display:flex}}'
    for n in names_: css2 += f'.R:not(:has({away})):has(#k{PETS[n]["id"]}:checked) .o{PETS[n]["id"]}{{display:flex}}'
    for i in ISL: css2 += pick('i', i, 1, f'label[for=i{i}]') + lit + pick('i', i, 1, f'.il{i}') + '{display:flex}'
    for k in range(4):
        css2 += f'.R:has(#v{3 + k}:checked) .sl{k}{{display:flex}}.R:has(#v{3 + k}:checked) .gs{k} b{{text-decoration:underline;text-underline-offset:4px}}'
        d = SLOTS[k][0]; d = PETS[d]['id'] if d else 0
        for m in [0] + [PETS[n]['id'] for n in OWN]:
            css2 += pick(f'l{k}', f'_{m}', f'_{d}', f'.gs{k} .g{m}') + '{display:block}'
            if m:
                css2 += pick(f'l{k}', f'_{m}', f'_{d}', f'.sl{k} .c{m}') + '{background:var(--raised);box-shadow:inset 0 0 0 2px var(--onLine)}'
                css2 += ','.join(pick(f'l{k}', f'_{m}', f'_{d}', f'.sl{o} .c{m}') for o in range(4) if o != k) + '{pointer-events:none;opacity:.55}'
                css2 += ','.join(pick(f'l{k}', f'_{m}', f'_{d}', f'.sl{o} .c{m} .in{k}') for o in range(4)) + '{display:block}'
    for i in range(4): css2 += pick('g', i, 0, f'label[for=g{i}]') + lit + pick('g', i, 0, f'.g{i}.am') + '{display:flex}'
    for i in range(3): css2 += pick('a', i, 1, f'label[for=a{i}]') + lit + pick('a', i, 1, f'.a{i}') + '{display:block}'
    for i in range(5): css2 += pick('b', i, 0, f'label[for=b{i}]') + lit + pick('b', i, 0, f'.b{i}') + '{display:block}' + pick('b', i, 0, f'.ns .u{i}') + '{display:block}'
    grp = [('v', range(7)), ('k', [0] + [PETS[n]['id'] for n in names_]), ('i', ISL), ('g', range(4)), ('a', range(3)), ('b', range(5))] + [(f'l{k}', ['_0'] + [f'_{PETS[n]["id"]}' for n in OWN]) for k in range(4)]
    ins = ''.join(f'<input type="radio" class="hid" name="{g}" id="{g}{i}">' for g, r in grp for i in r) + '<input type="checkbox" class="hid" id="go">'
    # list, one per island
    lists = ''
    for i in ISL:
        sc, tr = IT[i]; bands = ''; rows_ = 0
        for t, _ in TIERS:
            c = [sorted([n for n in tr if tr[n] == t and n not in EVENT and PETS[n]['type'] == ty[0]], key=lambda n: -sc[n]) for ty in TYPES]
            if not any(c): continue
            m = max(map(len, c)); rows_ += m
            bands += f'<div class="band" style="--n:{m};--c:var(--t{t})"><b>{t}</b>' + ''.join('<div>' + ''.join(card(n) for n in x) + '</div>' for x in c) + '</div>'
        ev = ' '.join(f'<label for="k{PETS[n]["id"]}">{n} <i>{tr[n]}</i></label>' for n in sorted(EVENT, key=lambda n: -sc[n]))
        lt = ' '.join(f'<label for="k{PETS[n]["id"]}">{n} <i>{ISLANDS[a]}</i></label>' for n, a in LATER.items() if a > i)
        lists += (f'<div class="il il{i}"><div class="cols"><span></span>{"".join(f"<span>{t[1]}</span>" for t in TYPES)}</div>{bands}'
                  f'<div class="more"><b>From events</b>{ev}</div>' + (f'<div class="more" style="border:0;padding-top:2px"><b>Later</b>{lt}</div>' if lt else '') + '</div>')
    isl = ''.join(f'<label for="i{i}">{ISLANDS[i]}</label>' for i in ISL)
    lst = f'<div class="vw list"><div class="isl2">{isl}<span>Sorcerer, bosses</span></div>{lists}</div>'
    # one pet
    ones = ''
    for n in names_:
        p = PETS[n]; ty = [t for t in TYPES if t[0] == p['type']][0]; c0 = now(n); sh_ = SHARDS[p['quality']]
        text = p['text'] if len(p['text']) < 330 else p['text'][:p['text'].rfind('. ', 0, 330) + 1]
        rows = ''.join(f'<span>{CNAME[c]}</span><i>{("yours now" if n in OWN else "comes with it") if c == c0 else format(sh_[c] - sh_[c0], ",") + " shards"}</i>' for c in range(c0, 6) if COL[c] in RES[n])
        s = B['model']['curve'][p['quality']]['70']
        stats = ''.join(f'<span>{l}<b>{s[k]:,}</b></span>' for l, k in (('Attack', 'Attack'), ('HP', 'MaxHp'), ('Defence', 'Defence'), ('Speed', 'Speed')))
        it = ''.join(f'<span><b>{IT[i][1].get(n, "–")}</b>{ISLANDS[i]}</span>' for i in ISL)
        src = f'Summon shop, 60 Summon Crystals, from {ISLANDS[LATER[n]]} {ASSUMED}' if n in LATER else source(p)
        ones += (f'<div class="vw one o{p["id"]}"><label class="back" for="k0">‹ All pets</label><div class="hero"><i class="pq" style="--qc:{QC_[p["quality"]]};width:132px;height:132px;border-radius:14px"><img src="{pic(n)}" alt="" style="width:108px;height:108px"></i><div><h2>{n}</h2><p>{p["quality"]} · {ty[1]} · eats {ty[2]}</p></div></div>'
                 f'<div class="sec"><h3>{esc(p["skill"])}</h3><p class="bodyt">{esc(text)}</p></div>'
                 f'<div class="sec"><h3>Tier on each island</h3><div class="itr">{it}</div></div>'
                 f'<div class="sec two"><div><h3>Skill colour</h3><div class="kv">{rows}</div></div><div><h3>{"More shards" if n in OWN else "Where to get it"}</h3><p>{src}</p></div></div>'
                 f'<div class="sec" style="margin-top:auto;padding-bottom:0"><div class="st4">{stats}</div><p>At level 70. Every {p["quality"]} pet has the same.</p></div></div>')
    # choosing a slot
    slots = ''
    say = ['Fights with its skill and all of its stats. This is the pet that matters most.'] + ['Gives half its stats. Its skill does nothing here, so any pet of the same rarity does equally well.'] * 3
    say[3] += ' Opens at level 100, but you can plan it now.'
    RK = {'Mythic': 0, 'Legendary': 1, 'Epic': 2}
    for k in range(4):
        o = MINE if k == 0 else sorted(MINE, key=lambda n: RK[PETS[n]['quality']])
        cs = ''.join(card(n, f'l{k}_', '<em class="in%d">%s</em>' % (k, 'chosen') + ''.join(f'<em class="in{x}">in slot {x + 1}</em>' for x in range(4) if x != k)) for n in o)
        slots += (f'<div class="vw sl{k}"><label class="back" for="v0">‹ All pets</label><h3 style="font-size:24px;line-height:32px;margin:12px 0 4px">Slot {k + 1}</h3><p>{say[k]}</p><div class="pick">{cs}</div>'
                  f'<label class="back" for="l{k}_0" style="margin-top:16px">Leave it empty</label></div>')
    # upgrades
    def food(x):
        a = (x // 2000, x % 2000 // 400, -(-(x % 400) // 50))
        return ''.join(f'<span><img src="{trim("items/" + str(i))}" alt="{esc(item_name(i))}">{m:,}</span>' for i, m in zip((1502, 1501, 1500), a) if m)
    feed = ''.join(f'<div class="fr"><img src="{pic(n)}" alt=""><b>{n}<i>level {lv}</i></b>' + ''.join(f'<div class="am g{i}">{food(EXP[g] - EXP[lv])}</div>' for i, g in enumerate(GOALS)) + '</div>' for n, lv in LINE)
    word = {'Attack': 'Attack', 'Defence': 'Defence', 'MaxHp': 'HP', 'Speed': 'Speed'}
    apt = ''
    for ai, (n, _) in enumerate(LINE):
        p = PETS[n]; steps = INV['apt_plan'][p['type']]['Orange']; nodes = B['model']['apt_nodes'][str(p['abil'])]
        f = [t[2] for t in TYPES if t[0] == p['type']][0]
        lab = lambda k: word.get(k, 'Crit' if 'Crit' in k else 'Damage' if 'Dmg' in k else 'Block')
        say = ''.join(f'<p class="bb b{j}">{b:,} Rare {f} fills {sum(1 for x in steps if x[3] <= b)} of {len(steps)}. Go left to right.</p>' for j, b in enumerate(BUD))
        apt += f'<div class="aa a{ai}">{say}<div class="ns">' + ''.join(f'<span class="{" ".join(f"u{j}" for j, b in enumerate(BUD) if x[3] <= b)}">{lab(nodes[str(x[0])][0])}</span>' for x in steps) + '</div></div>'
    upg = (f'<div class="vw upg"><div class="split" style="grid-template-columns:1fr 1fr"><div><h3>Feeding</h3><div class="ch"><span>To level</span>{"".join(f"<label for=g{i}>{g}</label>" for i, g in enumerate(GOALS))}</div>{feed}</div>'
           f'<div><h3>Aptitude</h3><div class="ch">{"".join(f"<label for=a{i}>{n}</label>" for i, (n, _) in enumerate(LINE))}</div>'
           f'<div class="ch" style="margin-top:0">{"".join(f"<label for=b{i}>{b:,}</label>" for i, b in enumerate(BUD))}</div>{apt}</div></div></div>')
    # summon
    tk = trim('items/107')
    wins = ''.join(f'<div class="win"><i style="--bx:-{(i % 5) * 96}px;--d:{4.1 + (i * 7 % 10) * .37:.2f}s;--dl:-{i * 1.73 % 5:.2f}s"></i><u style="--o:{i * .09:.2f}s"><img src="{tk}" alt=""></u></div>' for i in range(10))
    odds = ''.join(f'<div><span>{n}</span><b>{v:g}%</b></div>' for n, v, *_ in ODDS)
    smn = (f'<div class="vw sm2"><div class="split" style="grid-template-columns:528px 1fr"><div class="go"><div class="wins">{wins}</div><label class="btn b1" for="go">Summon 10</label><label class="btn b2" for="go">Again</label><p style="margin-top:10px">Just for practice. Nothing is spent.</p></div>'
           f'<div><h3>Odds</h3><div class="od2">{odds}</div><p style="margin-top:16px">50 summons give you a {(1 - (1 - .0196) ** 50) * 100:.0f}% chance of a Legendary pet.</p></div></div></div>')
    spots = [(200, 668, 118), (78, 730, 80), (318, 730, 80), (426, 730, 80)]
    mine = ''
    for k, ((_, lv), (x, y, z)) in enumerate(zip(SLOTS, spots)):
        cs = ''.join(f'<div class="gp g{PETS[n]["id"]}"><img src="{pic(n)}" alt="" style="width:{z}px;height:{z}px"><b>{n}</b></div>' for n in OWN)
        mine += f'<label class="me gs gs{k}" for="v{3 + k}" style="left:{x}px;top:{y}px">{cs}<div class="gp g0" style="padding-top:{z - 32}px"><div class="ring">+</div><b>Slot {k + 1}</b></div><i>{"opens at level 100" if k == 3 else f"Level {lv}"}</i></label>'
    home_ = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11.5 12 4.5l8 7"/><path d="M6.5 10.5V19h11v-8.5"/></svg>'
    top = f'<nav class="tools"><div class="tl"><a class="find" href="#" aria-label="Back to the home">{home_}</a><em>Home</em></div></nav>'
    return (css() + STYLE.replace('REEL', reel()) + f'<style>{css2}</style><div class="R {theme or "lt"}" style="width:1440px;height:900px">{ins}<img class="bd" src="{backdrop2(bool(theme))}" alt="">{top}{mine}'
            f'<section class="pn"><nav class="bar2 tb3"><label class="t0" for="v0">Pets</label><label class="t0b" for="k0">Pets</label><label for="v1">Upgrades</label><label for="v2">Summon</label></nav>{lst}{ones}{slots}{upg}{smn}</section></div>')


ROWS = [('Pets', [(f'Pets_Tiers_{s}.dc.html', f'Pets · {"day" if s == "L" else "night"}', (lambda th=th: pets(th)), 1440, 900) for s, th in (('L', L), ('D', D))])]
