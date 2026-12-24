"""Export remaining hub tables for the SxS unified site (Opus handoff).

  python scripts/export_hub_tables.py

Exports (read-only on Luban tables -> CSV + decoded_* in data/sxs.db + sim_port/data/hub_tables.json):
  1. crucible_rotation.csv   -> decoded_crucible_rotation  (TbSecretAreaPhaseInfo + TbSecretAreaStyleInfo)
  2. mopup_realms.csv        -> decoded_mopup_realms       (TbMopUpDungeonInfo + TbMopUpMaterialInfo + TbRewardRuleInfo)
  3. market_catalog.csv      -> decoded_market_catalog     (TbTradingPostItemInfo + TbEquipPieceMergeInfo + TbEquipInfo roll weights)
  4. home_furniture.csv      -> decoded_home_furniture     (TbFurnitureInfo + items)
"""
import csv
import json
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
DATA_DIR = os.path.join(ROOT, "data")
OUT_JSON = os.path.join(ROOT, "sim_port", "data", "hub_tables.json")

RANK_ORDER = {
    "Blackiron": 1, "Bronze": 2, "Silver": 3, "Gold": 4,
    "Saint": 5, "Legend": 6, "Angel": 7, "Godtouched1": 8,
}
ERA_NAME = {
    "Blackiron": "Apprentice", "Bronze": "Elite", "Silver": "Expert", "Gold": "Champion",
    "Saint": "Master", "Legend": "Paragon", "Angel": "Saint", "Godtouched1": "Ethereal I",
}


def write_csv_and_db(rw: sqlite3.Connection, csv_name: str, table_name: str, rows: list[dict]):
    if not rows:
        return
    cols = list(rows[0].keys())
    csv_path = os.path.join(DATA_DIR, csv_name)
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    rw.execute(f'DROP TABLE IF EXISTS "{table_name}"')
    col_defs = ", ".join(f'"{c}" TEXT' for c in cols)
    rw.execute(f'CREATE TABLE "{table_name}" ({col_defs})')
    placeholders = ", ".join("?" for _ in cols)
    rw.executemany(
        f'INSERT INTO "{table_name}" VALUES ({placeholders})',
        [tuple("" if r[c] is None else str(r[c]) for c in cols) for r in rows],
    )
    print(f"wrote {csv_name} ({len(rows)} rows) -> {table_name}")


