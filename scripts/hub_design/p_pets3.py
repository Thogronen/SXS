"""Pets, linked version: one island and one class steer everything. State lives in the board's own script (canvas runtime), so levels, lineup, backpack and the tree really work.
Data: pets_data.json (pets_data.py) + pet_bundle.json. Owned pets, levels and backpack are examples."""
from p_tree import *
from p_pets2 import LATER, EVENT, DOES, FOOD, STYLE as OLD, backdrop2
import re as _re, os, kit
from p_one import SKY_DAY, SKY_NIGHT, SPRITES
from pets_words import W, where

PD = json.load(open(os.path.join(HERE_ := os.path.dirname(os.path.abspath(__file__)), 'pets_data.json')))
PM = json.load(open(os.path.join(HERE_, 'pets_modes.json')))      # packs, Arena and events per island (pets_modes.py)
CL = [('Shushi', 'Sorcerer'), ('Xianzhe', 'Sage'), ('Huwei', 'Knight'), ('Doushi', 'Duelist')]
PS = json.load(open(os.path.join(HERE_, 'pets_stats.json')))      # stats per level and per aptitude point (pets_stats.py)
SW_ = json.load(open(os.path.join(HERE_, 'pets_swap.json')))      # what stats alone are worth per slot (pets_swap.py)
STATN = {'Attack': 'ATK', 'Defence': 'DEF', 'MaxHp': 'HP', 'Speed': 'SPD', 'DmgAddPercent': 'DMG Boost', 'CritRatePercent': 'Crit Rate', 'BlockAvoidPercent': 'Accuracy', 'DmgReducePercent': 'DMG RES', 'BlockPercent': 'Block Rate', 'CritAvoidPercent': 'Crit RES'}   # in-game names
GLY = {'Attack': 'GongJi', 'Defence': 'FangYu', 'MaxHp': 'ShengMing', 'Speed': 'SuDu'}
TK = {'Attacker': 0, 'Tank': 1, 'Assistance': 2}


def data():
    pat, trees = [], {}
    for t, pages in PD['trees'].items():
        trees[TK[t]] = {}
        for pg, d in pages.items():
            ns = []
            for n in d['order']:
                r, c, prop, nx, cost = d['nodes'][str(n)]
                if cost not in pat: pat.append(cost)
                ns.append([n, r, c, prop, nx, pat.index(cost)])
            trees[TK[t]][pg] = ns
    pets = []
    for n, p in PETS.items():
        c0 = first(n); text = p['text'] if len(p['text']) < 330 else p['text'][:p['text'].rfind('. ', 0, 330) + 1]
        pets.append(dict(id=p['id'], n=n, q=['Epic', 'Legendary', 'Mythic'].index(p['quality']), t=TK[p['type']], c0=c0, l1=W[n][0], l2=W[n][1], why=W[n][2], less=W[n][3], where=[list(w) for w in where(n, p['quality'], ISLANDS[LATER[n]] if n in LATER else '')], skill=p['skill'], text=text, late=LATER.get(n, 0), ev=int(n in EVENT)))
    ln = lambda i, c: c if int(i) else 'Fashi' if c in ('Shushi', 'Xianzhe') else 'Zhanshi'      # Verdantglade: the class you came from
    pack = lambda R: {i: {c: {str(PETS[n]['id']): [o.get(k) for k in COL] for n, o in R(i)[ln(i, c)].items() if n in PETS} for c, _ in CL} for i in PD['res'] if R(i)}
    res = [pack(lambda i: PD['res'][i]), pack(lambda i: PM[i]['packs']), None, pack(lambda i: PM[i]['arena'] if int(i) else None)]      # bosses, packs, events (= bosses, kill speed only), Arena
    PE = json.load(open(os.path.join(HERE_, 'pets_events.json')))      # each event's own fight (pets_events.py)
    evr = [pack(lambda i, k=k: PE[i]['ev'][k]) for k in ('starfrost', 'crucible', 'conquest', 'tyrant', 'invasion')]
    isl = [dict(i=i, n=ISLANDS[i], cap=B['regions'][i]['caps'][-1], cls=[B['regions'][i]['classes'][ln(i, c)] for c, _ in CL]) for i in range(0, 8)]
    base = [{i: {c: [R(i)[ln(i, c)][k] for k in ('Purple', 'Orange', 'Gold')] for c, _ in CL} for i in PD['base'] if R(i)} for R in (lambda i: PD['base'][i], lambda i: PM[i]['base']['packs'], lambda i: PM[i]['base']['events'], lambda i: PM[i]['base']['arena'] if int(i) else None)]
    swap = {i: [[[[s[:2] for s in q] for q in SW_[str(i)][k].get(ln(i, c), [])] for c, _ in CL] for k in ('boss', 'pack', 'arena')] for i in range(0, 8)}
    from p_cabinet import EVS
    return dict(evr=evr, evs=[list(e[:3]) for e in EVS], st=PS, swap=swap, size=sizes(), pets=pets, res=res, base=base, isl=isl, trees=trees, pat=pat, pages={'0': [1], **PD['pages']}, exp=EXP[:251], cl=[c for c, _ in CL], stat=STATN,
                shards=[[x if x is not None else 0 for x in SHARDS[q_]] for q_ in ('Epic', 'Legendary', 'Mythic')])


