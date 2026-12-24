"""Expected character per region (island) from real base curves, Resonance, and Orange B-family gear.

  python scripts\\region_characters.py          # writes data\\region_characters.json, prints a table

Per island: median recommended_cr region of its map (data\\entities\\region_requirements.csv) gives level and sub-rank.
Base stats come from rating_stats_per_class.base_parts * (1 + Resonance Base*%) and gear stats come from
sim_port\\data\\gear_curves.json (Orange B-family Main Weapon, Book Off-Hand, Helmet, Armor, Boots at
item_level = slot_plus = min(rank_cap, level)). Stage targets (sim_port\\data\\stage_stat_targets.json) hold target
percentages/SPD thresholds rather than flat stats, so they are attached as `stage_targets` metadata only.
"""
import csv, json, math, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISLAND_MAP = {0: "11", 1: "12", 2: "13", 3: "14", 4: "17", 5: "19", 6: "21", 7: "23"}
ISLAND_NAMES = {0: "Verdantglade", 1: "Cinder Ridge", 2: "Aqualis", 3: "Loong Haven", 4: "Aethyris", 5: "Harpadia", 6: "Ignis", 7: "Aeperis"}
FLAT_SHARE, RELIC_SHARE = 0.58, 0.035
BASE_SHARE = FLAT_SHARE - RELIC_SHARE

RANK_CURVES = {
    "Norank":     (1002, 1052, 1502, 40),
    "Blackiron":  (1002, 1052, 1502, 40),
    "Bronze":     (1004, 1054, 1504, 70),
    "Silver":     (1006, 1056, 1506, 100),
    "Gold":       (1008, 1058, 1508, 130),
    "Saint":      (1010, 1060, 1510, 160),
    "Legend":     (1012, 1062, 1512, 190),
    "Angel":      (1014, 1064, 1514, 220),
    "Godtouched": (1016, 1066, 1516, 250),
}


def subrank_index():
    names = ["Norank"] + [t + str(i) for t in ("Blackiron", "Bronze", "Silver", "Gold", "Saint", "Legend", "Angel") for i in (1, 2, 3)]
    names += ["Godtouched1_%d" % i for i in (1, 2, 3)]
    return {n: i + 1 for i, n in enumerate(names)}


SUBS = json.load(open(os.path.join(ROOT, "engine", "data", "game.json")))["subranks"]


def rank_scale(sub):
    g = json.load(open(os.path.join(ROOT, "engine", "data", "game.json")))["rank_scale"]
    rank = sub.split("_")[0] if sub.startswith(("Godtouched", "Demigod")) else sub.rstrip("0123456789")
    return g.get(rank, 0.0)


def _rank_tier(sub):
    base = sub.split("_")[0] if sub.startswith(("Godtouched", "Demigod")) else sub
    return base.rstrip("0123456789")


def _piece(gc, cid, lv, plus, qual, prop):
    base = gc["curves"][str(cid)][str(lv)][prop]
    u = gc["curves"]["1200"][str(plus)][prop] if plus > 0 else 0.0
    q = gc["quality_mult"][qual]
    return math.floor(base * (1.0 + u / 10000.0) * (1.0 + q / 10000.0))


def _resonance(gc, plus):
    res = {p: 0.0 for p in ("BaseMaxHpPercent", "BaseAttackPercent", "BaseDefencePercent", "BaseSpeedPercent")}
    active_lv = 0
    for row in gc["resonance"]:
        if plus >= row["equip_level"]:
            active_lv = row["level"]
            res[row["prop"]] += row["value"] / 10000.0
        else:
            break
    return active_lv, res


