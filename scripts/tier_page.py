"""Interactive relic tier list: one self-contained page, per season, class and mode, with set values.

  python scripts\\tier_page.py          # writes notes\\relic_tiers.html (several minutes, uses 6 processes)

Read-only on the data. Model and assumptions come from battle_sim.py.
"""
import base64
import re, csv, io, json, math, multiprocessing, os
from PIL import Image
import battle_sim as b
import tier_list as tl

# A class can use its own line's skills only: the starting class's plus its own (user). Best four of those eight
# per line, searched against the region bosses (notes\facts.md B040).
_SKILLS = {s["id"]: s for skills in b.LOADOUT.values() for s in skills}
for _line, _ids in {"Shushi": (10072, 10036, 10075, 10034), "Xianzhe": (10031, 10072, 10036, 10081),
                    "Huwei": (10009, 10011, 10010, 10044), "Doushi": (10009, 10011, 10055, 10016)}.items():
    b.LOADOUT[_line] = [_SKILLS[i] for i in _ids]

# Each island opens its own chest pools and one class tier (its class tutor lives there).
# name, pools, ranks, player levels, relic level caps. The island-to-rank pairing is inferred except island 4.
ISLANDS = [
    ("Verdantglade", "11", ("Blackiron1", "Blackiron2", "Blackiron3"), (20, 30, 40), (2, 3, 4)),
    ("Cinder Ridge", "21", ("Bronze1", "Bronze2", "Bronze3"), (50, 60, 70), (5, 6, 7)),
    ("Aqualis", "31", ("Silver1", "Silver2", "Silver3"), (80, 90, 100), (8, 9, 10)),
    ("Loong Haven", "41 42", ("Gold1", "Gold2", "Gold3"), (110, 120, 130), (11, 12, 13)),
    ("Aethyris", "51 52 53", ("Saint1", "Saint2", "Saint3"), (140, 150, 160), (14, 15, 16)),
    ("Harpadia", "61 62 63", ("Legend1", "Legend2", "Legend3"), (170, 180, 190), (17, 18, 19)),
    ("Ignis", "71 72 73", ("Angel1", "Angel2", "Angel3"), (200, 210, 220), (20, 21, 22)),
    ("Aeperis", "81 82 83", ("Godtouched1_1", "Godtouched1_2", "Godtouched1_3"), (230, 240, 250), (23, 24, 25)),
]
CUM = [{p for x in ISLANDS[:i + 1] for p in x[1].split()} for i in range(len(ISLANDS))]
ALL = CUM[-1]
CONDS = ("FullCollected", "FullThreeStar", "FullMaxStar")
TODAY = ("Bronze1", 44)           # the character the stat sheet was taken from


def lines_at(island):
    """The class lines that exist on an island: Mage and Warrior first, their four successors afterwards."""
    return ("Fashi", "Zhanshi") if island == 0 else ("Shushi", "Xianzhe", "Huwei", "Doushi")


def class_names():
    """Per island: {line: (Profession key, display name, colour)} following TbProfessionBaseInfo.PrePro."""
    rows = {r[0]: r for r in b.q("select Profession, Rank, PrePro, BadgeClassId, TextColor from TbProfessionBaseInfo")}
    out = []
    for i in range(len(ISLANDS)):
        here = {}
        for line in lines_at(i):
            prof = line
            while rows[prof][1] < i + 1:
                prof = next(k for k, r in rows.items() if r[2] == prof)
            name = b.q("select name from items where id=?", rows[prof][3])[0][0].replace(" Badge", "")
            here[line] = (prof, name, "#" + rows[prof][4])
        out.append(here)
    return out