def sizes():
    """Width and height per pet so that they all look as big as Kels: same amount of picture, whatever the shape."""
    import math
    from PIL import Image
    R = {}
    for p in PETS.values():
        trim(f'companions/pets/{p["id"]}')      # makes the file for a new or redrawn Fantomon
        im = Image.open(os.path.join(SPRITES, f'trim_companions_pets_{p["id"]}.png')).convert('RGBA')
        R[p['id']] = (*im.size, sum(im.getchannel('A').histogram()[41:]))
    w, h, a = R[PETS['Kels']['id']]; t = math.sqrt(a) * 82 / max(w, h)
    return {i: [round(w * t / math.sqrt(a)), round(h * t / math.sqrt(a))] for i, (w, h, a) in R.items()}


def images():
    o = {}
    for n, p in PETS.items(): o[f'p{p["id"]}'] = pic(n)
    for i in (1500, 1501, 1502, 1530, 1531, 1532, 1540, 1541, 1542, 1550, 1551, 1552): o[f'i{i}'] = trim(f'items/{i}')
    for s in ('Attack', 'Defence', 'MaxHp', 'Speed', 'Other'): o['n' + s] = trim(f'petui/ImgActive_{s}')
    for s, g in {**GLY, 'Other': 'OtherShuXing'}.items(): o['g' + s] = trim(f'petui/ImgAbilityUpgrade_{g}')
    o['nOff'] = trim('petui/ImgUnActive'); o['rMain'] = trim('petui/ImgSign_Engage', 213); o['rSup'] = trim('petui/ImgSign_Support', 213); o['bag'] = trim('petui/ImgHonor_39709_bag')
    return ''.join(f'.{k}{{background-image:url({u})}}' for k, u in o.items()) + kit.images()


