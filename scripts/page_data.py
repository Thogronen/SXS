"""Data for the relic page (web folder): everything that is looked up rather than simulated.
python The page build calls this. Read-only on the data.
"""
import csv, json, os, re
import battle_sim as b
import tier_list as tl
import tier_page as tp        # importing it gives the class-line skill sets (and the island table)


def build():
    special = tp.special_relics()                      # first: fills the English stat names
    tl.NAMES.update({k: v.strip() for k, v in tl.NAMES.items()})   # some carry a trailing space
    meta = {int(r["id"]): r for r in csv.DictReader(open(os.path.join(b.ROOT, "notes", "relics_all.csv"), encoding="utf-8-sig"))}
    island_of = lambda i: next((n for n, pools in enumerate(tp.CUM) if tp.pools_of(meta[i]) & pools), None)

    def lines(r):
        return ", ".join("%s +%s" % (tl.NAMES.get(p, p), "%.1f%%" % (100 * v) if p in b.FLOAT else format(int(v), ","))
                         for p, v in r["stats"].items())

    chest, task = [], []                               # per island, at that island's top relic level
    for x in tp.ISLANDS:
        b.RELIC_LEVEL = x[4][2]
        chest.append({r["id"]: r for r in b.load_relics(tp.ALL)})
        task.append({r["id"]: r for r in b.load_relics(tasks=True)})
    texts = [{i: tp.describe(i, x[4][2]) for i in task[n]} for n, x in enumerate(tp.ISLANDS)]

    info = {}
    for i, r in sorted(chest[0].items()):
        info[i] = dict(n=r["name"], q=r["q"], el=r["el"], island=island_of(i), img=tp.icon(i), s=[lines(c[i]) for c in chest])
    sets = []
    for s in tp.load_sets():
        if any(i not in meta for i in s["pieces"]):    # newer than notes\relics_all.csv: no in-game name yet, leave the set out
            continue
        where = [island_of(i) for i in s["pieces"]]
        known = [n for n in where if n is not None]
        els = {meta[i]["element"] for i in s["pieces"]}
        sets.append(dict(
            id=s["id"], name=b.q("select name from items where id=?", s["id"])[0][0], pieces=s["pieces"],
            island=max(known) if known else 0, el=els.pop() if len(els) == 1 else "Mixed", q=meta[s["pieces"][0]]["quality"],
            steps=s["steps"],
            bonus=[", ".join("%s +%.1f%%" % (tl.NAMES.get(p, p), 100 * v) if p in b.FLOAT
                             else "%s +%d" % (tl.NAMES.get(p, p), v) for p, v in step.items()) for step in s["steps"]]))
        for i in s["pieces"]:                          # set pieces that no chest ranks: task relics and the rest
            if i in info:
                continue
            m, is_task = meta[i], i in task[0]
            info[i] = dict(n=m["name"], q=m["quality"], el=m["element"], img=tp.icon(i), island=99, s=[])
            if is_task:
                info[i]["task"] = [t[i] for t in texts]
                info[i]["s"] = [lines(c[i]) for c in task]
                if island_of(i) is not None:
                    info[i]["island"] = island_of(i)   # ranked with the rest, at the finished value
            else:
                info[i]["other"] = [tp.describe(i, x[4][2]) for x in tp.ISLANDS]
                info[i]["why"] = "Not from island chests, so it is not ranked."
            if info[i]["island"] == 99 and is_task:
                info[i]["other"] = [t[i] for t in texts]
                info[i]["why"] = "Task relic: it grows as you do its task, so it is not ranked."

    scale = tp.scales()
    classes = [{line: dict(name=name, color=colour, icon=tp.png(os.path.join(b.ROOT, "data", "icons", "classes", prof + ".png"), 44))
                for line, (prof, name, colour) in here.items()} for here in tp.class_names()]
    islands = []
    for n, x in enumerate(tp.ISLANDS):
        stages = []
        for row in csv.DictReader(open(os.path.join(b.ROOT, "data", "entities", "region_requirements.csv"), encoding="utf-8-sig")):
            if row["map"] == tp.MAPS[n]:
                stages += [s for s in re.findall(r"stage (\d+)", row["bosses"] + " " + row["explore_boss_stage"])]
        islands.append(dict(name=x[0], level=x[4][2], hits=tp.boss_hits(n), bosses=list(dict.fromkeys(stages)),
                            scale=scale[n, 2]))
    return dict(islands=islands, classes=classes, elements=b.ELEMENTS, relics=info, sets=sets, special=special,
                lines={line: [s["id"] for s in b.LOADOUT[line]] for line in b.CLASSES}, float=sorted(b.FLOAT))
