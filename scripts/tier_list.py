"""Relic tier list with reasons, built on battle_sim. Writes notes\\relic_tier_list.md. Read-only on data.

  python scripts\\tier_list.py            # chest pools 11/21/31, a few minutes
"""
import os
import battle_sim as b

LEVELS, MAIN = (1, 5, 10), 5
POOLS = {"11", "21", "31"}
NAMES = {"Attack": "Attack", "BaseAttackPercent": "base Attack %", "MaxHp": "HP", "BaseMaxHpPercent": "base HP %",
         "Defence": "Defence", "BaseDefencePercent": "base Defence %", "Speed": "Speed", "BaseSpeedPercent": "base Speed %",
         "ElementMaster": "Elemental Mastery", "KongFuMaster": "Physical Mastery", "ElementResistance": "Elemental Resistance",
         "KongFuResistance": "Physical Resistance", "DmgAddPercent": "damage boost", "DmgReducePercent": "damage reduction",
         "CritRatePercent": "crit rate", "CritPowerPercent": "crit damage", "CritAvoidPercent": "crit resist",
         "BlockPercent": "block chance", "BlockValuePercent": "block strength", "BlockAvoidPercent": "block piercing",
         "CureAddPercent": "healing"}
for e in b.ELEMENTS:
    NAMES[e + "DamageAdd"], NAMES[e + "DamageReduce"] = e + " damage", e + " resistance"


def reason(cls, stats, eff, r, scen, pvp):
    """Share of the relic's value that each of its stats brings, at the main slot level."""
    zero = b.score(cls, stats, scen, pvp)
    part = {p: max(0.0, b.score(cls, b.with_relics(stats, eff, [dict(r, stats={p: v})]), scen, pvp) - zero)
            for p, v in r["stats"].items()}
    total = sum(part.values())
    if total <= 0:
        return "adds nothing measurable here"
    good = sorted((p for p in part if part[p] / total >= .1), key=lambda p: -part[p])
    dead = [NAMES.get(p, p) for p in part if part[p] / total < .02]
    text = " + ".join("%s %d%%" % (NAMES.get(p, p), round(100 * part[p] / total)) for p in good)
    return text + ("; %s does nothing for you" % " and ".join(dead) if dead else "")


def shares(order, cls, mode):
    """Each element's part of the gain from its best four at the main slot level."""
    gain = {e: sum(max(0.0, g) for g, _ in order[MAIN, cls, mode, e][:4]) for e in b.ELEMENTS}
    total = sum(gain.values()) or 1
    return sorted(((v / total, e) for e, v in gain.items()), reverse=True)


def main():
    top, order, relics_at = {}, {}, {}
    for level in LEVELS:
        b.RELIC_LEVEL = level
        relics_at[level] = b.load_relics(POOLS)
        for cls in b.CLASSES:
            for mode, pvp in (("PvE", False), ("PvP", True)):
                scen = {b.CLASSES[c]: (c, b.character(c)[0]) for c in b.CLASSES} if pvp else b.STAGES
                _, _, pick4, singles = b.best_loadouts(cls, relics_at[level], scen, pvp)
                for e in b.ELEMENTS:
                    top[level, cls, mode, e] = {r["id"] for r in pick4[e]}
                    order[level, cls, mode, e] = singles[e]
            print("level", level, b.CLASSES[cls], "done", flush=True)

    b.RELIC_LEVEL = MAIN
    out = ["# Relic tier list (estimate from the battle model)", "",
           "For each class and element: which relics to put in the four slots. Chest pools 11/21/31, Elite I, star 0.", "",
           "| Tier | Meaning |", "|---|---|",
           "| **S** | In the best four at slot level 1, 5 and 10. Safe to invest in. |",
           "| **A** | In the best four at slot level 5, but not at every level. |",
           "| **B** | Stand-in: just misses at level 5, or only makes the four at another level. |", "",
           "**How to read a reason:** it shows where that relic's value comes from for your class. "
           "\"Attack 60% + Fire damage 40%\" means most of the gain is the Attack. "
           "Resistances only help you survive.", "",
           "**How sure:** the damage formula matches two real hits. Kill times, win rates, other classes' skill sets "
           "and monster behaviour are estimates. Speed, level and build assumptions are in `battle_sim.md`.", ""]
    for cls, cname in b.CLASSES.items():
        out += ["## " + cname, ""]
        for mode, pvp in (("PvE", False), ("PvP", True)):
            scen = {b.CLASSES[c]: (c, b.character(c)[0]) for c in b.CLASSES} if pvp else b.STAGES
            stats, eff = b.character(cls)
            out += ["### %s: %s" % (cname, "against monsters" if mode == "PvE" else "against players"), "",
                    "Fill elements in this order (share of the total relic gain): " + ", ".join(
                        "%s %d%%" % (e, round(100 * s)) for s, e in shares(order, cls, mode)) + ".", "",
                    "| Element | Tier | Relic | Why |", "|---|---|---|---|"]
            for e in b.ELEMENTS:
                ranked = [r for _, r in order[MAIN, cls, mode, e]]
                rows = []
                for i, r in enumerate(ranked):
                    inn = [lv for lv in LEVELS if r["id"] in top[lv, cls, mode, e]]
                    if len(inn) == len(LEVELS):
                        tier, note = "S", ""
                    elif MAIN in inn:
                        out_at = [str(lv) for lv in LEVELS if lv not in inn]
                        tier, note = "A", " Drops out at level %s." % " and ".join(out_at)
                    elif inn:
                        tier, note = "B", " Makes the four at level %s." % " and ".join(map(str, inn))
                    elif i < 6:
                        tier, note = "B", " Next in line."
                    else:
                        continue
                    rows.append(("SAB".index(tier), i, tier, r, note))
                for _, _, tier, r, note in sorted(rows, key=lambda x: x[:2]):
                    out.append("| %s | %s | %s | %s.%s |" % (e, tier, r["name"], reason(cls, stats, eff, r, scen, pvp), note))
            out.append("")
    path = os.path.join(b.ROOT, "notes", "relic_tier_list.md")
    open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("wrote", path)


if __name__ == "__main__":
    main()
