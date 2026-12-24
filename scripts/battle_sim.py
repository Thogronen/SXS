"""Sword x Staff battle simulator: ranks the 4 relics to slot per element. Read-only (sxs.db opened read-only).

  python scripts\\battle_sim.py                       # all classes, PvE and PvP (a few minutes)
  python scripts\\battle_sim.py --class Fashi         # Mage only
  python scripts\\battle_sim.py --owned my_relics.txt # only relics you own (ids or names, one per line)
  python scripts\\battle_sim.py --pools 11,21,31      # only relics in these chest pools
  python scripts\\battle_sim.py --hits                # predicted hit numbers to check in game
  python scripts\\battle_sim.py --checks              # boss fights with and without pets and partners
  python scripts\\battle_sim.py --parties             # every legal partner party against the team dungeon boss
  companions: --companions FILE, --pet NAME|none, --party a,b,c|none, --no-companions
Model and assumptions: notes\\battle_sim.md, notes\\companions.md
"""
import argparse, copy, csv, itertools, json, math, os, random, re, sqlite3, sys
import companions

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
db = sqlite3.connect("file:%s/data/sxs.db?mode=ro" % ROOT.replace("\\", "/"), uri=True)

# ---------------------------------------------------------------- your character (stat screen, 2026-12-16)
# The stat screen excludes Charm stats (checked against two in-game hits), so those are added below.
LEVEL, SUBRANK, SUBRANK_IDX = 45, "Bronze1", 5
SHEET = {"Attack": 6660, "Defence": 4920, "MaxHp": 32800, "Speed": 3690,
         "CritRatePercent": 0.0532, "CritPowerPercent": 0.548, "CritAvoidPercent": 0.0528, "BlockPercent": 0.0416,
         "BlockValuePercent": 0.062, "DmgAddPercent": 0.02, "DmgReducePercent": 0.028, "CureAddPercent": 0.234,
         "MonsterDmgAddScale": 0.03, "MonsterDmgReduceScale": 0.02}
ASSUMED = {"ElementMaster": 280, "KongFuMaster": 0, "KongFuResistance": 140, "EffectRate": 153, "EffectDodge": 162,
           "WindDamageAdd": 540, "WaterDamageAdd": 66, "FireDamageAdd": 324, "LightDamageAdd": 204,
           "DarkDamageAdd": 144, "WindDamageReduce": 144, "WaterDamageReduce": 198, "FireDamageReduce": 50,
           "LightDamageReduce": 144, "DarkDamageReduce": 156}
# Mage Charms equipped: Heart of Flame, Elemental Mystery, Elemental Body, Tough Soul (rank 6, slot level 38)
MAGE_CHARMS = {"FireDamageAdd": 764, "ElementMaster": 180, "ElementResistance": 180, "MaxHp": 2026}
ELEMENTS = ["Wind", "Water", "Fire", "Light", "Dark"]
CLASSES = {"Fashi": "Mage", "Shushi": "Sorcerer", "Xianzhe": "Sage",
           "Zhanshi": "Warrior", "Huwei": "Knight", "Doushi": "Duelist"}
# survival weight in the score: -ln(time to kill) + w * ln(time to die)
SURVIVE_W = {"Fashi": .35, "Shushi": .35, "Xianzhe": .5, "Zhanshi": .5, "Huwei": .8, "Doushi": .35}
CLASS2_LEVEL = CLASS1_LEVEL = 20
SKILL_RANK, SKILL_LEVEL = 6, 38          # rank 6 fits the observed Blazing Fire Ring hits; slot levels are 38-39
RELIC_LEVEL, RELIC_STAR = 5, 0           # Bronze1 cap; star 0 assumed
SLOT_BONUS = 0.2                          # TbGameSettings.TreasureSlotPropAddRate
PVP_GAP = 0.3                             # facts R006: equal Power at level 44 gives s = +0.3

# ---------------------------------------------------------------- tables
def q(sql, *a):
    return db.execute(sql, a).fetchall()

CURVE_IDS = {1, 3, 50, 2010, 2011, 1801, 3060, 3061, 3062, 3063, 3064, 3065, 4005}
# companions: skill rank curves, passive level curve, pet and partner stat curves
CURVE_IDS |= {1901, 2001, 2021, 2022, 2023, 2050, 2051, 3000, 3001, 3011, 3012}
CURVE_IDS |= set(range(5000, 5019)) | {5080, 5081, 5082}
CURVE_IDS |= {r[0] for r in q("select LevelPropID from TbRolePropGroupInfo where SubRank=?", SUBRANK)}
for (j,) in q("select LevelPropId from TbTreasureInfo"):
    CURVE_IDS |= set(json.loads(j).values())
CURVES = {}
with open(ROOT + "/data/level_props.csv", encoding="utf-8") as f:
    wanted = {str(i) for i in CURVE_IDS}
    next(f)
    for line in f:
        cid, lv, prop, raw, _ = line.rstrip("\n").split(",")
        if cid in wanted:
            CURVES.setdefault((int(cid), int(lv)), {})[prop] = int(raw)
# Rank curves for the region ladder: the monsters' level curves and the player's level constants of EVERY sub-rank,
# only at the levels the region table uses (all levels would be 640k rows). The engines pick them by the player's sub-rank.
def _region_levels():
    import csv
    path = os.path.join(ROOT, "data", "entities", "region_requirements.csv")
    if not os.path.exists(path):
        return set()
    return {int(r["level"]) for r in csv.DictReader(open(path, encoding="utf-8-sig")) if r["level"].isdigit()}
REGION_LEVELS = _region_levels()
_rank_ids = {str(r[0]) for r in q("select LevelPropID from TbRolePropGroupInfo where ID in (1, 10, 11, 12, 13)")}
with open(ROOT + "/data/level_props.csv", encoding="utf-8") as f:
    next(f)
    for line in f:
        cid, lv, prop, raw, _ = line.rstrip("\n").split(",")
        if cid in _rank_ids and int(lv) in REGION_LEVELS:
            CURVES.setdefault((int(cid), int(lv)), {}).setdefault(prop, int(raw))
FLOAT = {p for (p, fl) in q("select PropType, Float from TbPropCfgInfo") if fl}

def scaled(prop, raw):
    return raw / 10000 if prop in FLOAT else float(raw)

def curve(cid, lv):
    return {p: scaled(p, v) for p, v in CURVES.get((cid, lv), {}).items()}

