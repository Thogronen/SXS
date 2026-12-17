"""Try every set of four Techniques (attacks, summon, heal, blessing, damage buff) against one map camp and rank them. Simulated, not measured. Read-only.

  python scripts\build_search.py                       # the lone-cactus camp (2318) in Passion Orchard
  python scripts\build_search.py --camp 1717 --have 10031,10072,10036,10030     # Sand Cluster
Profile (stats, Charms, levels) and the owned Technique pool are below. Charms: see CHARM_* below (Technique sets first,
then a second stage tries Charm swaps on the best Technique sets).
The engine has no positions: `area` is the most enemies a cast can reach, and --spread halves it (Lightning Chain
jumps up to 4 grids, so it is not halved).
"""
import argparse, itertools, json, math, os, random, statistics, sys
from concurrent.futures import ProcessPoolExecutor
import msgpack
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import region_sim as r
import battle_sim as bs

ME = {"Attack": 9030, "Defence": 7100, "MaxHp": 32200, "Speed": 5470}   # profile screenshot, 2026-12-17 (later one)
MY_POWER, MY_LEVEL, TECH_LEVEL, CHARM_LEVEL = 128000, 50, 41, 40
RANK = {10001: 5, 10072: 7, 10502: 5, 10000: 7, 10003: 7, 10005: 7, 10006: 7, 10028: 7, 10004: 5, 10019: 7, 10020: 7, 10060: 7}   # read by import_skills.py from the Skill screen (2026-12-17); 10019, 10020 and 10060 are rank 7 on the same screen; unlisted = 6, which the same screen shows for Lightning Chain, Ice Spike, Frosty Nova and the four equipped orange ones without stars
# id: (element, hits on one target, most targets, extra)
POOL = {10000: ("Water", 1, 1, {}), 10001: ("Wind", 5, 1, {}), 10003: ("Water", 1, 3, {}),
        10004: ("Light", 1, 3, {}), 10005: ("Wind", 1, 3, {"ctrl": .3}), 10006: ("Wind", 1, 5, {}),
        10028: ("Fire", 1, 3, {}), 10030: ("Light", 1, 9, {}), 10031: ("Fire", 1, 5, {}),
        10035: ("Water", 1, 3, {"ctrl": .4}), 10036: ("Wind", 7, 3, {}), 10038: ("Water", 1, 3, {"ctrl": .3}),
        10072: ("Fire", 3, 3, {"each": True}),
        # non-attack Techniques and the Sorcerer-line ones the user does not own yet (kind: see skill()). T = table, A = assumed (notes\facts.md B060-B066)
        10019: ("None", 1, 3, {"kind": "summon"}),      # Stonechief Summon: Rock Break (1 target) / Earthquake (3-grid square) alternate, Physical
        10020: ("None", 1, 1, {"kind": "heal"}),        # Healing Touch: heals the lowest-HP ally (you alone here); the dispel is not modelled
        10060: ("None", 1, 1, {"kind": "bless"}),       # Void Blessing: max HP bonus for 3 turns, cast once before the battle
        10034: ("Fire", 2, 5, {"each": True}),          # Fiery Star Trail (Sorcerer): Fire Doom DMG twice, 3-grid circle
        10075: ("Light", 2, 4, {"each": True}),         # Light of Dawn (Sorcerer): Light Doom DMG twice, 1x8 line
        10041: ("None", 1, 1, {"kind": "amp"})}         # Energy Burst (Sorcerer): next damaging Technique deals 50% more
NOT_OWNED = (10034, 10075, 10041)         # Sorcerer Techniques the user has not got (Skill-page import 2026-12-17): searched only when ticked
OWNED = tuple(i for i in POOL if i not in NOT_OWNED)
SUMMON = {10019: 3181}                    # Technique -> summoned monster (TbSummonMonsterAdditive / TbSummonMonsterFix)
BLESS_FAC = {10060: 24190}                # Technique -> status entity holding the HP bonus factors
BLESS_TURNS, AMP = 3, 1.5
CURRENT = (10031, 10072, 10036, 10030)      # assumed: profile set with Lightning Chain for Tempest Sphere

