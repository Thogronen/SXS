r"""Add per-rank patches (`at_rank`) to the rows of out_scen\rules_surv.json, so the engine can run any skill / charm at another rank without re-extracting.

    python rules\rank_tabs.py [rules_surv.json] [ranks e.g. 6,7,8,9,10]        (run after extract_rules.py with SXS_SIM_DATA=..\data\sxs_sim_scen.json RULES_OUT=out_scen)

Why: part of a row is baked at the row's rank when it is extracted (timed buff / shield values, scripted next-cast bonus, charm stat table, factors x rank curve).
Method: run extract_rules.py with SXS_RANK=n (every player skill and charm row generated at rank n), compare each row with the default row key by key,
and keep the keys that differ as rows[id].at_rank[n] (a shallow overlay: `row = {...row, ...at_rank[n]}`). The engine (engine_rules.mjs rankedRules, rules_engine.rs Model::build_ranked)
applies the overlay for a requested rank. A rank that is not in the tab is refused. Idempotent: existing at_rank keys are stripped first.
Rank = TbSkillRankInfo.Rank (curve index): Legendary (Orange) 0..3 stars = 6..9, Mythic (Gold) 0 stars = 10. Mapping note: out\rank_mapping.md (written by the tier list driver).
"""
import sys, os, json, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out_scen", "rules_surv.json")
ranks = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "6,7,8,9,10").split(",")]
base = json.load(open(path))
for sec in ("skills", "charms"):
    for r in base[sec].values(): r.pop("at_rank", None)
canon = lambda v: json.dumps(v, sort_keys=True, separators=(",", ":"))
tabs = {}
for n in ranks:
    with tempfile.TemporaryDirectory() as td:
        env = dict(os.environ, SXS_RANK=str(n), RULES_OUT=td, SXS_SIM_DATA=os.environ.get("SXS_SIM_DATA") or os.path.join(os.path.dirname(HERE), "data", "sxs_sim_scen.json"))
        subprocess.run([sys.executable, os.path.join(HERE, "extract_rules.py")], env=env, check=True, stdout=subprocess.DEVNULL)
        tabs[n] = json.load(open(os.path.join(td, os.path.basename(path))))
n_patch = 0
for sec in ("skills", "charms"):
    for id_, row in base[sec].items():
        for n in ranks:
            o = tabs[n][sec].get(id_)
            if o is None: continue
            patch = {k: v for k, v in o.items() if k not in row or canon(row[k]) != canon(v)}
            patch.update({k: None for k in row if k not in o and k != "at_rank"})     # key that disappears at this rank
            row.setdefault("at_rank", {})[str(n)] = patch; n_patch += 1
base.setdefault("meta", {})["rank_tabs"] = ranks
json.dump(base, open(path, "w"), separators=(",", ":"))
print("at_rank written for ranks", ranks, ":", n_patch, "row patches in", path)
