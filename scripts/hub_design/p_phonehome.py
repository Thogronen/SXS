"""The home on a phone (user, 29 Dec): your house on top, your list under it on a sheet you slide up or down.
Opens halfway: today's goal and its steps. Up: the next days, what it brings, the everyday list. Down: the whole home, swiped sideways.
It runs the computer home's own code (p_life.home) under a phone layout (1 Jan): goals, ticks, events and numbers are the same ones. On the website both are one page (responsive.py).
The bar on top of the sheet and every row wear the place they are about (user, 1 Jan): your island for the map, the forge for gear, the shrine for skills."""
import json, os, re
import p_life as PL, p_one as O, core
from p_one import trim, url, css, world, SWITCHES, sheet, STATIONS, sbox, TOOL
from p_today import T_, CH, each, when
from p_wardrobe import SHIRT
I = lambda i: f'items/{i}'
Z = .86                         # size of the scene on the phone
HALF, UP, DOWN = 324, 92, 706   # where the top of the sheet stands
PAGES = [('FruitTree', 'Pets', 'Your pets'), ('items/42200', 'Skills', 'My skills'), ('equipment/20600', 'Gear', 'Your gear'), ('Desk', 'Relics', 'Your relics'), ('StatueOfGod', 'Prayer', 'Prayer'), ('GachaChest', 'Relic gacha', 'Aeonic Gacha: Relic gacha'),
         ('DiningTable', 'Companions', 'Telephone: Companions'), ('home/pot', 'Dishes', 'Alchemy Pot: Dishes'), ('VendingMachine', 'Ledger', 'Vendor Booth: Ledger'), ('kit_class_352.png', 'Tier list', 'Tier list'), ('', 'Wardrobe', 'Wardrobe'), ('Owl', 'Wiki', 'Owl: Wiki')]

