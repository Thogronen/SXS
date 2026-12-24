"""Per-region gear model: what a player of each region plausibly wears and what it adds (see notes\\region_gear_model.md).

  python scripts\\region_gear.py            # prints the gear table per region and class line, writes data\\region_gear.csv

Formula (notes\\gear_scaling.md, T): piece stat = floor(curve[slot](item level) x (1 + curve1200(slot "+")) x (1 + quality)).
Expected-roll extras (ASSUMED averages): secondary stat = 40% of the main curve of the rolled stat, equal weights over the
item's SecPropTypes; affix lines = n lines x uniform over 20 types x curve 1100+rank (item level) x mean roll factor.
Everything marked ASSUMED is a modelling choice, not a table value.
"""
import csv, json, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GC = json.load(open(os.path.join(ROOT, "sim_port", "data", "gear_curves.json"), encoding="utf-8"))

# rank tier (file name) -> (main B curve, off-hand B curve, rank cap, affix curve 1100+idx)
RANK = {
    "Norank": (1002, 1502, 40, 1100), "Blackiron": (1002, 1502, 40, 1100), "Bronze": (1004, 1504, 70, 1101),
    "Silver": (1006, 1506, 100, 1102), "Gold": (1008, 1508, 130, 1103), "Saint": (1010, 1510, 160, 1104),
    "Legend": (1012, 1512, 190, 1105), "Angel": (1014, 1514, 220, 1106), "Godtouched": (1016, 1516, 250, 1107),
}
# File-name rank -> the suit file's own Ranks spelling (equip_suits.csv uses the same file names)
QUALITY_LINES = {"White": 0.0, "Blue": 1.5, "Purple": 3.0, "Orange": 4.0, "Mythic": 4.0}   # TbEquipRankInfo (Blue 1-2 -> 1.5)
QUALITY_ROLL = {"White": 0.75, "Blue": 0.8, "Purple": 0.9, "Orange": 0.975, "Mythic": 1.025}  # mean of the roll-factor ranges
FOUR = ("Attack", "Defence", "MaxHp", "Speed")
RATE = {"Attack": 2.5, "Defence": 2.5, "MaxHp": 0.5, "Speed": 3.125}
PCT = {"Attack": "BaseAttackPercent", "Defence": "BaseDefencePercent", "MaxHp": "BaseMaxHpPercent", "Speed": "BaseSpeedPercent"}
N_TYPES = 20   # affix line types, uniform (gear_scaling.md section 9, C)

# class line -> (weapon, off-hand) item types. ASSUMED pairing of the stage-target class lines.
LINES = {"Sorcerer": ("Wand", "Book"), "Sage": ("Wand", "Ball"), "Knight": ("Sword", "Shield"), "Duelist": ("Sword", "Glove")}
MAIN = {"Wand": "Attack", "Sword": "Attack", "Book": "Attack", "Shield": "Defence", "Ball": "MaxHp", "Glove": "Speed",
        "Helmet": "Defence", "Armor": "MaxHp", "Boots": "Speed"}
# secondary candidates (flat stats only) as weight / total weight; T: TbEquipInfo.SecPropTypes, equal weight 100, crit/block 11
SEC = {"Wand": {"Attack": .25, "Speed": .25}, "Sword": {"Attack": 1 / 3, "Speed": 1 / 3},
       "Book": {"Attack": 100 / 722, "Speed": 100 / 722}, "Ball": {"Attack": 100 / 722, "Speed": 100 / 722, "MaxHp": 100 / 722},
       "Shield": {"MaxHp": 100 / 722, "Defence": 100 / 722}, "Glove": {"Attack": 100 / 722, "Speed": 100 / 722},
       "Helmet": {"MaxHp": .2, "Defence": .2}, "Armor": {"MaxHp": .25, "Defence": .25}, "Boots": {"Attack": .25, "Speed": .25}}

_AFFIX = {}


def _affix_curve(cid):
    if not _AFFIX:
        for r in csv.DictReader(open(os.path.join(ROOT, "data", "level_props.csv"), encoding="utf-8-sig")):
            c = int(r["class_id"])
            if 1100 <= c <= 1107:
                _AFFIX[(c, int(r["level"]), r["prop"])] = float(r["value_raw"])
    return _AFFIX


def tier(sub):
    base = sub.split("_")[0] if sub.startswith(("Godtouched", "Demigod")) else sub
    return base.rstrip("0123456789")


def main_value(curve, ilv, plus, quality, stat):
    base = GC["curves"][str(curve)][str(ilv)][stat]
    u = GC["curves"]["1200"][str(plus)][stat] if plus > 0 else 0.0
    return base * (1 + u / 1e4) * (1 + GC["quality_mult"][quality] / 1e4)


def piece(kind, sub, ilv, plus, quality):
    """Expected flat stats of one piece (dict over FOUR) plus the Base-% its affix lines add (dict over FOUR)."""
    mc, oc, cap, ac = RANK[tier(sub)]
    curve = oc if kind in ("Book", "Ball", "Shield", "Glove") else mc
    main = MAIN[kind]
    flat = {s: 0.0 for s in FOUR}
    pct = {s: 0.0 for s in FOUR}
    flat[main] += math.floor(main_value(curve, ilv, plus, quality, main))
    for s, w in SEC[kind].items():   # secondary = 40% of that stat's main curve, expected over the roll
        flat[s] += w * 0.4 * main_value(curve, ilv, plus, quality, s)
    n, f = QUALITY_LINES[quality], QUALITY_ROLL[quality]
    ac_tab = _affix_curve(ac)
    for s in FOUR:   # affix: n lines, each a flat line of this stat with p = 1/20, or the Base-% line with p = 1/20
        flat[s] += n / N_TYPES * f * ac_tab[(ac, ilv, s)]
        pct[s] += n / N_TYPES * f * ac_tab[(ac, ilv, PCT[s])] / 1e4
    return flat, pct


