"""Turn work/grid into the strategy tables (work/tables.md), data/buy_limits.csv and the fixed buy lists
(work/lists/<class>_<level>.tsv, used by the "list" strategy).  python scripts/spend/analyze.py
"""
import collections, csv, glob, json, os, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work")
ROOT = os.path.dirname(os.path.dirname(HERE))
DAYS = [30, 60, 90, 120, 150, 180]
CLASSES = ["mage", "warrior"]
LEVELS = ["low", "std", "high"]
NAMES = {
    "planner": "planner's own choices", "know": "planner, knows every day's offers", "planner_shards": "planner + sell spare shards",
    "relics_all": "sell everything, Dawnium into relics", "gems_all": "sell everything, Dawnium into gems",
    "relics_only": "relics only, normal selling", "gems_only": "gems only, normal selling",
    "relics_shards": "relics only + sell spare shards", "gems_shards": "gems only + sell spare shards",
    "list": "fixed buy list + sell spare shards",
}
BAND = 1.03   # a price within 3% of the limit counts as at the limit
TAX = 0.10    # the lowest bracket (sales up to 5,000 Dawnium)


def rows(path):
    return [json.loads(x) for x in open(path, encoding="utf-8")]


def load():
    runs = {}
    for f in glob.glob(os.path.join(WORK, "grid", "*.jsonl")):
        if not os.path.exists(f + ".done"):
            continue
        base = os.path.basename(f)[:-6]
        cls, level, rest = base.split("_", 2)
        name, seed = rest.rsplit("_", 1)
        runs[cls, level, name, seed] = {r["day"]: r for r in rows(f)}
    return runs


def pct(x):
    return f"{x * 100:+.1f}%"


def strategy_tables(runs):
    out = []
    names = [n for n in NAMES if any(k[2] == n for k in runs)]
    for cls in CLASSES:
        for level in LEVELS:
            base = {k[3]: v for k, v in runs.items() if k[:3] == (cls, level, "planner")}
            if not base:
                continue
            out.append(f"\n### {cls.title()}, {level} income ({len(base)} shop worlds)\n")
            out.append("Power against the planner's own choices in the same world: mean difference (sd between worlds).\n")
            out.append("| Strategy | " + " | ".join(f"day {d}" for d in DAYS) + " | monster level beaten d120 / d180 | Dawnium received by d120 |")
            out.append("|---|" + "---|" * (len(DAYS) + 2))
            out.append("| planner's Power | " + " | ".join(f"{st.mean(v[d]['power'] for v in base.values()) / 1e6:.2f} M (sd {st.pstdev(v[d]['power'] for v in base.values()) / st.mean(v[d]['power'] for v in base.values()) * 100:.1f}%)" for d in DAYS)
                       + f" | {st.mean(v[120]['strength'] for v in base.values()):.0f} / {st.mean(v[180]['strength'] for v in base.values()):.0f} | {st.mean(v[120]['got'] for v in base.values()):,.0f} |")
            for n in names:
                if n == "planner":
                    continue
                mine = {k[3]: v for k, v in runs.items() if k[:3] == (cls, level, n)}
                both = sorted(set(mine) & set(base))
                if not both:
                    continue
                cells = []
                for d in DAYS:
                    diff = [mine[s][d]["power"] / base[s][d]["power"] - 1 for s in both]
                    cells.append(f"{pct(st.mean(diff))} ({st.pstdev(diff) * 100:.1f})")
                out.append(f"| {NAMES[n]} | " + " | ".join(cells)
                           + f" | {st.mean(mine[s][120]['strength'] for s in both):.0f} / {st.mean(mine[s][180]['strength'] for s in both):.0f} | {st.mean(mine[s][120]['got'] for s in both):,.0f} |")
    out.append("\n### How far the same run drifts when nudged (even-spread shops, 0 to 100 extra Dawnium at the start)\n")
    out.append("Highest minus lowest Power over six nudges, as a share of the mean.\n")
    out.append("| Class | " + " | ".join(f"day {d}" for d in DAYS) + " |\n|---|" + "---|" * len(DAYS))
    for cls in CLASSES:
        mine = [v for k, v in runs.items() if k[:3] == (cls, "std", "nudge")]
        if mine:
            out.append(f"| {cls.title()} | " + " | ".join(f"{(max(v[d]['power'] for v in mine) - min(v[d]['power'] for v in mine)) / st.mean(v[d]['power'] for v in mine) * 100:.1f}%" for d in DAYS) + " |")
    return "\n".join(out) + "\n"


