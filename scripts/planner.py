r"""Progression planner: a simulated free-to-play Mage that plays from server day 1, 00:00.

  python scripts\planner.py --days 14                 # day-by-day table + decision log
  python scripts\planner.py --days 14 --daily rank    # dailies open at Apprentice III (Journal text) instead of level 10
  python scripts\planner.py --days 14 --gate full     # a region counts as cleared only when EVERY fight in it is won
  python scripts\planner.py --days 3 --md out.md      # also write the markdown
Import: Planner(**opts).run(days) -> list of day records; Planner.log; build_static().

Wires together (none of them is edited):
  unlocks.py       region access (level, rank, server day, cleared regions), caps, promotion cost
  rating.py        Power from the account parts (the number reported, and the value of each upgrade)
  entrance_sim.py  win/lose of every fight met in a region (seeded, fast), rebuilt for the account's CURRENT
                   level, rank, gear "+" and slot level
  data\entities    placements per region (objects, fights, loot tables); cached in data\planner_regions.json
Every number that is not a table value is marked A (assumed) in ASSUMPTIONS and in notes\planner_run.md.
"""
import argparse, csv, json, math, os, sys
from collections import defaultdict, Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entrance_sim as E          # also loads battle_sim
import battle_sim as B
import rating as R
import unlocks as U
from progression.relics import RelicEngine

RELIC_ENGINE = RelicEngine()

ROOT = E.ROOT
CACHE = os.path.join(ROOT, "data", "planner_regions.json")
MAPS = (10, 11, 12, 13, 14, 17, 19, 21, 23)
DB = U.db()

# ------------------------------------------------------------------ tables (T)
EXP = json.loads(DB.q("select Exp from TbLevelExp where Id=1")[0][0])           # cumulative XP at which level L is reached
XPF = json.loads(DB.q("select Nums from TbLevelNumber where Id=2")[0][0])      # object XP factor by sub-rank index
MULT = DB.mult                                                                  # TbLevelNumber 6: income multiplier by sub-rank index
BED = {l: v for l, v in DB.q("select Level,LevelNum from TbFurnitureLevelRuleInfo where Id=2")}
UPG = {l: json.loads(i) for l, i in DB.q("select UpgradeLevel,Items from TbEquipUpgradeMatInfo")}
SLOTC = {l: json.loads(i)["42200"] for l, i in DB.q("select Level,LevelCostItems from TbSkillSlotUpgradeMaterialInfo")}
ROLLA, DAWN, STELL, ORE, REFINED, BE, SAND = 1, 2, 110, 41300, 41301, 42200, 41400
NAME = {1: "Rolla", 2: "Dawnium", 110: "Stellatie", 41300: "Raw Ore", 41301: "Refined Ore", 42200: "Battle Essence",
        41400: "Chrono Sand"}
for i, n in DB.items.items():
    NAME.setdefault(i, n)
DAILY_LOGIN = {int(d): json.loads(r) for d, r in DB.q("select Days, Reward from TbDailyRewardInfo")}
MAP_COMPANIONS = defaultdict(list)
COMP_CURVE = {}
for _n, _m, _c in DB.q("select name, map, curve from affinity_partners where map is not null and map != '' and curve is not null"):
    try:
        m_i, c_i = int(_m), int(_c)
        MAP_COMPANIONS[m_i].append(_n)
        COMP_CURVE[_n] = c_i
    except ValueError:
        pass
if COMP_CURVE:
    E.load_curves(sorted(set(COMP_CURVE.values())))


def comp_stats(name, aff_lv):
    """Pure table-driven companion stats from affinity_partners.curve -> level_props.csv."""
    cid = COMP_CURVE.get(name)
    if not cid or aff_lv <= 0:
        return {}
    return dict(B.CURVES.get((cid, int(aff_lv)), {}))
PACE_K = 4          # fitted: see notes\planner_run.md (--gate pace)
SUB = U.SUBRANKS
MAX_IDX = len(SUB) - 1              # extended past Elite III across all sub-ranks in data/sxs.db
BED_STORE_H = 36            # T (Bed screen: 138K cap = 36 h)
STAMINA_CAP, STAMINA_REGEN = 300, 5     # T/M
# weights in Rolla for ranking upgrades by rating per cost (A: shop buy prices Raw Ore 10, Battle Essence 8, Refined Ore 25)
VALUE = {ROLLA: 1, ORE: 10, REFINED: 25, BE: 8}

ASSUMPTIONS = [
    "Dailies and weeklies open at player level 10 (task rows) or Apprentice III (Journal text): `--daily level|rank`. A: unresolved.",
    "Each one-time object or fight placement in a region pays 10 XP x `TbLevelNumber[2]` (1 / 1.1 / 1.4 / 1.8 by Apprentice step), from the day-1 plan (one measurement). A. Quest XP, first-clear bonuses and any XP from kills are NOT added.",
    "Object loot = expected value of the class's reward rules in `entity_rewards.csv` (rows without a condition) at the region's rank multiplier `TbLevelNumber[6]`. Chests' equipment rolls are not valued (loot of gear is assumed: Blue/Purple average, item level = player level, capped by rank). A.",
    "Clearing speed: 100 objects or fights an hour while playing (`--objects-per-hour`). Play hours: day 1 hours 0-14, later days 8:00 for 12 h (days 2-3), 8 h (days 4-7), 6 h after. A: the data has no times.",
    "Stamina starts at 150 (A), regenerates 5 an hour up to 300 (T). A tap or kill costs 5 (T). Yields: gold tap 1,200 Rolla, iron tap 120 Raw Ore, kill 150 Battle Essence, each x the rank multiplier (T formula, M matches at level 41). Rank-item kills drop the tier item with chance 0.301 (T chance, A that the kill is on the right map).",
    "Bed: 50 x `TbFurnitureLevelRuleInfo[2]` at (Goddess statues + 1) x (1 + 1% per Lost Goddess Statue) XP an hour from level 3, store 36 h, no Monthly Pass (T formula, matched one screenshot). Goddess statue = entity class 6010 (17 in Verdantglade), Lost Goddess Statue = class 6011 (49 flagged regions), one per placement, counted in its region (placements from `map_instances.jsonl`). The start of the Bed at level 3 is A.",
    "A statue counts when every non-fight object in its region is done. Story keys (`StoryKey` gates) are treated as met when the neighbouring region is cleared. Cinder Ridge opens at level 36 after clearing the Verdantglade Main region of level 36 (A; the tables list only level 36).",
    "Region cleared (the 100% that the next Main region asks for) = every non-fight object plus every fight the sim wins; fights it loses stay open and are retried when stronger (`--gate entrance`, the user's rule: the entrance fight decides). `--gate full` needs every fight won.",
    "Fight win = at least half of 6 seeded fights in entrance_sim's model. Account for the sim: the planner's own level, rank, gear +, slot level; class level and companion level from entrance_sim's schedule; skill rank 0 / +1 / +2 / +3 above the lowest at levels <20 / 20 / 27 / 40; gear = four pieces, Blue/Purple average, item level = player level, Elite curves from Elite I; no relics, pets, pulls. Uncalibrated (entrance_fights.md).",
    "Gear upgrade cost per level: `TbEquipUpgradeMatInfo[L]` for four pieces; slot cost: `TbSkillSlotUpgradeMaterialInfo[L]` x 8 slots, all slots kept at the same level. Skill ranks and class level are not bought: they follow the schedule above (pulls and badges not simulated).",
    "Daily set: +40 stamina, +170 Dawnium, 25 free realm tools (yields per tool from stamina_budget.md scaled by the rank multiplier). Tools are banked before day 4 (only 5 used a day) and spent in full from day 4 (Elite I pays more). Vault: +30 stamina from level 18 once Verdantglade III is entered.",
    "Reserves (season/event, all server-side dates A): Dawnium never spent (1,000 kept for season end/events), Chrono Sand and Stellatie kept (relics/pulls for Season 1 on day 12), Temporal Crystals kept, tools kept until day 4, the next promotion's Rolla kept once level is within 4 of the cap. Event dates and rewards are not in the tables.",
    "Promotion needs level = the rank's cap, the items and Rolla, and the server era (Elite from day 4). Elite II and later need items (Depleted Core, Copper Rose) that come only from kills/taps here.",
]


