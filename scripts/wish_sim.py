"""Monte Carlo Wish Simulator for Skill (Stellatie/Covenite), Friend (Affection Token),
Pet (Bond Trinket), and Treasure gachas using decoded tables in data/sxs.db.

Usage examples:
  python scripts/wish_sim.py --gacha Skill --rank 2 --pulls 435 --runs 500
  python scripts/wish_sim.py --gacha Skill --rank 1 --target-badges 405 --runs 500
  python scripts/wish_sim.py --gacha Friend --pulls 100 --runs 500
  python scripts/wish_sim.py --gacha Pet --pulls 100 --runs 500
"""

from __future__ import annotations

import argparse
import random
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "sxs.db"

# Per-rank skill counts (Orange, Purple, Blue, Total) from TbProfessionBaseInfo.Skills
POOL_BY_RANK = {
    1: {"Orange": 8, "Purple": 9, "Blue": 9, "SkillPiece": 26},
    2: {"Orange": 4, "Purple": 4, "Blue": 3, "SkillPiece": 11},
    3: {"Orange": 4, "Purple": 3, "Blue": 3, "SkillPiece": 10},
    4: {"Orange": 4, "Purple": 4, "Blue": 4, "SkillPiece": 12},
    5: {"Orange": 4, "Purple": 4, "Blue": 4, "SkillPiece": 12},
    6: {"Orange": 4, "Purple": 4, "Blue": 4, "SkillPiece": 12},
    7: {"Orange": 4, "Purple": 4, "Blue": 4, "SkillPiece": 12},
    8: {"Orange": 4, "Purple": 4, "Blue": 4, "SkillPiece": 12},
}
CLASS_PITY = {"Orange": 3, "Purple": 7, "Blue": 7, "SkillPiece": 7}
BADGES_PER_DROP = {"Orange": 18.0, "Purple": 6.0, "Blue": 2.0, "SkillPiece": 0.6}


def load_drops(gacha_type: str) -> list[tuple[str, str, int, float]]:
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        rows = conn.execute(
            "SELECT drop_category, quality_or_item, cast(count as int), cast(effective_prob_pct as real) "
            "FROM decoded_wish_drop_tables WHERE gacha_type = ?",
            (gacha_type,),
        ).fetchall()
    return [(cat, q, cnt, pct) for cat, q, cnt, pct in rows if pct > 0]


def pick_weighted(rng: random.Random, items: list[tuple[str, str, int, float]]) -> tuple[str, str, int]:
    total = sum(x[3] for x in items)
    r = rng.random() * total
    acc = 0.0
    for cat, q, cnt, w in items:
        acc += w
        if r <= acc:
            return cat, q, cnt
    return items[-1][0], items[-1][1], items[-1][2]


def sim_skill(
    gacha_type: str, rank: int, pulls: int | None, target_badges: float | None, runs: int, seed: int
) -> None:
    drops = load_drops(gacha_type)
    rng = random.Random(seed)
    cum = {k: sum(POOL_BY_RANK[r][k] for r in range(1, rank + 1)) for k in BADGES_PER_DROP}
    cur = POOL_BY_RANK[rank]

    cur_badges_list = []
    tot_badges_list = []
    pulls_used_list = []

    for _ in range(runs):
        miss = {k: 0 for k in BADGES_PER_DROP}
        cur_b = 0.0
        tot_b = 0.0
        n_pulls = 0
        limit = pulls if pulls is not None else 100000

        while n_pulls < limit:
            if target_badges is not None and cur_b >= target_badges:
                break
            n_pulls += 1
            cat, q, _ = pick_weighted(rng, drops)
            key = "SkillPiece" if cat == "SkillPiece" else q
            b = BADGES_PER_DROP[key]
            tot_b += b

            if gacha_type == "SkillSenior" or rank == 1:
                cur_b += b
            else:
                if miss[key] >= CLASS_PITY[key] or rng.random() < (cur[key] / cum[key]):
                    cur_b += b
                    miss[key] = 0
                else:
                    miss[key] += 1

            # +10% Covenite rebate every 50 Standard Skill prayers
            if gacha_type == "Skill" and n_pulls % 50 == 0:
                for _ in range(5):
                    rcat, rq, _ = pick_weighted(rng, drops)
                    rkey = "SkillPiece" if rcat == "SkillPiece" else rq
                    rb = BADGES_PER_DROP[rkey]
                    tot_b += rb
                    cur_b += rb

        cur_badges_list.append(cur_b)
        tot_badges_list.append(tot_b)
        pulls_used_list.append(n_pulls)

    print(f"=== {gacha_type} (Rank {rank}, {runs} runs) ===")
    if target_badges is not None:
        pulls_used_list.sort()
        print(
            f"Target {target_badges:.0f} current-class badges -> "
            f"mean {sum(pulls_used_list)/runs:.1f} pulls | "
            f"median {pulls_used_list[runs//2]} | "
            f"p90 {pulls_used_list[int(runs*0.9)]}"
        )
    else:
        print(
            f"After {pulls} pulls -> "
            f"mean current-class badges: {sum(cur_badges_list)/runs:.1f} | "
            f"mean total badges: {sum(tot_badges_list)/runs:.1f}"
        )


def sim_generic(gacha_type: str, pulls: int, runs: int, seed: int) -> None:
    drops = load_drops(gacha_type)
    rng = random.Random(seed)
    totals: Counter[str] = Counter()
    for _ in range(runs):
        for _ in range(pulls):
            cat, q, cnt = pick_weighted(rng, drops)
            label = f"{q} ({cat})" if cat != "Item" else q
            totals[label] += cnt
    print(f"=== {gacha_type} ({pulls} pulls, avg over {runs} runs) ===")
    for k, v in totals.most_common():
        print(f"  {k}: {v / runs:.2f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gacha", default="Skill", help="Skill, SkillSenior, Friend, Pet, BlueTreasure, ...")
    ap.add_argument("--rank", type=int, default=1, help="Class rank 1..8 (for Skill/SkillSenior)")
    ap.add_argument("--pulls", type=int, default=None, help="Fixed number of pulls")
    ap.add_argument("--target-badges", type=float, default=None, help="Stop when current-class badges reach target")
    ap.add_argument("--runs", type=int, default=500)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    if args.gacha in ("Skill", "SkillSenior"):
        if args.pulls is None and args.target_badges is None:
            args.pulls = 100
        sim_skill(args.gacha, args.rank, args.pulls, args.target_badges, args.runs, args.seed)
    else:
        sim_generic(args.gacha, args.pulls or 100, args.runs, args.seed)


if __name__ == "__main__":
    main()
