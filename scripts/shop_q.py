r"""Query the shop wiki: python scripts\shop_q.py <command> [args]
Commands:
  buy [text]        offers with verdict BUY ALWAYS / BUY IF (optionally filtered by text in the item or shop)
  skip [text]       offers with verdict SKIP
  find <text>       any offer whose item name contains the text (all verdicts)
  rank [name]       rank table (in-game or table name), e.g. rank "Elite I"
  rules [topic]     decision rules (topic: currency, tools, refresh, stellatie, season, ...)
  plan              the daily Dawnium routine in order
  ranks [name]      per-rank master table (supply per day, promotion cost, Stellatie in stamina, refreshes, buy and skip)
  income / sinks    where Dawnium comes from and where it can go
  measure           your measured realm hits
  assume            assumptions and what breaks if they are wrong
  sql "<select>"    raw SQL against data\shop_wiki.db (tables: offers, rank_table, rank_names, measurements, rules, assumptions)
Rebuild the db after changing inputs: python scripts\shop_wiki.py
"""
import os, sqlite3, sys

db = sqlite3.connect(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'shop_wiki.db'))
db.row_factory = sqlite3.Row

def show(rows, width=26):
    rows = list(rows)
    if not rows: print('(none)'); return
    cols = rows[0].keys()
    print(' | '.join(cols))
    for r in rows[:400]:
        print(' | '.join(str(r[c])[:width * 3 if c in ('reason', 'rule', 'assumption', 'note', 'effect_if_wrong', 'sink', 'what_you_get', 'verdict', 'source_note', 'action', 'why') else width] for c in cols))
    if len(rows) > 400: print(f'... {len(rows) - 400} more rows')

a = sys.argv[1:]
if not a or a[0] in ('-h', '--help'): print(__doc__); sys.exit()
c, t = a[0], (a[1] if len(a) > 1 else None)
like = f'%{t}%' if t else '%'
if c in ('buy', 'skip'):
    v = "('BUY ALWAYS','BUY IF')" if c == 'buy' else "('SKIP')"
    show(db.execute(f"select shop, item, count, currency, expected_price as price, round(appear_prob_per_day,2) as p_day, verdict, reason from offers where verdict in {v} and eligible_now=1 and (item like ? or shop like ?) order by verdict, p_day desc", (like, like)))
elif c == 'find':
    show(db.execute("select shop, offer_id, item, count, currency, expected_price as price, verdict, reason from offers where item like ?", (like,)))
elif c == 'rank':
    show(db.execute("select n.in_game_name, n.table_name, r.multiplier, r.stamina_R, r.stellatie_R_list, r.stellatie_S_at_mean_discount as stel_S, r.refresh1_S, r.exp_saving_per_refresh_S as saving_S, r.refreshes_worth_all_bundles as refreshes from rank_table r join rank_names n on n.table_name = r.rank where n.in_game_name like ? or n.table_name like ?", (like, like)))
elif c == 'rules': show(db.execute("select id, topic, rule, status from rules where topic like ?", (like,)))
elif c == 'ranks': show(db.execute("select in_game_rank as rank, multiplier as m, stamina_R, stamina_day_in_Rolla_eq as gold_taps_R_day, free_tools_value_S_per_day as free_tools_S_day, promotion_Rolla_to_next_rank as promo_R, days_to_afford_promotion_stamina_gold as days_stam, days_to_afford_promotion_free_gold_tools as days_tools, vault_stellatie_50D_in_S as vault_stel_S, rolla_shop_stellatie_S_at_mean as shop_stel_S, refreshes_worth as refr from rank_plan where in_game_rank like ? or table_name like ?", (like, like)))
elif c == 'plan': show(db.execute('select * from daily_plan order by step'))
elif c == 'income': show(db.execute('select * from dawnium_income'))
elif c == 'sinks': show(db.execute('select * from dawnium_sinks where sink like ?', (like,)))
elif c == 'measure': show(db.execute('select * from measurements'))
elif c == 'assume': show(db.execute('select * from assumptions'))
elif c == 'sql': show(db.execute(t))
else: print(__doc__)
