"""Where every resource of a year plan comes from and where it goes: writes notes\\resource_map.md and plans\\resource_map.json.

  python scripts\\resource_map.py plans\\sorcerer_seasons.json

The plan is played once more; every step taken, every purchase and every day's income is booked under what it was for. The
sources add up to what the playback itself says came in: what does not is shown as "not placed"."""
import collections, inspect, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import year
from year_calc import frame, search
from year_calc.tables import M, RANKS, season_bounds

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAILY = {}      # (ladder, level, item): {what it is: amount a day}; ladder "" is there from the start
OWN = {"99902": "Epic relic bought", "99903": "Legendary relic bought", "99904": "Mythic relic bought", "AFFINITY_FP": "Companion gifts (gift points)", "DISH_PTS": "Dish points"}
# what a ladder or a purchase is, by the start of its name (the longest that fits)
NAMES = {
    "level": "Player level", "rank": "Rank promotion", "statues": "Statues", "region": "Areas explored", "side areas": "Side islands explored", "gear": "Gear levels", "skill": "Skill levels",
    "relic": "Relic levels", "prayer": "Skills (Prayers)", "voucher": "Skills (Shard Vouchers)", "cart": "Bed carts", "astral": "Astral Pact", "pet": "Fantomon levels", "pet_gacha": "Fantomons (Bond Trinkets)",
    "pet_copy": "Fantomons bought", "pet_mythic": "Fantomons bought", "pet_tree": "Fantomon aptitudes", "affinity": "Companion gifts", "odyssey": "Bond Odyssey", "dish": "Dishes eaten", "library": "Guild Library",
    "badge": "Relic boxes", "gem": "Gems socketed", "demon": "Demon Battlefield", "story": "Companion stories", "gate": "Dungeon opened", "grade": "Dungeon grades (own)", "teams": "Dungeon grades (server's teams)",
    "count": "Achievements", "power reached": "Achievements", "hunt": "Season hunt", "dungeon": "Dungeon gear", "income relic": "Income relics", "island_shop_lv": "Island shops",
    "island shop": "Island shops", "chaos shop": "Chaos Invasion shop", "cook dish": "Cooking", "sell": "Trading Post, sold", "buy": "Trading Post, bought", "gen shop": "General Shop", "unlock rec": "Recipes",
    "gather ing": "Ingredients gathered", "quick ing": "Ingredients bought", "myst": "Mysterious Merchant", "dawn visit": "Vendor Booth", "dawn daily": "Vendor Booth", "dawn quick": "Quick buy", "dawn merch": "Vendor Booth",
    "bingo": "Lucky Bingo", "dungeon run": "Daily Dungeon runs", "dungeon melt": "Dungeon gear melted", "shard melt": "Dungeon gear melted", "dungeon buy": "Daily Dungeon runs bought", "arena": "Arena", "arena dish": "Arena shop",
    "arena shop": "Arena shop", "stamina for": "Stamina (ore and monsters)", "guild shop": "Guild Shop", "guild donate": "Guild donations", "guild tool": "Guild tools rented", "crystal": "Fantomon shop", "bed speed-up": "Bed speed-ups",
    "commission by scroll": "Commissions by scroll", "fruit": "Destiny Fruit", "open box": "Boxes opened", "tp tax": "Trading Post, sold", "tool": "Tools", "standard prayer": "Skills (Prayers)", "covenite": "Skills (Prayers)",
    "luminium": "Luminium exchange", "fatum": "Fatum Sigils", "wheel": "Wheel of Destiny", "auction": "Auction",
}
# the planner's own comments above an income, where they do not say it in the game's words
CALLED = {
    "10 Void Fissure awards / week": "Void Rifts", "an area opens later than the level such a task asks": "Daily and weekly tasks", "it opens with the first of its regions that is done": "Crucible and Split Mirage",
    "one challenge pays; the rank is the one the user sets": "Chaos Invasion", "Zero hardcoded reserve caps": "Arborisfatum (Destiny Fruit tree)", "its challenges": "Arena", "Arena Daily": "Arena",
    "Guild Boss daily": "Conquest", "Guild Work, Free Donation, Paid Donations, Guild Boss": "Guild work and donations", "Guild War bracket result awards": "Guild Clash", "Team Challenge & Demon King": "Tournaments",
    "Daily Tier-1 gem equivalent income from Split Mirage": "Crucible and Split Mirage", "The companions' daily visits home": "Companion visits", "Daily Dungeons": "Daily Dungeon runs",
    "1) Shared daily wild ingredient node caps": "Ingredients gathered", "2) Uncapped overworld TouchCook nodes & passive monster-1200 drops": "Ingredients gathered",
    "TbRewardRuleInfo Id=1200 on overworld monster 5011": "Ingredients gathered", "the highest rank whose materials the areas done so far have": "Stamina (ore and monsters)",
}
SEASON = {"level": "Season level", "skill": "Season skill levels", "gear": "Season gear levels", "offhand": "Season Off-Hand levels", "relic": "Season relic levels", "pet": "Season Fantomon levels", "refine": "Season gear refining",
          "score": "Season score", "started": "Season level"}