def samples(runs, cls, level):
    """Per rank (in the order reached): the dumps of the planner's runs."""
    got = collections.OrderedDict()
    for k, v in sorted(runs.items()):
        if k[:3] != (cls, level, "dump"):
            continue
        for d in sorted(v):
            r = v[d]
            if r.get("worth") and r.get("rate", 0) > 0:
                got.setdefault(r["rank"], []).append(r)
    order = sorted(got, key=lambda rank: min(r["day"] for r in got[rank]))
    return collections.OrderedDict((rank, got[rank]) for rank in order)


def fmt(x):
    if x >= 100:
        return f"{x:.0f}"
    return f"{x:.2f}".rstrip("0").rstrip(".") if x < 10 else f"{x:.1f}"


def offers_by_shop(model, rank):
    mult = next(r["mult"] for r in model["ranks"] if r["name"] == rank)
    shops = {"daily": "daily shop", "merchant": "travelling merchant", "visit": "home visit", "quick": "quick buy"}
    out = collections.defaultdict(dict)   # (shop, item) -> unit price -> "n for p"
    for o in model["dawnium_offers"]:
        if o["kind"] == "quick":
            count = o["count"] * (mult if o.get("ranked") else 1)
            steps = o["ladder"]
        else:
            count, steps = o["count"], [[o["price"], 1]]
        for price, _ in steps:
            out[shops[o["kind"]], o["item"]][price / count] = f"{count:g} for {price:g}"
    return out


def verdict_rows(runs, cls, level, model):
    items = model["items"]
    name = lambda i: items.get(str(i), f"item {i}")
    market = {x[0]: x for x in model["market"]["items"]}
    out = []
    for rank, rs in samples(runs, cls, level).items():
        day = min(r["day"] for r in rs)
        worth = collections.defaultdict(list)
        dish = collections.defaultdict(list)
        for r in rs:
            for i, _, p in r["worth"]:
                worth[i].append(p / r["rate"])
            seen = dict(r["dish"])
            for i, x in market.items():
                if x[2] == "CookingMaterial":
                    dish[i].append(seen.get(i, 0.0))
        lim = {i: st.median(v) for i, v in worth.items()}
        lasting = {i: sum(x > 0 for x in v) / len(v) for i, v in worth.items()}

        def add(shop, item, verdict, limit, currency, sell, reason):
            if name(item).isascii():
                out.append(dict(rank=rank, level=level, cls=cls, shop=shop, item=item, name=name(item), verdict=verdict,
                                limit=limit, currency=currency, sell=sell, reason=reason, day=day))

        # Dawnium shops
        for (shop, item), prices in sorted(offers_by_shop(model, rank).items()):
            L = lim.get(item, 0.0)
            lots = ", ".join(prices[p] for p in sorted(prices))
            ok = [prices[p] for p in sorted(prices) if p <= L * BAND]
            if L <= 0:
                add(shop, item, "skip", "", "Dawnium", "", f"adds no Power in the model (offered {lots})")
            elif max(prices) <= L * BAND:
                add(shop, item, "always buy", fmt(L), "Dawnium", "", f"every price offered ({lots}) is at or under the limit per unit")
            elif not ok:
                add(shop, item, "skip", fmt(L), "Dawnium", "", f"cheapest price ({prices[min(prices)]}) is over the limit per unit")
            else:
                add(shop, item, "buy up to", fmt(L), "Dawnium", "", f"worth it at {', '.join(ok)}; not above")
        # Trading Post
        for i, x in sorted(market.items()):
            _, nm, kind, std, lo, hi, opens = x[:7]
            if opens > day:
                continue
            if kind == "CookingMaterial":
                L, why = st.median(dish[i]) * std, "as an ingredient of a known dish"
            elif kind == "Gem":
                L, why = lim.get(i, 0.0), "kept and socketed"
            elif kind == "CommonEquipPiece" and std == 25 and i != 41302:
                L, why = lim.get(701, 0.0), "while a gear slot still lacks its Mythic piece of the current dungeon; after that sell"
            else:
                add("Trading Post", i, "not tested", "", "Dawnium", "", "the planner does not value this item")
                continue
            sell = L / (1 - TAX)
            sell_text = "any price" if sell <= lo else ("keep" if sell > hi else fmt(sell))
            if L >= std:
                v, reason = "buy up to", f"worth buying at standard ({std:g}) {why}"
            elif L >= lo:
                v, reason = "buy up to", f"only below standard ({std:g}); {why}"
            else:
                v, reason = "skip", f"worth less than the lowest price ({lo:g}) {why}"
            add("Trading Post", i, v, fmt(L) if L > 0 else "", "Dawnium", sell_text, reason)
        # Rolla and token shops
        rolla = st.median(r["rolla"] for r in rs)
        lines = collections.defaultdict(list)   # (shop, item, n, price, currency) -> power of the line
        for r in rs:
            for shop, item, _, n, price, cur, power in r["shops"]:
                lines[shop, item, n, price, cur].append(power / r["rate"] if shop == "general shop" else power)
        token = collections.defaultdict(list)
        for (shop, item, n, price, cur), v in lines.items():
            if shop != "general shop":
                token[shop, cur].append((st.median(v) / price, item, n, price))
        for (shop, item, n, price, cur), v in sorted(lines.items()):
            if shop != "general shop":
                continue
            unit = price / n
            gain = st.median(worth_of(rs, item))
            limit = gain / rolla if rolla > 0 else 0.0
            if gain <= 0:
                add(shop, item, "skip", "", "Rolla", "", "adds no Power now (already covered by free income, or not modelled)")
            elif rolla <= 0:
                add(shop, item, "always buy", "", "Rolla", "", "Rolla has nothing left to buy that adds Power")
            elif unit <= limit * BAND:
                add(shop, item, "always buy", fmt(limit), "Rolla", "", f"{n:g} for {price:g} Rolla is under the limit per unit")
            else:
                add(shop, item, "skip", fmt(limit), "Rolla", "", f"{n:g} for {price:g} Rolla is over the limit per unit")
        for (shop, cur), offered in sorted(token.items()):
            offered.sort(reverse=True)
            good = [o for o in offered if o[0] > 0]
            done = set()
            for place, (v, item, n, price) in enumerate(offered):
                if (item, price) in done:
                    continue
                done.add((item, price))
                if v <= 0:
                    add(shop, item, "skip", "", name(cur), "", "adds no Power now")
                else:
                    add(shop, item, "buy" if place < 3 else "buy with tokens left over", fmt(price / n), name(cur), "",
                        f"number {place + 1} of {len(good)} useful lines by Power per token ({n:g} for {price:g})")
    return out


