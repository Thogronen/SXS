"""Decode level blessing, system level caps and milestone rewards (read-only on data/sxs.db).

Writes: data/system_level_caps.csv, data/milestones.csv, data/level_bless.csv,
        data/system_level_gap_rules.csv, data/_milestones_caps_summary.json (numbers used by the note).
Yardstick (notes/shop_value.md, assumed): 1 Dawnium (D)=1, 1 Rolla = 1/207.5 D, 1 Stamina = 4.8 D.
Other items are valued at TbItemInfo.Price when it is priced in Dawnium (key "2") or Rolla (key "1");
items with no price (chests, EXP, score tokens) are listed as unvalued and add 0.
Rank-scaled reward rules (SubRankCountId) are evaluated at REF_SUBRANK.
"""
import csv, json, sqlite3, collections, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, 'data', 'sxs.db')
REF_SUBRANK = 'Bronze1'   # Elite I
R_PER_D = 207.5
con = sqlite3.connect('file:' + DB.replace('\\', '/') + '?mode=ro', uri=True)
con.row_factory = sqlite3.Row
Q = lambda s, a=(): con.execute(s, a).fetchall()


def jl(x, default=None):
    if x is None or x == '':
        return default
    try:
        return json.loads(x) if isinstance(x, str) else x
    except Exception:
        return default


