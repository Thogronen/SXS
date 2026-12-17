r"""Daily stamina / tool plan built on MEASURED payouts (the client table counts are relative units; the server scales them).
Usage: python scripts\stamina_model.py C:\Github\SXS\data [regen_boost_pct=0] [slot_level_now=30]
Measured by the user at player level 41, assumed Bronze1 (M = measured, V = table, C = code reading, I = inference, U = unknown).
The previous table-count version is kept as stamina_model_tablecounts_old.py.
"""
import sys
from sxs_common import Data, data_dir

D = Data(data_dir())
boost = float(sys.argv[2]) / 100 if len(sys.argv) > 2 else 0.0
slot_now = int(sys.argv[3]) if len(sys.argv) > 3 else 30

# ---- measured (M) -------------------------------------------------------------------------
TAP = {'gold tap (Rolla)': 4050, 'iron tap (Raw Ore)': 407}      # per 5 stamina
KILL_BE = 502                                                     # Battle Essence per normal overworld kill, 5 stamina (user: 502 = table 150 x 3.35). One earlier kill gave 3190 (special mob or event, U)
SAND_TAP = None                                                   # not measured; table ratio predicts ~335 (I)
SAND_TAP_PRED = 10 * 10 * 3.35                                    # 335: rule 194 = 10 x item 50045 (8-12 sand) x 3.35 (V, see mining_model.py; gold/iron formula reproduces the measured 4,050 / 407)
REALM = {'Iron Hammer -> Raw Ore': ('Raw Ore', 428, 10), 'Gold Pickaxe -> Rolla': ('Rolla', 2948, 1),
         'Sand Shovel -> Chrono Sand': ('Chrono Sand', 211, 12), 'Worn Knuckles -> Battle Essence': ('Battle Essence', 368, 8)}
# shop buy price in Rolla per unit (V, General shop): ore 10, sand 12, essence 8
PRICE = {'Rolla': 1, 'Raw Ore': 10, 'Chrono Sand': 12, 'Battle Essence': 8}
TOOL_DAWNIUM = 20             # Vault: 5 tools = 100 Dawnium (V), 2 of 4 kinds a day
FREE_TOOLS = {'Iron Hammer': 5, 'Gold Pickaxe': 5, 'Worn Knuckles': 5, 'Sand Shovel': 10}   # dailies 7001, 7003, 7005+7012 (V)
SHOP_STAMINA_DAWNIUM = 144 / 30        # 4.8 (V), only for comparison; the user's Vault 30/day is free (M)

# ---- stamina income -----------------------------------------------------------------------
item57 = next(r for r in D.j('TbItemInfo') if r['ClassId'] == 57)
regen = item57['Effects'][0]['IncreaseSpeed'] * (1 + boost) * 24
vault_free = 30
tasks = 20 + 20            # daily 7005 and 7012 (V), once unlocked
bed = 2 * item57['Effects'][0]['IncreaseSpeed']   # Bed free 2 h speed-up (C)
income = regen + vault_free + tasks
print(f'## Stamina income per day')
print(f'- regen {regen:.0f} (5/h x {1+boost:.2f}, V; 10/h if a growth-acceleration double is live, U) + Vault free {vault_free} (M) + dailies 7005/7012 {tasks} (V) = {income:.0f}')
print(f'- + Bed 2 h free speed-up about {bed:.0f} (C, unconfirmed) -> {income+bed:.0f}. Passive regen stops at 300 held; do not sit at the cap.')
acts = income / 5
print(f'- {acts:.0f} five-stamina actions a day ({(income+bed)/5:.0f} with the Bed bonus)')

print('\n## Yield per action (measured, Bronze1, player level 41)')
print(f'- Gold tap (5 st): {TAP["gold tap (Rolla)"]:,} Rolla  = {TAP["gold tap (Rolla)"]/5:.0f} Rolla/stamina')
print(f'- Iron tap (5 st): {TAP["iron tap (Raw Ore)"]:,} Raw Ore = {TAP["iron tap (Raw Ore)"]/5:.1f} Ore/stamina (= {TAP["iron tap (Raw Ore)"]*10:,} Rolla at shop price)')
print(f'- Sand tap (5 st): 337 Chrono Sand (M, formula says {SAND_TAP_PRED:.0f})')
print(f'- Monster kill (5 st): {KILL_BE:,} Battle Essence = {KILL_BE/5:.0f}/stamina (= {KILL_BE*8:,} Rolla at shop price) + 0.301 chance of the tier-1 rank item (V, rank_promotion_sources.md; chance may also be server-scaled); kills give NO EXP (user-measured)')
print('- Material Realm hit (1 tool, no stamina): ' + '; '.join(f'{k}: {v[1]:,} {v[0]}' for k, v in REALM.items()))

print('\n## What one tool is worth, in stamina and in Dawnium (same-resource comparison)')
res_per_stam = {'Rolla': TAP['gold tap (Rolla)'] / 5, 'Raw Ore': TAP['iron tap (Raw Ore)'] / 5,
                'Chrono Sand': SAND_TAP_PRED / 5, 'Battle Essence': KILL_BE / 5}
