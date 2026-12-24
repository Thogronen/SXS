"""Day-0 Bot runner & per-day ledger comparison (M6)."""
import os
import sys
from typing import Any, Dict, List

SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from .state import State


def run_bot(days: int = 14, **planner_opts: Any) -> List[Dict[str, Any]]:
    """Run the existing scripts/planner.py bot from Day 0 and return per-day snapshots."""
    import planner  # lazy import so pure State/Resolver tests don't load battle_sim
    p = planner.Planner(**planner_opts)
    recs = p.run(days)
    out: List[Dict[str, Any]] = []
    for r in recs:
        out.append({
            "day": r["day"],
            "level": r["level"],
            "rank": r["sub"],
            "power": round(r["power"]),
            "gear_up": r["up"],
            "slot_lv": r["slot"],
            "cleared": r["cleared"],
        })
    return out


def compare_with_bot(s: State, bot_days: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compare a player's current State against the simulated bot on the same server day."""
    match = next((b for b in bot_days if b["day"] == s.day), bot_days[-1] if bot_days else None)
    if not match:
        return {"day": s.day, "status": "no bot snapshot"}
    lvl_gap = s.level - int(match["level"])
    pwr_gap = int(s.power) - int(match["power"])
    return {
        "day": s.day,
        "you_level": s.level,
        "bot_level": match["level"],
        "level_gap": f"{lvl_gap:+d}",
        "you_power": int(s.power),
        "bot_power": match["power"],
        "power_gap": f"{pwr_gap:+,d}",
        "bot_rank": match["rank"],
    }
