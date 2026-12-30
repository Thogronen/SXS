"""The progression gates of one planner run, with the day each is passed, what held it back and the income between
them: writes notes\\gate_calendar.md.

  sim_port\\rust\\target\\release\\guide.exe captures\\day1_input.json > captures\\day1_plan.json
  python scripts\\gate_calendar.py captures\\day1_plan.json

Days are the planner's own. Conditions come from data\\unlock_gates.csv (scripts\\unlock_gates.py)."""
import csv, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STRETCHES = [("Days 1-11", 1, 11), ("12-46", 12, 46), ("47-113", 47, 113), ("114-214", 114, 214),
             ("215-315", 215, 315), ("316-399", 316, 399)]
INCOME = {"Rolla": {1: 1}, "Dawnium": {2: 1}, "Guild Token": {5: 1}, "Battle Essence": {42200: 1},
          "Raw Ore": {41300: 1}, "Chrono Sand (basic)": {41400: 1, 41401: 5, 41402: 25},
          "Treats": {1500: 1, 1501: 1, 1502: 1}, "Stellatie": {110: 1}}
# unlock keys worth a row: function -> what to call it
FEATURES = {"Arena": "Arena", "DemonBattlefield": "Demon Battlefield", "DailyDungeon": "Dungeons",
            "VoidFissure": "Void Fissure", "DemonInvade": "Demon invasion", "Legion": "Guild",
            "LegionFight": "Guild war", "NormalMaterial": "Material Realms", "QuickMopUp": "Quick mop-up",
            "InlayGem": "Gem sockets", "GemMerge": "Gem merging",
            "TeamChallenge": "Team challenge", "DomainTeamChallenge": "Domain team challenge",
            "TeamChallenge2v2": "2v2 team challenge", "JointStrike": "Joint Strike", "HomeVisit": "Home visits",
            "NpcAdventure": "Companion adventures", 
            "FreedomProfession": "Free class choice", "MapAutoInteraction": "Automatic map actions",
            "Trade": "Trading", "Task": "Daily tasks"}


NEVER = 10**9


def conditions(rule, when):
    """(day the rule is met, NEVER if the run does not get there, None if nothing in it can be dated; True if a part cannot)."""
    rule = rule.replace(" condition (no region)", " condition")
    tokens = re.findall(r"\(#\d+: |#\d+: |\(|\)| AND | OR |\{[^{}]*(?:\{[^{}]*\})?[^{}]*\}|map \d+ \([^)]*\) [^()]*?(?=\)| AND | OR |$)|[^()#{]+?(?=\)| AND | OR |$)", rule)
    pos = [0]

    def expr():
        parts, op = [term()], None
        while pos[0] < len(tokens) and tokens[pos[0]] in (" AND ", " OR "):
            op = tokens[pos[0]]
            pos[0] += 1
            parts.append(term())
        days = [d for d, _ in parts if d is not None]
        vague = any(v for _, v in parts)
        if op == " OR ":
            return (min(days) if days else None), (vague and (not days or min(days) == NEVER))
        return (max(days) if days else None), vague

    def term():
        t = tokens[pos[0]]
        pos[0] += 1
        if re.fullmatch(r"#\d+: ", t):
            return term()
        if t == "(" or re.fullmatch(r"\(#\d+: ", t):
            r = expr()
            pos[0] += 1
            return r
        return when(t.strip())

    try:
        return expr()
    except IndexError:
        return None, True


