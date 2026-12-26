"""You, at home and in your profile, on both boards; the profile board opens with the profile.
The character and the wings are the game's own rig drawn live (rig_export.py, rig.js), so they move at the speed of your screen. life.js: where you go at home.
You, in two places. Profile: your character with wings at their real size, running off the sides, from the front and from behind. Home: your character living in the house, at the game's own size and spots.
Art: home_life.py (activities), front.py (furniture in front of you), wings.py and wings_back.py (wings)."""
import base64, json, os
import p_setup as PS, weapons_home as WH
from p_one import url
from p_wardrobe import SHIRT
import core
from rigcut import live
HERE = os.path.dirname(os.path.abspath(__file__)); rd = lambda f: json.load(open(os.path.join(HERE, f), encoding='utf-8'))
def once(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:80]); return s.replace(a, b)

txt = lambda f: open(os.path.join(HERE, f), encoding='utf-8').read()
LOOKS = [('a', 'Reverie Parade'), ('b', 'Dustfire Ranger'), ('c', 'Bamboo Breeze')]
NTF = '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="hlnt" color-interpolation-filters="sRGB"><feColorMatrix values=".6 0 0 0 0 0 .66 0 0 0 0 0 .9 0 0 0 0 0 1 0"/></filter></svg>'
def home(th='', open_=False):
    s = PS.home2(th); FR = rd('front.json')
    css = """<style>.lfe{position:absolute;left:0;top:0;width:0;height:0;z-index:2;display:block;border:0;padding:0;background:none;cursor:pointer;will-change:transform}.lfe>canvas{position:absolute;left:-70px;top:-90px;width:140px;height:130px;pointer-events:none}.lfe>i{position:absolute}
.lfe:focus-visible{outline:none}.lfe>span{position:absolute;z-index:5;left:0;top:-52px;translate:-50% -100%;padding:4px 11px;border-radius:999px;background:var(--card);color:var(--ink);box-shadow:0 3px 10px rgba(0,0,0,.3);white-space:nowrap;font:800 14px/20px 'M PLUS Rounded 1c';opacity:0;pointer-events:none;transition:opacity .18s}.lfe:hover>span,.lfe:focus-visible>span{opacity:1}
.pt2{position:absolute;left:0;top:0;width:0;height:0;z-index:2;display:block;border:0;padding:0;background:none;cursor:pointer;will-change:transform}.pt2>canvas{position:absolute;left:-40px;top:-66px;width:80px;height:80px;pointer-events:none}.pt2>i{position:absolute}.pt2>span{position:absolute;left:0;top:-46px;translate:-50% -100%;padding:3px 10px;border-radius:999px;background:var(--card);color:var(--ink);box-shadow:0 3px 10px rgba(0,0,0,.3);white-space:nowrap;font:800 13px/18px 'M PLUS Rounded 1c';opacity:0;pointer-events:none;transition:opacity .18s}.pt2:hover>span,.pt2:focus-visible>span,.pt2.hi>span{opacity:1}.pt2:focus-visible{outline:none}
.lfr{position:absolute;z-index:3;pointer-events:none;visibility:hidden;background-size:100% 100%}.R.dk:not(:has(#nt:checked)) .lfr,.R.lt:has(#nt:checked) .lfr{filter:url(#hlnt)}.hw .nm,.hw .tmr{z-index:4}</style>"""
    you = NTF + '<button class="lfe" ref="{{lifeRef}}" onClick="{{openMe}}" aria-label="Your profile"><canvas width="350" height="325"></canvas><i></i><span>Profile</span></button><button class="pt2" ref="{{petRef}}" aria-label="{{petN}}, your pet"><canvas width="240" height="240"></canvas><i></i><span>{{petN}}</span></button>' + ''.join(f'<i class="lfr" data-k="{k}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background-image:url({url(f"hl_front_{k}.png")})"></i>' for k, (x, y, w, h) in FR.items())
    x, y, w, h = rd('rack.json'); css = css.replace('</style>', f'.wrk{{position:absolute;z-index:1;left:{x}px;top:{y}px;width:{w}px;height:{h}px;pointer-events:none;background:url({url("wr_rack.webp")}) 0 0/600% 100%}}' + ''.join(f'.wrk.k{k}{{background-position:{k * 20}% 0}}' for k in range(6)) + '.wrb{position:absolute;z-index:2;left:1157px;top:446px;width:20px;height:54px;border-radius:8px}.wrb:hover+.wrk{filter:brightness(1.12)}.wrb:hover~.nmg,.wrb:focus-visible~.nmg{--on:1}.wrb:focus-visible{outline:2px solid #dfe55a}.R.dk:not(:has(#nt:checked)) .wrk,.R.lt:has(#nt:checked) .wrk{filter:url(#hlnt)}</style>')
    you += '<a class="wrb" href="#" aria-label="Your gear"></a><i class="{{rackC}}"></i><span class="nm nmg" style="left:1205px;top:462px">Gear</span>'
    i = s.index('<span class="nm"'); s = s[:i] + you + s[i:]
    code = f"{live(bed=True, arms=True)}const PETRIG = {txt('pets_live.json')};\nconst ARMS = {json.dumps([WH.CLASS[c] for c in PS.ORDER])};\n{txt('life.js').replace('@HX', '70').replace('@HY', '90')}\n"
    s = once(s, 'class Component extends DCLogic {', code + """class Component extends DCLogic {
  life = e => { if (this.lf && this.lf.el !== e) { this.lf.stop(); this.lf = null; } if (e && !this.lf) this.lf = window.__life = new Life(e, %s, () => YOU.now()); };
  pet = e => { if (this.pp_ && this.pp_.el !== e) { this.pp_.stop(); this.pp_ = null; } if (e && !this.pp_) this.pp_ = window.__pet = new Stroller(e, () => window.__life, () => this.now(this.state).pets[0]); };
  face = e => { if (this.pt) { this.pt.stop(); this.pt = null; } if (e) this.pt = window.__face = new Portrait(e, () => [YOU.now(), this.state.back, ARMS[+CLSIM(this.state.isl, this.state.cls).slice(2)]]); };""" % ('true' if th else 'false'))
    s, c2 = avatar(s, open_); s, c3 = worn(s); s = css + c2 + c3 + s
    import skill_pick as SP
    c4, s = SP.swap(once(s, 'return { gcs, ', "return { gcs, lifeRef: this.life, petRef: this.pet, petN: D.pp[N.pets[0]].n, faceRef: this.face, rackC: 'wrk k' + (+CLSIM(s.isl, s.cls).slice(2)), nog: 'bf fa', turn: () => this.setState({ back: !s.back }), turnT: s.back ? 'See your front' : 'See your back', "))
    return c4 + doors(s)

