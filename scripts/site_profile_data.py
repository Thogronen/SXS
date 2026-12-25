"""Write site/public/data/profile.json: item, skill, companion, pet lookups for the profile page.
Read-only on the tables.

  python scripts\site_profile_data.py
"""
import csv, json, os, sqlite3, hashlib
import re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "public", "data")
DB = os.path.join(ROOT, "data", "sxs.db")


HAN = re.compile(r"[\u4e00-\u9fff]")


def main():
    import release_gate; release_gate.require_public_tree()
    os.makedirs(OUT, exist_ok=True)
    db = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)

    # Items: id -> {name, quality, icon, type}
    items = {}
    for cid, name, quality, itype in db.execute(
            "select i.id, i.name, i.quality, i.type from items i order by i.id"):
        items[str(cid)] = {"name": name, "quality": quality, "type": itype,
                           "icon": "items/%d.png" % cid}

    # Skills: id -> name + tags (all skill item types)
    skills = {}
    skill_types = ["ActiveSkill", "PassiveSkill", "ActiveSkillPiece", "PassiveSkillPiece",
                   "PropActiveSkill", "PropPassiveSkill"]                 # monster and object skills are internal
    placeholders = ",".join("?" for _ in skill_types)
    for cid, name, tags in db.execute(
            f"select i.ClassId, i.Name_en, s.Tags from TbItemInfo i left join TbSkillInfo s on i.ClassId=s.ClassId "
            f"where i.ItemType in ({placeholders}) order by i.ClassId",
            skill_types):
        skills[str(cid)] = {"name": name, "tags": json.loads(tags) if tags else []}

    # Charms: titles, badges, gifts
    charms = {}
    charm_types = ["HonorTitle", "Badge", "SeasonBadge", "NpcGift"]
    placeholders = ",".join("?" for _ in charm_types)
    for cid, name, icon in db.execute(
            f"select ClassId, Name_en, RawIcon from TbItemInfo where ItemType in ({placeholders}) order by ClassId",
            charm_types):
        charms[str(cid)] = {"name": name, "icon": icon}

    # Companions (partners): id -> name (hardcoded in scripts/companions.py)
    companions = {"8402": {"name": "Akane"}, "8404": {"name": "Chief"},
                  "8406": {"name": "Hermes"}, "8408": {"name": "Qin"},
                  "8409": {"name": "Killian"}, "8421": {"name": "Karlos"}}

    # Pets: ClassId -> {name, icon}
    pets = {}
    for cid, name in db.execute(
            "select ClassId, i.name from TbPetInfo p join items i on i.id=p.ClassId order by p.ClassId"):
        pets[str(cid)] = {"name": name, "icon": "companions/pets/%d.png" % cid}

    # Random rewards: chest/box items that drop a random item from a pool
    random_rewards = {}
    for cid, idlist, itemtypes, itemfilters, elementtypes, rank, quality, minc, maxc in db.execute(
            "select r.Id, r.IdList, r.ItemTypes, r.ItemFilters, r.ElementTypes, r.Rank, r.Quality, r.MinCount, r.MaxCount "
            "from TbRandomRewardInfo r order by r.Id"):
        random_rewards[str(cid)] = {
            "idList": json.loads(idlist or "[]"),
            "itemTypes": json.loads(itemtypes or "[]"),
            "itemFilters": json.loads(itemfilters or "[]"),
            "elementTypes": json.loads(elementtypes or "[]"),
            "rank": rank,
            "quality": quality,
            "minCount": minc,
            "maxCount": maxc,
        }

    # only what has English text is published
    for table in (items, skills, charms, pets):
        for key in [k for k, v in table.items() if not v["name"] or HAN.search(v["name"])]:
            del table[key]
    for pool in random_rewards.values():
        pool["idList"] = [i for i in pool["idList"] if str(i) in items]

    blob = json.dumps(dict(items=items, skills=skills, charms=charms, companions=companions, pets=pets,
                           random_rewards=random_rewards),
                      separators=(",", ":"))
    name = "profile.%s.json" % hashlib.sha256(blob.encode()).hexdigest()[:10]
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(blob)
    manifest_path = os.path.join(OUT, "manifest.json")
    manifest = {}
    if os.path.exists(manifest_path):
        manifest = json.load(open(manifest_path, encoding="utf-8"))
    manifest["profile"] = name
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f)
    print("wrote", name, round(len(blob) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
