"""Free gift Affinity per island for the companions page (AFF in people_core.js). python people_income.py
Counts: scripts/gift_income.py (facts PL090/PL091) plus the Crucible of Hieromon, which that count misses (SW008).
Per day: the daily task gift (800), the Vault's free refresh (28), the weekly task (2 Epic = 1,600 a week), the Crucible's score rewards. Once: talks, free events, stages, achievements, the Crucible's first-clear gift per boss.
Not counted: bought gifts, commissions (they go to whoever posted the order), dated events.
Assumed: the Crucible is open from day 2 and played daily at SCORE of the boss's HP; achievements and Demon Battlefield stages spread over the first four islands by days; companion adventures on Aethyris (season 3); every gift goes to someone who likes it (x1.25)."""
import released
import collections, contextlib, io, os, sqlite3, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); os.chdir(ROOT); sys.path.insert(0, 'scripts')
with contextlib.redirect_stdout(io.StringIO()): import gift_income as G
db = sqlite3.connect('file:' + released.path('data/sxs.db') + '?mode=ro', uri=True)
SCORE = 2500  # best damage share of the boss, 10,000 = beaten
RANKS = ['Blackiron', 'Bronze', 'Silver', 'Gold', 'Saint', 'Legend', 'Angel', 'Godtouched1']
DAYS = [3, 8, 35, 67, 101, 101, 101, 101]; END = [sum(DAYS[:i + 1]) for i in range(8)]
TALK = [2720, 800, 2560, 4800, 1120, 8000, 32640, 14080]
pts = {**G.G, **G.ANY}

def ladder(i, score):
    return sum(pts.get(int(it), 0) * n for r, it, n in db.execute("select row_id,item_id,amount_min from item_flows where source_table='TbStepAwardInfo' and role='reward' and row_id like ?", (f'{i}/%',)) if int(r.split('/')[1]) <= score)

def phases(rank):
    return db.execute('select OpenDays,DailyStepAwardId from TbSecretAreaPhaseInfo where Rank=? order by "Index"', (rank,)).fetchall()

def crucible(i, score=SCORE, days=None):
    """Affinity on island i: day by day through the boss rotation; Verdantglade misses its first day."""
    left = (days if days is not None else DAYS[i]) - (1 if i == 0 else 0); got = 0; ph = phases(RANKS[i]); k = 0
    while left > 0:
        o, a = ph[k % len(ph)]; n = min(o, left); got += n * ladder(a, score) + (2400 if k < len(ph) else 0); left -= n; k += 1
    return got

ev = [0.0] * 8
for season, day, items in G.m['events']:
    a = collections.defaultdict(lambda: [0.0] * 5); G.add(a, 0, items); v = sum(a[0]); i = next((k for k in range(8) if day <= END[k]), 7) if not season else season + 1
    if i < 8: ev[i] += v

def parts(i, score=SCORE):
    d = DAYS[i] if i else 2
    return dict(crucible=crucible(i, score), daily=828 * d + 1600 * DAYS[i] / 7, events=ev[i], talks=TALK[i], once=(46720 + 18400) * DAYS[i] / 113 if i < 4 else 0, adventures=123200 if i == 4 else 0)

if __name__ == '__main__':
    o = []
    for i in range(8):
        p = parts(i); o.append(int(round(sum(p.values()) * 1.25, -2))); print(i, {k: round(v) for k, v in p.items()}, '=', o[-1])
    for s in (250, 2500, 10000):  # check: a real account's companions took 105,320 Affinity by day 11 (PL099)
        raw = sum(sum(parts(i, s).values()) for i in (0, 1)); print(f'by day 11 at {s / 100}% of the boss: {raw:.0f} plain, {raw * 1.25:.0f} if all liked')
    print('AFF', o, sum(o))