TURN = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 9.500C18.500 7.400 15.500 6 12 6c-5 0-9 2.500-9 5.500S7 17 12 17"/><path d="M9.500 14l3 3-3 3"/><path d="M20.800 12.500c-.6 1.700-2.200 3-4.300 3.800"/></svg>'
def avatar(s, open_):
    """Your own character in the profile, in what you wear, with the gear around it. You stand on the ground line above the Techniques."""
    css = '<style>.whl .wl{overflow:hidden}.wl>*{position:relative;z-index:2}.wl>.me2{position:absolute;z-index:1;inset:0;pointer-events:none}.me2 canvas{position:absolute;left:0;top:0;width:540px;height:600px}.me2 i{position:absolute}.me2 .bf{display:none}.nogl canvas{display:none}.nogl .bf{display:block;left:85px;top:27px;width:370px;height:480px;background-size:100% 100%}.me2 .sha{left:180px;top:459px;width:180px;height:31px;border-radius:50%;background:radial-gradient(closest-side,rgba(10,12,24,.6),transparent)}.me2:after{content:"";position:absolute;left:0;right:0;top:0;height:96px;background:linear-gradient(rgba(30,30,33,.86) 55%,transparent)}'
    for k, _ in LOOKS: css += f'.nogl .f{k}{{background-image:url({url(f"pf_front_{k}.webp")})}}'
    # gear on the game's own dark plates: ring in the colour of its rarity, the level on a tag
    css += """.whl .youb{margin:0 -4px;grid-template-columns:78px 1fr 78px}.whl .gsl{gap:14px;padding-bottom:12px}.whl .gsl button{position:relative;width:78px;height:78px;padding:0;border-radius:50%;justify-content:center;background:radial-gradient(circle,#6a5836,#30281b 66%);box-shadow:0 4px 12px rgba(12,12,18,.5);transition:filter .2s}.whl .gsl button:hover{filter:brightness(1.14)}.whl .gsl button:before{content:"";position:absolute;inset:0;background:url(RING) center/contain no-repeat}.whl .gsl .im{width:50px;height:50px;filter:drop-shadow(0 2px 3px rgba(0,0,0,.5))}.whl .gsl b{display:none}.whl .gsl em{position:absolute;right:-5px;bottom:1px;padding:0 6px;border-radius:7px;background:#1f1f22;color:#f3f3ea;font:800 14px/20px 'M PLUS Rounded 1c'}.whl .gsl .wsel,.whl .gsl .wsel:hover{background:radial-gradient(circle,#6a5836,#30281b 66%)!important;outline:3px solid #dfe55a;outline-offset:2px}
.whl .gsl .no,.whl .gsl .no:hover{background:#3b3b3d;filter:none}.whl .gsl .no:before{background:none;box-shadow:inset 0 0 0 3px #6d6d6b;border-radius:50%}.whl .gsl .no em{right:50%;translate:50% 0;white-space:nowrap;font-size:12px}
.whl .nms,.whl .nme h2,.whl .nme em,.whl .skl b,.whl .skl h3{text-shadow:0 0 3px #1c1c20,0 0 6px #1c1c20,0 1px 2px #1c1c20}.wl .bod{visibility:hidden}.wl .you3{position:absolute;z-index:3;left:170px;top:76px;width:200px;height:410px;border-radius:60px}.wl .rd2{position:absolute;z-index:4;display:flex;align-items:center;justify-content:center;width:46px;height:46px;border-radius:50%;background:rgba(52,52,54,.94);color:#f3f3ee;transition:background-color .2s}.wl .rd2:hover{background:#56565a}.wl .wrd{left:34px;top:92px}.wl .trn{left:34px;top:148px}.wl .rd2 .shirt{display:block;width:25px;height:22px;background:url(SH) center/contain no-repeat}.wl .you3:focus-visible,.wl .rd2:focus-visible{outline:3px solid #dfe55a;outline-offset:2px}</style>""".replace('SH', url('wd_shirt.png')).replace('RING', url('q_ring3.webp'))
    me = ('<div class="me2"><i class="sha"></i><i class="{{nog}}"></i><canvas ref="{{faceRef}}" width="1080" height="1200"></canvas></div>'
          f'<a class="you3" href="#" aria-label="Open the wardrobe" title="Wardrobe"></a><a class="rd2 wrd" href="#" aria-label="Wardrobe" title="Wardrobe">{SHIRT}</a><button class="rd2 trn" onClick="{{{{turn}}}}" aria-label="{{{{turnT}}}}" title="{{{{turnT}}}}">{TURN}</button>')
    s = once(s, '<div class="wl"><div class="nme">', '<div class="wl">' + me + '<div class="nme">')
    a = s.index('<button onClick="{{sexGo}}"'); b = s.index('</button>', a) + 9; s = s[:a] + s[b:]      # your body is chosen in the wardrobe
    return once(s, "me: false, sex: 0,", f"me: {'true' if open_ else 'false'}, sex: 0, back: false,"), css

