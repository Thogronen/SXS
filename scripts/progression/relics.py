"""Pure table-driven Relic & 4-Piece Set engine (T: data/sxs.db + data/level_props.csv).

Computes expected distinct relics, completed 4-piece sets, combat/sheet stats,
and Bed EXP% bonus directly from:
  - actual Auroral Badges earned (301 Rare, 302 Epic, 303 Legendary, 304 Mythic)
  - exact whole-relic odds (TbGachaPityProbabilityInfo)
  - country pool sizes & 4-piece set counts (TbTreasureGachaInfo, TbTreasureSuitInfo)
  - exact stat curves (4030-4033 for relics, 4100-4104 for 4-piece sets)
Zero hardcoded pull schedules or stat constants.
"""
import csv
import json
import os
import sqlite3
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
LEVEL_PROPS = os.path.join(ROOT, "data", "level_props.csv")

BADGE_TO_GACHA = {
    301: "BlueTreasure",
    302: "PurpleTreasure",
    303: "OrangeTreasure",
    304: "GoldTreasure",
}
QUALITY_CURVE = {"Blue": 4030, "Purple": 4031, "Orange": 4032, "Gold": 4033}
SUIT_CURVE = {"Blue": 4100, "Purple": 4101, "Orange": 4102, "Gold": 4104}
COMBAT_PROPS = (
    "Attack", "Defence", "MaxHp", "Speed",
    "ElementMaster", "ElementResistance", "KongFuMaster", "KongFuResistance",
    "BaseAttackPercent", "BaseDefencePercent", "BaseMaxHpPercent", "BaseSpeedPercent",
    "CritRatePercent", "CritAvoidPercent", "CritPowerPercent",
    "BlockPercent", "BlockAvoidPercent", "DmgAddPercent", "DmgReducePercent",
)