def scales():
    """(rank, player level) -> (flat-stat factor, element-point factor) relative to today's character.

    Assumption: your stats grow as fast as monster stats do, so a relic's fixed numbers are worth less later."""
    gid = json.loads(b.q("select PropCfg from TbMonsterGroupInfo where MonsterId=3602 and GroupNo=1")[0][0])["PropGroupId"]
    rows = {}
    for row in csv.reader(open(os.path.join(b.ROOT, "data", "level_props.csv"), encoding="utf-8")):
        if row[0].isdigit():
            rows.setdefault(int(row[0]), {}).setdefault(int(row[1]), {})[row[2]] = int(row[3])

    def attack(rank, level):
        lp = b.q("select LevelPropID from TbRolePropGroupInfo where ID=? and SubRank=?", gid, rank)[0][0]
        d = rows[lp]
        return d[min(d, key=lambda x: abs(x - level))]["Attack"]

    def element(level):                # base element curve ends at 70; continued on its last slope
        d = rows[3]
        top = max(d)
        if level <= top:
            return d[level]["BaseElementAdd"]
        slope = (d[top]["BaseElementAdd"] - d[top - 20]["BaseElementAdd"]) / 20
        return d[top]["BaseElementAdd"] + slope * (level - top)

    ref_a, ref_e = attack(*TODAY), element(TODAY[1])
    return {(i, k): (ref_a / attack(x[2][k], x[3][k]), ref_e / element(x[3][k]))
            for i, x in enumerate(ISLANDS) for k in range(3)}


def scaled_relic(r, g, ge):
    stats = {p: v if p in b.FLOAT else v * (ge if p.endswith(("DamageAdd", "DamageReduce")) else g)
             for p, v in r["stats"].items()}
    return dict(r, stats=stats)


def pools_of(r):
    return set(r["pools"].replace(";", " ").replace(",", " ").split())


def load_sets():
    want = {4100, 4101, 4102, 4103, 4104, 4105, 4106}
    val = {}
    for row in csv.reader(open(os.path.join(b.ROOT, "data", "level_props.csv"), encoding="utf-8")):
        if row[0].isdigit() and int(row[0]) in want:
            val[int(row[0]), row[2]] = b.scaled(row[2], int(row[3]))
    out = []
    for sid, pieces, props, types in b.q("select ClassId, Treasures, Props, PropTypes from TbTreasureSuitInfo"):
        props, types = json.loads(props), json.loads(types)
        steps = []                      # TreasureSuitInfoParser: the n-th condition gets the n-th stat list
        for i, c in enumerate(CONDS):
            steps.append({p: val[props[c], p] for p in types[i] if (props[c], p) in val})
        out.append({"id": sid, "pieces": json.loads(pieces), "steps": steps})
    return out


# the world map behind each island, in ISLANDS order (localisation keys Mainland_<n>)
MAPS = ("11", "12", "13", "14", "17", "19", "21", "23")


def bosses(island):
    """This island's region bosses (region_requirements.csv), with their own elements and resistances."""
    out = {}
    path = os.path.join(b.ROOT, "data", "entities", "region_requirements.csv")
    for row in csv.DictReader(open(path, encoding="utf-8-sig")):
        if row["map"] != MAPS[island]:
            continue
        # every boss kind (Boss, God, Normal) and the explore bosses; each stage is one fight
        for sid in re.findall(r"stage (\d+)", row["bosses"] + " " + row["explore_boss_stage"]):
            waves, group = b.q("select WaveMonsterIds, MonsterGroupNo from TbStageInfo where Id=?", int(sid))[0]
            out[sid] = [(b.monster(m, group, 44), 44) for m in json.loads(waves)[0]]
    assert out, "no bosses for island %d" % (island + 1)
    return out


def boss_hits(island):
    """What the island's bosses attack with, as shares of their attack skills."""
    els = [s["el"] for spec in bosses(island).values() for m, _ in spec for s in m["skills"]]
    names = sorted(set(els), key=lambda e: -els.count(e))
    return ", ".join("%s %d%%" % ("Physical" if e == "None" else e, round(100 * els.count(e) / len(els))) for e in names)


def fights(cls, stats, scen, pvp):
    """(time to kill, time to die) for every fight in the scenario list."""
    return [b.ttk_ttd(cls, stats, spec, pvp) for spec in scen.values()]


def blend(cls, f):
    """The ranking score of battle_sim.score: kill speed, plus survival at the class's weight."""
    return sum(-math.log(k) + b.SURVIVE_W[cls] * math.log(d) for k, d in f) / len(f)