F1, F2 = "'M PLUS Rounded 1c'", "'Asap Condensed'"
NEW = """
.im{display:inline-block;background-position:50% 50%;background-size:contain;background-repeat:no-repeat;flex:none}
.pn{height:830px;display:flex;flex-direction:column}.tb3{align-items:center;flex:none}.tb3 button{font:800 16px/54px F1;color:#c4c4bf;transition:color .2s}.tb3 button:hover{color:#fff}.tb3 .on,.tb3 .on:hover{color:#e4e793;box-shadow:inset 0 -4px 0 #dfe55a}
.sc{flex:1;min-height:0;overflow-y:auto;padding:0 28px 24px;scrollbar-width:thin;scrollbar-color:var(--line) transparent}.sc p{margin:0;font:600 14.5px/1.4 F2;color:var(--muted)}.sc h3,.up h3{margin:0;font:800 17px/24px F1}
.lnk{font:700 15px/22px F2;color:var(--muted)}.lnk:hover{color:var(--ink)}
.cs{display:flex;flex-wrap:wrap;gap:4px}.cs button{font:700 13.5px/30px F1;padding:0 9px;border-radius:8px;color:var(--muted)}.cs button:hover{background:var(--chip)}.cs .on,.cs .on:hover{background:var(--pk);color:#e4e793}
.R{--dkb:#2a2a2a}.R.dk{--dkb:#d2d67f}.sc p.ink{color:var(--ink);font-size:15px}.bd.mir{left:1440px;right:auto;transform:scaleX(-1);max-width:none}.pn{width:auto;right:24px}
.sc.fl{padding:0 0 28px}.nt{padding:0 24px;margin-top:26px!important;max-width:760px}
.cal{background:currentColor;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='4' y='5.500' width='16' height='14.500' rx='2.500'/%3E%3Cpath d='M4 10.500h16M8.500 3v4M15.500 3v4'/%3E%3C/svg%3E") 50% 50%/contain no-repeat}
.sc.pg{padding:16px 28px 28px}.p1{display:grid;grid-template-columns:232px 1fr;gap:30px;margin-top:12px}.p1 h2{margin:0 0 2px;font:900 26px/32px F1;display:flex;align-items:center;gap:8px}.p1 h2 .im{width:22px;height:22px}.pc p{margin-top:9px;text-align:center}.p1 p.ink{max-width:640px;margin-top:3px}
.pc .kn{display:none}.pc .kr,.pc .kz{margin-top:4px}.wh{display:flex;gap:11px;margin-top:9px;align-items:flex-start}.wh .im{width:28px;height:28px;margin-top:3px}.wh .cal{width:22px;height:22px;margin:3px}.wh b{font:600 15.5px/20px F2}
.p2{display:grid;grid-template-columns:1fr 1fr;gap:36px;margin-top:22px;padding:20px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.p2 p{margin-top:4px}.p3{padding-top:20px}.th{display:flex;align-items:center;justify-content:space-between}.cc button{display:flex;align-items:center;gap:6px}.cc .im{width:19px;height:19px}
.tg{display:grid;grid-template-columns:70px repeat(8,1fr);gap:4px;margin-top:14px;font:500 13px/16px F2;color:var(--muted)}.tg>span{text-align:center;white-space:nowrap}.tg>span.on{color:var(--ink);font-weight:700}.tg .im{display:block;width:32px;height:32px;margin:0 auto 5px}
.tg.r{margin-top:4px}.tg.r b{font:600 14.5px/36px F2;color:var(--ink)}.tg.r button{height:36px;border-radius:8px;background:var(--kcard);font:700 15px/36px F1;color:var(--ink);transition:background-color .2s}.tg.r button:hover{background:var(--seg)}.tg.r .on,.tg.r .on:hover{background:var(--sel2);color:var(--seli)}.tg.r .na{background:transparent;color:var(--muted);font-weight:500}
.ups{flex:1;min-height:0;overflow-y:auto;scrollbar-width:thin;scrollbar-color:var(--line) transparent;display:flex;flex-direction:column}.ups .up{flex:none;margin:0;border:0;padding-bottom:20px}
.up{flex:1;min-height:0;display:grid;grid-template-columns:424px 1fr;margin-top:14px;border-top:1px solid var(--line)}.up>*{padding:16px 24px 0 28px;min-width:0}.up>*+*{border-left:1px solid var(--line);padding:16px 20px 0}
.sp{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}.sp button{border-radius:11px;padding:6px 2px 7px;text-align:center;color:var(--muted);transition:background-color .2s}.sp button:hover{background:var(--chip)}.sp .im{display:block;margin:0 auto 2px;width:46px;height:46px}.sp b{display:block;font:800 12.5px/17px F1}.sp i{display:block;font:600 12.5px/15px F2;font-style:normal}.sp .on,.sp .on:hover{background:var(--pk);color:#e4e793}
.bl{border-top:1px solid var(--line);margin-top:12px;padding-top:12px}.bl p{margin:0;font:600 14px/19px F2;color:var(--muted)}
.lv{display:flex;align-items:center;gap:8px;margin:4px 0 6px}.lv>span{font:600 15px/34px F2;color:var(--muted)}.lv>b{font:900 22px/34px F1}.lv svg{color:var(--muted)}
.nf{width:52px;height:34px;border:0;outline:0;border-radius:8px;background:var(--raised);box-shadow:inset 0 0 0 1.5px var(--line);text-align:center;font:900 18px/34px F1;color:var(--ink);padding:0}.nf:focus{box-shadow:inset 0 0 0 2px var(--onLine)}.nf.s{width:34px;height:26px;font-size:13.5px;border-radius:7px}
.stp{width:26px;height:26px;border-radius:7px;font:800 17px/24px F1;color:var(--muted)}.up h3{white-space:nowrap}.stp:hover{background:var(--chip);color:var(--ink)}
.or{display:flex;align-items:center;gap:7px;margin-top:6px;font:600 14px/28px F2;color:var(--muted)}.or .im{width:26px;height:26px}.or b{font:800 15px/28px F1;color:var(--ink);margin-right:3px}
.sr{display:grid;grid-template-columns:20px 32px 1fr auto;gap:8px;align-items:center;height:41px;border-top:1px solid var(--line);font:700 14.5px/20px F2}.sr:first-of-type{border:0}.sr>b{font:800 14px/20px F1;text-align:right;color:var(--muted)}.sr .nd{position:relative;width:32px;height:32px}.sr .nme{display:flex;align-items:center;gap:5px;white-space:nowrap}.sr .nme span{color:var(--muted);font-weight:600}
.ct{display:flex;align-items:center;gap:4px;font:800 13.5px/20px F1}.ct .im{width:22px;height:22px}.ct .im+span{margin-right:5px}.ct .short{color:var(--bad)}
.tr{position:relative;width:392px;height:564px;margin:6px auto 0}.nd{display:block}.nd .im{position:absolute;inset:0;width:100%;height:100%}.nd .im+.im{inset:21%;width:58%;height:58%}.nd.off .im+.im{filter:brightness(.45)}.dk .nd.off .im:first-child{filter:brightness(.62)}
.tr .nd{position:absolute;width:38px;height:38px;translate:-50% -50%;transition:scale .15s}.tr .nd:hover{scale:1.1}.tr .nd em{position:absolute;right:-7px;top:-5px;min-width:18px;height:18px;border-radius:9px;background:var(--pk);color:#f2f2ea;font:800 11px/18px F1;font-style:normal;text-align:center;padding:0 3px}.tr .nd.nx:before{content:'';position:absolute;inset:-4px;border-radius:50%;box-shadow:0 0 0 3px var(--onLine)}.tr .nd.nx em{color:#e4e793}
.tr .ln{position:absolute;height:4px;border-radius:2px;background:var(--ln);transform-origin:0 50%;margin-top:-2px}.tr .ln.f{background:var(--dkb)}.R{--ln:#cfcfc8}.R.dk{--ln:#3b423c}
.me2{position:absolute;bottom:96px;width:98px;translate:-50% 0;text-align:center;color:#fff;text-shadow:0 0 3px rgba(20,26,34,.95),0 1px 2px rgba(20,26,34,.9),0 0 9px rgba(20,26,34,.6)}.me2>button{display:block;margin:0 auto 20px;color:inherit;position:relative}.me2>button .im{display:block;margin:0 auto;width:66px;height:66px;background-position:50% 100%;filter:drop-shadow(0 4px 3px rgba(20,26,34,.35));transition:filter .2s;position:relative;z-index:1}.me2.mn>button .im{width:98px;height:98px}.me2>button:hover .im{filter:drop-shadow(0 4px 3px rgba(20,26,34,.35)) brightness(1.12)}.me2 small{display:block;font:600 13px/16px F2}.me2 b{display:block;font:800 14px/19px F1;white-space:nowrap}.me2.pkd b{text-decoration:underline;text-underline-offset:4px}
.me2 .ll{display:flex;justify-content:center;align-items:center;margin:6px auto 0;width:88px;height:40px;border-radius:9px;background:rgba(24,28,32,.78);text-shadow:none}.me2 .ll button{width:24px;height:40px;font:700 17px/38px F1;color:#e4e793;flex:none}.me2 .ll button:hover{color:#fff}.me2 .ll label{flex:1;min-width:0;font:600 11.5px/13px F2;color:#c9ccc4}.me2 .ll input{display:block;width:100%;height:20px;border:0;outline:0;background:none;color:#fff;font:800 15px/20px F1;text-align:center;padding:0;border-radius:4px}.me2 .ll input:focus{box-shadow:0 0 0 2px #e4e793}
.pl{position:absolute;left:50%;translate:-50% 0;bottom:-9px;width:86px;height:22px;border-radius:50%;background:#b9b4a6;box-shadow:0 6px 0 #857f72,0 7px 0 1px #5f5a50,0 12px 8px rgba(20,26,34,.35)}.mn .pl{width:106px;height:27px}.dk .pl{background:#6d6f86;box-shadow:0 6px 0 #494b62,0 7px 0 1px #33344a,0 12px 8px rgba(0,0,0,.45)}
.rb{position:absolute;left:50%;translate:-50% 0;z-index:3;width:92px;height:33px;font:900 14px/32px F1;color:#fff;text-shadow:0 1px 2px rgba(80,20,0,.7);padding-right:14px}
.bst{position:absolute;left:250px;top:852px;translate:-50% 0;font:800 14px/34px F1;padding:0 16px;border-radius:10px;background:#2a2a2a;color:#e4e793;box-shadow:0 3px 10px rgba(0,0,0,.3);white-space:nowrap}.bst:hover{background:#3a3a38}
.bgb{position:absolute;left:20px;top:78px;width:44px;height:44px;border-radius:50%;background:var(--dc2);box-shadow:0 2px 8px rgba(0,0,0,.25);display:flex;align-items:center;justify-content:center}.bgb .im{width:31px;height:31px}.bgb:hover,.bgb.on{filter:brightness(1.08)}.R{--dc2:#fafaf7}.R.dk{--dc2:#1d211e}
.bp{position:absolute;left:76px;top:78px;width:404px;background:var(--panel);border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35);padding:16px 20px 18px;z-index:5}.bp h3{margin:0 0 10px;font:800 17px/24px F1}.bp p{margin:0 0 8px;font:600 14px/19px F2;color:var(--muted)}.bp .x{position:absolute;right:14px;top:14px}
.bp .rw{display:grid;grid-template-columns:54px repeat(3,auto);justify-content:space-between;gap:0;align-items:center;border-top:1px solid var(--line);padding:9px 0;font:700 14px/18px F2}.bp .rw label{display:flex;align-items:center;gap:6px}.bp .rw .im{width:30px;height:30px}.bp .rw input{width:50px;font-size:14px;height:30px}
.R.tr1{height:100vh!important;min-height:900px!important;background:SKY}.tr1 .bd{inset:auto;left:0;bottom:0}.tr1 .bd.mir{left:1440px}.tr1 .bd.m3{left:2880px}.tr1 .pn{height:calc(100% - 70px)}
.tr1 .me2{width:130px}.tr1 .me2 .pt{margin-bottom:19px}.f0{left:199px;bottom:22px;z-index:3}.f1{left:67px;bottom:122px}.f2{left:332px;bottom:22px;z-index:2}.f3{left:426px;bottom:122px}
.tr1 .me2>.pt .im{width:78px;height:78px}.tr1 .f0>.pt .im{width:114px;height:114px}.tr1 .f0 .pl{width:132px;height:32px}.tr1 .f0 b{font-size:17px;line-height:22px}
.lvt{display:flex!important;align-items:center;justify-content:center;gap:4px;margin:0 auto!important;font:600 14px/20px F2;height:34px;align-items:flex-start!important;color:#fff;text-shadow:inherit;padding:0 8px;white-space:nowrap}.lvt svg{margin-top:4px;opacity:.75}.lvt:hover{color:#eef0a8}.lvt:hover svg{opacity:1}
.lve{display:flex;align-items:center;justify-content:center;gap:4px;height:34px;text-shadow:none}.lve button{width:30px;height:30px;border-radius:50%;background:var(--dc2);color:var(--ink);font:700 19px/28px F1;box-shadow:0 2px 6px rgba(0,0,0,.3);touch-action:none;user-select:none}.lve button:active{scale:.92}.lve input{width:46px;height:28px;border:0;outline:0;background:none;color:#fff;font:800 18px/28px F1;text-align:center;padding:0;border-radius:6px;text-shadow:0 0 3px rgba(20,26,34,.95),0 1px 3px rgba(20,26,34,.9)}.lve input:focus{box-shadow:0 0 0 2px #e4e793}
.tr1 .bst{left:290px;top:26px}
.eh{margin-left:auto;font:500 15px/54px F2;color:#c4c4bf}.eh+.tbtn{margin-left:16px}.ebt{width:178px;justify-content:center}
.pc .sst{margin-top:10px!important;text-align:left!important}.pc .sst b{color:var(--ink);font-weight:700}.pbt{display:block;width:100%;margin-top:9px;font:600 15px/34px F2;border-radius:8px;background:var(--pk);color:#e4e793;text-align:center}.pbt:hover{filter:brightness(1.25)}.pbt.q{background:var(--chip);color:var(--ink)}
.mb{display:grid;grid-template-columns:1fr auto;gap:4px 24px;align-items:center;margin-top:22px;padding:15px 18px 16px;border-radius:11px;background:var(--kcard);box-shadow:var(--ksh)}.mb .fxx{display:flex;flex-wrap:wrap;gap:5px 22px;margin-top:4px;font:600 15.5px/22px F2}.mb .fxx span{display:flex;align-items:center;gap:6px}.mb .pbt{width:auto;margin:0;padding:0 18px;white-space:nowrap}
.tg.r button{display:flex;align-items:center;justify-content:center;gap:4px}.tg.r button .cv{width:12px!important;height:12px!important;margin:0!important;display:inline-block}.tg.r .on .cv{color:#8fe0a8}.tg.r .on .cv.lo{color:#ff9c90}
.rk{display:grid;grid-template-columns:repeat(6,1fr);gap:8px;margin-top:11px}.rk button{border-radius:9px;background:var(--kcard);padding:8px 4px 9px;text-align:center;color:var(--ink);min-width:0;transition:background-color .2s}.rk button:hover{background:var(--seg)}.rk .im{display:block;width:54px;height:46px;margin:0 auto 4px}.rk b{display:block;font:700 13px/17px F1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.rk i.rkt{display:block;font:500 13px/16px F2;font-style:normal;color:var(--muted);white-space:nowrap}.rk .on,.rk .on:hover{background:var(--sel2);color:var(--seli)}.rk .on i.rkt{color:var(--sels)}
.isr{display:flex;justify-content:space-between;padding:12px 20px 2px;background:var(--flt)}.isr button{display:flex;align-items:center;gap:7px;padding:0 11px 0 6px;height:40px;border-radius:9px;font:600 14px/18px F2;color:var(--lk);white-space:nowrap;transition:background-color .2s}.isr .im{width:28px;height:28px}.isr button:hover{background:var(--seg)}.isr .on,.isr .on:hover{background:var(--sel2);color:var(--seli)}
.pst{display:flex;gap:2px;overflow-x:auto;scrollbar-width:thin;scrollbar-color:var(--line) transparent;flex:none;padding:7px 20px 9px;background:var(--flt);border-bottom:1px solid var(--line)}.pst button{flex:1 0 41px;max-width:58px;height:46px;border-radius:9px;display:flex;align-items:center;justify-content:center;transition:background-color .2s}.pst .im{width:36px;height:36px}.pst button:hover{background:var(--seg)}.pst .on,.pst .on:hover{background:var(--sel2)}.pst .no .im{filter:grayscale(1);opacity:.45}.pst .on .im{filter:none!important;opacity:1!important}.pst .gp{margin-left:13px;position:relative}.pst .gp:before{content:"";position:absolute;left:-8px;top:9px;bottom:9px;width:1px;background:var(--line)}
.ups .up{grid-template-columns:minmax(0,1fr) 436px}.ups .up{padding-bottom:8px!important}.ups .up>*{padding-top:12px}.ups .tr{height:528px;margin-top:0}.ups .up>*{position:relative}.uh{display:flex;align-items:center;gap:10px}.uh h2{margin:0;font:900 22px/28px F1}.uh .im{width:20px;height:20px}.uh .lnk{margin-left:auto}
.bl.w{margin-top:9px;padding-top:9px}.bl .lv{margin:8px 0}.bl .hd{display:flex;align-items:center;justify-content:space-between;gap:10px}.bl .hd .sw button{font-size:13.5px;line-height:25px;padding:0 9px}
.sg{display:grid;grid-template-columns:1fr 84px 84px 84px;font:600 14.5px/24px F2}.sg{border-top:1px solid var(--line)}.sg:has(.h){border:0;margin-top:7px}.sg span{color:var(--muted)}.sg b{font:800 14.5px/24px F1;text-align:right}.sg .h{font:500 13px/20px F2;color:var(--muted);text-align:right}.sg>*{padding-right:10px}.sg>:first-child{padding:0}.sg b{color:var(--muted)}.sg .me3{background:var(--kcard);color:var(--ink)}.sg .h.me3{border-radius:8px 8px 0 0;font-weight:700}.sg:last-of-type .me3{border-radius:0 0 8px 8px}
.pt1{display:grid;grid-template-columns:44px 1fr auto;gap:0 12px;align-items:center;margin-top:9px}.pt1 .nd{position:relative;width:44px;height:44px}.pt1 b{font:800 15.5px/20px F1}.pt1 .stp{width:32px;height:32px;border-radius:50%;background:var(--chip);color:var(--ink);line-height:30px;touch-action:none;user-select:none}.pt1 .r{display:flex;align-items:center;gap:6px}
.bl .cst{display:flex;align-items:center;justify-content:space-between;margin-top:9px;font:600 14.5px/24px F2;color:var(--muted)}.bl .cst .ct{color:var(--ink)}
.ua{margin-left:auto;display:flex;gap:12px;white-space:nowrap}.ua .lnk{margin:0!important}
.trb{position:relative;display:flex;align-items:flex-end;gap:14px;margin-top:8px}.pgv{display:flex;flex-direction:column;gap:7px;flex:none;padding-bottom:20px}.pgv button{position:relative;width:42px;height:42px;border-radius:10px;background:var(--kcard);font:800 15px/42px F1;color:var(--ink);padding:0;text-align:center;transition:background-color .2s}.pgv button:hover{background:var(--seg)}.pgv .lk{background:transparent;box-shadow:inset 0 0 0 1.5px var(--line)}.pgv .on,.pgv .on:hover{background:var(--pk);color:#e4e793;box-shadow:none}.pgv .lck{position:absolute;inset:0;margin:auto}
.trv{flex:1;min-width:0;height:572px;overflow-x:hidden;overflow-y:auto;overscroll-behavior:contain;scrollbar-width:thin;scrollbar-color:var(--line) transparent;-webkit-mask:linear-gradient(transparent,#000 22px,#000 calc(100% - 22px),transparent);mask:linear-gradient(transparent,#000 22px,#000 calc(100% - 22px),transparent)}.ups .trv .tr{width:312px;margin:0 auto}.trv .tr .nd{width:38px;height:38px;touch-action:pan-y}.trv .tr .ln{margin:0;border-radius:2px}
.lck{display:none!important;width:14px;height:14px}.lk .lck,.lkd .lck,.gte .lck{display:inline-block!important}.on .lck{background:#e4e793}.gte{display:flex;align-items:center;gap:6px;margin:7px 0 0;font:600 14px/20px F2;color:var(--muted)}
.lck{background:var(--muted);-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M7.500 11V8a4.500 4.500 0 0 1 9 0v3' fill='none' stroke='%23000' stroke-width='2.600'/%3E%3Crect x='4.500' y='10.500' width='15' height='11' rx='2.500'/%3E%3C/svg%3E") 50% 50%/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M7.500 11V8a4.500 4.500 0 0 1 9 0v3' fill='none' stroke='%23000' stroke-width='2.600'/%3E%3Crect x='4.500' y='10.500' width='15' height='11' rx='2.500'/%3E%3C/svg%3E") 50% 50%/contain no-repeat}
.lkd{position:absolute;z-index:3;left:50%;top:52%;translate:-50% 0;background:var(--panel);border-radius:12px;box-shadow:0 6px 24px rgba(0,0,0,.28);padding:16px 20px 18px;text-align:center;width:236px}.lkd .lck{width:26px;height:26px;background:var(--ink)}.lkd b{display:block;margin-top:5px;font:800 15.5px/21px F1}.tr.lk{opacity:.38;pointer-events:none}
.uhi{white-space:nowrap;letter-spacing:-.1px;font:500 13.5px/24px F2;color:var(--muted)}
.sof{margin:6px 0 0!important;font:600 14px/19px F2;color:var(--muted)}.sof b{color:var(--ink);font-weight:700}
.tr .nd{touch-action:none;user-select:none}.tr .nd .rg{position:absolute;inset:-4px;border-radius:50%;background:conic-gradient(var(--up) var(--a),transparent 0);-webkit-mask:radial-gradient(closest-side,transparent 84%,#000 86%);mask:radial-gradient(closest-side,transparent 84%,#000 86%)}.tr .nd.pkn:after{content:"";position:absolute;inset:-7px;border-radius:50%;border:2px solid var(--ink)}.tr .nd.nx:before{display:none}
.me2 small{font:600 13px/15px F2}.me2 small:empty{display:none}
.pgv button span,.sg b span,.sg .h span{font:inherit!important;color:inherit!important}
.sm2{display:block!important;flex:1;padding:24px 28px}.btn{background:var(--pk);color:#e4e793}
.kc{position:absolute;inset:0;width:100%;height:100%;display:block;background:#5b5470}
.smn .me2,.smn .bst,.smn .pn,.smn .tools,.smn .bgb{display:none!important}
.sbk,.hbt{position:absolute;top:24px;height:44px;border-radius:22px;padding:0 20px;background:rgba(32,32,34,.86);color:#f2f2ea;font:800 15px/44px F1;box-shadow:0 3px 12px rgba(10,14,30,.3);transition:opacity .2s,background-color .2s}.sbk{left:24px;display:flex;align-items:center;gap:7px;padding-left:14px}.hbt{right:24px}.sbk:hover,.hbt:hover{background:#3a3a38}.sbk.off{opacity:0;pointer-events:none}.hbt.wait{cursor:default}.hbt.hop1{animation:hopa .5s}.hbt.hop2{animation:hopb .5s}@keyframes hopa{35%{scale:1.13;background:#e4e793;color:#2a2a2a}}@keyframes hopb{35%{scale:1.13;background:#e4e793;color:#2a2a2a}}
.hsc{position:absolute;inset:0;z-index:20;background:rgba(14,16,28,.5);display:grid;place-items:center}.hwl{width:760px;background:var(--panel);border-radius:18px;padding:22px 28px 20px;box-shadow:0 18px 50px rgba(10,12,28,.45)}.hh{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px}.hh h2{margin:0;font:900 22px/30px F1}
.hr{display:grid;grid-template-columns:176px minmax(0,1fr) 64px 58px;align-items:center;border-top:1px solid var(--line);min-height:66px;font:600 15.5px/20px F2}.hr>b{font:700 15.5px/20px F2}.hr>span{text-align:right;color:var(--muted)}.hr>strong{text-align:right;font:800 17px/20px F1;color:var(--muted)}.hr>strong.hv{color:var(--ink)}.hd0{border:0;min-height:24px;font-size:13.5px}.hd0>span:first-child{text-align:left}
.hs{display:flex;gap:10px}.hi u{position:absolute;left:50%;top:50px;height:12px;border-radius:6px;background-color:#22242e;transform:translateX(-50%)}.hi u:not([style*=width]){display:none}.hs:has(u[style*=width]){padding-bottom:18px}.hi{position:relative;width:46px;height:46px}.hi i{display:block;width:46px;height:46px;border-radius:50%;background-image:url("FXS");background-size:SHTpx auto;filter:grayscale(1);opacity:.32}.hi.hv i{filter:none;opacity:1}.hi em{position:absolute;right:-5px;bottom:-3px;padding:0 5px;border-radius:8px;background:#2a2a2a;color:#f4f4f0;font:800 11.5px/16px F1;font-style:normal}.hi em:empty,.hi em:has(span:empty){display:none}.hi em span{font:inherit;color:inherit}
.hf{display:flex;justify-content:space-between;align-items:center;gap:24px;border-top:1px solid var(--line);padding-top:14px}.hf p{margin:0;font:500 14px/20px F2;color:var(--muted)}.hf .again{flex:none;height:36px;padding:0 18px;border-radius:10px;background:var(--pk);color:#e4e793;font:800 14.5px/36px F1;transition:background-color .2s}.hf .again:hover{background:#48504a}
.stp,.pt1 .stp{display:inline-flex;align-items:center;justify-content:center;gap:0;padding:0;width:32px;height:32px;flex:none;border-radius:50%;background:var(--chip);color:var(--ink);line-height:0;touch-action:none;user-select:none}.stp:hover{background:var(--seg)}.lve button{display:flex;align-items:center;justify-content:center;padding:0;flex:none}.stp svg,.lve button svg{width:15px;height:15px;flex:none;color:inherit}
.pgv .ok{background:color-mix(in srgb,var(--up) 30%,var(--panel))}.pgv .ok:hover{background:color-mix(in srgb,var(--up) 40%,var(--panel))}.pgv .ok.on,.pgv .ok.on:hover{background:var(--pk);box-shadow:inset 0 0 0 3px var(--up)}
.sumb{position:absolute;left:0;right:0;bottom:28px;text-align:center;transition:opacity .15s;pointer-events:none}.sumb>div{display:flex;justify-content:center;gap:14px}.sumb .btn{pointer-events:auto;width:176px;padding:0;white-space:nowrap;background:#2a2a2a;box-shadow:0 4px 14px rgba(10,14,30,.4)}.sumb .btn:hover{background:#3a3a38}.sumb .btn:active{translate:0 1px}.sumb .s1{background:#f4f4f0;color:#2a2a2a}.sumb .s1:hover{background:#fff}.dk .sumb .btn:not(.s1){background:#3b423c}.dk .sumb .btn:not(.s1):hover{background:#48504a}.sumb.off{opacity:0}.sumb.off .btn{pointer-events:none}
""".replace('F1', F1).replace('F2', F2)

