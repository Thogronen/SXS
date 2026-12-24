"""Build the pet (Fantomon) tier page: notes\\pet_app.html from web\\pet\\ + data\\pet_model.json + tables.

  python scripts\\pet_model.py     # fights (about a minute) -> data\\pet_model.json
  python scripts\\pet_page.py      # page, a few seconds

Same shape as page_build.py for the relic page: one self-contained file, no network. Read-only on the tables.
"""
import base64, csv, io, json, os, re, sqlite3
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
db = sqlite3.connect("file:" + os.path.join(ROOT, "data", "sxs.db") + "?mode=ro", uri=True)
QUALITY = {"Purple": "Epic", "Orange": "Legendary", "Gold": "Mythic"}          # Quality.Gold = Mythic in the client strings
PLOT = {"Attacker": "Sheepfold (wool)", "Tank": "Roost (egg)", "Assistance": "Garden (essence)"}   # PetSetting.PetAbilityQuickActiveMaterial
# Pets left out of the lists: no in-game name in the tables, or the skill only works for one named character.
SKIP = {1616: "collab pet without a name in the tables", 1619: "Yoldra: assists the character Ymir only, no source in the tables"}
# Event-only pets: (text, status). Dates are the US release dates in TbRegionReleaseTimeInfo joined to TbActivityInfo (notes\\pets.md PT048); a calendar date per region, not tied to your server day.
# Duration in TbActivityInfo is read as hours (335 = 14 days, 503 = 21 days): unverified. Whether events return is not in the tables.
EVENT = {1612: ("Festival event (US start 2026-06-02), over; its shards were also sold in the event shop (Otherworldly Crystal, 450 per shard x30)", "ended"),
         1613: ("Vegetable Dog event (US start 2026-07-06, latest start 2026-07-19, about 14 days), over", "ended"),
         1622: ("Halloween event (US start 2026-10-25, latest start 2026-11-14, about 21 days), over", "ended"),
         1615: ("Spring event, event gacha / shop. JP start 2026-02-23; no US date in the tables (the US has run about 10 months behind JP), so probably not out yet", "unknown"),
         1617: ("May Day event, event gacha / shop. JP start 2026-04-30; no US date in the tables (the US has run about 10 months behind JP), so probably not out yet", "unknown")}
SKILL_NAME = {}


def strings():
    out = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "strings_en_zh.csv"), encoding="utf-8-sig")):
        out[r["key_or_source"]] = re.sub(r"<[^>]*>", "", r["english"]).replace("\ufffd", "x")
    return out


def pets(model):
    st = strings()
    stats_only = set()
    rows = []
    for cid, name, typ, merge, q, sk, abil in db.execute(
            "select p.ClassId, i.name, p.Type, p.PieceMergeCount, i.quality, e.SupportSkills, p.AbilityId from TbPetInfo p "
            "join items i on i.id=p.ClassId join TbPetEvolutionInfo e on e.ClassId=p.ClassId and e.EvolutionPhase='Childhood'"):
        if cid in SKIP:
            continue
        if cid == 1617:
            name = "Brave Duck"                       # the item name is a file name; the skill text uses this name
        sid = json.loads(sk)[0]
        sname = db.execute("select name from items where id=?", (sid,)).fetchone()
        adult = db.execute("select SupportSkills from TbPetEvolutionInfo where ClassId=? and EvolutionPhase='Adulthood'", (cid,)).fetchone()
        rows.append(dict(id=cid, name=name, type=typ, abil=abil, quality=QUALITY[q], shards=merge, skill=sname[0] if sname else "", sid=sid,
                         text=st.get("item_%d_func_desc" % sid, ""), plot=PLOT[typ], modelled=name not in stats_only, event=EVENT.get(cid, ("", ""))[0], evstat=EVENT.get(cid, ("", ""))[1],
                         adult=st.get("item_%d_func_desc" % json.loads(adult[0])[0], "") if adult and json.loads(adult[0]) != [sid] else ""))
    return rows


