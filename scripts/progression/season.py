"""Season layer (M7) using verified AP001 Primostar formula + exported season tables."""
import os
import sqlite3
from typing import Dict, List
from .state import State

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")


class SeasonEvaluator:
    def __init__(self, db_path: str = DB_PATH):
        self.configs: Dict[int, dict] = {}
        self.grades: Dict[int, List[dict]] = {}
        self.pact_levels: List[dict] = []
        if os.path.exists(db_path):
            con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            try:
                cur = con.execute("SELECT * FROM decoded_season_primostar_config")
                cols = [d[0] for d in cur.description]
                for r in cur.fetchall():
                    d = dict(zip(cols, r))
                    self.configs[int(d["Season"])] = d
                cur = con.execute("SELECT * FROM decoded_season_score_grades WHERE Type='All' ORDER BY CAST(Season AS INT), CAST(Grade AS INT)")
                cols = [d[0] for d in cur.description]
                for r in cur.fetchall():
                    d = dict(zip(cols, r))
                    self.grades.setdefault(int(d["Season"]), []).append(d)
                cur = con.execute("SELECT * FROM decoded_astral_pact_levels ORDER BY CAST(Level AS INT)")
                cols = [d[0] for d in cur.description]
                self.pact_levels = [dict(zip(cols, r)) for r in cur.fetchall()]
            except Exception:
                pass
            con.close()

    def evaluate(self, s: State) -> dict:
        cfg = self.configs.get(s.season) or self.configs.get(1)
        if not cfg:
            return {"season": s.season, "projected_score": 0, "grade": 1, "primostars_est": 0, "status": "no data"}

        wP = int(cfg["BlessPlayerLevelScoreRate"])
        wE = int(cfg["BlessEquipLevelScoreRate"])
        wS = int(cfg["BlessSkillLevelScoreRate"])
        wF = int(cfg["BlessPetLevelScoreRate"])
        wR = int(cfg["BlessTreasureLevelScoreRate"])
        base_ps = int(cfg["BaseBlessAwardCount"])
        raw_div = int(cfg["SourceStarRateMatrial"])

        bl = s.bless_levels
        prog_score = (
            bl.get("player", 0) * wP
            + bl.get("equip", 0) * wE
            + bl.get("skill", 0) * wS
            + bl.get("pet", 0) * wF
            + bl.get("relic", 0) * wR
        )
        total_score = prog_score + s.gameplay_score + s.gear_score

        # Note: SourceStarRateMatrialValue is populated at runtime (AP001); /1000 is our A estimate
        est_divisor = max(1, raw_div // 1000)
        est_primostars = base_ps + int(prog_score // est_divisor)

        glist = self.grades.get(s.season) or self.grades.get(1) or []
        cur_grade = 1
        next_grade_needs = "Max grade reached"
        for g in glist:
            sc_req = int(g["Score"])
            if total_score >= sc_req:
                cur_grade = int(g["Grade"])
            else:
                next_grade_needs = f"Grade {g['Grade']} needs {sc_req - int(total_score):,} more pts ({sc_req:,} total)"
                break

        # How many Astral Pact levels those estimated Primostars buy from Lv 0
        pact_lv = 0
        for pl in self.pact_levels:
            if est_primostars >= int(pl["CumulativePrimostars"]):
                pact_lv = int(pl["Level"])
            else:
                break

        return {
            "season": s.season,
            "progression_score": int(prog_score),
            "projected_score": int(total_score),
            "grade": cur_grade,
            "primostars_base": base_ps,
            "primostars_est": est_primostars,
            "primostars_status": "A (raw SourceStarRateMatrial divisor /1000 unverified in game)",
            "astral_pact_levels_from_0": pact_lv,
            "next_grade_needs": next_grade_needs,
        }
