"""Precompute universal Day-1 -> Day-618 (end of game / Nova) Power progression curves
for all strategy & spending presets into site/public/data/strategy_curves.json.
Zero personal/capture data — clean Day-1 starting state only.
"""
from concurrent.futures import ThreadPoolExecutor
import json, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from year_calc.tables import RANKS

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "public" / "data" / "strategy_curves.json"

PRESETS = [
    ("f2p_day1", "True F2P (Day 1–618)", "#16a34a", False, []),
    ("monthly_pass_day1", "Monthly Card ($4.99/mo)", "#2563eb", True, []),
    ("light_spender_day1", "Light Spender ($40/mo)", "#0891b2", True, ["--monthly-budget", "40"]),
    ("whale_day1", "Whale ($300/mo)", "#d97706", True, ["--monthly-budget", "300"]),
    ("no_cooking_day1", "Skip Cooking / Recipes", "#7c3aed", False, ["--no-cooking"]),
    ("all_in_relics_day1", "All-In Relics (no cook/pray/gem)", "#dc2626", False, ["--no-cooking", "--no-prayers", "--no-gems"]),
]

SAMPLE_DAYS = (
    1, 4, 8, 11, 12, 14, 15, 20, 29, 35, 43, 46, 47, 55, 60,
    80, 85, 98, 103, 113, 114, 119, 126, 132, 160,
    214, 215, 265, 315, 316, 365, 416, 417, 465, 517, 518, 568, 617,
)


def _run_one(preset):
    pid, name, color, use_mp, flags = preset
    tmp_dir = ROOT / "captures"
    tmp_dir.mkdir(exist_ok=True)
    tmp_in = tmp_dir / f"_tmp_curve_{pid}_in.json"
    tmp_out = tmp_dir / f"_tmp_curve_{pid}_out.json"
    tmp_plan = tmp_dir / f"_tmp_curve_{pid}_plan.json"
    tmp_in.write_text(json.dumps({"day": 1, "days": 618, "monthly_pass": bool(use_mp)}), encoding="utf-8")
    t0 = time.time()
    try:
        cmd = [
            sys.executable, str(ROOT / "scripts" / "year.py"), str(tmp_in),
            "--days", "617", "--plan", str(tmp_plan), "--new", "--threads", "2", "--no-grid-check", "--json", str(tmp_out), *flags,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT))
        if res.returncode != 0 or not tmp_out.exists():
            print(f"FAILED {pid}: {res.stderr[-400:]}", file=sys.stderr, flush=True)
            return None
        jdata = json.loads(tmp_out.read_text(encoding="utf-8"))
        days_map = jdata.get("days", {})
        keep = set(SAMPLE_DAYS)
        for d_rk in (jdata.get("when", {}).get("rank") or {}).values():
            keep.add(int(d_rk))
        pts = []
        for d in sorted(keep):
            row = days_map.get(str(d))
            if not row:
                continue
            lv = row.get("levels", {})
            r_idx = min(max(int(lv.get("rank", 1)), 0), len(RANKS) - 1)
            pts.append({
                "day": int(d),
                "rank": RANKS[r_idx]["name"],
                "level": int(lv.get("level", 1)),
                "cp": int(round(float(row.get("power") or 0.0))),
            })
        print(f"{pid}: {len(pts)} pts, end={pts[-1]['cp'] if pts else 0:,} CP ({time.time() - t0:.1f}s)", flush=True)
        return {"id": pid, "name": name, "color": color, "points": pts}
    finally:
        for p in (tmp_in, tmp_out, tmp_plan):
            if p.exists():
                p.unlink()


def main():
    t_all = time.time()
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(_run_one, PRESETS))
    series = [r for r in results if r is not None]
    payload = {
        "source": "scripts/year.py universal Day-1 -> Day-618 (Nova, Lv 280) LP+playback checkpoints",
        "series": series,
    }
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"wrote {OUT} ({len(series)} series in {time.time() - t_all:.1f}s)")


if __name__ == "__main__":
    main()
