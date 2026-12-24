"""Numbers for the companions page -> people_data.json. Affinity curves, Affinity needed, typical stats per island (data/region_characters.json), what each stat is worth to each class (stat_worth.json).
stat_worth.json is measured on the fight engine by stat_worth.mjs: how much better a fight goes with 10% more of a stat, or 5 points more of a rate. Mean of bosses, packs and arena on three islands. Not checked against the real game."""
import csv, collections, json, os, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
KEYS = ['Attack', 'MaxHp', 'Defence', 'Speed', 'BaseAttackPercent', 'BaseMaxHpPercent', 'BaseDefencePercent', 'BaseSpeedPercent', 'DmgAddPercent', 'DmgReducePercent', 'CritRatePercent', 'CritAvoidPercent', 'BlockPercent', 'BlockAvoidPercent']
W = ['ATK', 'HP', 'DEF', 'SPD', 'dmgAdd', 'dmgRed', 'crit', 'critRes', 'block', 'pierce', 'critPow']
def lines(con):
    """One average stat line on a Mythic piece per island (gear_scaling.md section 5), and what a mastery or resistance line does (line_worth.mjs, at level 44).
    Their effect goes with line / the monsters' resistance (BattleFormulaHandler), so it is scaled to each island's usual monster."""
    isl = json.load(open(os.path.join(ROOT, 'data', 'region_characters.json')))['islands']; grp = dict(con.execute('select SubRank,LevelPropID from TbRolePropGroupInfo where ID=1').fetchall())
    R = {(int(r['class_id']), int(r['level']), r['prop']): float(r['value_raw']) for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'level_props.csv'), encoding='utf-8-sig'))}
    gl = [[round(1.025 * R[(1100 + i, isl[str(i)]['level'], k)]) for k in KEYS[:4]] for i in range(8)]; rat = lambda c, g, l: 1.025 * R[(c, l, 'ElementMaster')] / R[(g, l, 'BaseElementResistance')]
    raw = json.load(open(os.path.join(HERE, 'line_worth.json'))); r44 = rat(1101, 3, 44); mast = []
    for c in ('Shushi', 'Xianzhe', 'Huwei', 'Doushi'): ks = [k for k in raw if k.split('|')[1] == c]; mast.append([round(sum(raw[k][w][0] for k in ks) / len(ks), 2) for w in ('EM', 'ER', 'KM', 'KR')])
    return dict(gl=gl, mast=mast, mr=[round(rat(1100 + i, grp[isl[str(i)]['subrank']], isl[str(i)]['level']) / r44, 3) for i in range(8)])
def share():
    """Which part of a stat the 'Base' percentages work on, per island: level + rank + class base (Mage 20, Sorcerer 20; class levels assumed) over the typical character's total with gear. Relics and Fantomons are not in the total, so the real part is a little smaller."""
    sys.path.insert(0, os.path.join(ROOT, 'scripts')); import region_characters as R, rating_stats_per_class as r; r.SUBRANK.update(R.subrank_index()); isl = json.load(open(os.path.join(ROOT, 'data', 'region_characters.json')))['islands']; o = []
    for i in range(8):
        x = isl[str(i)]; a = r.Account(level=x['level'], subrank=x['subrank'], profession='Shushi', class_levels={'Fashi': 20, 'Shushi': 20}); st = r.apply_base_rates(r.add(*r.base_parts(a, a.level))); o.append([round(st['Base' + k] / x['stats'][k], 3) for k in KEYS[:4]])
    return o
def main():
    import p_people; P, cv = p_people.people(); con = sqlite3.connect('file:' + os.path.join(ROOT, 'data', 'sxs.db') + '?mode=ro', uri=True)
    raw = json.load(open(os.path.join(HERE, 'stat_worth.json'))); worth = []
    for c in ('Shushi', 'Xianzhe', 'Huwei', 'Doushi'):
        ks = [k for k in raw if k.split('|')[1] == c]; worth.append([round(sum(raw[k][w][0] for k in ks) / len(ks), 2) for w in W])
    cur = {}
    for c in sorted({p['cv'] for p in P}):
        prev, o = {}, []
        for l in range(1, 101): o.append([[KEYS.index(k), v - prev.get(k, 0)] for k, v in cv[c][l].items() if k in KEYS and v != prev.get(k, 0)]); prev = cv[c][l]
        cur[c] = o
    isl = json.load(open(os.path.join(ROOT, 'data', 'region_characters.json')))['islands']; score = dict(con.execute('select PropType,Score from TbPropCfgInfo'))
    nm = dict(con.execute('select id,name from items where id between 1100 and 1135'))
    out = dict(P=[[p['id'], p['n'], int(p['gilt']) + (p['cv'] in (5017, 5018)), p_people.MAPS.index(p['m']), list(p_people.GIFT).index(p['g']), p['c'], p['cv']] for p in P], cur=cur, exp=[r[0] for r in con.execute('select FriendshipExp from TbNpcFriendshipLevelInfo where Id=8402 order by Level')],
               base=[[isl[str(i)]['stats'][k] for k in KEYS[:4]] for i in range(8)], worth=worth, score=[score[k] for k in KEYS[:4]], pscore=[score[k] for k in KEYS[8:]], cap=[50, 80] + [100] * 6, gifts=[[[g + d, nm[g + d], v] for d, v in ((4, 160), (5, 160), (2, 800), (3, 800), (0, 2400), (1, 2400))] for g in p_people.GIFT.values()], **lines(con), sh=share())
    json.dump(out, open(os.path.join(HERE, 'people_data.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(os.path.getsize(os.path.join(HERE, 'people_data.json')) // 1024, 'KB', len(P), out['score'], worth)
if __name__ == '__main__': sys.path.insert(0, HERE); main()