# ---- names -------------------------------------------------------------------
rank_name, class_name = {}, {}
with open(os.path.join(ROOT, 'data', 'game_names.csv'), encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        if r['group'] in ('rank', 'rank_tier'):
            rank_name[r['file_name']] = r['game_name']
        elif r['group'] == 'class':
            class_name[r['file_name']] = r['game_name']
item_name = {r['id']: r['name'] for r in Q('select id,name from items')}
item_price = {}
for r in Q('select ClassId,Price from TbItemInfo'):
    p = jl(r['Price'], {}) or {}
    item_price[r['ClassId']] = p


def rn(x):
    return rank_name.get(x, x)


def iname(i):
    return item_name.get(int(i), 'item %s' % i)


def item_value(i):
    """value in D of one item, or None when unpriced."""
    i = int(i)
    if i == 2:
        return 1.0
    if i == 1:
        return 1.0 / R_PER_D
    if i == 57:
        return 4.8
    p = item_price.get(i) or {}
    if '2' in p:
        return float(p['2'])
    if '1' in p:
        return float(p['1']) / R_PER_D
    return None


subranks = [r['SubRank'] for r in Q('select SubRank from TbPlayerSubRankInfo order by rowid')]
sr_idx = {s: i for i, s in enumerate(subranks)}
level_number = {r['Id']: jl(r['Nums'], []) for r in Q('select Id,Nums from TbLevelNumber')}
rules = collections.defaultdict(list)
for r in Q('select Id,Order_ as o,Condition,Percent,IdList,WeightList,CountList,SubRankCountId from TbRewardRuleInfo'
           .replace('Order_', '"Order"')):
    rules[r['Id']].append(r)


def eval_rule(rid, ref=REF_SUBRANK):
    """expected items of a reward rule -> (dict item->expected count, flags)"""
    out, flags = collections.defaultdict(float), set()
    for r in rules.get(rid, []):
        if r['Condition']:
            flags.add('conditional')
        ids, w, c = jl(r['IdList'], []), jl(r['WeightList'], []), jl(r['CountList'], [])
        s = jl(r['SubRankCountId'], []) or []
        pct = r['Percent'] if r['Percent'] is not None else 1.0
        tw = sum(w) or 1
        for k, it in enumerate(ids):
            cnt = c[k] if k < len(c) else (c[-1] if c else 1)
            if s:
                lid = s[k] if k < len(s) else s[-1]
                nums = level_number.get(lid)
                if nums and sr_idx.get(ref, 0) < len(nums):
                    cnt = cnt * nums[sr_idx[ref]]
                flags.add('rank-scaled@' + rn(ref))
            wk = (w[k] / tw) if w else 1.0 / len(ids)
            out[int(it)] += pct * wk * cnt
    if rid not in rules:
        flags.add('rule-missing')
    return out, flags


def price_items(d):
    """d: item->count. returns (value D, exp, unvalued list)"""
    val, exp, un = 0.0, 0.0, []
    for i, n in d.items():
        i = int(i)
        if i == 50:
            exp += n
            continue
        v = item_value(i)
        if v is None:
            un.append('%s x%g' % (iname(i), n))
        else:
            val += v * n
    return val, exp, un


def fmt_items(d):
    return '; '.join('%s x%g' % (iname(i), round(n, 2)) for i, n in sorted(d.items()))


# ---- 1. system_level_caps.csv --------------------------------------------------
sub = {r['SubRank']: r for r in Q('select * from TbPlayerSubRankInfo')}
caps = Q('select * from TbSystemLevelLimitInfo order by rowid')
out = []
for r in caps:
    s = r['SubRank']
    tier = s.rstrip('0123456789_') if not s.startswith('Godtouched') else s.split('_')[0][:-1] if False else s
    out.append(dict(
        rank=rn(s), subrank_file=s, player_base_level=r['PlayerLevel'], player_bless_level=r['PlayerBlessLevel'],
        player_total_level=r['PlayerLevel'] + r['PlayerBlessLevel'],
        skill_base_cap=r['SkillLevel'], skill_bless_cap=r['SkillBlessLevel'], skill_total_cap=r['SkillLevel'] + r['SkillBlessLevel'],
        equip_base_cap=r['EquipLevel'], equip_bless_cap=r['EquipBlessLevel'], equip_total_cap=r['EquipLevel'] + r['EquipBlessLevel'],
        pet_base_cap=r['PetLevel'], pet_bless_cap=r['PetBlessLevel'], pet_total_cap=r['PetLevel'] + r['PetBlessLevel'],
        relic_base_cap=r['TreasureLevel'], relic_bless_cap=r['TreasureBlessLevel'], relic_total_cap=r['TreasureLevel'] + r['TreasureBlessLevel'],
        gem_level_limit=sub[s]['GemLevelLimit'] if s in sub else '',
        promotion_cost=json.dumps({iname(k): v for k, v in (jl(sub[s]['Items'], {}) or {}).items()}) if s in sub else '',
        relic_prop_bless_id=sub[s]['TreasurePropBless'] if s in sub else '', pet_prop_bless_id=sub[s]['PetPropBless'] if s in sub else ''))
with open(os.path.join(ROOT, 'data', 'system_level_caps.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader()
    w.writerows(out)

# gap rules + level bless
gap = Q('select * from TbSystemLevelGapLimitInfo order by DevelopType,SeasonId,Level')
seasons = {r['Season']: r['Rank'] for r in Q('select Season,Rank from TbAstrologicalSeasonConfig')}
with open(os.path.join(ROOT, 'data', 'system_level_gap_rules.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['system', 'season_id', 'season_rank', 'level_from_above', 'min_slot_level_required', 'is_open'])
    for r in gap:
        w.writerow([{'Skill': 'Skill', 'Pet': 'Pet', 'Treasure': 'Relic'}.get(r['DevelopType'], r['DevelopType']), r['SeasonId'],
                    rn(seasons.get(r['SeasonId'], '?')), r['Level'], r['LimitLevel'], r['IsOpen']])
bless = Q('select * from TbLevelBlessInfo order by Rank,BlessLevel')
prev, cum_rows = {}, []
with open(os.path.join(ROOT, 'data', 'level_bless.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['rank', 'bless_level', 'cumulative_bless_exp', 'exp_for_this_level', 'season_score'])
    for r in bless:
        p = prev.get(r['Rank'], 0)
        w.writerow([rn(r['Rank']), r['BlessLevel'], r['Exp'], r['Exp'] - p, r['SeasonScore']])
        prev[r['Rank']] = r['Exp']

# ---- 2. milestones.csv ---------------------------------------------------------
M = []


def add(cat, src, sid, ttype, trig, tlevel, rank, items, note='', rules_used=''):
    val, exp, un = price_items(items)
    M.append(dict(category=cat, source=src, source_id=sid, trigger_type=ttype, trigger=trig, trigger_level=tlevel, trigger_rank=rank,
                  reward=fmt_items(items), exp=round(exp, 1), value_D=round(val, 2), unvalued='; '.join(un), note=note))


def cond_text(fc):
    fc = jl(fc, {}) or {}
    fc = {k: v for k, v in fc.items() if k != 'Jumpable'}
    lvl = fc.get('Level', '')
    rank = ''
    for k in ('SubRank', 'Rank'):
        if k in fc:
            rank = rn(str(fc[k]))
    parts = []
    for k, v in fc.items():
        parts.append('%s%s' % (k, ('=' + (rn(v) if isinstance(v, str) else str(v)))))
    ttype = 'level' if 'Level' in fc and len(fc) <= 3 else ('rank' if rank else ('map' if 'MapClassId' in fc else 'other'))
    return ttype, ', '.join(parts), lvl, rank


def task_items(r):
    d = collections.defaultdict(float)
    for k, v in (jl(r['Reward'], {}) or {}).items():
        d[int(k)] += v
    flags = []
    for rid in jl(r['RewardRuleId'], []) or []:
        e, fl = eval_rule(int(rid))
        for k, v in e.items():
            d[k] += v
        flags += sorted(fl)
        flags.append('rule %s' % rid)
    return d, flags


milestone_types = ('Main', 'Profession', 'AchievementTitle', 'Branch', 'Daily', 'Weekly', 'Map15GroupDaily')
for r in Q('select ClassId,TaskType,Reward,RewardRuleId,FinishCondition,CompletedTimes from TbTaskInfo where TaskType in (%s) order by ClassId'
           % ','.join('?' * len(milestone_types)), milestone_types):
    d, fl = task_items(r)
    if not d:
        continue
    tt, trig, lvl, rank = cond_text(r['FinishCondition'])
    add('task:' + r['TaskType'], 'TbTaskInfo', r['ClassId'], tt, trig, lvl, rank, d, '; '.join(sorted(set(fl))))

# seven-day tasks -> activity/day
task_day = {}
for r in Q('select ActivityId,Days,Tasks from TbSevenDayTaskInfo'):
    for t in jl(r['Tasks'], []):
        task_day[t] = ('act %s' % r['ActivityId'], 'day %s' % r['Days'])
for r in Q('select ActivityId,TaskGroupType,Tasks from TbSevenDayTaskGroupInfo'):
    for t in jl(r['Tasks'], []):
        task_day[t] = ('act %s' % r['ActivityId'], r['TaskGroupType'])
for r in Q("select ClassId,Reward,RewardRuleId,FinishCondition from TbTaskInfo where TaskType='SevenDayTask' order by ClassId"):
    d, fl = task_items(r)
    act, day = task_day.get(r['ClassId'], ('?', '?'))
    tt, trig, lvl, rank = cond_text(r['FinishCondition'])
    add('sevenday:task', 'TbTaskInfo', r['ClassId'], tt, '%s %s: %s' % (act, day, trig), lvl, rank, d, '; '.join(sorted(set(fl))))

# seven-day score rewards
score_to_act = {}
for r in Q('select ActivityId,Phase,Scores from TbSevenDayTaskPhaseInfo'):
    for s in jl(r['Scores'], []):
        score_to_act[s] = (r['ActivityId'], r['Phase'])
for r in Q('select Id,Score,Rewards,IsMainReward from TbSevenDayTaskScoreRewardInfo order by Id'):
    rw = jl(r['Rewards'], {})
    vals = []
    for cls, items in rw.items():
        vals.append((cls, {int(k): v for k, v in items.items()}))
    d0 = vals[0][1]
    same = all(v[1] == d0 for v in vals)
    act, ph = score_to_act.get(r['Id'], ('?', '?'))
    note = 'main reward' if r['IsMainReward'] else ''
    if not same:
        note += ' class-specific: ' + ' | '.join('%s: %s' % (class_name.get(c, c), fmt_items(v)) for c, v in vals)
    add('sevenday:score', 'TbSevenDayTaskScoreRewardInfo', r['Id'], 'score', 'act %s phase %s: score >= %s' % (act, ph, r['Score']), '', '', d0, note.strip())

# step awards (boss/activity damage steps, not player milestones)
step_users = {}
for tbl, col in (('TbActivityDifficultyChallengeInfo', 'StepAwardId'), ('TbActivityDifficultyChallengeInfo', 'SpecialStepAwardId'),
                 ('TbActivityDomainFunnyBossInfo', 'DailyStepRewardId'), ('TbJointStrikePhaseInfo', 'DailyStepAwardId'),
                 ('TbSecretAreaPhaseInfo', 'DailyStepAwardId')):
    for r in Q('select distinct "%s" v from %s' % (col, tbl)):
        step_users.setdefault(r['v'], set()).add('%s.%s' % (tbl[2:-4], col))
for r in Q('select "Index" idx,Score,RewardId from TbStepAwardInfo order by 1,2'):
    e, fl = eval_rule(r['RewardId'])
    add('stepaward', 'TbStepAwardInfo', '%s/%s' % (r['idx'], r['RewardId']), 'activity score', 'step list %s: score >= %s (%s)' % (r['idx'], r['Score'], ', '.join(sorted(step_users.get(r['idx'], ['unreferenced?'])))),
        '', '', e, '; '.join(sorted(fl)))

with open(os.path.join(ROOT, 'data', 'milestones.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(M[0].keys()))
    w.writeheader()
    w.writerows(M)

# ---- summaries for the note ----------------------------------------------------
S = {}
S['milestone_rows'] = collections.Counter(m['category'] for m in M)
S['milestone_value'] = {c: round(sum(m['value_D'] for m in M if m['category'] == c), 1) for c in S['milestone_rows']}
S['rankkeep'] = [dict(r) for r in Q('select Rank,count(*) n,min(RankKeepDays) lo,max(RankKeepDays) hi,min(StartPlanesId) p0,max(EndPlanesId) p1 from TbRankKeepTimeOverrideInfo group by Rank')]
S['itemtime'] = [dict(id=r['ClassId'], name=iname(r['ClassId']), hours=r['Duration'], group=r['EndGroupId'], overlap=r['CanOverlapTime'], max=r['MaxDuration'])
                 for r in Q('select * from TbItemTimeLimitInfo order by ClassId')]
json.dump(S, open(os.path.join(ROOT, 'data', '_milestones_caps_summary.json'), 'w'), indent=1, default=str)
print(json.dumps(S['milestone_rows']), json.dumps(S['milestone_value']))
print('caps rows', len(out), 'gap rows', len(gap), 'bless rows', len(bless), 'milestones', len(M))