def plain(before, after):
    """[percent faster kills, percent longer survival], averaged over the fights."""
    n = len(before)
    faster = math.exp(sum(math.log(x[0] / y[0]) for x, y in zip(before, after)) / n) - 1
    longer = math.exp(sum(math.log(y[1] / x[1]) for x, y in zip(before, after)) / n) - 1
    return [round(100 * faster, 1), round(100 * longer, 1)]


def words(cls, stats, eff, r, scen, pvp, zero):
    """Which of the relic's stats matter for this class, in words."""
    part = {p: max(0.0, blend(cls, fights(cls, b.with_relics(stats, eff, [dict(r, stats={p: v})]), scen, pvp)) - zero)
            for p, v in r["stats"].items()}
    total = sum(part.values())
    if total <= 0:
        return "Adds nothing measurable for this class."
    good = [tl.NAMES.get(p, p) for p in sorted(part, key=lambda p: -part[p]) if part[p] / total >= .1]
    dead = [tl.NAMES.get(p, p) for p in part if part[p] / total < .02]
    text = "Mostly " + good[0] + (", plus " + " and ".join(good[1:]) if good[1:] else "") + "."
    return text + (" Its %s does nothing for you." % " and ".join(dead) if dead else "")


# scale curve 4005: stars -> (multiplier for main stats, multiplier for element stats)
STARS = {"g5": (2.0, 1.5), "g6": (4.0, 2.0)}


def starred(r, main, element):
    return dict(r, stats={p: v * (element if p.endswith(("DamageAdd", "DamageReduce")) else main)
                          for p, v in r["stats"].items()})


def star_gains(cls, stats, eff, relics, island, scale, scen, pvp, zero):
    """Gains at five and six stars; the page interpolates one to four (the curve is linear there)."""
    out = {name: {} for name in STARS}
    for name, (main, element) in STARS.items():
        for k in range(3):
            for i, r in relics[k].items():
                r = starred(scaled_relic(r, *scale[island, k]), main, element)
                f = fights(cls, b.with_relics(stats, eff, [r]), scen, pvp)
                out[name].setdefault(i, []).append(round(1e4 * (blend(cls, f) - zero)))
    return out


def describe(i, level):
    """The relic's own in-game text, with its numbers filled in at one relic level (TreasureConfigUtils.GenerateDesc)."""
    global _desc
    if "_desc" not in globals():
        path = os.path.join(b.ROOT, "data", "strings_en_zh.csv")
        _desc = {r["key_or_source"]: r["english"] for r in csv.DictReader(open(path, encoding="utf-8-sig"))}
    text = _desc.get("treasure_%d_func_desc" % i)
    if not text:
        return ""
    lp, types, raw = b.q("select LevelPropId, EffectPropTypes, RawEffect from TbTreasureInfo where ClassId=?", i)[0]
    raw, cur = json.loads(raw or "{}"), b.CURVES.get((json.loads(lp).get("0", 0), level), {})
    args = [" %s +%s" % (tl.NAMES.get(p, p), "%.1f%%" % (100 * b.scaled(p, cur[p])) if p in b.FLOAT
                         else format(int(b.scaled(p, cur[p])), ",")) for p in json.loads(types) if p in cur]
    total = ""
    if "PerCount" in raw:                       # task relics: the table value is the total, split over the steps
        steps = raw.get("LevelHitCount") or [raw.get("MaxHitCount", 1)]
        hits = steps[min(level, len(steps)) - 1]
        total = "At max: " + ",".join(args).strip() + ". "
        args = [" %s +%s" % (tl.NAMES.get(p, p), "%.2f%%" % (100 * b.scaled(p, cur[p]) / hits) if p in b.FLOAT
                             else format(max(1, int(b.scaled(p, cur[p]) / hits)), ",")) for p in json.loads(types) if p in cur]
        args = [format(raw["PerCount"], ",")] + args + ["0", format(hits, ",")]
    text = re.sub(r"\{(\d+)[^}]*\}", lambda m: args[int(m[1])] if int(m[1]) < len(args) else "?", text)
    return total + " ".join(re.sub(r"<[^>]*>", "", text).split())


