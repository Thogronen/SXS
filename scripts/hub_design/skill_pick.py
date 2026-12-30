"""Swapping Techniques and Charms on the profile (user, 25 Dec: a skill is changed where you click it). Best is what you see until you change something; a change makes Yours, for that island, class and fight only.
A skill you have not learned leaves its slot empty; picking it only looks at it until you switch it to learned (shared with My skills through 'sxs.skills.no'). swap(s) works on a built board, like p_life.doors: (css, board)."""
import json, os, re, sqlite3
import p_class as C
from p_one import url
from p_cabinet import F1, F2


def once(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:80]); return s.replace(a, b)


def data():
    """line: per class place of an island, the skills it can learn [id, island from which] and its class names; cat: id -> [name, description, numbers per island, kind, element and cooldown, place in the sheet]."""
    out, one, isl, cap, used, gl = C.data(); C.sheets(used)
    plain = lambda t: re.sub('\ue001\\d+\ue002|\ue000', '', t)
    line = [None] * 4
    for l, (_, pos, *_r) in zip(out, C.LINES): line[pos] = dict(q=l['q'], k=l['k'])
    c = sqlite3.connect('file:' + os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'sxs.db').replace('\\', '/') + '?mode=ro', uri=True); qual = dict(c.execute('select ClassId, Quality from TbItemInfo where ClassId between 10000 and 10999')); c.close()
    cat = {k: [n, plain(t), am, g, m, j, {'Blue': 0, 'Purple': 1, 'Orange': 2}[qual[k]]] for j, (k, n, t, am, g, m) in enumerate(used)}
    return dict(line=line, cat=cat, h=-(-(len(used) + len(C.EMBLEMS)) // 10)), C.skname(used)


CSS = """<style>.skp{display:flex;flex-direction:column;height:100%;min-height:0}.swh{display:flex;align-items:center;gap:6px;margin-bottom:10px}
.whl .swt2+.lc .bck{display:none!important}
.swh button{height:30px;padding:0 11px;border-radius:9px;font:700 13.5px/30px F2;color:var(--mut)!important}.whl .swh button.on{background:rgba(128,128,128,.28)!important}.whl .swh .swx{margin-left:auto;color:var(--ink)!important}
.swt{display:flex;align-items:center;gap:10px}.whl .skp .swt .rgi{width:50px;height:50px;margin:0 0 0 2px}.whl .skp .swt.no .rgi,.whl .skp .swk.no .rgi{filter:grayscale(1);opacity:.45}.swt b{display:block;font:800 17px/22px F1}.swt small{display:block;font:600 13px/17px F2;color:var(--mut)}
.whl .skl .rgi.emp{border-radius:50%;outline:2px dashed #7d7d76;outline-offset:-8px}
.skp p{margin:8px 0 0;font:500 14px/18.5px F2}.swn{display:flex;flex-wrap:wrap;gap:2px 14px;margin-top:6px;font:600 13.5px/18px F2;color:var(--mut)}.swn b{color:var(--ink)}
.swt>span:not(.rgi){flex:1;min-width:0}.whl .skp .swl{flex:none;height:24px;padding:0 10px;border-radius:12px;font:700 12px/24px F2;background:rgba(47,125,91,.17);color:color-mix(in srgb,#2f9d6b 70%,var(--ink))}.whl .skp .swl.nl{background:none;color:var(--mut);box-shadow:inset 0 0 0 1.5px var(--mut)}.whl .skp .swl:hover{filter:brightness(1.12)}.whl .skp .swt .swl{height:28px;padding:0 13px;border-radius:14px;font:700 13px/28px F2}
.skp h4.swf{flex:none;margin:12px 0 4px;font:800 14.5px/22px F1}
.swg{flex:1;min-height:0;overflow-y:auto;scrollbar-width:thin;margin-right:-12px;padding-right:12px}.swg h5{margin:6px 0 4px;font:700 13px/17px F2;color:var(--mut)}.swr{position:relative;margin-bottom:4px}.whl .skp .swr .swl{position:absolute;right:8px;top:10px}
.whl .swg .swk{display:flex;align-items:center;gap:9px;width:100%;height:44px;padding:0 96px 0 8px;border-radius:10px;background:var(--g2);text-align:left;color:var(--ink)}.whl .swg .swk:hover{box-shadow:inset 0 0 0 2px var(--mut)}
.whl .skp .swk .rgi{width:36px;height:36px}.swk>span:not(.rgi){min-width:0;font:700 14px/16px F2}.swk em{display:block;font:600 11px/13px F2;color:var(--mut)}
.whl .swg .swk.cur{background:#2a2a2a;color:#e4e793}.cur em{color:inherit!important}.whl .skp .cur+.swl:not(.nl){background:rgba(143,208,172,.18);color:#8fd0ac}.whl .swg .swk.no{background:none;box-shadow:inset 0 0 0 1px var(--g2);color:var(--mut)}.whl .swg .swk.pv{box-shadow:inset 0 0 0 2px var(--ink);color:var(--ink)}
.sid .swt2{padding:14px 22px 0}.sid .swt2+.lc{height:calc(100% - 54px)}
.skl .bys{display:flex;gap:2px;margin:-3px 0 -3px 6px;padding:2px;border-radius:10px;background:rgba(255,255,255,.1)}.skl .bys button{display:block;height:22px;padding:0 10px;border-radius:8px;font:700 12.5px/22px F2;color:#d5d5cf}.skl .bys button.on{background:#e4e793;color:#2a2a2a}
.skl button.chg{position:relative}.skl button.chg:after{content:'';position:absolute;left:9px;top:6px;width:11px;height:11px;border-radius:50%;background:#e4e793;box-shadow:0 0 0 2px #2a2a2a}
/* the card: the round buttons clear of the level line, Techniques a little lower, both headings close to their icons */
.wl .wrd{top:106px}.wl .trn{top:162px}.whl .wl{padding-bottom:10px}.whl .skl>div{margin-top:0}.whl .skl>div button{padding-top:2px}.whl .skls .skl h3{position:relative}.whl .skls .skl>div{position:relative;top:6px}.whl .skls .skl:first-child h3{top:4px}.whl .skls .skl:first-child>div{top:10px}
@ICONS</style>"""

# the picker: Swap, and the level card where we have the figures
TABS = lambda cls: f'<div class="swh {cls}"><sc-for list="{{{{sw.tabs}}}}" as="q"><button class="{{{{q.c}}}}" onClick="{{{{q.go}}}}">{{{{q.n}}}}</button></sc-for><button class="swx" onClick="{{{{sw.shut}}}}">‹ Stats</button></div>'
PANEL = ('<sc-if value="{{swSwap}}"><div class="skp">' + TABS('') +
         '<div class="{{sw.hc}}"><span class="{{sw.rc}}"><i class="{{sw.ic}}"></i><sc-for list="{{sw.sts}}" as="w"><i class="{{w}}"></i></sc-for></span><span><b>{{sw.n}}</b><small>{{sw.sub}}</small><small>{{sw.meta}}</small></span><button class="{{sw.pc}}" onClick="{{sw.flip}}" aria-pressed="{{sw.on}}">{{sw.pill}}</button></div><p>{{sw.text}}</p>'
         '<div class="swn"><sc-for list="{{sw.nums}}" as="z"><span>{{z.a}} <b>{{z.b}}</b></span></sc-for></div>'
         '<h4 class="swf">Replace with</h4>'
         '<div class="swg"><sc-for list="{{sw.groups}}" as="g"><h5>{{g.n}}</h5><sc-for list="{{g.L}}" as="q"><div class="swr"><button class="{{q.c}}" onClick="{{q.go}}" title="{{q.tip}}"><span class="{{q.rc}}"><i class="{{q.ic}}"></i><sc-for list="{{q.sts}}" as="w"><i class="{{w}}"></i></sc-for></span><span>{{q.n}}<em>{{q.tag}}</em></span></button><button class="{{q.pc}}" onClick="{{q.flip}}" aria-pressed="{{q.on}}" aria-label="{{q.al}}">{{q.pill}}</button></div></sc-for></sc-for></div>'
         '</div></sc-if><sc-if value="{{swLv}}">' + TABS('swt2') + '</sc-if>')

LOGIC = """
  key(s) { const c = s.isl ? s.cls : s.cls < 2 ? 0 : 1, e = s.f === 2 && this.evs(s)[s.ev]; return s.isl + '|' + c + '|' + (e && e[4] >= 0 ? 'b' + e[4] : s.f); }
  pool(s) { return SW.line[s.isl ? s.cls : s.cls < 2 ? 0 : 2]; }
  // a skill you have not learned is not in any slot: the slot shows empty until you learn it or put another in
  best(s) { return this.raw(s); }
  want(s) { const k = this.key(s), y = (s.mine || {})[k]; return y && !(s.bst || {})[k] ? y : this.raw(s); }
  set(s) { return this.want(s); }
  keep(o) { this.setState(o); try { if (o.mine) localStorage.setItem('sxs.skills.mine', JSON.stringify(o.mine)); if (o.no) localStorage.setItem('sxs.skills.no', JSON.stringify(o.no)); } catch {} }
  swap(s, N, ST) { const t = s.sel[0]; if (s.sh || (t !== 't' && t !== 'c')) return null; const j = +s.sel.slice(1), m = t === 'c' ? 1 : 0, inS = N[m ? 'charms' : 'techs'][j], id = s.lk && s.lk[0] === s.sel ? s.lk[1] : inS, L = this.pool(s), no = s.no, cur = this.set(s), k = this.key(s), nm = x => SW.cat[x] ? SW.cat[x][0] : D.names[x];
    const c = SW.cat[id] || [D.names[id], D.say[id] || '', 0, 0, '', 0], fig = !!D.dt[m ? 'charm' : 'tech'][id] && id === inS, lv = s.stab === 'lv' && fig, ring = x => { const off = no.includes(x), [q, n] = off ? [SW.cat[x] ? SW.cat[x][6] : 0, 0] : GROW.rk(SMK(s, t, x)); return { rc: 'rgi qr' + q, ic: 'ico x' + x + (m ? ' cha' : ''), sts: [...Array(n)].map((_, i) => 'sta qs' + q + ' a' + n + '_' + i) }; };
    const change = o => ({ ...o, old: N, n: s.n + 1, was: ST, vw: {} });
    // putting a skill in a slot is for skills you have; one you have not learned can only be looked at
    const equip = (x, no) => { const Y = this.want(s).map(a => [...a]), at = Y[m].indexOf(x); if (at >= 0) Y[m][at] = Y[m][j]; Y[m][j] = x; const mine = { ...s.mine, [k]: Y }; if (String(Y) === String(this.raw(s))) delete mine[k]; this.keep(change({ mine, no, bst: { ...s.bst, [k]: 0 }, lk: null })); };
    const pill = x => { const off = no.includes(x), rest = no.filter(q => q !== x); return { pill: off ? 'Not learned' : 'Learned', pc: 'swl' + (off ? ' nl' : ''), on: String(!off), al: nm(x) + ': ' + (off ? 'not learned' : 'learned'), flip: () => { if (off && x === id && x !== inS) equip(x, rest); else this.keep(change({ no: off ? rest : [...no, x], lk: [s.sel, id] })); } }; };
    const take = x => () => { if (no.includes(x)) this.setState({ lk: [s.sel, x] }); else equip(x, no); };
    const groups = L.k.map((n, z) => ({ n, z })).filter(g => g.z <= s.isl).reverse().map(g => ({ n: g.n, L: L.q.filter(([x, z]) => z === g.z && (x >= 10500) === !!m).map(([x]) => { const off = no.includes(x), at = cur[m].indexOf(x);
      return { n: SW.cat[x][0], ...ring(x), c: 'swk' + (off ? ' no' : x === inS ? ' cur' : '') + (x === id && x !== inS ? ' pv' : ''), tag: off ? '' : x === inS ? 'In this slot' : at >= 0 ? 'In slot ' + (at + 1) : '', tip: SW.cat[x][1], go: x === inS ? () => this.setState({ lk: null }) : take(x), ...pill(x) }; }).sort((a, b) => a.n < b.n ? -1 : 1) })).filter(g => g.L.length);
    return { lv, tabs: fig ? [['sw', 'Skill'], ['lv', 'Level and stars']].map(([v, n]) => ({ n, c: (lv ? 'lv' : 'sw') === v ? 'on' : '', go: () => this.setState({ stab: v }) })) : [], shut: () => this.setState({ sel: '', lk: null }),
      n: c[0], ...ring(id), hc: 'swt' + (no.includes(id) ? ' no' : ''), sub: (m ? 'Charm' : 'Technique') + ', slot ' + (j + 1) + (id !== inS ? ', not in the slot' : no.includes(id) ? ', empty' : ''), meta: c[4], text: c[1], nums: ((c[2] && c[2][s.isl]) || []).map(([a, b]) => ({ a, b })), groups, ...pill(id) }; }
"""


def swap(s):
    d, sheet = data()
    # pictures for the skills the board has none of yet
    have = set(map(int, re.findall(r'\.x(1[01]\d{3})[{,:.]', s)))
    pos = lambda j: f'{j % 10 * 100 / 9:.4g}% {j // 10 * 100 / (d["h"] - 1):.4g}%'
    icons = ''.join(f'.x{k}{{background-image:url(@SW)!important;background-size:1000% auto!important;background-position:{pos(v[5])}!important;inset:8.5%}}' for k, v in d['cat'].items() if k not in have)
    css = CSS.replace('@ICONS', icons).replace('@SW', url(f'class_{sheet}.webp')).replace('F1', F1).replace('F2', F2)
    s = once(s, 'class Component extends DCLogic {', f"""const SW = {json.dumps(d, ensure_ascii=False, separators=(',', ':'))};
for (const id in SW.cat) {{ const c = +id >= 10500; D.names[id] ??= SW.cat[id][0]; (c ? D.xc : D.xt)[id] ??= [SW.cat[id][6], 0, 66]; D.te[id] ??= []; }}
const LSJ = (k, d) => {{ try {{ const v = JSON.parse(localStorage.getItem(k)); return v && typeof v === 'object' ? v : d; }} catch {{ return d; }} }};
class Component extends DCLogic {{""")
    s = once(s, '  set(s) { const c = s.isl', LOGIC.lstrip('\n') + '  raw(s) { const c = s.isl')
    s = once(s, "srv: SGET(), so: false,", "srv: SGET(), so: false, mine: LSJ('sxs.skills.mine', {}), no: LSJ('sxs.skills.no', []), bst: {}, stab: 'sw', lk: null,")
    s = once(s, 'sl: {}, sk: {} }, a = this.zero', 'sl: {}, sk: {}, mine: {}, no: [], bst: {} }, a = this.zero')
    s = once(s, 'N.charms.forEach(c => D.dt.charm[c].now.forEach(', 'N.charms.forEach(c => (D.dt.charm[c]?.now || []).forEach(')
    s = once(s, "open: '', vw: {}, ptab: 0, ...(s.sel === k", "open: '', vw: {}, ptab: 0, stab: 'sw', lk: null, ...(s.sel === k")
    s = once(s, "box: on(k + j, ''), go: pick(k + j), id,", "box: on(k + j, '') + (CH && (k === 't' || k === 'c') && CH[k === 'c' ? 1 : 0][j] !== id ? ' chg' : ''), go: pick(k + j), id,")
    s = once(s, '    const skl = (ids, X, k, cha)', "    const KY = this.key(s), HAS = !!s.mine[KY], CH = HAS && !s.bst[KY] ? this.best(s) : null, SWP = this.swap(s, N, ST);\n    const skl = (ids, X, k, cha)")
    s = once(s, "const gcs = []; if (s.sel && !s.sh) {", "const gcs = []; if (s.sel && !s.sh && !(SWP && !SWP.lv)) {")
    s = once(s, 'techs2: T2, charms2: C2,', "techs2: T2.map(EMP), charms2: C2.map(EMP),")
    s = once(s, '    const skl = (ids, X, k, cha)', "    const EMP = q => s.no.includes(q.id) ? { ...q, n: 'Empty slot', ring: 'rgi emp', pic: '', stars: [], lv: '', fv: '', fc: 'fno' } : q;\n    const skl = (ids, X, k, cha)")
    s = once(s, 'return { gcs, ', "return { gcs, sw: SWP, swSwap: !!SWP && !SWP.lv, swLv: !!SWP && SWP.lv, hasMine: HAS, bys: ['Best', 'Yours'].map((n, i) => ({ n, c: (s.bst[KY] ? 0 : 1) === i ? 'on' : '', go: () => this.setState({ bst: { ...s.bst, [KY]: i ? 0 : 1 }, old: N, n: s.n + 1, was: ST }) })), ")
    # the panel stands where the card does; the card's own tab shows it under the same two buttons
    s = once(s, '<sc-if value="{{noSel}}"><h3>Stats</h3>', PANEL + '<sc-if value="{{noSel}}"><h3>Stats</h3>')
    a = s.index('Techniques', s.index('<div class="skls">')) + len('Techniques')
    s = s[:a] + '<sc-if value="{{hasMine}}"><span class="bys"><sc-for list="{{bys}}" as="q"><button class="{{q.c}}" onClick="{{q.go}}">{{q.n}}</button></sc-for></span></sc-if>' + s[a:]
    return css, s
