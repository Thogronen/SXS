"""Chaos Invasion: its Chaos Crystals and the shop that takes them, with the relics that raise production."""
import json, os, sqlite3
from ..frame import Ladder, Step, Use
from ..tables import FOLLOWED, FRUIT, M, ORE, ROLLA, ROOT, SUB, amounts
from .cart import NAMES

STAR = [120, 240, 420, 660, 960]        # shards for each star; a copy is 60 (walk.rs `income_star`)


def add(c, start):
    path = os.path.join(ROOT, "data", "sxs.db")
    if not os.path.exists(path):
        return
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        cfg = json.loads(db.execute("SELECT DemonInvade FROM TbGameSettings").fetchone()[0])
        shop, crystal = int(cfg["ShopId"]), int(cfg["DemonKingBreathItemId"])
        days = db.execute("SELECT * FROM TbPeriodicActivityInfo WHERE ActivityType = 'DemonInvade'")
        days = float(dict(zip([x[0] for x in days.description], days.fetchone()))["PeriodDuration"]) / 1440.0
        paid = lambda rule: [(int(i), float(n)) for ids, ns in db.execute("SELECT IdList, CountList FROM TbRewardRuleInfo WHERE Id = ?", (rule,))
                             for i, n in zip(json.loads(ids), json.loads(ns))]
        rank = int(c.config.get("rank_bracket", 100))
        band = [json.loads(r) for a, b, r in db.execute("SELECT RankStart, RankEnd, Reward FROM TbDemonKingTopInfo") if a <= rank and (rank <= b or b < 0)][0]
        won = paid(int(cfg["ChallengeAwardRuleId"])) + [x for r in band for x in paid(r)]
        groups = json.loads(db.execute("SELECT GroupIdList FROM TbShopInfo WHERE Id = ?", (shop,)).fetchone()[0])
        goods = {}
        for g in groups:
            ids = json.loads(db.execute("SELECT ShopGoodsList FROM TbShopGoodsGroupInfo WHERE GroupId = ?", (g,)).fetchone()[0])
            goods[g] = [db.execute("SELECT Id, ItemId, Count, OriginalPrice, Inventory, TotalBuyCountLimit, Condition FROM TbShopGoodsInfo WHERE Id = ? AND Currency = ?",
                                   (i, crystal)).fetchone() for i in ids]
    finally:
        db.close()

    # one challenge pays; the rank is the one the user sets (--rank-bracket). Level 10 and day 2 open it (TbFunctionLimitInfo)
    for i, v in amounts(won, extra={crystal}).items():
        c.income(i, v / days, ("level", 10))

    held = (start.get("real") or {}).get("income_relics") or {}
    cart = lambda item, n: (lambda lv: sum(s.flow.get(item, 0.0) for s in c.ladders[f"cart {NAMES[n]}"].steps[:lv.get(f"cart {NAMES[n]}", 0)]))
    base = {"HangUpRoughStoneAddPercent": (ORE, cart(ORE, 3)), "HangUpMoneyAddPercent": (ROLLA, cart(ROLLA, 2)),
            "HangUpFateFruitAddPercent": (FRUIT, lambda lv: float(M["travel"]["fruit_hour"]) * 24.0)}
    for g, rows in goods.items():
        for row in filter(None, rows):
            gid, item, count, price, stock, limit, cond = row
            cond = json.loads(cond) if cond else {}
            sub = cond.get("SubRank") or cond.get("From")
            if sub and sub not in SUB:
                continue
            needs = [("rank", SUB[sub])] if sub else []
            relic = M["income_relics"].get(str(item))
            if relic and relic["prop"] in base and limit > 0:
                # each copy is a star or part of one; the share adds to the Cart's own output (percentages of one kind add up)
                share = [0.0] + [relic["stars"][sum(n * 60 >= s for s in STAR)] for n in range(1, int(limit) + 1)]
                i, per_day = base[relic["prop"]]
                name = f"income relic {item}"
                c.ladders[name] = Ladder(name, min(int(held.get(str(item), 0)), int(limit)), [
                    Step(cost={crystal: float(price)}, flow={i: b - a} if b > a else {}, needs=needs) for a, b in zip(share, share[1:])], factor=per_day)
                continue
            got = amounts([(item, count)])
            if got and stock > 0:
                # a rank sees its own cart only; the lower ones cost the same and pay less, so one limit for all is enough
                c.uses[f"chaos shop {gid}"] = Use(f"Chaos Invasion shop {item}", cost={crystal: float(price)}, flat=got, needs=needs + [("level", 10)],
                                                  group_cap=f"chaos shop {g}", group_period="monthly", group_limit=float(stock) * int(30 / days))
    c.limit("Chaos Invasion: one paid challenge every two weeks; its shop's stock per invasion, 15 copies of each relic", "TbPeriodicActivityInfo / TbShopInfo 102")
