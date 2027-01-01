"""What the home's setups sheet on the phone recommends: the setups of the Skills page, in its own order and with its own scores, and the best gear sets of the Gear page.
Both are asked of those pages' own scripts (spell.js, forge.js's rule), so the sheet can never say something else than the page it opens."""
import functools, json, math, os, re, subprocess, tempfile
from core import SPRITES
HERE = os.path.dirname(os.path.abspath(__file__))
L2C = [0, 1, 3, 2]                # the book's classes run Sorcerer, Sage, Duelist, Knight; the home's Sorcerer, Sage, Knight, Duelist
FIGHTS = [2, 1, 3, 4]             # the book's tab for the home's Bosses, Packs, Events, Arena


@functools.lru_cache(None)
def skills():
    """(per island, class and fight: [name, score, the eight skills]; every skill used: [rarity, its place on the icon sheet]; the sheet)"""
    import p_spell
    h = p_spell.board('', phone=True); js = h[h.index('<!--SCRIPT-->') + 13:]; js = js[js.index('// Spell book.'):]; js = js[:js.index('class Component') if 'class Component' in js else js.index('class Book')].split('class Book')[0]
    ask = """
const out = [0,1,2,3,4,5,6,7].map(i => [0,1,2,3].map(c => { const l = (i ? %s : [0,0,2,2])[c], d = line(D[l].a); return %s.map(f => lists(D[l], i).map(q => [q.n, q.s(f), q.set(f).flat()]).sort((a, b) => b[1] - a[1])); }));
const all = [...new Set(JSON.stringify(out).match(/\\b1\\d{4}\\b/g).map(Number))];
console.log(JSON.stringify({ a: D.map(d => d.a), out, pos: Object.fromEntries(all.map(x => [x, [QUAL[x], icon(x)]])) }));""" % (json.dumps(L2C), json.dumps(FIGHTS))
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, 'ask.js'); open(f, 'w', encoding='utf-8').write(js + ask)
        r = subprocess.run(['node', f], capture_output=True, text=True, encoding='utf-8')
    if r.returncode: raise SystemExit('home_setups.py: the setups of the Skills page cannot be read\n' + r.stderr[-800:])
    o = json.loads(r.stdout); assert all(o['out'][i][c][f] for i in range(8) for c in range(4) for f in range(4) if i or f < 3), 'an island without setups'
    lines.a = o['a']
    return o['out'], o['pos'], re.search(r'\.sh \.bi,\.sh \.em9\{display:block;background:url\(([^)]+)\)', h)[1]


def lines():
    """The book's number of each class line, in its own order"""
    skills(); return lines.a


@functools.lru_cache(None)
def gear():
    """Per class and fight the gear sets that add the most damage, as the Gear page ranks them (aims in forge.js). Set pieces are level 100 gear: from Aqualis on."""
    import p_forge as F
    w = json.load(open(os.path.join(HERE, 'set_worth.json'), encoding='utf-8')); names = {k: v[0] for k, v in F.SETS.items()}; ks = list(names); o = []
    for c, *_ in F.CLS:
        o.append({})
        for f in ['boss', 'packs'] + [e[0] for e in F.EVENTS]:
            v = lambda n, s: math.log(1 + round(max(0, w[f'2|{c}|{f}'][f'{n}|{s}'][0] - w[f'2|{c}|{f}'][f'{n}|{s}'][1]), 1) / 100)
            best = sorted([(v(4, a), [f'4 {names[a]}']) for a in ks] + [(v(2, a) + v(2, b), [f'2 {names[a]}', f'2 {names[b]}']) for i, a in enumerate(ks) for b in ks[i + 1:]], key=lambda x: -x[0])[0]
            o[-1][f] = ', '.join(best[1])
    return o


if __name__ == '__main__':
    o, p, sh = skills(); print(len(json.dumps(o)), len(p), sh); print(o[0][0][0], o[3][0][1][:1]); print(gear()[0])
