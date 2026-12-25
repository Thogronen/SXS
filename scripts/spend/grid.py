"""Run the strategy grid: every strategy x class x income level x random shop seed. Outputs in work/grid.

  python scripts/spend/grid.py [--workers 7] [--seeds 10] [--only name,...]
Runs already finished are kept (delete work/grid after changing the runner).
"""
import argparse, concurrent.futures, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work")
OUT = os.path.join(WORK, "grid")
EXE = os.path.join(WORK, "rust", "target", "release", "spend.exe")
DAYS = 180

STRATS = {
    "planner": ["strat=planner"],
    "know": ["strat=planner", "know=1"],
    "planner_shards": ["strat=planner", "shards=1"],
    "relics_all": ["strat=relics", "shards=1", "sellall=1"],
    "gems_all": ["strat=gems", "shards=1", "sellall=1"],
    "relics_only": ["strat=relics"],
    "gems_only": ["strat=gems"],
    "relics_shards": ["strat=relics", "shards=1"],
    "gems_shards": ["strat=gems", "shards=1"],
    # the buy list analyze.py writes from the planner runs: run with --only list after it
    "list": ["strat=list", "shards=1"],
}


def run(job):
    cls, level, name, seed, extra = job
    out = os.path.join(OUT, f"{cls}_{level}_{name}_{seed}.jsonl")
    done = out + ".done"
    if os.path.exists(done):
        return
    env = dict(os.environ, SPEND_MODEL=os.path.join(WORK, "models", cls + ".json"))
    args = [EXE, out, f"days={DAYS}", f"level={level}"] + extra
    r = subprocess.run(args, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if r.returncode:
        print("FAILED", cls, level, name, seed, r.stderr[-600:], flush=True)
        return
    open(done, "w").close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--only")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    only = a.only.split(",") if a.only else [n for n in STRATS if n != "list"]
    jobs = []
    for seed in range(1, a.seeds + 1):
        for cls in ("mage", "warrior"):
            for level in ("std", "low", "high"):
                for name in only:
                    extra = STRATS[name] + ([f"list={os.path.join(WORK, 'lists', f'{cls}_{level}.tsv')}"] if name == "list" else [])
                    jobs.append((cls, level, name, f"s{seed}", extra + [f"seed={seed}"]))
    # the planner once more with item values written out every 5 days, for the price limits. Kept apart: asking the
    # planner what things are worth changes what it caches, so these runs are not the ones compared.
    if not a.only:
        for seed in range(1, 4):
            for cls in ("mage", "warrior"):
                for level in ("std", "low", "high"):
                    jobs.append((cls, level, "dump", f"s{seed}", ["strat=planner", f"seed={seed}", "worth=1"]))
    # the same world with the planner's even spread of shop odds, nudged by a few Dawnium: how far runs drift apart
    for j in (0, 1, 3, 10, 30, 100):
        for cls in ("mage", "warrior"):
            jobs.append((cls, "std", "nudge", f"j{j}", ["strat=planner", f"jitter={j}"]))
    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(a.workers) as ex:
        for n, _ in enumerate(ex.map(run, jobs), 1):
            if n % 40 == 0:
                print(f"{n}/{len(jobs)} runs, {time.time() - t0:.0f} s", flush=True)
    print(f"done: {len(jobs)} runs in {time.time() - t0:.0f} s")
