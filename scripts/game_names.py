"""In-game English names for the ids the data files use (ranks, classes, elements, stats, gear slots, item types, qualities).
Reads data\\text\\resolved_keys.json (the client localisation; do not open by hand, ~34 MB) and data\\sxs.db.
Writes data\\game_names.csv: group, file_name, game_name, source_key.
Use it whenever text is shown to players: never show file names such as Bronze1, Shushi or Defence.
Run: python scripts\\game_names.py
"""
import csv, json, os, sqlite3

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
K = json.load(open(os.path.join(D, 'text', 'resolved_keys.json'), encoding='utf-8'))['keys']


def en(key):
    v = K.get(key)
    if isinstance(v, dict):
        for x in v.values():
            if x and x.isascii():
                return x.strip()
        return None
    return v


rows = []


def add(group, file_name, key):
    name = en(key)
    if name:
        rows.append((group, file_name, name, key))


# ranks: Rank.<tier> gives the tier name; sub-ranks 1/2/3 are shown as I/II/III (strings 下位/中位/上位 = I/II/III)
for k in K:
    if k.startswith('Rank.'):
        add('rank_tier', k[5:], k)
tier = {r[1]: r[2] for r in rows if r[0] == 'rank_tier'}
db = sqlite3.connect(os.path.join(D, 'sxs.db'))
roman = {'1': 'I', '2': 'II', '3': 'III'}
for (sub,) in db.execute('select SubRank from TbPlayerSubRankInfo order by LevelLimit'):
    if sub == 'Norank':
        rows.append(('rank', sub, tier.get('Norank', 'No Rank'), 'Rank.Norank'))
    elif '_' in sub:  # e.g. Godtouched1_2: tier Godtouched1 (Ethereal I), step 2; how the game prints the step is not verified
        t, step = sub.split('_')
        rows.append(('rank', sub, f"{tier[t]} ({roman[step]})", f'Rank.{t} + step {step} (format unverified)'))
    else:
        t, step = sub[:-1], sub[-1]
        rows.append(('rank', sub, f"{tier[t]} {roman[step]}", f'Rank.{t} + 下位/中位/上位'))
for k in K:
    if k.startswith('profession_name_'):
        add('class', k[len('profession_name_'):], k)
    elif k.startswith('ElementType.'):
        add('element', k[12:], k)
    elif k.startswith('PropType.'):
        add('stat', k[9:], k)
    elif k.startswith('EquipPos.'):
        add('gear_slot', k[9:], k)
    elif k.startswith('ItemType.'):
        add('item_type', k[9:], k)
    elif k.startswith('Quality.'):
        add('quality', k[8:], k)

rows.sort()
out = os.path.join(D, 'game_names.csv')
with open(out, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['group', 'file_name', 'game_name', 'source_key'])
    w.writerows(rows)
from collections import Counter
print(out, dict(Counter(r[0] for r in rows)))
