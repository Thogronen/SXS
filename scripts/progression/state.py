"""Unified player/bot State object for the progression engine (M2)."""
from dataclasses import dataclass, field
from typing import Dict, Set, Any


# Standard item IDs (from TbItemInfo / planner.py)
ROLLA = 1
DAWN = 2
STELL = 110
ORE = 41300
REFINED = 41301
BE = 42200
SAND = 41400
RARE_SAND = 41401
STAMINA = 57


@dataclass
class State:
    day: int = 1
    hour: int = 0
    level: int = 1
    level_cap: int = 0            # 0 = unknown
    xp: float = 0.0
    rank: str = "NoRank"
    sub_idx: int = 0
    power: float = 0.0
    cls: str = "Fashi"
    gear_up: int = 0
    slot_lv: int = 1
    stamina: float = 150.0
    bed_xp: float = 0.0
    bed_cap_xp: float = 0.0
    cart_stored_hours: float = 0.0
    goddess_statues: int = 0
    lost_statues: int = 0
    cleared_regions: Set[tuple] = field(default_factory=set)
    inv: Dict[int, float] = field(default_factory=dict)
    reserves: Dict[int, float] = field(default_factory=dict)
    tools: Dict[str, int] = field(default_factory=lambda: {"Iron Hammer": 0, "Gold Pickaxe": 0, "Worn Knuckles": 0, "Sand Shovel": 0})
    season: int = 1
    bless_levels: Dict[str, int] = field(default_factory=lambda: {"player": 0, "equip": 0, "skill": 0, "pet": 0, "relic": 0})
    gameplay_score: float = 0.0
    gear_score: float = 0.0
    refreshes_used_today: int = 0
    daily_dungeon_remain: int = 2
    dailies_done: Set[str] = field(default_factory=set)
    extra: Dict[str, Any] = field(default_factory=dict)

    @property
    def at_level_cap(self) -> bool:
        return self.level_cap > 0 and self.level >= self.level_cap

    def have(self, item_id: int) -> float:
        return float(self.inv.get(item_id, 0.0))

    def spare(self, item_id: int) -> float:
        return max(0.0, self.have(item_id) - float(self.reserves.get(item_id, 0.0)))

    @classmethod
    def from_planner(cls, p: Any) -> "State":
        """Build a State snapshot directly from a scripts.planner.Planner instance."""
        inv = {int(k): float(v) for k, v in p.inv.items()}
        inv[STAMINA] = float(p.stamina)
        reserves = {int(k): float(v) for k, v in p.reserve().items()}
        return cls(
            day=int(p.day),
            hour=int(p.hour),
            level=int(p.level),
            level_cap=int(p.caps()["player_level"]),
            xp=float(p.xp),
            rank=str(p.sub),
            sub_idx=int(p.idx),
            power=float(p.power()),
            cls="Fashi",
            gear_up=int(p.up),
            slot_lv=int(p.slot),
            stamina=float(p.stamina),
            bed_xp=float(p.bed_store),
            bed_cap_xp=float(p.bed_rate() * 36.0),
            goddess_statues=int(p.goddess),
            lost_statues=int(p.lost_statues),
            cleared_regions=set(p.cleared),
            inv=inv,
            reserves=reserves,
        )

    @classmethod
    def from_profile(cls, prof: Dict[str, Any], server_day: int = 1, hour: int = 12) -> "State":
        """Build a State snapshot from a validated sxs-profile JSON (e.g. data/megane_lv66_profile.json)."""
        ch = prof.get("character") or {}
        st = prof.get("stats") or {}
        raw_inv = prof.get("inventory") or {}
        inv = {int(k): float(v) for k, v in raw_inv.items() if str(k).isdigit()}
        return cls(
            day=server_day,
            hour=hour,
            level=int(ch.get("level", 1)),
            rank=str(ch.get("rank") or _rank_guess(int(ch.get("level", 1)))),
            cls=str(ch.get("cls", "Fashi")),
            power=float(st.get("Power", 0.0)),
            inv=inv,
            extra={"name": prof.get("name", "Player"), "stats": st, "pets": prof.get("pets") or {}},
        )


def _rank_guess(level: int) -> str:
    if level <= 10: return "NoRank"
    if level <= 20: return "Blackiron1"
    if level <= 30: return "Blackiron2"
    if level <= 40: return "Blackiron3"
    if level <= 50: return "Bronze1"
    if level <= 60: return "Bronze2"
    if level <= 70: return "Bronze3"
    if level <= 80: return "Silver1"
    if level <= 90: return "Silver2"
    if level <= 100: return "Silver3"
    if level <= 130: return "Gold1"
    if level <= 160: return "Saint1"
    if level <= 190: return "Legend1"
    if level <= 220: return "Angel1"
    return "Godtouched1_1"
