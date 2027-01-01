"""The season after the last one in the tables, as the last one played again (facts.md FG178).

The game does not end where its tables do. So that a plan does not spend everything on its last day, it is worked out one
season further. That season has a day it opens but no levels, areas or gear in the tables. In its place the season before is
played a second time, with all that was kept: what was dated inside it comes again so many days later (Season Levels, events,
offers with an end, season rewards), what the next season would have brought or ended on its first day is left out, and the
engine is asked for the same day of the first time (tables.py `same_day`). These days count when a plan is judged and are
never part of the plan that is handed out (tables.py `REAL_LAST`)."""
import copy
from collections import defaultdict
from .tables import STAND_IN

FOREVER = 10 ** 6


def add(c):
    """Repeat the last season in `c`, if it goes past it. Before `by_slot`."""
    c.again = {}
    if not STAND_IN or c.last <= STAND_IN["end"]:
        return
    old, new, a, b, by = (STAND_IN[k] for k in ("old", "new", "start", "end", "shift"))
    inside = lambda x: a <= x <= b
    season = lambda n: n.replace(f"season {old} ", f"season {new} ") if n.startswith(f"season {old} ") else f"{n} again"
    own = {f"SEASON_SCORE_{old}": f"SEASON_SCORE_{new}", f"COUNT_season_score:{old}": f"COUNT_season_score:{new}"}       # what one season alone counts
    item = lambda i: own.get(i, i)
    amounts = lambda d: {item(i): v for i, v in d.items()}
    ladders = {n: season(n) for n, l in c.ladders.items() if inside(l.season_start) and l.season_end <= b}
    uses = {n: season(n) for n, u in c.uses.items() if u.season_id == old or inside(u.start_day) and u.end_day <= b}
    needs = lambda ns: [(ladders.get(n, n), v) for n, v in ns]
    c.again = {**ladders, **uses}

    dated = {(d, i): v for (d, i), v in c.once.items() if d <= b}
    c.once = defaultdict(float, dated)
    for (d, i), v in dated.items():
        if d >= a:
            c.once[d + by, item(i)] += v
    for n, m in ladders.items():
        l = copy.copy(c.ladders[n])
        l.name, l.start, l.within = m, 0, ladders.get(l.within, l.within)
        l.season_start, l.season_end = l.season_start + by, l.season_end + by
        l.steps = [copy.copy(s) for s in l.steps]
        for s in l.steps:
            s.cost, s.gives, s.flow, s.needs, s.day = amounts(s.cost), amounts(s.gives), amounts(s.flow), needs(s.needs), s.day + by if inside(s.day) else s.day
        c.ladders[m] = l
    for n, u in list(c.uses.items()):
        if n not in uses:
            if u.end_day == b:                  # only the next season's first day ended it
                u.end_day = b + by
            continue
        v = copy.copy(u)
        v.cost, v.flat, v.scaled, v.needs = amounts(u.cost), amounts(u.flat), amounts(u.scaled), needs(u.needs)
        v.pact = {k: (amounts(x), amounts(y)) for k, (x, y) in u.pact.items()}
        v.start_day = u.start_day + by if inside(u.start_day) else u.start_day
        v.end_day = u.end_day + by if u.end_day < FOREVER else u.end_day
        v.season_id = new if u.season_id == old else u.season_id
        if u.group_cap and all(x in uses for x, y in c.uses.items() if y.group_cap == u.group_cap):
            v.group_cap = f"{u.group_cap} again"
            if u.group_cap in c.group_caps:
                c.group_caps[v.group_cap] = c.group_caps[u.group_cap]
        c.uses[uses[n]] = v
    for n in uses:
        if n in c.versions:
            c.versions[uses[n]] = [uses.get(x, x) for x in c.versions[n]]
    for n in ladders:
        if n in c.pools:
            c.pools[ladders[n]] = [ladders.get(x, x) for x in c.pools[n]]
    c.counted |= {item(i) for i in c.counted}
    c.season_score_items += [(new, e + by, item(i)) for s, e, i in c.season_score_items if s == old]
    c.awards += [(d + by, pays) for d, pays in c.awards if inside(d)]
    c.limit("The season after the last one in the tables is the last one again; its days are never shown", "TbAstrologicalSeasonConfig")
