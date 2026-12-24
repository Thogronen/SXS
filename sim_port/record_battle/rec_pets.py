import sys, json, random
sys.path.insert(0, r"C:\Github\SXS\scripts")
import battle_sim as b, companions as comp, pet_model as pm
out = []
names = list(comp.PETS)
def rec(cls, name, level=50, rank=None, mode="main", **state):
    pm.SHARE[0] = state.get("share", 1.0); pm.SKL[0] = state.get("skl", 38); pm.GS[0] = state.get("gs", 1.0)
    pm.SUBS[:] = state.get("subs", []); pm.APT[0] = state.get("apt"); pm.region_curves(state.get("reg"))     # reg = a sub-rank: its skill curves (PT047c)
    st, _ = b.character(cls)
    keep = None
    if mode == "sub" and name:
        keep = dict(comp.PETS[name]); comp.PETS[name]["on"] = "none"; pm.SHARE[0] = 0.5
    try:
        res = pm.run(cls, st, name, level=level, rank=rank)
    finally:
        if keep is not None: comp.PETS[name].clear(); comp.PETS[name].update(keep)
        pm.SHARE[0] = 1.0; pm.SKL[0] = 38; pm.GS[0] = 1.0; pm.SUBS[:] = []; pm.APT[0] = None; flat, buff = comp.FLAT[0], pm.BUFF[0] or 0; pm.region_curves(None)
    out.append(dict(cls=cls, name=name, level=level, rank=rank, mode=mode, share=state.get("share", 1.0), skl=state.get("skl", 38), gs=state.get("gs", 1.0),
                    flat=flat, buff=buff, subs=[list(s) for s in state.get("subs", [])], apt=state.get("apt"), res=[list(r) for r in res]))
for cls in pm.CLASSES:
    rec(cls, None)
    for n in names:
        rec(cls, n)
        rec(cls, n, mode="sub", level=40)
    for n in ("Kels", "Terragon", "Nyxarchon", "Mandragora", "Herbote", "Sylvaerie", "Armopi", "Boaro", "Aegiswing", "Zeioletus"):
        rec(cls, n, level=30)
        rec(cls, n, rank=5 if n != "Nyxarchon" else 8, skl=70, gs=1.4)
        rec(cls, n, skl=100, level=60)
        rec(cls, n, subs=[("Boaro", 50), ("Armopi", 40)], gs=1.3)
        rec(cls, n, apt=({"Defence": 50.0, "MaxHp": 900.0}, {"Attack": 0.04, "MaxHp": 0.03}))
        rec(cls, n, share=0.7, level=45)
    for n in names:                                    # region skill curves: flat values and status entities of later sub-ranks (PT047c)
        for reg, lv in (('Silver3', 100), ('Gold3', 130), ('Saint3', 190), ('Godtouched1_3', 250)):
            rec(cls, n, level=lv, skl=lv, reg=reg, gs=0.5)
json.dump(out, open(sys.argv[1], "w"))
print(len(out), "runs", file=sys.stderr)
