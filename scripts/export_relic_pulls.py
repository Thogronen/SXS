"""Relic pull tables for the Rust engine -> sim_port/data/relic_pulls.json (read by sim_port/rust/src/badges.rs).

    python scripts\\export_relic_pulls.py

Pools TbTreasureGachaInfo, stats TbTreasureInfo + level_props.csv, stars TbTreasureUpgradeInfo (shards are cumulative),
sets TbTreasureSuitInfo, slot levels TbTreasureLevelInfo, odds and guarantees TbRewardRuleInfo + TbRandomRewardInfo,
universal shards TbGameSettings.TreasureSettings, Power weights TbPropCfgInfo. Nothing here is hand-set.
"""
import csv, json, os, sqlite3
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
con = sqlite3.connect("file:" + os.path.join(ROOT, "data", "sxs.db").replace("\\", "/") + "?mode=ro", uri=True)
Q, E = ["Blue", "Purple", "Orange", "Gold"], ["Wind", "Water", "Fire", "Light", "Dark"]
J = json.loads
CONDS = ["FullCollected", "FullThreeStar", "FullMaxStar"]


def rule(rid):
    """One badge's draw table: [kind (0 whole relic, 1 shards), quality, weight, guaranteed after n, count]."""
    ids, w, least = con.execute("select IdList,WeightList,IndexMininum from TbRewardRuleInfo where Id=?", (rid,)).fetchone()
    ids, w, least = J(ids), J(w), J(least or "[]") or [0] * len(J(ids))
    out = []
    for i, a, p in zip(ids, w, least):
        q, lo, hi, sel = con.execute("select Quality,MinCount,MaxCount,RandomItemRangeSelector from TbRandomRewardInfo where Id=?", (i,)).fetchone()
        sel = J(sel)
        assert lo == hi and sel["Quality"] == q and sel["MapClassId"] == -1 and sel["IsNeedMet"], (i, lo, hi, sel)
        out.append([int(sel["IsPiece"]), Q.index(q), a, p, lo, sel.get("ElementTypes") or []])
    return out


