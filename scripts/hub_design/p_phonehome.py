"""The home on a phone (user, 29 Dec): your house on top, today's list under it on a sheet you slide up or down. One list, no second one.
Opens halfway: today's goal and the stop you are at. Up: other days, what to save, Power, all stops. Down: the whole home, swiped sideways.
The five stops, their order and one sitting a day come from the planner session (note what_a_day_is_split_into.md); rows are its day 30 of an invented new account. Save this and the past days are examples.
What it costs (user, 29 Dec): every thing you buy carries its price, a range where the shop rolls a discount (TbShopGoodsPriceOffInfo), at Expert rank.
Quick Purchase (TbQuickBuyInfo) has no discount and is done where you use it: tools at the Material Realms (5 for 60, 60, 100, 100, 150 ...), badges at the gacha (8 each)."""
import json, os, re
import p_life as PL, p_one as O, core, place_strips
from p_one import trim, url, css, world, SWITCHES, sheet, STATIONS, sbox, TOOL
from p_today import T_, CH, each, when
from p_wardrobe import SHIRT
I = lambda i: f'items/{i}'
Z = .86                         # size of the scene on the phone
HALF, UP, DOWN = 324, 92, 706   # where the top of the sheet stands
# stop, icon, [(id, what, where, its strip in place_strips.py, [(item, amount, price, paid with)])], [(total, paid with)]
# item 0 = refresh the shop; a word = one of PIC; a tuple's amount is said as it stands
PIC = {'class': ('kit_class_354.png', 'Sorcerer'), 'fire': (I(10028), 'Fireball'), 'jet': (I(10072), 'Flame Jet'), 'dish': (I(7707), 'Braised Meatballs')}
STOPS = [
    ('Collect and sell', I(1), [('c1', 'Collect Bed and Cart', 'Home', 'bed', []), ('c2', 'Sell your ingredients', 'Trading House', 'trade', [(8162, 57), (8164, 15), (8166, 7), (2, '+2,100')])], []),
    ('Shops', I(110), [('s1', 'Buy these on sight', 'Vendor Booth', 'booth', [(0, 3, '24K', 1), (110, 1, '10–17K', 1), (301, 10, '8–13K', 1), (41400, 0, '6–14K', 1), (41300, 0, '5–12K', 1), (42001, 0, '7–16K', 1)]), ('s2', 'Buy if in stock', 'Vault', 'booth', [(101, 5, '40–60', 2), (103, 5, '40–60', 2), (302, 5, '45–75', 2)]),
                       ('s4', 'Buy farm animals', 'Guild Shop', 'guild', [(430, 2, '1,280', 5), (421, 1, '1,680', 5), ('note', 'Once a week')])], [('24K+', 1), ('125–195', 2), ('2,960', 5)]),
    ('Out and about', I(57), [('m1', 'Gather Chrono Sand', 'Aqualis', 'aqualis', [(41400, 0), (57, 210)]), ('m2', 'Run the dungeon twice', 'Loong Haven', 'dungeon', []), ('m6', 'Quick Purchase tools', 'Material Realms', 'realms', [(103, 20, '320', 2), (101, 10, '120', 2)]), ('m3', 'Use your tools', 'Material Realms', 'realms', [(100, 9), (101, 19)]),
                              ('m4', 'Throw Destiny Fruit', 'Loong Haven', 'loong', [(115, 11)]), ('m5', 'Spin once', 'Wheel of Destiny', 'wheel', [(23, 1)])], [('440', 2)]),
    ('Pulls and prayer', I(302), [('p3', 'Quick Purchase badges', 'Aeonic Gacha', 'gacha', [(301, 230, '1,840', 2)]), ('p2', 'Pull in Ukiyo Tales', 'Aqualis', 'aqualis', [(301, 320), (302, 50), (303, 20)]), ('p1', 'Standard Prayer', 'Goddess Statue', 'pray', [(110, 6)]), ('p4', 'Premium Prayer', 'Goddess Statue', 'pray2', [('class', 'Sorcerer'), (118, 29)])], [('1,840', 2)]),
    ('Upgrade', I(42200), [('u1', 'Level up skill slot 3', 'Skills', 'skills', [('fire', 'Fireball to 58'), (42200, '2,245')]), ('u2', 'Trade vouchers for shards', 'Skills', 'skills', [(4, 2), ('jet', '60 Flame Jet shards')]), ('u3', 'Give Naira a gift', 'Companions', 'friend', [(1131, '1 Crimson Rose')]),
                           ('u4', 'Cook and eat a dish', 'Alchemy Pot', 'cook', [('dish', 'Braised Meatballs'), (8001, 2), (8180, 10)])], [])]
DAY = [('2,405–2,475', 2), ('24K+', 1), ('2,960', 5)]      # what today costs, all stops together
RF = '<svg class="rf" width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" role="img" aria-label="Refresh the shop"><path d="M19.500 12a7.500 7.500 0 1 1-2.300-5.400M19.500 3.500v4h-4"/></svg>'
EV = [('Starfrost Fete', 'Until 7 January', 'poster_fete.jpg'), ('Battle Pass', '3 days left', ''), ('New boss in the Crucible', 'From 2 January', '')]
PAGES = [('FruitTree', 'Pets', 'Your pets'), ('items/42200', 'Skills', 'My skills'), ('equipment/20600', 'Gear', 'Your gear'), ('Desk', 'Relics', 'Your relics'), ('StatueOfGod', 'Prayer', 'Prayer'), ('GachaChest', 'Relic gacha', 'Aeonic Gacha: Relic gacha'),
         ('DiningTable', 'Companions', 'Telephone: Companions'), ('home/pot', 'Dishes', 'Alchemy Pot: Dishes'), ('VendingMachine', 'Ledger', 'Vendor Booth: Ledger'), ('kit_class_352.png', 'Tier list', 'Tier list'), ('', 'Wardrobe', 'Wardrobe'), ('Owl', 'Wiki', 'Owl: Wiki')]

