"""Write the wiki export from data\\sxs.db into data\\wiki\\: relics, and an index of every item. Plan: notes\\wiki_plan.md.

  python scripts\\wiki_export.py
  python scripts\\wiki_export.py --db <old sxs.db> --out <folder>     an older version, to compare with wiki_diff.py

public\\  only what data\\wiki_visibility.csv allows (game, play, rough); the only input a site may read
private\\ everything, for our own checks
report.md counts, what was left out and why, broken links
"""
import argparse, csv, datetime, json, os, re, shutil, sqlite3, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "sxs.db")
OUT = os.path.join(ROOT, "data", "wiki")
SCHEMA = 3
PUBLIC = {"game", "play", "rough"}
NAMES = os.path.join(ROOT, "data", "entities", "region_names.json")
VERSION = os.path.join(ROOT, "data", "update_pull", "current_version.txt")


def register():
    with open(os.path.join(ROOT, "data", "wiki_visibility.csv"), encoding="utf-8-sig", newline="") as f:
        return {(r["table"], r["field"]): r["basis"] for r in csv.DictReader(f)}


def quality_names():
    with open(os.path.join(ROOT, "data", "game_names.csv"), encoding="utf-8-sig", newline="") as f:
        return {r["file_name"]: r["game_name"] for r in csv.DictReader(f) if r["group"] == "quality"}


# the game's text by key (from the APK); the one text file public_build.py freezes with a release
TEXT = os.path.join(ROOT, "data", "text", "resolved_keys.json")


def game_text():
    """text(key) -> the English the game prints for that key, tags removed, or None."""
    with open(TEXT, encoding="utf-8") as f:
        keys = json.load(f)["keys"]

    def text(key):
        t = (keys.get(key) or {}).get("5eaa2fd3")
        t = " ".join(re.sub(r"<[^>]*>", "", t).split()) if t else None
        return None if not t or t.startswith("DNT") else t
    return text


def why_out(name_en, name_zh):
    """Why a named row stays out of the public files, or None."""
    if name_en == "DNT" or "废弃" in (name_zh or ""):
        return "dead row"
    if "测试" in (name_zh or ""):
        return "test row"
    return None


# item type -> kind shown in search. Types not listed are "other".
KINDS = {"Money": "currency", "ActivityMoney": "currency", "Score": "currency", "Chest": "chest",
         "CookingMaterial": "material", "MonsterProduct": "material", "Material": "material", "StrengthenMat": "material",
         "MopUpMaterial": "material", "PetAbilityFood": "material", "CommonTreasureMaterial": "material",
         "LegionHangUpMaterial": "material", "Cooking": "dish", "CookingFormula": "recipe", "Pet": "pet",
         "PetPiece": "pet_shard", "ActiveSkill": "skill", "PassiveSkill": "skill", "PropActiveSkill": "skill",
         "PropPassiveSkill": "skill", "ActiveSkillPiece": "skill_shard", "PassiveSkillPiece": "skill_shard",
         "Gem": "gem", "CommonEquipPiece": "gear_shard", "Sword": "gear", "Wand": "gear", "Helmet": "gear",
         "Clothes": "gear", "Boot": "gear", "Shield": "gear", "Glove": "gear", "Book": "gear", "Ball": "gear"}
NOT_ITEMS = {"RandomReward", "MonsterActiveSkill", "MonsterPassiveSkill", "EntitySkill"}

# ledger table -> what the wiki calls that source or use. Pool rows and a relic's own rows are not sources.
# Payment tables are left out on purpose.
WAYS = {"TbShopGoodsInfo": "shop", "TbChestInfo": "chest", "TbTaskInfo": "quest or commission",
        "TbItemInfo": "recycling", "TbItemMergeInfo": "merging", "TbEquipPieceMergeInfo": "gear merging",
        "TbTreasureGachaInfo": "island prayer", "TbMapRegionInfo": "region", "TbCookingInfo": "cooking",
        "TbMonsterRewardInfo": "monsters", "TbDailyDungeonMapGroupInfo": "daily dungeon",
        "TbNpcAdventureTravelInfo": "companion travel", "TbDemonKingTopInfo": "Demon King ranking"}
