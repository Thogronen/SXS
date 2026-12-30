"""Export per-map Destiny Fruit relic-seal drop tables for the map UI.
Reads only data/sxs.db (read-only URI) and sim_port/data/planner_model.json.
Writes data/map_relic_drops.json.
"""
import json, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from year_calc.tables import M

DB_PATH = ROOT / "data" / "sxs.db"
OUT_PATH = ROOT / "data" / "map_relic_drops.json"


def main():
    db = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        tok = db.execute("SELECT ExploreGroups, ExploreWeights FROM TbExploreTokenGroupInfo WHERE ItemId=0").fetchone()
        eg_ids = json.loads(tok["ExploreGroups"])
        eg_wts = json.loads(tok["ExploreWeights"])
        eegs = {
            r["GroupId"]: (json.loads(r["EntityGroups"]), json.loads(r["Weights"]))
            for r in db.execute("SELECT GroupId, EntityGroups, Weights FROM TbExploreEntityGroupInfo")
        }
        megs = {
            r["Id"]: dict(r)
            for r in db.execute("SELECT Id, FilterCondition, ExtraDataInfos FROM TbMapEntityGroupInfo")
        }
        rand_rows = {
            r["Id"]: dict(r)
            for r in db.execute("SELECT Id, Quality, RandomItemRangeSelector FROM TbRandomRewardInfo WHERE Id IN (SELECT DISTINCT Id FROM TbRandomRewardInfo WHERE Quality IN ('Blue','Purple','Orange'))")
        }
    finally:
        db.close()

    # Active (non-event) groups sum to 10,000 exact
    active = []
    for gid, gw in zip(eg_ids, eg_wts):
        e_list, _ = eegs.get(gid, ([], []))
        if e_list and not all("ActivityType" in (megs.get(mgid, {}).get("FilterCondition") or "") for mgid in e_list):
            active.append((gid, float(gw)))
    tot = sum(w for _, w in active) or 1.0

    # Exact probability per MapEntityGroupId for relic seals (1100, 1101, 1102, 1110)
    seal_probs = {}
    for gid, gw in active:
        p_grp = gw / tot
        e_list, w_list = eegs[gid]
        w_tot = float(sum(w_list)) or 1.0
        for mgid, mw in zip(e_list, w_list):
            if mgid in (1100, 1101, 1102, 1110):
                seal_probs[mgid] = seal_probs.get(mgid, 0.0) + p_grp * (float(mw) / w_tot)

    # Join with planner_model.json["destiny_fruit"]["relic_pools"]
    relic_pools = M.get("destiny_fruit", {}).get("relic_pools", {})
    out_maps = {}
    for mp_str in sorted(relic_pools.keys(), key=int):
        drops = []
        for mgid, rand_id in relic_pools[mp_str]:
            rr = rand_rows.get(int(rand_id)) or {}
            sel = json.loads(rr["RandomItemRangeSelector"]) if rr.get("RandomItemRangeSelector") else {}
            drops.append({
                "map_entity_group": int(mgid),
                "random_reward_id": int(rand_id),
                "quality": rr.get("Quality") or sel.get("Quality"),
                "default_gacha_ids": sel.get("DefaultGachaIds", []),
                "chance_per_throw": round(seal_probs.get(int(mgid), 0.0), 6),
            })
        out_maps[mp_str] = {
            "map_id": int(mp_str),
            "total_relic_chance_per_throw": round(sum(d["chance_per_throw"] for d in drops), 6),
            "drops": drops,
        }

    payload = {
        "source": "TbExploreTokenGroupInfo / TbExploreEntityGroupInfo / TbMapEntityGroupInfo / TbRandomRewardInfo",
        "base_weight_total": int(tot),
        "event_groups_excluded": [gid for gid, _ in zip(eg_ids, eg_wts) if gid not in {a[0] for a in active}],
        "seal_chances_per_throw": {str(k): round(v, 6) for k, v in sorted(seal_probs.items())},
        "total_seal_chance_per_throw": round(sum(seal_probs.values()), 6),
        "maps": out_maps,
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"wrote {OUT_PATH} ({len(out_maps)} maps, total relic seal chance {payload['total_seal_chance_per_throw']:.5%}/throw)")


if __name__ == "__main__":
    main()