CSS = """<style>
@property --p{syntax:'<number>';inherits:true;initial-value:0}@property --pd{syntax:'<number>';inherits:true;initial-value:0}
.R.fh{width:390px;height:844px;overflow:hidden;background:#5a93c4}.R.fh.dk{background:#16203a}.fh button{-webkit-tap-highlight-color:transparent}.fh .sc-interp{display:inline!important;font:inherit!important;color:inherit!important}
.fh .sea{position:absolute;inset:0 0 62px;overflow-x:auto;overflow-y:hidden;scrollbar-width:none;touch-action:pan-x}.fh .sea::-webkit-scrollbar{display:none}
.fh .wide{position:relative;width:calc(@Wpx*var(--hz,1));height:calc(var(--H,844px) - 62px);overflow:hidden;animation:adj linear both;animation-timeline:scroll(nearest inline)}@keyframes adj{from{--p:0}to{--p:1}}
.fh .lag{position:absolute;left:0;top:0;width:1440px;height:900px;zoom:calc(@Z*var(--hz,1));--pd:var(--p);transition:--pd .9s ease-in .15s,translate .34s cubic-bezier(.3,.8,.3,1);translate:0 var(--ty)}
.fh.drag .lag,.fh.drag .sheet{transition:none}.fh .see{--move:clamp(0,max(var(--p) - var(--pd),var(--pd) - var(--p))*30,1)}.fh .tip,.fh .tmr{display:none}.fh .nm,.fh .lfe span,.fh .pt2 span{display:none}
.fh .tpb{position:absolute;z-index:6;left:12px;right:12px;top:12px;display:flex;justify-content:space-between;pointer-events:none}.fh .tpb button{pointer-events:auto;white-space:nowrap;display:flex;align-items:center;gap:7px;height:44px;padding:0 15px 0 8px;border-radius:22px;background:var(--panel);color:var(--ink);box-shadow:0 3px 10px rgba(0,0,0,.22);font:800 14.5px 'M PLUS Rounded 1c'}.fh .tpb button i{width:28px;height:28px;border-radius:50%}.fh .tpb .e{padding:0 15px 0 8px}.fh .tpb .e i{background:50%/cover}.fh .lst{position:absolute;z-index:6;left:12px;right:12px;top:64px;display:flex;align-items:center;justify-content:space-between;height:46px;padding:0 16px;border-radius:15px;background:#b93b42;color:#fff;text-decoration:none;box-shadow:0 3px 10px rgba(0,0,0,.25);font:600 15px 'Asap Condensed'}.fh .lst b{font:800 15.5px 'M PLUS Rounded 1c'}.fh .evs small.red{color:#c4454b;font-weight:700}.fh.dk .evs small.red{color:#ee9292}
.R.fh{--shf:brightness(.25)}.R.fh.dk{--shf:none}.fh .pi{flex:none;display:block;background:50%/contain no-repeat}
.fh .sheet{position:absolute;z-index:7;left:0;right:0;bottom:62px;display:flex;flex-direction:column;background:var(--panel);color:var(--ink);border-radius:20px 20px 0 0;overflow:hidden;box-shadow:0 -5px 18px rgba(0,0,0,.25);transition:top .34s cubic-bezier(.3,.8,.3,1)}
.fh .hd{position:relative;flex:none;height:76px;display:flex;align-items:center;gap:12px;padding:9px 16px 0 14px;background:#2a2a2a;color:#f3f3ea;touch-action:none;cursor:grab;user-select:none;text-align:left;width:100%}.fh.dk .hd,.fh.dk .bar,.fh.dk .wk{background:#202421}.fh .hd:before{content:"";position:absolute;left:calc(50% - 24px);top:7px;width:48px;height:4px;border-radius:2px;background:#7c7d74}
.fh .hd>i{width:42px;height:42px}.fh .hd div{flex:1;display:grid;gap:1px}.fh .hd small{font:600 14px/17px 'Asap Condensed';color:#c4c4bf}.fh .hd b{font:900 19px/24px 'M PLUS Rounded 1c'}.fh .hd em{font:800 15px 'M PLUS Rounded 1c';font-style:normal;color:#e4e793}
.fh .wk{flex:none;display:grid;grid-template-columns:repeat(8,1fr);background:#2a2a2a;padding:0 8px 9px}.fh .wk button{display:grid;justify-items:center;align-content:center;gap:4px;height:62px;border-radius:11px;font:600 13px/14px 'Asap Condensed';color:#b9b9b3}.fh .wk .on{background:#3d3d3d;color:#e4e793}.fh .wk i{display:grid;place-items:center;width:30px;height:30px;border-radius:50%;box-shadow:inset 0 0 0 3px #565656;font:700 13px 'Asap Condensed';font-style:normal;color:#f3f3ea}.fh .wk i.f{background:#dfe55a;box-shadow:none;color:#2a2a2a}.fh .wk i.n{box-shadow:inset 0 0 0 3px #dfe55a}
.fh .bd{flex:1;min-height:0;overflow-y:auto;overscroll-behavior:contain;scrollbar-width:none}.fh .bd::-webkit-scrollbar{display:none}
.fh .chs{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;padding:11px 14px 3px}.fh .chs button{position:relative;display:grid;justify-items:center;align-content:center;gap:1px;height:58px;border-radius:13px;background:var(--chip);color:var(--ink);font:700 13px/15px 'Asap Condensed'}.fh .chs i{width:32px;height:32px}.fh .chs .on{background:#2a2a2a;color:#e4e793}.fh.dk .chs .on{background:#3a403b}.fh .chs .dn i{opacity:.35}.fh .chs .dn{color:var(--good)}
.fh h3{margin:0;font:900 17px/24px 'M PLUS Rounded 1c'}.fh .sh1{display:flex;align-items:center;justify-content:space-between;height:44px;padding:4px 16px 0}
.fh .rw{display:block;width:calc(100% - 16px);margin:0 8px 8px;padding:0;border-radius:12px;overflow:hidden;background:var(--chip);text-align:left;color:inherit}
.fh .pl{position:relative;display:flex;align-items:center;gap:11px;height:40px;padding:0 11px 0 9px;color:#fff;background:url(@STRIPS) 0 0/374px auto no-repeat;text-shadow:0 1px 3px #000,0 0 2px rgba(0,0,0,.8);white-space:nowrap}.fh .pl:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(20,23,24,.86) 22%,rgba(20,23,24,.5) 44%,rgba(20,23,24,.03) 62%,rgba(20,23,24,.1) 70%,rgba(20,23,24,.66) 90%)}.fh.dk .pl:before{background:linear-gradient(90deg,rgba(14,17,20,.9) 22%,rgba(14,17,26,.62) 44%,rgba(14,17,40,.26) 62%,rgba(14,17,40,.32) 70%,rgba(14,17,20,.74) 90%)}.fh .pl>*{position:relative}
.fh .rw u{flex:none;display:grid;place-items:center;width:24px;height:24px;border-radius:7px;background:rgba(20,23,24,.45);box-shadow:inset 0 0 0 2px #d9d9d2;color:transparent;text-decoration:none}.fh .rw.on u{background:#2f7d5b;box-shadow:none;color:#fff}.fh .rw.on .its,.fh .rw.on .pl b,.fh .rw.on .pl small{opacity:.5}
.fh .rw .pl b{font:800 15.5px/24px 'M PLUS Rounded 1c'}.fh .rw .pl small{margin-left:auto;font:700 14px/18px 'Asap Condensed'}
.fh .its{display:flex;flex-wrap:wrap;gap:4px 14px;padding:6px 11px 7px 44px}.fh .its span{display:flex;align-items:center;gap:5px;font:700 15px 'Asap Condensed'}.fh .its i{width:29px;height:29px}
.fh .its em{font-style:normal}.fh .its.buy{display:grid;grid-template-columns:repeat(3,1fr);gap:7px 4px;padding:8px 4px 8px 41px}.fh .buy i{width:34px;height:34px;flex:none}.fh .rf{flex:none;width:34px;padding:2px;color:var(--muted)}.fh .buy em{display:grid;gap:1px;font:800 15px/17px 'Asap Condensed'}.fh .buy small{display:flex;align-items:center;gap:3px;font:700 14px/16px 'Asap Condensed';color:var(--ink);white-space:nowrap}.fh .buy small i{width:15px;height:15px}
.fh .cst{display:flex;align-items:center;gap:4px 11px;font:700 15px 'Asap Condensed'}.fh .cst span{display:flex;align-items:center;gap:4px;white-space:nowrap}.fh .cst i{width:19px;height:19px}.fh .day{height:52px;padding:0 16px;border-bottom:1px solid var(--line)}.fh .day b{margin-right:auto;font:900 16px 'M PLUS Rounded 1c'}
.fh .g{border-top:1px solid var(--line);margin:0 0}.fh .gh{display:flex;align-items:center;gap:4px;width:100%;height:52px;padding:0 16px;color:inherit;text-align:left}.fh .gh b{flex:1;font:900 16px 'M PLUS Rounded 1c'}.fh .gh i{width:27px;height:27px}.fh .gh em{font:600 14.5px 'Asap Condensed';font-style:normal;color:var(--muted)}.fh .tch{flex:none;margin-left:5px;color:var(--muted);transition:rotate .2s}.fh .op .tch{rotate:180deg}.fh .g.dn b{color:var(--muted)}.fh .g>div:last-child{padding-bottom:0}.fh .g.op{padding-bottom:8px}
.fh .sv{display:flex;align-items:center;gap:9px;width:100%;height:52px;padding:0 16px;color:inherit;font:900 16px 'M PLUS Rounded 1c';text-align:left}.fh .sv i{width:30px;height:30px}.fh .sv b{font:700 15.5px 'Asap Condensed'}.fh .sv .tch{margin-left:auto}.fh .svp{margin:0 16px 10px;padding:10px 13px;border-radius:11px;background:var(--chip);font:600 15px/20px 'Asap Condensed'}
.fh .pw{display:flex;align-items:baseline;gap:7px;padding:13px 16px 11px;border-bottom:1px solid var(--line);font:600 15px 'Asap Condensed';color:var(--muted)}.fh .pw b{font:900 19px 'M PLUS Rounded 1c';color:var(--ink)}.fh .pw span:nth-of-type(2){margin-left:auto}.fh .pw b:last-child{color:var(--good)}
.fh .all{display:block;width:calc(100% - 32px);height:48px;margin:12px 16px;border-radius:13px;background:#2f7d5b;color:#fff;font:800 16px 'M PLUS Rounded 1c'}.fh .all.un{background:var(--chip);color:var(--ink)}.fh .fin{display:grid;justify-items:center;gap:8px;padding:34px 20px;text-align:center}.fh .fin i{width:76px;height:76px}.fh .fin b{font:900 20px 'M PLUS Rounded 1c'}.fh .fin span{font:600 15.5px/21px 'Asap Condensed';color:var(--muted)}
.fh .bar{position:absolute;z-index:9;left:0;right:0;bottom:0;height:62px;display:grid;grid-template-columns:repeat(5,1fr);background:#2a2a2a;box-shadow:0 -1px 0 #444}.fh .bar>*{display:grid;justify-items:center;align-content:center;gap:2px;color:#c4c4bf;font:700 13px/15px 'Asap Condensed';text-decoration:none}.fh .bar .on{color:#e4e793}.fh .bar i,.fh .bar svg{width:28px;height:28px}.fh .bar .hsi{width:31px;height:30px;margin:-2px 0 0}.fh .bar .fce{width:26px;height:26px;margin:1px 0;border-radius:50%;background:#6d8096 var(--face,url(@FACE)) 50%/cover no-repeat;box-shadow:0 0 0 1.5px #c4c4bf}.fh .bar .on .fce{box-shadow:0 0 0 2px #e4e793}
.fh .veil2{position:absolute;z-index:8;inset:0 0 62px;width:100%;background:rgba(14,20,28,.5)}.fh .ps{position:absolute;z-index:8;left:0;right:0;bottom:62px;padding:16px 16px 18px;border-radius:20px 20px 0 0;background:var(--panel);color:var(--ink);animation:upp .26s cubic-bezier(.3,.8,.3,1)}@keyframes upp{from{translate:0 60px;opacity:0}}.fh .ps h4{margin:14px 0 8px;font:900 16px 'M PLUS Rounded 1c'}.fh .ps h4:first-child{margin-top:0}
.fh .op2{display:flex;flex-wrap:wrap;gap:8px}.fh .op2 button{display:flex;align-items:center;gap:7px;height:44px;padding:0 14px 0 8px;border-radius:13px;background:var(--chip);color:var(--ink);font:700 15px 'Asap Condensed'}.fh .op2 button.t{padding:0 16px}.fh .op2 i{width:28px;height:28px;border-radius:50%}.fh .op2 .on{background:#2a2a2a;color:#e4e793}.fh.dk .op2 .on{background:#e4e793;color:#262626}
.fh .pgs{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}.fh .pgs svg{width:40px;height:40px}.fh .pgs a,.fh .pgs button{display:grid;justify-items:center;align-content:end;gap:5px;height:94px;padding-bottom:9px;border-radius:15px;background:var(--chip);color:var(--ink);font:800 13px 'M PLUS Rounded 1c';text-decoration:none}.fh .pgs span{display:grid;place-items:center;height:56px}.fh .pgs em{display:block;background-repeat:no-repeat}
.fh .mr2x{display:flex;gap:9px;margin-top:9px}.fh .mr2x>*{flex:1;display:flex;align-items:center;justify-content:center;gap:8px;height:48px;border-radius:13px;background:var(--chip);color:var(--ink);font:800 14.5px 'M PLUS Rounded 1c';text-decoration:none;cursor:pointer}
.fh .evs a{display:flex;align-items:center;gap:13px;height:70px;border-top:1px solid var(--line);color:inherit;text-decoration:none}.fh .evs a:first-of-type{border:0}.fh .evs i{width:84px;height:52px;border-radius:10px;background:var(--chip) 50%/cover}.fh .evs .cal{justify-content:center;height:48px;margin-top:10px;border:0;border-radius:13px;background:var(--chip);font:800 14.5px 'M PLUS Rounded 1c'}.fh .evs b{display:block;font:800 16px/22px 'M PLUS Rounded 1c'}.fh .evs small{font:600 14.5px 'Asap Condensed';color:var(--muted)}
.fh button:focus-visible,.fh a:focus-visible{outline:2.5px solid #4a8fd0;outline-offset:-2px}</style>"""
SV = lambda p, w=2.4: f'<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{p}</svg>'
HOUSE_, DOTS = SV('<path d="M3.500 11.500 12 4l8.500 7.500M6 10v9.500h12V10M10 19.500v-5h4v5"/>'), SV('<path d="M5 12h.01M12 12h.01M19 12h.01"/>', 4.4)
LENS = SV('<circle cx="10.500" cy="10.500" r="6.500"/><path d="M15.500 15.500 21 21"/>', 2.8).replace('"28"', '"20"')
YOUI = SV('<circle cx="12" cy="8" r="4"/><path d="M4.500 20c.8-4 3.800-6 7.500-6s6.700 2 7.500 6"/>')
ROWH = '<button class="{{x.c}}" onClick="{{x.go}}" aria-pressed="{{x.on}}"><span class="pl" style="{{x.bg}}"><u>' + T_.format(16) + '</u><b>{{x.n}}</b><small>{{x.w}}</small></span>' + when('x.has', '<div class="{{x.ic}}">' + each('x.it', 'k', '<span title="{{k.nm}}">' + when('k.r', RF) + when('k.st', '<i class="pi" style="{{k.st}}"></i>') + '<em>{{k.a}}' + when('k.p', '<small><i class="pi" style="{{k.c}}"></i>{{k.p}}</small>') + '</em></span>') + '</div>') + '</button>'


