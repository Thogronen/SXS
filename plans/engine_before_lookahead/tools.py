"""Mop-up tools in the Material Realms: used now, or kept for a rank that pays more."""
from ..frame import Use
from ..tables import M, ROLLA, ORE, REFINED, ESSENCE, SAND, amounts

MORE = {"tool Rolla": (ROLLA,), "tool ore": (ORE, REFINED), "tool essence": (ESSENCE,), "tool sand": (SAND, SAND + 1, SAND + 2)}


def add(c, start):
    for t in M["mop_up"]:
        scaled, flat = amounts([(i, a) for i, a, _ in t["items"]]), amounts([(i, b) for i, _, b in t["items"]])
        # the Pact's bonus on each material (C: PropType ...OutputAddRate)
        more = {name: ({i: v for i, v in scaled.items() if i in of}, {i: v for i, v in flat.items() if i in of}) for name, of in MORE.items()}
        c.uses[f"tool {t['tool']}"] = Use(M["items"][str(t["tool"])], {t["tool"]: 1.0}, scaled=scaled, flat=flat,
                                          pact={name: x for name, x in more.items() if x[0] or x[1]})
    c.limit("A tool pays one hit, whenever it is used", "TbMopUpMaterialInfo / TbMopUpDungeonInfo")
