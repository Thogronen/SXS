"""What a released game update brought, for the wiki's New page.

Each wiki build keeps a copy of what its cards say (data\\wiki\\versions\\<version>\\cards.json, local only). When the next version
is released, its cards are compared with the last copy of the version before. Both were made by the same program, so a change
is a change of the game. The page itself holds only things a player can read in the game: it is made from the cards, never from the tables."""
import json, os, re
import released

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(released.SXS, 'data')
MARK = re.compile('\ue000([^\ue001]*)\ue001\\d+\ue002')
# what a player would want to hear about, in this order. Chests, shards, currencies and other small things are left out
NEW = [('Regions', ('Region',)), ('Bosses', ('Boss',)), ('Elites', ('Elite',)), ('Pets', ('Pet',)), ('Techniques', ('Technique',)), ('Charms', ('Charm',)), ('Relics', ('Relic',)),
       ('Gear sets', ('Gear set',)), ('Gems', ('Gem',)), ('Dishes', ('Dish',)), ('Ingredients and materials', ('Ingredient', 'Material'))]
# what a thing does. Where it comes from, what it drops and what the shops ask is not listed as a change
SAYS = {'Technique': ('words', 'Element', 'Cooldown', 'Class'), 'Charm': ('words', 'Class'), 'Pet': ('words', 'Role'), 'Relic': ('words', 'Stars'), 'Relic set': None, 'Gear set': ('2 pieces', '4 pieces'),
        'Gem': ('Gives', 'Fits'), 'Dish': ('Each time eaten', 'Gives', 'Works in', 'Lasts'), 'Effect': ('words',)}


def cards(T, idx):
    """key -> what the card says. A thing found under several keys (chests, gem tiers) counts under its first"""
    out, seen = {}, set()
    for k, i in idx.items():
        if i in seen: continue
        seen.add(i); t = T[i]; out[k] = dict(k=t['k'], n=t['n'], f={'words': plain(t['u']), **{a: plain(b) for a, b in t['f']}})
    return out


plain = lambda s: MARK.sub(r'\1', str(s))
folder = lambda v: os.path.join(DATA, 'wiki', 'versions', v, 'cards.json')
words = lambda s: re.findall(r"[\w'%.+-]*\w%?", s.lower())


def keep(ver, now):
    p = folder(ver); os.makedirs(os.path.dirname(p), exist_ok=True); t = f'{p}.{os.getpid()}'
    with open(t, 'w', encoding='utf-8') as f: json.dump(now, f, ensure_ascii=False, separators=(',', ':'))
    try: os.replace(t, p)
    except PermissionError: os.remove(t)          # the day and night pages are built side by side and write the same


def compare(old, now, idx):
    """-> ([[heading, [thing]]], [[thing, [[field, before, after]]]])"""
    names = {(c['k'], c['n']) for c in old.values()}; fresh = [k for k, c in now.items() if k not in old and (c['k'], c['n']) not in names]
    new = [[h, [idx[k] for k in fresh if now[k]['k'] in kinds]] for h, kinds in NEW]; changed = []
    for k, c in now.items():
        o = old.get(k)
        if not o or c['k'] not in SAYS or o['k'] != c['k']: continue
        rows = [[a if a != 'words' else '', o['f'].get(a, ''), c['f'].get(a, '')] for a in (SAYS[c['k']] or c['f'])]
        rows = [r for r in rows if r[1] and r[2] and words(r[1]) != words(r[2])]          # a comma or a capital is no change; a line we only read now is not either
        if rows: changed.append([idx[k], rows])
    order, kind = list(SAYS), {idx[k]: c['k'] for k, c in now.items()}; changed.sort(key=lambda r: order.index(kind[r[0]]))
    return [g for g in new if g[1]], changed


def build(T, idx):
    """The page's data, or None when there is no earlier version to compare with"""
    rel = json.load(open(os.path.join(DATA, 'release.json'), encoding='utf-8')); ver = rel['released']; now = cards(T, idx); keep(ver, now)
    past = [v for v in rel.get('history', []) if v != ver and os.path.exists(folder(v))]
    if not past: return None
    new, changed = compare(json.load(open(folder(past[-1]), encoding='utf-8')), now, idx)
    return dict(new=new, ch=changed) if new or changed else None
