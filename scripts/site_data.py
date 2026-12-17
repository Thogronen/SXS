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


def main():
    data = dict(page=page_data.build(), game=read("game.json"), rules=read("rules.json"))
    blob = json.dumps(data, separators=(",", ":")).encode("utf-8")
    name = "relics.%s.json" % hashlib.sha256(blob).hexdigest()[:10]
    os.makedirs(OUT, exist_ok=True)
    for old in glob.glob(os.path.join(OUT, "relics.*.json")):
        os.remove(old)
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(blob)
    manifest = dict(relics=name)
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
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f)
    print("wrote", name, round(len(blob) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