def piece(p):
    if not p: return f'<em style="width:44px;height:40px;filter:var(--shf);background:url({url("wd_shirt.png")}) 50%/contain no-repeat"></em>'
    if p == 'home/pot': return f'<em style="width:46px;height:50px;background:url({url("home_piece_Danlu.png")}) 50%/contain no-repeat"></em>'
    if '/' in p or '.' in p: return f'<em style="width:48px;height:48px;background:url({url(p) if "." in p else trim(p)}) 50%/contain no-repeat"></em>'
    u, pos, sw, sh = sheet(False); x0, y0, x1, y1 = sbox(p); w, h = x1 - x0, y1 - y0; k = min(52 / h, 66 / w)
    return f'<em style="width:{w * k:.1f}px;height:{h * k:.1f}px;background-image:url({u});background-size:{sw * k:.1f}px {sh * k:.1f}px;background-position:-{pos[p] * k:.1f}px 0"></em>'


def alive():
    """You and your pet, moving about at home, as on the big home (p_life.home)"""
    s = open(PL.__file__, encoding='utf-8').read(); fr = PL.rd('front.json'); i = s.index('css = """<style>.lfe{') + 9; c = s[i:s.index('"""', i)]
    y = PL.NTF + '<button class="lfe" ref="{{lifeRef}}" onClick="{{you}}" aria-label="You"><canvas width="350" height="325"></canvas><i></i><span>You</span></button><button class="pt2" ref="{{petRef}}" aria-label="Your pet"><canvas width="240" height="240"></canvas><i></i><span>Your pet</span></button>'
    y += ''.join(f'<i class="lfr" data-k="{k}" style="left:{x}px;top:{t}px;width:{w}px;height:{h}px;background-image:url({url(f"hl_front_{k}.png")})"></i>' for k, (x, t, w, h) in fr.items())
    return c, y, f"{PL.live(bed=True, arms=True)}const PETRIG = {PL.txt('pets_live.json')};\n{PL.txt('life.js').replace('@HX', '70').replace('@HY', '90')}\n"