ISLANDS = [("Verdantglade", ("Blackiron1", "Blackiron2", "Blackiron3")), ("Cinder Ridge", ("Bronze1", "Bronze2", "Bronze3")),
           ("Aqualis", ("Silver1", "Silver2", "Silver3")), ("Loong Haven", ("Gold1", "Gold2", "Gold3")),
           ("Aethyris", ("Saint1", "Saint2", "Saint3")), ("Harpadia", ("Legend1", "Legend2", "Legend3")),
           ("Ignis", ("Angel1", "Angel2", "Angel3")), ("Aeperis", ("Godtouched1_1", "Godtouched1_2", "Godtouched1_3"))]
CLASS_FILE = {"Fashi": "Fashi", "Zhanshi": "Zhanshi", "Shushi": "Shushi", "Xianzhe": "Xianzhe", "Huwei": "Huwei", "Doushi": "Doushi"}


import datetime
DAY1 = datetime.date(2026, 12, 12)          # user's server day 1 (notes\\progression.md, unconfirmed)
START_DAY = [1, 4, 12, 47, 114, 215, 316, 417]       # earliest promotion into each island's first rank (notes\\progression.md)
SEASON_START = {2: 47, 3: 114, 4: 215}
AVAIL = {"Pandarial": (2, 45), "Prismora": (3, 45), "Hexitty": (4, 45)}      # pet shop rows 60004 / 60006 / 60007: 'Season N, Days D' (OpenTest rows)


def day_date(d):
    return (DAY1 + datetime.timedelta(days=d - 1)).isoformat()


def avail():
    return {n: dict(day=SEASON_START[se] + dd, date=day_date(SEASON_START[se] + dd)) for n, (se, dd) in AVAIL.items()}


import tier_page as _tp
CLASS_NAMES = _tp.class_names()


def regions():
    names = {r[1]: r[2] for r in csv.reader(open(os.path.join(ROOT, "data", "game_names.csv"), encoding="utf-8-sig")) if r[0] == "rank"}
    out = []
    for name, ranks in ISLANDS:
        caps = [db.execute("select max(PetLevel) from TbSystemLevelLimitInfo where SubRank=?", (r,)).fetchone()[0] for r in ranks]
        here = {k: v[1] for k, v in CLASS_NAMES[len(out)].items()}          # class lines on that island (relic page, tier_page.class_names)
        if len(out) == 1:
            here = {"Fashi": "Mage", "Zhanshi": "Warrior", **here}          # the island where Mage / Warrior advance: both are still played until the choice is made
        out.append(dict(name=name, ranks=[names.get(r, r) for r in ranks], caps=caps, classes=here, day=START_DAY[len(out)], date=day_date(START_DAY[len(out)])))
    return out


def trinket_stock():
    """Weekly Bond Trinket stock in the guild shop by Shop building level: goods 30601-30656 add rows as the building levels."""
    out, tot = [], 0
    for lvl, inv in db.execute("select json_extract(BuyCondition,'$.Level'), Inventory from TbShopGoodsInfo where Id between 30601 and 30656 and ItemId=107 order by 1"):
        tot += inv
        out.append([lvl, tot])
    return out


