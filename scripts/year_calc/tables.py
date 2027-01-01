"""The decoded tables the systems read, as the builder extracts them, and the items the calculator follows."""
import contextlib, functools, json, os, re, sqlite3

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load(name):
    with open(os.path.join(ROOT, "sim_port", "data", name), encoding="utf-8") as f:
        return json.load(f)


M = load("planner_model.json")
T = load("planner_tables.json")
CONSTS = M["table_rules"]["consts"]
RANKS = [r for r in M["ranks"] if r["level_limit"] < len(M["level_exp"])]
SUB = {r["sub"]: i for i, r in enumerate(RANKS)}
ERAS = [
    "None", "Norank", "Blackiron", "Bronze", "Silver", "Gold",
    "Saint", "Legend", "Angel", "Godtouched1", "Godtouched2", "Godtouched3",
]

# Verified item IDs from sim_port/data/planner_model.json["items"]
ROLLA = 1
DAWN = 2
AFFECTION_TOKEN = 3
SHARD_VOUCHER = 4
GUILD_TOKEN = 5
ARENA_TOKEN = 7
ARENA_TICKET = int(M["arena"]["ticket"])          # one challenge
QUEST_SCROLL = int(M["quest_scroll"]["item"])      # one more commission past the free ones of the day
LUMINIUM = 15
HUNT_ENERGY = 17
STARFALL_ECHO = 20
FATUM_SIGIL = 31
CONTRIBUTION = 52
STAMINA = 57
PRIMOSTAR = 61
BOND_TRINKET = 107
STELLATIE = 110
LUCKY_TICKET = 112
FRUIT = 115
COVENITE = 118
MEMBERSHIP_BADGE = 330
KANSTEIN_CELL = 401
MANA_CLUSTER = 402
BASIC_TREATS = 1500
TEMPORAL_CRYSTAL = 120
ORE = 41300
REFINED = 41301
SAND = 41400
STONE = 42000
WOOD = 42001
ESSENCE = 42200
DIVINECRAFT = 41302                         # Divinecraft Stone (Refinement)
XP = "XP"
AFFINITY_FP = "AFFINITY_FP"
GEM_T1 = "GEM_T1"


def pact(prop, most=None):
    """What the first n levels of the Astral Pact add of one bonus, for every n (TbAstrologicalLevelInfo); a chance ends at `most`."""
    out = [0.0]
    for _lv, _cost, props in M.get("astral_ladder", []):
        out.append(out[-1] + props.get(prop, 0) / 10000.0)
    return out if most is None else [min(x, most) for x in out]


# the bonuses that pay out through what the player does (relics and the Bed's EXP have their own place)
PACT = {
    "ascend": pact("DailyDungeonDropAwardProp", 1.0),       # a dungeon piece comes one quality higher
    "twice": pact("DailyDungeonFinalyAwardProp", 1.0),      # the dungeon's rating reward comes twice
    "gems": pact("GemAwardProp"),
    "tool Rolla": pact("SilverCoinMopUpOutputAddRate"),
    "tool ore": pact("RoughRefineStoneOutputAddRate"),
    "tool sand": pact("SandsOfTimeMopUpOutputAddRate"),
    "tool essence": pact("SkillMaterialOutputAddRate"),
}
MERCH_TOKEN = "MERCH_TOKEN"
MYST_TOKEN = "MYST_TOKEN"
DISH_PTS = "DISH_PTS"
FRUIT_THROWN_TODAY = "FRUIT_THROWN_TODAY"
APPEARANCE_EXP = "APPEARANCE_EXP"

TOOLS = [100, 101, 102, 103]
BADGES = [301, 302, 303, 304, 311]
ISLAND_COINS = sorted({int(x[1]) for x in M.get("island", [])})
SANDS = {41400: 1, 41401: 5, 41402: 25, 41403: 125}  # TbItemMergeInfo
TREATS_XP = {int(i): float(xp) for i, xp in CONSTS.get("treats", [])}  # 1500, 1501, 1502 -> XP
GIFTS_FP = {int(i): float(fp) for i, fp in M.get("gifts", [])}
# Fantomon Ability Tree materials: 4:1 merges per tier (TbItemMergeInfo 1530->1531->1532, 1540->1541->1542, 1550->1551->1552)
TREE_MERGES = {
    1530: (1530, 1.0), 1531: (1530, 4.0), 1532: (1530, 16.0),
    1540: (1540, 1.0), 1541: (1540, 4.0), 1542: (1540, 16.0),
    1550: (1550, 1.0), 1551: (1550, 4.0), 1552: (1550, 16.0),
}
PET_TREE_MATS = {1530, 1540, 1550}
CROPS = {int(k): [(int(i), float(n)) for i, n in v] for k, v in M.get("crops", {}).items()}
PET_ROLL_ITEM = int(M.get("pet_roll", {}).get("item", 107))

