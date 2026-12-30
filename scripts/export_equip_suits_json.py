"""Export all Equipment Suits directly from data/sxs.db to sim_port/data/equip_suits.json and decoded_equip_suits.

Reads:
  - data/sxs.db (TbEquipSuitInfo, TbEquipAttributeInfo, TbEquipAttributesPropsInfo,
    TbEquipAttributesPassiveSkillInfo, TbEquipInfo, TbItemInfo)
Writes:
  - sim_port/data/equip_suits.json
  - decoded_equip_suits in data/sxs.db
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
OUT_JSON = ROOT / "sim_port" / "data" / "equip_suits.json"

PROP_NAMES = {
    "BaseAttackPercent": "Base ATK%",
    "BaseDefencePercent": "Base DEF%",
    "BaseMaxHpPercent": "Base HP%",
    "BaseSpeedPercent": "Base SPD%",
    "CritRatePercent": "Crit Rate%",
    "CritPowerPercent": "Crit DMG%",
    "BlockPercent": "Block%",
    "BlockAvoidPercent": "Block Pen%",
    "CritAvoidPercent": "Crit Resist%",
    "DmgAddPercent": "DMG+",
    "DmgReducePercent": "DMG-",
    "EffectHitPercent": "Effect Hit%",
    "EffectDodgePercent": "Effect Resist%",
    "FinalCharacterDamageScale": "Char DMG Scale",
    "FinalSummonDamageScale": "Summon DMG Scale",
    "FinalCureScale": "Heal Scale",
    "FinalShieldScale": "Shield Scale",
    "StatusDmgAddPer": "Status DMG+",
    "StatusDmgReducePer": "Status DMG-",
}


def fmt_bp(val: float) -> str:
    pct = val / 100.0
    s = f"{pct:.2f}".rstrip("0").rstrip(".")
    return f"+{s}%" if val >= 0 else f"{s}%"


def fmt_props(props_list: list[dict]) -> str:
    parts = []
    for d in props_list:
        if isinstance(d, dict):
            for k, v in d.items():
                if isinstance(v, (int, float)):
                    parts.append(f"{PROP_NAMES.get(k, k)} {fmt_bp(v)}")
    return ", ".join(parts)


def main() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        attr_types = dict(conn.execute("SELECT Id, Type FROM TbEquipAttributeInfo").fetchall())
        props_map = {
            rid: json.loads(p or "[]")
            for rid, p in conn.execute("SELECT Id, Props FROM TbEquipAttributesPropsInfo").fetchall()
        }
        pass_map = dict(
            conn.execute("SELECT Id, SkillId FROM TbEquipAttributesPassiveSkillInfo").fetchall()
        )
        items = {
            cid: name_en or ""
            for cid, name_en in conn.execute("SELECT ClassId, Name_en FROM TbItemInfo").fetchall()
        }

        suit_ranks: dict[int, set[str]] = {}
        for suit_json, limit_rank in conn.execute(
            "SELECT e.SuitId, i.LimitRank FROM TbEquipInfo e "
            "JOIN TbItemInfo i ON i.ClassId = e.ClassId "
            "WHERE e.SuitId IS NOT NULL AND e.SuitId != '' AND e.SuitId != '{}'"
        ):
            try:
                sd = json.loads(suit_json)
            except Exception:
                continue
            if isinstance(sd, dict):
                for sid_str in sd:
                    suit_ranks.setdefault(int(sid_str), set()).add(limit_rank or "None")

        def scaled(aid: int) -> dict[str, float]:
            out: dict[str, float] = {}
            for d in props_map.get(aid, []):
                if isinstance(d, dict):
                    for k, v in d.items():
                        out[k] = out.get(k, 0.0) + v / 10000.0
            return out

        def desc(aid: int) -> str:
            if not aid:
                return ""
            if aid in props_map and props_map[aid]:
                return fmt_props(props_map[aid])
            sid = pass_map.get(aid, 0)
            if sid:
                sname = items.get(sid, "")
                return f"{sname} ({sid})" if sname else f"Skill {sid}"
            return ""

        suits = []
        for suit_id, name_zh, name_en, suit_attrs_json in conn.execute(
            "SELECT SuitId, SuitName, SuitName_en, SuitAttributes FROM TbEquipSuitInfo ORDER BY SuitId"
        ):
            sa = json.loads(suit_attrs_json) if suit_attrs_json else {}
            a2 = int(sa.get("2") or 0)
            a4 = int(sa.get("4") or 0)
            ranks = ", ".join(sorted(suit_ranks.get(int(suit_id), set()))) or "—"
            suits.append(
                {
                    "suit_id": int(suit_id),
                    "name": name_en or name_zh or f"Suit {suit_id}",
                    "ranks": ranks,
                    "attr2_id": a2,
                    "type2": attr_types.get(a2, ""),
                    "bonus2_desc": desc(a2),
                    "stats2": scaled(a2),
                    "attr4_id": a4,
                    "type4": attr_types.get(a4, ""),
                    "bonus4_desc": desc(a4),
                    "stats4": scaled(a4),
                    "passive4_skill_id": pass_map.get(a4, 0),
                }
            )

        OUT_JSON.write_text(json.dumps(suits, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        conn.execute("DROP TABLE IF EXISTS decoded_equip_suits")
        conn.execute(
            "CREATE TABLE decoded_equip_suits ("
            "suit_id INT PRIMARY KEY, name TEXT, ranks TEXT, "
            "attr2_id INT, stats2 TEXT, attr4_id INT, type4 TEXT, "
            "stats4 TEXT, passive4_skill_id INT, bonus2_desc TEXT, bonus4_desc TEXT)"
        )
        conn.executemany(
            "INSERT INTO decoded_equip_suits VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    s["suit_id"],
                    s["name"],
                    s["ranks"],
                    s["attr2_id"],
                    json.dumps(s["stats2"]),
                    s["attr4_id"],
                    s["type4"],
                    json.dumps(s["stats4"]),
                    s["passive4_skill_id"],
                    s["bonus2_desc"],
                    s["bonus4_desc"],
                )
                for s in suits
            ],
        )
        conn.commit()

    print(f"Wrote {OUT_JSON.relative_to(ROOT)} & loaded decoded_equip_suits ({len(suits)} rows)")


if __name__ == "__main__":
    main()