def worth_of(rs, item):
    return [next((p for i, _, p in r["worth"] if i == item), None) if any(i == item for i, _, _ in r["worth"]) else
            next((p / n for _, i, _, n, _, _, p in r["shops"] if i == item and n), 0.0) for r in rs]


def merge(a, b):
    """One row where both classes agree."""
    key = lambda r: (r["rank"], r["level"], r["shop"], r["item"], r["currency"])
    other = {key(r): r for r in b}
    out = []
    for r in a:
        o = other.pop(key(r), None)
        close = o and o["verdict"] == r["verdict"] and close_to(o["limit"], r["limit"])
        if close:
            out.append(dict(r, cls="both"))
        else:
            out.append(r)
            if o:
                out.append(o)
    return out + list(other.values())


def close_to(a, b):
    if a == b:
        return True
    try:
        return abs(float(a) - float(b)) <= 0.15 * max(float(a), float(b))
    except ValueError:
        return False


def main():
    runs = load()
    print(len(runs), "runs")
    open(os.path.join(WORK, "tables.md"), "w", encoding="utf-8").write(strategy_tables(runs))
    os.makedirs(os.path.join(WORK, "lists"), exist_ok=True)
    all_rows = []
    for level in LEVELS:
        per = {}
        for cls in CLASSES:
            model = json.load(open(os.path.join(WORK, "models", cls + ".json"), encoding="utf-8"))
            per[cls] = verdict_rows(runs, cls, level, model)
            with open(os.path.join(WORK, "lists", f"{cls}_{level}.tsv"), "w", encoding="utf-8", newline="\n") as f:
                done = {}
                for r in per[cls]:
                    if r["shop"] in ("daily shop", "travelling merchant", "home visit", "quick buy") and r["verdict"] != "skip":
                        done[r["rank"], r["item"]] = max(done.get((r["rank"], r["item"]), 0.0), float(r["limit"]) * BAND)
                for (rank, item), x in done.items():
                    f.write(f"{rank}\t{item}\t{x}\n")
        all_rows += merge(per["mage"], per["warrior"])
    with open(os.path.join(ROOT, "data", "buy_limits.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rank", "budget level", "class", "shop or market", "item id", "name", "verdict", "price limit per unit", "currency", "sell from", "reason"])
        for r in all_rows:
            w.writerow([r["rank"], r["level"], r["cls"], r["shop"], r["item"], r["name"], r["verdict"], r["limit"], r["currency"], r["sell"], r["reason"]])
    print(len(all_rows), "verdict rows")


if __name__ == "__main__":
    main()
