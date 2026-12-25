"""Growth lines for the detail cards: what a relic, Technique, Charm, piece of gear or pet gives at every level, one line per star, rarity or finished aptitude page. -> growth.json
Relics: LevelProp x star scale x 1.2 (slotted). Techniques: share of ATK + fixed damage; the fixed part follows the curve of your rank, so it jumps when you rank up. Gear: stat x (1 + upgrade) x (1 + rarity). Pets: (level + points) x (1 + points in %).
The examples are the ones you wear on the You boards (setup_details.py)."""
import released
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(ROOT, 'scripts'), HERE]
import battle_sim as B, p_setup as S, p_pets3 as P3
# levels above 250 (relics: 25) belong to the update that is not released yet
q = B.q; TOP = 250; LV, UP, ATK, BASE = 70, 48, 15482, 9600      # example character: level, gear upgrade, ATK on the sheet; BASE ATK is an example too
STARTS = [1, 3, 6, 10, 16, 24]
# highest skill and gear level and the sub-rank you are in at each level
CAP = q('select SubRank,max(SkillLevel),max(EquipLevel),max(TreasureLevel) from TbSystemLevelLimitInfo group by SubRank order by 2')
def rank_at(l): return next(r for r, s, e, t in CAP if s >= l)
ids = {str(x) for g in (1, 31) for x, in q('select distinct LevelPropId from TbEntityPropGroupLevelInfo where GroupId=?', g)} | {'4005', '1200', '1214', '2010', '2011', '2021', '2022', '2023', '2001', '3000', '3012', '2050', '2051'}
rel = [61713, 62113]; ids |= {json.loads(q('select LevelPropId from TbTreasureInfo where ClassId=?', r)[0][0])['0'].__str__() for r in rel}
tech, charm, gear, pet = 10036, 10501, 20027, 'Kels'
c = q('select PassiveRankPropId,PassiveGroupLevelPropId,PassivePropFactors,PassiveRankFactorId from TbSkillInfo where ClassId=?', charm)[0]; cl = dict(q('select SubRank,LevelPropId from TbEntityPropGroupLevelInfo where GroupId=?', c[1])); ids |= {str(c[0]), str(c[3])} | {str(x) for x in cl.values()}
mp, mc, sc = q('select MainPropType,MainPropId,SecPropId from TbEquipInfo where ClassId=?', gear)[0]; ids |= {str(mc), str(sc)}; C = {}
for l in open(released.path(released.path('data/level_props.csv')), encoding='utf-8'):
    a = l.split(',')
    if a[0] in ids: C.setdefault((a[0], int(a[1])), {})[a[2]] = int(a[3])
print('missing', sorted(i for i in ids if not any(k[0] == i for k in C))); out = {}
star = lambda p: [C[('4005', k)][p] / 1e4 for k in range(7)]
def relic(r):
    lp, a, b = q('select LevelPropId,LevelPropTypes,StarPropTypes from TbTreasureInfo where ClassId=?', r)[0]; cv = str(json.loads(lp)['0']); o = {}
    for p in json.loads(a) + json.loads(b): o[p] = dict(v=[C[(cv, l)][p] * 1.2 for l in range(1, 26)], star=star(p))
    return o
