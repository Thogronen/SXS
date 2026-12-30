"""Relics that boost income (Cart, Bed, stamina, gems, dungeon, dispatches): ordinary relics on the Relics page (user, 27 Dec: "treat them like anything else, stats are stats").
Added to relics_cab.json when the page is built. Effect 10% (Hero's Handbook 5%), stars x1 1.4 1.8 2.2 2.6 3 4 (TbTreasureInfo, curves 4023/4005); Affinity or Aegis like every Mythic relic.
Ratings here are an ESTIMATE: only the Affinity/Aegis part of the other Mythic and Legendary relics (stars raise the main stat by 100% and this part by 50%, so part = 2 x (2 x no stars - five stars)). relics_modes.py should rate them when it runs again.
Left out: relics with no known source."""
import os, statistics
from PIL import Image
from core import ICONS, SPRITES
SUPER, W, WI, F, L, DK = 1200, 1, 0, 2, 3, 4
SP = lambda *n: ['Special Relic Selection Chest', ', '.join(n[:-1]) + (' or ' if len(n) > 1 else '') + n[-1] + ', 1,200 Auroradrasil Energy each', 6870]
CHAOS, PAID = ['Shop', '600 Chaos Crystal', 41021], ['Top-up reward', 'Only with real money', 0]
H = lambda n: f'Home {n} Yield Boost'
INCOME = [(61010, 'Maneki Neko', L, H('Rolla'), 'Affinity', SP('V', 'VII')), (61011, 'Golden Divine Tree', L, H('Wood'), 'Aegis', SP('I', 'III', 'V', 'VII')), (61012, 'Lucky Statue', L, 'Dungeon: 2× Rating Reward Rate', 'Affinity', SP('I', 'III', 'V', 'VII')),
          (61013, 'Primal Gem', L, 'Gem Drop Rate', 'Aegis', SP('II', 'IV', 'V', 'VII')), (61016, 'Treasure Detector', L, 'Vista Dispatch Default Major Success', 'Affinity', SP('IV', 'V', 'VII')), (61110, 'Infinity Hourglass', DK, H('Chrono Sand'), 'Affinity', SP('III', 'V', 'VII')),
          (61210, 'Sanctified Essence', WI, 'Destiny Fruit Growth SPD', 'Affinity', CHAOS), (61211, "Hero's Handbook", WI, 'EXP Gain Boost', 'Affinity', PAID), (61216, 'Travel Bag', WI, 'Basic Dispatch Rewards', 'Aegis', SP('VII')), (61219, 'Flavor Bonanza', WI, H('Treats'), 'Affinity', SP('V', 'VII')),
          (61310, "Philosopher's Stone", W, H('Stone'), 'Affinity', SP('II', 'IV', 'V', 'VII')), (61311, 'Vitality Elixir', W, 'Home Stamina Regen SPD', 'Aegis', PAID), (61319, 'Triumph Chime', W, H('Battle Essence'), 'Aegis', SP('VII')), (61410, 'Primal Forge', F, H('Raw Ore'), 'Affinity', CHAOS)]
EN = ['Wind', 'Water', 'Fire', 'Light', 'Dark']; MUE = [1, 1.1, 1.2, 1.3, 1.4, 1.5, 2]; STAR = [1, 1.4, 1.8, 2.2, 2.6, 3, 4]


def add(P):
    A = P['abc']; B = len(A); dec = lambda s, n: A.index(s[2 * n]) * B + A.index(s[2 * n + 1]) - 400; enc = lambda v: A[(v + 400) // B] + A[(v + 400) % B]
    base = next(x for x in P['relics'] if x['q'] == 3 and x['r'] == 0)['v']; part = {}
    for e, b in {(x[2], x[4]) for x in INCOME}:
        near = [x for x in P['relics'] if x['q'] >= 2 and x['e'] == e and x['b'] == f'{EN[e]} {b}']; rows = []
        for i in range(8):
            some = [(P['vals'][str(x['id'])][i], base[i][1] / x['v'][i][1]) for x in near if P['vals'][str(x['id'])][i]]; out = ''
            for n in range(len(some[0][0]) // 14 if some else (14 if not i else 32)):
                v = max(0, statistics.median(2 * (2 * dec(s, n * 7) - dec(s, n * 7 + 5)) * k for s, k in some)) if some else 0; out += ''.join(enc(round(v * m)) for m in MUE)
            rows.append(out)
        part[e, b] = rows
    s0 = max(x['s'] for x in P['relics']) + 1
    for n, (i, name, e, a, b, ob) in enumerate(INCOME):
        P['relics'].append(dict(id=i, n=name, q=3, e=e, r=0, a=a, b=f'{EN[e]} {b}', v=[[5 if i == 61211 else 10, z[1]] for z in base], pc=1, m=STAR, pw=[1, 0], task='', s=s0 + n, g=-1, ch=0, pk=0, ob=ob[:2] + [ob[2] or i + 2000])); P['vals'][str(i)] = part[e, b]
        for c in P['count']: c[e] += 1
    dest = os.path.join(SPRITES, 'relic_sheet3.webp')
    if not os.path.exists(dest):
        im = Image.open(os.path.join(SPRITES, 'relic_sheet2.webp')).convert('RGBA'); assert (s0 + len(INCOME) - 1) // 24 < im.height // 92
        for n, x in enumerate(INCOME):
            q = Image.open(os.path.join(ICONS, 'relics', f'{x[0]}.png')).convert('RGBA'); q = q.crop(q.getbbox()); q.thumbnail((88, 88), Image.LANCZOS); im.paste(q, ((s0 + n) % 24 * 92 + (92 - q.width) // 2, (s0 + n) // 24 * 92 + (92 - q.height) // 2))
        im.save(dest, quality=88, method=6)
    return P
