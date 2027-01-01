"""Chests with a choice: each one in the bag is opened for one of what it offers, which the plan chooses."""
from ..frame import Ladder, Step, Use
from ..tables import BOXES, M, PRIZES


def add(c, start):
    held = set(c.have) | set(c.base) | {i for _d, i in c.once}
    held |= {i for l in c.ladders.values() for s in l.steps for d in (s.gives, s.flow) for i in d}
    held |= {i for u in c.uses.values() for d in (u.scaled, u.flat) for i in d}
    for i in sorted(b for b in BOXES if b in held):
        for k, got in enumerate(BOXES[i]):
            name = M["items"].get(str(i)) or "Event prize: " + " / ".join(M["items"].get(str(x), str(x)) for x in got)
            c.uses[f"open box {i} {k}"] = Use(f"{name}, choice {k + 1}", cost={i: 1.0}, flat=dict(got))
            for x in got:
                if x in PRIZES:
                    c.ladders[f"prize {x}"] = Ladder(f"prize {x}", int(start.get(f"prize {x}", 0)), [Step(cost={x: 1.0})], block=1, strength=True)
    c.limit("A chest with a choice is opened for the choice the plan makes", "TbChestInfo")