# Class badge items (M["classes"]["lines"] is a dict of line_id -> list of step dicts)
CLASS_BADGES = set()
_cls_lines = M.get("classes", {}).get("lines", {})
_cls_iter = _cls_lines.values() if isinstance(_cls_lines, dict) else _cls_lines
for _line in _cls_iter:
    _steps = _line.get("steps", []) if isinstance(_line, dict) else _line
    for _step in _steps:
        if isinstance(_step, dict) and _step.get("badge"):
            CLASS_BADGES.add(int(_step["badge"]))

# Tier-1 gem merge costs (matching sim_port/rust/src/planner/model.rs:514-521)
GEM_LINES = M.get("gems", {}).get("lines", [])
GEM_COST = [1.0]
for _gm in M.get("gems", {}).get("merge", []):
    _need, _mat, _rate = float(_gm[1]), int(_gm[2]), float(_gm[3])
    GEM_COST.append(GEM_COST[-1] + _need * GEM_COST[_mat - 1] / max(_rate, 1e-9))
GEM_ITEM_T1 = {}
for _ln in GEM_LINES:
    for _ti, _tinfo in enumerate(_ln.get("tiers", [])):
        GEM_ITEM_T1[int(_tinfo[0])] = GEM_COST[min(_ti, len(GEM_COST) - 1)]
GEM_ITEMS = set(GEM_ITEM_T1.keys())
GEM_TIER1 = {int(ln["tiers"][0][0]) for ln in GEM_LINES if ln.get("tiers")}
GEM_POOL_T1 = {}
for _pk, _pv in M.get("gems", {}).get("pools", {}).items():
    _ev = sum(GEM_ITEM_T1.get(int(_gi), 1.0) * float(_gp) for _gi, _gp in _pv.items())
    if _ev > 0:
        GEM_POOL_T1[int(_pk)] = _ev

# General Shop unlimited Rolla seasonings (8050..8057, TbShopGoodsInfo 10701..10708)
SEASONINGS = {int(k): float(v) for k, v in M.get("dishes", {}).get("season", [])}

# Permanent-stat dish recipes (7022..7461), finished dishes (7522..7961 -> DISH_PTS), & cooking ingredients
DISH_ITEM_PTS = {
    int(_d["id"]): sum(float(_v) for _v in (_d.get("props") or {}).values()) / 100.0
    for _d in M.get("dishes", {}).get("list", [])
    if sum(float(_v) for _v in (_d.get("props") or {}).values()) > 0
}
# (name, share of its stat a dish still gives, how many of one dish) - TbCookingPropEffectFullInfo; past 30 it is a fifth
DISH_TIERS = [("t1", 1.0, 10.0), ("t2", 0.5, 20.0)]
RECIPES = {
    int(_d["recipe"])
    for _d in M.get("dishes", {}).get("list", [])
    if int(_d.get("recipe", 0)) > 0
}
INGREDIENTS = set()
for _grp in M.get("ingredient_nodes", []):
    for _mp in _grp.get("maps", []):
        for _iid in _mp.get("items", {}):
            if int(_iid) not in SEASONINGS:
                INGREDIENTS.add(int(_iid))
for _iid, _mp, _cnt in M.get("quick_sources", []):
    if int(_iid) not in SEASONINGS:
        INGREDIENTS.add(int(_iid))
for _d in M.get("dishes", {}).get("list", []):
    for _iid, _cnt in _d.get("mats", []):
        if int(_iid) not in SEASONINGS:
            INGREDIENTS.add(int(_iid))

# Chests map: treat-giving & currency chests are converted via expected contents when possible
CHESTS = {int(k): v for k, v in M.get("chests", {}).items()}

# Random gift boxes (53000-53002) map to average affinity FP via gifts table
GIFT_BOX_FP = {}
for _box_id in (53000, 53001, 53002):
    if _box_id in CHESTS:
        _fp = 0.0
        _give = CHESTS[_box_id].get("give", {})
        _pairs = _give.items() if isinstance(_give, dict) else _give
        for _gi, _gn in _pairs:
            _fp += GIFTS_FP.get(int(_gi), 0.0) * float(_gn)
        if _fp > 0:
            GIFT_BOX_FP[_box_id] = _fp

# What an evening counts for in a plan's score: its Power once, its real stats (toughness and damage) twice. U: user, 2027-01-01
WORTH = (1.0, 2.0)