CSS = """<style>
@property --p{syntax:'<number>';inherits:true;initial-value:0}@property --pd{syntax:'<number>';inherits:true;initial-value:0}
.R.fh{width:390px;height:844px;overflow:hidden;background:#5a93c4}.R.fh.dk{background:#16203a}.fh button{-webkit-tap-highlight-color:transparent}.fh .sc-interp{display:inline!important;font:inherit!important;color:inherit!important}
.fh .sea{position:absolute;inset:0 0 62px;overflow-x:auto;overflow-y:hidden;scrollbar-width:none;touch-action:pan-x}.fh .sea::-webkit-scrollbar{display:none}
.fh .wide{position:relative;width:calc(@Wpx*var(--hz,1));height:calc(var(--H,844px) - 62px);overflow:hidden;animation:adj linear both;animation-timeline:scroll(nearest inline)}@keyframes adj{from{--p:0}to{--p:1}}
.fh .lag{position:absolute;left:0;top:0;width:1440px;height:900px;zoom:calc(@Z*var(--hz,1));--pd:var(--p);transition:--pd .9s ease-in .15s,translate .34s cubic-bezier(.3,.8,.3,1);translate:0 var(--ty)}
.fh.drag .lag,.fh.drag .sheet{transition:none}.fh .see{--move:clamp(0,max(var(--p) - var(--pd),var(--pd) - var(--p))*30,1)}.fh .tip,.fh .tmr{display:none}.fh .nm,.fh .lfe span,.fh .pt2 span{display:none}
.fh .tpb{position:absolute;z-index:6;left:12px;right:12px;top:12px;display:flex;justify-content:space-between;pointer-events:none}.fh .tpb>*{pointer-events:auto;height:44px;border-radius:22px;background:var(--panel);color:var(--ink);box-shadow:0 3px 10px rgba(0,0,0,.22)}.fh .tpb a{display:flex;align-items:center;gap:8px;padding:0 17px 0 7px;text-decoration:none;white-space:nowrap}.fh .tpb a{min-width:0;max-width:300px}.fh .tpb .dte{flex:none;display:grid;justify-items:center;align-content:start;width:34px;height:34px;border-radius:10px;overflow:hidden;background:#fff;color:#2a2a2a;box-shadow:inset 0 0 0 1px #00000024;font:900 15px/20px 'M PLUS Rounded 1c'}.fh .tpb .dte small{width:100%;background:#c4454b;color:#fff;text-align:center;font:700 11px/14px 'Asap Condensed'}.fh .tpb a b{min-width:0;overflow:hidden;text-overflow:ellipsis;font:800 14.5px/17px 'M PLUS Rounded 1c'}.fh .tpb a small{display:block;font:600 13px/15px 'Asap Condensed';color:var(--muted)}.fh .tpb .e{position:relative;display:grid;place-items:center;width:44px}.fh .tpb .e>i{width:36px;height:36px;border-radius:50%;background:50%/cover}.fh .tpb .e u{position:absolute;right:-5px;top:-5px;min-width:20px;height:20px;padding:0 5px;border-radius:10px;background:#dfe55a;color:#2a2a2a;font:800 13px/20px 'M PLUS Rounded 1c';text-decoration:none;text-align:center;box-shadow:0 1px 3px rgba(0,0,0,.35)}.fh .lst{position:absolute;z-index:6;left:12px;right:12px;top:64px;display:flex;align-items:center;justify-content:space-between;height:46px;padding:0 16px;border-radius:15px;background:#b93b42;color:#fff;text-decoration:none;box-shadow:0 3px 10px rgba(0,0,0,.25);font:600 15px 'Asap Condensed'}.fh .lst b{font:800 15.5px 'M PLUS Rounded 1c'}.fh .evs small.red{color:#c4454b;font-weight:700}.fh.dk .evs small.red{color:#ee9292}
.R.fh{--shf:brightness(.25)}.R.fh.dk{--shf:none}.fh .pi{flex:none;display:block;background:50%/contain no-repeat}
.fh .sheet{position:absolute;z-index:7;left:0;right:0;bottom:62px;display:flex;flex-direction:column;background:var(--panel);color:var(--ink);border-radius:20px 20px 0 0;overflow:hidden;box-shadow:0 -5px 18px rgba(0,0,0,.25);transition:top .34s cubic-bezier(.3,.8,.3,1)}
.fh .top0{position:relative;flex:none;background:var(--pic);color:#f3f3ea;text-shadow:0 1px 3px #000,0 0 2px rgba(0,0,0,.8)}.fh .top0:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(22,25,27,.84),rgba(22,25,27,.42) 60%,rgba(22,25,27,.55))}.fh.dk .top0:before{background:linear-gradient(90deg,rgba(14,17,26,.9),rgba(14,17,32,.62) 60%,rgba(14,17,26,.7))}
.fh .hd{position:relative;height:76px;display:flex;align-items:center;gap:12px;padding:9px 16px 0 14px;touch-action:none;cursor:grab;user-select:none;text-align:left;width:100%}.fh.dk .bar{background:#202421}.fh .hd:before{content:"";position:absolute;left:calc(50% - 24px);top:7px;width:48px;height:4px;border-radius:2px;background:#f3f3eacc}
.fh .hd>i{width:42px;height:42px}.fh .hd div{flex:1;display:grid;gap:1px}.fh .hd small{font:600 14px/17px 'Asap Condensed';color:#eeeee6}.fh .hd b{font:900 19px/24px 'M PLUS Rounded 1c'}.fh .hd em{font:800 15px 'M PLUS Rounded 1c';font-style:normal;color:#e4e793}
.fh .wk{position:relative;display:grid;grid-template-columns:repeat(7,1fr);padding:0 8px 9px}.fh .wk button{display:grid;justify-items:center;align-content:center;gap:4px;height:62px;border-radius:11px;font:600 13px/14px 'Asap Condensed';color:#f3f3ea}.fh .wk .on{background:rgba(22,25,27,.62);color:#e4e793}.fh .wk i{width:30px;height:30px}
.fh .bd{flex:1;min-height:0;overflow-y:auto;overscroll-behavior:contain;scrollbar-width:none;padding-top:8px}.fh .bd::-webkit-scrollbar{display:none}
.fh h3{margin:0;font:900 17px/24px 'M PLUS Rounded 1c'}.fh .sh1{display:flex;align-items:center;justify-content:space-between;height:44px;padding:4px 16px 0}
.fh .rw{display:block;width:calc(100% - 16px);margin:0 8px 8px;padding:0;border-radius:12px;overflow:hidden;background:var(--chip);text-align:left;color:inherit}
.fh .gp{position:relative;display:flex;align-items:center;height:44px;color:#fff;background-repeat:no-repeat;text-shadow:0 1px 3px #000,0 0 2px rgba(0,0,0,.8);white-space:nowrap}.fh .gp:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(20,23,24,.86) 22%,rgba(20,23,24,.5) 46%,rgba(20,23,24,.14) 64%,rgba(20,23,24,.6) 92%)}.fh.dk .gp:before{background:linear-gradient(90deg,rgba(14,17,20,.9) 22%,rgba(14,17,26,.62) 46%,rgba(14,17,40,.36) 64%,rgba(14,17,20,.72) 92%)}.fh .gp>*{position:relative}.fh .tk{flex:1;min-width:0;display:flex;align-items:center;gap:11px;height:44px;padding-left:9px;color:inherit;text-align:left;text-shadow:inherit}.fh .gp a,.fh .gp small{flex:none;display:flex;align-items:center;height:44px;padding:0 11px;color:inherit;text-decoration:none;font:700 14px/18px 'Asap Condensed'}.fh .gp a{gap:5px}.fh .gp a:after{content:"";width:6px;height:6px;border:solid;border-width:2px 2px 0 0;rotate:45deg;margin-right:2px;opacity:.85}.fh .rw.wait{opacity:.5}.fh .rw.soon u{display:none}.fh .rw.soon .tk{padding-left:13px}.fh .rw.soon .its{padding-left:13px}
.fh .tk u{flex:none;display:grid;place-items:center;width:24px;height:24px;border-radius:7px;background:rgba(20,23,24,.45);box-shadow:inset 0 0 0 2px #d9d9d2;color:transparent;text-decoration:none}.fh .rw.on u,.fh .dly.on u{background:#2f7d5b;box-shadow:none;color:#fff}.fh .rw.on .its,.fh .rw.on .gp b{opacity:.5}
.fh .tk b{min-width:0;overflow:hidden;text-overflow:ellipsis;font:800 15.5px/24px 'M PLUS Rounded 1c'}
.fh .its{display:flex;flex-wrap:wrap;gap:4px 14px;padding:6px 11px 7px 44px}.fh .its span{display:flex;align-items:center;gap:5px;font:700 15px 'Asap Condensed'}.fh .its i{width:29px;height:29px}
.fh .by{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin:0 8px 10px}.fh .by p{display:grid;gap:1px;margin:0;padding:8px 0;border-radius:11px;background:var(--chip);text-align:center;font:600 13px/16px 'Asap Condensed';color:var(--muted)}.fh .by b{font:900 16px/20px 'M PLUS Rounded 1c';color:var(--ink)}.fh .by em{min-height:16px;font-style:normal;font-weight:700;color:#4f6f18}.fh.dk .by em{color:#b5d66b}.fh .dly{display:flex;align-items:center;gap:11px;width:100%;min-height:48px;padding:4px 16px 4px 17px;color:inherit;text-align:left}.fh .dly u{flex:none;display:grid;place-items:center;width:24px;height:24px;border-radius:7px;box-shadow:inset 0 0 0 2px var(--muted);color:transparent;text-decoration:none}.fh .dly span{flex:1;font:700 15px/19px 'Asap Condensed'}.fh .dly small{font:600 13.5px/17px 'Asap Condensed';color:var(--muted)}.fh .dly .im{flex:none;width:26px;height:26px}.fh .dly.on span{opacity:.5}
.fh .grp{border-top:1px solid var(--line);margin:0 0}.fh .gh{display:flex;align-items:center;gap:4px;width:100%;height:52px;padding:0 16px;color:inherit;text-align:left}.fh .gh b{flex:1;font:900 16px 'M PLUS Rounded 1c'}.fh .gh i{width:27px;height:27px}.fh .gh em{font:600 14.5px 'Asap Condensed';font-style:normal;color:var(--muted)}.fh .tch{flex:none;margin-left:5px;color:var(--muted);transition:rotate .2s}.fh .grp.op .tch{rotate:180deg}.fh .grp.op{padding-bottom:8px}
.fh .fin{display:grid;justify-items:center;gap:8px;padding:22px 20px 16px;text-align:center}.fh .fin b{font:900 18px 'M PLUS Rounded 1c'}.fh .mv{display:flex;justify-content:center;gap:10px;padding:4px 8px 12px}.fh .mv button{height:44px;padding:0 18px;border-radius:13px;background:var(--chip);color:var(--ink);font:800 15px 'M PLUS Rounded 1c'}.fh .mv .nx{background:#dfe55a;color:#2a2a2a}
.fh .bar{position:absolute;z-index:9;left:0;right:0;bottom:0;height:62px;display:grid;grid-template-columns:repeat(5,1fr);background:#2a2a2a;box-shadow:0 -1px 0 #444}.fh .bar>*{display:grid;justify-items:center;align-content:center;gap:2px;color:#c4c4bf;font:700 13px/15px 'Asap Condensed';text-decoration:none}.fh .bar .on{color:#e4e793}.fh .bar i,.fh .bar svg{width:28px;height:28px}.fh .bar .hsi{width:31px;height:30px;margin:-2px 0 0}.fh .bar .fce{width:26px;height:26px;margin:1px 0;border-radius:50%;background:#6d8096 var(--face,url(@FACE)) 50%/cover no-repeat;box-shadow:0 0 0 1.5px #c4c4bf}.fh .bar .on .fce{box-shadow:0 0 0 2px #e4e793}
.fh .veil2{position:absolute;z-index:8;inset:0 0 62px;width:100%;background:rgba(14,20,28,.5)}.fh .ps{position:absolute;z-index:8;left:0;right:0;bottom:62px;padding:16px 16px 18px;border-radius:20px 20px 0 0;background:var(--panel);color:var(--ink);animation:upp .26s cubic-bezier(.3,.8,.3,1)}@keyframes upp{from{translate:0 60px;opacity:0}}.fh .ps h4{margin:14px 0 8px;font:900 16px 'M PLUS Rounded 1c'}.fh .ps h4:first-child{margin-top:0}
.fh .op2{display:flex;flex-wrap:wrap;gap:8px}.fh .op2 button{display:flex;align-items:center;gap:7px;height:44px;padding:0 14px 0 8px;border-radius:13px;background:var(--chip);color:var(--ink);font:700 15px 'Asap Condensed'}.fh .op2 button.t{padding:0 16px}.fh .op2 i{width:28px;height:28px;border-radius:50%}.fh .op2 .on{background:#2a2a2a;color:#e4e793}.fh.dk .op2 .on{background:#e4e793;color:#262626}
.fh .pgs{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}.fh .pgs svg{width:40px;height:40px}.fh .pgs a,.fh .pgs button{display:grid;justify-items:center;align-content:end;gap:5px;height:94px;padding-bottom:9px;border-radius:15px;background:var(--chip);color:var(--ink);font:800 13px 'M PLUS Rounded 1c';text-decoration:none}.fh .pgs span{display:grid;place-items:center;height:56px}.fh .pgs em{display:block;background-repeat:no-repeat}
.fh .mr2x{display:flex;gap:9px;margin-top:9px}.fh .mr2x>*{flex:1;display:flex;align-items:center;justify-content:center;gap:8px;height:48px;border-radius:13px;background:var(--chip);color:var(--ink);font:800 14.5px 'M PLUS Rounded 1c';text-decoration:none;cursor:pointer}
.fh .evs a{display:flex;align-items:center;gap:13px;height:70px;border-top:1px solid var(--line);color:inherit;text-decoration:none}.fh .evs a:first-of-type{border:0}.fh .evs i{width:84px;height:52px;border-radius:10px;background:var(--chip) 50%/cover}.fh .evs .cal{justify-content:center;height:48px;margin-top:10px;border:0;border-radius:13px;background:var(--chip);font:800 14.5px 'M PLUS Rounded 1c'}.fh .evs .ic{display:grid;place-items:center}.fh .evs .ic u{width:36px;height:36px}.fh .evs b{display:block;font:800 16px/22px 'M PLUS Rounded 1c'}.fh .evs small{font:600 14.5px 'Asap Condensed';color:var(--muted)}
.fh button:focus-visible,.fh a:focus-visible{outline:2.5px solid #4a8fd0;outline-offset:-2px}.fh .tpb>div{display:flex;gap:9px;height:44px;background:none;box-shadow:none;border-radius:0;pointer-events:none}.fh .tpb>div>*{pointer-events:auto;height:44px;border-radius:22px;background:var(--panel);color:var(--ink);box-shadow:0 3px 10px rgba(0,0,0,.22)}.fh .tpb a.e{display:grid;padding:0}.fh .tpb .e>.hgl{width:30px;height:32px;border-radius:0;background:50%/contain no-repeat}.fh .tpb .e>small{position:absolute;left:50%;bottom:-9px;translate:-50% 0;padding:0 6px;border-radius:8px;background:#2a2a2a;color:#e4e793;font:700 11.5px/16px 'Asap Condensed';white-space:nowrap}.fh .tpb .e>small:empty{display:none}.fh .tpb .dte small{font:700 10.5px/13px 'Asap Condensed';color:#fff}
.fh .tpb .who{display:flex;align-items:center;gap:6px;min-width:0;padding:0 16px 0 6px;text-align:left;white-space:nowrap}.fh .who>i{flex:none;width:32px;height:32px;border-radius:50%}.fh .who b{min-width:0;margin-left:2px;overflow:hidden;text-overflow:ellipsis;font:800 14.5px/17px 'M PLUS Rounded 1c'}.fh .who small{display:block;overflow:hidden;text-overflow:ellipsis;font:600 13px/15px 'Asap Condensed';color:var(--muted)}.fh .ki{background-size:cover;background-position:50%;background-repeat:no-repeat}
.fh .ps.su{display:flex;flex-direction:column;max-height:calc(100% - 128px);padding:0;overflow:hidden}.fh .suh{flex:none;padding:12px 12px 11px;background:#2a2a2a;color:#ededea}.fh .sis{display:grid;grid-template-columns:repeat(8,1fr)}.fh .sis button{display:grid;place-items:center;height:44px}.fh .sis i{width:33px;height:33px;border-radius:50%}.fh .sis .on i{box-shadow:0 0 0 2px #2a2a2a,0 0 0 5px #e4e793}
.fh .scl{display:flex;gap:7px;margin-top:9px;overflow-x:auto;scrollbar-width:none}.fh .scl::-webkit-scrollbar{display:none}.fh .scl button{flex:none;display:flex;align-items:center;gap:6px;height:44px;padding:0 13px 0 8px;border-radius:12px;background:#454542;color:#ededea;font:700 15px 'Asap Condensed'}.fh .scl i{width:27px;height:27px}.fh .scl .on{background:#e4e793;color:#262626}.fh .scl:not(.sf):has(button:nth-child(3)) button{flex:1;flex-direction:column;justify-content:center;gap:2px;height:54px;padding:0;font-size:14px;line-height:16px}.fh .sf button{padding:0 14px}.fh .sf button:disabled{opacity:.4}
.fh .sub{flex:1;min-height:0;overflow-y:auto;overscroll-behavior:contain;scrollbar-width:none;padding:13px 12px 14px}.fh .sub::-webkit-scrollbar{display:none}.fh .ps.su h4{display:flex;align-items:baseline;margin:0 4px 8px}.fh .ps.su h4 em{margin-left:auto;font:700 14.5px 'Asap Condensed';color:var(--muted)}.fh .ps.su .sun+h4{margin-top:16px}
.fh .sg.yb{position:relative;display:flex;align-items:center;gap:7px;height:42px;padding:0 12px;cursor:pointer}.fh .sg.yb small{margin:0 auto 0 0;white-space:nowrap}.fh .yb input[type=date]{position:absolute;inset:0;width:100%;height:100%;padding:0;border:0;opacity:0;cursor:pointer}.fh .sg.yb b,.fh .sg.yb b span,.fh .yb input[type=text]{font:800 16px/24px 'M PLUS Rounded 1c'}.fh .yb .pen{color:var(--muted)}.fh .yb input[type=text]{width:44px;height:32px;padding:0;border:0;background:none;color:inherit;text-align:right}.fh .yb input[type=text]:focus{outline:0;border-radius:8px;background:var(--card);text-align:center}.fh .ybs{margin-bottom:14px}.fh .sun{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}.fh .sg.g5>span{gap:5px}.fh .sg{display:block;padding:7px 9px 8px;border-radius:13px;background:var(--chip);color:inherit;text-decoration:none}.fh .sg.all{grid-column:1/-1}.fh .sg small{display:block;margin-bottom:5px;font:700 13.5px/16px 'Asap Condensed';color:var(--muted)}.fh .sg>span{display:flex;gap:6px}.fh .sl,.fh .sl>*{display:block;width:34px;height:34px}.fh .sl>.e0,.fh .sl>.rgi.emp{box-sizing:border-box;background:none!important;border:2px dashed #9a988f;border-radius:50%;outline:0}
.fh .rl5{display:grid;grid-template-columns:repeat(5,auto);justify-content:space-between}.fh .rl5 span{display:grid;grid-template-columns:30px 30px;gap:3px}.fh .rl5 .sl,.fh .rl5 .sl>*{width:30px;height:30px}.fh .sl>.rgi{position:relative;background:50%/contain no-repeat}.fh .g5 .sl,.fh .g5 .sl>*{width:28px}.fh .g5 .sl>.e0{height:28px;margin-top:3px}.fh .sl .ico{position:absolute;inset:8.5%;border-radius:50%;background-size:cover;background-position:50%}
.fh .src{display:block;margin-bottom:7px;padding:9px 11px 10px;border-radius:13px;background:var(--chip);color:inherit;text-decoration:none}.fh .srt{display:flex;align-items:center;gap:6px;font:800 15px 'M PLUS Rounded 1c'}.fh .srt b:first-child{flex:1;font:800 15.5px/22px 'M PLUS Rounded 1c'}.fh .sr8{display:flex;justify-content:space-between;margin-top:7px}.fh .sr8>i{position:relative;width:38px;height:38px;background:50%/contain no-repeat}.fh .sr8>i:nth-child(5){margin-left:8px}.fh .sr8 i>i{position:absolute;inset:8.5%;border-radius:50%;background:#24222e url(@SUS) 0 0/2000% auto no-repeat}.fh .sr8 .gr{filter:grayscale(1) opacity(.5)}
.fh .sgr{display:flex;align-items:center;gap:10px;height:46px;box-sizing:border-box;padding:0 12px}.fh .sgr small{font:700 14px 'Asap Condensed';color:var(--muted)}.fh .sgr b{margin-left:auto;font:700 15px 'Asap Condensed'}.fh .smk{display:block;height:46px;border:2px dashed #9a988f;box-sizing:border-box;border-radius:13px;color:inherit;text-align:center;text-decoration:none;font:800 14.5px/42px 'M PLUS Rounded 1c'}
</style>"""
# a step of the plan (its key in goals.py): where you do it, the door there (links.json), the picture behind it
PLACE = {'m': ('Map', 'Map', ''), 'g': ('Gear', 'Your gear', ('forge_room.webp', 'right -11px top -115px/max(700px,100%)')), 's': ('Skills', 'My skills', ('skills_shrine_day.jpg', 'right -53px top -335px/800px')),
         'p': ('Fantomons', 'Your pets', ('pets_hill_day.jpg', 'right -446px top -32px/1300px')), 'y': ('Goddess Statue', 'Prayer', ('pray_bg2.jpg', '10% -545px/max(560px,100%)')), 'l': ('You', 'Open your profile', ('home_places.webp', '60% 0/112%'))}