def add(a, b, k=1.0):
    for p, v in b.items():
        a[p] = a.get(p, 0) + v * k
    return a

battle = json.loads(q("select Battle from TbGameSettings")[0][0])
def setting(name, default):
    v = battle.get(name)
    return default if v is None else (v / 10000 if abs(v) > 10 else v)
MIN_CRIT, MIN_BLOCK = setting("MinCritPowerPercent", 1.3), setting("MinBlockValuePercent", 1.3)
FIXED_LIMIT = setting("FixedDmgLimitPercent", 0.5)
LEVEL_OFFSET = {a: b / 10000 for a, b in q("select LevelOffset, DamageScale from TbFightLevelOffsetDamageInfo")}
# rank gap damage (PvE only): BattleFormulaHandler.DamageRankOffsetDamage, facts B041
RANK_SCALE = {r: v / 10000 for r, v in q("select Rank, DamageScale from TbFightRankOffsetDamageInfo")}
SUBRANKS = ["None", "Norank"] + [r + str(i) for r in ("Blackiron", "Bronze", "Silver", "Gold", "Saint", "Legend", "Angel") for i in (1, 2, 3)]
SUBRANKS += ["%s%d_%d" % (r, t, i) for r in ("Godtouched", "Demigod") for t in (1, 2, 3) for i in (1, 2, 3)]
def rank_scale(subrank):
    """subrank is the name ("Bronze1") or the enum index (5)."""
    if isinstance(subrank, int):
        subrank = SUBRANKS[subrank]
    rank = re.sub(r"_\d+$", "", subrank) if "_" in subrank else re.sub(r"\d+$", "", subrank)
    if rank in ("Godtouched", "Demigod"):
        rank = subrank.split("_")[0]
    return RANK_SCALE.get(rank, 0.0)

# ---------------------------------------------------------------- characters
PROF = {r[0]: (json.loads(r[1]), r[2], r[3]) for r in
        q("select Profession, FeatureProps, LevelPropId, PrePro from TbProfessionBaseInfo")}

def base_stats():
    b = curve(1, LEVEL)
    add(b, curve(50, SUBRANK_IDX))
    return b

def class_part(cls):
    """(stats this class contributes, raw base stats after the class's percent bonus)."""
    feat, lp, pre = PROF[cls]
    base, part = base_stats(), {}
    pct = {}
    for k, v in feat.items():
        if k.endswith("Rate") and k.startswith("Base"):
            pct[k[:-4]] = v / 10000
        else:
            add(part, {k: scaled(k, v)})
    eff = {k: v * (1 + pct.get(k, 0)) for k, v in base.items() if k.startswith("Base")}
    for k in ("MaxHp", "Attack", "Defence", "Speed"):
        part[k] = eff["Base" + k]
    add(part, {k: v for k, v in curve(lp, CLASS2_LEVEL if pre != "None" else CLASS1_LEVEL).items() if not k.startswith("Base")})
    if pre != "None":
        add(part, {k: v for k, v in curve(PROF[pre][1], CLASS1_LEVEL).items() if not k.startswith("Base")})
    return part, eff

PLAYER_BASE = curve(3, LEVEL)           # BaseElementMaster/Add/... from RolePropGroup 1

def character(cls):
    mage, _ = class_part("Fashi")
    new, eff = class_part(cls)
    s = dict(PLAYER_BASE)
    add(s, SHEET)
    add(s, ASSUMED)
    add(s, mage, -1)
    add(s, new)
    if cls == "Fashi":
        add(s, MAGE_CHARMS)
    return s, eff

# ---------------------------------------------------------------- relics
def load_relics(pools=None, owned=None, tasks=False):
    meta = {int(r["id"]): r for r in csv.DictReader(open(ROOT + "/notes/relics_all.csv", encoding="utf-8-sig"))}
    out = []
    for cid, lp, lprops, sprops, scale in q(
            "select ClassId, LevelPropId, LevelPropTypes, StarPropTypes, StarScalePropId from TbTreasureInfo"):
        m = meta.get(cid)
        if not m or (m["task"] != "0") != tasks:    # task relics: the table value is the finished task
            continue
        if pools and not (set(m["pools"].replace(";", " ").replace(",", " ").split()) & pools):
            continue
        if owned is not None and str(cid) not in owned and m["name"].lower() not in owned:
            continue
        cur = CURVES.get((json.loads(lp).get("0", 0), RELIC_LEVEL), {})
        star = CURVES.get((scale, RELIC_STAR), {})
        stats = {}
        for p in json.loads(lprops) + json.loads(sprops):
            if p in cur:
                add(stats, {p: scaled(p, cur[p]) * (star.get(p, 10000) / 10000)})
        if stats:
            out.append({"id": cid, "name": m["name"], "q": m["quality"], "el": m["element"], "stats": stats,
                        "pools": m["pools"]})
    return out

def with_relics(stats, eff, relics):
    s = dict(stats)
    for r in relics:
        for p, v in r["stats"].items():
            v *= SLOT_BONUS
            if p.startswith("Base") and p.endswith("Percent"):
                stat = p[4:-7]
                add(s, {stat: eff.get("Base" + stat, 0) * v})
            elif p.startswith("HangUp") or p.startswith("MonsterSpecial"):
                continue
            else:
                add(s, {p: v})
    return s

# ---------------------------------------------------------------- skills
def coef(sid, attr="SkillAttack"):
    """[(attack fraction, fixed damage)] per SkillAttackN plus cooldown in turns, from the tables."""
    ec = q("select EcEntityId from TbSkillInfo where ClassId=?", sid)[0][0]
    ent = q("select PropFactors, RankPropId from TbEntityProp where EntityId=?", ec)
    if not ent:
        return [], 0
    fac, rp = json.loads(ent[0][0]), ent[0][1]
    player = rp == 2010
    rank = {k: v / 10000 for k, v in CURVES.get((rp, SKILL_RANK if player else 1), {}).items()}
    lv = CURVES.get((1801, SKILL_LEVEL), {})
    out = []
    for i in (1, 2):
        a = "SkillAttack%d" % i
        if a in fac:
            frac = fac[a] / 10000 * rank.get(a, 1.0)
            f = "SkillFixedAttack%d" % i
            fixed = lv.get(f, 0) * rank.get(f, 1.0) * fac.get(f, 0) / 10000 if player else 0
            out.append((frac, fixed))
    return out, fac.get("CD", 0) // 10000