# ---- Charms (passive skills). T = table-verified, A = assumed; notes\facts.md B-CH1 .. B-CH3
CHARMS_NOW = (10554, 10555, 10502, 10512)   # equipped now (Mana Surge, Elemental Mystery, Lightning Mystery, Unstable Aura)
CHARMS_OWNED = (10502, 10512, 10513, 10520, 10521, 10522, 10550, 10554, 10555, 10559, 10561, 10569, 10578, 10583, 10587, 10602)   # Charm tab screenshots
CHARM_STAT = (10520, 10521, 10522, 10550, 10554, 10555, 10559, 10583, 10587)   # plain stat passives: PassivePropFactors x level curve x rank curve (T)
# damage procs: id: (hit entity whose SkillAttack1 is the damage factor (T), element, chance per hit, only these Technique elements)
CHARM_PROC = {10502: (10530, "Light", .30, None),            # Lightning Mystery: 30% per hit, 65.25% (T)
              10512: (10850, "Wind", .25, None),             # Unstable Aura: 25% per hit, 45% (T; was a 40% guess). Knock-back not modelled
              10569: (11670, "Wind", .30 / 3, ("Wind",))}    # Wind's Shadow: 30% on every 3rd Wind hit on one target, 34.2% (T); averaged to 10% per Wind hit (A). The 20% delay is not modelled
CHARM_SHIELD = {10513: 1000}                                 # Gale Shield: shield = 1000/10000 of the ShieldByTargetHp curve (T; which rank curve row: A). Its break damage (40%, 1 grid) is not modelled
CHARM_HARMONY = {10602: 3200}                                # Elemental Harmony: ElementMaster per distinct damaging element equipped, up to 4 (T factor; level curve row 1901: A)
CHARM_NO_MODEL = {10561: "Flaming Path: burns grids near the caster as it moves or starts a turn; needs grid positions and a burn rule that is not decoded",
                  10578: "Curse Resonance: more damage per ailment or debuff on the target; the engine tracks no debuffs on enemies"}
CHARM_MODELLED = CHARM_STAT + tuple(CHARM_PROC) + tuple(CHARM_SHIELD) + tuple(CHARM_HARMONY)
CHARM_MIN_GAIN = .05          # a Charm swap is suggested only if the replayed win rate rises by at least this much (A: about 2 standard errors of a 400-fight replay)

def name(sid):
    return bs.q("select name from items where id=?", sid)[0][0]

def summon_row(sid):
    """Table numbers of a summon Technique (exported to the site, so JavaScript only needs the rank): its attacks and what it inherits."""
    mon = SUMMON[sid]
    skills = json.loads(bs.q("select ActiveSkills from TbMonsterGroupInfo where MonsterId=? and GroupNo=0", mon)[0][0])
    rock, quake = bs.coef(skills[0])[0][0][0], bs.coef(skills[1])[0][0][0]
    add = json.loads(bs.q("select PropAdditions from TbSummonMonsterAdditive where ClassId=?", mon)[0][0])
    grp = bs.q("select RankGroup from TbSummonMonsterAdditive where ClassId=?", mon)[0][0]
    rf = {rk: [json.loads(pf)["Attack"], json.loads(pf)["Speed"]] for rk, pf in
          bs.q("select Rank, PropFactors from TbSummonRankAdditiveFactor where RankGroup=?", grp)}
    return dict(rock=rock, quake=quake, atk=add["Attack"], spd=add["Speed"], rf=rf)