SW = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 4 9 15"/><path d="M20 4h-4.5M20 4v4.5"/><path d="M5.5 12.5 11.500 18.500"/><path d="M8.500 15.500 4.500 19.500"/></svg>'
HT = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"><path d="M12 20S4 14.800 4 9.200A4.200 4.200 0 0 1 12 7.300 4.200 4.200 0 0 1 20 9.200C20 14.800 12 20 12 20Z"/></svg>'
AR = '<svg width="20" height="14" viewBox="0 0 20 14" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M2 7h15M12 2l5 5-5 5"/></svg>'


# the page picker the user chose: pages climb the side, first page at the bottom
PICK = '<div class="pgv"><sc-for list="{{u.up10}}" as="p"><button class="{{p.cls}}" onClick="{{p.go}}" title="{{p.tip}}" aria-label="{{p.tip}}">{{p.n}}<i class="im lck"></i></button></sc-for></div>'


def topbar():
    """The same bar as on Relics (bar.py). Imported here, because those files need this one."""
    from bar import bar, BASE, LINE, RATED, each, when
    from p_onebar import CSS as BCSS, EVL
    from p_cabinet import DOWN
    mine = '<button class="{{mineCls}}" onClick="{{flipMine}}" aria-pressed="{{minePr}}"><i></i>Owned only</button><button class="{{edCls}}" onClick="{{goEd}}">{{edN}}</button>'
    hint = when('edit', '<span class="veh">Tap a rank on a card. Levels are under your pets.</span>')
    row = when('rated', LINE + '<div class="vtk">' + each('fts', 'x', '<button class="{{x.cls}}" onClick="{{x.go}}" title="{{x.tip}}">{{x.n}}</button>') + '<div class="vwr"><button class="{{evCls}}" onClick="{{goF}}"><b>{{evN}}</b>' + DOWN + '</button>' + when('mF', '<div class="vmn vmf">' + EVL + '</div>') + '</div></div>' + RATED)
    return '<div class="ptb">' + bar(mine, row, hint, 'bcls') + '</div>', (BASE + BCSS + PBAR).replace('.kr ', '.ptb ').replace('F1', F1).replace('F2', F2)


