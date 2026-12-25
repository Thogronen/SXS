"""Write the data bundle the site loads: site\\public\\data\\relics.<hash>.json and manifest.json.

  python scripts\\site_data.py      # about 10 s; run engine_export.py first after changing battle_sim.py or the tables

Same content as the single-file relic page (page_build.py). It holds game data and art: keep it local until
the site is meant to be published. Read-only on the data.
"""
import glob, hashlib, json, os
import page_data

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "public", "data")


def read(name):
    with open(os.path.join(ROOT, "engine", "data", name), encoding="utf-8") as f:
        return json.load(f)


def example_player(player):
    """engine\\data\\game.json holds one real account: the public files get an example character instead."""
    def rough(v):                                                       # two significant figures
        if isinstance(v, dict):
            return {k: rough(x) for k, x in v.items()}
        return float("%.2g" % v) if isinstance(v, float) else int(float("%.2g" % v))
    out = dict(player)
    for key in ("sheet", "assumed", "mage_charms"):
        out[key] = rough(player[key])
    out["companions"] = {"pet": {"name": None, "level": 30, "skill_rank": None, "skill_level": 38},
                         "partners": {}, "party": [], "partner_level": 44}
    return out


def main():
    import release_gate; release_gate.require_public_tree()
    game = read("game.json")
    game["player"] = example_player(game["player"])
    data = dict(page=page_data.build(), game=game, rules=read("rules.json"))
    blob = json.dumps(data, separators=(",", ":")).encode("utf-8")
    name = "relics.%s.json" % hashlib.sha256(blob).hexdigest()[:10]
    os.makedirs(OUT, exist_ok=True)
    for old in glob.glob(os.path.join(OUT, "relics.*.json")):
        os.remove(old)
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(blob)
    manifest = dict(relics=name)
    wasm = os.path.join(ROOT, "sim_port", "web", "sxs_sim.wasm")        # the Rust fight engine the relic workers run
    if os.path.exists(wasm):
        with open(wasm, "rb") as f: wblob = f.read()
        wname = "sxs_sim.%s.wasm" % hashlib.sha256(wblob).hexdigest()[:10]
        for old in glob.glob(os.path.join(OUT, "sxs_sim.*.wasm")):
            os.remove(old)
        with open(os.path.join(OUT, wname), "wb") as f:
            f.write(wblob)
        manifest["wasm"] = wname
    search = os.path.join(ROOT, "engine", "data", "search.json")        # written by scripts\\search_export.py
    if os.path.exists(search):
        with open(search, "rb") as f:
            sblob = f.read()
        sname = "search.%s.json" % hashlib.sha256(sblob).hexdigest()[:10]
        for old in glob.glob(os.path.join(OUT, "search.*.json")):
            os.remove(old)
        with open(os.path.join(OUT, sname), "wb") as f:
            f.write(sblob)
        manifest["search"] = sname
    imp = os.path.join(ROOT, "engine", "data", "import.json")           # written by scripts\\import_screens.py --export
    if os.path.exists(imp):
        with open(imp, "rb") as f:
            iblob = f.read()
        iname = "import.%s.json" % hashlib.sha256(iblob).hexdigest()[:10]
        for old in glob.glob(os.path.join(OUT, "import.*.json")):
            os.remove(old)
        with open(os.path.join(OUT, iname), "wb") as f:
            f.write(iblob)
        manifest["import"] = iname
    prof = glob.glob(os.path.join(OUT, "profile.*.json"))
    if prof:
        manifest["profile"] = os.path.basename(prof[0])
    old = os.path.join(OUT, "manifest.json")        # keep keys written by other builds (relic_values.py)
    if os.path.exists(old):
        with open(old, encoding="utf-8") as f:
            prev = json.load(f)
        manifest.update({k: v for k, v in prev.items() if k == "relic_values"})
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f)
    print("wrote", name, round(len(blob) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
