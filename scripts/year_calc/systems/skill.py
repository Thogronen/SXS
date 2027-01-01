"""Skill slots: eight together, never above the player's level. Prayers use every Stellatie as it comes."""
from ..frame import Ladder, Step, Use, blocks
from ..tables import M, RANKS, CONSTS, ESSENCE, STELLATIE, COVENITE, BLOCK


PRAYER = "PRAYER"        # one prayer of either kind; which one counts for the achievements (achievements.py)


def add(c, start):
    top = max(r["level_limit"] for r in RANKS)
    n_slots = int(CONSTS["skill_slots"])
    raw_lvs = start.get("slot_levels") or (start.get("real") or {}).get("slot_levels")
    if raw_lvs:
        slot_lvs = [int(x) for x in raw_lvs[:n_slots]] + [1] * max(0, n_slots - len(raw_lvs))
        slot_start = int(start.get("slot", min(slot_lvs)))
        steps = [Step()] + [
            Step(cost={ESSENCE: M["slot"][str(lv)] * cnt} if (cnt := sum(1 for x in slot_lvs if x < lv + 1)) > 0 else {})
            for lv in range(1, top)
        ]
    else:
        slot_start = start.get("slot", 1)
        steps = [Step()] + [Step(cost={ESSENCE: M["slot"][str(lv)] * n_slots}) for lv in range(1, top)]
    paid = [0] + [sum(x < lv + 1 for x in slot_lvs) for lv in range(1, top)] if raw_lvs else None
    c.ladders["skill"] = Ladder("skill", slot_start, steps, block=BLOCK, within="level", strength=True, slots=n_slots, paid=paid)
    # Goddess prayers as an explicit strength=True ladder so LP prices Stellatie (110) and Covenite (118) directly
    if not c.config.get("no_prayers"):
        real = start.get("real") or {}
        size, end = blocks(25, 20000)
        start_prayers = max(0, min(int(real.get("prayers", start.get("prayers", 0))) // 10, end))
        c.ladders["prayer"] = Ladder(
            "prayer",
            start_prayers,
            [Step(cost={PRAYER: 10.0}) for _ in range(end)],
            block=size,
            strength=True,
        )
        # walk.rs:956: 1 Covenite (Premium Prayer) advances pulled += 1 (same skill-rank gain as 1 Stellatie prayer, plus class badges)
        c.uses["standard prayer"] = Use("Stellatie -> Standard Prayer", cost={STELLATIE: 1.0}, flat={PRAYER: 1.0})
        c.uses["covenite premium prayer"] = Use(
            "Covenite -> Premium Prayer",
            cost={COVENITE: 1.0},
            flat={PRAYER: 1.0},
        )
        c.counted |= {STELLATIE, COVENITE}         # prayed as they come
    # Skill Shard Vouchers (item 4) are put to use as they come: a level here is one voucher, so the solver can value what gives them
    c.ladders["voucher"] = Ladder("voucher", 0, [Step(cost={4: 1.0}) for _ in range(600)], block=blocks(1, 600)[0], strength=True)
    c.limit("A skill slot level costs its Battle Essence on each of 8 slots", "TbSkillSlotUpgradeMaterialInfo")
    c.limit("Skill slot level is at most the player's level", "TbSystemLevelLimitInfo")
    c.limit("10 Stellatie per Goddess Prayer (10-pull); 1 Covenite = 1 Premium Prayer (walk.rs:956)", "TbGoddessPrayInfo")