PBAR = """
.ptb .vtk .ev2 svg{margin-left:5px;vertical-align:-1px}
.ptb{position:absolute;left:40px;right:40px;top:22px;z-index:8}.smn .ptb{display:none}
.veh{margin-left:22px;font:600 15px/22px F2;color:#c4c4bf;white-space:nowrap}
.R .pn{right:40px;overflow:hidden}.tr1 .pn{top:170px;height:calc(100% - 200px)}.tr1 .bst{top:178px}.R .sc.fl .kg{grid-template-columns:repeat(4,1fr)}.uhv{display:flex;align-items:center;gap:4px;font:600 14px/30px F2;color:var(--muted)}.uhv .im{width:26px;height:26px;margin-left:5px}.uhv .nf{width:48px;height:28px;font-size:14px}.ups .trv{height:546px}
"""


def body(theme):
    smn = ('<sc-if value="{{isSummon}}"><button class="{{sback}}" onClick="{{go0}}"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>Pets</button><button class="{{hbtn}}" onClick="{{openHaul}}">Results</button>'
           '<div class="{{sumb}}"><div><button class="btn s1" onClick="{{one}}">Summon 1</button><button class="btn" onClick="{{ten}}">Summon 10</button><button class="btn" onClick="{{hundred}}">Summon 100</button></div></div></sc-if>'
           '<sc-if value="{{haul}}"><div class="hsc" onClick="{{shutHaul}}"><section class="hwl" role="dialog" aria-label="Results" onClick="{{stay}}"><div class="hh"><h2>{{haulH}}</h2><button class="lnk" onClick="{{shutHaul}}">Close</button></div><div class="hr hd0"><span>Prize</span><span></span><span>Odds</span><span>Times</span></div>'
           '<sc-for list="{{odds}}" as="o"><div class="hr"><b>{{o.n}}</b><div class="hs"><sc-for list="{{o.items}}" as="t"><span class="{{t.cls}}" title="{{t.t}}"><i style="{{t.bg}}"></i><em>{{t.g}}</em><u style="{{t.dt}}"></u></span></sc-for></div><span>{{o.v}}</span><strong class="{{o.cls}}">{{o.g}}</strong></div></sc-for>'
           f'<div class="hf"><p>50 summons give you a {(1 - (1 - .0196) ** 50) * 100:.0f}% chance of a Legendary pet.</p><sc-if value="{{{{hasGot}}}}"><button class="again" onClick="{{{{again}}}}">Start over</button></sc-if></div></section></div></sc-if>')
    home_ = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11.5 12 4.5l8 7"></path><path d="M6.5 10.5V19h11v-8.5"></path></svg>'
    t = open(os.path.join(HERE_, 'pets3.tpl.html'), encoding='utf-8').read()
    for k, v in {'@THEME': theme or 'lt', '@BG': backdrop2(bool(theme)), '@HOME': home_, '@SMN': smn, '@SW': SW, '@HT': HT, '@AR': AR, '@PICK': PICK, '@CARD_C': kit.card('c'), '@CARD_O': kit.card('o'), '@CARD_D': kit.card('d.c'), '@BAR': topbar()[0]}.items(): t = t.replace(k, v)
    return t