SKIP = {"TbRandomRewardInfo", "TbRewardRuleInfo", "TbTreasureInfo"}
EFFECT_LEVELS = (1, 25)


def effects(entities):
    """Relic effect text and set bonuses, from the relic page's own code (reads data\\sxs.db and the level curves)."""
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import tier_page as tp
    tp.special_relics()                                         # fills the English stat names
    for key, e in entities.items():
        if e["kind"] != "relic":
            continue
        text = {str(level): tp.describe(int(key[5:]), level) for level in EFFECT_LEVELS}
        text = {level: t for level, t in text.items() if t and "?" not in t}
        if text:
            e["effect"] = text
    for s in tp.load_sets():
        e = entities.get("item:%d" % s["id"])
        if e:
            e["bonus"] = [{"need": need, "stats": {tp.tl.NAMES.get(p, p).strip(): round(v, 4) for p, v in step.items()}}
                          for need, step in zip(("all pieces", "all at three stars", "all at max stars"), s["steps"])
                          if step]


def build(db, with_effects):
    con = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(db).replace("\\", "/"), uri=True)
    reg, quality, text = register(), quality_names(), game_text()
    items = {r[0]: r[1:] for r in con.execute("select ClassId,Name_en,Name,Quality from TbItemInfo")}

    def shown(table, field):
        return reg.get((table, field)) in PUBLIC

    entities, edges, excluded = {}, [], {}

    def add(key, kind, name_key, fallback=None, reason=None, **fields):
        """An entry is published only if the game has text for its name; ours is kept for the private side."""
        name = text(name_key)
        if not name:
            reason, name_key = reason or "no game text", None
        entities[key] = dict(key=key, kind=kind, name=name or fallback or None, text_key=name_key, **fields)
        if reason:
            excluded[key] = reason

    def add_item(iid, kind, **fields):
        key = "item:%d" % iid
        if key not in entities:
            if iid not in items:
                return key                      # no such item: reported as a broken link
            en, zh, q = items[iid]
            for field, suffix in (("desc", "desc"), ("use", "func_desc")):
                t = text("item_%d_%s" % (iid, suffix))
                if t and "{" not in t:                  # templates need numbers filled in: not done here
                    fields[field] = t
            add(key, kind, "item_%d_name" % iid, en, why_out(en, zh), quality=quality.get(q, q),
                icon=os.path.exists(os.path.join(ROOT, "data", "icons", "relics", "%d.png" % iid)), **fields)
        return key

    def add_island(map_id):
        add("map:%d" % map_id, "island", "Mainland_%d" % map_id)

    def add_region(map_id, region):
        key = "region:%d/%d" % (map_id, region)
        add(key, "region", "region_%d_%d" % (map_id, region), island="map:%d" % map_id)
        add_island(map_id)
        return key

    def edge(source, rel, target, table, field):
        edges.append(dict(**{"from": source}, rel=rel, to=target, via="%s.%s" % (table, field),
                          basis=reg.get((table, field), "unsure")))

    stars = shown("TbTreasureInfo", "StarMax")
    for cid, piece, star_max in con.execute("select ClassId,TreasurePieceId,StarMax from TbTreasureInfo order by ClassId"):
        relic = add_item(cid, "relic", **({"star_max": star_max} if stars else {}))
        if piece:
            edge(add_item(piece, "relic_shard"), "unlocks", relic, "TbTreasureInfo", "TreasurePieceId")

    for sid, members in con.execute("select ClassId,Treasures from TbTreasureSuitInfo order by ClassId"):
        relic_set = add_item(sid, "relic_set")
        for m in json.loads(members or "[]"):
            edge("item:%d" % m, "member_of", relic_set, "TbTreasureSuitInfo", "Treasures")

    for map_id, pool in con.execute("select MapClassId,ChestGachaItems from TbTreasureGachaInfo order by ChestGachaId"):
        add_island(map_id)
        for iid in json.loads(pool or "[]"):
            edge("item:%d" % iid, "in_prayer_pool", "map:%d" % map_id, "TbTreasureGachaInfo", "ChestGachaItems")

    for map_id, region, drops in con.execute("select ClassId,Region,DropItems from TbMapRegionInfo order by ClassId,Region"):
        for iid in json.loads(drops or "[]"):
            key = "item:%d" % iid
            if entities.get(key, {}).get("kind") == "relic":
                edge(key, "drops_in", add_region(map_id, region), "TbMapRegionInfo", "DropItems")

    # Relics with a source this slice does not export yet: a page must not say they have none.
    others = {r[0] for r in con.execute(
        "select distinct item_id from item_flows where role in ('reward','drop','shop_good') and source_table not in "
        "('TbTreasureInfo','TbTreasureGachaInfo','TbMapRegionInfo','TbRandomRewardInfo','TbRewardRuleInfo')")}
    for e in entities.values():
        if e["kind"] == "relic":
            e["other_sources"] = int(e["key"][5:]) in others

    # Every other holdable item, for search.
    types = dict(con.execute("select ClassId,ItemType from TbItemInfo"))
    for iid in sorted(items):
        if types[iid] not in NOT_ITEMS:
            add_item(iid, KINDS.get(types[iid], "other"))

    ways, uses = {}, {}
    for iid, table, role in con.execute("select distinct item_id,source_table,role from item_flows"):
        if table in SKIP:
            continue
        if role in ("reward", "drop", "shop_good"):
            ways.setdefault(iid, set()).add(WAYS.get(table, "other"))
        elif role in ("cost", "shop_price"):
            uses.setdefault(iid, set()).add(WAYS.get(table, "other"))
    for key, e in entities.items():
        if key.startswith("item:"):
            iid = int(key[5:])
            e["sources"], e["used_in"] = sorted(ways.get(iid, ())), sorted(uses.get(iid, ()))

    for chest, iid, note in con.execute("select row_id,item_id,note from item_flows where source_table='TbChestInfo' "
                                        "and role='reward' order by 1,2"):
        if types.get(iid) in NOT_ITEMS:                 # a chest that rolls a pool: the pool is not a thing to hold
            continue
        field = (note or "").split(" ")[0]
        edge("item:%d" % iid, "in_chest", "item:%s" % chest, "TbChestInfo", field)

    for iid, currency, count, price in con.execute("select distinct ItemId,Currency,Count,OriginalPrice from TbShopGoodsInfo"):
        if currency and types.get(iid) not in NOT_ITEMS:
            edge("item:%d" % iid, "sold_for", "item:%d" % currency, "TbShopGoodsInfo", "Currency")
            if shown("TbShopGoodsInfo", "OriginalPrice"):
                edges[-1].update(qty=count, price=price)

    for row in con.execute("select ProductId,Count,Material1,Count1,Material2,Count2,Material3,Count3,Material4,Count4,"
                           "Material5,Count5 from TbItemMergeInfo order by ProductId"):
        for material, need in zip(row[2::2], row[3::2]):
            if material:
                edge("item:%d" % material, "merges_into", "item:%d" % row[0], "TbItemMergeInfo", "Material1")
                edges[-1].update(qty=need)

    if with_effects:
        effects(entities)

    edges = list({(e["from"], e["rel"], e["to"], e.get("price"), e.get("qty")): e for e in edges}.values())
    edges.sort(key=lambda e: (e["rel"], e["from"], e["to"], e.get("price") or 0, e.get("qty") or 0))
    return entities, edges, excluded