def of(name):
    if m := re.match(r"season \d+ (\w+)", name):
        return SEASON[m[1]]
    return next((NAMES[k] for k in sorted(NAMES, key=len, reverse=True) if name.startswith(k)), name)


def bought(n, u):
    """A quick buy says what it bought."""
    return f"{of(n)}: {' and '.join(M['items'].get(str(i), str(i)) for i in [*u.flat, *u.scaled] if not str(i).startswith(('COUNT', 'DAYS')))}" if n.startswith("dawn quick") else of(n)


def lots(c, run, spent, last):
    """{item: [[came in (day), goes (day, 0 = never), what for, amount]]}: whose every piece in the bag is. A day's income pays that
    day first; what is left over waits. What a later day is short of is taken from what came in last, so a piece that waits is
    one the plan really needs, and one that is never taken is spare. On the evening of day d the bag is every lot with
    came in <= d and (goes > d or goes = 0)."""
    path, out = run["path"], {}
    for i in {i for p in path.values() for i in p["have"]} | {k[0] for k in spent}:
        held = c.have.get(i, 0.0)
        waiting, done = [[c.first - 1, held]] if held > 0 else [], []
        for d in range(c.first, last + 1):
            now = path[d]["have"].get(i, 0.0)
            less, held = held - now, now
            if less < 0:
                waiting.append([d, -less])
                continue
            for what, v in sorted(spent.get((i, d), {}).items(), key=lambda x: -x[1]):
                while less > 1e-6 and v > 1e-6 and waiting:
                    k = min(less, v, waiting[-1][1])
                    done.append([waiting[-1][0], d, what, round(k, 2)])
                    waiting[-1][1] -= k
                    less -= k
                    v -= k
                    if waiting[-1][1] <= 1e-6:
                        waiting.pop()
            while less > 1e-6 and waiting:          # gone without a purchase: a season's own items at its end
                k = min(less, waiting[-1][1])
                done.append([waiting[-1][0], d, "Runs out", round(k, 2)])
                waiting[-1][1] -= k
                less -= k
                if waiting[-1][1] <= 1e-6:
                    waiting.pop()
        out[i] = done + [[a, 0, "Spare", round(v, 2)] for a, v in waiting]
    return out