def worn(s):
    """The gear you wear on the Gear page (gear_store.js), shown on your plates; a tap opens that page. Its pieces are for the Archmage on Aqualis; everywhere else, the plates keep the example. Gems show on slots that are open (+100)."""
    import p_forge as PF, p_armory as G
    F = PF.data(); ids = {p['id']: G.art(p['id']) for q in F['pool'] for p in q}; ids.update({F['items'][i]['id']: G.art(F['items'][i]['id']) for i in F['worn']})
    ex = dict(items=[{k: F['items'][i][k] for k in ('id', 'n', 'q')} for i in F['worn']], worn=[0, 1, 2, 3, 4], plus=F['plus'], gems=F['gem0'])      # the example the Gear page opens with
    gm = [[g['n'], [PS.trim(f"items/{g['id'] + t + 1}") for t in range(15)]] for g in F['gems']]
    s = once(s, 'class Component extends DCLogic {', txt('gear_store.js') + f'const GEAREX = {json.dumps(ex, ensure_ascii=False)}, GEMPIC = {json.dumps(gm)};\n' + 'class Component extends DCLogic {\n  gearOff = GEAR.on(() => this.setState({ gw: Date.now() }));')
    s = once(s, "    W.forEach((w, j) => {", "    const OWN = s.isl === 2 && I.cls[CLSAT(s.isl, s.cls)] === 'Archmage' ? GEAR.v || GEAREX : null; if (OWN) W.forEach((w, j) => { const t = OWN.items[OWN.worn[j]], g = OWN.plus[j] >= 100 && OWN.gems[j]; Object.assign(w, { ...(g ? { gm: 'background-image:url(' + GEMPIC[g.g][1][g.t - 1] + ')', gmc: 'gmp', gmn: GEMPIC[g.g][0] + ' T' + g.t } : {}), n: t.n, cls: 'y' + t.id, box: 'gq gq' + t.q, lv: '+' + OWN.plus[j], go: () => document.querySelector('a.wrb').click() }); });\n    else W.forEach((w, j) => {")
    css = ''.join(f'.y{i}{{background-image:url({u})}}' for i, u in ids.items()) + ''.join(f'.whl .gsl .gq{q}:before{{background-image:url({url(f"q_ring{q - 1}.webp")})}}' for q in range(1, 6))
    return s, f'<style>{css}</style>'