# ------------------------------------------------------------------ static region data
def _avg(r):
    if r["roll_min"] != "" and r["roll_max"] != "":
        return (float(r["roll_min"]) + float(r["roll_max"])) / 2
    return 1.0


def _ev(rows):
    """item -> [fixed, ranked]: expected amount at multiplier 1 (ranked = x TbLevelNumber[6])."""
    out = {}
    for r in rows:
        if r["item_id"] == "" or r["condition"]:
            continue
        try:
            p, c = float(r["prob"]), float(r["count"])
        except ValueError:
            continue
        v = p * c * _avg(r)
        o = out.setdefault(int(r["item_id"]), [0.0, 0.0])
        o[1 if "subrank:6" in r["mult"] else 0] += v
    return out


def build_static(force=False):
    if os.path.exists(CACHE) and not force:
        with open(CACHE, encoding="utf-8") as f:
            return json.load(f)
    cms = {m: E.cells(m) for m in MAPS}
    caps = {}
    with open(os.path.join(ROOT, "data/entities/entity_caps.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            caps[int(r["class_id"])] = r["stage_type"]
    byclass, bystage = defaultdict(list), defaultdict(list)
    with open(os.path.join(ROOT, "data/entities/entity_rewards.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            c = int(r["class_id"])
            if r["source"] == "class_rule":
                byclass[c].append(r)
            elif r["source"] in ("stage", "stage_monster") and r["extra"].startswith("stage "):
                bystage[(c, int(r["extra"].split()[1]))].append(r)
    regs = {(r["map"], r["r"]): r for r in E.regions()}
    names = E.name_of()
    PROG = {r[0]: (r[1] or 0, r[2]) for r in DB.q("select EntityClassId,Progress,WorldStageType from TbEntityExtendParameterInfo")}
    out = {}
    for (m, r), reg in regs.items():
        out[f"{m}:{r}"] = dict(map=m, r=r, name=names.get((m, r), f"{m}:{r}"), tag=reg["tag"], level=reg["level"], sub=reg["sub"],
                               limit=reg["limit"], adj=reg["adj"], goddess=0, lost=0, objs=0, pn=0, pprog=0, loot={}, fights={}, ent=None)
    place = defaultdict(list)
    with open(os.path.join(ROOT, "data/entities/map_instances.jsonl"), encoding="utf-8") as f:
        for line in f:
            p = json.loads(line)
            m, c = p["map"], p["class"]
            if m not in cms or p.get("pos") is None:
                continue
            reg = cms[m].get(tuple(p["pos"]))
            if reg is None:
                continue
            nm = p["name"] or ""
            s = p["comps"].get("LoStageBehStageComponent")
            sid = s[0][0] if s and s[0] else 0
            d = out[f"{m}:{reg}"]
            if c in (6010, 6011):
                d["goddess" if c == 6010 else "lost"] += 1
                continue
            fight = (c in E.PATH_CLASSES or c in E.EXTRA_CLASSES) and sid
            pr, wt = PROG.get(c, (0, ""))
            elig = pr > 0 and c != 5011 and not str(wt).startswith("Tap")      # the day-1 route walk's rule (Progress > 0)
            old = fight or (8000 <= c < 9000 and c not in (8601, 8602, 8606) and not caps.get(c, "").startswith(("Tap", "Touch")))
            if not fight and not old and not elig:
                continue
            loot = _ev(byclass[c] + (bystage[(c, sid)] if sid else [])) if (fight or old) else {}
            if fight:
                f_ = d["fights"].setdefault(str(sid), dict(n=0, kind=E.PATH_CLASSES.get(c) or E.EXTRA_CLASSES[c], loot={}, prog=pr))
                f_["n"] += 1
                for k, v in loot.items():
                    o = f_["loot"].setdefault(str(k), [0.0, 0.0]); o[0] = v[0]; o[1] = v[1]       # per placement
                place[(m, reg)].append((p["inst"], c, tuple(p["pos"]), sid))
            else:
                if old:
                    d["objs"] += 1 if "公" not in nm else 0      # public nodes respawn: loot only, no one-time XP
                    for k, v in loot.items():
                        o = d["loot"].setdefault(str(k), [0.0, 0.0]); o[0] += v[0]; o[1] += v[1]
                if elig:
                    d["pn"] = d.get("pn", 0) + 1
                    d["pprog"] = d.get("pprog", 0) + pr
    byid = {(x["map"], x["r"]): x for x in regs.values()}
    for (m, r), items in place.items():
        path = [p for p in items if p[1] in E.PATH_CLASSES]
        if path:
            out[f"{m}:{r}"]["ent"] = E.entrance_of(byid[(m, r)], byid, cms, path)[3]
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump(out, f)
    return out


# ------------------------------------------------------------------ account for the fight sim and for rating
CLASS_LV = E.CLASS_LV + [(50, 14), (70, 20), (100, 30), (130, 40), (160, 50), (190, 60), (220, 70), (250, 80)]
AFF = E.DAY1_AFFINITY + [(50, 14), (70, 20), (100, 28), (130, 36), (160, 44), (190, 52), (220, 60), (250, 68)]
E.load_curves([5080, 5081, 5082])                     # T: TbPetInfo.LevelPropId (Purple 5080, Orange 5081, Mythic 5082)


def pet_stats(level, idx):
    """Conservative F2P pet team passive stats (1 Main + up to 3 Support) from TbPetInfo curves (T).
    Unlocks scale smoothly: 1 Purple at Lv. 10+, 2 at Apprentice II+, 3 at Apprentice III+,
    4 (1 Orange + 3 Purple/Orange) from Elite I+, upgrading to Orange/Mythic as ranks rise (A)."""
    lv = int(level)
    if lv < 10:
        return {}
    pet_lv = max(1, min(lv, 120))
    if idx <= 1:
        team = [5080]
    elif idx <= 3:
        team = [5080, 5080]
    elif idx == 4:
        team = [5080, 5080, 5080]
    elif idx <= 7:
        team = [5081, 5080, 5080, 5080]
    elif idx <= 10:
        team = [5081, 5081, 5080, 5080]
    else:
        team = [5082, 5081, 5081, 5081]
    out = {}
    for cid in team:
        B.add(out, B.CURVES.get((cid, pet_lv), {}))
    return out


def skill_bonus(level):
    """Expected skill rank bonus above base: scales with level/pulls instead of capping at +3 at Lv. 40."""
    if level < 20:
        return 0
    if level < 27:
        return 1
    if level < 40:
        return 2
    return 3 + (int(level) - 40) // 15


def class_level(level):
    return int(E.interp(CLASS_LV, level))


def _tier_spec(idx):
    """Return (main_curve, sec_curve, ilv_cap) for the account's sub-rank index."""
    # Apprentice (<=4): 1002/1052 cap 40; Elite (5-7): 1004/1054 cap 70; Expert (8-10): 1006/1056 cap 100;
    # Champion (11-13): 1008/1058 cap 130; Master (14-16): 1010/1060 cap 160; Paragon (17-19): 1012/1062 cap 190;
    # Saint (20-22): 1014/1064 cap 220; Ethereal+ (23+): 1016/1066 cap 250.
    tier = 0 if idx <= 4 else min(7, 1 + (idx - 5) // 3)
    return 1002 + 2 * tier, 1052 + 2 * tier, 40 + 30 * tier


_TIER_GEAR = {}


def _tier_gear(mc, offhand=False):
    """Pick representative (Wand, Helmet, Clothes, Boot[, Book]) ClassIds for a main curve."""
    key = (mc, offhand)
    if key in _TIER_GEAR:
        return _TIER_GEAR[key]
    types = ("Wand", "Helmet", "Clothes", "Boot", "Book") if offhand else ("Wand", "Helmet", "Clothes", "Boot")
    picks = []
    for itype in types:
        row = DB.q("select e.ClassId from TbEquipInfo e join TbItemInfo i on i.ClassId=e.ClassId "
                   "where i.ItemType=? and e.MainPropId=? order by e.ClassId desc limit 1", itype, mc)
        if not row:
            row = DB.q("select e.ClassId from TbEquipInfo e join TbItemInfo i on i.ClassId=e.ClassId "
                       "where i.ItemType=? and e.MainPropId<=? order by e.MainPropId desc, e.ClassId desc limit 1", itype, mc)
        if row:
            picks.append(row[0][0])
    if len(picks) < 4:     # no Off-Hand book on the lower curves
        raise SystemExit(f"no full gear set on curve {mc}")
    _TIER_GEAR[key] = tuple(picks)
    return _TIER_GEAR[key]


def sim_account(level, idx, up, slot, relic_stats=None, stell_pulled=0, companions=None):
    """entrance_sim.account() with real rank, Shushi off-hand Book (Elite I+), map companions, and Stellatie pull ranks."""
    lv = int(level)
    B.SKILL_LEVEL = int(slot)
    bonus = skill_bonus(lv) + int(stell_pulled // 20)
    names = companions if companions is not None else E.DAY1_PARTNERS
    friends = {n: int(E.interp(AFF, lv)) for n in names if n not in COMP_CURVE} if lv >= 10 else {}
    if idx <= 4:
        gear = E.gear_stats(min(lv, 40), up)
    else:
        mc, _, ilv_cap = _tier_spec(idx)
        quality = "Orange" if E.S_RANK else ("Blue", "Purple")
        gear = {}
        for cid in _tier_gear(1004):     # one gear set at every tier, as the Rust comparison does
            B.add(gear, E.piece(cid, quality, min(lv, ilv_cap), up))
    s, _ = E.build(lv, idx, class_level(lv), gear, [up] * 4, friends, {})
    if lv >= 10:
        aff_lv = int(E.interp(AFF, lv))
        for n in names:
            if n in COMP_CURVE:
                cs = comp_stats(n, aff_lv)
                B.add(s, {k: v / 10000.0 if k.endswith("Percent") else v for k, v in cs.items()})
    B.add(s, pet_stats(lv, idx))
    if relic_stats:
        B.add(s, {k: v / 10000.0 if k.endswith("Percent") else v for k, v in relic_stats.items()})
    # Passive Charms (curve 1801 x 2051): 1 early -> 2 Apprentice II -> 3 Apprentice III -> 4 Elite I+
    charm_slots = 1 if idx <= 1 else 2 if idx <= 2 else 3 if idx <= 4 else 4
    el_master = E.raw(1801, B.SKILL_LEVEL, "ElementMaster") * E.raw(2051, 1 + bonus, "ElementMaster") / 10000
    B.add(s, {"ElementMaster": el_master * charm_slots})
    # Active loadout: 3 starter Mage skills -> 4th pulled AoE Fire skill (10072) once Apprentice I+ (4-active kit)
    kit = list(E.STARTER) + ([E.PULLED[0]] if idx >= 2 else [])
    loadout = []
    for sid, el, extra in kit:
        kw = dict(extra)
        hits = kw.pop("hits", 1)
        B.SKILL_RANK = E.start_rank(sid) + bonus
        loadout.append(B.sk(sid, el, hits=hits, **kw))
    return s, loadout


_RATE = {}


def power(level, idx, up, slot, s_rank=False, relic_stats=None, stell_pulled=0, companions=None):
    """rating.py total for the account (tier-2 Shushi from Elite I+, gear affix lines, pets, map companions, relics, pulls)."""
    rkey = tuple(sorted((k, int(v)) for k, v in (relic_stats or {}).items() if v > 0))
    pull_bonus = int(stell_pulled // 20)
    names = tuple(companions) if companions is not None else E.DAY1_PARTNERS
    key = (level, idx, up, slot, s_rank, rkey, pull_bonus, len(names))
    if key in _RATE:
        return _RATE[key]
    quality = "Orange" if s_rank else "Blue|Purple"
    mc, sc, ilv_cap = _tier_spec(idx)
    ilv = min(level, ilv_cap)
    g = lambda main, sec: R.Gear(ilv, up, quality, main_curve=mc, sec_curve=sc, main=main, sec=sec)
    gear = [g("Attack", "Attack|Speed|ElementMaster"), g("Defence", "MaxHp|Defence|ElementResistance|KongFuResistance"),
            g("MaxHp", "MaxHp|Defence|ElementResistance|KongFuResistance"), g("Speed", "Attack|Speed|ElementMaster|KongFuMaster")]
    if idx >= 5:
        gear.append(g("Attack", "ElementMaster|Speed|Attack"))
    # Class promotion: Fashi (Mage) -> Shushi (Sorcerer) once Elite I+
    clv = class_level(level)
    class_levels = {"Fashi": min(clv, 10), "Shushi": clv} if idx >= 5 else {"Fashi": clv}
    extra = dict(pet_stats(level, idx))
    # Gear affix lines (from E.piece / curve 1100, matching combat stats)
    q_names = "Orange" if s_rank else ("Blue", "Purple")
    gear_affix_bonus = 0.0
    lines = 4.0 if s_rank else 2.25
    roll = 0.975 if s_rank else 0.85
    for p in ("ElementMaster", "KongFuMaster", "ElementResistance", "KongFuResistance",
              "WindDamageAdd", "WaterDamageAdd", "FireDamageAdd", "LightDamageAdd", "DarkDamageAdd"):
        raw_v = E.raw(1100, ilv, p)
        if raw_v:
            extra[p] = extra.get(p, 0) + raw_v * lines * roll * 0.5
    if level >= 10:
        aff_lv = int(E.interp(AFF, level))
        for name in names:
            src = comp_stats(name, aff_lv) if name in COMP_CURVE else B.COMP.partner_stats(name, aff_lv)
            for k, v in src.items():
                extra[k] = extra.get(k, 0) + v
    if relic_stats:
        for k, v in relic_stats.items():
            extra[k] = extra.get(k, 0) + v
    sub = SUB[idx]
    eff_rank = 1 + skill_bonus(level) + pull_bonus
    a = R.eight(eff_rank, slot, level=level, subrank=sub, class_levels=class_levels,
                gear=gear, extra=extra)
    _RATE[key] = R.power(a)["total"]
    return _RATE[key]


# ------------------------------------------------------------------ the planner
class Planner:
    def __init__(self, daily="level", gate="entrance", objects_per_hour=100, seeds=6, s_rank=False, start_stamina=150,
                 verbose=False, count="placements", pace_k=PACE_K):
        self.daily, self.gate, self.oph, self.seeds, self.s_rank = daily, gate, objects_per_hour, seeds, s_rank
        self.count, self.pace_k = count, pace_k
        self.pace_sim = {}                             # (region, stage) -> sim win at the moment the pace gate let the fight through
        self.static = build_static()
        self.reg = {tuple(map(int, k.split(":"))): v for k, v in self.static.items()}
        self.verbose = verbose
        # state
        self.day, self.hour = 1, 0
        self.xp, self.idx = 0, 1                       # sub-rank index (1 = No Rank)
        self.inv = Counter({ROLLA: 0, DAWN: 0})
        self.stamina = start_stamina
        self.up, self.slot = 0, 1                      # gear "+" (all four pieces), slot level (all eight)
        self.entered, self.cleared = set(), set()
        self.done_obj = Counter()                      # (m,r) -> non-fight objects collected
        self.done_fight = Counter()                    # (m,r,sid) -> placements collected
        self.won = {}                                  # sid key -> bool (latest sim)
        self.goddess = 0
        self.lost_statues = 0
        self.goddess_done = set()
        self.bed_store, self.bed_since = 0.0, None
        self.tools = 0                                 # banked free realm tools (units of a day's 25)
        self.claimed = 0                               # last day dailies were claimed
        self.vault_day = 0
        self.stell_pulled = 0                          # Stellatie pulled (110) for on-demand skill rank growth
        self.log = []                                  # (day, hour, text)
        self.records = []
        self.spent = Counter()                         # per day category -> amount (reset daily)
        self.first_block = None
        self.blocked_seen = {}
        self.fight_cache = {}
        self.ready_noted = False
        self.unsimulable = {}
        self.blocks = {}                               # region key -> dict(start, level, win, power, end)
        self.day_xp = Counter()                        # XP by source today (objects, fights, bed, lost)
        self.day_obj = Counter()
        self.xp_lost = 0
        self.collected = Counter()                     # per day loot
        self.day_stam, self.day_upg = Counter(), Counter()

    # ---------- small helpers
    @property
    def level(self):
        l = 1
        while l + 1 < len(EXP) and EXP[l + 1] <= self.xp:
            l += 1
        return l

    @property
    def sub(self):
        return SUB[self.idx]

    def caps(self):
        return U.caps(U.State(self.level, self.sub, self.day))

    def note(self, text):
        self.log.append((self.day, self.hour, text))
        if self.verbose:
            print(f"d{self.day} {self.hour:02d}h {text}")

    def mult(self):
        return MULT[self.idx]

    def add_xp(self, x):
        cap = self.caps()["player_level"]
        top = EXP[cap + 1] - 1 if cap + 1 < len(EXP) else EXP[cap]
        new = min(self.xp + x, top)
        self.xp_lost += self.xp + x - new
        self.xp = new

    def gain(self, loot, scale=1.0, tag="loot"):
        m = self.mult()
        for k, (fixed, ranked) in loot.items():
            v = (fixed + ranked * m) * scale
            if v:
                self.inv[int(k)] += v
                self.collected[int(k)] += v

    # ---------- region access
    def accessible(self, key):
        d = self.reg[key]
        m, r = key
        st = U.normal_state(U.State(self.level, self.sub, self.day, frozenset(self.cleared)))
        v, _ = U.gate_status(U.Gate("", "", U.region_rows()[key]["conds"], ""), st)
        if v is False:
            return False
        if self.level < d["limit"]:
            return False
        if key == (10, 0):
            return True
        if r == 0 and m in MAPS:
            prev_m = MAPS[MAPS.index(m) - 1]
            # Table-driven cross-map arrival: requires matching SubRank (TbMapRegionInfo) and previous map entered
            if d["sub"] in SUB and self.idx < SUB.index(d["sub"]):
                return False
            return any(k[0] == prev_m for k in self.cleared)
        return any((m, a) in self.entered for a in d["adj"])

    def nobj(self, d):
        return d["pn"] if self.count == "progress" else d["objs"]

    def oxp(self, d):
        """XP of one non-fight object. progress: Progress x rank factor (matches 35 XP at Elite I for a Progress-10 object, 70 for a mine)."""
        if self.count == "progress":
            return d["pprog"] / max(d["pn"], 1) * XPF[self.idx]
        return 10 * XPF[self.idx]

    def fxp(self, f):
        return (f["prog"] if self.count == "progress" else 10) * XPF[self.idx]

    def fight_win(self, sid, mlevel, msub, key):
        """Win rate of one stage for the current strength; cached by strength."""
        if self.gate == "pace":
            need = mlevel - self.pace_k
            if key == (11, 8):
                need = max(need, 15)          # entrance_fights.md: the Sylvanwolf Rider needs about 15
            ok = self.level >= need
            if ok and (key, sid) not in self.pace_sim:
                self.pace_sim[(key, sid)] = None
                self.pace_sim[(key, sid)] = (self.sim_win(sid, mlevel, msub, key), self.level, mlevel)
            return 1.0 if ok else 0.0
        return self.sim_win(sid, mlevel, msub, key)

    def relic_info(self):
        badges = {k: self.inv[k] for k in (301, 302, 303, 304) if self.inv[k] > 0}
        sand = {k: self.inv[k] for k in (41400, 41401, 41402, 41403) if self.inv[k] > 0}
        unlocked_maps = {m for m, _ in self.entered if m >= 11}
        return RELIC_ENGINE.expected_stats(badges, unlocked_maps, sand=sand)

    def unlocked_companions(self):
        out = []
        for m_id in sorted({m for m, _ in self.entered if m in MAP_COMPANIONS}):
            out.extend(MAP_COMPANIONS[m_id])
        return tuple(out) if out else E.DAY1_PARTNERS

    def sim_win(self, sid, mlevel, msub, key):
        rstats, _, _ = self.relic_info()
        comps = self.unlocked_companions()
        ck = (sid, mlevel, msub, self.level, self.idx, self.up, self.slot, int(sum(rstats.values())), self.stell_pulled // 20, len(comps))
        if ck not in self.fight_cache:
            acc = sim_account(self.level, self.idx, self.up, self.slot, relic_stats=rstats,
                              stell_pulled=self.stell_pulled, companions=comps)
            try:
                self.fight_cache[ck] = E.fight(acc, self.level, int(sid), mlevel, msub, self.seeds)[0]
            except (KeyError, IndexError, TypeError):
                self.fight_cache[ck] = 0.0               # stage the model cannot build (no stats): counted as a loss
                if sid not in self.unsimulable:
                    self.unsimulable[sid] = key
                    self.note(f"stage {sid} in {self.reg[key]['name']} cannot be simulated (no monster stats): counted as lost")
        return self.fight_cache[ck]

    def power(self):
        rstats, _, _ = self.relic_info()
        return power(self.level, self.idx, self.up, self.slot, self.s_rank, relic_stats=rstats,
                     stell_pulled=self.stell_pulled, companions=self.unlocked_companions())

    # ---------- doing a region
    def region_state(self, key):
        """(objects left, {sid: placements left that the sim wins}, entrance_ok, lost sids)"""
        d = self.reg[key]
        left = self.nobj(d) - self.done_obj[key]
        wins, lost = {}, []
        for sid, f in d["fights"].items():
            n = f["n"] - self.done_fight[(key[0], key[1], sid)]
            if n <= 0:
                continue
            w = self.fight_win(sid, d["level"], d["sub"], key)
            if w >= .5:
                wins[sid] = n
            else:
                lost.append((sid, w, f["kind"], n))
        ent_ok = True
        if d["ent"] and key not in self.entered:
            ent_ok = self.fight_win(str(d["ent"]), d["level"], d["sub"], key) >= .5
        return left, wins, ent_ok, lost

    def pick_region(self):
        blocked = []
        for key in sorted(self.reg):
            if key in self.cleared:
                continue
            if not self.accessible(key):
                continue
            left, wins, ent_ok, lost = self.region_state(key)
            if not ent_ok:
                blocked.append((key, "entrance"))
                if key not in self.blocks:
                    d = self.reg[key]
                    self.blocks[key] = dict(start=(self.day, self.hour), level=self.level, power=self.power(), up=self.up, slot=self.slot,
                                            win=self.fight_win(str(d["ent"]), d["level"], d["sub"], key), stage=d["ent"],
                                            reg_level=d["level"], name=d["name"])
                continue
            if left > 0 or wins:
                return key, left, wins, lost
            # nothing collectable now: cleared when the gate rule says so
            if key in self.entered:
                if self.gate in ("entrance", "pace") or not lost:
                    self.mark_cleared(key)
        self.last_blocked = blocked
        return None

    def mark_cleared(self, key):
        if key in self.cleared:
            return
        self.cleared.add(key)
        d = self.reg[key]
        self.note(f"cleared {d['name']}" + (" (Goddess)" if d["goddess"] else ""))

    def enter(self, key):
        if key not in self.entered:
            self.entered.add(key)
            if key in self.blocks and "end" not in self.blocks[key]:
                self.blocks[key]["end"] = dict(at=(self.day, self.hour), level=self.level, power=self.power(), up=self.up, slot=self.slot)
            self.note(f"entered {self.reg[key]['name']} (level {self.level}, power {self.power():,})")

    def work(self, budget):
        used = 0
        while budget > 0:
            got = self.pick_region()
            if not got:
                break
            key, left, wins, lost = got
            d = self.reg[key]
            self.enter(key)
            n = min(budget, left)
            if n:
                self.done_obj[key] += n
                self.add_xp(self.oxp(d) * n)
                self.day_xp["objects"] += self.oxp(d) * n
                self.day_obj["objects"] += n
                self.gain(d["loot"], scale=n / max(self.nobj(d), 1))
                budget -= n
                used += n
                if self.done_obj[key] >= self.nobj(d) and (d["goddess"] or d["lost"]) and key not in self.goddess_done:
                    self.goddess_done.add(key)
                    self.goddess += d["goddess"]
                    self.lost_statues += d["lost"]
                    if d["goddess"]:
                        self.note(f"Goddess statue {self.goddess} lit in {d['name']}: Bed {self.bed_rate():,.0f} XP/h")
            for sid, cnt in wins.items():
                if budget <= 0:
                    break
                k = min(cnt, budget)
                f = d["fights"][sid]
                self.done_fight[(key[0], key[1], sid)] += k
                self.add_xp(self.fxp(f) * k)
                self.day_xp["fights"] += self.fxp(f) * k
                self.day_obj["fights"] += k
                self.gain(f["loot"], scale=k)
                budget -= k
                used += k
            left, wins, ent_ok, lost = self.region_state(key)
            if left <= 0 and not wins:
                if self.gate in ("entrance", "pace") or not lost:
                    self.mark_cleared(key)
                elif lost:
                    self.note_block(key, lost, "full gate: region stays at <100%")
                    break
            if lost:
                self.note_block(key, lost, "skipped for now", soft=True)
        return used

    def note_block(self, key, lost, why, soft=False):
        d = self.reg[key]
        sid, w, kind, n = min(lost, key=lambda x: x[1])
        tag = (key, sid)
        if tag in self.blocked_seen:
            return
        self.blocked_seen[tag] = (self.day, self.hour)
        self.note(f"cannot beat {kind} stage {sid} in {d['name']} (win {w:.0%} at level {self.level}, power {self.power():,}): {why}")

    # ---------- Bed
    def bed_rate(self):
        _, _, exp_bonus = self.relic_info()
        return 50 * BED.get(self.goddess + 1, BED[max(BED)]) * (1 + 0.01 * self.lost_statues) * (1 + exp_bonus)

    def bed_tick(self):
        if self.bed_since is None:
            if self.level >= 3:
                self.bed_since = (self.day, self.hour)
                self.note("Bed built (level 3)")
            return
        rate = self.bed_rate()
        self.bed_store = min(self.bed_store + rate, BED_STORE_H * rate)

    def bed_collect(self, why):
        if self.bed_store <= 0:
            return
        before, store = self.level, self.bed_store
        self.day_xp["bed"] += store
        self.add_xp(store)
        self.bed_store = 0.0
        if self.level != before or store >= 2000:
            self.note(f"collected Bed {store:,.0f} XP ({why}): level {before} -> {self.level}")

    def bed_decision(self, stuck):
        """Collect whenever there is room under the level cap: XP only waits if the cap is reached, and an early level opens regions.
        At the cap the store keeps filling (36 h) until the promotion lifts the cap. A store bigger than the room is collected anyway
        when stuck (the part above the cap is lost)."""
        if self.bed_store <= 0:
            return
        cap = self.caps()["player_level"]
        top = EXP[cap + 1] - 1 if cap + 1 < len(EXP) else EXP[cap]
        room = top - self.xp
        if room <= 0:
            return
        if self.bed_store <= room or stuck:
            self.bed_collect("blocked by level" if stuck else "room under the cap")

    # ---------- promotion
    def promo(self):
        if self.idx + 1 >= len(SUB) or SUB[self.idx + 1] not in DB.sub:
            return None
        nxt = SUB[self.idx + 1]
        items = json.loads(DB.sub[nxt][3] or "{}")
        era = U.RANKS[U.rank_of_sub(self.idx + 1)]
        return nxt, {int(k): v for k, v in items.items()}, dict(subrank=nxt, needs_level=DB.sub[self.sub][0],
                                                                first_server_day=DB.era_start.get(era))

    def try_promote(self):
        pr = self.promo()
        if not pr:
            return False
        nxt, need, p = pr
        if self.level < p["needs_level"] or self.xp < EXP[p["needs_level"]]:
            return False
        if p["first_server_day"] and self.day < p["first_server_day"]:
            return False
        if all(self.inv[i] >= v for i, v in need.items()):
            if self.idx >= MAX_IDX:           # prepared, but the fight sim and rating.py stop at Elite III
                if not self.ready_noted:
                    self.ready_noted = True
                    self.note(f"{U.rank_name(nxt)} is affordable and open (level {self.level}); NOT executed: the model stops at Elite III")
                return False
            for i, v in need.items():
                self.inv[i] -= v
                self.spent[NAME.get(i, str(i))] += v
            self.idx = SUB.index(nxt)
            self.note(f"promoted to {U.rank_name(nxt)} (cost {', '.join(f'{v:,} {NAME.get(i, i)}' for i, v in need.items())}); "
                      f"income x{self.mult()}, caps {self.caps()['player_level']}/{self.caps()['equip']}")
            self.bed_collect("right after the promotion (cap lifted)")
            return True
        return False

    def promo_gap(self):
        pr = self.promo()
        if not pr:
            return {}
        nxt, need, p = pr
        return {i: v - self.inv[i] for i, v in need.items() if self.inv[i] < v}

    def reserve(self):
        """Amounts to hold back from upgrades (A)."""
        res = Counter({DAWN: self.inv[DAWN], SAND: self.inv[SAND], STELL: self.inv[STELL]})
        pr = self.promo()
        if pr:
            nxt, need, p = pr
            if self.level >= p["needs_level"] - 4:
                for i, v in need.items():
                    res[i] += v
        return res

    # ---------- upgrades by rating per cost
    def upgrade_options(self):
        cap = self.caps()
        out = []
        if self.up + 1 <= cap["equip"]:
            c = {int(k): 4 * v for k, v in UPG[self.up + 1].items()}
            out.append(("gear", c, power(self.level, self.idx, self.up + 1, self.slot, self.s_rank)))
        if self.slot + 1 <= (cap["skill"] or self.level):
            out.append(("slot", {BE: 8 * SLOTC[self.slot]}, power(self.level, self.idx, self.up, self.slot + 1, self.s_rank)))
        return out

    def spend_upgrades(self):
        res = self.reserve()
        base = self.power()
        n = {"gear": 0, "slot": 0}
        while True:
            best = None
            for name, cost, p2 in self.upgrade_options():
                if any(self.inv[i] - res[i] < v for i, v in cost.items()):
                    continue
                score = (p2 - base) / sum(VALUE.get(i, 1) * v for i, v in cost.items())
                if best is None or score > best[0]:
                    best = (score, name, cost, p2)
            if not best:
                break
            _, name, cost, p2 = best
            for i, v in cost.items():
                self.inv[i] -= v
                self.spent[NAME[i]] += v
            if name == "gear":
                self.up += 1
            else:
                self.slot += 1
            base = p2
            n[name] += 1
        self.day_upg.update(gear=n["gear"], slot=n["slot"])

    # ---------- stamina
    def next_costs(self):
        """What the next gear step and slot step need beyond what is held (used to pick the tap)."""
        need = Counter()
        cap = self.caps()
        if self.up + 1 <= cap["equip"]:
            for k, v in UPG[self.up + 1].items():
                need[int(k)] += 4 * v * 4                       # four steps ahead
        if self.slot + 1 <= (cap["skill"] or self.level):
            need[BE] += 8 * SLOTC[self.slot] * 3
        for i, v in self.promo_gap().items():
            if i == ROLLA:
                need[i] += v
        return need

    def spend_stamina(self, keep=0):
        m = self.mult()
        kills = taps_g = taps_i = 0
        while self.stamina - keep >= 5:
            gap = self.promo_gap()
            rank_items = {i: v for i, v in gap.items() if i not in (ROLLA, DAWN)}
            need = self.next_costs()
            pr = self.promo()
            p_info = pr[2] if pr else None
            # Anticipate upcoming promotion items: farm rank items FIRST whenever near level cap OR within 1 day of era unlock
            near_level = bool(p_info and self.level >= p_info["needs_level"] - 8)
            near_era = bool(p_info and p_info["first_server_day"] and self.day >= p_info["first_server_day"] - 1)
            if rank_items and (near_level or near_era):
                for i, v in rank_items.items():
                    self.inv[i] += 0.301                  # one kill on the right map: chance 0.301 of the tier item (T)
                self.inv[BE] += 150 * m
                kills += 1
            else:
                short = {ROLLA: (need[ROLLA] - self.inv[ROLLA]) / (240 * m), ORE: (need[ORE] - self.inv[ORE]) / (24 * m),
                         BE: (need[BE] - self.inv[BE]) / (30 * m)}
                pick = max(short, key=short.get)
                if short[pick] <= 0:
                    if self.stamina < 250:        # nothing short: bank stamina (regeneration stops at 300)
                        break
                    pick = ROLLA
                if pick == ROLLA:
                    self.inv[ROLLA] += 1200 * m; taps_g += 1
                elif pick == ORE:
                    self.inv[ORE] += 120 * m; taps_i += 1
                else:
                    self.inv[BE] += 150 * m; kills += 1
            self.stamina -= 5
        self.day_stam.update(kills=kills, gold=taps_g, iron=taps_i)

    # ---------- dailies
    def daily_open(self):
        if self.daily == "level":
            return self.level >= 10
        return self.idx >= SUB.index("Blackiron3")

    def claim_dailies(self):
        if self.claimed == self.day or not self.daily_open():
            return
        self.claimed = self.day
        m = self.mult()
        self.stamina = min(self.stamina + 40, 1200)
        self.inv[DAWN] += 170
        # Daily login check-in rewards (T: TbDailyRewardInfo)
        login_rew = DAILY_LOGIN.get(self.day, {})
        for k_str, v in login_rew.items():
            self.inv[int(k_str)] += v
            self.collected[int(k_str)] += v
        use = 1.0 if self.day >= 4 else 0.2
        if use < 1:
            self.tools += 1 - use
        else:
            use += self.tools
            self.tools = 0
        per = {ORE: 639 * m, ROLLA: 4400 * m, BE: 549 * m, SAND: 630 * m}       # 25 tools at x3.35 / 3.35 (stamina_budget.md)
        for k, v in per.items():
            self.inv[k] += v * use
        # Daily dungeon + explore spare-gear melt yields (T: TbItemInfo.RecycleReward = 5 Refined Ore / Purple, 10 / Orange).
        # Conservative baseline: ~2 spare Purple + 1 spare Orange equivalent melted per day once Elite+, fewer before day 4.
        melt_refined = 20 if self.day >= 4 else 10
        melt_raw = int(120 * m)
        self.inv[REFINED] += melt_refined
        self.inv[ORE] += melt_raw
        # Kingdom shop lifetime stock (100 Refined Ore per 1,000 island currency, 3x = 300 per unlocked island map):
        # tracked once per island entered so non-Dawnium kingdom ore feeds +30/+35/+40 gear walls without hammers.
        if not hasattr(self, "kingdom_ore_bought"):
            self.kingdom_ore_bought = set()
        for m_id, _ in self.entered:
            if m_id >= 11 and m_id not in self.kingdom_ore_bought:
                self.kingdom_ore_bought.add(m_id)
                self.inv[REFINED] += 300
                self.note(f"kingdom shop (map {m_id}): bought 3x 100 Refined Ore (3,000 island currency, after Stellatie)")
        # Spend spare Stellatie in 10-pulls (TbGachaInfo ShowRedDotMinCount=10) when pushing past Elite / blocks
        if self.inv[STELL] >= 10:
            pulls = int(self.inv[STELL] // 10) * 10
            self.inv[STELL] -= pulls
            self.stell_pulled += pulls
            self.spent[NAME[STELL]] += pulls
            self.note(f"skill gacha: pulled {pulls} Stellatie (total pulled {self.stell_pulled})")
        # F2P Dawnium priority: 1) extra Daily Dungeon attempts (250 D -> gear melts + shards);
        # Vault Refined Ore is NOT a routine daily buy (only last-resort fallback if short right at a +5 wall).
        if self.day >= 4 and self.inv[DAWN] >= 250:
            self.inv[DAWN] -= 250
            self.spent[NAME[DAWN]] += 250
            self.inv[REFINED] += 15  # conservative extra dungeon junk-gear melt yield
            self.note("daily dungeon: bought extra attempts (250 D -> shards + junk melts)")
        elif self.up % 5 == 4 and self.inv[REFINED] < 310 and self.inv[DAWN] >= 100:
            self.inv[DAWN] -= 100
            self.inv[REFINED] += 100
            self.spent[NAME[DAWN]] += 100
            self.note("vault fallback: bought 100 Refined Ore for 100 Dawnium (blocked at +5 wall)")
        self.note(f"dailies ({'level 10' if self.daily == 'level' else 'Apprentice III'} variant): +40 stamina, +170 Dawnium, "
                  f"+{melt_refined} Refined Ore (gear melts), {use * 25:.0f} realm tools used" + ("" if use >= 1 else ", rest banked for day 4"))

    def vault(self):
        if self.vault_day != self.day and self.level >= 18 and (11, 6) in self.entered:
            self.vault_day = self.day
            self.stamina += 30

    # ---------- time
    def tick(self, active):
        self.stamina = min(self.stamina + STAMINA_REGEN, STAMINA_CAP) if self.stamina < STAMINA_CAP else self.stamina
        self.bed_tick()
        if not active:
            return
        self.claim_dailies()
        self.vault()
        budget = self.oph                                    # objects or fights this hour
        for _ in range(4):                                   # a level-up or promotion can open more regions within the hour
            self.try_promote()
            used = self.work(budget)
            if used == 0:
                self.bed_decision(stuck=True)
                self.try_promote()
                used = self.work(budget)
            budget -= used
            self.spend_stamina(keep=0)
            self.spend_upgrades()
            self.bed_decision(stuck=False)
            if budget <= 0 or used == 0:
                break
        if budget == self.oph:
            self.idle()

    def idle(self):
        if (self.day, "idle") in self.blocked_seen:
            return
        self.blocked_seen[(self.day, "idle")] = 1
        bl = getattr(self, "last_blocked", [])
        why = "; ".join(f"{self.reg[k]['name']} ({w})" for k, w in bl[:3]) or "nothing open at this level"
        self.note(f"nothing to clear: {why}. Waiting on XP/resources: upgrades, stamina, Bed.")
        if bl and self.first_block is None:
            k = bl[0][0]
            d = self.reg[k]
            w = self.fight_win(str(d["ent"]), d["level"], d["sub"], k)
            self.first_block = dict(day=self.day, hour=self.hour, region=d["name"], level=self.level, up=self.up, slot=self.slot,
                                    win=w, power=self.power(), stage=d["ent"], reg_level=d["level"])

    def active_hours(self, day):
        if day == 1:
            return range(0, 14)
        n = 12 if day <= 3 else 8 if day <= 7 else 6
        return range(8, 8 + n)

    def end_of_day(self):
        cap = self.caps()
        st, up = self.day_stam, self.day_upg
        if st or up:
            self.note(f"day total: stamina {st['kills']} kills, {st['gold']} gold taps, {st['iron']} iron taps (x{self.mult()}); "
                      f"upgrades gear +{up['gear']} steps (now +{self.up}), slot +{up['slot']} steps (now {self.slot}); "
                      f"upgrades are chosen by rating per Rolla-equivalent cost")
        self.day_stam, self.day_upg = Counter(), Counter()
        rec = dict(day=self.day, level=self.level, xp=int(self.xp), rank=U.rank_name(self.sub), power=self.power(), up=self.up,
                   slot=self.slot, cleared=len(self.cleared), entered=len(self.entered), goddess=self.goddess,
                   inv={NAME[k]: int(v) for k, v in self.inv.items() if k in (ROLLA, ORE, REFINED, BE, DAWN, SAND) and v},
                   spent={k: int(v) for k, v in self.spent.items()},
                   got={NAME[k]: int(v) for k, v in self.collected.items() if k in (ROLLA, ORE, REFINED, BE, DAWN, SAND)},
                   bed=int(self.bed_store), cap=cap["player_level"], stamina=int(self.stamina), lost=int(self.xp_lost),
                   xpsrc={k: int(v) for k, v in self.day_xp.items()}, nobj=dict(self.day_obj))
        self.records.append(rec)
        self.spent, self.collected = Counter(), Counter()
        self.day_xp, self.day_obj = Counter(), Counter()

    def run(self, days):
        for day in range(1, days + 1):
            self.day = day
            act = set(self.active_hours(day))
            last_act = max(act) if act else 23
            for h in range(24):
                self.hour = h
                self.tick(h in act)
                if h == last_act and self.bed_since is not None:
                    cap_lv = self.caps()["player_level"]
                    if self.level < cap_lv:
                        gain = 2.0 * self.bed_rate()
                        before = self.level
                        self.day_xp["bed_speedup_2h"] += gain
                        self.add_xp(gain)
                        self.note(f"free 2h Bed speedup used at end of push: +{gain:,.0f} XP ({before}->{self.level})")
            self.end_of_day()
        return self.records


# ------------------------------------------------------------------ report
def hm(t):
    return f"d{t[0]} {t[1]:02d}h"


def day_lines(P, day):
    """Key decisions of one day, collapsed: region/Goddess spam becomes counts."""
    out, ent, god = [], [], []
    for d, h, t in P.log:
        if d != day:
            continue
        if t.startswith("entered "):
            ent.append(t.split(" (")[0][8:])
        elif t.startswith("cleared "):
            pass
        elif t.startswith("Goddess statue"):
            god.append(t)
        elif t.startswith("day total"):
            out.append(f"{h:02d}h {t}")
        else:
            out.append(f"{h:02d}h {t}")
    head = []
    if ent:
        head.append(f"Entered {len(ent)} regions: {ent[0]} ... {ent[-1]}" if len(ent) > 3 else "Entered " + ", ".join(ent))
    if god:
        head.append(f"{len(god)} Goddess statues lit ({god[-1].split(': ')[0].replace('Goddess statue ', 'now ').split(' lit')[0]} in total); last: {god[-1]}")
    return head + out


def table(P, recs):
    rows = ["| Day | Level (cap) | Rank | Power | Gear + / slot | Regions cleared | Goddesses | XP gained (objects / fights / Bed) | Held at 24:00 | Spent that day |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    f = lambda d, keys=None: ", ".join(f"{v:,} {k}" for k, v in d.items() if not keys or k in keys) or "-"
    keys = ("Rolla", "Raw Ore", "Battle Essence", "Refined Ore")
    for r in recs:
        x = r["xpsrc"]
        rows.append(f"| {r['day']} | {r['level']} ({r['cap']}) | {r['rank']} | {r['power']:,} | +{r['up']} / {r['slot']} | "
                    f"{r['cleared']} | {r['goddess']} | {x.get('objects', 0):,} / {x.get('fights', 0):,} / {x.get('bed', 0):,} | "
                    f"{f(r['inv'], keys)}; Bed store {r['bed']:,} XP | {f(r['spent'])} |")
    return "\n".join(rows)


def blocks_table(P):
    rows = ["| Region (entrance fight) | Blocked at | Level / power / gear+ / slot | Win | Region level | Resolved at | Level / power / gear+ / slot | Hours waited |",
            "|---|---|---|---|---|---|---|---|"]
    for k, b in sorted(P.blocks.items(), key=lambda kv: kv[1]["start"]):
        e = b.get("end")
        hrs = ((e["at"][0] - b["start"][0]) * 24 + e["at"][1] - b["start"][1]) if e else None
        rows.append(f"| {b['name']} (stage {b['stage']}) | {hm(b['start'])} | {b['level']} / {b['power']:,} / +{b['up']} / {b['slot']} | "
                    f"{b['win']:.0%} | {b['reg_level']} | " + (f"{hm(e['at'])} | {e['level']} / {e['power']:,} / +{e['up']} / {e['slot']} | {hrs} |"
                                                               if e else "not by the end | - | - |"))
    return "\n".join(rows)


def pace_blocks(P):
    """Pace mode: fights the pace gate let through although the sim says they are lost (check these in game)."""
    rows = ["| Region | Stage | Kind | Player level when taken | Region level | Sim win then |", "|---|---|---|---|---|---|"]
    bad = [(k, sid, v) for (k, sid), v in P.pace_sim.items() if v and v[0] < .5]
    for k, sid, (w, lv, rl) in sorted(bad, key=lambda x: (x[2][1], x[0])):
        rows.append(f"| {P.reg[k]['name']} | {sid} | {P.reg[k]['fights'][sid]['kind']} | {lv} | {rl} | {w:.0%} |")
    n = sum(1 for v in P.pace_sim.values() if v)
    return f"{len(bad)} of {n} fights taken in pace mode are lost in the sim at that level.\n\n" + "\n".join(rows)


def expert_ready(P):
    """Is Expert I (day 12+) affordable at the end of the run? Not executed: the sim and rating stop at Elite III."""
    nxt = "Silver1"
    need = {int(k): v for k, v in json.loads(DB.sub[nxt][3] or "{}").items()}
    return {NAME.get(i, i): (int(P.inv[i]), v) for i, v in need.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--daily", choices=("level", "rank"), default="level", help="dailies open at level 10 or at Apprentice III")
    ap.add_argument("--gate", choices=("entrance", "full", "pace"), default="entrance")
    ap.add_argument("--count", choices=("placements", "progress"), default="placements",
                    help="what is collected and its XP: placements (10 x factor each) or Progress>0 placements (Progress x factor)")
    ap.add_argument("--pace-k", type=int, default=PACE_K)
    ap.add_argument("--objects-per-hour", type=int, default=100)
    ap.add_argument("--seeds", type=int, default=6)
    ap.add_argument("--s-rank", action="store_true", help="daily gear dungeon cleared at S: Orange gear")
    ap.add_argument("--rebuild", action="store_true", help="rebuild data\\planner_regions.json")
    ap.add_argument("--md", help="write the day-by-day markdown to this file")
    ap.add_argument("--log", action="store_true", help="print the decision log")
    a = ap.parse_args()
    if a.rebuild:
        build_static(force=True)
    E.S_RANK = a.s_rank
    P = Planner(daily=a.daily, gate=a.gate, objects_per_hour=a.objects_per_hour, seeds=a.seeds, s_rank=a.s_rank,
                count=a.count, pace_k=a.pace_k)
    recs = P.run(a.days)
    body = [table(P, recs), "", "### Entrance fights that blocked the walk", "", blocks_table(P), "",
            "Expert I (needs server day 12) at the end of the run, held vs needed: " + json.dumps(expert_ready(P)), ""]
    for r in recs:
        body.append(f"#### Day {r['day']}: level {r['level']}, {r['rank']}, power {r['power']:,}")
        body += [f"- {x}" for x in day_lines(P, r["day"])]
        body.append("")
    if a.gate == "pace":
        body += ["### Fights the sim would still block (pace mode)", "", pace_blocks(P), ""]
    text = "\n".join(body)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(table(P, recs))
    print()
    print(blocks_table(P))
    if a.log:
        print("\n".join(text.split("\n")[len(recs) + 8:]))


if __name__ == "__main__":
    main()