def sources(cid):
    """Where the tables say a relic or its shard comes from. Absence is not proof."""
    piece = b.q("select TreasurePieceId from TbTreasureInfo where ClassId=?", cid)[0][0]
    name = lambda i: b.q("select name from items where id=?", i)[0][0]
    out, chests = [], []
    for table, row, note in b.q("select source_table, row_id, note from item_flows where item_id in (?,?) "
                                "and role in ('reward','drop','shop_good')", cid, piece):
        price = re.match(r"price (\d+) of currency (\d+)", note or "")
        chest = re.search(r"chest=(.+)", note or "")
        if table == "TbShopGoodsInfo" and price:
            out.append("shop, %s %s" % (price[1], name(int(price[2]))))
        elif table == "TbChestInfo" and chest and chest[1].startswith("Special Relic Selection Chest"):
            chests.append(chest[1].split()[-1])
        elif table == "TbChestInfo" and chest:
            out.append(chest[1])
        elif table == "TbAccumulatedPayAwardInfo":
            out.append("total top-up reward (paid)")
        elif table == "TbDemonKingTopInfo":
            out.append("Demon King ranking reward")
        elif table == "TbFixedRewardInfo":
            out.append("a one-off reward (which one not traced)")
    if chests:
        order = "I II III IV V VI VII VIII".split()
        out.append("pick from Special Relic Selection Chest %s (shop, 1200 Auroradrasil Energy)"
                   % ", ".join(sorted(set(chests), key=order.index)))
    return "; ".join(dict.fromkeys(out)) or "no source in the game tables"


def special_relics():
    """Idle, loot and single-boss relics: not ranked, shown with their own text."""
    path = os.path.join(b.ROOT, "data", "strings_en_zh.csv")
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        if r["key_or_source"].startswith("PropType."):
            tl.NAMES.setdefault(r["key_or_source"][9:], r["english"])
    meta = {int(r["id"]): r for r in csv.DictReader(open(os.path.join(b.ROOT, "notes", "relics_all.csv"), encoding="utf-8-sig"))}
    out = []
    for cid, in b.q("select ClassId from TbTreasureInfo"):
        m = meta.get(cid)
        types, lvl = b.q("select EffectPropTypes, LevelPropId from TbTreasureInfo where ClassId=?", cid)[0]
        kinds = ("HangUp", "MonsterSpecial", "AddFinally", "DailyDungeon", "GemAward", "TravelTreasure")
        if not m or not m["name"] or m["task"] != "0" or not any(p.startswith(kinds) for p in json.loads(types)):
            continue
        out.append({"n": m["name"], "q": m["quality"], "el": m["element"], "img": icon(cid),
                    "boss": any(p.startswith("MonsterSpecial") for p in json.loads(types)),
                    "text": [describe(cid, x[4][2]) for x in ISLANDS], "from": sources(cid),
                    "six": ", ".join("+%.0f%%" % (100 * b.scaled(p, b.CURVES[(json.loads(lvl)["0"], ISLANDS[0][4][0])][p])
                                                  * b.CURVES[(4005, 6)][p] / 10000)
                                     for p in json.loads(types) if p.startswith(kinds))})
    return sorted(out, key=lambda r: (not r["boss"], r["el"], r["n"]))


