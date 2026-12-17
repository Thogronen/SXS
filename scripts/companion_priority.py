"""Gift priority per class from partner stat curves. Writes notes\\companion_priority.md."""
import csv, collections, re
curve = collections.defaultdict(dict)
for r in csv.reader(open('data/level_props.csv')):
    if r[0].isdigit() and 5000 <= int(r[0]) <= 5018:
        curve[int(r[0])].setdefault(int(r[1]), {})[r[2]] = int(r[3])
partners = [p for p in csv.DictReader(open('data/affinity_partners.csv', encoding='utf-8'))]
# Reference sheet (level 44 Mage): totals; base stat = same share of total as ATK (1880/6630).
TOT = {'Attack': 6630, 'MaxHp': 25600, 'Defence': 4290, 'Speed': 3690}
SHARE = 1880 / 6630
def effect(c, lvl):
    s = curve[c].get(lvl, {})
    v = lambda k: s.get(k, 0)
    def rel(stat, base): return (v(stat) + v(base) / 10000 * TOT[stat] * SHARE) / TOT[stat]
    dmg = 1.4 * rel('Attack', 'BaseAttackPercent') + 0.5 * rel('Speed', 'BaseSpeedPercent') + v('DmgAddPercent') / 10000
    tough = rel('MaxHp', 'BaseMaxHpPercent') + 0.5 * rel('Defence', 'BaseDefencePercent') + v('DmgReducePercent') / 10000
    return 100 * dmg, 100 * tough
CLASSES = {'Damage (Mage, Sorcerer, Warrior, Duelist)': (1.0, 0.3), 'Sage (mixed)': (0.7, 0.7), 'Knight (tank)': (0.4, 1.0)}
score = lambda c, w, l=30: sum(a * b for a, b in zip(effect(c, l), w))
used = sorted({int(p['curve']) for p in partners})
missing = [c for c in used if 30 not in curve[c]]
assert not missing, missing
story = [p for p in partners if p['map'] and p['name']]
out = ['# Companion gift priority by class', '',
 'Built by `python scripts\\companion_priority.py` from `TbNpcInfo` curves. Same order for free players and spenders; spenders just get further down it.',
 'Stat values are from the tables. The class weights and the reference character (level 44, ATK 6,630) are assumptions, so treat close scores as ties.', '']
for name, w in CLASSES.items():
    out += ['## ' + name, '', '| Order | Companion | Island map | Gift type | Score at affinity 30 | Damage % | Toughness % |', '|---|---|---|---|---|---|---|']
    ranked = sorted([p for p in story if p['kind'] != 'StarGod'], key=lambda p: (-round(score(int(p['curve']), w), 1), int(p['map']), p['name']))
    for i, p in enumerate(ranked, 1):
        d, t = effect(int(p['curve']), 30)
        out.append('| %d | %s | %s | %s | %.1f | +%.1f | +%.1f |' % (i, p['name'], p['map'], p['gift'].split(' ')[0] + (' goods' if p['gift'].startswith('Daily') else ''), score(int(p['curve']), w), d, t))
    out.append('')
out += ['## Star God companions (preferred gifts only, late maps)', '', '| Companion | Island map | Damage % at 30 | Toughness % at 30 |', '|---|---|---|---|']
for p in story:
    if p['kind'] == 'StarGod':
        d, t = effect(int(p['curve']), 30); out.append('| %s | %s | +%.1f | +%.1f |' % (p['name'], p['map'], d, t))
out += ['', 'Companions with no island in the table (event, skin and collaboration versions) are left out: their availability is unknown.',
 'Stars here are far stronger per level, but their gift cost and unlock conditions were not checked.']
open('notes/companion_priority.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
for name, w in CLASSES.items():
    r = sorted([p for p in story if p['kind'] != 'StarGod'], key=lambda p: -score(int(p['curve']), w))
    print(name)
    for p in r[:8]: print('   %-20s map %s c%s %.1f %s' % (p['name'], p['map'], p['curve'], score(int(p['curve']), w), ['%.1f' % x for x in effect(int(p['curve']), 30)]))
    print('  early:', [p['name'] for p in r if int(p['map']) <= 12][:4])
print('star', [(p['name'], effect(int(p['curve']), 30)) for p in story if p['kind'] == 'StarGod'][:2])