def sk(sid, el, hits=1, area=1, falloff=0.0, ctrl=0.0, **extra):
    c, cd = coef(sid)
    c = c or [(0, 0)]
    frac = [c[min(len(c) - 1, 1 if (len(c) > 1 and i == hits - 1) else 0)] for i in range(hits)]
    return dict(id=sid, el=el, hits=frac, area=area, falloff=falloff, cd=cd, ctrl=ctrl, **extra)

# area = how many enemies one cast can hit; ctrl = base chance the target loses its next turn
LOADOUT = {
    "Fashi": [sk(10031, "Fire", area=5), sk(10072, "Fire", hits=3, area=3, each=True), sk(10028, "Fire", area=3),
              sk(10036, "Wind", hits=7, area=3)],
    "Shushi": [sk(10075, "Light", hits=2, area=4, each=True), sk(10034, "Fire", hits=2, area=5, each=True),
               sk(10038, "Water", area=3, ctrl=.3), sk(10003, "Water", area=3)],
    "Xianzhe": [sk(10076, "Dark", area=4), sk(10081, "Dark"), sk(10025, "None", summon=(.45, 5)),
                sk(10021, "None", heal=("MaxHp", 10021))],
    "Zhanshi": [sk(10052, "None", area=4, ctrl=.6), sk(10014, "None", hits=4, area=3, each=True), sk(10009, "None", ctrl=.5),
                sk(10011, "None", hits=3)],
    "Huwei": [sk(10048, "None", hits=4, area=4, ctrl=.3, bounce=True), sk(10010, "None", ctrl=.4), sk(10044, "Water", area=3),
              sk(10046, "None", shield=("Defence", 1.0))],
    "Doushi": [sk(10055, "Dark"), sk(10053, "None", hits=5, area=3, each=True), sk(10042, "Fire"),
               sk(10016, "None", area=3)],
}
# Charms (passives) that are not on the stat sheet. Values assumed: their damage lives in status entities.
PROCS = {
    "Fashi": dict(proc=[]),                  # the four equipped Charms are plain stats
    "Shushi": dict(proc=[("Light", .3, .35, None)], burn=(.2, .15)),
    "Xianzhe": dict(proc=[], dot=(.4, .15)),
    "Zhanshi": dict(proc=[("Wind", .4, .25, None)], lifesteal=.031, counter=(.5, .5)),
    "Huwei": dict(proc=[], counter=(.3, .5), block=.10, shield0=.08),
    "Doushi": dict(proc=[], cheat_death=True),
}
# Wind's Delight: the skill row has no damage. Factor taken from the in-game description (rank 6, level 38: 32.3%+386)
WIND_WAVE = 0.323 / 0.7
def _guess_wind():
    r = {k: v / 10000 for k, v in CURVES[(2010, SKILL_RANK)].items()}
    fixed = CURVES[(1801, SKILL_LEVEL)]["SkillFixedAttack1"] * r["SkillFixedAttack1"] * WIND_WAVE
    return [(WIND_WAVE * r["SkillAttack1"], fixed)] * 7
LOADOUT["Fashi"][3]["hits"] = _guess_wind()
FALLBACK = dict(id=0, el="None", hits=[(.45, 300)], area=1, falloff=0, cd=0, ctrl=0)
FALLOFF = {10003: .25, 10036: .35}
for loadout in LOADOUT.values():
    for s in loadout:
        s["falloff"] = FALLOFF.get(s["id"], s["falloff"])

