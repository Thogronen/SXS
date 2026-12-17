"""Shared loaders for the stamina and rank-source scripts. Python 3, stdlib only."""
import csv, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")

def data_dir():
    return sys.argv[1] if len(sys.argv) > 1 else r'C:\Github\SXS\data'

class Data:
    def __init__(self, root):
        self.root = root
        self.names = {}
        with open(os.path.join(root, 'items.csv'), encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                self.names[int(r['id'])] = r['name_en']
        # English text pack fills names that items.csv leaves blank (43081.. etc.)
        try:
            keys = self.j('text/resolved_keys.json', raw=True)['keys']
            for k, v in keys.items():
                if k.startswith('item_') and k.endswith('_name'):
                    i = int(k[5:-5]) if k[5:-5].isdigit() else None
                    if i and not self.names.get(i) and v.get('5eaa2fd3'):
                        self.names[i] = v['5eaa2fd3']
        except Exception:
            pass
        self.rules = {}
        for r in self.j('TbRewardRuleInfo'):
            self.rules.setdefault(r['Id'], []).append(r)
        self.stages = {r['Id']: r for r in self.j('TbStageInfo')}
        self.levelnum = {r['Id']: r['Nums'] for r in self.j('TbLevelNumber')}
        self.monster_rules = {(r['GroupId'], r['MonsterId']): r['RuleIds'] for r in self.j('TbMonsterRewardInfo')}
        self.subranks = [r['SubRank'] for r in self.j('TbPlayerSubRankInfo')]

    def j(self, name, raw=False):
        p = os.path.join(self.root, name if raw else 'json/' + name + '.json')
        with open(p, encoding='utf-8') as f:
            return json.load(f)

    def nm(self, i):
        return self.names.get(i) or str(i)

    def subrank_index(self, name):
        """Index used by TbLevelNumber.Nums. Nums[0] is the 'None' slot, so Norank = 1 (matches x1.6 at Blackiron1, x3.35 at Bronze1, x10 at Gold1)."""
        return self.subranks.index(name) + 1

    def rule_drops(self, rid, subrank_idx=1, level=1):
        """Expected items per roll of one reward rule: list of (item, chance_per_roll, count).
        Percent = chance the rule fires; one entry is then picked by weight (client logic in RewardRuleInfoParser)."""
        out = []
        for r in self.rules.get(rid, []):
            if r.get('Condition'):
                continue  # conditional rows (map-group) are not used here
            tw = sum(r['WeightList']) or 1
            for k, (it, w, c) in enumerate(zip(r['IdList'], r['WeightList'], r['CountList'])):
                if w <= 0 or c <= 0:
                    continue
                cnt = float(c)
                if r.get('SubRankCountId') and len(r['SubRankCountId']) > k:
                    cnt *= self.levelnum[r['SubRankCountId'][k]][subrank_idx]
                out.append((it, r['Percent'] * w / tw, int(cnt)))
        return out

    def main_monster(self, stage):
        cnt = {}
        for wave in stage['WaveMonsterIds'] or []:
            for m in wave:
                cnt[m] = cnt.get(m, 0) + 1
        if not cnt:
            return None, False
        best = max(cnt.values())
        tied = sorted(m for m, c in cnt.items() if c == best)
        return tied[0], len(tied) > 1   # body size not available, so ties are flagged

    def stage_drops(self, sid, subrank_idx=1):
        """{item: (chance per kill, count)} for a public-map monster stage: stage Awards rules + main-monster rules."""
        st = self.stages[sid]
        mm, tie = self.main_monster(st)
        rules = list(st['Awards'] or [])
        rules += self.monster_rules.get((st['MonsterAwardGroupId'], mm), [])
        agg = {}
        for rid in rules:
            for it, p, c in self.rule_drops(rid, subrank_idx):
                a = agg.setdefault(it, [0.0, c])
                a[0] += p
                a[1] = max(a[1], c)
        return agg, mm, tie