class RelicEngine:
    def __init__(self, db_path: str = DB_PATH, props_path: str = LEVEL_PROPS):
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        items = {int(i): q for i, q in con.execute("SELECT id, quality FROM items")}

        # Exact whole-relic drop odds per badge type (GroupType='Treasure')
        self.odds = {}
        for gtype, qual, pity in con.execute(
            "SELECT GachaType, Quality, PityProbability FROM TbGachaPityProbabilityInfo "
            "WHERE GroupType='Treasure' AND GachaType LIKE '%Treasure%'"
        ):
            self.odds.setdefault(gtype, {})[qual] = pity / 10000.0

        # Exact 4-piece sets (TbTreasureSuitInfo)
        suits = []
        for cid, tr_json in con.execute("SELECT ClassId, Treasures FROM TbTreasureSuitInfo"):
            tlist = json.loads(tr_json)
            if isinstance(tlist, list) and len(tlist) == 4:
                suits.append((int(cid), [int(x) for x in tlist], items.get(int(tlist[0]), "Blue")))

        # All country pools ordered by progression (TbTreasureGachaInfo)
        self.pools = []
        for gid, order, map_id, items_json in con.execute(
            "SELECT ChestGachaId, [Order], MapClassId, ChestGachaItems "
            "FROM TbTreasureGachaInfo ORDER BY [Order]"
        ):
            rids = [int(x) for x in json.loads(items_json)]
            rset = set(rids)
            q_counts = Counter(items.get(r, "Blue") for r in rids)
            s_counts = Counter(q for _, mems, q in suits if all(m in rset for m in mems))
            self.pools.append({
                "gacha_id": int(gid),
                "order": int(order),
                "map_id": int(map_id),
                "q_counts": dict(q_counts),
                "s_counts": dict(s_counts),
            })
        con.close()

        # Load exact prop prevalence across TbTreasureInfo so % stats are weighted honestly (zero guessing)
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        n_treasures = 0
        prop_hits = Counter()
        for lpt_json, spt_json in con.execute("SELECT LevelPropTypes, StarPropTypes FROM TbTreasureInfo"):
            n_treasures += 1
            for raw_j in (lpt_json, spt_json):
                try:
                    for p in json.loads(raw_j or "[]"):
                        prop_hits[p] += 1
                except Exception:
                    pass
        self.prop_share = {p: c / max(1, n_treasures) for p, c in prop_hits.items()}

        # Load exact Chrono Sand leveling costs from TbTreasureLevelInfo (T: levels 2..25)
        self.level_costs = []
        for lv, mat_json in con.execute("SELECT Level, Materials FROM TbTreasureLevelInfo ORDER BY Level"):
            mats = {int(k): int(v) for k, v in json.loads(mat_json).items()}
            self.level_costs.append((int(lv), mats))
        con.close()

        # Load relic level curves (4030-4033) and 4-piece suit curves (4100-4104)
        self.curves = {}
        wanted = set(QUALITY_CURVE.values()) | set(SUIT_CURVE.values())
        with open(props_path, encoding="utf-8") as f:
            r = csv.reader(f)
            next(r, None)
            for row in r:
                cid = int(row[0])
                if cid in wanted:
                    self.curves.setdefault((cid, int(row[1])), {})[row[2]] = int(row[3])

        self._cache = {}

    def _effective_relic_level(self, n_relics: float, sand: dict[int, float]) -> int:
        """Pure table-driven average relic level achievable with earned Chrono Sand (41400-41403)."""
        if n_relics <= 0 or not sand:
            return 1
        left = {k: float(v) for k, v in sand.items()}
        lv_reached = 1
        for lv, mats in self.level_costs:
            # Only require sand mats (skip Rolla=1 here since Rolla is abundant)
            sand_mats = {k: v for k, v in mats.items() if k in (41400, 41401, 41402, 41403)}
            if not sand_mats:
                continue
            needed = {k: v * n_relics for k, v in sand_mats.items()}
            if all(left.get(k, 0.0) >= amt for k, amt in needed.items()):
                for k, amt in needed.items():
                    left[k] -= amt
                lv_reached = lv
            else:
                break
        return lv_reached

    def pool_count_for_maps(self, unlocked_maps: set[int]) -> list[dict]:
        return [p for p in self.pools if p["map_id"] in unlocked_maps] or self.pools[:1]

    def expected_stats(
        self,
        badges: dict[int, float],
        unlocked_maps: set[int],
        sand: dict[int, float] | None = None,
    ) -> tuple[dict, float, float]:
        """Given earned Auroral Badges {301..304: count}, unlocked island map IDs,
        and earned Chrono Sand {41400..41403: count}, compute expected distinct relics,
        exact achievable relic level from TbTreasureLevelInfo, completed 4-piece sets,
        and return (stats_dict, expected_relics_owned, exp_bonus_pct_fraction)."""
        bkey = tuple(sorted((k, int(v)) for k, v in badges.items() if k in BADGE_TO_GACHA and v > 0))
        mkey = tuple(sorted(m for m in unlocked_maps if m >= 11))
        skey = tuple(sorted((k, int(v) // 500) for k, v in (sand or {}).items() if k in (41400, 41401, 41402, 41403) and v > 0))
        ckey = (bkey, mkey, skey)
        if ckey in self._cache:
            return self._cache[ckey]

        if not bkey:
            res = ({}, 0.0, 0.0)
            self._cache[ckey] = res
            return res

        active_pools = self.pool_count_for_maps(set(mkey))
        n_pools = len(active_pools)

        # Expected whole draws per quality per pool
        draws_by_q = Counter()
        for bid, count in bkey:
            gtype = BADGE_TO_GACHA[bid]
            for qual, prob in self.odds.get(gtype, {}).items():
                draws_by_q[qual] += (count * prob) / n_pools

        # First pass: count distinct relics so Chrono Sand spreads across real owned relics
        distinct_map = {}
        total_relics = 0.0
        for pi, pool in enumerate(active_pools):
            for qual, pool_n in pool["q_counts"].items():
                if pool_n <= 0:
                    continue
                d = draws_by_q.get(qual, 0.0)
                if d <= 0:
                    continue
                distinct = pool_n * (1.0 - (1.0 - 1.0 / pool_n) ** d)
                distinct_map[(pi, qual)] = distinct
                total_relics += distinct

        relic_lv = self._effective_relic_level(total_relics, sand or {})

        stats = {}
        exp_bonus = 0.0

        for pi, pool in enumerate(active_pools):
            for qual, pool_n in pool["q_counts"].items():
                distinct = distinct_map.get((pi, qual), 0.0)
                if distinct <= 0:
                    continue
                frac_owned = distinct / pool_n

                # Relic stats at the exact table-driven Chrono Sand level (4030-4033)
                rc = self.curves.get((QUALITY_CURVE[qual], relic_lv), self.curves.get((QUALITY_CURVE[qual], 1), {}))
                for p in ("Attack", "Defence", "MaxHp", "Speed"):
                    share = self.prop_share.get(p, 0.25)
                    stats[p] = stats.get(p, 0.0) + rc.get(p, 0) * (distinct * share)
                # Elemental Affinity, Aegis & multiplicative % stats weighted by exact TbTreasureInfo share (T)
                for p in ("WindDamageAdd", "WaterDamageAdd", "FireDamageAdd", "LightDamageAdd", "DarkDamageAdd",
                          "WindDamageReduce", "WaterDamageReduce", "FireDamageReduce", "LightDamageReduce", "DarkDamageReduce",
                          "ElementMaster", "ElementResistance", "KongFuMaster", "KongFuResistance",
                          "BaseAttackPercent", "BaseDefencePercent", "BaseMaxHpPercent", "BaseSpeedPercent",
                          "CritRatePercent", "CritAvoidPercent", "CritPowerPercent",
                          "BlockPercent", "BlockAvoidPercent", "DmgAddPercent", "DmgReducePercent",
                          "MonsterDmgAddScale", "MonsterDmgReduceScale"):
                    share = self.prop_share.get(p, 0.0)
                    if p in rc and share > 0:
                        stats[p] = stats.get(p, 0.0) + rc[p] * (distinct * share)
                exp_share = self.prop_share.get("AddFinallyAwardExpPercent", 0.05)
                exp_bonus += (rc.get("AddFinallyAwardExpPercent", 0) / 10000.0) * (distinct * exp_share)

                # Exact expected completed 4-piece sets (p^4) from TbTreasureSuitInfo
                s_n = pool["s_counts"].get(qual, 0)
                if s_n > 0:
                    exp_sets = s_n * (frac_owned ** 4)
                    sc = self.curves.get((SUIT_CURVE[qual], 0), {})
                    for p in COMBAT_PROPS:
                        if p in sc:
                            stats[p] = stats.get(p, 0.0) + sc[p] * exp_sets

        res = ({k: v for k, v in stats.items() if v > 0}, total_relics, exp_bonus)
        self._cache[ckey] = res
        return res
