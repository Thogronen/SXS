"""Dynamic Shortfall Resolver (M3).

Zero hardcoded 'do N refreshes at rank X' rules:
  - Always computes spare = balance - reserve.
  - Dynamically compares General Store refresh cost[k] against expected saving(k)
    from decoded_shop_by_rank (weighted up when the item is blocking the current goal).
  - Incorporates Trading Post / Auction arbitrage (decoded_market_guide_table) when
    Dawnium is the bottleneck.
"""
import csv
import os
import sqlite3
from dataclasses import dataclass
from typing import Dict, List, Optional
from .state import State, ROLLA, DAWN, ORE, REFINED, BE, SAND, RARE_SAND, STAMINA
from .words import say

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.path.join(ROOT, "data", "sxs.db")
REFRESH_COSTS_ROLLA = [4000, 8000, 12000, 20000, 30000, 48000, 80000, 120000, 160000, 240000]
ITEM_NAME = {
    ROLLA: "Rolla", DAWN: "Dawnium", ORE: "Raw Ore", REFINED: "Refined Ore",
    BE: "Battle Essence", SAND: "Chrono Sand", RARE_SAND: "Rare Chrono Sand", STAMINA: "Stamina",
}


@dataclass
class ShortfallOption:
    tier: int              # 1=owed free, 2=route/mop-up/melt, 3=shop/refresh/market, 4=wait
    action: str
    how: str
    expected_amount: float
    cost: Dict[int, float]
    time_hours: float = 0.0
    source: str = "T"
    affordable: bool = True
    score: float = 0.0


