r"""Named list of repeatable tasks with rewards (English text pack).
Usage: python scripts\task_names.py C:\Github\SXS\data
TaskType meaning (my reading): Daily/Weekly = the Journal dailies and weeklies, Main = main quests, Branch = side quests,
Delegate = commissions (many, generated), BattlePass* = season pass tasks, SevenDayTask = new-player 7-day event."""
import json
from sxs_common import Data, data_dir
D = Data(data_dir())
K = D.j('text/resolved_keys.json', raw=True)['keys']
T = lambda k: (K.get(k) or {}).get('5eaa2fd3') or ''
tasks = D.j('TbTaskInfo')
def rewards(t):
    rw = {D.nm(int(k)): v for k, v in (t.get('Reward') or {}).items()}
    for rid in t.get('RewardRuleId') or []:
        for it, p, c in D.rule_drops(rid):
            rw[D.nm(it)] = rw.get(D.nm(it), 0) + c * p
    return rw
for ty in ('Daily', 'Weekly', 'BattlePassDaily', 'BattlePassWeekly', 'Map15GroupDaily'):
    print(f'\n## {ty}')
    for t in tasks:
        if t['TaskType'] == ty:
            cid = t['ClassId']; ac = t.get('AcquestCondition') or {}
            print(f'- {cid} {T(f"task_{cid}_title")}: {T(f"task_{cid}_desc")[:90]} -> {rewards(t)} (unlock {({k:v for k,v in ac.items() if k!="Jumpable" and v is not None})})')
n = [t for t in tasks if t['TaskType'] == 'Delegate' and (('57' in (t.get('Reward') or {})) )]
print(f'\nCommissions (Delegate) paying stamina directly: {len(n)} of {sum(1 for t in tasks if t["TaskType"]=="Delegate")}')