# ---------------------------------------------------------------- monsters
_skill_text = {}
def skill_element(sid):
    """Element a skill's in-game text says it deals: an element, "None" (physical) or "" (no damage named)."""
    if not _skill_text:
        import csv, re
        with open(os.path.join(ROOT, "data", "strings_en_zh.csv"), encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                if r["key_or_source"].endswith("_func_desc"):
                    m = re.search(r"\b(Wind|Water|Fire|Light|Dark|Physical)\s+(?:DMG|damage)", re.sub(r"<[^>]*>", "", r["english"]), re.I)
                    _skill_text[r["key_or_source"]] = "" if not m else "None" if m[1].lower() == "physical" else m[1].title()
    return _skill_text.get("item_%d_func_desc" % sid, "")

def monster(mid, group, level):
    g = q("select ActiveSkills, PropCfg from TbMonsterGroupInfo where MonsterId=? and GroupNo=?", mid, group)[0]
    cfg = json.loads(g[1])
    lp = q("select LevelPropID from TbRolePropGroupInfo where ID=? and SubRank=?", cfg["PropGroupId"], SUBRANK)[0][0]
    stats = {p: v * cfg["PropFactors"].get(p, 0) / 10000 for p, v in curve(lp, int(level)).items()}
    stats["RankScale"] = rank_scale(SUBRANK)    # the monster's rank; players take SUBRANK_IDX
    skills = []
    for sid in json.loads(g[0]):
        c, cd = coef(sid)
        el, known = skill_element(sid), bool(c and c[0][0] > 0)
        if known or el:                # no coefficient in the tables: the fallback hit, with the named element
            skills.append(dict(id=sid, el=el or "None", hits=c[:1] if known else [(.5, 0)], area=1, falloff=0, cd=cd, ctrl=0))
    if not skills:
        skills = [dict(FALLBACK, hits=[(.5, 0)])]
    return dict(name=q("select Memo_en from TbMonsterInfo where Id=?", mid)[0][0], stats=stats, skills=skills)

def stage(sid):
    lv, waves, grp = q("select Level, WaveMonsterIds, MonsterGroupNo from TbStageInfo where Id=?", sid)[0]
    return [(monster(m, grp, lv), int(lv)) for m in json.loads(waves)[0]]

# team stages (SupportTeam and a team play mode): how many partners can join you
TEAM_SIZE = {st: n for n, types in q("select TeamMaxPlayer, StageTypes from TbGamePlayModeInfo where GamePlayMode='DailyDungeon'")
             for st in json.loads(types)}
PVE = {"farm (lv44 wolf pair)": [62044], "farm (lv44 pack+rider)": [63044],
       "boss Golem lv44": [64044], "boss Geocrusher (dungeon)": [30105], "boss Golem lv50": [64050]}
STAGES = {k: stage(v[0]) for k, v in PVE.items()}
ALLY_SLOTS = {}
for _k, _v in PVE.items():
    _type, _team = q("select Type, SupportTeam from TbStageInfo where Id=?", _v[0])[0]
    ALLY_SLOTS[_k] = TEAM_SIZE.get(_type, 1) - 1 if _team else 0
SLOTS_OF = {id(STAGES[k]): n for k, n in ALLY_SLOTS.items()}

# importers (tier_list.py ...) get no companions; the command line loads companions.json
COMP = companions.Companions(sys.modules[__name__], companions.none_config())

def use_companions(cfg):
    global COMP
    COMP = companions.Companions(sys.modules[__name__], cfg)

# ---------------------------------------------------------------- combat
READY_AT_START = {10046}      # skills whose entity has ResetCDAtStart (Huwei shield)

class Unit:
    def __init__(self, stats, skills, level, side, player, procs=None, heal_scale=1.0):
        self.s, self.skills, self.level, self.side, self.player = stats, skills, level, side, player
        self.procs, self.heal_scale = procs or {}, heal_scale
        self.max = self.hp = stats["MaxHp"]
        self.rank_scale = stats.get("RankScale", rank_scale(SUBRANK_IDX))
        self.shield = stats["MaxHp"] * self.procs.get("shield0", 0)
        # skills start on cooldown (user, in game): CD n = first used on your turn n+1
        self.cd = {s["id"]: s["cd"] + 1 for s in skills if s.get("cd") and s["id"] not in READY_AT_START and not s.get("ready")}
        self.skip = False
        self.ctrl_acc = self.ctrl_p = 0.0
        self.summons = []
        self.cheat = self.procs.get("cheat_death", False)
        self.interval = 100000 / math.sqrt(max(1.0, stats["Speed"]))
        self.t = self.interval
        self.dealt = 0.0
        self.taken = 0.0
        self.pet = None                       # assist skill of the deployed pet
        self.turns = self.casts = self.stacks = self.pet_shields = 0
        self.uses = {}
        self.buffs = []                       # [turns left, {stat: added}]
        self.weak = 0.0                       # expected ATK reduction on this unit's next turn
        self.hp_lost = 0.0
        self.amp = 1.0                        # next damaging cast deals this much more (Energy Burst)
        self.bless = None                     # [turns left, absorb] of Void Blessing's max HP bonus, modelled as a shield
        for s in skills:
            if "bless" in s and player:       # "casts once before battle starts"
                frac, flat, turns = s["bless"]
                bonus = self.max * frac + flat
                self.shield += bonus
                self.bless = [turns, bonus]

def hit_damage(a, d, frac, fixed, el, pvp, rng, block_bonus=0.0):
    """One hit, following BattleFormulaHandler.Damage. rng=None returns the expected value."""
    A, D = a.s, d.s
    atk, deff = A["Attack"], D["Defence"]
    n = (atk * frac + fixed) * atk / (atk + deff)
    crit_p = min(1, max(0, .05 + A.get("CritRatePercent", 0) + A.get("CritRatePercentValue", 0) / (A.get("BaseCritRatePercentValue") or 1)
                        - D.get("CritAvoidPercent", 0) - D.get("CritAvoidPercentValue", 0) / (D.get("BaseCritAvoidPercentValue") or 1)))
    block_p = min(1, max(0, D.get("BlockPercent", 0) + block_bonus + D.get("BlockPercentValue", 0) / (D.get("BaseBlockPercentValue") or 1)
                         - A.get("BlockAvoidPercent", 0) - A.get("BlockAvoidPercentValue", 0) / (A.get("BaseBlockAvoidPercentValue") or 1)))
    flat = A.get("DmgAdd", 0) - D.get("DmgReduce", 0)
    n += max(-FIXED_LIMIT * n, flat * frac)
    if el == "None":
        add_ = sum(A.get(e + "DamageAdd", 0) for e in ELEMENTS) / 5 / (D.get("BaseElementReduce") or 1)
        red = sum(D.get(e + "DamageReduce", 0) for e in ELEMENTS) / 5 / (A.get("BaseElementAdd") or 1)
        ma = max(0, A.get("KongFuMaster", 0) / (D.get("BaseKongFuResistance") or 1))
        mr = max(0, D.get("KongFuResistance", 0) / (A.get("BaseKongFuMaster") or 1))
    else:
        add_ = A.get(el + "DamageAdd", 0) / (D.get("BaseElementReduce") or 1)
        red = D.get(el + "DamageReduce", 0) / (A.get("BaseElementAdd") or 1)
        ma = max(0, A.get("ElementMaster", 0) / (D.get("BaseElementResistance") or 1))
        mr = max(0, D.get("ElementResistance", 0) / (A.get("BaseElementMaster") or 1))
    n *= (1 + add_ + ma) / (1 + red + mr)
    scale_a = A.get("PlayerDmgAddScale" if d.player else "MonsterDmgAddScale", 0)
    scale_d = D.get("PlayerDmgReduceScale" if a.player else "MonsterDmgReduceScale", 0)
    n *= (1 + A.get("DmgAddPercent", 0) + scale_a) / max(.1, 1 + D.get("DmgReducePercent", 0) + scale_d)
    if not pvp:
        diff = a.level - d.level
        k = 1 + LEVEL_OFFSET.get(abs(diff), max(LEVEL_OFFSET.values()))
        n = n * k if diff > 0 else n / k
        gap = a.rank_scale - d.rank_scale      # scales rise with rank, so the sign is the rank order
        n = n * (1 + gap) if gap > 0 else n / (1 - gap)
    else:
        n *= 1 + PVP_GAP
    cm = max(MIN_CRIT, 1 + A.get("CritPowerPercent", 0) - D.get("CritAvoidPercent", 0))
    bm = max(MIN_BLOCK, 1 + D.get("BlockValuePercent", 0) - A.get("BlockAvoidPercent", 0))
    if rng is None:
        return n * (block_p / bm + (1 - block_p) * (1 + crit_p * (cm - 1))), block_p
    if rng.random() <= block_p:
        return n / bm, 1.0
    return n * (cm if rng.random() <= crit_p else 1), 0.0

def chance(rng, p):
    return p if rng is None else float(rng.random() < p)

def effect_chance(a, d, base):
    return min(1, base * (1 + a.s.get("EffectRate", 0) / a.s["BaseEffectRate"])
               / max(.1, 1 + d.s.get("EffectDodge", 0) / d.s["BaseEffectDodge"]))

def hurt(u, dmg):
    soak = min(u.shield, dmg)
    u.shield -= soak
    u.hp -= dmg - soak
    u.taken += dmg
    if u.pet and u.pet["on"] == "hurt":
        u.hp_lost += dmg - soak
        while u.pet_shields < u.pet["max"] and u.hp_lost >= u.pet["step"] * u.max * (u.pet_shields + 1):
            frac, flat = u.pet["amount"][0]
            u.pet_shields += 1
            u.shield += (u.s["Defence"] * frac + flat) * u.heal_scale
    if u.hp <= 0 and u.cheat:
        u.cheat, u.hp = False, u.max * .25

def pick(u, enemies, allies=()):
    """Every skill that is off cooldown and useful now, strongest first. All of them are cast this turn."""
    def value(s):
        if "heal" in s:
            return 1e9 if u.hp < .65 * u.max else -1
        if "ally_heal" in s:
            return 1e9 if any(a.hp < .65 * a.max for a in (u,) + tuple(allies) if a.hp > 0) else -1
        if "prebuff" in s or "bless" in s:
            return -1
        if "amp" in s:
            return 5.5e6 if u.amp == 1.0 else -1
        if "selfbuff" in s:
            return 5e6
        if "shield" in s:
            return 1e8 if u.shield <= 0 else -1
        if "summon" in s:
            return 1e7 if not u.summons else -1
        n = min(s["area"], len(enemies))
        return sum(f for f, _ in s["hits"]) * (n if s.get("each") or len(s["hits"]) == 1 else (1 + .5 * (n - 1)))
    ready = [s for s in u.skills if u.cd.get(s["id"], 0) <= 0 and value(s) > 0]
    return sorted(ready, key=value, reverse=True)

def add_stats(u, stats, sign=1):
    u.s = dict(u.s)                          # stats dicts are shared between fights: copy before changing
    add(u.s, stats, sign)

def pet_trigger(u, hit, enemies, pvp, rng):
    """The deployed pet's assist skill after one of your casts. hit = enemies damaged, or None for an ally cast."""
    pet = u.pet
    if pet is None:
        return
    if hit is None:
        if pet["on"] == "ally":
            u.hp = min(u.max, u.hp + (u.max * pet["heal"][0] + pet["heal"][1]) * (1 + u.s.get("CureAddPercent", 0)) * u.heal_scale)
        return
    if pet["on"] != "damage" or not hit:
        return
    if "limit" in pet:                       # "n times every m turns"
        times, window = pet["limit"]
        key = (u.turns - 1) // window
        if u.uses.get(key, 0) >= times:
            return
        u.uses[key] = u.uses.get(key, 0) + 1
    order = sorted(enemies, key=lambda t: t not in hit)
    for t in order[:pet["area"]]:
        dmg = hit_damage(u, t, *pet["hit"], pet["el"], pvp, rng)[0]
        if pet.get("large") and t.s.get("Resilience"):    # assumed: bosses with a Resilience bar are large
            dmg *= 1 + pet["large"]
        hurt(t, dmg)
        u.dealt += dmg
    if "weaken" in pet:
        base, cut = pet["weaken"]
        p = effect_chance(u, order[0], base)
        if rng is None:
            order[0].weak = max(order[0].weak, p * cut)
        elif rng.random() < p:
            order[0].weak = cut

def act(u, enemies, pvp, rng, allies=()):
    for k in u.cd:
        u.cd[k] -= 1
    for s in pick(u, enemies, allies):       # list is fixed at the start of the turn
        if s["cd"]:
            u.cd[s["id"]] = s["cd"] + 1      # CD n = unavailable for the next n of your turns
        if "ally_heal" in s:
            t = min((a for a in (u,) + tuple(allies) if a.hp > 0), key=lambda a: a.hp / a.max)
            frac, flat = s["ally_heal"]
            t.hp = min(t.max, t.hp + (u.max * frac + flat) * (1 + u.s.get("CureAddPercent", 0)) * u.heal_scale)
            continue
        if "selfbuff" in s:
            u.buffs.append([s["selfbuff"]["turns"], s["selfbuff"]["stats"]])
            add_stats(u, s["selfbuff"]["stats"])
            continue
        if "amp" in s:
            u.amp = s["amp"]
            continue
        hit = cast(u, s, enemies, pvp, rng)
        if "summon" not in s:
            pet_trigger(u, hit, enemies, pvp, rng)

def cast(u, s, enemies, pvp, rng):
    if "heal" in s:
        c = json.loads(q("select PropFactors from TbEntityProp where EntityId=(select EcEntityId from TbSkillInfo where ClassId=?)", s["heal"][1])[0][0]) if "_heal" not in s else None
        if c:
            rk = CURVES[(2010, SKILL_RANK)]
            s["_heal"] = (c["SkillCureByHp"] / 10000 * rk["SkillCureByHp"] / 10000,
                          CURVES[(1801, SKILL_LEVEL)]["SkillFixedCure"] * rk["SkillFixedCure"] / 10000 * c["SkillFixedCure"] / 10000)
        frac, fixed = s["_heal"]
        u.hp = min(u.max, u.hp + (u.max * frac + fixed) * (1 + u.s.get("CureAddPercent", 0)) * u.heal_scale)
        return
    if "shield" in s:
        u.shield = max(u.shield, u.s[s["shield"][0]] * s["shield"][1] * u.heal_scale)
        return
    if "summon" in s:
        u.summons = [s["summon"][0]] * s["summon"][1]
        return
    order = list(enemies)
    if rng:
        rng.shuffle(order)
    elif not u.player and len(order) > 1:    # monsters spread their hits over a team
        k = u.casts % len(order)
        order = order[k:] + order[:k]
    u.casts += 1
    amp, u.amp = u.amp, 1.0
    targets = order[:max(1, min(s["area"], len(order)))]
    seen = {}
    plan = []
    if s.get("each"):
        plan = [(t, h) for h in s["hits"] for t in targets]
    elif len(s["hits"]) > 1:
        for i, h in enumerate(s["hits"]):
            plan.append((targets[i % len(targets)], h))
    else:
        plan = [(t, s["hits"][0]) for t in targets]
    if s.get("bounce"):                      # bounce skills hit each enemy once
        plan = plan[:len(targets)]
    controlled = set()
    for t, (frac, fixed) in plan:
        k = (1 - s["falloff"]) ** seen.get(id(t), 0)
        seen[id(t)] = seen.get(id(t), 0) + 1
        dmg, blocked = hit_damage(u, t, frac, fixed, s["el"], pvp, rng, t.procs.get("block", 0))
        dmg *= k
        dmg *= amp
        for el, p, mult, only in u.procs.get("proc", []):
            if only is None or s["el"] in only:
                pr = chance(rng, p)
                if pr:
                    dmg += pr * hit_damage(u, t, mult, 0, el, pvp, None)[0]
        hurt(t, dmg)
        u.dealt += dmg
        if u.procs.get("lifesteal"):
            u.hp = min(u.max, u.hp + dmg * u.procs["lifesteal"])
        if "counter" in t.procs and t.hp > 0:
            p, mult = t.procs["counter"]
            pr = chance(rng, p * (blocked if t.procs.get("block") else 1))
            if pr:
                back = pr * hit_damage(t, u, mult, 0, "None", pvp, None)[0]
                hurt(u, back)
                t.dealt += back
        if s["ctrl"] and id(t) not in controlled and not t.s.get("Resilience"):
            controlled.add(id(t))
            p = effect_chance(u, t, s["ctrl"])
            if rng is None:
                t.ctrl_p = 1 - (1 - t.ctrl_p) * (1 - p)   # one turn can only be lost once
            elif rng.random() < p:
                t.skip = True
    return targets

def turn_start(u):
    pet = u.pet
    if pet and pet["on"] == "low_hp" and u.hp < pet["below"] * u.max:
        u.hp = min(u.max, u.hp + (u.max * pet["heal"][0] + pet["heal"][1]) * (1 + u.s.get("CureAddPercent", 0)) * u.heal_scale)

def turn_end(u):
    for b in u.buffs:
        b[0] -= 1
        if b[0] <= 0:
            add_stats(u, b[1], -1)
    u.buffs = [b for b in u.buffs if b[0] > 0]
    if u.bless:
        u.bless[0] -= 1
        if u.bless[0] <= 0:
            u.shield = max(0.0, u.shield - u.bless[1])
            u.bless = None
    pet = u.pet
    if not pet or pet["on"] != "turn_end":
        return
    if pet["skill"] == 16005 and not u.stacks:          # refreshed every turn, so it stays up
        u.stacks = 1
        add_stats(u, {p: u.s[p] * frac + flat for p, (frac, flat) in pet["buff"].items()})
        u.interval = 100000 / math.sqrt(u.s["Speed"])
    elif pet["skill"] == 16007:
        frac, flat = pet["buff"]["Defence"]
        step = u.pet_step = getattr(u, "pet_step", u.s["Defence"] * frac + flat)
        u.stacks += 1
        if u.stacks < pet["stacks"]:
            add_stats(u, {"Defence": step})
        else:
            add_stats(u, {"Defence": step}, -(u.stacks - 1))
            u.stacks = 0
            u.shield += (u.s["Defence"] * pet["shield_amount"][0] + pet["shield_amount"][1]) * u.heal_scale

def turn(u, enemies, pvp, rng, allies=()):
    u.turns += 1
    u.ctrl_acc, u.ctrl_p = u.ctrl_acc + u.ctrl_p, 0.0
    if u.skip or u.ctrl_acc >= 1:
        if u.ctrl_acc >= 1:
            u.ctrl_acc -= 1
        u.skip = False
        u.weak = 0.0
        return
    turn_start(u)
    weak, u.weak = u.weak, 0.0
    if weak:
        cut = u.s["Attack"] * weak
        add_stats(u, {"Attack": -cut})
    act(u, enemies, pvp, rng, allies)
    if weak:
        add_stats(u, {"Attack": cut})
    turn_end(u)
    if not enemies:
        return
    extra = 0.0
    if u.summons:
        sm = u.summons.pop()
        if isinstance(sm, tuple):            # a summon with its own attacks (Stonechief): Rock Break and Earthquake alternate
            single, aoe, area, w, atkm = sm
            a = copy.copy(u)
            a.s = dict(u.s, Attack=u.s["Attack"] * atkm)
            n = min(area, len(enemies))
            d1 = hit_damage(a, enemies[0], single, 0, "None", pvp, None)[0] * (w * .5)
            hurt(enemies[0], d1)
            u.dealt += d1
            for t in enemies[:n]:
                d2 = hit_damage(a, t, aoe, 0, "None", pvp, None)[0] * (w * .5)
                hurt(t, d2)
                u.dealt += d2
        else:
            extra += sm
    for key in ("burn", "dot"):
        if key in u.procs:
            p, mult = u.procs[key]
            extra += p * mult * 2
    if extra:
        t = enemies[0]
        dmg = hit_damage(u, t, extra, 0, "Dark" if "dot" in u.procs else "Fire", pvp, None)[0]
        hurt(t, dmg)
        u.dealt += dmg

def run(units, pvp, rng=None, max_turns=30, immortal=()):
    """Fight until one side is dead or the first unit has had max_turns turns. Units in `immortal` side cannot die."""
    turns = 0
    while turns < max_turns:
        live = [u for u in units if u.hp > 0 or u.side in immortal]
        sides = {u.side for u in live}
        if len(sides) < 2:
            break
        u = min(live, key=lambda x: x.t)
        if units[0] not in live and u.t > max_turns * units[0].interval:
            break                            # you are down and your team has run out of time
        u.t += u.interval
        if u is units[0]:
            turns += 1
        turn(u, [e for e in live if e.side != u.side], pvp, rng, [a for a in live if a.side == u.side and a is not u])
    return units

def make(cls, stats, side, pvp):
    return Unit(stats, LOADOUT[cls], LEVEL, side, True, PROCS[cls], heal_scale=.5 if pvp else 1.0)

def foes(spec, side=1):
    return [Unit(m["stats"], m["skills"], lv, side, False) for m, lv in spec]

def ally(name, pvp=False):
    stats, d = COMP.partner_base(name)
    u = Unit(stats, COMP.partner_skills(name, d), d["level"], 0, True, heal_scale=.5 if pvp else 1.0)
    u.name = name
    return u

def team(cls, stats, spec, pvp):
    """You (with your pet) plus the fielded partners, if this fight allows a team. Index 0 is you."""
    me = make(cls, stats, 0, pvp)
    me.pet = COMP.pet()
    if me.pet:                               # a what-if pet brings its stats with it
        me.s = COMP.add_to_player(me.s, None)
        me.max = me.hp = me.s["MaxHp"]
        me.interval = me.t = 100000 / math.sqrt(me.s["Speed"])
    slots = 0 if pvp else SLOTS_OF.get(id(spec), 0)
    units = [me] + [ally(n, pvp) for n in COMP.cfg["party"][:slots]]
    for u in units[1:]:
        for s in u.skills:
            if "prebuff" in s and not any(getattr(x, "blessed", False) for x in units):
                bonus = u.max * s["prebuff"][0] + s["prebuff"][1]
                for x in units:              # modelled as extra absorbable HP, once
                    x.shield += bonus
                    x.blessed = True
    return units

# ---------------------------------------------------------------- scoring
def ttk_ttd(cls, stats, spec, pvp):
    """Smooth time-to-kill and time-to-die (game time units), expected values."""
    us = team(cls, stats, spec, pvp)
    them = [make(spec[0], spec[1], 1, pvp)] if pvp else foes(spec)
    total = sum(u.max + u.shield for u in them)
    run(us + them, pvp, None, 40, immortal=(0, 1))
    ttk = total / max(1, sum(u.dealt for u in us)) * (us[0].t - us[0].interval)
    us = team(cls, stats, spec, pvp)
    me = us[0]
    them = [make(spec[0], spec[1], 1, pvp)] if pvp else foes(spec)
    ehp = me.max + me.shield
    run(us + them, pvp, None, 40, immortal=(0, 1))
    ttd = ehp / max(1, me.taken) * (me.t - me.interval)
    return ttk, ttd

def score(cls, stats, scen, pvp):
    tot = 0
    for spec in scen.values():
        k, d = ttk_ttd(cls, stats, spec, pvp)
        tot += -math.log(k) + SURVIVE_W[cls] * math.log(d)
    return tot / len(scen)

def winrate(cls, stats, spec, pvp, n=200):
    wins, turns = 0, 0
    for i in range(n):
        rng = random.Random(1000 + i)
        us = team(cls, stats, spec, pvp)
        me = us[0]
        them = [make(spec[0], spec[1], 1, pvp)] if pvp else foes(spec)
        if pvp and rng.random() < .5:
            me.t += 1e-6
        run(us + them, pvp, rng, 30)
        alive = [u for u in them if u.hp > 0]
        if any(u.hp > 0 for u in us) and not alive:
            wins += 1
        elif me.hp > 0 and pvp:
            wins += me.hp / me.max > sum(u.hp for u in alive) / sum(u.max for u in alive)
    return wins / n

# ---------------------------------------------------------------- ranking
def best_loadouts(cls, relics, scen, pvp):
    stats, eff = character(cls)
    pick4 = {e: [] for e in ELEMENTS}
    singles = {}
    zero = score(cls, stats, scen, pvp)
    for e in ELEMENTS:
        pool = [r for r in relics if r["el"] == e]
        singles[e] = sorted(((score(cls, with_relics(stats, eff, [r]), scen, pvp) - zero, r) for r in pool),
                            key=lambda x: (-x[0], x[1]["id"]))
        pick4[e] = [r for _, r in singles[e][:4]]
    for e in ELEMENTS:                       # refine each element with the other four fixed
        rest = [r for o in ELEMENTS if o != e for r in pick4[o]]
        cands = [r for _, r in singles[e][:7]]
        if len(cands) > 4:
            pick4[e] = list(max(itertools.combinations(cands, 4),
                                key=lambda c: score(cls, with_relics(stats, eff, rest + list(c)), scen, pvp)))
    return stats, eff, pick4, singles

def describe(r):
    return "%d %s (%s; %s)" % (r["id"], r["name"], r["q"], ", ".join(
        "%s +%s" % (p, ("%.1f%%" % (v * 100)) if p in FLOAT else int(v)) for p, v in r["stats"].items()))

def report(cls, relics):
    base, _ = character(cls)
    print("\n" + "=" * 100)
    print("%s  (ATK %d, DEF %d, HP %d, SPD %d)" % (CLASSES[cls], base["Attack"], base["Defence"], base["MaxHp"], base["Speed"]))
    pvp_scen = {CLASSES[c]: (c, character(c)[0]) for c in CLASSES}
    for mode, scen, pvp in (("PvE", STAGES, False), ("PvP", pvp_scen, True)):
        stats, eff, pick4, singles = best_loadouts(cls, relics, scen, pvp)
        chosen = [r for e in ELEMENTS for r in pick4[e]]
        final = with_relics(stats, eff, chosen)
        print("\n--- %s %s: four per element (number = score gain of that relic alone, %%)" % (CLASSES[cls], mode))
        gain = {r["id"]: g for e in ELEMENTS for g, r in singles[e]}
        for e in ELEMENTS:
            print("  %s" % e)
            for r in sorted(pick4[e], key=lambda r: -gain[r["id"]]):
                print("     %+5.2f  %s" % (100 * gain[r["id"]], describe(r)))
            nxt = [(g, r) for g, r in singles[e] if r not in pick4[e]][:2]
            print("     next: " + "; ".join("%+.2f %d %s" % (100 * g, r["id"], r["name"]) for g, r in nxt))
        print("  scenario                    time-to-kill (bonus off -> on)   time-to-die      win rate")
        for name, spec in scen.items():
            k0, d0 = ttk_ttd(cls, stats, spec, pvp)
            k1, d1 = ttk_ttd(cls, final, spec, pvp)
            print("  %-27s %6.0f -> %6.0f (%+5.1f%%)   %6.0f -> %6.0f   %3.0f%% -> %3.0f%%" % (
                name, k0, k1, 100 * (k1 / k0 - 1), d0, d1,
                100 * winrate(cls, stats, spec, pvp), 100 * winrate(cls, final, spec, pvp)))

def fight_line(cfg, stats, spec, n=400):
    use_companions(cfg)
    k, d = ttk_ttd("Fashi", stats, spec, False)
    return "time-to-kill %6.0f   time-to-die %6.0f   win %3.0f%%" % (k, d, 100 * winrate("Fashi", stats, spec, False, n))

def checks(cfg):
    """The boss fights without companions, with the configured ones, and with each what-if pet."""
    st, _ = character("Fashi")
    base = dict(cfg, pet={"name": None}, party=[])
    for name, spec in STAGES.items():
        if not name.startswith("boss"):
            continue
        slots = ALLY_SLOTS[name]
        print("\n%s  (%s)" % (name, "team, %d partner slots" % slots if slots else "solo stage: partners cannot join"))
        print("  %-34s %s" % ("no companions", fight_line(base, st, spec)))
        if cfg["pet"].get("name") or (slots and cfg["party"]):
            label = "+".join(([cfg["pet"]["name"]] if cfg["pet"].get("name") else []) + cfg["party"][:slots])
            print("  %-34s %s" % ("configured: " + label, fight_line(cfg, st, spec)))
        for pet in companions.PETS:
            c = dict(cfg, pet=dict(cfg["pet"], name=pet))
            print("  %-34s %s" % ("what-if pet " + pet, fight_line(c, st, spec)))

def parties(cfg):
    """Every legal party of your partners against each team boss, best first."""
    st, _ = character("Fashi")
    for name, spec in STAGES.items():
        slots = ALLY_SLOTS[name]
        if not slots:
            continue
        rows = []
        for combo in itertools.combinations(cfg["partners"], min(slots, len(cfg["partners"]))):
            use_companions(dict(cfg, party=list(combo)))
            k, d = ttk_ttd("Fashi", st, spec, False)
            rows.append((winrate("Fashi", st, spec, False, 400), -math.log(k) + SURVIVE_W["Fashi"] * math.log(d),
                         "+".join(combo), k, d))
        print("\n%s, %d partners (level %d), sorted by win rate then score" % (name, slots, cfg["partner_level"]))
        for w, sc, label, k, d in sorted(rows, reverse=True):
            print("  %-24s time-to-kill %6.0f   time-to-die %6.0f   win %3.0f%%" % (label, k, d, 100 * w))
    use_companions(cfg)

def hits():
    # observed 2026-12-16: Blazing Fire Ring hit 7379 (Shielded Sylvanwolf Warrior) and 6471 (Sylvanwolf Shaman)
    st, _ = character("Fashi")
    print("Predicted non-crit Mage hits, level 40 Battle Test targets (skill slot level %d, rank %d)" % (SKILL_LEVEL, SKILL_RANK))
    for mid in (3403, 3404, 3204):
        m = monster(mid, 1, 40)
        t = Unit(m["stats"], m["skills"], 40, 1, False)
        t.s = dict(t.s, BlockPercent=0, BlockPercentValue=0)
        me = make("Fashi", dict(st, CritRatePercent=-1), 0, False)
        print("  %-28s %s" % (m["name"], "; ".join("%s %.0f" % (
            q("select name from items where id=?", k["id"])[0][0],
            hit_damage(me, t, *k["hits"][0], k["el"], False, None)[0]) for k in me.skills)))

def battle_test(rounds=10):
    """The in-game Battle Test (unlimited HP, monsters hit for 1): predicted average damage per round at Difficulty 1."""
    st, _ = character("Fashi")
    for sid, label in ((72000, "Minion Monster"), (72001, "Boss"), (72004, "Dual Elite Monsters")):
        mids = json.loads(q("select WaveMonsterIds from TbStageInfo where Id=?", sid)[0][0])[0]
        me = make("Fashi", st, 0, False)
        them = [Unit(m["stats"], m["skills"], 40, 1, False) for m in (monster(i, 1, 40) for i in mids)]
        me.max = me.hp = 1e12
        run([me] + them, False, None, rounds, immortal=(0, 1))
        print("  %-15s difficulty 1: about %d damage per round over %d rounds" % (label, me.dealt / rounds, rounds))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--class", dest="cls", help="Fashi, Shushi, Xianzhe, Zhanshi, Huwei, Doushi (or English name)")
    ap.add_argument("--owned")
    ap.add_argument("--pools")
    ap.add_argument("--hits", action="store_true")
    ap.add_argument("--test", action="store_true", help="predict the in-game Battle Test result")
    ap.add_argument("--skill-rank", type=int)
    ap.add_argument("--relic-level", type=int, help="relic slot level (default 5)")
    ap.add_argument("--survive", type=float, help="survival weight, overrides the per-class value")
    ap.add_argument("--mastery", type=float, help="your Elemental/Physical Mastery from the stat screen")
    ap.add_argument("--companions", help="config file (default scripts/companions.json)")
    ap.add_argument("--no-companions", action="store_true", help="ignore pets and partners (the old model)")
    ap.add_argument("--pet", help="what-if pet name, or none")
    ap.add_argument("--party", help="partners fielded, comma separated, or none")
    ap.add_argument("--checks", action="store_true")
    ap.add_argument("--parties", action="store_true")
    a = ap.parse_args()
    cfg = companions.none_config() if a.no_companions else companions.load(a.companions)
    if a.pet:
        cfg["pet"] = dict(cfg["pet"], name=None if a.pet.lower() == "none" else a.pet.title())
    if a.party:
        cfg["party"] = [] if a.party.lower() == "none" else [n.strip().title() for n in a.party.split(",")]
    use_companions(cfg)
    print("companions: pet %s; party %s%s" % (cfg["pet"].get("name") or "none", "+".join(cfg["party"]) or "none",
          " (ASSUMED party, team stages only)" if cfg["party"] else ""))
    if a.skill_rank:
        SKILL_RANK = a.skill_rank
        for c, lst in LOADOUT.items():
            for s in lst:
                new, _ = coef(s["id"])
                if s["id"] == 10036:
                    s["hits"] = _guess_wind()
                elif new:
                    s["hits"] = [new[min(len(new) - 1, 1 if len(new) > 1 and i == len(s["hits"]) - 1 else 0)]
                                 for i in range(len(s["hits"]))]
    if a.mastery is not None:
        ASSUMED["ElementMaster"] = ASSUMED["KongFuMaster"] = a.mastery
    if a.relic_level:
        RELIC_LEVEL = a.relic_level
    if a.survive is not None:
        SURVIVE_W = {c: a.survive for c in CLASSES}
    if a.checks:
        checks(cfg)
        sys.exit()
    if a.parties:
        parties(cfg)
        sys.exit()
    if a.test:
        battle_test()
        sys.exit()
    if a.hits:
        hits()
        sys.exit()
    owned = None
    if a.owned:
        owned = {l.strip().lower() for l in open(a.owned, encoding="utf-8") if l.strip()}
    relics = load_relics(set(a.pools.split(",")) if a.pools else None, owned)
    wanted_cls = [c for c in CLASSES if not a.cls or a.cls.lower() in (c.lower(), CLASSES[c].lower())]
    print("candidate relics: %d" % len(relics))
    for c in wanted_cls:
        report(c, relics)