SV = lambda p, w=2.4: f'<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{p}</svg>'
HOUSE_, DOTS = SV('<path d="M3.500 11.500 12 4l8.500 7.500M6 10v9.500h12V10M10 19.500v-5h4v5"/>'), SV('<path d="M5 12h.01M12 12h.01M19 12h.01"/>', 4.4)
LENS = SV('<circle cx="10.500" cy="10.500" r="6.500"/><path d="M15.500 15.500 21 21"/>', 2.8).replace('"28"', '"20"')
YOUI = SV('<circle cx="12" cy="8" r="4"/><path d="M4.500 20c.8-4 3.800-6 7.500-6s6.700 2 7.500 6"/>')
ROWH = ('<div class="{{x.rc}}"><div class="gp" style="{{x.bg}}"><button class="tk" onClick="{{x.go}}" disabled="{{x.off}}" aria-pressed="{{x.on}}" aria-label="{{x.al}}"><u>' + T_.format(16) + '</u><b>{{x.t}}</b></button>' + ''.join(when(f'x.d{k}', f'<a href="#" aria-label="{d}">{w}</a>') for k, (w, d, _) in PLACE.items()) + when('x.dx', '<small>{{x.w}}</small>')
        + '</div>' + when('x.has', '<div class="its">' + each('x.it', 'k', '<span title="{{k.n}}"><i class="pi" style="{{k.st}}"></i>{{k.t}}</span>') + '</div>') + '</div>')