FOLLOWED = {
    ROLLA, DAWN, AFFECTION_TOKEN, SHARD_VOUCHER, GUILD_TOKEN, ARENA_TOKEN,
    LUMINIUM, HUNT_ENERGY, STARFALL_ECHO, FATUM_SIGIL, CONTRIBUTION, STAMINA,
    PRIMOSTAR, BOND_TRINKET, STELLATIE, LUCKY_TICKET, FRUIT, COVENITE, TEMPORAL_CRYSTAL,
    KANSTEIN_CELL, MANA_CLUSTER, BASIC_TREATS,
    ORE, REFINED, SAND, STONE, WOOD, ESSENCE, DIVINECRAFT,
    PET_ROLL_ITEM, QUEST_SCROLL, ARENA_TICKET,
    *TOOLS, *BADGES, *ISLAND_COINS,
    *PET_TREE_MATS, *CLASS_BADGES,
    *INGREDIENTS, *RECIPES,
}


def amounts(pairs, k=1.0, extra=()):
    """{item: amount} of what the calculator follows; sand -> plain Chrono Sand, treats -> Basic Treats, gifts -> Affinity FP."""
    out = {}
    treat_base = TREATS_XP.get(BASIC_TREATS, 10.0) or 10.0
    items = pairs.items() if isinstance(pairs, dict) else pairs
    for i, v in items:
        if not v:
            continue
        i = int(i)
        v = float(v) * k
        if i in extra and i in PRIZES:
            out[i] = out.get(i, 0.0) + v
            continue
        if i in DISH_ITEM_PTS:
            out[DISH_PTS] = out.get(DISH_PTS, 0.0) + v * DISH_ITEM_PTS[i]
            continue
        if i in CROPS:
            for ci, cv in amounts(CROPS[i], v, extra=extra).items():
                out[ci] = out.get(ci, 0.0) + cv
            continue
        if i in TREE_MERGES:
            base_tm, mult_tm = TREE_MERGES[i]
            out[base_tm] = out.get(base_tm, 0.0) + v * mult_tm
            continue
        if i in SANDS:
            i, v = SAND, v * SANDS[i]
        elif i in GIFT_BOX_FP:
            out[AFFINITY_FP] = out.get(AFFINITY_FP, 0.0) + v * GIFT_BOX_FP[i]
            continue
        elif i in GIFTS_FP:
            out[AFFINITY_FP] = out.get(AFFINITY_FP, 0.0) + v * GIFTS_FP[i]
            continue
        elif i in TREATS_XP and i != BASIC_TREATS:
            out[BASIC_TREATS] = out.get(BASIC_TREATS, 0.0) + v * TREATS_XP[i] / treat_base
            continue
        elif i in GEM_POOL_T1:
            out[GEM_T1] = out.get(GEM_T1, 0.0) + v * GEM_POOL_T1[i]
            continue
        elif i in GEM_ITEM_T1:
            out[GEM_T1] = out.get(GEM_T1, 0.0) + v * GEM_ITEM_T1[i]
            continue
        if i in FOLLOWED or i in extra:
            out[i] = out.get(i, 0.0) + v
        elif i in WORTH:            # relics and Technique shards under another name
            what, n = WORTH[i]
            out[what] = out.get(what, 0.0) + v * n
        elif i in CHESTS:
            for ci, cv in chest(i, extra).items():
                out[ci] = out.get(ci, 0.0) + cv * v
    return out


WORTH = {int(i): (int(a), float(n)) for i, (a, n) in M.get("worth", {}).items()}
OWNED = {i for i, (what, _n) in WORTH.items() if what >= 99902 and 60000 <= i < 90000}      # named relics: in a bag they are worn or spare, not a draw to come


def bag(inventory):
    """`amounts` of what an account says it holds."""
    return amounts({i: v for i, v in (inventory or {}).items() if int(i) not in OWNED}, extra=range(43000, 43100))


PRIZES = [int(x[0]) for x in M.get("prizes", [])]        # relics and journals an event gacha lets you pick, each counted for itself
BOXES = {}              # chest with a real choice: [what each choice gives]; it stays in the bag until one is chosen (systems/economy.py)
_OPENED = {}


def chest(i, extra=()):
    """What one chest gives of what the calculator follows: its contents, or itself while its choice is open."""
    key = i, tuple(sorted(extra))
    if key not in _OPENED:
        c, options = CHESTS[i], []
        out = amounts(c.get("give") or {}, extra=extra)
        for o in c.get("choose") or []:
            got = amounts(o, float(c.get("picks") or 0), extra=(*extra, *PRIZES) if i >= 90_000_000 else extra)      # a picked event prize
            if got and got not in options: options.append(got)
        if len(options) > 1:
            BOXES[i] = options
            options = [{i: 1.0}]
        for o in options:
            for k, v in o.items(): out[k] = out.get(k, 0.0) + v
        _OPENED[key] = out
    return _OPENED[key]