def build(base_share=None):
    import rating_stats_per_class as r
    r.SUBRANK.update(subrank_index())
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "entities", "region_requirements.csv"), encoding="utf-8-sig")))
    gc = json.load(open(os.path.join(ROOT, "sim_port", "data", "gear_curves.json"), encoding="utf-8"))
    targets_path = os.path.join(ROOT, "sim_port", "data", "stage_stat_targets.json")
    targets_by_map = {}
    if os.path.exists(targets_path):
        tj = json.load(open(targets_path, encoding="utf-8"))
        for row in tj.get("stage_stat_targets", []):
            if row.get("class_line") == "Sorcerer":
                targets_by_map[str(row["map_id"])] = row

    out = {}
    for isl, mp in ISLAND_MAP.items():
        reg = sorted((x for x in rows if x["map"] == mp and x["recommended_cr"]), key=lambda x: int(x["recommended_cr"]))
        med = reg[len(reg) // 2]
        cr = int(statistics.median(int(x["recommended_cr"]) for x in reg))
        lv = int(med["level"])
        sr = med["subrank"]
        a = r.Account(level=lv, subrank=sr, profession="Fashi", class_levels={"Fashi": 20})
        props = r.add(*r.base_parts(a, a.level))
        st = r.apply_base_rates(props)

        if base_share is not None:
            v = {k: st.get(b, 0) for k, b in (("Attack", "BaseAttack"), ("Defence", "BaseDefence"), ("MaxHp", "BaseMaxHp"), ("Speed", "BaseSpeed"))}
            flat = 2.5 * v["Attack"] + 2.5 * v["Defence"] + 0.5 * v["MaxHp"] + 3.125 * v["Speed"]
            k = base_share * cr / flat
            stats = dict({n: round(x * k) for n, x in v.items()}, RankScale=rank_scale(sr))
            scale_from_curve = round(k, 2)
            gear_info = None
        else:
            mc, _sc, oc, cap = RANK_CURVES[_rank_tier(sr)]
            ilv = min(cap, max(1, lv))
            plus = min(cap, max(1, lv))
            res_lv, res = _resonance(gc, plus)
            b_atk = st.get("BaseAttack", 0.0) * (1.0 + res["BaseAttackPercent"])
            b_def = st.get("BaseDefence", 0.0) * (1.0 + res["BaseDefencePercent"])
            b_hp  = st.get("BaseMaxHp", 0.0) * (1.0 + res["BaseMaxHpPercent"])
            b_spd = st.get("BaseSpeed", 0.0) * (1.0 + res["BaseSpeedPercent"])

            g_atk = _piece(gc, mc, ilv, plus, "Orange", "Attack") + _piece(gc, oc, ilv, plus, "Orange", "Attack")
            g_def = _piece(gc, mc, ilv, plus, "Orange", "Defence")
            g_hp  = _piece(gc, mc, ilv, plus, "Orange", "MaxHp")
            g_spd = _piece(gc, mc, ilv, plus, "Orange", "Speed")

            stats = {
                "Attack": round(b_atk + g_atk),
                "Defence": round(b_def + g_def),
                "MaxHp": round(b_hp + g_hp),
                "Speed": round(b_spd + g_spd),
                "RankScale": rank_scale(sr),
            }
            avg_res = sum(res.values()) / 4.0
            scale_from_curve = round(1.0 + avg_res, 3)
            gear_info = {"quality": "Orange", "family": "B", "item_level": ilv, "slot_plus": plus, "resonance_lv": res_lv}

        entry = dict(
            island_name=ISLAND_NAMES[isl],
            map=mp,
            subrank_idx=SUBS.index(sr),
            regions=len(reg),
            cr=cr,
            level=lv,
            subrank=sr,
            skill_level=min(100, lv),
            skill_rank=min(34, SUBS.index(sr) + 1),
            stats=stats,
            scale_from_curve=scale_from_curve,
        )
        if gear_info:
            entry["gear"] = gear_info
        if mp in targets_by_map:
            t = targets_by_map[mp]
            entry["stage_targets"] = {
                "target_crit_pct": t["target_crit_pct"],
                "target_block_pierce_pct": t["target_block_pierce_pct"],
                "spd_12t": t["spd_12t"],
                "spd_16t": t["spd_16t"],
            }
        out[str(isl)] = entry
    return out


def build_gear(plus_rule="level", quality="Orange", scenario="auto", flat_share=None, relic_share=None):
    """Gear-model characters: sheet = shaped base x (1 + Base-% of resonance/affix/sets) + modelled gear flat stats, scaled so that
    flat rating = FLAT_SHARE x CR - RELIC_SHARE x CR (relics are valued separately and not in the sheet).
    scenario: 'plain' (one quality everywhere, no sets), 'sets' (4 Mythic set pieces + 1, 2pc+2pc bonuses, Silver and later), 'auto'
    (= 'sets' where the tier has suits, else 'plain'; ASSUMED). See notes\\region_gear_model.md."""
    import rating_stats_per_class as r, region_gear as g
    fs = FLAT_SHARE if flat_share is None else flat_share
    rs = RELIC_SHARE if relic_share is None else relic_share
    r.SUBRANK.update(subrank_index())
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "entities", "region_requirements.csv"), encoding="utf-8-sig")))
    out = {}
    for isl, mp in ISLAND_MAP.items():
        reg = sorted((x for x in rows if x["map"] == mp and x["recommended_cr"]), key=lambda x: int(x["recommended_cr"]))
        med = reg[len(reg) // 2]
        cr = int(statistics.median(int(x["recommended_cr"]) for x in reg))
        lv, sr = int(med["level"]), med["subrank"]
        a = r.Account(level=lv, subrank=sr, profession="Fashi", class_levels={"Fashi": 20})
        st = r.apply_base_rates(r.add(*r.base_parts(a, a.level)))
        v = {n: st.get(b, 0.0) for n, b in (("Attack", "BaseAttack"), ("Defence", "BaseDefence"), ("MaxHp", "BaseMaxHp"), ("Speed", "BaseSpeed"))}
        scen = {}
        for name, sets in (("plain", False), ("sets", True)):
            scen[name] = {ln: g.region_gear(sr, lv, ln, quality, plus_rule, sets, base_weight={s: g.RATE[s] * v[s] for s in g.FOUR}) for ln in g.LINES}
        has_sets = scen["sets"]["Sorcerer"]["sets"] is not None
        pick = ("sets" if has_sets else "plain") if scenario == "auto" else scenario
        gg = scen[pick]["Sorcerer"]
        flat_budget = fs * cr - rs * cr
        base_budget = flat_budget - gg["flat_rating"]
        floored = base_budget < 0.05 * cr
        base_budget = max(base_budget, 0.05 * cr)
        shape = {n: v[n] * (1.0 + gg["base_pct"][n]) for n in g.FOUR}
        k = base_budget / sum(g.RATE[n] * shape[n] for n in g.FOUR)
        stats = {n: round(k * shape[n] + gg["flat"][n]) for n in g.FOUR}
        table_base = sum(g.RATE[n] * v[n] * (1.0 + gg["base_pct"][n]) for n in g.FOUR)   # what level+class curves + percents give, no CR fit
        stats["RankScale"] = rank_scale(sr)
        stats_table = {n: round(v[n] * (1.0 + gg["base_pct"][n]) + gg["flat"][n]) for n in g.FOUR}   # no CR fit: curves + gear only
        stats_table["RankScale"] = rank_scale(sr)
        out[str(isl)] = dict(stats_table=stats_table, 
            map=mp, subrank_idx=SUBS.index(sr), regions=len(reg), cr=cr, level=lv, subrank=sr,
            skill_level=min(100, lv), skill_rank=min(34, SUBS.index(sr) + 1), stats=stats,
            scale_from_curve=round(1.0 + sum(gg["base_pct"].values()) / 4.0, 3),
            gear=dict(scenario=pick, **{x: gg[x] for x in ("quality", "item_level", "plus", "resonance_lv", "flat_rating", "sets")}),
            gear_share_of_cr=round(gg["flat_rating"] / cr, 3), base_share_of_cr=round(base_budget / cr, 3),
            base_floored=floored, table_base_rating=round(table_base), base_gap_x=round(base_budget / table_base, 2),
            gear_scenarios=scen)
    return out


if __name__ == "__main__":
    if "--gear-model" in sys.argv:
        d = build_gear(plus_rule="cap" if "--plus-cap" in sys.argv else "level", quality=("Mythic" if "--mythic" in sys.argv else "Orange"))
        json.dump(dict(status="gear model: base = FLAT_SHARE x CR - relics - modelled gear (notes/region_gear_model.md)", islands=d),
                  open(os.path.join(ROOT, "data", "region_characters_gear.json"), "w"), indent=1)
        for i, x in d.items():
            print(i, x["cr"], "lv", x["level"], x["subrank"], x["stats"], "gear=%.0f%% base=%.0f%% base_gap_x=%s" % (100 * x["gear_share_of_cr"], 100 * x["base_share_of_cr"], x["base_gap_x"]),
                  x["gear"]["scenario"], "floored" if x["base_floored"] else "")
        sys.exit(0)
    d = build()
    json.dump(dict(status="gear-backed base + Orange B gear + Resonance", islands=d),
              open(os.path.join(ROOT, "data", "region_characters.json"), "w"), indent=1)
    for i, x in d.items():
        print(i, x["cr"], "lv", x["level"], x["subrank"], x["stats"], "base_mult=%s" % x["scale_from_curve"], x.get("gear"))