out['relic'] = {r: relic(r) for r in rel}; out['relicAt'] = {r: S.STARS_OF[r] for r in rel}
f, rp = q('select PropFactors,RankPropId from TbEntityProp where EntityId=(select EcEntityId from TbSkillInfo where ClassId=?)', tech)[0]; print('technique', S.item_name(tech), f[:200], rp)
import importlib.util as iu
if 'SkillAttack1' not in f: f, rp = json.dumps(dict(SkillAttack1=1e4 * B.WIND_WAVE, SkillFixedAttack1=1e4 * B.WIND_WAVE)), 2010
f = json.loads(f); g = dict(q('select SubRank,LevelPropId from TbEntityPropGroupLevelInfo where GroupId=?', 1 if rp in (2010, 3000) else 31))
fx = [C.get((str(g[rank_at(l)]), l), {}).get('SkillFixedAttack1') for l in range(1, TOP + 1)]; print('fixed', fx[0], fx[69], fx[70], fx[-1], fx.count(None))
out['tech'] = dict(id=tech, n=S.item_name(tech), fx=fx, r=[[C[(str(rp), k)]['SkillAttack1'] * f['SkillAttack1'] / 1e8, C[(str(rp), k)]['SkillFixedAttack1'] * f['SkillFixedAttack1'] / 1e8] for k in range(1, 35)], at=S.XT[tech], atk=ATK)
p = next(iter(json.loads(c[2]))); k_ = json.loads(c[2])[p] / 1e4
out['charm'] = dict(id=charm, n=S.item_name(charm), p=p, v=[C[(str(cl[rank_at(l)]), l)][p] * k_ for l in range(1, TOP + 1)], r=[C.get((str(c[0]), k), {}).get(p, 1e4) / 1e4 * C.get((str(c[3]), k), {}).get(p, 1e4) / 1e4 for k in range(1, 35)], at=S.XCH.get(charm, (2, 0, 68)))
out['gear'] = dict(id=gear, n=S.item_name(gear), p=mp, base=C[(str(mc), LV)][mp], up=[1 + C[('1200', l)][mp] / 1e4 for l in range(1, TOP + 1)], base2=C[(str(sc), LV)]['Speed'], up2=[1 + C[('1200', l)].get('Speed', 0) / 1e4 for l in range(1, TOP + 1)], q=[1, 1.1, 1.25, 1.42, 1.62, 1.8], at=[4, UP]); print('gear rarity', C[('1214', 1)][mp])
pt = json.load(open(os.path.join(HERE, 'pets_stats.json'), encoding='utf-8')); info = P3.PETS[pet]; x = next(y for y in P3.data()['pets'] if y['n'] == pet); q0, t = x['q'], x['t']; import pet_model as pm
tree = pm.tree(t + 1 + 3 * q0, range(1, 11)); pages = []
for pg in range(0, 11):
    a = [0] * 14
    for n, d in tree.items():
        if d['page'] <= pg:
            for i, v in enumerate(pt['pats'][pt['idx'][str(t)][str(n)]][-1]): a[i] += v * [1, 1.1, 1.2][q0]
    pages.append([round(v, 5) for v in a])
out['pet'] = dict(id=info['id'], n=pet, lv=pt['base'][q0], pages=pages, ex=pt['ex'], at=[S.XP[pet][1], 1], nodes=len(tree))
for i in (0, 1, 2, 5, 10): print('page', i, pages[i])
# Power (scripts/rating.py; not checked against the game's own breakdown). A Technique or Charm: rank share + slot level share. X: rating of the four base stats of an example Elite III.
import rating as RT
acc = RT.Account(level=LV, subrank='Bronze3', profession='Shushi'); N = [RT.RANK_NUMS[k] for k in range(1, 35)]; n8 = RT.SLOTS['ActiveSkill'] + RT.SLOTS['PassiveSkill']; x0 = RT.x_base(acc)
out['skp'] = dict(n=N, a=RT.SKILL_RANK_SCORE * x0 / n8, b=[RT.SKILL_LEVEL_SCORE * RT.x_slot(acc, l) / n8 for l in range(1, TOP + 1)]); print('skill power', x0, out['skp']['a'], out['skp']['b'][69])
# a companion: what every affinity level gives you, and the rank that opens it
NPC = 8409; c5 = str(q('select LevelPropId from TbNpcInfo where Id=?', NPC)[0][0]); F5 = {}
for l in open(released.path(released.path('data/level_props.csv')), encoding='utf-8'):
    a = l.split(',')
    if a[0] == c5: F5.setdefault(int(a[1]), {})[a[2]] = int(a[3])
out['npc'] = dict(id=NPC, n='Killian', at=30, lv=[F5.get(i, {}) for i in range(1, 101)], cap=[r for r, in q('select SubRankLimit from TbNpcFriendshipLevelInfo where Id=? order by Level', NPC)][:100]); print({i: F5.get(i) for i in (10, 30, 100)})
out['caps'] = [[r, s, e, tr] for r, s, e, tr in CAP if s <= TOP]; json.dump(out, open(os.path.join(HERE, 'growth.json'), 'w', encoding='utf-8'), separators=(',', ':'))
print(os.path.getsize(os.path.join(HERE, 'growth.json')), out['relicAt'], {k: out[k]['at'] for k in ('tech', 'charm', 'gear', 'pet')}, out['relic'][61713]['Attack']['v'][:6])