def merchant(c, run, last, prices):
    """{day: Dawnium to have at hand until the day's Destiny Fruit is thrown}: the dearest merchant offer open by then that is worth
    its price, by the planner's own prices (a plan without them: that it buys). He only comes up when a fruit is thrown, so
    afterwards it is free again. Also the days on which less than that passes through the bag, and every offer: [name, price,
    least and most it is worth of that price, open from day]."""
    shadow, days = {(str(i), k): v for i, k, v in prices["shadow"]}, prices["days"]
    offers = {n: u for n, u in c.uses.items() if n.startswith(("myst", "dawn merch")) and u.cost.get(2)}
    bought_ = {n for n in offers if sum(run["used"].get(n, {}).values()) > 0}

    def worth(u, d):
        k = next((k for k, x in enumerate(days) if x >= d), len(days) - 1)
        paid = shadow.get(("2", k), 0.0) * u.cost[2]
        return sum(shadow.get((str(i), k), 0.0) * v for i, v in u.flat.items()) / paid if paid else None

    throws = {d for n, x in run["used"].items() if n.startswith("fruit ") for d, v in x.items() if v > 0 and d <= last}
    keep, short, seen = {}, {}, {}
    for d in sorted(throws):
        lv, dear = run["path"][d]["levels"], 0.0
        for n, u in offers.items():
            if u.start_day <= d <= u.end_day and all(lv.get(a, 0) >= b for a, b in u.needs) and not (u.until_region and lv.get("region", 0) >= u.until_region):
                w = worth(u, d)
                if w is None:
                    w = float(n in bought_)
                lo, hi, first = seen.get(n, (w, w, d))
                seen[n] = min(lo, w), max(hi, w), first
                if w >= 1.0:
                    dear = max(dear, u.cost[2])
        if dear:
            keep[d] = round(dear)
            through = run["path"][d]["have"].get(2, 0.0) + sum(x.get(d, 0.0) * w_.cost.get(2, 0.0) for n, x in run["used"].items() for w_ in (c.uses.get(n),) if w_ and n not in offers)
            if through < dear:
                short[d] = round(through)
    return keep, short, [[offers[n].name, round(offers[n].cost[2]), round(lo, 2), round(hi, 2), first] for n, (lo, hi, first) in sorted(seen.items(), key=lambda x: -x[1][1])]


def labelled(real):
    """`income` that also remembers which part of the planner asked for it: the nearest comment above the call."""
    text = {}

    def income(self, item, a_day, gate=None):
        f = inspect.stack()[1]
        lines = text.setdefault(f.filename, open(f.filename, encoding="utf-8").read().split("\n"))
        what = next((x.strip(" #-").split(" (")[0].split(":")[0].split(". ")[0] for x in reversed(lines[:f.lineno]) if x.strip().startswith("#")), "?")
        what = "Recovers by itself" if item == 57 and gate is None else "The Vault" if item == 57 and gate == ("level", 18) else CALLED.get(what, what)
        if gate is not None:
            gate = gate[0], min(max(gate[1], 1), len(self.ladders[gate[0]].steps))
        got = DAILY.setdefault((*(gate or ("", 0)), item), collections.defaultdict(float))
        got[what] += a_day
        return real(self, item, a_day, gate)
    return income