def piece(p):
    if not p: return f'<em style="width:44px;height:40px;filter:var(--shf);background:url({url("wd_shirt.png")}) 50%/contain no-repeat"></em>'
    if p == 'home/pot': return f'<em style="width:46px;height:50px;background:url({url("home_piece_Danlu.png")}) 50%/contain no-repeat"></em>'
    if '/' in p or '.' in p: return f'<em style="width:48px;height:48px;background:url({url(p) if "." in p else trim(p)}) 50%/contain no-repeat"></em>'
    u, pos, sw, sh = sheet(False); x0, y0, x1, y1 = sbox(p); w, h = x1 - x0, y1 - y0; k = min(52 / h, 66 / w)
    return f'<em style="width:{w * k:.1f}px;height:{h * k:.1f}px;background-image:url({u});background-size:{sw * k:.1f}px {sh * k:.1f}px;background-position:-{pos[p] * k:.1f}px 0"></em>'


def alive():
    """You and your pet on the scene, as on the big home (p_life.home), whose script moves them"""
    fr = PL.rd('front.json')
    y = PL.NTF + '<button class="lfe" ref="{{lifeRef}}" aria-label="You"><canvas width="350" height="325"></canvas><i></i><span>You</span></button><button class="pt2" ref="{{petRef}}" aria-label="{{petN}}, your pet"><canvas width="240" height="240"></canvas><i></i><span>{{petN}}</span></button>'
    return y + ''.join(f'<i class="lfr" data-k="{k}" style="left:{x}px;top:{t}px;width:{w}px;height:{h}px;background-image:url({url(f"hl_front_{k}.png")})"></i>' for k, (x, t, w, h) in fr.items())


