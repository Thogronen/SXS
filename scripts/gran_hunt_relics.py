"""When can a relic (treasure) be obtained from the Grand Treasure Hunt?  Writes data/gran_hunt_relic_schedule.csv.

For every activity: the Level-5 chest (or direct relic) and the relics it can give (TbChestInfo.OptionalRewards,
pick one). Per relic: activities that offer it, first activity, number of offers, chest names.
Copy economics (T): a duplicate of an owned Gold relic converts to 60 shards (TbItemInfo AgioItemId/AgioAmount);
star steps cost TbTreasureUpgradeInfo pieces.  Hunt price of one chest/relic: 1,200 energy.
    python scripts/gran_hunt_relics.py            # writes CSV and prints a summary
    python scripts/gran_hunt_relics.py when 61012 # activities offering a relic id
"""
import csv, json, os, sqlite3, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gran_hunt import ROOT, activity_goods, schedule

con = sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
name = dict(con.execute("select ClassId, Name_en from TbItemInfo where ItemType='Treasure'"))
qual = dict(con.execute("select ClassId, Quality from TbItemInfo where ItemType='Treasure'"))
agio = {r[0]: (r[1], r[2]) for r in con.execute("select ClassId, AgioItemId, AgioAmount from TbItemInfo where ItemType='Treasure'")}
chest_opts = {r[0]: json.loads(r[1]) for r in con.execute("select ClassId, OptionalRewards from TbChestInfo where OptionalRewards is not null and OptionalRewards!=''")}


def offers():
    out = {}
    for (a,) in con.execute("select ActivityId from TbActivePayInfo order by 1"):
        for lv, gid, item, nm, cnt, price in activity_goods(con, a):
            if lv != 5 or item in (118, 304):
                continue
            if item in chest_opts and any(int(k) in name for k in chest_opts[item]):
                out.setdefault(a, []).append((nm, item, [int(k) for k in chest_opts[item]], price))
            elif item in name:
                out.setdefault(a, []).append((nm, item, [item], price))
    return out


def main():
    off = offers()
    per = {}
    for a, lst in off.items():
        for nm, item, relics, price in lst:
            for r in relics:
                d = per.setdefault(r, {"acts": [], "chests": set()})
                d["acts"].append(a)
                d["chests"].add(nm)
    path = os.path.join(ROOT, "data", "gran_hunt_relic_schedule.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["relic_id", "relic", "quality", "dup_to_shards", "first_activity", "first_server_day", "n_activities", "n_scheduled", "activities", "offered_by"])
        sch = schedule(con)
        for r, d in sorted(per.items(), key=lambda x: (x[1]["acts"][0], x[0])):
            w.writerow([r, name.get(r), qual.get(r), "%s x%s" % agio.get(r, ("", "")), d["acts"][0], (sch.get(d["acts"][0]) or ("",))[0], len(d["acts"]), sum(1 for x in d["acts"] if x in sch),
                        " ".join(map(str, d["acts"])), "; ".join(sorted(d["chests"]))])
    w2 = os.path.join(ROOT, "data", "gran_hunt_chests_by_activity.csv")
    with open(w2, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["activity", "server_day_start", "chest", "energy", "n_relics", "relics"])
        for a, lst in sorted(off.items()):
            for nm, item, relics, price in lst:
                w.writerow([a, (schedule(con).get(a) or ('',))[0], nm, price, len(relics), "; ".join(name.get(r, str(r)) for r in relics)])
    return per, off


if __name__ == "__main__":
    per, off = main()
    if len(sys.argv) > 2 and sys.argv[1] == "when":
        r = int(sys.argv[2]); print(name.get(r), per.get(r, {}).get("acts"))
    else:
        print("relics offered:", len(per), "activities with a relic offer:", len(off))
