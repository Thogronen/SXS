"""Add five- and six-star gains to an already built notes/relic_tiers.html, without rebuilding the rest."""
import json, multiprocessing, os, re

import tier_page as tp
b = tp.b


def work(job):
    island, cls = job
    scale = tp.scales()
    relics = {}
    for k, level in enumerate(tp.ISLANDS[island][4]):
        b.RELIC_LEVEL = level
        relics[k] = {r["id"]: r for r in b.load_relics(tp.CUM[island])}
    res = {}
    for mode, pvp in (("PvE", False), ("PvP", True)):
        scen = {b.CLASSES[c]: (c, b.character(c)[0]) for c in tp.lines_at(island)} if pvp else b.STAGES
        stats, eff = b.character(cls)
        zero = tp.blend(cls, tp.fights(cls, stats, scen, pvp))
        res[mode] = tp.star_gains(cls, stats, eff, relics, island, scale, scen, pvp, zero)
    print("island", island + 1, b.CLASSES[cls], "done", flush=True)
    return island, cls, res


if __name__ == "__main__":
    jobs = [(i, c) for i in range(len(tp.ISLANDS)) for c in tp.lines_at(i)]
    with multiprocessing.Pool(6) as pool:
        results = list(pool.imap_unordered(work, jobs[::-1]))
    path = os.path.join(b.ROOT, "notes", "relic_tiers.html")
    html = open(path, encoding="utf-8").read()
    m = re.search(r"const D = (\{.*?\});\n", html, re.S)
    data = json.loads(m.group(1))
    for island, cls, res in results:
        for mode, gains in res.items():
            data["res"][island][cls][mode].update(gains)
    page = open(os.path.join(b.ROOT, "scripts", "tier_page.html"), encoding="utf-8").read()
    open(path, "w", encoding="utf-8").write(page.replace("/*DATA*/null", json.dumps(data, separators=(",", ":"))))
    print("wrote", path)