def era_day(era):
    return M["era_start"].get(ERAS[era], 10 ** 6) if era < len(ERAS) else 10 ** 6


def _stand_in():
    """The season after the last one with Season Levels in the tables, where the tables have its day: which season is played again
    for it, and how many days later (stand_in.py). Empty if that day is not known."""
    dates = M.get("era_start", {})
    old = max((s for s in M.get("seasons", []) if s["exp"]), key=lambda s: int(s["season"]))
    start = int(dates[old["rank"]])
    after = min((int(d) for d in dates.values() if start < int(d) < 10 ** 6), default=None)
    return {} if after is None else dict(old=int(old["season"]), new=int(old["season"]) + 1, start=start, end=after - 1, shift=after - start, last=2 * after - start - 1)


STAND_IN = _stand_in()


def same_day(day):
    """The day the fight and Power engine is asked for: in the repeated season, that day of the first time."""
    return day - STAND_IN["shift"] if STAND_IN and day > STAND_IN["end"] else day


def season_bounds():
    """Return {season_num: (start_day, end_day)} derived from M['seasons'] and M['era_start']."""
    era_start = M.get("era_start", {})
    raw = []
    for s in M.get("seasons", []):
        rk = s.get("rank", "")
        st = s.get("start")
        if st is None:
            st = era_start.get(rk, 10 ** 6)
        raw.append((int(s["season"]), int(st), s.get("end")))
    raw.sort(key=lambda x: x[1])
    out = {}
    for idx, (snum, st, en) in enumerate(raw):
        if en is None:
            en = (raw[idx + 1][1] - 1) if idx + 1 < len(raw) and raw[idx + 1][1] < 10 ** 6 else 10 ** 6
        out[snum] = (int(st), int(en))
    if STAND_IN:
        out[STAND_IN["new"]] = (STAND_IN["end"] + 1, STAND_IN["last"])
    return out


@functools.cache
def late_pools():
    """Relic pools that open later than their island: [(pool, island, first day)] (TbTreasureGachaInfo.Condition: so many days after
    the first rank of a season opens)."""
    out = []
    with contextlib.closing(sqlite3.connect(f"file:{os.path.join(ROOT, 'data', 'sxs.db')}?mode=ro", uri=True)) as db:
        for pool, island, cond in db.execute("SELECT ChestGachaId, MapClassId, Condition FROM TbTreasureGachaInfo ORDER BY ChestGachaId").fetchall():
            for i in json.loads(cond).get("Ids") or []:
                c = json.loads(db.execute("SELECT Condition FROM TbConditionInfo WHERE ClassId=?", (i,)).fetchone()[0])
                if c.get("Days"):
                    out.append((pool, island, era_day(RANKS[first_rank(c["Rank"])]["era"]) + int(c["Days"])))
    return out


def rank_tier(sub):
    """The tier of a sub rank: "Saint2" -> "Saint", "Godtouched1_1" -> "Godtouched1"."""
    return re.sub(r"_?\d$", "", sub)


def first_rank(name):
    """The first rank of a tier or sub rank as the tables name them ("Gold", "Godtouched1", "Saint2"). Fails on a name
    no rank has, so a new spelling is never read as "no such rank"."""
    found = next((i for i, r in enumerate(RANKS) if r["sub"] == name or rank_tier(r["sub"]) == name), None)
    if found is None:
        raise KeyError(f"no rank called {name!r}")
    return found


def rank_for_level(level):
    """The first rank whose level cap allows this level."""
    return next((i for i, r in enumerate(RANKS) if i and r["level_limit"] >= level), len(RANKS) - 1)


def BLOCK(level):
    """Levels the solver takes together: single tens later on, where one level is little."""
    return 5 if level <= 60 else 10


def trade(c, row):
    """What one of a Trading Post offer (M["market"]["items"]) trades at, and when the Trading Post takes it: from its rank on, or
    only at it, and so many days after that rank opened (C: TradingPostItemInfo.IsRankLimit)."""
    price = float(row[{"low": 4, "standard": 3, "high": 5}.get(str(c.config.get("market_band", "standard")).lower(), 3)])
    tier, when = row[10], dict(start_day=c.first)
    if tier in M["era_start"]:
        opened, last = int(M["era_start"][tier]), max((i for i, r in enumerate(RANKS) if rank_tier(r["sub"]) == tier), default=None)
        if last is None:
            return price, dict(start_day=10 ** 6)          # a rank beyond those in the tables
        when["needs"], when["start_day"] = [("rank", first_rank(tier))], max(c.first, opened + int(row[6]))
        if row[7]:
            when["until_rank"] = last + 1
        if row[9]:
            when["end_day"] = opened + int(row[9]) - 1
    return price, when
