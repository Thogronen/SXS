"""What the planner receives and spends, by source and by stretch of the calendar: writes notes\\resource_flow.md.

  sim_port\\rust\\target\\release\\guide.exe captures\\day1_input.json > captures\\day1_plan.json
  python scripts\\resource_flow.py captures\\day1_plan.json

The amounts are the planner's own (its "ledger": every give() with the line that asked for it). The names of the
sources and the reasons for spending are written by hand below."""
import bisect, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STRETCHES = ["Days 1-11", "12-46", "47-113", "114-214", "215-315", "316-399"]
# rows of the report: name -> {item id: how many of the basic one it is worth}
MATERIALS = {
    "Rolla": {1: 1}, "Dawnium": {2: 1}, "Guild Token": {5: 1}, "Arena Token": {},
    "Stellatie": {110: 1}, "Covenite": {118: 1}, "Bond Trinket": {107: 1}, "Affection Token": {3: 1},
    "Raw Ore": {41300: 1}, "Refined Ore": {41301: 1}, "Battle Essence": {42200: 1},
    "Chrono Sand (in basic)": {41400: 1, 41401: 5, 41402: 25},
    "Treats (all kinds, by count)": {1500: 1, 1501: 1, 1502: 1},
    "Fantomon essence (in basic)": {1530: 1, 1531: 4, 1532: 16},
    "Fantomon wool (in basic)": {1540: 1, 1541: 4, 1542: 16},
    "Fantomon egg (in basic)": {1550: 1, 1551: 4, 1552: 16},
    "Stone": {42000: 1}, "Wood": {42001: 1},
    "Iron Hammer": {100: 1}, "Gold Pickaxe": {101: 1}, "Worn Knuckles": {102: 1}, "Sand Shovel": {103: 1},
}
# function in the planner -> (name of the source, name and reason of the spend)
FUNCTIONS = {
    "spend_day": ("Bought with Dawnium", ("Dawnium shop offers", "most Power at the goal per Dawnium, a reserve kept")),
    "hunt_day": ("Season hunt", ("Season hunt shop", "")),
    "sell_gems": ("Gems sold", ("Gems sold", "a gem worth more sold than socketed")),
    "gem_day": ("Gem boxes", None),
    "level_classes": (None, ("Class levels", "as soon as the gate allows")),
    "cook": ("Cooking", ("Cooking", "dishes eaten for stats, or sold")),
    "buy_dish": ("Dishes bought", ("Dishes", "permanent stats per Dawnium")),
    "gather_ingredients": ("Ingredient gathering", None),
    "sell_surplus": ("Surplus sold", ("Surplus sold", "not needed for any dish")),
    "upgrade_relics": (None, ("Relic levels", "Power per Rolla against the next gear step")),
    "gear_day": ("Hourly gear drops", None),
    "dungeon_day": ("Dungeon", None),
    "demon_day": ("Demon Battlefield floors", None),
    "daily_event_day": ("Daily event step tracks", None),
    "work": ("Exploring and map fights", None),
    "try_promote": (None, ("Rank advancement", "opens the next level cap")),
    "spend_upgrades": (None, ("Gear and skill slot levels", "every affordable step is taken")),
    "spend_stamina": ("Stamina taps", None),
    "open_chests": ("Chests opened", ("Chests opened", "")),
    "add_mythics": ("Spare relics melted", None),
    "claim_dailies": ("Home animals and leaf piles", None),
    "weekly_tasks": ("Weekly tasks", None),
    "visitor_cards": ("Home visitors and blessing cards", ("Blessing cards", "")),
    "swing": ("Material Realms", ("Material Realm tools used", "used as they come")),
    "travel_day": ("Companion adventures", None),
    "daily_tasks": ("Daily tasks", None),
    "commissions": ("Commissions", None),
    "daily_nodes": ("Daily map nodes", None),
    "cart_day": ("AFK carts", ("AFK cart upgrades", "raise hourly income")),
    "island_shops": ("Island shops", ("Island shops", "")),
    "eat": ("Cooking", ("Cooking", "dishes eaten for stats")),
    "weekly_shop": ("Guild and Arena shop", ("Guild and Arena shop", "best Power per token on sale")),
    "donate": ("Guild donations", ("Guild donations", "only when the shop has nothing left")),
    "sand_achievements": ("Achievements", None),
    "counter_achievements": ("Achievements", None),
    "power_achievements": ("Achievements", None),
    "partner_rewards": ("Companion levels and stories", None),
    "level_awards": ("Level rewards", None),
    "open_pets": (None, ("Fantomon Chest pulls", "as soon as held")),
    "feed_pet": (None, ("Fantomon levels", "all treats to the team")),
    "feed_slots": (None, ("Fantomon slot levels", "most Power per treat")),
    "feed_trees": (None, ("Fantomon ability trees", "most Power per material")),
    "pull_stellatie": (None, ("Skill Chest pulls", "as soon as ten are held")),
    "spare_rolla": ("General shop (bought with Rolla)", ("General shop and refreshes", "Rolla left over")),
    "events": ("Events and passes", ("Destiny Fruit thrown", "")),
}
# lines that give something other than what their function is named for: the text the line holds -> source
LINES = [("guild_work", "Guild work"), ("guild_war", "Guild war (lowest losing award)"), ("monthly_pass", "Monthly pass"),
         ("arena_daily", "Arena daily reward"), ("daily_login", "Daily login"), ("TOOL_FRUIT", "Daily Destiny Fruit")]