def work(job):
    island, cls = job
    scale = scales()
    sets = load_sets()
    relics = {}
    for k, level in enumerate(ISLANDS[island][4]):
        b.RELIC_LEVEL = level
        relics[k] = {r["id"]: r for r in b.load_relics(CUM[island])}
    res = {}
    rivals = lines_at(island)
    for mode, pvp in (("PvE", False), ("PvP", True)):
        scen = {b.CLASSES[c]: (c, b.character(c)[0]) for c in rivals} if pvp else bosses(island)
        stats, eff = b.character(cls)
        base = fights(cls, stats, scen, pvp)
        zero = blend(cls, base)
        out = {"g": {}, "e": {}, "w": {}, "sets": {}}
        for k in range(3):
            for i, r in relics[k].items():
                f = fights(cls, b.with_relics(stats, eff, [scaled_relic(r, *scale[island, k])]), scen, pvp)
                out["g"].setdefault(i, []).append(round(1e4 * (blend(cls, f) - zero)))
                if k == 1:
                    out["e"][i] = plain(base, f)
        for i, r in relics[1].items():
            out["w"][i] = words(cls, stats, eff, scaled_relic(r, *scale[island, 1]), scen, pvp, zero)
        for s in sets:
            acc, steps, value = {}, [], 0
            for part in s["steps"]:
                b.add(acc, part)
                fake = {"stats": {p: v / b.SLOT_BONUS for p, v in acc.items()}}   # with_relics applies the slot share
                f = fights(cls, b.with_relics(stats, eff, [fake]), scen, pvp)
                steps.append(plain(base, f))
                value = blend(cls, f) - zero
            out["sets"][s["id"]] = [steps, round(1e4 * value)]
        out.update(star_gains(cls, stats, eff, relics, island, scale, scen, pvp, zero))
        res[mode] = out
    print("island", island + 1, b.CLASSES[cls], "done", flush=True)
    return island, cls, res


def task_work(job):
    """Task relics at their finished value, ranked like the rest (they never move the tier thresholds)."""
    island, cls = job
    scale, relics, res = scales(), {}, {}
    for k, level in enumerate(ISLANDS[island][4]):
        b.RELIC_LEVEL = level
        relics[k] = {r["id"]: r for r in b.load_relics(tasks=True)}
    for mode, pvp in (("PvE", False), ("PvP", True)):
        scen = {b.CLASSES[c]: (c, b.character(c)[0]) for c in lines_at(island)} if pvp else bosses(island)
        stats, eff = b.character(cls)
        base = fights(cls, stats, scen, pvp)
        zero = blend(cls, base)
        out = {"g": {}, "e": {}, "w": {}}
        for k in range(3):
            for i, r in relics[k].items():
                f = fights(cls, b.with_relics(stats, eff, [scaled_relic(r, *scale[island, k])]), scen, pvp)
                out["g"].setdefault(i, []).append(round(1e4 * (blend(cls, f) - zero)))
                if k == 1:
                    out["e"][i] = plain(base, f)
        for i, r in relics[1].items():
            out["w"][i] = words(cls, stats, eff, scaled_relic(r, *scale[island, 1]), scen, pvp, zero)
        out.update(star_gains(cls, stats, eff, relics, island, scale, scen, pvp, zero))
        res[mode] = out
    print("tasks", island + 1, b.CLASSES[cls], "done", flush=True)
    return island, cls, res


def star_work(job):
    """Simulate one to four stars at the relic level the page shows (five and six are done with the main run)."""
    island, cls = job
    k, scale = 2, scales()
    b.RELIC_LEVEL = ISLANDS[island][4][k]
    relics = {r["id"]: r for r in b.load_relics(CUM[island])}
    relics.update({r["id"]: r for r in b.load_relics(tasks=True)})
    res = {}
    for mode, pvp in (("PvE", False), ("PvP", True)):
        scen = {b.CLASSES[c]: (c, b.character(c)[0]) for c in lines_at(island)} if pvp else bosses(island)
        stats, eff = b.character(cls)
        zero = blend(cls, fights(cls, stats, scen, pvp))
        value = lambda r, s: round(1e4 * (blend(cls, fights(cls, b.with_relics(stats, eff, [starred(
            scaled_relic(r, *scale[island, k]), 1 + .2 * s, 1 + .1 * s)]), scen, pvp)) - zero))
        res[mode] = {"gs": {str(i): [value(r, s) for s in (1, 2, 3, 4)] for i, r in relics.items()},
                     "check": {str(i): value(relics[i], 0) for i in list(relics)[:5]}}
    print("stars", island + 1, b.CLASSES[cls], "done", flush=True)
    return island, cls, res


