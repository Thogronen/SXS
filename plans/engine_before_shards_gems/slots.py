"""Gear, skill slots and relic slots as the game sells them: one piece or slot a level, not all of them at once.

The systems say what a whole level costs; `by_slot` cuts each into one step a slot, and a ladder's level then counts slots:
level 12 of five pieces with two of them at 13 is 62. What a whole level opens or asks for counts from its last slot on."""
import math
from .frame import Step
from .strength import slots_of


def by_slot(c):
    """Cut the levels of every ladder with slots into single slots, and what asks for such a level along with them."""
    many = {n: l.slots for n, l in c.ladders.items() if l.slots > 1}
    for n, k in many.items():
        if slots_of(n) != k:
            raise ValueError(f"{n}: the tables have {k} slots, the engine {slots_of(n)}")
    up = lambda needs: [(a, b * many.get(a, 1)) for a, b in needs]
    for n, l in c.ladders.items():
        for s in l.steps:
            s.needs = up(s.needs)
        if n not in many:
            continue
        k, steps = many[n], []
        for at, s in enumerate(l.steps):
            pays = l.paid[at] if l.paid else k
            needs = s.needs + ([(l.within, at + 1)] if l.within and at >= l.start else [])
            counts = {i: v for i, v in s.gives.items() if str(i).startswith(("COUNT_", "SEASON_SCORE_"))}      # these go with each slot
            for q in range(k):
                pay, end = q >= k - pays, q == k - 1
                gives = {i: v / max(pays, 1) for i, v in counts.items()} if pay or (not pays and end) else {}
                if end:
                    gives.update({i: v for i, v in s.gives.items() if i not in counts})
                steps.append(Step(cost={i: v / pays for i, v in s.cost.items()} if pay else {}, gives=gives, flow=dict(s.flow) if end else {},
                                  needs=list(needs), day=s.day, power=s.power))
        had = l.paid[l.start] if l.paid and l.start < len(l.paid) else k
        size = l.block
        l.block = (lambda e, size=size, k=k: k * size(math.ceil(e / k))) if callable(size) else k * size
        l.steps, l.start, l.within = steps, l.start * k + k - had, ""
    for u in c.uses.values():
        u.needs = up(u.needs)
