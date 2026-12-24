"""Marginal Power-per-Investment (ROI) comparator across every SxS progression lever.

  python scripts/scaling_roi.py

Compares exact table-driven ΔPower / 100 Dawnium-equivalent at three progression stages:
  - Early  (Elite III,    Lv.  65, +39 / slot 64)
  - Mid    (Expert III,   Lv.  95, +54 / slot 95)
  - Late   (Champion III, Lv. 126, +79 / slot 126)

Every cost and stat curve comes directly from data/sxs.db + data/level_props.csv.
Approximate Dawnium-equivalent exchange rates are marked A (shop list / best-buy baselines):
  - 1 Stellatie (110)       = 50 D (Merchant A 50% off) to 100 D (list)  -> using 80 D (A)
  - 1 Raw Ore (41300)       = 0.1 D (A)
  - 1 Refined Ore (41301)   = 1.0 D (T: Vault 100 D for 100)
  - 1 Battle Essence (42200)= 0.08 D (A)
  - 1 Blue Badge (301)      = 50 D (A)
  - 1,000 Chrono Sand(41400)= 25 D (A)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import battle_sim as B
import entrance_sim as E
import planner as P
import rating as R
from progression.relics import RelicEngine

RE = RelicEngine()

# Common unit: Dawnium-equivalent cost (A except Refined Ore Vault 1:1 T)
D_PER = {
    "stell": 80.0,
    "raw_ore": 0.10,
    "refined_ore": 1.00,
    "be": 0.08,
    "badge_301": 50.0,
    "sand_41400": 0.025,
    "pet_lv": 60.0,     # A: food/treat equivalent per pet level across 1 pet
    "comp_lv": 40.0,    # A: gift equivalent per affinity level across 1 companion
}

STAGES = [
    ("Elite III (Day ~8)",    65,  7, 39, 64, {301: 199, 302: 99, 303: 45},   {11, 12},         {41400: 79000},  6),
    ("Expert III (Day ~24)",  95, 10, 54, 95, {301: 350, 302: 180, 303: 90},  {11, 12, 13},     {41400: 140000}, 12),
    ("Champion III (Day ~60)",126,13, 79,126, {301: 500, 302: 260, 303: 140}, {11, 12, 13, 14}, {41400: 220000}, 20),
]


def calc_power(lv, idx, up, slot, badges, maps, sand, stell_pulled, pet_bonus=0, comp_bonus=0):
    mc, sc, ilv_cap = P._tier_spec(idx)
    ilv = min(lv, ilv_cap)
    g = lambda main, sec: R.Gear(ilv, up, "Orange", main_curve=mc, sec_curve=sc, main=main, sec=sec)
    gear = [
        g("Attack", "Attack|Speed|ElementMaster"),
        g("Defence", "MaxHp|Defence|ElementResistance|KongFuResistance"),
        g("MaxHp", "MaxHp|Defence|ElementResistance|KongFuResistance"),
        g("Speed", "Attack|Speed|ElementMaster|KongFuMaster"),
        g("Attack", "ElementMaster|Speed|Attack"),
    ]
    clv = P.class_level(lv)
    class_levels = {"Fashi": min(clv, 10), "Shushi": clv}

    extra = dict(P.pet_stats(min(120, lv + pet_bonus), idx))
    for p in ("ElementMaster", "KongFuMaster", "ElementResistance", "KongFuResistance",
              "WindDamageAdd", "WaterDamageAdd", "FireDamageAdd", "LightDamageAdd", "DarkDamageAdd"):
        rv = E.raw(1100, ilv, p)
        if rv:
            extra[p] = extra.get(p, 0) + rv * 4.0 * 0.975 * 0.5

    aff_lv = min(40, int(E.interp(P.AFF, lv)) + comp_bonus)
    for m_id in sorted(maps):
        for n in P.MAP_COMPANIONS.get(m_id, ()):
            for k, v in P.comp_stats(n, aff_lv).items():
                extra[k] = extra.get(k, 0) + v

    rstats, _, _ = RE.expected_stats(badges, maps, sand=sand)
    for k, v in rstats.items():
        extra[k] = extra.get(k, 0) + v

    eff_rank = 1 + P.skill_bonus(lv) + int(stell_pulled // 20)
    a = R.eight(eff_rank, slot, level=lv, subrank=P.SUB[idx], class_levels=class_levels, gear=gear, extra=extra)
    return R.power(a)["total"]


def main():
    print("# Scaling ROI Report: Marginal Power per 100 Dawnium-Equivalent\n")
    print("*(All stat curves from `data/sxs.db` & `data/level_props.csv`; exchange rates `A` except Vault Refined Ore 1:1 `T`.)*\n")

    for label, lv, idx, up, slot, badges, maps, sand, pulls_20 in STAGES:
        stell0 = pulls_20 * 20
        base = calc_power(lv, idx, up, slot, badges, maps, sand, stell0)
        rows = []

        # 1. Gear +1 (average across 5 pieces including Refined Ore on +5 steps)
        upg_cost = P.UPG.get(up + 1, {})
        g_d = 5 * (upg_cost.get("41300", 0) * D_PER["raw_ore"] + upg_cost.get("41301", 0) * D_PER["refined_ore"])
        if g_d > 0:
            dp = calc_power(lv, idx, up + 1, slot, badges, maps, sand, stell0) - base
            rows.append(("Gear +1 (all 5 pcs)", dp, g_d, 100 * dp / g_d))

        # 2. Skill slot +1 (all 8 slots)
        be_cost = 8 * P.SLOTC.get(slot, 0)
        s_d = be_cost * D_PER["be"]
        if s_d > 0:
            dp = calc_power(lv, idx, up, slot + 1, badges, maps, sand, stell0) - base
            rows.append(("Skill Slot +1 (x8)", dp, s_d, 100 * dp / s_d))

        # 3. Stellatie +20 pulls (+1 effective rank tier)
        st_d = 20 * D_PER["stell"]
        dp = calc_power(lv, idx, up, slot, badges, maps, sand, stell0 + 20) - base
        rows.append(("Skill Gacha (+20 Stellatie)", dp, st_d, 100 * dp / st_d))

        # 4. Relics +50 Blue Badges (fresh/current unlocked pools)
        b2 = dict(badges)
        b2[301] = b2.get(301, 0) + 50
        r_d = 50 * D_PER["badge_301"]
        dp = calc_power(lv, idx, up, slot, b2, maps, sand, stell0) - base
        rows.append(("Relics (+50 Rare Badges)", dp, r_d, 100 * dp / r_d))

        # 5. Pets +5 levels (all 4 slots)
        if lv + 5 <= 120:
            p_d = 5 * 4 * D_PER["pet_lv"]
            dp = calc_power(lv, idx, up, slot, badges, maps, sand, stell0, pet_bonus=5) - base
            rows.append(("Pets +5 lvs (all 4 slots)", dp, p_d, 100 * dp / p_d))

        # 6. Companions +2 affinity levels (all unlocked)
        n_comp = sum(len(P.MAP_COMPANIONS.get(m, ())) for m in maps)
        c_d = 2 * n_comp * D_PER["comp_lv"]
        dp = calc_power(lv, idx, up, slot, badges, maps, sand, stell0, comp_bonus=2) - base
        rows.append((f"Companions +2 aff. ({n_comp} NPCs)", dp, c_d, 100 * dp / c_d))

        rows.sort(key=lambda x: -x[3])
        print(f"## {label} — Base Power `{base:,}`\n")
        print("| Rank | Lever | +Power | Est. Cost (D-eq) | **+Power / 100 D** |")
        print("|---|---|---|---|---|")
        for i, (name, dp, cd, roi) in enumerate(rows, 1):
            print(f"| {i} | {name} | `+{dp:,}` | `{cd:,.0f} D` | **`{roi:,.0f}`** |")
        print()


if __name__ == "__main__":
    main()