LOGIC = """
// how long the Starfrost Fete still runs (18 December, 21 days); its page asks where you came from
const FE = 21 - Math.floor((Date.now() - Date.UTC(2026, 11, 18)) / 864e5), FEL = FE > 0 && FE < 3, FEW = FE === 1 ? 'Ends today. Buy your stuff.' : FE === 2 ? 'Ends tomorrow. Buy your stuff.' : FE + ' days left';
try { localStorage.setItem('sxs.from', 'home'); } catch {}
const G = @G, DN = ['Thu', 'Fri', 'Sat', 'Sun', 'Mon', 'Tue', 'Wed', 'Thu'], FULL = ['Thursday', 'Friday', 'Saturday', 'Sunday', 'Monday', 'Today', 'Wednesday', 'Thursday'], AIM = @AIM, NOW = 5;
const IDS = G.flatMap(g => g[2].map(r => r[0])), ALL = () => Object.fromEntries(IDS.map(i => [i, 1])), PHT = () => window.PHH ? PHH() : 844, TOP = { up: @UP, get half() { return Math.round(Math.min(@HALF, PHT() * .384)); }, get down() { return PHT() - 844 + @DOWN; } }, ISL = @ISL, CLS = @CLS, FI = ['Bosses', 'Packs', 'Arena'];
const LIFT = y => { const h = TOP.half; return y <= h ? -@Y0 : -@Y0 + (y - h) / (TOP.down - h) * (@Y0 - @Y1); };
class Component extends DCLogic {
  constructor(p) { super(p); addEventListener('phonefit', () => this.setState({})); const some = ALL(); delete some.m3; delete some.u4; this.state = { pos: 'half', d: NOW, t: [ALL(), ALL(), some, ALL(), ALL(), {}, {}, {}], op: G[0][0], sv: false, pan: '', isl: 3, cls: 0, fi: 0 }; }
  life = e => { if (this.lf && this.lf.el !== e) { this.lf.stop(); this.lf = null; } if (e && !this.lf) this.lf = new Life(e, @NIGHT, () => YOU.now()); };
  pet = e => { if (this.pp_ && this.pp_.el !== e) { this.pp_.stop(); this.pp_ = null; } if (e && !this.pp_) this.pp_ = new Stroller(e, () => this.lf, () => Object.keys(PETRIG)[0]); };
  // it opens on the house, on the right of the scene
  sea = e => { if (e && this.se !== e) { this.se = e; const go = () => { e.scrollLeft = 9999; }; go(); requestAnimationFrame(go); setTimeout(go, 300); } };
  // the sheet follows your finger and settles on the nearest of its three places; a tap opens or closes it
  grip = e => { if (!e || this.gr === e) return; this.gr = e; const sh = e.closest('.sheet'), R = e.closest('.R'), lag = R.querySelector('.lag'); let y0, t0, y, v, ly;
    e.addEventListener('pointerdown', q => { y0 = ly = q.clientY; t0 = y = TOP[this.state.pos]; v = 0; this.sc = R.getBoundingClientRect().height / PHT() || 1; e.setPointerCapture(q.pointerId); });
    e.addEventListener('pointermove', q => { if (y0 == null) return; if (Math.abs(q.clientY - y0) > 5) R.classList.add('drag'); v = q.clientY - ly || v; ly = q.clientY; y = Math.max(TOP.up, Math.min(TOP.down, t0 + (q.clientY - y0) / this.sc)); if (R.classList.contains('drag')) { sh.style.top = y + 'px'; lag.style.setProperty('--ty', LIFT(y) + 'px'); } });
    const end = () => { if (y0 == null) return; const moved = R.classList.contains('drag'), was = this.state.pos; y0 = null; R.classList.remove('drag'); const K = ['up', 'half', 'down']; let to;
      if (!moved) to = was === 'half' ? 'up' : 'half'; else { to = K.reduce((a, b) => Math.abs(TOP[b] - y) < Math.abs(TOP[a] - y) ? b : a); if (to === was && Math.abs(y - t0) > 40) to = K[Math.max(0, Math.min(2, K.indexOf(was) + Math.sign(y - t0)))]; }
      sh.style.top = TOP[to] + 'px'; lag.style.setProperty('--ty', LIFT(TOP[to]) + 'px'); this.go(to); };
    e.addEventListener('pointerup', end); e.addEventListener('pointercancel', end); e.addEventListener('keydown', q => { if (q.key === 'Enter' || q.key === ' ') { q.preventDefault(); this.go(this.state.pos === 'half' ? 'up' : 'half'); } }); };
  go(pos) { this.setState(s => ({ pos, ...(pos !== 'up' && s.d !== NOW ? { d: NOW, op: this.next(s.t[NOW]) } : pos !== 'up' && !s.op ? { op: this.next(s.t[NOW]) } : {}) })); }
  next(t) { const g = G.find(g => g[2].some(r => !t[r[0]])); return g ? g[0] : ''; }
  put(d, f) { this.setState(s => { const t = s.t.map((x, i) => i === d ? f(x) : x), c = G.find(g => g[0] === s.op), full = c && c[2].every(r => t[d][r[0]]), was = c && c[2].every(r => s.t[d][r[0]]); if (full && !was) requestAnimationFrame(() => { const b = document.querySelector('.fh .bd'); if (b && this.state.pos !== 'up') b.scrollTop = 0; }); return { t, op: full && !was ? this.next(t[d]) : s.op }; }); }
  flip(d, id) { this.put(d, t => { const z = { ...t }; if (z[id]) delete z[id]; else z[id] = 1; return z; }); }
  renderVals() { const s = this.state, d = s.d, T = s.t[d], cnt = i => IDS.filter(k => s.t[i][k]).length, set = o => () => this.setState(o), up = s.pos === 'up', full = cnt(d) === IDS.length, got = !!s.t[NOW].c1, past = d < NOW, later = d > NOW, shut = set({ pan: '' });
    const rows = R => R.map(([id, n, w, bg, it]) => ({ n, w, bg, it, has: it.length > 0, ic: 'its' + (it.some(k => k.p) ? ' buy' : ''), on: String(!!T[id]), c: 'rw' + (T[id] ? ' on' : ''), go: () => this.flip(d, id) })), cur = G.find(g => g[0] === s.op), at = G.indexOf(cur), opt = (A, k) => A.map((x, i) => ({ n: x[0], st: x[1], c: i === s[k] ? 'on' : '', go: set({ [k]: i }) }));
    return { lifeRef: this.life, petRef: this.pet, seaRef: this.sea, gripRef: this.grip, top: `top:${TOP[s.pos]}px`, ty: `--ty:${LIFT(TOP[s.pos])}px`, notgot: !got, nop: () => {},
      you: () => document.querySelector('.fh .bar a[aria-label="Open your profile"]').click(),
      day: FULL[d], aim: AIM[d][0], aimI: AIM[d][1], count: later ? '' : cnt(d) + ' of ' + IDS.length, up, half: !up, past, today: d === NOW, all: up && !later, later,
      week: DN.map((w, i) => { const f = cnt(i) === IDS.length; return { n: i === NOW ? 'Today' : w, c: i === d ? 'on' : '', k: f ? 'f' : i <= NOW ? 'n' : '', full: f, num: !f && i <= NOW, t: String(cnt(i)), al: FULL[i], go: set({ d: i, op: i > NOW ? '' : this.next(s.t[i]) }) }; }),
      allC: 'all' + (full ? ' un' : ''), allT: full ? 'Take that back' : 'I did all of this', allGo: () => this.put(d, full ? () => ({}) : ALL),
      svGo: set({ sv: !s.sv }), svC: s.sv ? 'op' : '', svOp: s.sv,
      chips: G.map(([h, st, R]) => { const c = R.filter(r => T[r[0]]).length, f = c === R.length; return { st, t: f ? 'Done' : c ? c + '/' + R.length : String(R.length), al: h, c: (h === s.op ? 'on' : '') + (f ? ' dn' : ''), go: set({ op: h }) }; }),
      cur: !up && !!cur, curN: cur ? cur[0] : '', tot: cur ? cur[3] : [], rows: cur ? rows(cur[2]) : [], fin: !up && !cur,
      groups: G.map(([h, st, R]) => { const c = R.filter(r => T[r[0]]).length, f = c === R.length, o = h === s.op; return { n: h, c: 'g' + (o ? ' op' : '') + (f ? ' dn' : ''), o: String(o), open: o, t: f ? 'Done' : c + ' of ' + R.length, st, rows: rows(R), go: set({ op: o ? '' : h }) }; }),
      islN: ISL[s.isl][0], islI: ISL[s.isl][1], clsI: CLS[s.cls][1], fiN: FI[s.fi], isls: ISL.map((x, i) => ({ n: x[0], st: x[1], c: i === s.isl ? 'on' : '', go: () => this.setState(z => ({ isl: i, cls: !i ? z.cls < 4 ? (z.cls > 1 ? 5 : 4) : z.cls : z.cls > 3 ? (z.cls - 4) * 2 : z.cls, fi: !i && z.fi === 2 ? 0 : z.fi })) })), clss: opt(CLS, 'cls').filter((x, i) => s.isl ? i < 4 : i > 3), fis: FI.map((n, i) => ({ n, c: 't' + (i === s.fi ? ' on' : ''), go: set({ fi: i }) })).filter((x, i) => s.isl || i < 2),
      feL: FEL, feW: FEW, feT: 'Starfrost Fete ' + (FE === 1 ? 'ends today' : 'ends tomorrow'), feC: FEL ? 'red' : '', pan: !!s.pan, shut, pSet: s.pan === 'set', pEv: s.pan === 'ev', pMore: s.pan === 'more', goSet: set({ pan: s.pan === 'set' ? '' : 'set' }), goEv: set({ pan: s.pan === 'ev' ? '' : 'ev' }), goMore: set({ pan: s.pan === 'more' ? '' : 'more' }), goHome: () => { this.setState({ pan: '' }); this.go('half'); }, hC: s.pan === 'more' ? '' : 'on', mC: s.pan === 'more' ? 'on' : '' }; }
}"""