def econ():
    """Numbers the planner needs, all read from the tables (see notes\\facts.md PT005-PT022)."""
    q = lambda sql, *a: db.execute(sql, a).fetchall()
    daily = [[r, json.loads(a)["7"], json.loads(a)["2"]] for r, a in q("select LastRank, Award from TbArenaDailyAwardInfo where PlanesCount=1 order by LastRank")]
    season = [[r, json.loads(c)["ArenaCoin"], json.loads(c)["Morningstar"]] for r, c in q("select LastRank, SlotCounts from TbArenaSeasonMultiPlanesAwardInfo where PlanesCount=1 order by LastRank")]
    donate = [[t, c, json.loads(m)["5"]] for t, c, m in q("select Times, CostItemCount, MemberReward from TbLegionDonateInfo order by Times")]
    pity = {(g, qu): p / 10000 for g, qu, p in q("select GroupType, Quality, PityProbability from TbGachaPityProbabilityInfo where GachaType='Pet'")}
    return dict(arena_daily=daily, arena_season=season, donate=donate, arena_win=100, arena_loss=50, arena_defend=50, arena_defend_cap=500,
                chest=dict(pet_legendary=pity[("Pet", "Orange")], pet_epic=pity[("Pet", "Purple")], shard_legendary=pity[("PetPiece", "Orange")],
                           shard_epic=pity[("PetPiece", "Purple")], crystal=pity[("Other", "Orange")], legendary_pool=5, epic_pool=3),
                shops=dict(
                    arena=dict(name="Arena shop", currency="Arena Token", refresh="weekly (Monday 08:00, assumed)", gate="Arena open (Cinder Ridge region 1)",
                               kels=dict(price=7000, shards=10, stock=2), trinket=dict(price=1600, stock=2)),
                    guild=dict(name="Guild shop", currency="Guild Token", refresh="weekly", gate="Guild level 15; stock grows with the Shop building",
                               trinket=dict(price=400, list_price=800, stock_by_level=trinket_stock())),
                    vault=dict(name="Vault shop", currency="Dawnium", refresh="daily", gate="Vendor Booth furniture", trinket=dict(price=160, chance_per_day=1 / 3)),
                    pet=dict(name="Pet shop", currency="Summon Crystal", refresh="weekly", gate="player level 50 + Fruit Tree 2")),
                shop=dict(legendary=18, mythic=60, epic_pack=1, universal_legendary=[6, 20], universal_epic=[1, 15], kels_pack=[7000, 10, 2], arena_trinket=1600, vault_trinket=160, guild_trinket=400),
                merge=dict(Epic=30, Legendary=60, Mythic=120), skill_cost=dict(Epic=30, Legendary=90, Mythic=210))


def webp(path, h):
    im = Image.open(path).convert("RGBA")
    im.thumbnail((h * 2, h), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "WEBP", quality=80)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()


def icons(rows):
    out = {"pet": {}, "cls": {}, "mat": {}, "skill": {}}
    for i in (1540, 1550, 1530):                  # what the aptitude tree eats: wool, egg, essence
        out["mat"][i] = webp(os.path.join(ROOT, "data", "icons", "items", "%d.png" % i), 40)
    for r in rows:
        f = os.path.join(ROOT, "data", "icons", "items", "%d.png" % r["id"])
        if os.path.exists(f):
            out["pet"][r["name"]] = webp(f, 72)
        g = os.path.join(ROOT, "data", "icons", "items", "%d.png" % r["sid"])
        if os.path.exists(g):
            out["skill"][r["name"]] = webp(g, 40)
    for c, f in CLASS_FILE.items():
        out["cls"][c] = webp(os.path.join(ROOT, "data", "icons", "classes", f + ".png"), 28)
    return out


def main():
    model = json.load(open(os.path.join(ROOT, "data", "pet_model.json")))
    rows = pets(model)
    bundle = dict(version=1, built="2026-12-17", model=model, pets=rows, regions=regions(), econ=econ(), avail=avail(), day1=DAY1.isoformat())
    json.dump(bundle, open(os.path.join(ROOT, "data", "pet_bundle.json"), "w"), separators=(",", ":"))      # for the site: no icons
    blob = json.dumps(dict(model=model, pets=rows, regions=regions(), icons=icons(rows), econ=econ(), avail=avail(), day1=DAY1.isoformat()), separators=(",", ":")).replace("</", "<\\/")
    read = lambda p: open(os.path.join(ROOT, *p.split("/")), encoding="utf-8").read()
    html = read("web/pet/index.html")
    for mark, text in (("/*STYLE*/", read("web/style.css") + read("web/pet/pet.css")), ("/*APP*/", read("web/pet/plan.js") + "\n" + read("web/pet/pet.js")), ("/*DATA*/", blob)):
        assert html.count(mark) == 1, mark
        html = html.replace(mark, text)
    path = os.path.join(ROOT, "notes", "pet_app.html")
    open(path, "w", encoding="utf-8").write(html)
    print("wrote", path, round(os.path.getsize(path) / 1e3), "kB")


if __name__ == "__main__":
    main()
