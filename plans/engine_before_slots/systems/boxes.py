"""Chests with a choice: each one in the bag is opened for one of what it offers, which the plan chooses."""
from ..frame import Use
from ..tables import BOXES, M


def add(c, start):
    held = set(c.have) | set(c.base) | {i for _d, i in c.once}
    held |= {i for l in c.ladders.values() for s in l.steps for d in (s.gives, s.flow) for i in d}
    held |= {i for u in c.uses.values() for d in (u.scaled, u.flat) for i in d}
    for i in sorted(b for b in BOXES if b in held):
        for k, got in enumerate(BOXES[i]):
            c.uses[f"open box {i} {k}"] = Use(f"{M['items'].get(str(i), i)}, choice {k + 1}", cost={i: 1.0}, flat=dict(got))
    c.limit("A chest with a choice is opened for the choice the plan makes", "TbChestInfo")