def skill(sid, spread):
    el, hits, area, extra = POOL[sid]
    extra = dict(extra)
    kind = extra.pop("kind", "attack")
    bs.SKILL_LEVEL, bs.SKILL_RANK = TECH_LEVEL, RANK.get(sid, 6)
    if kind != "attack":
        if spread:
            area = max(1, area // 2)
        s = dict(id=sid, el="None", hits=[(0, 0)], area=1, falloff=0, cd=bs.coef(sid)[1], ctrl=0)
        rk, lv = bs.CURVES[(2010, bs.SKILL_RANK)], bs.CURVES[(1801, bs.SKILL_LEVEL)]
        if kind == "heal":
            c = json.loads(bs.q("select PropFactors from TbEntityProp where EntityId=(select EcEntityId from TbSkillInfo where ClassId=?)", sid)[0][0])
            s["heal"] = ("MaxHp", sid)
            s["_heal"] = (c["SkillCureByHp"] / 10000 * rk["SkillCureByHp"] / 10000,
                          lv["SkillFixedCure"] * rk["SkillFixedCure"] / 10000 * c["SkillFixedCure"] / 10000)
        elif kind == "bless":
            c = json.loads(bs.q("select PropFactors from TbEntityProp where EntityId=?", BLESS_FAC[sid])[0][0])
            r3 = bs.CURVES[(3000, bs.SKILL_RANK)]
            s["bless"] = (c["StatusAdd1"] / 10000 * r3["StatusAdd1"] / 10000,
                          lv["StatusFixedAdd2"] * r3["StatusFixedAdd2"] / 10000 * c["StatusFixedAdd2"] / 10000, BLESS_TURNS)
        elif kind == "summon":
            m = summon_row(sid)
            rf = m["rf"][bs.SKILL_RANK]
            s["summon"] = ((m["rock"], m["quake"], area, math.sqrt(m["spd"] / 10000 * rf[1] / 10000), m["atk"] / 10000 * rf[0] / 10000), 5)
            s["ready"] = True                # "Zero Initial CD"
        elif kind == "amp":
            s["amp"] = AMP
        return s
    if spread and sid != 10030:
        area = max(1, area // 2)
    s = bs.sk(sid, el, hits=hits, area=area, **extra)
    if sid == 10036:
        s["hits"] = bs._guess_wind()
    s["falloff"] = bs.FALLOFF.get(sid, 0)
    return s

def passive(sid):
    rp, grp, rf, fac = bs.q("select PassiveRankPropId, PassiveGroupLevelPropId, PassiveRankFactorId, PassivePropFactors "
                            "from TbSkillInfo where ClassId=?", sid)[0]
    lp = bs.q("select LevelPropId from TbEntityPropGroupLevelInfo where GroupId=? and SubRank=?", grp, bs.SUBRANK)[0][0]
    want, rows = {(str(lp), str(CHARM_LEVEL)), (str(rp), str(RANK.get(sid, 6))), (str(rf), str(RANK.get(sid, 6)))}, {}
    with open(bs.ROOT + "/data/level_props.csv", encoding="utf-8") as f:
        for line in f:
            c, lv, p, raw, _ = line.rstrip("\n").split(",")
            if (c, lv) in want:
                rows.setdefault(c, {})[p] = int(raw)
    out = {}
    for p, fac_p in json.loads(fac).items():
        v = rows[str(lp)].get(p, 0) * rows.get(str(rp), {}).get(p, 10000) / 1e4 * fac_p / 1e4
        out[p] = bs.scaled(p, v * rows.get(str(rf), {}).get(p, 10000) / 1e4)
    return out

def camp(camp_id):
    """(region, monsters): every member placement of a camp, each with its own stage's monsters."""
    global ROUNDS
    if camp_id < 0:                                  # a single stage, e.g. -1293 = the Cyclopean Geocrusher boss
        regs = json.load(open(bs.ROOT + "/data/entities/region_requirements.json", encoding="utf-8"))["regions"].values()
        region = next(v for v in regs if v["explore_boss_stage"] == "stage %d" % -camp_id)
        f = r.fight(-camp_id, region)
        ROUNDS = f["rounds"]
        return region, f["mons"]
    ents = [json.loads(line) for line in open(bs.ROOT + "/data/entities/map_instances.jsonl", encoding="utf-8")]
    ents = [p for p in ents if p["map"] == 12]
    ids = next(p for p in ents if p["inst"] == camp_id)["comps"]["LoEntityCampComponent"][0]
    members = [p for p in ents if p["inst"] in ids]
    regs = json.load(open(bs.ROOT + "/data/entities/region_requirements.json", encoding="utf-8"))["regions"].values()
    stages = [p["comps"]["LoStageBehStageComponent"][0][0] for p in members]
    with open(bs.ROOT + "/work/cfg/unlock/12.g.bin", "rb") as f:       # same cell lookup as region_sim.placements
        u = msgpack.Unpacker(raw=False, strict_map_key=False)
        u.feed(f.read())
        cells = next(u)[1]
    pos = next(p for p in ents if p["inst"] == camp_id)["pos"]
    num = next((int(k) for k, (inner, _) in cells.items() if pos in inner),
               next(int(k) for k, (inner, border) in cells.items() if pos in inner + border))
    region = next(v for v in regs if v["map"] == 12 and v["region"] == num)
    ROUNDS = 20
    return region, [m for s in stages for m in r.fight(s, region)["mons"]]

def setup(camp_id, power, spread, kind=False):
    REG_, MONS_ = camp(camp_id)
    setup_with(REG_, MONS_, ROUNDS, power, spread, kind)

def setup_with(region, mons, rounds, power, spread, kind=False):
    """Same as setup() for an encounter already built (the site export uses this for every region's fights)."""
    global REG, MONS, STATS, SPREAD, KIND, ROUNDS
    KIND = kind
    REG, MONS, ROUNDS = region, mons, rounds
    SPREAD = spread
    r.POWER_NOW, char = MY_POWER, bs.character
    STATS = r.player_stats("Shushi", MY_LEVEL, MY_POWER, 1.0)
    STATS.update(ME)
    for p in ME:
        STATS[p] *= power / MY_POWER
    _EFFECT.clear()
    s = r.suppression((power - REG["recommended_cr"]) / REG["recommended_cr"], REG["level"])
    you = 1 + s if s > 0 else 1 / (1 - s)
    # monsters get the mirror boost when you are under-powered: the game code allows it (BattleFormulaHandler
    # IsCombatRatingSuppressionEfective); the per-monster value is server-side, so this is the user's reading (--harsh turns it on)
    r.GAP[0], r.GAP[1] = you, (1 / you if s < 0 and not KIND else 1.0)

_EFFECT = {}
_CSV = {}

def curve_row(cid, level):
    """data\\level_props.csv row (prop -> raw) of one curve at one level; the file is read once."""
    if not _CSV:
        with open(bs.ROOT + "/data/level_props.csv", encoding="utf-8") as f:
            next(f)
            for line in f:
                c, lv, p, raw, _ = line.rstrip("\n").split(",")
                if int(c) in (1801, 2010, 3000, 3021, 1901):
                    _CSV.setdefault((int(c), int(lv)), {})[p] = int(raw)
    return _CSV[(cid, level)]

def hit_coef(entity):
    return json.loads(bs.q("select PropFactors from TbEntityProp where EntityId=?", entity)[0][0])["SkillAttack1"] / 1e4

def charm_effect(charms, techs):
    """(stats with these Charms added, procs) for a Charm set used with a Technique set. Cached.
    Only Elemental Harmony looks at the Techniques (distinct damaging elements)."""
    charms = tuple(sorted(charms))
    els = len({POOL[t][0] for t in techs}) if CHARM_HARMONY.keys() & set(charms) else 0
    key = (charms, els)
    if key not in _EFFECT:
        stats, procs, shield = dict(STATS), [], None
        for sid in charms:
            rank = RANK.get(sid, 6)
            if sid in CHARM_STAT:
                for p, v in passive(sid).items():
                    stats[p] = stats.get(p, 0) + v
            elif sid in CHARM_PROC:
                ent, el, chance, only = CHARM_PROC[sid]
                rk = bs.CURVES[(2010, rank)]
                fixed = bs.CURVES[(1801, CHARM_LEVEL)]["SkillFixedAttack1"] * rk["SkillFixedAttack1"] / 1e4
                procs.append((el, chance, hit_coef(ent) * (rk["SkillAttack1"] / 1e4 + fixed / ME["Attack"]), only))
            elif sid in CHARM_HARMONY:
                per = curve_row(1901, CHARM_LEVEL)["ElementMaster"] * curve_row(3021, rank)["ElementMaster"] / 1e4 * CHARM_HARMONY[sid] / 1e4
                stats["ElementMaster"] = stats.get("ElementMaster", 0) + min(4, els) * per
            elif sid in CHARM_SHIELD:
                shield = (sid, rank)
        out = dict(proc=procs)
        if shield:
            sid, rank = shield
            c3, f = curve_row(3000, shield[1]), CHARM_SHIELD[sid] / 1e4
            out["shield0"] = c3["ShieldByTargetHp"] / 1e4 * f + curve_row(1801, CHARM_LEVEL)["SkillFixedShield"] * c3["SkillFixedShield"] / 1e4 * f / stats["MaxHp"]
        _EFFECT[key] = (stats, out)
    return _EFFECT[key]

PROBE = 10        # screening gives up on a set with no win in its first PROBE fights (it cannot reach the best 12 of its swap count)

def score(job):
    """job = (technique ids, fights[, charm ids[, probe]]); Charms default to CHARMS_NOW. -> (win rate, mean turns of won fights, ids).
    With a probe, a set that has not won once after that many fights stops there."""
    ids, n = job[:2]
    return score_with(ids, n, job[2] if len(job) > 2 else CHARMS_NOW, job[3] if len(job) > 3 else 0)[:3]

def score_charms(job):
    """job = (technique ids, fights, charm ids) -> (win rate, mean turns, charm ids)"""
    ids, n, charms = job
    w, t, _ = score_with(ids, n, charms)
    return w, t, tuple(sorted(charms))

def score_with(ids, n, charms, probe=0):
    skills = [skill(i, SPREAD) for i in ids]
    stats, procs = charm_effect(charms, ids)
    wins, turns = 0, []
    for i in range(n):
        if probe and i == probe and wins == 0:
            n = probe
            break
        me = bs.Unit(stats, skills, MY_LEVEL, 0, True, procs)
        them = [bs.Unit(st, sk, REG["level"], 1, False) for st, sk, _ in MONS]
        bs.run([me] + them, False, random.Random(1000 + i), ROUNDS)
        if me.hp > 0 and all(u.hp <= 0 for u in them):
            wins += 1
            turns.append(me.turns)
    return wins / n, statistics.mean(turns) if turns else 99.0, ids

def explain(ids, n=400, charms=None):
    rows, median = explain_rows(ids, n, charms)
    for sid, casts, hits, procs, share in rows:
        print("    %-18s %4.1f casts/fight  %4.1f hits landed per cast  %4.1f charm triggers/cast  %3.0f%% of damage"
              % (name(sid), casts, hits, procs, 100 * share))
    print("    your HP left at the end, median: %.0f%%" % (100 * median))

def explain_rows(ids, n=400, charms=None):
    """Where the damage comes from: health actually removed, per Technique and per Charm trigger, over n fights.
    Returns ([(skill id, casts per fight, hits per cast, Charm triggers per cast, share of damage)], median HP left)."""
    skills = [skill(i, SPREAD) for i in ids]
    stats, procs = charm_effect(CHARMS_NOW if charms is None else charms, ids)
    cast, hit = bs.cast, bs.hit_damage
    tally, now = {}, [None]
    def row(sid):
        return tally.setdefault(sid, dict(casts=0, hits=0, removed=0.0, procs=0))
    def counted_hit(a, d, frac, fixed, el, pvp, rng, *x):
        if a.player and now[0]:
            row(now[0])["hits" if rng is not None else "procs"] += 1
        return hit(a, d, frac, fixed, el, pvp, rng, *x)
    def counted_cast(u, sk, enemies, pvp, rng):
        if not u.player:
            return cast(u, sk, enemies, pvp, rng)
        now[0] = sk["id"]
        before = sum(max(0, e.hp) for e in enemies)
        out = cast(u, sk, enemies, pvp, rng)
        row(sk["id"])["casts"] += 1
        row(sk["id"])["removed"] += before - sum(max(0, e.hp) for e in enemies)
        now[0] = None
        return out
    turn0 = bs.turn
    def counted_turn(u, enemies, pvp, rng, allies=()):
        """Damage dealt in your turn outside any cast (a summon's attacks) belongs to the summon Technique."""
        if not u.player:
            return turn0(u, enemies, pvp, rng, allies)
        before, mark = sum(max(0, e.hp) for e in enemies), sum(v["removed"] for v in tally.values())
        turn0(u, enemies, pvp, rng, allies)
        rest = before - sum(max(0, e.hp) for e in enemies) - (sum(v["removed"] for v in tally.values()) - mark)
        sm = [x["id"] for x in u.skills if "summon" in x]
        if sm and rest > 0:
            row(sm[0])["removed"] += rest
    bs.cast, bs.hit_damage, bs.turn = counted_cast, counted_hit, counted_turn
    alive, hp_left = {}, []
    for i in range(n):
        me = bs.Unit(stats, skills, MY_LEVEL, 0, True, procs)
        them = [bs.Unit(st, sk, REG["level"], 1, False) for st, sk, _ in MONS]
        bs.run([me] + them, False, random.Random(1000 + i), ROUNDS)
        hp_left.append(max(0, me.hp) / me.max)
    bs.cast, bs.hit_damage, bs.turn = cast, hit, turn0
    total = sum(v["removed"] for v in tally.values())
    rows = [(sid, v["casts"] / n, v["hits"] / v["casts"], v["procs"] / v["casts"], v["removed"] / total)
            for sid, v in sorted(tally.items(), key=lambda kv: -kv[1]["removed"])]
    return rows, statistics.median(hp_left)

def rank_sets(pmap, sets, screen, have, top=12, finals=400):
    """Screen every set with `screen` fights, then replay the best `top` of each swap count (0-4 Techniques changed
    from `have`) with `finals` fights. Returns [(win rate, mean turns, ids)] best first. pmap is pool.map or map."""
    first = sorted(pmap(score, [(s, screen, CHARMS_NOW, PROBE) for s in sets]), key=lambda x: (-x[0], x[1]))
    swaps = lambda ids: len(set(ids) - set(have))
    keep = {k: [x[2] for x in first if swaps(x[2]) == k][:top] for k in range(5)}
    return sorted(pmap(score, [(s, finals) for k in keep for s in keep[k]]), key=lambda x: (-x[0], x[1]))

def charm_sets(have, owned):
    """Charm sets one swap from `have` (sorted tuples): each equipped Charm out, each owned modelled Charm that is not equipped in."""
    ins = [c for c in owned if c in CHARM_MODELLED and c not in have]
    return [tuple(sorted(set(have) - {o} | {i})) for o in have for i in ins]

def charm_pairs(have, singles, screened, top=6):
    """Two-swap sets built only from the `top` incoming Charms that did best as single swaps (screened = [(win, turns, charms)] best first)."""
    ins = []
    for _, _, c in screened:
        i = next(iter(set(c) - set(have)))
        if i not in ins:
            ins.append(i)
    ins = ins[:top]
    return [tuple(sorted(set(have) - set(o) | set(p))) for p in itertools.combinations(ins, 2) for o in itertools.combinations(have, 2)]

def rank_charms(pmap, techs, have, owned, screen=40, finals=400, top=6):
    """Second stage, after the Technique search. For each Technique set in `techs`: screen every one-swap Charm set, then
    two-swap sets built from the best incoming Charms, then replay the baseline and the best `top` of each swap count with
    `finals` fights (same seeds as the Technique replay, so the gain is a paired difference).
    Returns {Technique ids: [(win rate, mean turns, charm ids)] best first, baseline included}. pmap(f, jobs) maps score_charms."""
    have = tuple(sorted(have))
    swaps = lambda c: len(set(c) - set(have))
    singles = charm_sets(have, owned)
    first = {t: sorted(pmap(score_charms, [(t, screen, c) for c in singles]), key=lambda x: (-x[0], x[1])) for t in techs}
    pairs = {t: charm_pairs(have, singles, first[t]) for t in techs}
    second = {t: sorted(pmap(score_charms, [(t, screen, c) for c in pairs[t]]), key=lambda x: (-x[0], x[1])) for t in techs}
    out = {}
    for t in techs:
        keep = [have] + [x[2] for x in first[t][:top]] + [x[2] for x in second[t][:top]]
        out[t] = sorted(pmap(score_charms, [(t, finals, c) for c in keep]), key=lambda x: (-x[0], x[1]))
    return out

def charm_advice(rows, have):
    """(baseline, pick, best) from one Technique set's replayed Charm rows. pick = the set with the fewest swaps whose win
    rate beats the baseline by CHARM_MIN_GAIN (None if none does); best = the highest win rate of all."""
    have = tuple(sorted(have))
    base = next(x for x in rows if x[2] == have)
    pick = None
    for k in (1, 2):
        cand = [x for x in rows if len(set(x[2]) - set(have)) == k and x[0] - base[0] >= CHARM_MIN_GAIN]
        if cand:
            pick = cand[0]
            break
    return base, pick, rows[0]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--camp", type=int, default=2318)
    ap.add_argument("--power", type=int, default=MY_POWER)
    ap.add_argument("--harsh", action="store_true", help="monsters hit harder by the mirror of your power-gap penalty (unverified; one real win fits not-harsh better)")
    ap.add_argument("--screen", type=int, default=40)
    ap.add_argument("--have", default=",".join(map(str, CURRENT)), help="the four Technique ids equipped now")
    ap.add_argument("--charms", default=",".join(map(str, CHARMS_NOW)), help="the four Charm ids equipped now")
    ap.add_argument("--owned", default=",".join(map(str, CHARMS_OWNED)), help="Charm ids you own")
    a = ap.parse_args()
    have = tuple(int(x) for x in a.have.split(","))
    have_c, owned_c = tuple(int(x) for x in a.charms.split(",")), tuple(int(x) for x in a.owned.split(","))
    for spread in (False, True):
        with ProcessPoolExecutor(initializer=setup, initargs=(a.camp, a.power, spread, not a.harsh)) as pool:
            sets = list(itertools.combinations(OWNED, 4))
            pmap = lambda f, it: list(pool.map(f, it, chunksize=8))
            final = rank_sets(pmap, sets, a.screen, have)
            techs = []                                   # the Technique sets worth a Charm check: 0, 1, 2 swaps and the best
            for k in range(3):
                techs.append(next(x for x in final if len(set(x[2]) - set(have)) == k)[2])
            techs = list(dict.fromkeys(techs + [final[0][2]]))
            charm_rows = rank_charms(pmap, techs, have_c, owned_c)
        setup(a.camp, a.power, spread, not a.harsh)
        swaps = lambda ids: len(set(ids) - set(have))
        print("\n== %s: %s, %d monsters, Rcmd %d, you %d. %d sets tried." % (
            "half the area (spread out)" if spread else "full area (bunched up)", REG["name"], len(MONS),
            REG["recommended_cr"], a.power, len(sets)))
        for k in range(3):
            win, t, ids = next(x for x in final if swaps(x[2]) == k)
            print("%d swaps: %4.0f%% wins %4.1f turns  %s" % (k, 100 * win, t, ", ".join(name(i) for i in ids)))
        win, t, ids = final[0]
        print("best of all: %4.0f%% wins %4.1f turns  %s" % (100 * win, t, ", ".join(name(i) for i in ids)))
        explain(ids)
        print("  Charms (equipped: %s)" % ", ".join(name(c) for c in sorted(have_c)))
        for tids, rows in charm_rows.items():
            base, pick, best = charm_advice(rows, have_c)
            line = "    %s: %3.0f%% now" % (", ".join(name(i) for i in tids), 100 * base[0])
            if pick:
                out, inn = set(have_c) - set(pick[2]), set(pick[2]) - set(have_c)
                line += "; swap %s for %s: %3.0f%% (+%.0f points)" % (", ".join(name(c) for c in out), ", ".join(name(c) for c in inn), 100 * pick[0], 100 * (pick[0] - base[0]))
            else:
                line += "; no Charm swap gains %d points (best %+.0f)" % (100 * CHARM_MIN_GAIN, 100 * (best[0] - base[0]))
            print(line)

if __name__ == "__main__":
    main()
