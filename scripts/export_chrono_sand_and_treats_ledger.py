"""Export verified source/sink ledger for Epic/Rare Chrono Sand (41402, 41401) and Pet Treats (1500, 1501, 1502)."""
import csv
import os
import sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
OUT_CSV = os.path.join(ROOT, "data", "chrono_sand_and_treats_ledger.csv")

ROWS = [
    # Epic Chrono Sand (41402)
    ("41402", "Epic Chrono Sand", "Purple", "source", "TbItemMergeInfo", 1, "1", "Merge 5x Rare Chrono Sand (41401) -> 1x Epic Chrono Sand (41402); only live client source"),
    ("41402", "Epic Chrono Sand", "Purple", "unreferenced_pool", "TbRandomRewardInfo", 6, "25-1100", "Pools 50060-50065; not referenced by any TbRewardRuleInfo or TbChestInfo"),
    ("41402", "Epic Chrono Sand", "Purple", "sink", "TbTreasureLevelInfo", 15, "900-14000", "Relic slot levels 11-25"),
    ("41402", "Epic Chrono Sand", "Purple", "sink", "TbTreasureBlessInfo", 87, "1350-37800", "Relic slot bless levels (Champion+)"),
    # Rare Chrono Sand (41401)
    ("41401", "Rare Chrono Sand", "Blue", "source", "TbBattlePassLevelInfo", 612, "100-7200", "NormalReward via rule 50021"),
    ("41401", "Rare Chrono Sand", "Blue", "source", "TbRewardRuleInfo", 398, "2-7200", "Rules 13117, 13217, 50021, etc."),
    ("41401", "Rare Chrono Sand", "Blue", "source", "TbBingoActivityGridInfo", 30, "1200-21600", "Bingo GridAward"),
    ("41401", "Rare Chrono Sand", "Blue", "source", "TbShopGoodsInfo", 21, "100-4100", "Rolla shop (e.g. 100 for 6,000 Rolla)"),
    ("41401", "Rare Chrono Sand", "Blue", "source", "TbMopUpMaterialInfo", 2, "2-30", "Moment Sand mine 931 via rule 13117"),
    ("41401", "Rare Chrono Sand", "Blue", "source", "TbActivityPrePayGiftInfo", 6, "3325-55000", "Pre-pay event packs"),
    ("41401", "Rare Chrono Sand", "Blue", "sink", "TbItemMergeInfo", 1, "5", "5x 41401 -> 1x 41402 Epic Chrono Sand"),
    # Basic Treats (1500, 50 EXP)
    ("1500", "Basic Treats", "White", "source", "TbStageInfo", 1292, "10", "Stage clear awards via rule 2222"),
    ("1500", "Basic Treats", "White", "source", "TbBattlePassLevelInfo", 612, "50-3600", "NormalReward via rule 50023"),
    ("1500", "Basic Treats", "White", "source", "TbShopGoodsInfo", 121, "40-28500", "Rolla shop (e.g. 40 for 4,000 Rolla)"),
    ("1500", "Basic Treats", "White", "source", "TbChestInfo", 76, "0-14400", "Random chests (e.g. rule 10024)"),
    ("1500", "Basic Treats", "White", "source", "TbBingoActivityGridInfo", 60, "130-2400", "Bingo GridAward"),
    ("1500", "Basic Treats", "White", "source", "TbLegionMapHangUpMaterialInfo", 18, "3-480", "Legion hangup PetFoodReward"),
    ("1500", "Basic Treats", "White", "source", "TbHangUpRewardInfo", 1, "1", "Bed hangup rule 11008"),
    # Premium Treats (1501, 400 EXP)
    ("1501", "Premium Treats", "Blue", "source", "TbLimitedTimeGiftPayItemInfo", 62, "60-23400", "Limited-time paid packs"),
    ("1501", "Premium Treats", "Blue", "source", "TbWeeklyPayGiftInfo", 62, "160-9600", "Weekly paid packs"),
    ("1501", "Premium Treats", "Blue", "source", "TbBattlePassLevelInfo", 30, "60-1000", "AdvancedReward via rule 55106"),
    ("1501", "Premium Treats", "Blue", "source", "TbBingoActivityGridInfo", 30, "20-360", "Bingo GridAward"),
    ("1501", "Premium Treats", "Blue", "source", "TbRewardRuleInfo", 37, "1-1000", "Rules 281, 873, 3501-3503"),
    # Deluxe Treats (1502, 2000 EXP)
    ("1502", "Deluxe Treats", "Purple", "source", "TbBingoActivityGridInfo", 30, "10-140", "Bingo GridAward"),
    ("1502", "Deluxe Treats", "Purple", "source", "TbLimitedTimeGiftPayItemInfo", 28, "50-1400", "Limited-time paid packs"),
    ("1502", "Deluxe Treats", "Purple", "unreferenced_rule", "TbRewardRuleInfo", 2, "1", "Rules 282 ([1502]x1) and 12000 ([53101,53100,1500,1501,1502]x1); unreferenced by TbChestInfo"),
]

COLS = ["item_id", "item_name", "quality", "flow_type", "table_name", "row_count", "amount_range", "notes"]


def main():
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        w.writerows(ROWS)

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("DROP TABLE IF EXISTS decoded_chrono_sand_and_treats_ledger")
    cur.execute("""
        CREATE TABLE decoded_chrono_sand_and_treats_ledger (
            item_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            quality TEXT NOT NULL,
            flow_type TEXT NOT NULL,
            table_name TEXT NOT NULL,
            row_count INTEGER NOT NULL,
            amount_range TEXT NOT NULL,
            notes TEXT NOT NULL
        )
    """)
    cur.executemany(
        f"INSERT INTO decoded_chrono_sand_and_treats_ledger ({', '.join(COLS)}) VALUES ({', '.join('?' for _ in COLS)})",
        ROWS,
    )
    con.commit()
    con.close()
    print(f"Exported {len(ROWS)} ledger rows to {OUT_CSV} and decoded_chrono_sand_and_treats_ledger")


if __name__ == "__main__":
    main()