def more(lens, night):
    """What stands behind More, the same on every phone page"""
    return '<div class="pgs">' + ''.join(f'<a href="#" aria-label="{a or n}"><span>{piece(p)}</span>{n}</a>' for p, n, a in PAGES) + f'</div><div class="mr2x"><a href="#" aria-label="Search everything">{lens}Search</a><a href="#" aria-label="Calendar">Calendar</a>{night}</div>'


FS = ('2.75', '212', '850')      # where the head is: size of the figure and where its feet are, in face.js
HOMEI = lambda: f'<i class="pi hsi" style="background-image:url({trim(TOOL + "home")})"></i>'
FACEI = '<i class="pi fce"></i>'
def bar(on):
    """The bar at the bottom of every phone page. On the home the two buttons are the board's own; elsewhere Home is a link and More a tick box (id mr)."""
    own = on == 'home'; c = lambda k: ' class="on"' if on == k else ''
    home = f'<button class="{{{{hC}}}}" onClick="{{{{goHome}}}}">{HOMEI()}Home</button>' if own else f'<a href="#" aria-label="Back to the home">{HOMEI()}Home</a>'
    mr = f'<button class="{{{{mC}}}}" onClick="{{{{goMore}}}}">{DOTS}More</button>' if own else f'<label for="mr" class="mrl">{DOTS}More</label>'
    box = f'<i class="pi" style="background:url({url("home_piece_StorageBox.png")}) 0 -9px/39px no-repeat;height:19px;margin:5px 0 4px"></i>Storage'
    return (f'<nav class="bar" aria-label="Pages">{home}<a href="#"{c("map")} aria-label="Map"><i class="pi" style="background-image:url({trim(TOOL + "world")})"></i>Map</a><a href="#"{c("you")} aria-label="Open your profile">{FACEI}You</a>'
            + (f'<span class="on" aria-current="page">{box}</span>' if on == 'storage' else f'<a href="#" aria-label="Storage Chest: Inventory">{box}</a>') + mr + '</nav>')