def doors(s):
    """Everything on your card opens its page (links.json), all but Power. Works on a built board too: the class name and emblem open the tier list, gear the Gear page, the Pets and Relics headings their pages. Techniques and Charms are changed in place."""
    head = lambda n, label: f'<h3><a class="hdl" href="#" aria-label="{label}">{n}</a>'
    s = once(s, '<div class="nme"><h2>{{clsN}}</h2>', '<div class="nme"><a class="clh" href="#" aria-label="Your class: tier list" title="Class tier list"><i class="im {{clsIm}}"></i><h2>{{clsN}}</h2><u></u></a>')
    for pre, n, label in (('<div class="mid">', 'Pets', 'Your pets'), ('</sc-for></div>', 'Relics', 'Your relics')): s = once(s, f'{pre}<h3>{n}</h3>', pre + head(n, label) + '</h3>')
    s = once(s, 'return { gcs, ', "W.forEach(w => { if (w.box !== 'no') w.go = () => document.querySelector('a.wrb').click(); });\n    return { gcs, ")
    css = ('<style>.whl .nms{margin-top:9px}.whl .wl>.srp{top:93px}.whl .youb{margin-top:4px}'
           '.nme .clh{display:flex;align-items:center;gap:9px;margin:0 0 0 -7px;padding:2px 9px 2px 7px;border-radius:12px;color:inherit;text-decoration:none;transition:background-color .2s}.nme .clh:hover{background:rgba(255,255,255,.13)}.nme .clh .im{width:38px;height:38px}.nme .clh u{width:8px;height:8px;border:solid #c9c9c4;border-width:2.500px 2.500px 0 0;rotate:45deg}'
           '.whl h3 .hdl{display:inline-block;margin:-3px -8px;padding:3px 8px;border-radius:8px;color:inherit;text-decoration:none;transition:background-color .2s}.whl h3 .hdl:hover{background:rgba(255,255,255,.13)}'
           '.wl .you3:hover{background:radial-gradient(closest-side,rgba(228,231,147,.2),transparent)}.whl a:focus-visible{outline:3px solid #dfe55a;outline-offset:2px}</style>')
    return css + s

BOARDS = [(f'You_{f}_{s}.dc.html', f'{t} · {n}', (lambda th=th, fn=fn: home(th, fn)), 1440, h) for f, t, fn, h in (('Profile', 'You · profile', True, 900), ('Home', 'You · at home', False, 900)) for th, s, n in (('', 'L', 'day'), ('dk', 'D', 'night'))]
