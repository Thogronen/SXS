"""The website's tables in parts (user, 1 Jan: every page protected before anything goes online).
A page holds names, pictures and its rules, never a table of values. parts.js asks for one part at a time; out_site\\p\\<family>.json holds them, {key: part}; serve_site.py hands out p/<family>/<key>, never a whole family.
The canvas and the previews keep the whole data: only build_site.py calls this. Each page has a function here that takes its data apart and gives the page the same shape back, so the page's own script does not change."""
import json, os, re

FAM = {}
dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))


def put(family, key, part):
    d = FAM.setdefault(family, {}); key = str(key)
    if key in d and d[key] != part: raise SystemExit(f'parts: {family}/{key} is two different things')
    d[key] = part


def tree(box, name, family, depth):
    """box[name], a nested table, as parts of `depth` keys deep; the page keeps only which keys there are"""
    def cut(x, d, pre):
        if not x and x != '': return {'=': x}
        if not d: put(family, pre, x); return 1
        it = x.items() if isinstance(x, dict) else enumerate(x); out = {str(k): cut(v, d - 1, f'{pre}.{k}' if pre else str(k)) for k, v in it}
        return out if isinstance(x, dict) else list(out.values())
    shape = cut(box[name], depth, ''); box[name] = 0
    return f'D[{dump(name)}] = PART.tree({dump(family)}, {dump(shape)});'


def fields(rows, names, family, at, where):
    """rows = [(key, row)]: these fields of every row move to its part. at = JavaScript that goes over the rows as (t, key)"""
    for k, r in rows:
        put(family, k, {str(n): r[n] for n in names if (n in r if isinstance(r, dict) else n < len(r))})
        for n in names:
            if isinstance(r, list): r[n] = 0
            else: r.pop(n, None)
    return where.replace('FIELDS', f'PART.fields(t, {dump([str(n) for n in names])}, () => PART({dump(family)}, {at}))')


def write(out):
    os.makedirs(os.path.join(out, 'p'), exist_ok=True)
    for f, d in FAM.items():
        with open(os.path.join(out, 'p', f + '.json'), 'w', encoding='utf-8', newline='') as h: h.write(dump(d))
    print('parts', {f: len(d) for f, d in FAM.items()})


