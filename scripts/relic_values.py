"""Build-time relic values: one number per relic x class x region x mode x star, in a hashed data file.

  python scripts\\build_db.py ; python scripts\\engine_export.py     # when the game data changed
  python scripts\\relic_values.py build                              # ~5 min on 8 threads (Rust engine), writes the file + diff report
  python scripts\\relic_values.py copies [--cls Shushi] [--region 1] [--mode PvE]   # value of one more copy, empty collection
  python scripts\\relic_values.py hunt   [--cls ...] [--region ...]  # chest values for the Grand Treasure Hunt

Values = web/compute.js on the Rust engine (the same numbers the relic page shows): gain in score x10,000 over
wearing nothing; 'stars' index 0..6 = star level. SIMULATED, not checked against the real game. Region = the
island (progress stage); a relic only appears from the island that introduces it. Ids and numbers only, no art.
Pages and the engine load the file; per-player relics/stars stay in the profile and are added on top
(copy_values below does it for the hunt).
Output: site/public/data/relic_values.<hash>.json (+ manifest key relic_values), previous build kept in
data/relic_values_history/, diff in notes/relic_values_diff.md.
"""
import argparse, glob, hashlib, json, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "public", "data")
HIST = os.path.join(ROOT, "data", "relic_values_history")
SCHEMA = 3                     # 3: sets[region][mode][line][set id] = [[faster %, longer %] per step, value]


def _strip(o):
    if isinstance(o, dict):
        return {k: _strip(v) for k, v in o.items() if k not in ("img", "icon")}
    if isinstance(o, list):
        return [_strip(x) for x in o]
    return o


def latest_path():
    f = sorted(glob.glob(os.path.join(OUT, "relic_values.*.json")), key=os.path.getmtime)
    return f[-1] if f else None


def load(path=None):
    path = path or latest_path()
    if not path:
        sys.exit("no relic_values file yet: run  python scripts\\relic_values.py build")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build(threads=None, old_model=False, scratch=None, flat_share=None, no_eff_scale=False, sheet="default"):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import page_data
    t0 = time.time()
    page = _strip(page_data.build())
    tmp = tempfile.mkdtemp(prefix="relicvals_")
    pf, rf = os.path.join(tmp, "page.json"), os.path.join(tmp, "raw.json")
    with open(pf, "w") as f:
        json.dump(page, f)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import region_characters
    if sheet == "default":
        rc = region_characters.build(*([] if flat_share is None else [flat_share - region_characters.RELIC_SHARE]))   # a character per region from the recommended combat rating
    else:   # gear model (notes\region_gear_model.md): 'gear-fitted' = CR-fitted sheet, 'gear-table' = curves + gear only, no CR fit
        rc = region_characters.build_gear()
        for x in rc.values():
            if sheet == "gear-table":
                x["stats"] = x["stats_table"]
            x.pop("gear_scenarios", None); x.pop("stats_table", None)
    regf = os.path.join(tmp, "regions.json")
    json.dump(dict(islands=rc), open(regf, "w"))
    cmd = ["node", os.path.join(ROOT, "engine", "relic_values.mjs"), pf, rf, str(threads or ""), "" if old_model else regf]
    subprocess.run(cmd, check=True, env=dict(os.environ, **({"RV_NO_EFF_SCALE": "1"} if no_eff_scale else {})))
    with open(rf) as f:
        raw = json.load(f)
    shutil.rmtree(tmp, ignore_errors=True)

    classes = {}
    for isl, d in page["classes"].items() if isinstance(page["classes"], dict) else enumerate(page["classes"]):
        for k, v in d.items():
            classes.setdefault(k, v["name"])          # line key -> first tier name; later tiers share the line
    islands = [dict(id=i, name=x["name"], relic_level=x["level"]) for i, x in enumerate(page["islands"])]
    data = dict(
        schema=SCHEMA,
        status="simulated; not checked against the real game",
        unit="score gain x10,000 over wearing nothing (log of kill speed and survival), engine web/compute.js",
        stars="index 0..6 = stars on the relic (0 = owned, no stars); copy 1 unlocks, later copies feed star steps",
        regions=islands,
        character=dict(model="old: one recorded sheet, level-44 monsters" if old_model else ("region gear model, sheet=%s (notes/region_gear_model.md); monsters at region level; skills by rule (ASSUMED)" % sheet) if sheet != "default" else
                       "per region: stats from recommended combat rating (base share %.3f = flat %.2f - relics %.3f, ASSUMED), monsters at region level and rank; skill rank/level grow with level/rank (ASSUMED); relic stats not rescaled by monster growth; Base-%% relics multiply the scaled base" % (region_characters.BASE_SHARE, region_characters.FLAT_SHARE, region_characters.RELIC_SHARE),
                       regions=None if old_model else rc),
        classes={isl: {k: v["name"] for k, v in d.items()} for isl, d in
                 (page["classes"].items() if isinstance(page["classes"], dict) else enumerate(page["classes"]))},
        relics={str(rid): dict(name=r["n"], quality=r["q"], element=r["el"], region=r["island"], task=bool(r.get("task")))
                for rid, r in page["relics"].items()},
        values={isl: {} for isl in raw["cells"]},
        sets=raw["sets"],
    )
    for isl, cells in raw["cells"].items():
        for key, g in cells.items():
            mode, cls = key.split("|")
            data["values"][isl].setdefault(mode, {})[cls] = g
    blob = json.dumps(data, separators=(",", ":"), sort_keys=True).encode()
    name = "relic_values.%s.json" % hashlib.sha256(blob).hexdigest()[:10]

    if scratch:                       # sensitivity runs: write the file only, touch nothing live
        os.makedirs(scratch, exist_ok=True)
        with open(os.path.join(scratch, name), "wb") as f:
            f.write(blob)
        print("scratch", os.path.join(scratch, name))
        return name
    old_path = latest_path()
    old = load(old_path) if old_path and os.path.basename(old_path) != name else None
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(HIST, exist_ok=True)
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(blob)
    for p in glob.glob(os.path.join(OUT, "relic_values.*.json")):
        if os.path.basename(p) != name:
            shutil.move(p, os.path.join(HIST, os.path.basename(p)))
    mp = os.path.join(OUT, "manifest.json")
    man = json.load(open(mp)) if os.path.exists(mp) else {}
    man["relic_values"] = name
    json.dump(man, open(mp, "w"))
    write_diff(old, data, name, old_path)
    print("wrote", name, round(len(blob) / 1e6, 2), "MB in", round(time.time() - t0), "s")
    return name