def ev_images():
    from p_cabinet import EVS
    return ''.join(f'.em{i}{{background-image:url({trim("monsters/" + str(e[3]))})}}' for i, e in enumerate(EVS))


def pets3(theme):
    st = OLD.replace('REEL', '')
    return css() + st + f'<style>{kit.CSS}{NEW.replace('FXS', url('summon_fx.webp')).replace('SHT', f'{1024 * 46 / 120:.2f}').replace('SKY', '#%02x%02x%02x' % (SKY_NIGHT if theme else SKY_DAY)[0])}{images()}{ev_images()}{topbar()[1]}</style>' + body(theme) + '<!--SCRIPT-->' + script(theme)


PZ = {25: 'Summon Crystal', 1530: 'Fresh Essence', 1531: 'Focus Essence', 1540: 'Magic Wool', 1541: 'Bronze Wool', 1550: 'Brown Egg', 1551: 'Bronze Egg'}
for _i, _n in {0: 'Falko', 1: 'Boaro', 2: 'Mandragora', 3: 'Zeioletus', 4: 'Terragon', 5: 'Sylvaerie', 7: 'Armopi', 8: 'Herbote'}.items(): PZ[1600 + _i] = _n; PZ[1700 + _i] = _n + ' Shard'


def kick():
    j = json.load(open(os.path.join(HERE_, 'summon.json'))); j['url'] = {'scene': url('summon_scene.jpg'), 'hero': url('summon_hero.webp'), 'fxs': url('summon_fx.webp')}
    return open(os.path.join(HERE_, 'kick.js'), encoding='utf-8').read().replace('@SUM', json.dumps(j, separators=(',', ':')))


def script(theme=''): return open(os.path.join(HERE_, 'pets3.js'), encoding='utf-8').read().replace('@KIT', kit.JS()).replace('@KICK', kick()).replace('@NIGHT', 'true' if theme else 'false').replace('@DATA', json.dumps({**data(), 'odds': [[n, f'{v:.2f}%'] for n, v, *_ in ODDS], 'pz': PZ}, ensure_ascii=False, separators=(',', ':')))


ROWS = [('Pets', [(f'Pets_Tiers_{s}.dc.html', f'Pets · {"day" if s == "L" else "night"}', (lambda th=th: pets3(th)), 1440, 900) for s, th in (('L', L), ('D', D))])]