def write(out, folder, name, data):
    path = os.path.join(out, folder)
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, name), "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DB)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--version", help="game version of --db")
    a = ap.parse_args()
    current = os.path.abspath(a.db) == os.path.abspath(DB)
    assert current or (a.version and os.path.abspath(a.out) != os.path.abspath(OUT)), "an old --db needs --version and --out"
    entities, edges, excluded = build(a.db, current)        # effect text is only read for the current database
    version = a.version
    if not version:
        with open(VERSION, encoding="utf-8") as f:
            version = f.read().strip()
    meta = dict(game_version=version, built=datetime.datetime.now().isoformat(timespec="seconds"),
                schema=SCHEMA, curves="level_props.csv of 2026-12-15")
    broken = [e for e in edges if e["from"] not in entities or e["to"] not in entities]
    public = {k: v for k, v in entities.items() if k not in excluded}
    public_edges = [e for e in edges if e["from"] in public and e["to"] in public and e["basis"] in PUBLIC]
    import release_gate                             # public files only from the released data: scripts\\public_build.py
    targets = [("private", entities, edges)]
    if release_gate.is_public_tree():
        targets.insert(0, ("public", public, public_edges))
    for folder, ents, links in targets:
        write(a.out, folder, "meta.json", meta)
        write(a.out, folder, "entities.json", [ents[k] for k in sorted(ents)])
        write(a.out, folder, "edges.json", links)
    write(a.out, "private", "excluded.json", [dict(key=k, reason=excluded[k]) for k in sorted(excluded)])

    def count(seq, field):
        out = {}
        for x in seq:
            out[x[field]] = out.get(x[field], 0) + 1
        return out

    all_n, pub_n = count(entities.values(), "kind"), count(public.values(), "kind")
    all_e, pub_e = count(edges, "rel"), count(public_edges, "rel")
    lines = ["# Wiki export report", "", "Game version %s, built %s." % (version, meta["built"]), "",
             "| Entity | All | Public |", "|---|---|---|"]
    lines += ["| %s | %d | %d |" % (k, all_n[k], pub_n.get(k, 0)) for k in sorted(all_n)]
    lines += ["", "| Link | All | Public |", "|---|---|---|"]
    lines += ["| %s | %d | %d |" % (k, all_e[k], pub_e.get(k, 0)) for k in sorted(all_e)]
    lines += ["", "Left out of public: " + (", ".join("%s %d" % kv for kv in sorted(
        count([dict(r=r) for r in excluded.values()], "r").items())) or "nothing")]
    relics = [k for k, v in public.items() if v["kind"] == "relic"]
    in_set = {e["from"] for e in public_edges if e["rel"] == "member_of"}
    sourced = {e["from"] for e in public_edges if e["rel"] in ("in_prayer_pool", "drops_in")}
    sourced |= {e["to"] for e in public_edges if e["rel"] == "unlocks" and e["from"] in sourced}
    rest = [k for k in relics if k not in sourced]
    lines += ["", "## Public relics (%d)" % len(relics),
              "- in no set: %d" % sum(k not in in_set for k in relics),
              "- with a prayer pool or region drop: %d" % (len(relics) - len(rest)),
              "- only chest, shop or other sources: %d" % sum(public[k]["other_sources"] for k in rest),
              "- no known source: %d" % sum(not public[k]["other_sources"] for k in rest),
              "- no icon: %d" % sum(not public[k]["icon"] for k in relics),
              "- no effect text: %d" % sum("effect" not in public[k] for k in relics),
              "- effect numbers use level curves dated 2026-12-15, older than this game version (not checked)",
              "", "## Items with no source in the ledger (public)"]
    nothing = [dict(kind=v["kind"]) for v in public.values() if v.get("sources") == [] and v["kind"] != "relic_set"]
    total = count(public.values(), "kind")
    lines += ["- %s: %d of %d" % (k, n, total[k]) for k, n in sorted(count(nothing, "kind").items())]
    lines += [
              "", "## Broken links (%d)" % len(broken)]
    lines += ["- %s %s %s" % (e["from"], e["rel"], e["to"]) for e in broken[:20]]
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))

    assert not broken, "broken links"
    assert all(e["from"] in public and e["to"] in public for e in public_edges)
    assert not any(why in ("dead row", "test row") for k, why in excluded.items() if k in public)
    if current and os.path.abspath(a.out) == os.path.abspath(OUT):          # one copy per game version, for wiki_diff.py
        keep = os.path.join(OUT, "versions", version)
        for folder, _, _ in targets:
            shutil.copytree(os.path.join(OUT, folder), os.path.join(keep, folder), dirs_exist_ok=True)


if __name__ == "__main__":
    main()