def write_diff(old, new, name, old_path):
    lines = ["# Relic value diff", "", "New file `%s`. Simulated values, not verified against the game." % name, ""]
    if old is None:
        lines.append("No previous build to compare (or identical content).")
    else:
        lines.append("Previous: `%s`. Compared value at 0 stars (owned) and 6 stars; a relic is listed when any region/class/mode cell moved." % os.path.basename(old_path))
        changed, added, gone, cells = {}, [], [], 0
        for isl, modes in new["values"].items():
            for mode, cl in modes.items():
                for cls, rel in cl.items():
                    ov = old["values"].get(isl, {}).get(mode, {}).get(cls, {})
                    for rid, v in rel.items():
                        o = ov.get(rid)
                        if o is None:
                            continue
                        if o != v:
                            c = changed.setdefault(rid, [0, 0])
                            c[0] += 1
                            c[1] = max(c[1], max(abs(a - b) for a, b in zip(o, v)))
                            cells += 1
        added = [r for r in new["relics"] if r not in old["relics"]]
        gone = [r for r in old["relics"] if r not in new["relics"]]
        lines += ["", "Relics added: %s" % (", ".join("%s %s" % (r, new["relics"][r]["name"]) for r in added) or "none"),
                  "Relics removed: %s" % (", ".join("%s %s" % (r, old["relics"][r]["name"]) for r in gone) or "none"),
                  "Relics with changed values: %d of %d (%d cells)" % (len(changed), len(new["relics"]), cells), ""]
        if changed:
            lines += ["| id | relic | cells changed | biggest move |", "|---|---|---|---|"]
            for rid, (n, m) in sorted(changed.items(), key=lambda kv: -kv[1][1])[:200]:
                lines.append("| %s | %s | %d | %d |" % (rid, new["relics"][rid]["name"], n, m))
    with open(os.path.join(ROOT, "notes", "relic_values_diff.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


_STEP = {}


def _pieces(con=None):
    """quality -> (pieces per copy, [pieces for step s -> s+1])  (TbTreasureUpgradeInfo; one copy = the first step's pieces, Gold 60 table-verified, others inferred)."""
    if _STEP:
        return _STEP
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import sqlite3
    con = con or sqlite3.connect(os.path.join(ROOT, "data", "sxs.db"))
    for q, s, p in con.execute("select Quality, Star, PieceCount from TbTreasureUpgradeInfo order by Quality, Star"):
        _STEP.setdefault(q, []).append(p)
    return _STEP


def copy_values(owned=None, cls="Shushi", region=1, mode="PvE", data=None):
    """{relic_id (int): value of ONE MORE copy}. owned = {relic_id: stars} from the profile (empty/None = nothing owned).
    Not owned: copy 1 = the unlock = value at 0 stars. Owned at s stars: the next star step's gain, times (one copy's
    pieces / that step's pieces) (linear share, approximation); 0 at the top. Same units as the file (score x10,000)."""
    data = data or load()
    owned = {str(k): v for k, v in (owned or {}).items()}
    try:
        vals = data["values"][str(region)][mode][cls]
    except KeyError:
        have = sorted(data["values"].get(str(region), {}).get(mode, {}))
        sys.exit("no values for class %s in region %s (%s): classes there: %s" % (cls, region, mode, ", ".join(have)))
    steps = _pieces()
    out = {}
    for rid, v in vals.items():
        if rid not in owned:
            out[int(rid)] = v[0]
            continue
        s = int(owned[rid])
        pcs = steps.get(data["relics"][rid]["quality"])
        if s >= 6 or not pcs or s >= len(pcs):
            out[int(rid)] = 0
        else:
            out[int(rid)] = max(0, round((v[s + 1] - v[s]) * pcs[0] / pcs[s]))
    return out


def lookahead_copy_values(owned=None, cls="Shushi", region=1, mode="PvE", data=None, horizon=7, discount=0.7):
    """Discounted look-ahead copy value across regions [region .. min(max_region, region + horizon)].
    At horizon=0 this matches copy_values() for `region` alone."""
    data = data or load()
    avail = sorted(int(r) for r in data["values"] if cls in data["values"][r].get(mode, {}))
    regs = [r for r in avail if region <= r <= region + horizon]
    if not regs:
        return copy_values(owned, cls, region, mode, data)
    weights = [discount ** (r - region) for r in regs]
    wsum = sum(weights)
    per_reg = [copy_values(owned, cls, r, mode, data) for r in regs]
    all_ids = set().union(*(d.keys() for d in per_reg))
    return {rid: round(sum(w * d.get(rid, 0) for w, d in zip(weights, per_reg)) / wsum) for rid in all_ids}


def score_to_stamina(score_x10k, cls="Shushi", region=1, mode="PvE", data=None, copy_cost_D=2400.0):
    """Convert relic score (x10,000) to stamina-equivalent using Mythic relic sticker price (2,400 D / 4.8 D/S = 500 S)
    calibrated against the median positive Mythic relic copy score at `(region, cls, mode)`."""
    import statistics
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gran_hunt
    data = data or load()
    copies = copy_values(None, cls, region, mode, data)
    mythic_vals = [v for rid, v in copies.items() if v > 0 and data["relics"].get(str(rid), {}).get("quality") in ("Mythic", "Gold")]
    med = statistics.median(mythic_vals) if mythic_vals else 1.0
    stamina_per_copy = copy_cost_D / gran_hunt.D_PER_STAMINA
    return round(score_x10k * stamina_per_copy / max(1.0, med), 2)


def hunt_chest_values(owned=None, cls="Shushi", region=1, mode="PvE", data=None, horizon=0, discount=0.7, in_stamina=False):
    """Grand Treasure Hunt chest values from the file: gran_hunt.chest_values_from_relics(...).
    Set horizon > 0 to look ahead across future regions, and in_stamina=True to convert score (x10,000) to stamina."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gran_hunt
    data = data or load()
    vals = lookahead_copy_values(owned, cls, region, mode, data, horizon, discount) if horizon > 0 else copy_values(owned, cls, region, mode, data)
    if in_stamina:
        vals = {rid: score_to_stamina(v, cls, region, mode, data) for rid, v in vals.items()}
    return gran_hunt.chest_values_from_relics(vals)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "copies", "hunt", "diff"])
    ap.add_argument("--cls", default="Shushi")
    ap.add_argument("--region", type=int, default=1)
    ap.add_argument("--mode", default="PvE")
    ap.add_argument("--horizon", type=int, default=0, help="look ahead N regions for hunt/copies")
    ap.add_argument("--stamina", action="store_true", help="convert hunt chest values from score to stamina")
    ap.add_argument("--threads", type=int)
    ap.add_argument("--scratch", help="write the file here only (no manifest, history or diff)")
    ap.add_argument("--flat-share", type=float, help="sensitivity: flat-stat share of the rating (default 0.58)")
    ap.add_argument("--no-eff-scale", action="store_true", help="sensitivity: Base-%% relics multiply the unscaled class-curve base (gave SS->D swings in regions 4-7)")
    ap.add_argument("--sheet", choices=["default", "gear-fitted", "gear-table"], default="default", help="character sheet: default = previous call path; gear-fitted / gear-table = region gear model (notes\\region_gear_model.md)")
    ap.add_argument("--old-model", action="store_true", help="fixed recorded sheet and level-44 monsters (before 2026-12-21)")
    a = ap.parse_args()
    if a.cmd == "build" and not a.scratch:
        import release_gate; release_gate.require_public_tree()
    if a.cmd == "build":
        build(a.threads, a.old_model, a.scratch, a.flat_share, a.no_eff_scale, a.sheet)
    elif a.cmd == "diff":          # newest file against the newest in data\\relic_values_history
        h = sorted(glob.glob(os.path.join(HIST, "relic_values.*.json")), key=os.path.getmtime)
        write_diff(load(h[-1]) if h else None, load(), os.path.basename(latest_path()), h[-1] if h else None)
    elif a.cmd == "hunt":
        r = hunt_chest_values(None, a.cls, a.region, a.mode, horizon=a.horizon, in_stamina=a.stamina)
        top = sorted(r.items(), key=lambda kv: -kv[1])[:15]
        print(len(r), "entries (%s, horizon=%d); top:" % ("stamina" if a.stamina else "score x10k", a.horizon), top)
    else:
        r = lookahead_copy_values(None, a.cls, a.region, a.mode, horizon=a.horizon) if a.horizon > 0 else copy_values(None, a.cls, a.region, a.mode)
        top = sorted(r.items(), key=lambda kv: -kv[1])[:15]
        print(len(r), "entries (horizon=%d); top:" % a.horizon, top)
