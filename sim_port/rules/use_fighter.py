r"""Put a built fighter into the grid engine: a data file and a rules file for that character.

    sxs-builder fighter . captures\X_account.json captures\X_unit.json
    python sim_port\rules\use_fighter.py captures\X_unit.json [--data sim_port\data\sxs_sim.json] [--out captures\fight]

Writes <out>\data.json (the stages of --data, with the player replaced) and <out>\rules_surv.json (extract_rules.py run at the
character's sub rank, skill ranks and slot levels). Both engines read them as they are. Output is private: it is one account.

The unit's stats already hold the equipped Charms' passives, assembled the way the game does (checked against the stats of a
recorded fight, facts AF012; the stat screen leaves them out), so those rows get no `stat` of their own here: the engine would add them a second time. Another set of Charms
needs another unit from the builder, not this file with other names.
"""
import argparse, json, os, sqlite3, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def recommended_power(map_id, region):
    db = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
    index = db.execute("select RecommendCombatRatingIndex from TbGameSettings").fetchone()[0]
    row = db.execute("select CombatRatingLevelValues from TbMapRegionInfo where ClassId=? and Region=?", (map_id, region)).fetchone()
    if not row or not row[0]:
        sys.exit("map %s region %s has no recommended Power" % (map_id, region))
    return json.loads(row[0])[index]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("unit")
    ap.add_argument("--data", default=os.path.join(ROOT, "sim_port", "data", "sxs_sim.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "captures", "fight"))
    ap.add_argument("--region", help="map:region, e.g. 13:13: apply the Power gap against that region's recommended Power to every stage of the data file")
    a = ap.parse_args()
    unit = json.load(open(a.unit, encoding="utf-8"))
    data = json.load(open(a.data, encoding="utf-8"))
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)

    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import battle_sim

    stats = dict(unit["stats"])
    move = int(stats.pop("MoveDist"))
    player = data["player"]
    player.update(level=unit["level"], rank_scale=battle_sim.rank_scale(unit["sub_rank"]), move=move, stats=stats)
    for t in unit["techniques"]:
        data["skills"].setdefault(str(t["id"]), {})["rank"] = t["rank"]
    for c in unit["charms"]:
        player["charm_rank"][str(c["id"])] = c["rank"]
    player["power"] = unit["power"]
    if a.region:
        data["recommended_power"] = recommended_power(*a.region.split(":"))
    data["fighter"] = dict(techniques=[t["id"] for t in unit["techniques"]], charms=[c["id"] for c in unit["charms"]])
    data_path = os.path.join(out, "data.json")
    json.dump(data, open(data_path, "w", encoding="utf-8"), separators=(",", ":"))

    slot = max(t["level"] for t in unit["techniques"])
    env = dict(os.environ, SXS_SLOT=str(slot), SXS_SUBRANK=unit["sub_rank"], SXS_SIM_DATA=data_path, RULES_OUT=out,
               SXS_SLOTS=",".join("%d:%d" % (t["id"], t["level"]) for t in unit["techniques"]))
    env.pop("SXS_RANK", None)
    env.pop("SXS_PET", None)
    if unit.get("pet"):
        env["SXS_PET"] = "%d:%d:%d" % (unit["pet"]["id"], unit["pet"]["level"], unit["pet"]["rank"])
    subprocess.run([sys.executable, os.path.join(HERE, "extract_rules.py")], env=env, check=True, stdout=subprocess.DEVNULL)

    rules_path = os.path.join(out, "rules_surv.json")
    rules = json.load(open(rules_path, encoding="utf-8"))
    for kind, rows, equipped in (("Technique", rules["skills"], unit["techniques"]), ("Charm", rules["charms"], unit["charms"])):
        for e in equipped:
            row = rows.get(str(e["id"]))
            if row is None:
                sys.exit("%s %d has no row in the rules: the engine cannot fight this build" % (kind, e["id"]))
            if row["rank"]["v"] != e["rank"]:
                sys.exit("%s %s came out at rank %s, the character has %s" % (kind, row["name"], row["rank"]["v"], e["rank"]))
            row["slot_level"] = e["level"]
            if kind == "Charm":
                row.pop("stat", None)
    json.dump(rules, open(rules_path, "w", encoding="utf-8"), separators=(",", ":"))
    name = lambda rows, es: ", ".join("%s %d" % (rows[str(e["id"])]["name"], e["rank"]) for e in es)
    print("Techniques (name rank): " + name(rules["skills"], unit["techniques"]))
    print("Charms: " + name(rules["charms"], unit["charms"]))
    pet = rules.get("pet") if unit.get("pet") else None
    print("Fantomon: " + ("%s level %d" % (pet["name"], pet["level"]) if pet else "none with a damage assist in the engine"))
    if unit.get("pet") and not pet:
        rules["pet"] = None
        json.dump(rules, open(rules_path, "w", encoding="utf-8"), separators=(",", ":"))
    print("wrote %s and %s" % (data_path, rules_path))


if __name__ == "__main__":
    main()