def main():
    with open(sys.argv[1], encoding="utf-8") as f:
        old = search.read(f)
    cls = next(x for x in vars(frame).values() if inspect.isclass(x) and "income" in vars(x))
    cls.income = labelled(cls.income)
    c = year.planned(year.build(old["base"], {**old["cfg"], "days": old["last"]}))
    year.raise_gates(c, old["asks"])
    c.checking = False
    run = c.play(search.carry(old, c))
    path, used = run["path"], run["used"]
    last = min(c.last, year.REAL_LAST)
    bounds = {s: (a, min(b, last)) for s, (a, b) in season_bounds().items() if a <= last}
    season = lambda d: next((s for s, (a, b) in bounds.items() if a <= d <= b), 1)
    got, gone = collections.defaultdict(float), collections.defaultdict(float)      # (item, what, season): amount
    spent = collections.defaultdict(lambda: collections.defaultdict(float))         # (item, day): {what: amount}
    prev = {n: l.start for n, l in c.ladders.items()}
    flowing = [n for n, l in c.ladders.items() if any(s.flow for s in l.steps)]
    daily = {n: collections.defaultdict(float) for n in flowing}        # {(item, what): a day} at the level held
    step = {n: [collections.defaultdict(float) for _ in c.ladders[n].steps] for n in flowing}
    for n in flowing:
        for k, s in enumerate(c.ladders[n].steps):
            for i, v in s.flow.items():
                named = DAILY.get((n, k + 1, i), {})
                for what, x in named.items():
                    step[n][k][i, what] += x
                if abs(v - sum(named.values())) > 1e-9:
                    step[n][k][i, "The Bed"] += v - sum(named.values())
        for k in range(prev[n]):
            for x, v in step[n][k].items():
                daily[n][x] += v
    for d in range(c.first, last + 1):
        lv, s = path[d]["levels"], season(d)
        for (ladder, _k, i), named in DAILY.items():
            if not ladder:
                for what, v in named.items():
                    got[i, what, s] += v
        for i, v in c.base.items():
            if abs(v - sum(DAILY.get(("", 0, i), {}).values())) > 1e-9:
                got[i, "Every day", s] += v - sum(DAILY.get(("", 0, i), {}).values())
        for n, l in c.ladders.items():
            k = int(lv.get(n, 0))
            for x in l.steps[prev[n]:k]:
                for i, v in x.cost.items():
                    gone[i, of(n), s] += v
                    spent[i, d][of(n)] += v
                for i, v in x.gives.items(): got[i, of(n), s] += v
            if n in daily:
                for j in range(prev[n], k):
                    for x, v in step[n][j].items(): daily[n][x] += v
                if not l.season_end or d <= l.season_end:
                    for (i, what), v in daily[n].items(): got[i, what, s] += v * (l.factor(lv) if l.factor else 1.0)
            prev[n] = max(prev[n], k)
        mult = RANKS[int(lv["rank"])]["mult"]
        for n, days in used.items():
            if k := days.get(d):
                u = c.uses[n]
                for i, v in u.cost.items():
                    gone[i, bought(n, u), s] += v * k
                    spent[i, d][bought(n, u)] += v * k
                for i, v in u.flat.items(): got[i, of(n), s] += v * k
                for i, v in u.scaled.items(): got[i, of(n), s] += v * mult * k
    for (d, i), v in c.once.items():
        if c.first <= d <= last:
            got[i, "Events, mail and passes", season(d)] += v
    for d, pays in c.awards:
        if c.first <= d <= last:
            for i, v in pays(path[d]["levels"], path[d]["power"]).items(): got[i, "Season score", season(d)] += v
    # an item with one open-ended use (repeating achievements, prayers) is used up every day; what those bring counts on
    for i in [*c.counted] * 8:
        n, u = next(((n, u) for n, u in c.uses.items() if u.cost.keys() == {i}), (None, None))
        for s in bounds if u else ():
            k = (sum(v for (j, _w, t), v in got.items() if j == i and t == s) - sum(v for (j, _w, t), v in gone.items() if j == i and t == s)) / u.cost[i]
            if k > 0:
                gone[i, of(n), s] += k * u.cost[i]
                for j, v in u.flat.items(): got[j, of(n), s] += v * k
    came = lambda d: path[d]["passive"] if d in path else {}
    out = {}
    for i in {k[0] for k in [*got, *gone]}:
        if str(i).startswith(("COUNT_", "DAYS ", "KNOWN_", "SEASON_SCORE", "DUNGEON", "TP_", "COMM_", "HUNT_SPENT", "BINGO_", "ISLAND_SHOP", "ING_CAP", "SHOP_LOT", "MYST_", "MERCH_")):
            continue
        table = lambda book: {w: [round(sum(v for (j, x, t), v in book.items() if j == i and x == w and t == s), 2) for s in bounds] for w in {k[1] for k in book if k[0] == i}}
        a, b = table(got), table(gone)
        total = came(last).get(i, 0.0)
        out[str(i)] = dict(name=OWN.get(str(i)) or (M["items"].get(i[6:], i) + " (set shards)" if str(i).startswith("SHARD_") else None) or M["items"].get(str(i), str(i)), came=round(total, 1), held=round(path[last]["have"].get(i, 0.0), 1), start=round(c.have.get(i, 0.0), 1), sources=a, sinks=b,
                           not_placed=round(total - sum(map(sum, a.values())), 1))
    # what the Dawnium of the Trading Post was paid for, before tax
    sold = collections.defaultdict(float)
    for n, days in used.items():
        if n.startswith("sell "):
            u = c.uses[n]
            sold[M["items"].get(str(next(iter(u.cost))), str(next(iter(u.cost))))] += sum(u.flat.values()) * sum(k for d, k in days.items() if d <= last)
    c.strength.close()
    whose = lots(c, run, spent, last)
    for i, x in whose.items():
        if str(i) in out:
            out[str(i)]["lots"] = x
    keep, short, offers = merchant(c, run, last, old.get("prices") or {"days": [last], "shadow": []})
    with open(os.path.join(ROOT, "plans", "resource_map.json"), "w", encoding="utf-8") as f:
        json.dump(dict(plan=os.path.basename(sys.argv[1]), last=last, seasons={str(s): b for s, b in bounds.items()}, items=out, sold=dict(sold), merchant=dict(item="2", until="today's Destiny Fruit is thrown", days=keep, short=short, offers=offers)), f, ensure_ascii=False)
    short_n = lambda x: f"{x / 1e9:.1f}B" if abs(x) >= 1e9 else f"{x / 1e6:.1f}M" if abs(x) >= 1e6 else f"{x / 1e3:.1f}K" if abs(x) >= 1e4 else f"{x:.0f}"
    line = lambda book, total: ", ".join(f"{w} {100 * sum(v) / total:.0f}%" for w, v in sorted(book.items(), key=lambda x: -sum(x[1]))[:7] if sum(v) / total >= 0.005) if total else ""
    rows = [f"# Where every resource comes from and goes\n\nPlan `{os.path.basename(sys.argv[1])}`, days {c.first} to {last}. Written by `python scripts\\resource_map.py <plan>`; all numbers per season are in `plans\\resource_map.json`.\n",
            "| Resource | Comes in | Left over | Comes from | Goes to |", "| --- | --- | --- | --- | --- |"]
    for x in sorted(out.values(), key=lambda x: x["name"]):
        if x["came"] > 0:
            spent = sum(map(sum, x["sinks"].values()))
            rows.append(f"| {x['name']} | {short_n(x['came'])} | {100 * x['held'] / x['came']:.0f}% | {line(x['sources'], x['came'])}{'; not placed ' + format(100 * x['not_placed'] / x['came'], '.0f') + '%' if abs(x['not_placed']) > 0.01 * x['came'] else ''} | {line(x['sinks'], spent) or 'nothing'} |")
    rows.insert(1, "Sold on the Trading Post, by what it brought in: " + ", ".join(f"{w} {100 * v / sum(sold.values()):.0f}%" for w, v in sorted(sold.items(), key=lambda x: -x[1])[:12]) + ".\n")
    # what waits in the bag and for what, in the middle of each season and now
    rows.append("\n# Keep or spend\n\nKept = the plan needs it later and what comes in by then does not cover it. Spare = no step of the plan takes it.\n")
    for d in sorted({c.first, *((a + b) // 2 for a, b in bounds.values())}):
        rows += [f"\nEvening of day {d}\n", "| Resource | In the bag | Kept | For | Spare |", "| --- | --- | --- | --- | --- |"]
        for i, x in sorted(out.items(), key=lambda x: x[1]["name"]):
            here = [q for q in x.get("lots", []) if q[0] <= d and (q[1] > d or not q[1])]
            bag, free = sum(q[3] for q in here), sum(q[3] for q in here if not q[1])
            use = collections.defaultdict(lambda: [0.0, 10 ** 6])
            for _a, b, w, v in here:
                if b:
                    use[w] = [use[w][0] + v, min(use[w][1], b)]
            if bag >= 1:
                rows.append(f"| {x['name']} | {short_n(bag)} | {short_n(bag - free)} | {', '.join(f'{w} {short_n(v)} (from day {b})' for w, (v, b) in sorted(use.items(), key=lambda q: q[1][1])[:4])} | {short_n(free)} |")
    a_day = sorted(set(keep.values()))
    rows.append(f"\nMysterious and travelling merchants: throw the day's Destiny Fruit before spending its Dawnium, and have the price of the dearest offer worth buying at hand until then: {', '.join(f'{v:,} from day {min(d for d in keep if keep[d] >= v)}' for v in a_day) or 'nothing'}. Days on which less passes through the bag: {', '.join(map(str, short)) or 'none'}.")
    with open(os.path.join(ROOT, "notes", "resource_map.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(rows) + "\n")
    print(f"{len(rows) - 4} resources; written notes\\resource_map.md and plans\\resource_map.json")


if __name__ == "__main__":
    main()