VARS = '.fh{--panel:#ececea;--ink:#2a2a2a;--chip:#e2e2dc;--shf:brightness(.25)}.fh.dk{--panel:#1a1d1b;--ink:#e4e6df;--chip:#2c312d;--shf:none}'
def shell_css(th=''):
    """The styles of that bar and menu, for pages that are not the home"""
    return (VARS + "@keyframes upp{from{translate:0 60px;opacity:0}}\n" + '\n'.join(l.replace('@FACE', url('face_you.webp')) for l in CSS.split('\n') if l.startswith(('.fh .bar{', '.fh .veil2{', '.fh .pgs{', '.fh .mr2x{'))) + '.fh .pi{flex:none;display:block;background:50%/contain no-repeat}.fh .bar,.fh .bar *,.fh .mrp,.fh .mrp *{box-sizing:border-box}.fh .bar label{cursor:pointer}'
            '#mr{position:absolute;opacity:0;pointer-events:none}#mr:not(:checked)~.mrv,#mr:not(:checked)~.mrp{display:none}#mr:checked~.bar .mrl{color:#e4e793}#mr:checked~.bar .on{color:#c4c4bf}#mr:focus-visible~.bar .mrl{outline:2.5px solid #4a8fd0;outline-offset:-2px}')


# the last face the home drew, for the pages without the character
FACEJS = "try { const u = localStorage.getItem('sxs.face'); if (/^data:image\\/(png|webp);base64,[\\w+\\/=]+$/.test(u || '')) document.documentElement.style.setProperty('--face', `url(${u})`); } catch {}\n"
def rest(on, board, th):
    """The bottom of a phone page: the bar, and More with its veil. on = which button is lit, board = this page's own board, for day or night"""
    swap = f'<a href="{board}_{"L" if th else "D"}.dc.html">Day or night</a>'
    return f'<input type="checkbox" id="mr" aria-label="More pages"><label class="veil2 mrv" for="mr"></label><section class="ps mrp">{more(LENS, swap)}</section>{bar(on)}'