def setups():
    """What opens behind your island and class (user, 1 Jan): the choice on top, what you use, then the best setups there. A phone's version of the bar and card of the computer home."""
    from p_setup import PEN, DAYIN
    slot = lambda inner: '<span class="sl" title="{{q.n}}">' + inner + '</span>'; im = '<i class="im {{q.cls}}"></i>'
    ring = '<span class="{{q.ring}}"><i class="{{q.pic}}"></i></span>'
    group = lambda n, door, lst, inner, c='': f'<a class="sg {c}" href="#" aria-label="{door}"><small>{n}</small><span>' + each(lst, 'q', slot(inner)) + '</span></a>'
    return ('<section class="ps su"><div class="suh"><div class="sis">' + each('isls', 'q', '<button class="{{q.cls}}" onClick="{{q.go}}" aria-label="{{q.n}}" title="{{q.n}}"><i class="ki {{q.im}}"></i></button>') + '</div><div class="scl">'
            + each('clss', 'q', '<button class="{{q.cls}}" onClick="{{q.go}}"><i class="im {{q.im}}"></i>{{q.n}}</button>') + '</div><div class="scl sf">' + each('suO', 'q', '<button class="{{q.c}}" onClick="{{q.go}}" disabled="{{q.off}}">{{q.n}}</button>') + '</div></div>'
            '<div class="sub"><div class="sun ybs"><label class="sg yb"><small>Level</small><b>70</b>' + PEN + '</label><label class="sg yb"><small>Server day</small><b>{{srvD}}</b>' + PEN + DAYIN + '</label></div><h4>You use now<em>Power {{power}}</em></h4><div class="sun">' + group('Techniques', 'My skills', 'techs2', ring) + group('Charms', 'My skills', 'charms2', ring) + group('Gear', 'Your gear', 'worn', im, 'g5') + group('Pets', 'Your pets', 'pets2', im) + '<a class="sg all" href="#" aria-label="Your relics"><small>Relics</small><div class="rl5">' + each('relics', 'e', '<div title="{{e.n}}"><span>' + each('e.list', 'q', slot(im)) + '</span></div>') + '</div></a>' + '</div>'
            '<h4>{{suB}}</h4>' + each('suR', 'r', '<a class="src" href="#" onClick="{{r.go}}" aria-label="My skills"><span class="srt"><b>{{r.n}}</b><b class="{{r.tc}}">{{r.t}}</b>{{r.v}}</span><span class="sr8">' + each('r.k', 'k', '<i class="{{k.c}}"><i style="{{k.st}}"></i></i>') + '</span></a>')
            + when('suG', '<a class="src sgr" href="#" aria-label="Your gear"><small>Gear sets</small><b>{{suG}}</b></a>') + '<a class="smk" href="#" onClick="{{suNew}}" aria-label="My skills">+ Make your own</a></div></section>')


