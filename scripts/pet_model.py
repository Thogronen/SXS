"""Pet (Fantomon) tier model: what each pet adds to each class in the boss fights. Output: data\\pet_model.json

  python scripts\\pet_model.py          # about a minute; read-only on the tables, uses battle_sim.py and companions.py

What-if pet in the main slot (the only slot whose assist skill fires), level 30 and unupgraded skill unless stated.
Pets whose assist skill is a buff or status with no readable size are NOT given a damage model (rated "stats only").
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import battle_sim as b
import companions as comp

ROOT = b.ROOT
# Damage pets that companions.PETS lacks; limits and areas are read from the in-game descriptions (item_<skill>_func_desc).
EXTRA = {
    "Nyxarchon":  dict(id=1609, skill=16009, on="damage", el="Dark", area=5, radius=2, limit=(2, 2)),     # + DEF reduction, not modelled
    "Chomusuke":  dict(id=1612, skill=16012, on="damage", el="None", area=3, radius=1, limit=(1, 1)),    # + DEF -15% 50%, not modelled
    "Brave Duck": dict(id=1617, skill=16018, on="damage", el="None", area=5, radius=2, limit=(1, 1)),    # + Quacked, not modelled
    "Hexitty":    dict(id=1620, skill=16020, on="damage", el="Fire", area=1, radius=0, limit=(1, 1)),    # + DMG Boost after 4 stacks, not modelled
    "Mumpkin":    dict(id=1622, skill=16021, on="damage", el="None", area=3, radius=1, limit=(2, 2)),    # + heals the character, not modelled
}
# Stats only: the skill effect (buff, shield, status) has no readable size in the tables/text.
STATS_ONLY = {"Aegiswing": 1610, "Pandarial": 1611, "Prismora": 1614, "Luminarch Steed": 1615, "Cabbage Dog": 1613}   # skill id = 16000 + id - 1600
STATS_PET = dict(on="none")
comp.PETS.update(EXTRA)
for n, i in STATS_ONLY.items():
    comp.PETS[n] = dict(id=i, skill=16000 + i - 1600, on="none")

CLASSES = ["Fashi", "Zhanshi", "Shushi", "Xianzhe", "Huwei", "Doushi"]
BOSSES = [k for k in b.STAGES if k.startswith("boss")]


def run(cls, st, name, level=50, rank=None, share=1.0):
    cfg = comp.none_config()
    if name:
        cfg["pet"] = {"name": name, "level": level, "skill_rank": rank, "skill_level": 38}
    b.use_companions(cfg)
    return [b.ttk_ttd(cls, st, b.STAGES[k], False) for k in BOSSES]


def delta(cls, base, f):
    n = len(base)
    faster = math.exp(sum(math.log(x[0] / y[0]) for x, y in zip(base, f)) / n) - 1
    longer = math.exp(sum(math.log(y[1] / x[1]) for x, y in zip(base, f)) / n) - 1
    # margin = how much longer you last than the fight takes: ln(survive / kill time). No class weights: both halves count the same.
    score = sum(math.log(x[0] / y[0]) + math.log(y[1] / x[1]) for x, y in zip(base, f)) / n
    return round(100 * faster, 1), round(100 * longer, 1), round(100 * score, 2)


SHARE = [1.0]
_orig = comp.Companions.pet_stats
SUBS = []          # [(pet name, level)] standing in sub slots: stats only, half share
def _stats(self, name, level):
    out = {k: v * SHARE[0] for k, v in _orig(self, name, level).items()}
    for sn, sl in SUBS:
        for k, v in _orig(self, sn, sl).items():
            out[k] = out.get(k, 0) + v * 0.5
    return out
comp.Companions.pet_stats = _stats


def run_sub(cls, st, name, level=50):
    """A pet standing in a sub slot: its stats at half share, no skill."""
    keep = dict(comp.PETS[name]); comp.PETS[name]["on"] = "none"; SHARE[0] = 0.5
    try:
        return run(cls, st, name, level=level)
    finally:
        comp.PETS[name].clear(); comp.PETS[name].update(keep); SHARE[0] = 1.0


def lineup(cls, st, base, res_main, res_sub, nsub):
    """Exact fight run of the best lineup with nsub sub slots: subs picked by sub score, main tried over every pet."""
    best = None
    names = list(res_main)
    for m in names:
        subs = [n for n in sorted(names, key=lambda n: -res_sub[n][2]) if n != m][:nsub]
        SUBS[:] = [(n, 50) for n in subs]
        try:
            sc = delta(cls, base, run(cls, st, m))
        finally:
            SUBS[:] = []
        if best is None or sc[2] > best["score"]:
            best = dict(main=m, subs=subs, fast=sc[0], long=sc[1], score=sc[2])
    return best


def invest(cls, st, base):
    """Value of each investment step for this class: level, skill rank, slot share."""
    out = {}
    out["level"] = {p: {L: delta(cls, base, run(cls, st, p, level=L))[2] for L in (30, 40, 50, 60)}
                    for p in ("Kels", "Terragon", "Hexitty", "Nyxarchon")}
    ladders = {"Kels": range(3, 10), "Zeioletus": range(3, 10), "Terragon": range(3, 10),
               "Nyxarchon": range(6, 13), "Hexitty": range(6, 13)}
    out["rank"] = {p: {r: delta(cls, base, run(cls, st, p, rank=r))[2] for r in rs} for p, rs in ladders.items()}
    out["share"] = {}
    for q, p in (("Purple", "Boaro"), ("Orange", "Armopi"), ("Gold", "Aegiswing")):    # stats-only pets of each quality
        out["share"][q] = {}
        for sh in (1.0, .5, .2):
            SHARE[0] = sh
            out["share"][q][sh] = {L: delta(cls, base, run(cls, st, p, level=L))[2] for L in (30, 50)}
        SHARE[0] = 1.0
    return out


def main():
    names = {c: b.CLASSES[c] for c in CLASSES}
    pets = [n for n in comp.PETS]
    out = dict(classes=names, bosses=BOSSES, pets=[], level=50)
    for cls in CLASSES:
        st, _ = b.character(cls)
        base = run(cls, st, None)
        res = {}
        for p in pets:
            res[p] = delta(cls, base, run(cls, st, p))
        # investment steps (class-specific): pet level 30 -> 40 -> 50, skill rank first/next colour step
        sub = {p: delta(cls, base, run_sub(cls, st, p)) for p in pets}
        lu = {n: lineup(cls, st, base, res, sub, n) for n in (0, 1, 2, 3)}
        out.setdefault("by_class", {})[cls] = dict(base=[[round(k), round(d)] for k, d in base], res=res, sub=sub, lineup=lu,
                                                   invest=invest(cls, st, base))
        print(cls, "done", file=sys.stderr)
    out["curve"] = {q: {L: {k: round(v) for k, v in b.curve(cid, L).items() if k in ("MaxHp", "Attack", "Defence", "Speed")}
                        for L in range(10, 251, 10)} for q, cid in (("Epic", 5080), ("Legendary", 5081), ("Mythic", 5082))}
    json.dump(out, open(os.path.join(ROOT, "data", "pet_model.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