def phone(th):
    pic = lambda k: f'background-image:url({trim(k)})'
    names = item_names()
    art = lambda k: f'background-image:url({url(k)})' if k.endswith('.png') else pic(k)
    thing = lambda x, m=0, p='', c=0: dict(st='', r=False, a=m, nm='', p='', c='') if x == 'note' else dict(st=art(PIC[x][0]) if x in PIC else pic(I(x)) if x else '', r=not x, a=f'{m}×' if not x else f'×{m}' if m and p else f'{m}' if m else '', nm=PIC[x][1] if x in PIC else names.get(x, 'Refresh the shop'), p=p, c=pic(I(c)) if c else '')
    strip = lambda k: f'--sy:{place_strips.ORDER.index(k)}'
    money = lambda C: [dict(st=pic(I(c)), a=a) for a, c in C]
    c, you, code = alive(); w = world(); i = w.index('<span class="nm"'); w = w[:i] + you + w[i:]
    sw = SWITCHES.replace('id="ct">', 'id="ct" checked="{{notgot}}" onChange="{{nop}}">').replace('id="bd">', 'id="bd" checked="{{notgot}}" onChange="{{nop}}">')
    isl, cls = O_ISL(), O_CLS()
    aim = [('Skills to 57', 42200), ('Gear to +37', 41300), ('Skills to 57', 42200), ('Loong Haven III', 57), ('Gear to +38', 41300), ('Skills to 58', 42200), ('Gear to +39', 41300), ('Fantomons to level 58', 1550)]
    js = code + open(os.path.join(core.HERE if hasattr(core, 'HERE') else os.path.dirname(os.path.abspath(__file__)), 'face.js'), encoding='utf-8').read().replace('@FS', FS[0]).replace('@FX', FS[1]).replace('@FY', FS[2]) + 'FACE.draw(); YOU.on(() => FACE.draw()); window.__face = FACE;\n' + LOGIC
    for a, b in (('@AIM', json.dumps([[t, pic(I(i))] for t, i in aim])), ('@G', json.dumps([[h, pic(k), [[a, n, w_, strip(b_), [thing(*x) for x in it]] for a, n, w_, b_, it in R], money(C)] for h, k, R, C in STOPS], ensure_ascii=False)),
                 ('@HALF', str(HALF)), ('@UP', str(UP)), ('@DOWN', str(DOWN)), ('@Y0', '152'), ('@Y1', '0'), ('@ISL', json.dumps(isl)), ('@CLS', json.dumps(cls)), ('@NIGHT', 'true' if th else 'false')): js = js.replace(a, b)
    ev = ''.join(f'<a href="#" aria-label="{"Event page" if n == "Starfrost Fete" else "Calendar"}"><i style="background-image:url({url(p) if p else ""})"></i><div><b>{n}</b><small{" class=" + chr(34) + "{{feC}}" + chr(34) if p else ""}>{"{{feW}}" if p else d}</small></div></a>' for n, d, p in EV)
    return css() + c + CSS.replace('@FACE', url('face_you.webp')).replace('@W', str(round(1440 * Z))).replace('@Z', str(Z)).replace('@STRIPS', url('home_places.webp')) + (
        f'<div class="R fh {th or "lt"}">{sw}<div class="sea" ref="{{{{seaRef}}}}" tabindex="0" aria-label="Your home, swipe sideways"><div class="wide"><div class="lag" inert style="{{{{ty}}}}"><div class="see hw">{w}</div></div></div></div>'
        '<div class="tpb"><button onClick="{{goSet}}" aria-label="Island, class and fight"><i class="pi" style="{{islI}}"></i><span>{{islN}}</span><i class="pi" style="{{clsI}}"></i><span>{{fiN}}</span></button><button class="e" onClick="{{goEv}}"><i style="background-image:url(' + url('poster_fete.jpg') + ')"></i>3 events</button></div>'
        + when('feL', '<a class="lst" href="#" aria-label="Event page"><b>{{feT}}</b><span>Buy your stuff</span></a>')
        + '<section class="sheet" style="{{top}}" aria-label="What to do today"><button class="hd" ref="{{gripRef}}" aria-label="Slide the list up or down"><i class="pi" style="{{aimI}}"></i><div><small>{{day}}</small><b>{{aim}}</b></div><em>{{count}}</em></button>'
        + when('up', '<div class="wk">' + each('week', 'd', '<button class="{{d.c}}" onClick="{{d.go}}" aria-label="{{d.al}}"><i class="{{d.k}}">' + when('d.full', T_.format(15)) + when('d.num', '<span>{{d.t}}</span>') + '</i>{{d.n}}</button>') + '</div>')
        + '<div class="bd">' + when('half', '<div class="chs">' + each('chips', 'c', '<button class="{{c.c}}" onClick="{{c.go}}" aria-label="{{c.al}}"><i class="pi" style="{{c.st}}"></i>{{c.t}}</button>') + '</div>')
        + when('cur', '<div class="sh1"><h3>{{curN}}</h3><div class="cst">' + each('tot', 'k', '<span><i class="pi" style="{{k.st}}"></i>{{k.a}}</span>') + '</div></div>' + each('rows', 'x', ROWH))
        + when('fin', f'<div class="fin"><i class="pi" style="background-image:url({url("home_piece_StorageBox.png")})"></i><b>All done for today</b><span>Tomorrow there is a new goal.</span></div>')
        + when('up', when('today', f'<button class="sv {{{{svC}}}}" onClick="{{{{svGo}}}}">Save this<i class="pi" style="{pic(I(2))}"></i><b>1,200 Dawnium</b>{CH}</button>' + when('svOp', '<p class="svp">You need it on Friday, when Lucky Bingo opens.</p>'))
               + when('today', '<div class="cst day"><b>Today costs</b>' + ''.join(f'<span><i class="pi" style="{pic(I(c))}"></i>{a}</span>' for a, c in DAY) + '</div>')
               + when('past', '<button class="{{allC}}" onClick="{{allGo}}">{{allT}}</button>')
               + when('all', each('groups', 'g', '<section class="{{g.c}}"><button class="gh" onClick="{{g.go}}" aria-expanded="{{g.o}}"><b>{{g.n}}</b><em>{{g.t}}</em>' + CH + '</button>' + when('g.open', '<div>' + each('g.rows', 'x', ROWH) + '</div>') + '</section>'))
               + when('later', '<div class="fin"><i class="pi" style="{{aimI}}"></i><b>{{aim}}</b><span>Your list for this day appears when you get there.</span></div>'))
        + '</div></section>'
        + when('pan', '<button class="veil2" onClick="{{shut}}" aria-label="Close"></button>')
        + when('pSet', '<section class="ps"><h4>Island</h4><div class="op2">' + each('isls', 'o', '<button class="{{o.c}}" onClick="{{o.go}}"><i class="pi" style="{{o.st}}"></i>{{o.n}}</button>') + '</div><h4>Class</h4><div class="op2">' + each('clss', 'o', '<button class="{{o.c}}" onClick="{{o.go}}"><i class="pi" style="{{o.st}}"></i>{{o.n}}</button>') + '</div><h4>Fight</h4><div class="op2">' + each('fis', 'o', '<button class="{{o.c}}" onClick="{{o.go}}">{{o.n}}</button>') + '</div></section>')
        + when('pEv', f'<section class="ps evs"><h4>Events</h4>{ev}<a href="#" class="cal" aria-label="Calendar">Open the calendar</a></section>')
        + when('pMore', f'<section class="ps">{more(LENS, '<label for="nt">Day or night</label>')}</section>') + bar('home') + '</div>'
    ) + '<!--SCRIPT-->' + js