sources = {}


def function_and_line(file, line):
    if file not in sources:
        sources[file] = open(os.path.join(ROOT, "sim_port", "rust", file), encoding="utf-8").read().split("\n")
    text = sources[file]
    for k in range(line - 1, -1, -1):
        m = re.match(r"\s*(?:pub(?:\(crate\))? )?fn (\w+)", text[k])
        if m:
            return m.group(1), text[line - 1]
    return "?", text[line - 1]


def label(file, line, came):
    fn, text = function_and_line(file, line)
    for key, name in LINES:
        if came and key in text and fn in ("advance_day", "claim_dailies"):
            return name, ""
    entry = FUNCTIONS.get(fn)
    side = entry and (entry[0] if came else entry[1])
    if not side:
        return f"unnamed: {fn}", ""
    return (side, "") if came else side


def num(v):
    if v == 0:
        return "-"
    for size, mark in ((1e6, "M"), (1e3, "k")):
        if v >= size:
            return f"{v / size:.1f}{mark}"
    return f"{v:.0f}"


def main(path):
    plan = json.load(open(path, encoding="utf-8"))
    token = {r[0] for r in plan["ledger"] if r[1] == "Arena Token"}
    MATERIALS["Arena Token"] = {i: 1 for i in token}
    got, spent = {}, {}
    for item, _, file, line, stretch, came, v in plan["ledger"]:
        for material, ids in MATERIALS.items():
            if item in ids:
                name, why = label(file.replace("\\", "/"), line, came)
                table = got if came else spent
                row = table.setdefault(material, {}).setdefault(name, [[0.0] * len(STRETCHES), why])
                row[0][stretch] += v * ids[item]
    last = plan["days"][-1]
    out = ["# Resources in and out, over one run from day 1", "",
           "Written by `python scripts\\resource_flow.py`. A standard account from day 1 with the monthly pass,",
           f"no numbers of your own; it ends at day {last['day']} with {last['power'] / 1e6:.1f}M Power, level {last['level']}.",
           "Amounts are what the planner counts, not what the game can give: see `materials_income.md` for what is left out.", "",
           "## Coming in", ""]
    head = "| Source | " + " | ".join(STRETCHES) + " | All | Share |"
    rule = "|---" * (len(STRETCHES) + 3) + "|"
    for material in MATERIALS:
        rows = got.get(material, {})
        total = sum(sum(r[0]) for r in rows.values())
        out += [f"### {material}: {num(total)}", ""]
        if not rows:
            out += ["Nothing comes in.", ""]
            continue
        out += [head, rule]
        for name, (by, _) in sorted(rows.items(), key=lambda x: -sum(x[1][0])):
            out.append(f"| {name} | " + " | ".join(num(v) for v in by) + f" | {num(sum(by))} | {100 * sum(by) / total:.0f}% |")
        out.append("")
    out += ["## Going out", "", "| Material | Came in | Spent on | Amount | Why | Left over |", "|---|---|---|---|---|---|"]
    for material in MATERIALS:
        total = sum(sum(r[0]) for r in got.get(material, {}).values())
        rows = sorted(spent.get(material, {}).items(), key=lambda x: -sum(x[1][0]))
        left = total - sum(sum(r[0]) for _, r in rows)
        if not rows:
            out.append(f"| {material} | {num(total)} | **nothing** | - | - | {num(max(left, 0))} |")
        for k, (name, (by, why)) in enumerate(rows):
            out.append(f"| {material if not k else ''} | {num(total) if not k else ''} | {name} | {num(sum(by))} | {why} | "
                       f"{num(max(left, 0)) if not k else ''} |")
    open(os.path.join(ROOT, "notes", "resource_flow.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))


main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "captures", "day1_plan.json"))