def main():
    items = {i: (n, q, e) for i, n, q, e in con.execute("select ClassId,Name_en,Quality,ElementType from TbItemInfo")}
    pools, relics = [], {}
    for gid, order, mp, island, sub, cond, ids in con.execute(
            "select ChestGachaId,\"Order\",MapClassId,MainTitle_en,Subtitle_en,Condition,ChestGachaItems from TbTreasureGachaInfo order by \"Order\""):
        ids = J(ids)
        c = J(cond)
        pools.append(dict(id=gid, map=mp, island=island, name=sub, needs=c.get("Ids") or [], relics=ids))
        for x in ids:
            assert x not in relics, x                     # no relic is in two pools
            relics[x] = gid
    used, stat, curves = set(), {}, set()
    rows, skipped = [], []
    # relics from other sources (tasks, Arena) cannot be pulled but fill slots and complete sets, so they are listed too
    for x, lv, st, scale, prop, top, limit in con.execute("select ClassId,LevelPropTypes,StarPropTypes,StarScalePropId,LevelPropId,StarMax,LimitUseCommonMaterial from TbTreasureInfo order by ClassId").fetchall():
        lv, st, ids = J(lv or "[]"), J(st or "[]"), set(J(prop or "{}").values())
        if not (len(lv) == len(st) == 1 and scale == 4005 and len(ids) == 1 and top == 6 and not limit and items[x][1] in Q and items[x][2] in E):
            assert x not in relics, x
            skipped.append(x)
            continue
        used |= {lv[0], st[0]}
        curves |= ids
        rows.append([x, items[x][0], Q.index(items[x][1]), E.index(items[x][2]), ids.pop(), lv[0], st[0]])
    sets, setcurves, spread = [], {}, {}
    for sid, pieces, props, types in con.execute("select ClassId,Treasures,Props,PropTypes from TbTreasureSuitInfo order by ClassId"):
        pieces, props, types = J(pieces), J(props), J(types)
        if not any(p in relics for p in pieces):
            continue                                      # no piece of this set can be pulled
        # a set's pieces can sit in different pools (the Mythic sets of the first three islands do)
        spread[len({relics.get(p) for p in pieces})] = spread.get(len({relics.get(p) for p in pieces}), 0) + 1
        assert list(props) == CONDS and len({items[p][1] for p in pieces}) == 1 and not set(pieces) & set(skipped), sid
        used |= {p for t in types for p in t}
        sets.append([sid, items[sid][0], pieces, [[props[c], t] for c, t in zip(CONDS, types)]])
        setcurves.update({props[c]: 0 for c in CONDS})
    used = sorted(used)
    val, star = {}, {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "level_props.csv"), encoding="utf-8")):
        c, l, p, v = int(r["class_id"]), int(r["level"]), r["prop"], int(r["value_raw"])
        if p not in used:
            continue
        if c in curves:
            val.setdefault(c, {}).setdefault(l, {})[p] = v
        elif c == 4005:
            star.setdefault(l, {})[p] = v
        elif c in setcurves and l == 0:
            stat.setdefault(c, {})[p] = v
    n = max(max(v) for v in val.values())
    cfg = {p: (s, J(b) if b else [], f) for p, s, b, f in con.execute("select PropType,Score,ScoreBase,Float from TbPropCfgInfo")}
    base4 = ["BaseAttack", "BaseDefence", "BaseMaxHp", "BaseSpeed"]
    treasure, slot_add = con.execute("select TreasureSettings,TreasureSlotPropAddRate from TbGameSettings").fetchone()
    treasure = J(treasure)
    cost, uni = [], []
    for q in Q:
        c = con.execute("select PieceCount,Materials from TbTreasureUpgradeInfo where Quality=? order by Star", (q,)).fetchall()
        assert len(c) == 7 and c[5][0] == c[6][0]          # the last star takes universal shards only
        cost.append([x[0] for x in c[:6]])
        m = J(c[6][1])
        item, award = treasure["CommonMaterial2Piece"][q], treasure["PieceSplitSetting"][q]
        assert list(m) == [str(item["ItemClassId"])] and award["Award"] == {str(item["ItemClassId"]): 1} and item["Item2PieceCount"] == 1
        uni.append([m[str(item["ItemClassId"])], award["GroupCount"], item["ItemClassId"]])
    badges = []
    for item in (301, 302, 303, 304, 311):
        chests = con.execute("select ClassId,CostItems,RewardRules,GachaRewardOfTimes,GachaTimesOfReward from TbChestInfo where CostItems like ?", ('{"%d":%%' % item,)).fetchall()
        assert len(chests) == (5 if item == 311 else 1)
        rules = []
        for _, c, rr, first, times in chests:
            rr = J(rr)
            assert len(rr) == 1 and list(J(c)) == [str(item)]
            r = rule(rr[0])
            el = {tuple(x.pop()) for x in r}
            assert all(len(k) == (1 if item == 311 else 0) for k in el) and len(el) == 1
            f = -1
            if first:                                      # the first pull ever with this badge
                assert J(times) == [1]
                w = [x[2] for x in rule(J(first)[0][0])]
                assert sum(1 for x in w if x) == 1
                f = next(i for i, x in enumerate(w) if x)
            rules.append((r, f, J(c)[str(item)]))
        assert all(x == rules[0] for x in rules)           # the five elements share one table
        r, f, per = rules[0]
        badges.append(dict(item=item, name=items[item][0], per=per, first=f, draws=r, element=item == 311))
    published = {}
    for g, q, k, p in con.execute("select GachaType,Quality,GroupType,PityProbability from TbGachaPityProbabilityInfo where GachaType like '%Treasure'"):
        if k in ("Treasure", "TreasurePiece"):
            published.setdefault(g, {})[f"{int(k != 'Treasure')}{Q.index(q)}"] = p / 10000
    out = dict(props=used, float=[int(bool(cfg[p][2])) for p in used],
               power=[[cfg[p][0], cfg[p][1]] for p in used], base_power=[[b, cfg[b][0]] for b in base4],
               curves={str(c): [[v[l].get(p, 0) for p in used] for l in range(1, n + 1)] for c, v in sorted(val.items())},
               stars=[[star[k].get(p, 0) for p in used] for k in range(7)], slot_add=slot_add,
               pools=pools, relics=rows, sets=[[a, b, c, [[[used.index(p), stat[i][p]] for p in t] for i, t in z]] for a, b, c, z in sets],
               cost=cost, universal=uni, badges=badges, published=[published[g] for g in ("BlueTreasure", "PurpleTreasure", "OrangeTreasure", "GoldTreasure", "FireTreasure")],
               caps=dict(con.execute("select SubRank,max(TreasureLevel) from TbSystemLevelLimitInfo group by SubRank order by 2").fetchall()),
               levels=[[l, {k: v for k, v in J(m).items()}] for l, m in con.execute("select Level,Materials from TbTreasureLevelInfo order by Level")])
    path = os.path.join(ROOT, "sim_port", "data", "relic_pulls.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(path, os.path.getsize(path) // 1024, "KB;", len(pools), "pools", len(rows), "relics", len(sets), "sets", len(used), "stats", n, "levels")
    print("sets by number of pools:", spread, "| relics left out:", len(skipped), skipped[:8])
    print([b["draws"] for b in badges], [b["first"] for b in badges], [b["per"] for b in badges])


if __name__ == "__main__":
    main()