def _suits():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "equip_suits.csv"), encoding="utf-8-sig")))
    return rows


def suit_2pc_pct(bonus):
    """Base-% lines of a 2pc bonus text -> {stat: fraction}; non-stat lines (crit, DMG+, ...) are returned under 'other'."""
    out, other = {s: 0.0 for s in FOUR}, []
    names = {"Base ATK%": "Attack", "Base DEF%": "Defence", "Base HP%": "MaxHp", "Base SPD%": "Speed"}
    for part in bonus.split(","):
        part = part.strip()
        for k, s in names.items():
            if part.startswith(k):
                out[s] += float(part.split("+")[1].rstrip("%")) / 100.0
                break
        else:
            other.append(part)
    return out, other


def resonance(plus):
    pct = {s: 0.0 for s in FOUR}
    lv = 0
    for row in GC["resonance"]:
        if plus >= row["equip_level"]:
            lv = row["level"]
            for s in FOUR:
                if PCT[s] == row["prop"]:
                    pct[s] += row["value"] / 1e4
        else:
            break
    return lv, pct


def suit_choice(sub, weight):
    """Best two distinct 2pc bonuses (2pc + 2pc + 1 slot) of the sub-rank's tier for the flat stats; weight = {stat: rating per % of base}."""
    t = tier(sub)
    if t == "Godtouched":
        t = "Godtouched1"   # suit file spelling
    best = []
    for r in _suits():
        if t not in [x.strip() for x in r["Ranks"].replace("\ufffd", "").split(",")]:
            continue
        pct, other = suit_2pc_pct(r["Bonus2"])
        value = sum(pct[s] * weight[s] for s in FOUR)
        best.append((value, r["SuitId"], r["SuitName_en"], pct, other, r["Type4"], r["Bonus4"]))
    best.sort(key=lambda x: -x[0])
    return best


def region_gear(sub, level, line="Sorcerer", quality="Orange", plus_rule="level", sets=False, base_weight=None):
    """Gear of one region/class line. Returns dict with flat stats, base-% (affix + resonance + set), and the choices."""
    mc, oc, cap, ac = RANK[tier(sub)]
    ilv = min(cap, max(1, level))
    plus = min(cap, max(1, level)) if plus_rule == "level" else cap
    wpn, off = LINES[line]
    kinds = [wpn, off, "Helmet", "Armor", "Boots"]
    flat = {s: 0.0 for s in FOUR}
    pct = {s: 0.0 for s in FOUR}
    set_info = None
    q = [quality] * 5
    pil = [ilv] * 5
    if sets:
        ch = suit_choice(sub, base_weight or {s: RATE[s] for s in FOUR})
        if ch:
            q = ["Mythic"] * 4 + [quality]     # 4 set pieces are Mythic at the item-level cap (gear_supply.md, fixed level)
            pil = [cap] * 4 + [ilv]
            top2 = ch[:2]
            set_info = [dict(suit=c[2], id=c[1], pct=c[3], other=c[4]) for c in top2]
    for k, qq, il in zip(kinds, q, pil):
        f, p = piece(k, sub, il, plus, qq)
        for s in FOUR:
            flat[s] += f[s]
            pct[s] += p[s]
    res_lv, res = resonance(plus)
    for s in FOUR:
        pct[s] += res[s]
    if set_info:
        for si in set_info:
            for s in FOUR:
                pct[s] += si["pct"][s]
    rating = sum(RATE[s] * flat[s] for s in FOUR)
    return dict(line=line, item_level=ilv, plus=plus, cap=cap, quality=("4 Mythic + 1 " + quality) if set_info else quality,
                resonance_lv=res_lv, flat=flat, base_pct=pct, flat_rating=rating, sets=set_info)


if __name__ == "__main__":
    import region_characters as rc
    d = rc.build_gear()
    out = os.path.join(ROOT, "data", "region_gear.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["island", "subrank", "level", "line", "scenario", "quality", "item_level", "plus", "resonance_lv",
                    "atk", "def", "hp", "spd", "flat_rating", "pct_atk", "pct_def", "pct_hp", "pct_spd", "sets"])
        for isl, e in d.items():
            for scen, lines in e["gear_scenarios"].items():
                for ln, g in lines.items():
                    w.writerow([isl, e["subrank"], e["level"], ln, scen, g["quality"], g["item_level"], g["plus"], g["resonance_lv"],
                                round(g["flat"]["Attack"]), round(g["flat"]["Defence"]), round(g["flat"]["MaxHp"]), round(g["flat"]["Speed"]),
                                round(g["flat_rating"]), *(round(g["base_pct"][s], 3) for s in FOUR),
                                "; ".join(x["suit"] for x in (g["sets"] or []))])
    print("wrote", out)