# ---- relics (relics, home, profile): ratings per island and fight and class; one relic over all islands when you open it; what relics give per island
def relic_data(text):
    D, end = json.JSONDecoder().raw_decode(text, text.index('{')); vals = D.pop('vals'); rest = text[end:]
    for i in range(8):
        put('relic.isl', i, {'r': {p['id']: p['v'][i] for p in D['relics']}, **({'s': {s['id']: s['v'][0] for s in D['sets'] if s['v'][0]}} if not i else {})})
        for g in range(len(next(v[i] for v in vals.values() if v[i])) // 14):
            view = {x: v[i][g * 14:g * 14 + 14] for x, v in vals.items() if v[i]}
            f, c = (g // 4, g % 4) if i else (g // 2, g % 2)
            put('relic.view', f'{i}.{g}', view)
    for i in range(1, 8):
        for f in range(8):
            for c in range(4): FAM['relic.view'][f'{i}.{f * 4 + c}']['s'] = {s['id']: s['v'][i][f][c] for s in D['sets'] if s['v'][i]}
    for x, v in vals.items(): put('relic.one', x, v)
    for p in D['relics']: assert len(p['v']) == 8; del p['v']
    reg = {str(p['id']): p['r'] for p in D['relics']}; assert all(bool(a) == (i >= reg[x]) for x, v in vals.items() for i, a in enumerate(v))      # no rating before its own island: the page knows that by itself
    for s in D['sets']: s['v'] = [1 if a else 0 for a in s['v']]
    return 'window.RELIC_DATA = ' + dump(D) + RELIC + rest


RELIC = """;
{ const D = window.RELIC_DATA, reg = Object.fromEntries(D.relics.map(p => [p.id, p.r])), str = (x, i) => i < reg[x] ? null : new Proxy({}, { get(_, k) { const n = +k, g = Math.floor(n / 14); return (PART.has('relic.one', x) ? PART('relic.one', x)[i][n] : (PART('relic.view', i + '.' + g)[x] || '')[n - g * 14]); } });
  const memo = {}; D.vals = new Proxy({}, { get: (_, x) => !(x in reg) ? undefined : memo[x] ||= ((a) => new Proxy({}, { get: (_, i) => i in a ? a[i] : a[i] = str(+x, +i) }))({}) });
  D.see = x => PART('relic.one', x);
  D.relics.forEach(p => { p.v = PART.list(8, i => PART('relic.isl', i).r[p.id]); });
  // a set's worth: [island][fight][class]
  D.sets.forEach(q => { q.v = q.v.map((on, i) => !on ? 0 : !i ? PART.list(8, f => PART('relic.isl', 0).s[q.id][f]) : PART.list(8, f => PART.list(4, c => PART('relic.view', i + '.' + (f * 4 + c)).s[q.id]))); }); }
"""

def me_more(text):
    M, end = json.JSONDecoder().raw_decode(text, text.index('{')); js = tree(M, 'res', 'me.fight', 2) + tree(M, 'evr', 'me.event', 2) + tree(M, 'swap', 'pets.swap', 1)
    return f'window.ME_MORE = PART.mend({dump(M)}, D => {{ {js} }})' + text[end:]


FILES = {'relic_data.js': relic_data, 'me_more.js': me_more}          # files that are copied into img/: taken apart on the way


def sets(family):
    """the best sets of every class line, per island"""
    def f(D):
        by = [{} for _ in range(8)]
        for l, d in enumerate(D):
            for k, w in enumerate(d['w']):
                for i, b in enumerate(w['b']):
                    if b: by[i][f'{l}.{k}'] = b; w['b'][i] = 1
        for i, x in enumerate(by): put(family, i, x)
        return f"D.forEach((d, l) => d.w.forEach((w, k) => {{ const h = w.b; w.b = PART.list(h.length, i => h[i] ? PART('{family}', i)[l + '.' + k] : h[i]); }}));"
    return f


def carts(D): return ''.join(fields([(i, c)], ['c'], 'cart', str(i), f'(t => FIELDS)(D.carts[{i}]);') for i, c in enumerate(D['carts']))
def gear_data(D): return tree(D, 'bags', 'gear.bags', 1) + (tree(D, 'cv', 'gear.curve', 1) if 'cv' in D else '')
def gear_store(D): return tree(D, 'cv', 'gear.cv', 1) + tree(D, 'p', 'gear.pool', 1)
def island(D):
    for x in D['isl']: a = x['areas'][str(x['first']) if str(x['first']) in x['areas'] else x['first']]; x['al'], x['fs'] = a['lv'], a['s']['statue']      # level and statues of the first area, for the island list and the count: without these the page asks for all eight
    return fields(list(enumerate(D['isl'])), ['areas', 'walk', 'rle', 'pins', 'nodes', 'ports', 'gates', 'jumps'], 'map', 'i', 'D.isl.forEach((t, i) => { FIELDS; });')
def pets(D): return tree(D, 'evr', 'pets.event', 3) + tree(D, 'res', 'pets.fight', 3) + tree(D, 'trees', 'pets.tree', 1) + tree(D, 'swap', 'pets.swap', 1) + tree(D['st'], 'base', 'pets.level', 1).replace('D["base"]', 'D.st.base')
def skills(D): return fields([(x[0], x) for x in D], [2, 3, 5], 'skill', 't[0]', 'D.forEach(t => { FIELDS; });')
def ledger(D): return fields(list(enumerate(D['T'])), ['why', 'bar'], 'market', 'i', 'D.T.forEach((t, i) => { FIELDS; });')
def prayer(D): return fields([(k, x) for k, x in D.items()], [3], 'pray', 'id', 'Object.entries(D).forEach(([id, t]) => { FIELDS; });')
def home(D): return tree(D, 'say', 'say', 1) + tree(D, 'rel', 'home.relics', 1) + tree(D, 'csets', 'home.boss', 1) + tree(D, 'sets', 'home.skills', 1) + tree(D, 'pets', 'home.pets', 1)
def cat(D): return fields([(k, x) for k, x in D['cat'].items()], [i for i in range(1, max(map(len, D['cat'].values()))) if i != 6], 'cat', 'id', 'Object.entries(D.cat).forEach(([id, t]) => { FIELDS; });')
def best(D):
    for i, x in enumerate(D): put('home.sets', i, x)
    n = len(D); D.clear(); return f"for (let i = 0; i < {n}; i++) Object.defineProperty(D, i, {{ enumerable: true, get: () => PART('home.sets', i) }});"


HOME = {'D': home, 'CT': carts, 'GDATA': gear_data, 'SW': cat}
PAGES = {'index': {**HOME, 'SUR': best}, 'profile': HOME, 'gear': {'D': gear_data, 'GS': gear_store}, 'pets': {'D': pets}, 'map': {'D': island}, 'recipes': {'D': island},
         'skills': {'SK': skills, 'D': sets('sets')}, 'tier-list': {'D': sets('tier')}, 'ledger': {'D': ledger}, 'prayer': {'SK': prayer}}
CODE = {'gear': [('[w, o, 22000, 22500, 23000].map(b => GS.p[b])', '(l => PART.list(5, j => GS.p[l[j]]))([w, o, 22000, 22500, 23000])')]}


def apart(html, page):
    start = html.rindex('<script', 0, html.rindex('</script>'))
    for name, f in PAGES.get(page, {}).items():
        at = [m for m in re.finditer(r'(?:^const |, )' + name + r' = (?=[\[{])', html[start:], re.M)]
        if len(at) != 1: raise SystemExit(f'parts, {page}: {name} stands there {len(at)} times')
        i = start + at[0].end(); D, e = json.JSONDecoder().raw_decode(html, i); js = f(D)
        if at[0][0].startswith('const') and html[e:e + 2] == ';\n': html = html[:start + at[0].start()] + f'const {name}_0 = {dump(D)};\nconst {name} = PART.mend({name}_0, D => {{ {js} }})' + html[e:]
        else: html = html[:i] + f'PART.mend({dump(D)}, D => {{ {js} }})' + html[e:]
    for a, b in CODE.get(page, []):
        if html.count(a) != 1: raise SystemExit(f'parts, {page}: {a[:50]} stands there {html.count(a)} times')
        html = html.replace(a, b)
    return html


def page(html, name):
    """every page waits for its parts the same way"""
    html = apart(html, name.replace('-night', '').replace('.html', ''))
    html = html.replace('<script src="./support.js"></script>', '<script src="./support.js"></script>\n<script src="parts.js"></script>', 1)
    i = html.rindex('</script>'); assert 'class Component' in html[html.rindex('<script', 0, i):i]
    return html[:i] + 'Component = PART.wrap(Component);\n' + html[i:]