class ShortfallResolver:
    def __init__(self, db_path: str = DB_PATH):
        self.shop_by_rank: Dict[str, dict] = {}
        self.load_tables(db_path)

    def load_tables(self, db_path: str) -> None:
        if os.path.exists(db_path):
            con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            try:
                cur = con.execute("SELECT * FROM decoded_shop_by_rank")
                cols = [d[0].lstrip("\ufeff") for d in cur.description]
                for row in cur.fetchall():
                    d = dict(zip(cols, row))
                    self.shop_by_rank[d["rank"]] = d
            except Exception:
                pass
            con.close()

    def _dynamic_refresh_advice(self, s: State, item_id: int, blocking: bool) -> Optional[ShortfallOption]:
        """Compute dynamically whether the NEXT General Store (Shop 1) refresh is worth doing right now."""
        if s.refreshes_used_today >= len(REFRESH_COSTS_ROLLA):
            return None
        row = self.shop_by_rank.get(s.rank)
        if not row:
            return None
        next_cost_r = REFRESH_COSTS_ROLLA[s.refreshes_used_today]
        stamina_r = float(row.get("stamina_R") or 804.0)
        saving_r = float(row.get("exp_saving_per_refresh_R") or 0.0)
        spare_r = s.spare(ROLLA)
        # If the item is actively blocking a goal, weight the value of rolling for it up by 1.35x
        effective_saving_r = saving_r * (1.35 if blocking else 1.0)
        cost_in_s = next_cost_r / stamina_r
        saving_in_s = effective_saving_r / stamina_r

        if spare_r >= next_cost_r and effective_saving_r >= next_cost_r:
            return ShortfallOption(
                tier=3,
                action="refresh_general_store",
                how=say("get.refresh", cost=f"{next_cost_r:,}", item=ITEM_NAME.get(item_id, item_id)),
                expected_amount=effective_saving_r / max(1.0, 10.0),
                cost={ROLLA: next_cost_r},
                source="T+M",
                affordable=True,
                score=effective_saving_r - next_cost_r,
            )
        return None

    def resolve(self, s: State, item_id: int, need: float, blocking: bool = True, shard_price_per_10: float = 300.0) -> List[ShortfallOption]:
        """Return ranked concrete ways to cover `need` units of `item_id` using current State."""
        have = s.have(item_id)
        gap = max(0.0, need - have)
        if gap <= 0:
            return []

        opts: List[ShortfallOption] = []
        nm = ITEM_NAME.get(item_id, f"item {item_id}")

        # Tier 1: free & already owed
        if s.cart_stored_hours > 0 and item_id in (ROLLA, ORE, BE, SAND):
            opts.append(ShortfallOption(
                tier=1, action="claim_cart",
                how=say("get.cart", hours=f"{s.cart_stored_hours:.0f}", item=nm),
                expected_amount=gap * 0.25, cost={}, source="T", score=1000.0,
            ))

        # Tier 2: Mop-up / melting
        if item_id == REFINED:
            if s.tools.get("Iron Hammer", 0) > 0:
                opts.append(ShortfallOption(
                    tier=2, action="mop_up_ore",
                    how=say("get.hammer.refined", n=s.tools["Iron Hammer"]),
                    expected_amount=s.tools["Iron Hammer"] * 12.0, cost={}, source="T", score=800.0,
                ))
            opts.append(ShortfallOption(
                tier=2, action="melt_spare_gear",
                how=say("get.melt"),
                expected_amount=gap * 0.3, cost={}, source="T+M", score=700.0,
            ))
        elif item_id == ORE and s.tools.get("Iron Hammer", 0) > 0:
            opts.append(ShortfallOption(
                tier=2, action="mop_up_ore",
                how=say("get.hammer.ore", n=s.tools["Iron Hammer"]),
                expected_amount=gap * 0.5, cost={}, source="T+M", score=800.0,
            ))
        elif item_id == ROLLA and s.tools.get("Gold Pickaxe", 0) > 0:
            opts.append(ShortfallOption(
                tier=2, action="mop_up_rolla",
                how=say("get.pickaxe", n=s.tools["Gold Pickaxe"]),
                expected_amount=gap * 0.5, cost={}, source="T+M", score=800.0,
            ))
        elif item_id in (SAND, RARE_SAND) and s.tools.get("Sand Shovel", 0) > 0:
            opts.append(ShortfallOption(
                tier=2, action="mop_up_sand",
                how=say("get.shovel", n=s.tools["Sand Shovel"]),
                expected_amount=gap * 0.5, cost={}, source="T+M", score=800.0,
            ))

        # Tier 3: Shops & dynamic refresh evaluation
        if item_id == REFINED:
            d_cost = gap
            aff = s.spare(DAWN) >= d_cost
            opts.append(ShortfallOption(
                tier=3, action="buy_vault_refined_ore",
                how=say("get.vault_ore", n=f"{int(gap):,}"),
                expected_amount=gap, cost={DAWN: d_cost}, source="T", affordable=aff,
                score=600.0 if aff else 200.0,
            ))

        if item_id in (ORE, BE, SAND, RARE_SAND):
            ref = self._dynamic_refresh_advice(s, item_id, blocking=blocking)
            if ref:
                opts.append(ref)

        if item_id == DAWN:
            max_junk_bid = int(1.8 * shard_price_per_10)
            opts.append(ShortfallOption(
                tier=3, action="sell_shards_or_flip_junk",
                how=say("get.sell"),
                expected_amount=gap, cost={}, source="T+M", affordable=True, score=650.0,
            ))

        # Tier 4: Wait / regenerate
        if item_id == STAMINA:
            hrs = max(1.0, gap / 5.0)
            opts.append(ShortfallOption(
                tier=4, action="wait_stamina",
                how=say("get.wait_stamina", hours=f"{hrs:.0f}", n=int(gap)),
                expected_amount=gap, cost={}, time_hours=hrs, source="T", score=100.0,
            ))
        else:
            opts.append(ShortfallOption(
                tier=4, action="wait_reset",
                how=say("get.wait", n=f"{int(gap):,}", item=nm),
                expected_amount=gap, cost={}, time_hours=24.0, source="A", score=50.0,
            ))

        opts.sort(key=lambda o: (o.tier if o.affordable else o.tier + 2, -o.score))
        return opts
