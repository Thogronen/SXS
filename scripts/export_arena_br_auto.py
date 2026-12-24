"""Export Arena, Battle Royale, and Autoplayer configs from data/sxs.db to clean JSON.

Read-only on data/sxs.db. Writes:
  - data/arena_config.json
  - data/battle_royale_config.json
  - data/autoplayer_config.json
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"
OUT_DIR = ROOT / "data"

PROFESSION_EN = {
    "Zhanshi": "Warrior",
    "Fashi": "Mage",
    "Doushi": "Duelist",
    "Huwei": "Knight",
    "Shushi": "Sorcerer",
    "Xianzhe": "Sage",
}


def _parse_json_val(val: Any) -> Any:
    if isinstance(val, str):
        s = val.strip()
        if (s.startswith("{") and s.endswith("}")) or (s.startswith("[") and s.endswith("]")):
            try:
                return json.loads(s)
            except json.JSONDecodeError:
                return val
    return val


def _rows(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    cur = conn.execute(sql, params)
    cols = [d[0] for d in cur.description]
    out: list[dict[str, Any]] = []
    for row in cur.fetchall():
        rec = {}
        for k, v in zip(cols, row):
            rec[k] = _parse_json_val(v)
        out.append(rec)
    return out


def export_arena(conn: sqlite3.Connection) -> dict[str, Any]:
    gs = _rows(conn, "SELECT ArenaSetting FROM TbGameSettings")[0]["ArenaSetting"]
    stages = _rows(
        conn,
        "SELECT Id, Type, Level, MaxRound, SupportTeam, SwitchSkillPlan "
        "FROM TbStageInfo WHERE Type = 'Arena'",
    )
    guards = _rows(conn, "SELECT * FROM TbArenaGuardTemplateInfo ORDER BY Id")
    for g in guards:
        prof = g.get("Profession")
        if prof in PROFESSION_EN:
            g["ProfessionInGame"] = PROFESSION_EN[prof]

    return {
        "settings": gs,
        "stages": stages,
        "guard_templates": guards,
        "rank_templates": _rows(conn, "SELECT * FROM TbArenaRankTemplateInfo ORDER BY LastRank"),
        "match_rules": _rows(conn, "SELECT * FROM TbArenaMatchRuleInfo ORDER BY Id"),
        "match_strategy": _rows(conn, "SELECT * FROM TbArenaMatchStrategyInfo ORDER BY Rank"),
        "daily_awards": _rows(
            conn, "SELECT * FROM TbArenaDailyAwardInfo ORDER BY PlanesCount, LastRank"
        ),
        "season_awards": _rows(
            conn,
            "SELECT * FROM TbArenaSeasonMultiPlanesAwardInfo "
            "ORDER BY PlanesCount, SeasonInterval, LastRank",
        ),
        "season_limited_treasures": _rows(
            conn, "SELECT * FROM TbArenaSeasonLimitedTreasureInfo ORDER BY SeasonInterval"
        ),
        "destiny_tiers": _rows(
            conn, "SELECT * FROM TbArenaDestinyInfo ORDER BY Season, RankTop"
        ),
        "score_ratios": _rows(conn, "SELECT * FROM TbArenaScoreRatioInfo ORDER BY LastRank"),
    }


def export_battle_royale(conn: sqlite3.Connection) -> dict[str, Any]:
    gs = _rows(conn, "SELECT BattleRoyaleSetting FROM TbGameSettings")[0][
        "BattleRoyaleSetting"
    ]
    stages = _rows(
        conn,
        "SELECT Id, Type, Level, MaxRound, SupportTeam, SwitchSkillPlan "
        "FROM TbStageInfo WHERE Type = 'BattleRoyale' ORDER BY Id",
    )
    stage_monsters_rows = _rows(conn, "SELECT InfoDict FROM TbBattleRoyaleStageMonsters")
    stage_monsters = stage_monsters_rows[0]["InfoDict"] if stage_monsters_rows else {}

    return {
        "settings": gs,
        "stages": stages,
        "schedules": _rows(conn, "SELECT * FROM TbBattleRoyaleScheduleInfo ORDER BY ScheduleNum"),
        "schedule_rules": _rows(
            conn, "SELECT * FROM TbBattleRoyaleScheduleRuleInfo ORDER BY RuleId"
        ),
        "fight_buffs": _rows(conn, "SELECT * FROM TbBattleRoyaleFightBuffInfo ORDER BY ClassId"),
        "fight_buff_groups": _rows(
            conn, "SELECT * FROM TbBattleRoyaleFightBuffGroupInfo ORDER BY BuffGroupId"
        ),
        "monster_groups": _rows(conn, "SELECT * FROM TbBattleRoyaleMonsterGroup ORDER BY Id"),
        "monster_additional_levels": _rows(
            conn, "SELECT * FROM TbBattleRoyaleMonsterAdditionalLevelInfo ORDER BY Id"
        ),
        "monster_type_groups": _rows(
            conn, "SELECT * FROM TbBattleRoyaleMonsterTypeGroupInfo ORDER BY GroupId"
        ),
        "monster_type_assigns": _rows(
            conn, "SELECT * FROM TbBattleRoyaleMonsterTypeAssignInfo ORDER BY TypeGroup"
        ),
        "stage_monsters": stage_monsters,
    }


def export_autoplayer(conn: sqlite3.Connection) -> dict[str, Any]:
    gs = _rows(
        conn,
        "SELECT PrivateWorldAutoPickupRangeForPet, PrivateWorldAutoPickupRealDistanceLimit, "
        "TiliId, CureItemMergeGuideFixedRewardId FROM TbGameSettings",
    )[0]
    auto_recycle = _rows(
        conn,
        "SELECT a.Id, i.name AS Name, i.type AS ItemType, i.quality AS Quality, "
        "a.IsRepeatRecycle, a.RecycleItemIds, a.MailClassId "
        "FROM TbAutoRecycleItemInfo a LEFT JOIN items i ON a.Id = i.id ORDER BY a.Id",
    )
    equip_recycle = _rows(
        conn,
        "SELECT Quality, COUNT(*) AS Count, MIN(RecycleReward) AS SampleRecycleReward "
        "FROM TbItemInfo "
        "WHERE ItemType IN ('Sword','Wand','Helmet','Clothes','Shoes') "
        "AND RecycleReward IS NOT NULL AND RecycleReward != '' "
        "GROUP BY Quality ORDER BY Quality",
    )
    return {
        "host_setting_defaults": {
            "AutoReadyFlag": True,
            "AutoCureFlag": False,
            "AutoBuyMedicineFlag": False,
            "AutoCureHpThreshold": 0.9,
            "MaxFreeTouchTimes": 100,
        },
        "game_settings": gs,
        "fast_hang_up": _rows(conn, "SELECT * FROM TbFastHangUpInfo ORDER BY FastHangUpId"),
        "hang_up": _rows(conn, "SELECT * FROM TbHangUpInfo ORDER BY Id"),
        "hang_up_rewards": _rows(conn, "SELECT * FROM TbHangUpRewardInfo ORDER BY Id"),
        "furniture_level_rules": _rows(
            conn, "SELECT * FROM TbFurnitureLevelRuleInfo WHERE Id IN (1, 2) ORDER BY Id, Level"
        ),
        "auto_recycle_compensation": auto_recycle,
        "equip_recycle_by_quality": equip_recycle,
    }


def main() -> None:
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        outputs = {
            OUT_DIR / "arena_config.json": export_arena(conn),
            OUT_DIR / "battle_royale_config.json": export_battle_royale(conn),
            OUT_DIR / "autoplayer_config.json": export_autoplayer(conn),
        }
    for path, payload in outputs.items():
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {path.relative_to(ROOT)} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