def main(path):
    plan = json.load(open(path, encoding="utf-8"))
    model = json.load(open(os.path.join(ROOT, "sim_port", "data", "planner_model.json"), encoding="utf-8"))
    days = plan["days"]
    end = days[-1]["day"]
    ranks = model["ranks"]
    rank_index = {r["name"]: k for k, r in enumerate(ranks)}
    sub_index = {r["sub"]: k for k, r in enumerate(ranks)}
    era = model["era_start"]

    # ---- rank advancement
    reached = {}  # rank index -> day
    held = {}
    previous = plan["start"]["rank"]
    reached[rank_index[previous]] = 0
    for k, d in enumerate(days):
        now = rank_index[d["rank"]]
        for i in range(rank_index[previous] + 1, now + 1):
            reached[i] = d["day"]
            name = ranks[i]["name"]
            before = [x for x in days[:k] if x["next"] and x["next"]["rank"] == name]
            waited = sum(1 for x in before if x["day"] < x["next"]["first_day"] and x["level"] >= x["next"]["level"]
                         and all(t["have"] >= t["need"] for t in x["next"]["items"]))
            opens = before[-1]["next"]["first_day"] if before else 0
            why = []
            if before and d["day"] == opens:
                why = ["the date" + (f" (ready {waited} days before)" if waited else "")]
            elif before:
                last = before[-1]
                if last["level"] < last["next"]["level"]:
                    why.append("level")
                why += [t["name"] for t in last["next"]["items"] if t["have"] < t["need"]]
            held[i] = ", ".join(why) or "nothing for more than a day"
        previous = d["rank"]

    # ---- maps and regions
    order = model["regions"]
    region_day = {}
    map_day, map_name = {}, {}
    for r in order:
        map_name.setdefault(r["map"], re.sub(r" [IVXL]+$", "", r["name"]))
    for i, day in plan["regions"]:
        r = order[i]
        day = max(day, 1)
        region_day[(r["map"], r["r"])] = day
        map_day[r["map"]] = min(day, map_day.get(r["map"], day))

    level_day = {}
    for d in days:
        for lv in range(1, d["level"] + 1):
            level_day.setdefault(lv, d["day"])

    def when(atom):
        if m := re.match(r"player level >= (\d+)", atom):
            return level_day.get(int(m[1]), NEVER), False
        if m := re.match(r"player rank >= (.+?)\)?$", atom):
            return reached.get(rank_index[m[1]], NEVER) if m[1] in rank_index else NEVER, False
        if m := re.match(r"server rank >= (\w+) \+ (\d+) days", atom):
            return (era[m[1]] + int(m[2]) if m[1] in era else None), False
        if m := re.match(r"map (\d+) \([^)]*\) region (\d+)", atom):
            return region_day.get((int(m[1]), int(m[2])), NEVER), False
        if m := re.match(r"map (\d+) \([^)]*\) condition", atom):
            return map_day.get(int(m[1]), NEVER), False
        if m := re.match(r'\{"Day": (\d+)', atom):
            return int(m[1]), False
        if atom.startswith("always"):
            return 1, False
        return None, True

    features = []
    with open(os.path.join(ROOT, "data", "unlock_gates.csv"), encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            name = FEATURES.get(row["function"])
            if not name:
                continue
            if row["function"] == "DemonBattlefield":
                if row["key0"] in ("-1", "0"):
                    continue
                name += f" {row['key0']}"
            day, vague = conditions(row["rule"], when)
            rule = re.sub(r"#\d+: |always \(empty condition\) (AND|OR) ", "", row["rule"])
            features.append((day, name, rule, vague))
    # one row a feature: the first of its keys to open
    first = {}
    for x in sorted(features, key=lambda x: (x[0] is None, x[0] or 0, x[3])):
        first.setdefault(x[1], x)
    features = list(first.values())

    out = ["# Progression gates, over one run from day 1", "",
           "Written by `python scripts\\gate_calendar.py`. A standard account with the monthly pass. The days are what",
           "the planner does today, which is not yet the best it could do: nothing in it rushes a gate.", "",
           "## Rank advancement", "",
           "| Day | Rank | Level | Held back by | Skill / gear / Fantomon / relic caps |", "|---|---|---|---|---|"]
    for i in sorted(reached):
        if not reached[i]:
            continue
        r = ranks[i]
        caps = " / ".join(str(r.get(k, "-")) for k in ("skill_cap", "equip_cap", "pet_cap", "relic_cap"))
        out.append(f"| {reached[i]} | {r['name']} | {days[reached[i] - days[0]['day']]['level']} | {held[i]} | {caps} |")

    out += ["", "## New maps", "", "| Day | Map |", "|---|---|"]
    out += [f"| {day} | {map_name[m]} |" for m, day in sorted(map_day.items(), key=lambda x: x[1])]

    out += ["", "## Features opening", "", "| Day | Feature | Condition in the tables |", "|---|---|---|"]
    for day, name, rule, vague in sorted(features, key=lambda x: (x[0] is None, x[0] or 0, x[1])):
        shown = "?" if day is None else "not reached" if day >= NEVER else f"{day}{' +' if vague else ''}"
        out.append(f"| {shown} | {name} | {rule.replace('|', '/')} |")
    out += ["", "`+`: a story step or counter is also needed, which the planner does not follow. `?`: nothing in it can be dated.", ""]

    out += ["## Income a day, between the rank eras", "",
            "| Material | " + " | ".join(s[0] for s in STRETCHES) + " |", "|---" * (len(STRETCHES) + 1) + "|"]
    for material, ids in INCOME.items():
        total = [0.0] * len(STRETCHES)
        for item, _, _, _, stretch, came, v in plan["ledger"]:
            if came and item in ids:
                total[stretch] += v * ids[item]
        cells = []
        for (_, a, b), v in zip(STRETCHES, total):
            n = max(min(b, end) - a + 1, 1)
            v /= n
            cells.append("-" if not v else f"{v / 1000:.1f}k" if v >= 1000 else f"{v:.0f}" if v >= 10 else f"{v:.1f}")
        out.append(f"| {material} | " + " | ".join(cells) + " |")

    text = "\n".join(out) + "\n"
    open(os.path.join(ROOT, "notes", "gate_calendar.md"), "w", encoding="utf-8").write(text)
    print(text)


main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "captures", "day1_plan.json"))