def item_names():
    import sqlite3
    c = sqlite3.connect('file:' + os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'sxs_public.db')).replace(os.sep, '/') + '?mode=ro', uri=True)
    return dict(c.execute('select id, name from items where id in (%s)' % ','.join(str(x[0]) for _, _, R, _ in STOPS for r in R for x in r[4] if isinstance(x[0], int))))


def O_ISL():
    import kit
    m = dict(re.findall(r'\.(ki\d+)\{background-image:(url\([^)]*\))\}', kit.images())); assert len(m) >= 8, len(m)
    return [[n, f'background-image:{m[f"ki{i}"]}'] for i, n in enumerate(['Verdantglade', 'Cinder Ridge', 'Aqualis', 'Loong Haven', 'Aethyris', 'Harpadia', 'Ignis', 'Aeperis'])]


def O_CLS():
    return [[n, f'background-image:url({url(f"kit_class_{k}.png")})'] for n, k in (('Sorcerer', 354), ('Sage', 355), ('Knight', 352), ('Duelist', 353), ('Mage', 351), ('Warrior', 350))]


BOARDS = [('Home on the phone', [('Home_TodayPhone_L.dc.html', 'Home · phone · day', lambda: phone(''), 390, 844), ('Home_TodayPhone_D.dc.html', 'Home · phone · night', lambda: phone('dk'), 390, 844)])]