def add_stars(data):
    data = json.loads(json.dumps(data))
    jobs = [(i, c) for i in range(len(ISLANDS)) for c in lines_at(i)]
    off = 0
    with multiprocessing.Pool(6) as pool:
        for island, cls, res in pool.imap_unordered(star_work, jobs[::-1]):
            for mode, part in res.items():
                have = data["res"][island][cls][mode]
                off += sum(1 for i, v in part["check"].items() if i in have["g"] and have["g"][i][2] != v)
                have["gs"] = {i: v for i, v in part["gs"].items() if i in have["g"]}
    print("zero-star values that do not match the earlier run:", off)
    return data


def add_extras(data):
    """Idle and boss relics, boss elements and ranked task relics, added to the page's data."""
    data = json.loads(json.dumps(data))                 # string keys, whether freshly built or read back
    data["special"] = special_relics()
    for n, x in enumerate(data["islands"]):
        x["hits"] = boss_hits(n)
    stats, texts, ids = [], [], None
    for x in ISLANDS:
        b.RELIC_LEVEL = x[4][2]
        stats.append({r["id"]: r for r in b.load_relics(tasks=True)})
        texts.append({i: describe(i, x[4][2]) for i in stats[-1]})
    for i in stats[0]:
        old = data["relics"].get(str(i))
        if old is None:
            continue                                    # not part of any set: nowhere to show it
        old.pop("other", None), old.pop("why", None)
        old["task"] = [t[i] for t in texts]
        old["s"] = [", ".join("%s +%s" % (tl.NAMES.get(p, p), "%.1f%%" % (100 * v) if p in b.FLOAT else format(int(v), ","))
                              for p, v in level[i]["stats"].items()) for level in stats]
    why = {s: n for n, s in enumerate(data["why"])}
    jobs = [(i, c) for i in range(len(ISLANDS)) for c in lines_at(i)]
    with multiprocessing.Pool(6) as pool:
        for island, cls, res in pool.imap_unordered(task_work, jobs[::-1]):
            for mode, part in res.items():
                for i, s in part["w"].items():
                    if s not in why:
                        why[s] = len(data["why"])
                        data["why"].append(s)
                    part["w"][i] = why[s]
                for key, values in part.items():
                    data["res"][island][cls][mode][key].update({str(i): v for i, v in values.items()})
    return data


def write_page(data):
    meta = {r["id"]: r for r in csv.DictReader(open(os.path.join(b.ROOT, "notes", "relics_all.csv"), encoding="utf-8-sig"))}
    for i, r in data["relics"].items():                 # task relics come from a region's chests too
        where = [n for n, pools in enumerate(CUM) if pools_of(meta[str(i)]) & pools]
        if "task" in r and where:
            r["island"] = where[0]                      # ranked with the rest, at the finished value
    data["special"] = special_relics()
    html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tier_page.html"), encoding="utf-8").read()
    path = os.path.join(b.ROOT, "notes", "relic_tiers.html")
    open(path, "w", encoding="utf-8").write(html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":"))))
    print("wrote", path, round(os.path.getsize(path) / 1e6, 1), "MB")


def extras_only(rank=True):
    """Add the extras to the page already built, without rerunning the main ranking. rank=False: template only."""
    h = open(os.path.join(b.ROOT, "notes", "relic_tiers.html"), encoding="utf-8").read()
    data = json.JSONDecoder().raw_decode(h[h.index("const D = ") + 10:])[0]
    write_page(add_extras(data) if rank else data)


def stars_only():
    h = open(os.path.join(b.ROOT, "notes", "relic_tiers.html"), encoding="utf-8").read()
    write_page(add_stars(json.JSONDecoder().raw_decode(h[h.index("const D = ") + 10:])[0]))


