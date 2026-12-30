r"""Saved capture -> planner profile file (the site's "sxs-profile" format). Reads a file only.

  python scripts\capture_profile.py --phone                 fetch the phone's newest capture
  python scripts\capture_profile.py captures\file.pcap      -> captures\file_profile.json

The capture must have been running when the game started (that is when it sends your data).
Filled: name, level, rank, class, relics with stars, worn gear, backpack,
skills, class badges, partners, pets. Not filled: stat-screen numbers (the game works them out itself,
they are not sent). The output holds no account ids or login data.
"""
import argparse, collections, json, os, re, sqlite3, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import map_scan as M
import sxs_decode as D
import sxs_stream as S


def catalogue():
    """The ids the site's profile page knows (items, skills, charms, partners, pets)."""
    data = os.path.join(ROOT, "site", "public", "data")
    with open(os.path.join(data, "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    with open(os.path.join(data, os.path.basename(manifest["profile"])), encoding="utf-8") as f:
        return json.load(f)


def login(path):
    """msgtype name -> decoded bodies, for the messages sent at game start."""
    D.SC = D.Schema()
    _, mt = S.load_names()
    out, failed = collections.defaultdict(list), []
    for _, m, body in D.stamped(*D.timed_records(path)["down"]):
        name = mt.get(m, "")
        if name in ("PLAYER_CONNECT", "PLAYER_CONNECT_ITEMS", "PLAYER_CONNECT_TRADE_DATAS"):
            try:
                out[name].append(D.decode_record(body)[1])
            except D.Fail as e:
                failed.append("%s: %s" % (name, str(e)[-200:]))
    if failed:
        sys.exit("could not read the game-start data (newer game version?)\n" + "\n".join(failed))
    if not out["PLAYER_CONNECT"] or not out["PLAYER_CONNECT_ITEMS"]:
        sys.exit("no game-start data in this capture: start the capture BEFORE opening the game")
    return out


def params(item, kind):
    for _, value in item.get("ParamDict") or []:
        if value and value[0] == kind:
            return value[1]
    return None


def build(msgs, enums):
    connect = msgs["PLAYER_CONNECT"][-1]
    me, lists = connect["PlayerData"], connect["PlayerDatas"]
    items = [x for body in msgs["PLAYER_CONNECT_ITEMS"] for x in body["Items"]]
    cat = catalogue()
    db = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
    types = dict(db.execute("select id, type from items"))

    inventory, relics, skills, charms = collections.Counter(), {}, {}, {}
    for item in items:
        iid = item["Id"]
        relic, skill = params(item, "ItemParamTreasure"), params(item, "ItemParamSkill")
        if types.get(iid) == "Treasure":
            relics[str(iid)] = max(0, min(6, relic["Star"] if relic else 0))
        elif skill and str(iid) in cat["charms"]:
            charms[str(iid)] = {"level": skill["Level"]}
            skills[str(iid)] = {"rank": skill["Rank"], "level": skill["Level"]}
        elif skill:
            skills[str(iid)] = {"rank": skill["Rank"], "level": skill["Level"]}
        elif item["Count"] > 0:
            inventory[str(iid)] += item["Count"]

    by_slot = {x["ItemIndex"]: x["Id"] for x in items}
    gear = [{"item": by_slot[g["ItemIndex"]], "level": g["UpgradeLevel"]}
            for _, g in sorted(lists.get("PlayerEquipDict") or []) if g["ItemIndex"] in by_slot]
    partners = {str(n["NpcClassId"]): n["FriendShipLevel"] for _, n in lists.get("PlayerNpcDict") or []
                if str(n["NpcClassId"]) in cat["companions"]}
    pets = {}
    for _, p in lists.get("PlayerPetDataDict") or []:
        if str(p["ClassId"]) in cat["pets"]:
            pets[str(p["ClassId"])] = {"level": max(p["Level"], pets.get(str(p["ClassId"]), {}).get("level", 0))}

    return {"format": "sxs-profile", "version": 1, "name": me["Name"],
            "character": {"level": me["Level"], "rank": enums["SubRank"][me["SubRank"]],
                          "cls": enums["Profession"][me["ProfessionData"]["CurProfession"]]},
            "stats": {}, "relics": relics, "gear": gear, "inventory": dict(inventory), "skills": skills,
            "charms": charms, "companions": partners, "pets": pets, "progress": {}, "context": {}}


def enum_names(name):
    """Members of a C# enum from the newest decompiled code, in order."""
    import glob
    dirs = sorted(glob.glob(os.path.join(ROOT, "data", "update_pull", "[0-9]*_*", "src")), key=os.path.getmtime)[-1:]
    dirs.append(os.path.join(ROOT, "decompiled", "src_Console"))
    for d in dirs:
        for f in glob.glob(os.path.join(d, "**", name + ".cs"), recursive=True):
            with open(f, encoding="utf8", errors="ignore") as fh:
                m = re.search(r"enum %s\b[^{]*\{(.*?)\}" % name, fh.read(), re.S)
            if m:
                return [x.split("=")[0].strip() for x in m.group(1).split(",") if x.strip()]
    sys.exit("enum %s not found in the decompiled code" % name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pcap", nargs="?")
    ap.add_argument("--phone", action="store_true", help="fetch the newest capture from the phone")
    a = ap.parse_args()
    if a.phone:
        a.pcap = M.fetch()
    if not a.pcap:
        ap.error("give a capture file or --phone")
    profile = build(login(a.pcap), {n: enum_names(n) for n in ("SubRank", "Profession")})
    out = os.path.splitext(a.pcap)[0] + "_profile.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)
    c = profile["character"]
    print("level %s %s %s" % (c["level"], c["rank"], c["cls"]))
    print(", ".join("%d %s" % (len(profile[k]), label) for k, label in
                    (("relics", "relics"), ("gear", "worn gear"), ("inventory", "backpack items"), ("skills", "skills"),
                     ("charms", "badges"), ("companions", "partners"), ("pets", "pets"))))
    print("profile: " + out)


if __name__ == "__main__":
    main()