LOGIC = """
// the setups of the Skills page and the gear sets of the Gear page, best first (home_setups.py); a tap hands the choice to the Skills page, as the tier list does
const SUR = @SUR, SUP = @SUP, SUG = @SUG, SUK = @SUK, SUL = [0, 1, 3, 2], TIER = v => v <= 0 ? 'X' : v >= 90 ? 'S' : v >= 80 ? 'A' : v >= 70 ? 'B' : v >= 45 ? 'C' : 'F', GIVE = o => { try { localStorage.setItem('sxs.spell.open', JSON.stringify(o)); } catch {} };
// the phone. How long the Starfrost Fete still runs (18 December, 21 days); its page asks where you came from
const FE = 21 - Math.floor((Date.now() - Date.UTC(2026, 11, 18)) / 864e5), FEL = FE > 0 && FE < 3;
try { localStorage.setItem('sxs.from', 'home'); } catch {}
const PHT = () => window.PHH ? PHH() : 844, PTOP = { up: @UP, get half() { return Math.round(Math.min(@HALF, PHT() * .384)); }, get down() { return PHT() - 844 + @DOWN; } }, PLIFT = y => { const h = PTOP.half; return y <= h ? -@Y0 : -@Y0 + (y - h) / (PTOP.down - h) * (@Y0 - @Y1); };
// the picture of a goal or a step: the island it is on, or the place where you do it
const PISL = @PISL, PPIC = @PPIC, EVART = @EVART, PBIG = @PBIG, KINDS = [[/^Gear/, 'g'], [/^Skills/, 's'], [/Fantomon/, 'p'], [/^Pray/, 'y'], [/^(Gather|Get|Clear)/, 'm']], KINDOF = t => (KINDS.find(k => k[0].test(t)) || D.isl.some(x => t.startsWith(x.n)) && [0, 'm'] || [0, 'l'])[1];
class Component extends Page {
  constructor(p) { super(p); Object.assign(this.state, { hpos: 'half', pan: '', dayo: false, weeko: false }); addEventListener('phonefit', () => this.forceUpdate()); }
  // it opens on the house, on the right of the scene
  sea = e => { if (e && this.se !== e) { this.se = e; const go = () => { e.scrollLeft = 9999; }; go(); requestAnimationFrame(go); setTimeout(go, 300); } };
  // the sheet follows your finger and settles on the nearest of its three places; a tap opens or closes it
  grip = e => { if (!e || this.gr === e) return; this.gr = e; const sh = e.closest('.sheet'), R = e.closest('.R'), lag = R.querySelector('.lag'); let y0, t0, y, v, ly;
    e.addEventListener('pointerdown', q => { y0 = ly = q.clientY; t0 = y = PTOP[this.state.hpos]; v = 0; this.sc = R.getBoundingClientRect().height / PHT() || 1; e.setPointerCapture(q.pointerId); });
    e.addEventListener('pointermove', q => { if (y0 == null) return; if (Math.abs(q.clientY - y0) > 5) R.classList.add('drag'); v = q.clientY - ly || v; ly = q.clientY; y = Math.max(PTOP.up, Math.min(PTOP.down, t0 + (q.clientY - y0) / this.sc)); if (R.classList.contains('drag')) { sh.style.top = y + 'px'; lag.style.setProperty('--ty', PLIFT(y) + 'px'); } });
    const end = () => { if (y0 == null) return; const moved = R.classList.contains('drag'), was = this.state.hpos; y0 = null; R.classList.remove('drag'); const K = ['up', 'half', 'down']; let to;
      if (!moved) to = was === 'half' ? 'up' : 'half'; else { to = K.reduce((a, b) => Math.abs(PTOP[b] - y) < Math.abs(PTOP[a] - y) ? b : a); if (to === was && Math.abs(y - t0) > 40) to = K[Math.max(0, Math.min(2, K.indexOf(was) + Math.sign(y - t0)))]; }
      sh.style.top = PTOP[to] + 'px'; lag.style.setProperty('--ty', PLIFT(PTOP[to]) + 'px'); this.go(to); };
    e.addEventListener('pointerup', end); e.addEventListener('pointercancel', end); e.addEventListener('keydown', q => { if (q.key === 'Enter' || q.key === ' ') { q.preventDefault(); this.go(this.state.hpos === 'half' ? 'up' : 'half'); } }); };
  go(hpos) { this.setState({ hpos, ...(hpos !== 'up' ? { dsel: 0 } : {}) }); }
  isle(t) { const A = GL.areas, n = t && D.isl.findIndex(x => t.includes(x.n)); return PISL[n >= 0 && t ? n : Math.max(0, D.isl.findIndex(x => (A[this.state.gl.m] || A[A.length - 1]).startsWith(x.n)))]; }
  // island, class and fight on top, then the best setups for them
  setups(s, V) { const EV = this.evs(s), nm = e => e[4] >= 0 ? D.cru.n[e[4]] : e[5], opt = (n, f, ev, off) => ({ n, off: !!off, c: s.f === f && (f !== 2 || s.ev === ev) ? 'on' : '', go: () => this.put({ f, ...(f === 2 ? { ev } : {}), open: '' }) }), c = s.isl ? s.cls : s.cls < 2 ? 0 : 2, no = new Set(LSJ('sxs.skills.no', [])), to = { i: s.isl, l: @LINES[SUL[c]], f: [2, 1, 3, 4][s.f] };
    const O = [opt('Bosses', 0), opt('Map', 1), opt('Arena', 3, 0, !s.isl), ...EV.map((e, i) => opt(nm(e), 2, i))], on = O.find(x => x.c) || O[0], k = ['boss', 'packs', SUK[on.n], ''][s.f];
    return { suI: s.isl, suF: on.n, suO: O, suB: (SUR[s.isl][c][s.f].some(q => q[1] > 0) ? 'Best' : 'Setups') + (s.f === 1 ? ' for the ' + D.isl[s.isl].n + ' map' : ' for ' + ['bosses', '', on.n, 'the Arena'][s.f] + ' on ' + D.isl[s.isl].n), suG: s.isl > 1 && SUG[c][k] || '', suNew: () => GIVE({ ...to, n: '', s: Array(8).fill(0) }),
      suR: SUR[s.isl][c][s.f].map(([n, v, l]) => ({ n, v, t: TIER(v), tc: 'nr tv' + (TIER(v) === 'F' ? 'C' : TIER(v)), go: () => GIVE({ ...to, n }), k: l.map(x => ({ c: 'qr' + SUP[x][0] + (no.has(x) ? ' gr' : ''), st: SUP[x][1] })) })) }; }
  renderVals() { const V = super.renderVals(), s = this.state, up = s.hpos === 'up', at = V.days.findIndex(d => d.on === 'true'), d = V.days[at] || V.days[0], today = at < 1, set = o => () => this.setState(o), n = V.gsteps.filter(x => x.on === 'true').length, pan = k => set({ pan: s.pan === k ? '' : k });
    const bg = (k, t) => 'background:' + (k === 'm' ? `url(${this.isle(t)}) 50% 42%/cover` : PPIC[k]) + ' no-repeat', hk = KINDOF(d.t), list = (g, k) => ({ n: g.n, w: g.w, c: 'grp' + (s[k] ? ' op' : ''), o: String(s[k]), open: s[k], go: set({ [k]: !s[k] }), rows: g.rows.map(r => ({ ...r, c: 'dly' + (r.y ? ' on' : ''), on: String(r.y) })) });
    return { ...V, ...this.setups(s, V), pSet: s.pan === 'set', goSet: pan('set'), seaRef: this.sea, gripRef: this.grip, top: `top:${PTOP[s.hpos]}px`, ty: `--ty:${PLIFT(PTOP[s.hpos])}px`, up, pday: today ? 'Today' : new Date((TODAY_ + at) * DAYMS).toLocaleDateString('en-GB', { weekday: 'long', timeZone: 'UTC' }),
      aim: d.t, aimI: d.im, count: today ? n + ' of ' + V.gsteps.length : '', hdBg: '--pic:' + (hk === 'm' ? `url(${this.isle(d.t)}) 50% 40%/cover` : hk === 'l' ? `url(${this.isle()}) 50% 40%/cover` : PBIG[hk]), week: V.days.map(x => ({ ...x, c: x.on === 'true' ? 'on' : '' })),
      steps: V.gsteps.map(x => { const k = x.k[0] === 'f' ? 'm' : x.k === 'w' ? 'p' : x.k === 'r' ? 'l' : x.k, o = { }; 'mgspyl'.split('').forEach(q => { o['d' + q] = q === k; }); return { ...x, ...o, dx: false, bg: bg(k, x.t), has: x.it.length > 0, rc: 'rw' + (x.on === 'true' ? ' on' : !today ? ' soon' : x.off ? ' wait' : '') }; }),
      fin: today && n === V.gsteps.length, lists: up && today ? [list(V.groups[0], 'dayo'), list(V.groups[1], 'weeko')] : [],
      evs: V.running.map(e => ({ ...e, st: EVART[e.im.slice(3)] || '', pic: !!EVART[e.im.slice(3)], ico: !EVART[e.im.slice(3)] })), calD: new Date(TODAY_ * DAYMS).getUTCDate(), calM: new Date(TODAY_ * DAYMS).toLocaleDateString('en-GB', { month: 'short', timeZone: 'UTC' }), evN: V.running.length, hasEv: V.running.length > 0, feL: FEL, feT: 'Starfrost Fete ' + (FE === 1 ? 'ends today' : 'ends tomorrow'),
      pan: !!s.pan, shutP: set({ pan: '' }), pEv: s.pan === 'ev', pMore: s.pan === 'more', goEv: pan('ev'), goMore: pan('more'), goHome: () => { this.setState({ pan: '' }); this.go('half'); }, hC: s.pan === 'more' ? '' : 'on', mC: s.pan === 'more' ? 'on' : '' }; }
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


def icons(c):
    """Of the computer home's styles only the game's icons and you and your pet in the house: its panels have names the phone uses too"""
    keep = re.compile(r'\.(?:im|i\d+|kc\d|kem|ke\d+|m\d+|x\d+|y\d+|cha|qr\d|qry|lfe|pt2|lfr)(?![\w-])')
    return ''.join(f'{s}{{{b}}}' for s, b in re.findall(r'([^{}]+)\{([^{}]*)\}', re.sub(r'/\*.*?\*/', '', c, flags=re.S)) if any(keep.match(p.strip()) or '.lfr' in p for p in s.split(',')) and '@' not in s)


def phone(th):
    import links, p_eventpages as EP                                # here, because those pages use this one
    h = PL.home(th); cut = h.index('<!--SCRIPT-->'); js = h[cut + 13:]; sty = icons(''.join(re.findall(r'<style>(.*?)</style>', h[:cut], re.S)))
    js = js.replace('class Component extends DCLogic {', 'class Page extends DCLogic {', 1).replace('Component.prototype', 'Page.prototype')
    to = {q['board']: q['phone'] for q in links.D['pages'].values() if q.get('board') and q.get('phone')} | {'Map_Gather': 'Gather_Phone'}
    js = re.sub(r'\b(%s)_([LD])\.dc\.html' % '|'.join(to), lambda m: f'{to[m[1]]}_{m[2]}.dc.html', js)
    w = world(); i = w.index('<span class="nm"'); w = w[:i] + alive() + w[i:]
    # the website has a painting of every island (newstart.py); on the canvas the posters it has
    isl = [f'start/isle{n}.avif' for n in range(8)] if core.MODE.get('site') else [url(f'poster_isle{n}.jpg') for n in (12, 12, 13, 14, 14, 14, 14, 14)]
    pic = {k: f'url({url(v[2][0])}) {v[2][1]}' for k, v in PLACE.items() if v[2]}; big = {'g': '50% 62%/cover', 's': '50% 88%/cover', 'p': '100% 6%/1800px', 'y': '50% 80%/cover'}
    art = {'i3006': f'background-image:url({url("poster_fete.jpg")})'}
    for Es in EP.EVENTS:
        for E in EP.shown(Es):
            q = next(q for q in links.D['pages'].values() if q.get('phone') == E['key'] + '_Phone'); ims = q['events']
            for im in ims[len([1 for x in art if x in ims]):][:1]: art[im] = f'background-image:url({url(EP.pic(E)[1])});background-position:{EP.FACE_AT}'
    face = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'face.js'), encoding='utf-8').read().replace('@FS', FS[0]).replace('@FX', FS[1]).replace('@FY', FS[2])
    js += '\n' + face + 'FACE.draw(); YOU.on(() => FACE.draw());\n' + LOGIC      # your head on the You button, kept for the other pages
    for a, b in (('@PISL', json.dumps(isl)), ('@PPIC', json.dumps(pic)), ('@PBIG', json.dumps({k: f'url({url(PLACE[k][2][0])}) {v}' for k, v in big.items()})), ('@EVART', json.dumps(art)), ('@HALF', str(HALF)), ('@UP', str(UP)), ('@DOWN', str(DOWN)), ('@Y0', '152'), ('@Y1', '0')): js = js.replace(a, b)
    ev = when('e.pic', '<i style="{{e.st}}"></i>') + when('e.ico', '<i class="ic"><u class="{{e.im}}"></u></i>') + '<div><b>{{e.n}}</b><small>{{e.d}}</small></div>'
    evs = each('evs', 'e', links.event_links('e', ev) + when('e.np', f'<a href="#" aria-label="Calendar">{ev}</a>'))
    lst = each('lists', 'g', '<section class="{{g.c}}"><button class="gh" onClick="{{g.go}}" aria-expanded="{{g.o}}"><b>{{g.n}}</b><em>{{g.w}}</em>' + CH + '</button>' + when('g.open', '<div>' + each('g.rows', 'r', '<button class="{{r.c}}" onClick="{{r.go}}" aria-pressed="{{r.on}}"><u>' + T_.format(16) + '</u><span>{{r.n}}</span><small>{{r.w}}</small>' + each('r.pays', 'p', '<i class="im {{p}}"></i>') + '</button>') + '</div>') + '</section>')
    import home_setups as HS, tiers
    rec, pos, sh = HS.skills(); ev_ = {n: e[0] for e in __import__('p_forge').EVENTS for n in e[1:3] if n not in ('Crucible of Hieromon', 'Guild boss', '8:00 to 22:00', 'During the Chaos Invasion')}
    lines = HS.lines()
    for a, b in (('@SUR', rec), ('@SUP', pos), ('@SUG', HS.gear()), ('@SUK', ev_), ('@LINES', lines)): js = js.replace(a, json.dumps(b, ensure_ascii=False, separators=(',', ':')))
    sty += tiers.CSS + ''.join(f'.fh .ki{k}{{background-image:url({url(f"kit_isl_{n}.png")})}}' for k, n in enumerate((1, 2, 3, 4, 7, 9, 11, 12)))
    return css() + f'<style>{sty}</style>' + CSS.replace('@SUS', sh).replace('@FACE', url('face_you.webp')).replace('@W', str(round(1440 * Z))).replace('@Z', str(Z)) + (
        f'<div class="R fh {th or "lt"}">{SWITCHES}<div class="sea" ref="{{{{seaRef}}}}" tabindex="0" aria-label="Your home, swipe sideways"><div class="wide"><div class="lag" inert style="{{{{ty}}}}"><div class="see hw">{w}</div></div></div></div>'
        '<div class="tpb"><button class="who" onClick="{{goSet}}" aria-expanded="{{pSet}}" aria-label="Your setups: island, class and fight"><i class="ki ki{{suI}}"></i><i class="im {{clsIm}}"></i><b>{{clsN}}<small>{{suF}}</small></b></button><div><a class="e" href="#" aria-label="Calendar"><i class="hgl" style="background-image:url(' + trim('events/209/Activity_ServerPreview') + ')"></i><small>{{nxD}}</small></a>' + when('hasEv', '<button class="e" onClick="{{goEv}}" aria-label="Events"><i style="background-image:url(' + url('poster_fete.jpg') + ')"></i><u>{{evN}}</u></button>') + '</div>' + '</div>'
        + when('feL', '<a class="lst" href="#" aria-label="Event page"><b>{{feT}}</b><span>Buy your stuff</span></a>')
        + '<section class="sheet" style="{{top}}" aria-label="Your plan"><div class="top0" style="{{hdBg}}"><button class="hd" ref="{{gripRef}}" aria-label="Slide the list up or down"><i class="pi" style="{{aimI}}"></i><div><small>{{pday}}</small><b>{{aim}}</b></div><em>{{count}}</em></button>'
        + when('up', '<div class="wk">' + each('week', 'd', '<button class="{{d.c}}" onClick="{{d.go}}" aria-label="{{d.t}}"><i class="pi" style="{{d.im}}"></i>{{d.d}}</button>') + '</div>')
        + '</div><div class="bd">' + when('fin', '<div class="fin"><b>All done for today</b></div>') + when('gnext', '<div class="mv"><button class="nx" onClick="{{gahead}}">Start the next day</button></div>')
        + each('steps', 'x', ROWH) + when('gundo', '<div class="mv"><button onClick="{{gback}}">Undo</button></div>') + '<div class="sh1"><h3>{{dnT}}</h3></div><div class="by">' + each('dn', 'q', '<p>{{q.n}}<b>{{q.v}}</b><em>{{q.g}}</em></p>') + '</div>' + lst
        + '</div></section>'
        + when('pan', '<button class="veil2" onClick="{{shutP}}" aria-label="Close"></button>')
        + when('pSet', setups())
        + when('pEv', f'<section class="ps evs"><h4>Events</h4>{evs}<a href="#" class="cal" aria-label="Calendar">Open the calendar</a></section>')
        + when('pMore', f'<section class="ps">{more(LENS, '<label for="nt">Day or night</label>')}</section>') + bar('home') + '</div>'
    ) + '<!--SCRIPT-->' + FACEJS + js


BOARDS = [('Home on the phone', [('Home_TodayPhone_L.dc.html', 'Home · phone · day', lambda: phone(''), 390, 844), ('Home_TodayPhone_D.dc.html', 'Home · phone · night', lambda: phone('dk'), 390, 844)])]