def icon(i):
    im = Image.open(os.path.join(b.ROOT, "data", "icons", "relics", "%d.png" % i)).convert("RGBA")
    im.thumbnail((76, 76))
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=80)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def png(path, size):
    im = Image.open(path).convert("RGBA")
    im.thumbnail((size, size))
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=80)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def main():
    jobs = [(i, c) for i in range(len(ISLANDS)) for c in lines_at(i)]
    res = [{} for _ in ISLANDS]
    with multiprocessing.Pool(6) as pool:
        for island, cls, r in pool.imap_unordered(work, jobs[::-1]):     # biggest jobs first
            res[island][cls] = r
    b.RELIC_LEVEL = tl.MAIN
    relics = {r["id"]: r for r in b.load_relics(ALL)}
    first = {i: min(n for n, pools in enumerate(CUM) if pools_of(r) & pools) for i, r in relics.items()}
    meta = {int(r["id"]): r for r in csv.DictReader(open(os.path.join(b.ROOT, "notes", "relics_all.csv"), encoding="utf-8-sig"))}
    island_of = lambda i: next((n for n, pools in enumerate(CUM) if pools_of(meta[i]) & pools), None)
    sets = []
    for s in load_sets():                              # every set, including those with task relics
        where = [island_of(i) for i in s["pieces"]]
        known = [n for n in where if n is not None]
        els = {meta[i]["element"] for i in s["pieces"]}
        sets.append({"id": s["id"], "name": b.q("select name from items where id=?", s["id"])[0][0],
                     "pieces": s["pieces"], "island": max(known) if known else 0, "nochest": len(known) < len(where),
                     "el": els.pop() if len(els) == 1 else "Mixed", "q": meta[s["pieces"][0]]["quality"],
                     "bonus": [", ".join("%s +%.1f%%" % (tl.NAMES.get(p, p), 100 * v) if p in b.FLOAT
                                         else "%s +%d" % (tl.NAMES.get(p, p), v) for p, v in step.items())
                               for step in s["steps"]]})
    text, ids = [], {}
    for island in res:                                # store each reason sentence once
        for r in island.values():
            for m in r.values():
                for i, s in m["w"].items():
                    if s not in ids:
                        ids[s] = len(text)
                        text.append(s)
                    m["w"][i] = ids[s]
    info = {}
    for i, r in sorted(relics.items()):
        stats = []                                    # card values at each island's middle relic level
        for x in ISLANDS:
            b.RELIC_LEVEL = x[4][1]
            stats.append(None)
        info[i] = {"n": r["name"], "q": r["q"], "el": r["el"], "island": first[i], "img": icon(i), "s": []}
    for n, x in enumerate(ISLANDS):
        b.RELIC_LEVEL = x[4][2]
        for r in b.load_relics(ALL):
            info[r["id"]]["s"].append(", ".join(
                "%s +%s" % (tl.NAMES.get(p, p), "%.1f%%" % (100 * v) if p in b.FLOAT else format(int(v), ","))
                for p, v in r["stats"].items()))
    classes = []
    for n, here in enumerate(class_names()):
        classes.append({line: {"name": name, "color": colour, "icon": png(os.path.join(
            b.ROOT, "data", "icons", "classes", prof + ".png"), 44)} for line, (prof, name, colour) in here.items()})
    for s in sets:                                     # pieces that are not ranked (task relics, no chest)
        for i in s["pieces"]:
            if i not in info:
                m = meta[i]
                info[i] = {"n": m["name"], "q": m["quality"], "el": m["element"], "island": 99, "img": icon(i), "s": [],
                           "other": [describe(i, x[4][2]) for x in ISLANDS],
                           "why": "Task relic: it grows as you do its task, so it is not ranked."
                           if m["task"] != "0" else "Not from island chests, so it is not ranked."}
    data = {"islands": [{"name": x[0], "levels": x[4], "players": x[3], "hits": boss_hits(n)} for n, x in enumerate(ISLANDS)],
            "classes": classes, "special": special_relics(),
            "elements": b.ELEMENTS, "relics": info, "sets": sets, "res": res, "why": text}
    write_page(add_stars(add_extras(data)))


if __name__ == "__main__":
    if "stars" in os.sys.argv[1:]:
        stars_only()
    else:
        extras_only("extras" in os.sys.argv[1:]) if {"extras", "html"} & set(os.sys.argv[1:]) else main()
