"""Re-rank each region with flat relic stats worth double (you are behind) and half (you are ahead).

Adds res[island][class][mode]["behind"|"ahead"] = {relic: gain} at the top relic level to notes/relic_tiers.html."""
import json, multiprocessing, os, random, re

import tier_page as tp
b = tp.b
PROFILES = {"behind": 2.0, "ahead": 0.5}        # multiplier on a relic's flat and element numbers


def work(job):
    island, cls = job
    flat, element = tp.scales()[island, 2]
    b.RELIC_LEVEL = tp.ISLANDS[island][4][2]
    relics = {r["id"]: r for r in b.load_relics(tp.CUM[island])}
    res, sample = {}, {}
    for mode, pvp in (("PvE", False), ("PvP", True)):
        scen = {b.CLASSES[c]: (c, b.character(c)[0]) for c in tp.lines_at(island)} if pvp else b.STAGES
        stats, eff = b.character(cls)
        zero = tp.blend(cls, tp.fights(cls, stats, scen, pvp))

        def gain(r, f):
            r = tp.scaled_relic(r, flat * f, element * f)
            return round(1e4 * (tp.blend(cls, tp.fights(cls, b.with_relics(stats, eff, [r]), scen, pvp)) - zero))

        res[mode] = {name: {i: gain(r, f) for i, r in relics.items()} for name, f in PROFILES.items()}
        sample[mode] = {i: gain(relics[i], 1.0) for i in random.Random(1).sample(sorted(relics), 3)}
    print("island", island + 1, b.CLASSES[cls], "done", flush=True)
    return island, cls, res, sample


if __name__ == "__main__":
    jobs = [(i, c) for i in range(len(tp.ISLANDS)) for c in tp.lines_at(i)]
    with multiprocessing.Pool(6) as pool:
        results = list(pool.imap_unordered(work, jobs[::-1]))
    path = os.path.join(b.ROOT, "notes", "relic_tiers.html")
    html = open(path, encoding="utf-8").read()
    data = json.loads(re.search(r"const D = (\{.*?\});\n", html, re.S).group(1))
    worst = 0
    for island, cls, res, sample in results:
        for mode in res:
            data["res"][island][cls][mode].update(res[mode])
            for i, v in sample[mode].items():
                worst = max(worst, abs(v - data["res"][island][cls][mode]["g"][str(i)][2]))
    page = open(os.path.join(b.ROOT, "scripts", "tier_page.html"), encoding="utf-8").read()
    open(path, "w", encoding="utf-8").write(page.replace("/*DATA*/null", json.dumps(data, separators=(",", ":"))))
    print("wrote", path, "| on-pace sample differs from stored by at most", worst)