def main():
    ro = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    items = {int(cid): (name, qual) for cid, name, qual in ro.execute("SELECT id, name, quality FROM items")}

    # 1. Crucible of Hieromon Rotation
    styles = {
        k: v for k, v in ro.execute("SELECT SecretAreaStyle, Name_en FROM TbSecretAreaStyleInfo")
    }
    crucible_raw = list(ro.execute(
        "SELECT Phase, Rank, [Index], SecretStyle, OpenDays, ActivityMonsterId, MonsterSubRank, MonsterLevel "
        "FROM TbSecretAreaPhaseInfo"
    ))
    crucible_raw.sort(key=lambda r: (r[0], RANK_ORDER.get(r[1], 99), r[2]))
    crucible_rows = []
    for phase, rank, idx, style, open_days, mon_id, mon_sub, mon_lv in crucible_raw:
        crucible_rows.append({
            "Phase": phase,
            "Rank": rank,
            "Era": ERA_NAME.get(rank, rank),
            "Index": idx,
            "BossKey": style,
            "BossName": styles.get(style, style),
            "OpenDays": open_days,
            "ActivityMonsterId": mon_id,
            "MonsterSubRank": mon_sub,
            "MonsterLevel": mon_lv,
        })

    # 2. Mop-up Realms & Tool Yields
    mats = {
        int(cid): (atk_r, brk_r, dur)
        for cid, atk_r, brk_r, dur in ro.execute(
            "SELECT ClassId, AttackRewardIds, BreakRewardIds, Durability FROM TbMopUpMaterialInfo"
        )
    }
    rules = {}
    for rid, ids_j, wts_j, cnt_j, sub_j in ro.execute(
        "SELECT Id, IdList, WeightList, CountList, SubRankCountId FROM TbRewardRuleInfo WHERE Id BETWEEN 13000 AND 13230"
    ):
        rules[int(rid)] = (
            json.loads(ids_j) if ids_j else [],
            json.loads(wts_j) if wts_j else [],
            json.loads(cnt_j) if cnt_j else [],
            json.loads(sub_j) if sub_j else [],
        )

    mopup_rows = []
    for did, dtype, gen_rule, cost_j in ro.execute(
        "SELECT Id, Type, GenerateMaterialRuleId, CostDict FROM TbMopUpDungeonInfo ORDER BY Id"
    ):
        cost_d = json.loads(cost_j)
        tool_id = int(next(iter(cost_d.keys())))
        tool_name = items.get(tool_id, (str(tool_id), ""))[0]
        m_ids, m_wts, _, _ = rules.get(int(gen_rule), ([], [], [], []))
        tot_w = sum(m_wts) or 1
        for mid, wt in zip(m_ids, m_wts):
            atk_rs, brk_rs, dur = mats.get(int(mid), ("[]", "[]", 0))
            atk_list = json.loads(atk_rs) if atk_rs else []
            brk_list = json.loads(brk_rs) if brk_rs else []
            atk_desc = []
            atk_scaled = False
            for r_id in atk_list:
                r_items, _, r_cnts, r_subs = rules.get(int(r_id), ([], [], [], []))
                for i, (it_id, cnt) in enumerate(zip(r_items, r_cnts)):
                    scaled = bool(r_subs and i < len(r_subs) and r_subs[i] == 6)
                    if scaled:
                        atk_scaled = True
                    iname = items.get(int(it_id), (str(it_id), ""))[0]
                    atk_desc.append(f"{cnt}{'xScale' if scaled else ' flat'} {iname}")
            brk_desc = []
            brk_scaled = False
            for r_id in brk_list:
                r_items, _, r_cnts, r_subs = rules.get(int(r_id), ([], [], [], []))
                for i, (it_id, cnt) in enumerate(zip(r_items, r_cnts)):
                    scaled = bool(r_subs and i < len(r_subs) and r_subs[i] == 6)
                    if scaled:
                        brk_scaled = True
                    iname = items.get(int(it_id), (str(it_id), ""))[0]
                    brk_desc.append(f"{cnt}{'xScale' if scaled else ' flat'} {iname}")
            mopup_rows.append({
                "RealmId": did,
                "RealmType": dtype,
                "ToolId": tool_id,
                "ToolName": tool_name,
                "MineId": mid,
                "MineName": items.get(int(mid), (f"Node {mid}", ""))[0],
                "SpawnPct": round(100.0 * wt / tot_w, 1),
                "Durability": dur,
                "PerHitBase": "; ".join(atk_desc),
                "PerHitSubRankScaled": "Yes" if atk_scaled else "No",
                "OnBreakBase": "; ".join(brk_desc),
                "OnBreakSubRankScaled": "Yes" if brk_scaled else "No",
            })

    # 3. Market Catalog (Trading Post non-obsolete + Gear Roll Weights)
    merge_map = {
        int(mid): (int(cnt), json.loads(eids))
        for mid, cnt, eids in ro.execute("SELECT Id, PieceMergeCount, EquipIdList FROM TbEquipPieceMergeInfo")
    }
    equip_weights = {}
    for cid, wt_j in ro.execute("SELECT ClassId, AttributeTypeWeights FROM TbEquipInfo WHERE AttributeTypeWeights IS NOT NULL"):
        try:
            equip_weights[int(cid)] = json.loads(wt_j)
        except Exception:
            pass

    market_rows = []
    for cid, ttype, buy_m, sell_m, std_p, min_p, max_p, lot, max_list, fixed, days_lim, obsolete in ro.execute(
        "SELECT ClassId, Type, BuyMoneyId, SellMoneyId, StandardPrice, MinPrice, MaxPrice, "
        "TradeFixedCount, SellCountMaxLimit, IsFixedPrice, DaysLimit, IsObsolete "
        "FROM TbTradingPostItemInfo ORDER BY Type, ClassId"
    ):
        if obsolete:
            continue
        iname, qual = items.get(int(cid), (f"Item {cid}", ""))
        merge_info = merge_map.get(int(cid))
        wt = equip_weights.get(merge_info[1][0], {}) if (merge_info and merge_info[1]) else {}
        wt_sum = sum(wt.values()) or 0
        # 20-shard recycle net Dawnium at StandardPrice and MaxPrice (10% tax)
        is_shard = ttype == "CommonEquipPiece" and lot > 0
        rec_std = round((20.0 / lot) * std_p * 0.9, 1) if is_shard else ""
        rec_max = round((20.0 / lot) * max_p * 0.9, 1) if is_shard else ""
        market_rows.append({
            "ItemId": cid,
            "Name": iname,
            "Quality": qual,
            "Section": ttype,
            "BuyerCurrency": "Luminium" if buy_m == 15 else "Dawnium",
            "SellerCurrency": "Dawnium" if sell_m == 2 else str(sell_m),
            "LotSize": lot,
            "StandardPrice": std_p,
            "MinPrice": min_p,
            "MaxPrice": max_p,
            "FixedBand": "Yes" if fixed else "No",
            "DaysLimit": days_lim,
            "MaxPerListing": max_list,
            "Recycle20NetAtStd": rec_std,
            "Recycle20NetAtMax": rec_max,
            "RollNormalPct": round(100.0 * wt.get("Normal", 0) / wt_sum, 2) if wt_sum else "",
            "RollMultiplePct": round(100.0 * wt.get("MultipleProp", 0) / wt_sum, 2) if wt_sum else "",
            "RollSpecialPct": round(100.0 * wt.get("SpecialProp", 0) / wt_sum, 2) if wt_sum else "",
            "RollPassivePct": round(100.0 * wt.get("PassiveSkill", 0) / wt_sum, 2) if wt_sum else "",
        })

    # 4. Home Furniture Unlocks
    furn_rows = []
    for cid, ftype, can_up, cond_j in ro.execute(
        "SELECT ClassId, FurnitureType, CanLevelUp, UnlockCondition FROM TbFurnitureInfo ORDER BY ClassId"
    ):
        iname, _ = items.get(int(cid), (ftype, ""))
        furn_rows.append({
            "ClassId": cid,
            "FurnitureType": ftype,
            "Name": iname,
            "CanLevelUp": "Yes" if can_up else "No",
            "UnlockCondition": cond_j or "",
        })

    ro.close()

    rw = sqlite3.connect(DB_PATH)
    write_csv_and_db(rw, "crucible_rotation.csv", "decoded_crucible_rotation", crucible_rows)
    write_csv_and_db(rw, "mopup_realms.csv", "decoded_mopup_realms", mopup_rows)
    write_csv_and_db(rw, "market_catalog.csv", "decoded_market_catalog", market_rows)
    write_csv_and_db(rw, "home_furniture.csv", "decoded_home_furniture", furn_rows)
    rw.commit()
    rw.close()

    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(
            {
                "schema": 1,
                "auction_duration_hours": 5,
                "auction_refreshes_on_bid": False,
                "crucible_rotation": crucible_rows,
                "mopup_realms": mopup_rows,
                "market_catalog": market_rows,
                "home_furniture": furn_rows,
            },
            f,
            indent=2,
        )
    print(f"wrote {OUT_JSON}")


if __name__ == "__main__":
    main()