for k, (res, amt, _) in REALM.items():
    st = amt / res_per_stam[res]
    print(f'- {k}: {amt:,} {res} = {st:.1f} stamina of the matching tap/kill; buying it costs {TOOL_DAWNIUM} Dawnium -> {st/TOOL_DAWNIUM*100:.0f} stamina per 100 Dawnium'
          + ('  (sand tap by formula)' if res == 'Chrono Sand' else ''))
print(f'  For reference the shop sells stamina at {SHOP_STAMINA_DAWNIUM:.1f} Dawnium each (20 stamina per 100 Dawnium), capped at 30 a day, which you already get free.')
print('  So: the free 25 tools a day are pure profit, Iron Hammer and Gold Pickaxe are the only ones worth buying with spare Dawnium, Worn Knuckles are not.')

print('\n## Free tools per day (V): ' + ', '.join(f'{n} x{c}' for n, c in FREE_TOOLS.items()))
day_free = {'Raw Ore': 5 * 428, 'Rolla': 5 * 2948, 'Battle Essence': 5 * 368, 'Chrono Sand': 10 * 211}
print('  free tools yield: ' + ', '.join(f'{v:,} {k}' for k, v in day_free.items()) + '  (task 7004 needs 5 realm hits, covered)')

print('\n## Needs that stamina serves right now')
slot = {r['Level']: r['LevelCostItems']['42200'] for r in D.j('TbSkillSlotUpgradeMaterialInfo')}
def slots_cost(a, b): return 8 * sum(slot[l] for l in range(a + 1, b + 1))
print(f'- Skill slot levels (BE, V): all 8 slots {slot_now} -> 41: {slots_cost(slot_now,41):,}; 41 -> 50: {slots_cost(41,50):,}. Each player level adds roughly {slots_cost(41,42)//1000}-{slots_cost(49,50)//1000}k (= {slots_cost(41,42)/KILL_BE:.1f}-{slots_cost(49,50)/KILL_BE:.1f} kills, {slots_cost(41,42)/KILL_BE*5:.0f}-{slots_cost(49,50)/KILL_BE*5:.0f} stamina).')
print(f'  41 -> 50 total {slots_cost(41,50)/KILL_BE:.0f} kills = {slots_cost(41,50)/KILL_BE*5:.0f} stamina. Slot level is capped by player level, so BE costs real stamina at 502 per kill.')
print('- Bronze2 promotion (V): 36,200 Rolla + 5 Depleted Core (43027, map 12 stages 5103-5106, ~16.6 kills = 83 stamina at 0.301) + 30 Copper Rose (free taps, ~14). Needs player level 50 first to be worth it.')
print('- Equipment 41 -> 70 (5 pieces): 530,850 Raw Ore + 1,061,700 Rolla = about 1,320 iron taps (6,600 stamina) + 264 gold taps. Relic cap is 5 at Bronze1 (4,500 sand + 750 rare sand + 14,850 Rolla per relic), so sand is minor now.')

print('\n## Daily plan (default, edit the numbers above)')
plan_stam = income
used = 0
print(f'Stamina to place: {income:.0f} (+{bed:.0f} if the Bed bonus is real)')
steps = []
steps.append(('Kills, first 30 stamina (daily 7003: 50 Dawnium, 5 Worn Knuckles, 20 Contribution Point)', 30, '6 kills = 3,012 BE (kills give no EXP, user-measured)'))
steps.append(('Kills for BE so skill slots catch up with the player level (Bed XP is fast, about 3 levels a day, so BE and not XP is the limit; 41->50 slots = 114k BE = 1,137 stamina, about 6 days of nothing else)', 80, f'{80/5:.0f} kills = {80/5*KILL_BE:,.0f} BE'))
steps.append(('Kills at map 12 stages 5103-5106 until 5 Depleted Core (one-off, ~83 stamina total, counts toward the lines above)', 0, 'rank item for Bronze2'))
used = sum(s[1] for s in steps)
rest = income - used
steps.append((f'Iron taps with the rest ({rest/5:.0f} taps), about 80%, plus gold taps about 20% (equipment levels need twice as much Rolla as Raw Ore in count, which is 5 iron taps per gold tap; the free Gold Pickaxes cover most Rolla)', rest, f'{rest/5*0.8*407:,.0f} Raw Ore + {rest/5*0.2*4050:,.0f} Rolla'))
for t, s, y in steps:
    print(f'- {t}: {s:.0f} stamina -> {y}')
print('- Equipment levels (cap 70 at Bronze1, not the player level) cost Raw Ore + Rolla per level: level 41 = 2,180 Ore + 4,360 Rolla per piece, 5 pieces = 10,900 Ore + 21,800 Rolla = 27 iron taps. This, not Battle Essence, is the big stamina sink. See mining_model.py section 4.')
print('- Weekly 8002 (400 stamina, 50 Dawnium) is hit automatically (about 190 a day = 1,330 a week).')
print('- Rank flowers (Bellflower / Copper Rose taps) cost 0 stamina: tap them whenever you pass (Copper Rose 30 for Bronze2).')
print('- All 25 free tools + any bought Iron Hammers / Gold Pickaxes every day (realm hits cost no stamina).')
print('\nUnmeasured: EXP per realm hit, what gave the 3190 kill, Grand Mine payout. Sand tap 337 measured.')
