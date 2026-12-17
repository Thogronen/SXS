"""Grid version of battle_sim for the Mage in the in-game Battle Test. Read-only.

  python scripts\\grid_sim.py --battle-test              # average damage per round, all five enemy types
  python scripts\\grid_sim.py --replay [72004]           # turn-by-turn log (72000-72004)
  options: --rounds N  --runs N  --seed N  --cd-ready  --order 10036,10031,10072,10028
  companions: --pet NAME|none  --no-companions  --companions FILE  --party Killian,Hermes,Qin (what-if)
The deployed pet (companions.json; none today) adds its assist skill. Partners cannot join the Battle Test in
game, so they are placed only when you pass --party. Notes: notes\\companions.md
Stats, skill coefficients and the damage formula come from battle_sim. Grid, bodies, cast ranges and
areas come from data\\entities\\fight_entities.jsonl. Rules and assumptions: notes\\grid_sim.md
"""
import argparse, itertools, json, random, re, struct
import battle_sim as bs
import companions

ORDER = [10031, 10028, 10072, 10036]   # your skill slots, top first (user's screenshot)
ROUND_TIME = 2000                # length of a round in turn-time units: assumed, fits 12 turns in 10 rounds at SPD 3690
PLAYER = (11, 9)                 # FightComponent entry position of faction 0 (game_1008)
GAME_ID = 1008                   # TbStageInfo.GameId of the Battle Test stages
MONSTER_LEVEL = 40               # as battle_sim.battle_test (difficulty 1)
UP, DIRS = (0, 1), {(0, 1): "up", (0, -1): "down", (-1, 0): "left", (1, 0): "right"}
STEPS = list(DIRS)

# ---------------------------------------------------------------- entity decoding
def rd(b, i):
    """Just enough MessagePack for these components."""
    t = b[i]; i += 1
    if t < 0x80: return t, i
    if t >= 0xe0: return t - 256, i
    if t in (0xc2, 0xc3): return t == 0xc3, i
    if t == 0xc0: return None, i
    if t == 0xcc: return b[i], i + 1
    if t == 0xcd: return int.from_bytes(b[i:i + 2], "big"), i + 2
    if 0x90 <= t <= 0x9f: n = t & 15
    elif t == 0xdc: n = int.from_bytes(b[i:i + 2], "big"); i += 2
    else: raise ValueError("msgpack byte %#x" % t)
    out = []
    for _ in range(n):
        v, i = rd(b, i); out.append(v)
    return out, i

ENT = {}
with open(bs.ROOT + "/data/entities/fight_entities.jsonl", encoding="utf-8") as f:
    for line in f:
        d = json.loads(line)
        ENT[d["id"]] = d["comps"]

def raw(eid, comp):
    return bytes.fromhex(ENT[eid][comp]["_raw"])

def hit_comp(eid):
    name = next(k for k in ENT[eid] if k in ("FightHitFixedComponent", "FightHitRandomTargetComponent"))
    return name, raw(eid, name)

def scope(eid):
    """Cells of a hit entity (HitScopCfg entries), relative to its anchor, facing up."""
    b, out = hit_comp(eid)[1], []
    for m in re.finditer(rb"\x97\x92", b):
        x, i = rd(b, m.end()); y, i = rd(b, i)
        out.append((x, y))
    return out

def skill_shape(eid):
    """FightSkillComponentInfo: cast cells, near/far, hit anchor, cooled-at-start flag, areas."""
    b, i, head = raw(eid, "FightSkillComponent"), 3, []
    for _ in range(8):
        v, i = rd(b, i); head.append(v)
    n, i, hits = b[i] & 15, i + 1, []
    for _ in range(n):                       # [ClassId, raw float delay, anchor, ignoreAI]
        cid, i = rd(b, i + 1); i += 4
        anchor, i = rd(b, i); _, i = rd(b, i)
        hits.append((cid, anchor))
    reset = False
    if b[i] == 0x90:                         # no SourceMoveList: 6 raw floats, LimitedTimes, ResetCDAtStart
        _, i = rd(b, i + 1 + 24)
        reset, i = rd(b, i)
    out = dict(range=[tuple(c) for c in head[7]], near=head[6] == 0, anchor=hits[0][1], reset=reset, waves=0)
    name, hb = hit_comp(hits[0][0])
    if name == "FightHitRandomTargetComponent":
        subs = [int.from_bytes(m.group(1), "big") for m in re.finditer(rb"\x94\xcd(..).{4}\x00\xc2", hb, re.S)]
        out.update(waves=len(subs), pick=scope(hits[0][0]), areas=[scope(subs[0])])
    else:
        out["areas"] = [scope(c) for c, _ in hits]
    return out

def body(eid):
    b, out = raw(eid, "GridTransformComponent"), []
    for m in re.finditer(rb"\x94\x92", b):
        x, i = rd(b, m.end()); y, i = rd(b, i)
        out.append((x, y))
    return out

def ground():
    b = raw(GAME_ID, "FightGridGroundComponent")
    cells, _ = rd(b, b.index(b"\x15\x15\xdc") + 2)
    return {tuple(c[0]) for c in cells if c[1] == 0}

GROUND = ground()
ARRAYS = json.loads(bs.q("select InfoDict from TbStageMonsterArrayInfo")[0][0])
PRIO = {i: json.loads(t) for i, t in bs.q("select Id, AiPriorityTypes from TbAiPriorityInfo")}
AI = bs.battle["Ai"]

def add(a, b):
    return (a[0] + b[0], a[1] + b[1])

def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

def rotate(cell, d, c=(0.0, 0.0)):
    """Rotate a cell written for facing up so that it faces d, about the body centre c."""
    x, y = cell[0] - c[0], cell[1] - c[1]
    x, y = {(0, 1): (x, y), (0, -1): (-x, -y), (1, 0): (y, -x), (-1, 0): (-y, x)}[d]
    return (int(round(x + c[0])), int(round(y + c[1])))

def facing(vec, default=UP):
    x, y = vec
    if abs(x) < .1 and abs(y) < .1:
        return default
    if abs(x) > abs(y):
        return (1, 0) if x > 0 else (-1, 0)
    return (0, 1) if y > 0 else (0, -1)

# ---------------------------------------------------------------- units
class G:
    """A battle_sim.Unit placed on the grid."""
    def __init__(self, name, unit, pos, offsets, move, skills, prio, face):
        self.name, self.u, self.pos, self.offsets = name, unit, pos, offsets
        self.move, self.skills, self.prio, self.face = move, skills, prio, face
        self.side, self.round, self.t = unit.side, 0, unit.interval
        self.centre = tuple(sum(o[i] for o in offsets) / len(offsets) for i in (0, 1))

    def cells(self, pos=None):
        return {add(pos or self.pos, o) for o in self.offsets}

def gap(a_cells, b_cells):
    return min(dist(a, b) for a in a_cells for b in b_cells)

def skill_entry(sid, hits, cd, el, falloff, cd_ready):
    ec = bs.q("select EcEntityId from TbSkillInfo where ClassId=?", sid)[0][0]
    ai = bs.q("select AiPriorityId, LastAiPriorityId from TbSkillInfo where ClassId=?", sid)[0]
    s = dict(skill_shape(ec), id=sid, name=bs.q("select name from items where id=?", sid)[0][0],
             hits=hits, cd=cd, el=el, falloff=falloff, ai=ai)
    # ready when (next own round - last round) > CD, so last = 0 means CD turns of waiting
    s["last"] = -cd if (cd_ready or s["reset"]) else 0
    return s

def player(order, cd_ready):
    st, _ = bs.character("Fashi")
    unit = bs.team("Fashi", st, (), False)[0]        # you, with your pet; partners are placed separately
    by_id = {k["id"]: k for k in bs.LOADOUT["Fashi"]}
    skills = [skill_entry(i, by_id[i]["hits"], by_id[i]["cd"], by_id[i]["el"], by_id[i]["falloff"], cd_ready)
              for i in order]
    move = int(bs.curve(50, bs.SUBRANK_IDX)["MoveDist"])
    return G("Mage", unit, PLAYER, body(3100), move, skills,
             (AI["PlayerAiPriorityId"], AI["PlayerLastAiPriorityId"]), UP)

def monsters(stage_id):
    waves, arrays = bs.q("select WaveMonsterIds, WaveArrayIds from TbStageInfo where Id=?", stage_id)[0]
    ids, places = json.loads(waves)[0], ARRAYS[str(json.loads(arrays)[0])]["Monsters"]
    out = []
    for place in places:                     # one monster per placement; GroupId picks the kind
        mid = ids[place["GroupId"] - 1]
        m = bs.monster(mid, 1, MONSTER_LEVEL)
        temp = bs.q("select TempEntityId from TbMonsterInfo where Id=?", mid)[0][0]
        skills = []
        for sid in json.loads(bs.q("select ActiveSkills from TbMonsterGroupInfo where MonsterId=? and GroupNo=1", mid)[0][0]):
            c, cd = bs.coef(sid)
            skills.append(skill_entry(sid, c[:1], cd, "None", 0, False))
        unit = bs.Unit(m["stats"], [], MONSTER_LEVEL, 1, False)
        name = bs.q("select Memo_en from TbMonsterInfo where Id=?", mid)[0][0]
        pos = add(PLAYER, (place["Pos"]["X"], place["Pos"]["Y"]))
        face = {"Up": UP, "Down": (0, -1), "Left": (-1, 0), "Right": (1, 0)}[place["Rot"]]
        out.append(G(name, unit, pos, body(temp), int(m["stats"]["MoveDist"]), skills,
                     (AI["MonsterAiPriorityId"], AI["MonsterAiPriorityId"]), face))
    return out

def partners(names):
    """What-if partners beside you (TbGamePlayModeInfo.TeamPosOffset). Skills without damage are left out."""
    offsets = json.loads(bs.q("select TeamPosOffset from TbGamePlayModeInfo where GamePlayMode='DailyDungeon'")[0][0])
    out = []
    for name, off in zip(names, offsets):
        unit = bs.ally(name)
        unit.name = name
        _, d = bs.COMP.partner_base(name)
        skills = [skill_entry(k["id"], k["hits"], k["cd"], k["el"], k["falloff"], True)
                  for k in unit.skills if k["hits"][0][0] > 0]
        pos = add(PLAYER, (off["X"], off["Y"]))
        out.append(G(name, unit, pos, body(3100), int(unit.s.get("MoveDist", 4)), skills,
                     (AI["PlayerAiPriorityId"], AI["PlayerLastAiPriorityId"]), UP))
    return out

def assist(g, res, units, rng):
    """The pet's assist skill after one of your damaging casts: one target hit, plus enemies around it."""
    pet = g.u.pet
    if pet is None or pet["on"] != "damage" or not res:
        return None
    if "limit" in pet:
        times, window = pet["limit"]
        key = (g.round - 1) // window
        if g.u.uses.get(key, 0) >= times:
            return None
        g.u.uses[key] = g.u.uses.get(key, 0) + 1
    target = rng.choice([o for o, _, _ in res])
    r = pet["radius"]
    around = {(c[0] + x, c[1] + y) for c in target.cells() for x in range(-r, r + 1) for y in range(-r, r + 1)}
    out = []
    for o in units:
        if o.side != g.side and (o is target or o.cells() & around):
            dmg = bs.hit_damage(g.u, o.u, *pet["hit"], pet["el"], False, None)[0]
            if pet.get("large") and o.u.s.get("Resilience"):
                dmg *= 1 + pet["large"]
            g.u.dealt += dmg
            out.append((o, dmg))
    return out

# ---------------------------------------------------------------- movement and choice
def reachable(g, units, budget):
    """{position: steps}. Allies can be walked through, nobody can be stood on."""
    enemy, taken = set(), set()
    for o in units:
        if o is not g:
            taken |= o.cells()
            if o.side != g.side:
                enemy |= o.cells()
    seen, frontier = {g.pos: 0}, [g.pos]
    for n in range(1, budget + 1):
        nxt = []
        for p in frontier:
            for s in STEPS:
                q_ = add(p, s)
                if q_ not in seen and g.cells(q_) <= GROUND and not (g.cells(q_) & enemy):
                    seen[q_] = n
                    nxt.append(q_)
        frontier = nxt
    return {p: n for p, n in seen.items() if not (g.cells(p) & taken)}

def aim(g, s, pos, cell):
    """Cast from pos at relative range cell: (target cell, facing, hit areas as absolute cell sets, wave picks)."""
    rel = (cell[0] - g.centre[0], cell[1] - g.centre[1])
    d = facing(rel, g.face)
    target = add(pos, cell)
    def place(area):
        if s["anchor"] == 0 and s["id"] != 14074:     # Rushing Wolf: assumed in front of the boss
            return {add(target, rotate(c, d)) for c in area}
        return {add(pos, rotate(c, d, g.centre)) for c in area}
    if s["waves"]:
        picks = [add(target, rotate(c, d)) for c in s["pick"]]
        sub = s["areas"][0]
        return target, d, [{add(p, c) for c in sub} for p in picks], picks
    return target, d, [place(a) for a in s["areas"]], None

def choose(g, s, units, budget, prio_id, rng):
    foes = [(o, o.cells()) for o in units if o.side != g.side]
    best = None
    for pos, steps in reachable(g, units, budget).items():
        mine = g.cells(pos)
        safer = None
        for cell in s["range"]:
            target = add(pos, cell)
            if target not in GROUND:
                continue
            _, d, areas, picks = aim(g, s, pos, cell)
            if picks is not None:            # a random-wave skill only counts occupied pick cells
                areas = [a for a, p in zip(areas, picks) if any(p in c for _, c in foes)]
            cover = set().union(*areas) if areas else set()
            hit = [o for o, c in foes if c & cover]
            if not hit:
                continue
            key = []
            for rule in PRIO[prio_id]:
                if rule == "MoreHitCount":
                    key.append(-len(hit))
                elif rule == "SaferPos":     # only in the last-skill list: jump back before the last cast
                    if safer is None:
                        gaps = [gap(mine, c) for _, c in foes]
                        safer = (-min(gaps), -sum(gaps))
                    key.append(safer)
                elif rule in ("ShorterMoveDist", "LeastMoveNearTarget"):
                    key.append(steps)
                elif rule == "ShorterTargetDist":
                    key.append(gap(g.cells(), {target}))
                elif rule == "LowerTargetHp":
                    key.append(min(o.u.hp for o in hit))
                elif rule == "ShorterEnemyTargetPosDistAndSameDir":
                    key.append((gap(mine, {target}), d != g.face))
                elif rule == "PriorTargetEntityPos":
                    key.append(0 if any(target in c for _, c in foes) else 1)
                # PriorGameCharacterType, MoreHitStatusCount, PriorCloserTeammate: nothing to compare here
            key += [steps, rng.random(), pos, cell]      # equal choices are picked at random, as seen in game
            if best is None or key < best[0]:
                best = (key, pos, steps, cell)
    return best

def resolve(g, s, pos, cell, units, rng):
    """Apply one cast. Returns [(enemy, hits, damage)]."""
    target, d, areas, picks = aim(g, s, pos, cell)
    g.face = d
    foes = [o for o in units if o.side != g.side]
    seen, total = {}, {}
    def strike(o, h):
        k = (1 - s["falloff"]) ** seen.get(o, [0, 0])[0]
        dmg = bs.hit_damage(g.u, o.u, *h, s["el"], False, None)[0] * k if h else 0
        seen.setdefault(o, [0, 0])[0] += 1
        seen[o][1] += dmg
        g.u.dealt += dmg
    if s["waves"]:
        for i in range(s["waves"]):
            live = [a for a, p in zip(areas, picks) if any(p in o.cells() for o in foes)]
            area = rng.choice(live)
            for o in foes:
                if o.cells() & area:
                    strike(o, s["hits"][min(i, len(s["hits"]) - 1)])
    else:
        hits = s["hits"]
        for i in range(max(len(areas), len(hits))):
            for o in foes:
                if o.cells() & areas[min(i, len(areas) - 1)]:
                    strike(o, hits[min(i, len(hits) - 1)] if hits else None)
    return [(o, n, dmg) for o, (n, dmg) in seen.items()]

def approach(g, units, budget):
    foes = [o.cells() for o in units if o.side != g.side]
    spots = reachable(g, units, budget)
    return min(spots, key=lambda p: (min(gap(g.cells(p), c) for c in foes), spots[p], p))

def turn(g, units, rng, log):
    g.round += 1
    bs.turn_start(g.u)
    ready = [s for s in g.skills if g.round - s["last"] > s["cd"]]     # locked at turn start
    budget, cast = g.move, False
    def say(text):
        if log is not None:
            log.append("  %-30s %s" % ("%s (turn %d)" % (g.name, g.round), text))
    if not ready:
        say("no skill off cooldown; stays at %s" % (g.pos,))
    for n, s in enumerate(ready):
        prio = g.prio[1 if n == len(ready) - 1 else 0]
        if g.side == 1 and s["near"]:
            prio = AI["MonsterNearAiPriorityId"]
        if g.side == 0:
            override = s["ai"][1 if n == len(ready) - 1 else 0]
            prio = override if override != -1 else prio
        if not s["hits"]:                    # self buff, e.g. Shield Bastion
            s["last"], cast = g.round, True
            say("%s (buff, not simulated)" % s["name"])
            continue
        best = choose(g, s, units, budget, prio, rng)
        if best is None:
            say("%s: nothing in reach, not cast" % s["name"])
            continue
        _, pos, steps, cell = best
        move = "move %s->%s, " % (g.pos, pos) if pos != g.pos else ""
        g.pos, budget = pos, budget - steps
        res = resolve(g, s, pos, cell, units, rng)
        s["last"], cast = g.round, True
        say("%s%s at %s facing %s: %s" % (move, s["name"], add(pos, cell), DIRS[g.face], ", ".join(
            "%s %dx %s" % (o.name, k, "{:,.0f}".format(dmg)) for o, k, dmg in res)))
        extra = assist(g, res, units, rng)
        if extra:
            say("pet %s assists: %s" % (g.u.pet["name"], ", ".join(
                "%s %s" % (o.name, "{:,.0f}".format(dmg)) for o, dmg in extra)))
    if ready and not cast:
        pos = approach(g, units, budget)
        if pos != g.pos:
            say("approaches %s->%s" % (g.pos, pos))
            g.pos = pos
    bs.turn_end(g.u)

# ---------------------------------------------------------------- fights
def fight(stage_id, rounds, order, cd_ready, rng, log=None, party=()):
    """Battle Test: nobody dies, monsters' damage is ignored. Returns damage per round."""
    me = player(order, cd_ready)
    units = [me] + partners(party) + monsters(stage_id)
    if log is not None:
        log.append("Start: " + "; ".join("%s at %s size %dx%d move %d" % (
            g.name, g.pos, *([int(len(g.offsets) ** .5)] * 2), g.move) for g in units))
    turns = int(rounds * ROUND_TIME / me.u.interval)
    while me.round < turns:
        g = min(units, key=lambda x: x.t)
        g.t += g.u.interval
        before = me.u.dealt
        turn(g, units, rng, log)
        if log is not None and g is me:
            log.append("    = %s this turn, %s total" % ("{:,.0f}".format(me.u.dealt - before),
                                                         "{:,.0f}".format(me.u.dealt)))
    return sum(g.u.dealt for g in units if g.side == 0) / rounds     # your side (you only, unless --party)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--battle-test", action="store_true")
    mode.add_argument("--replay", nargs="?", const=72004, type=int, choices=range(72000, 72005), metavar="STAGE")
    ap.add_argument("--rounds", type=int, default=10)
    ap.add_argument("--runs", type=int, default=20, help="random seeds averaged by --battle-test")
    ap.add_argument("--seed", type=int, default=1000)
    ap.add_argument("--cd-ready", action="store_true", help="start with skills ready (default: on cooldown, as in game)")
    ap.add_argument("--order", help="your skill ids in slot order, top to bottom")
    ap.add_argument("--companions", help="config file (default scripts/companions.json)")
    ap.add_argument("--no-companions", action="store_true")
    ap.add_argument("--pet", help="what-if pet name, or none")
    ap.add_argument("--party", help="what-if: partners to place beside you (not possible in the game's Battle Test)")
    a = ap.parse_args()
    cfg = companions.none_config() if a.no_companions else companions.load(a.companions)
    if a.pet:
        cfg["pet"] = dict(cfg["pet"], name=None if a.pet.lower() == "none" else a.pet.title())
    party = [n.strip().title() for n in a.party.split(",")] if a.party else []
    cfg["party"] = party
    bs.use_companions(cfg)
    print("companions: pet %s; partners placed %s" % (cfg["pet"].get("name") or "none", "+".join(party) or "none"))
    order = [int(x) for x in a.order.split(",")] if a.order else ORDER
    if a.replay:
        log = []
        avg = fight(a.replay, a.rounds, order, a.cd_ready, random.Random(a.seed), log, party)
        print("\n".join(log))
        print("Average damage per round: %s" % "{:,.0f}".format(avg))
        return
    for sid, label in bs.q("select Id, Name_en from TbDamageTestStageMonsterInfo order by Id"):
        v = [fight(sid, a.rounds, order, a.cd_ready, random.Random(a.seed + i), party=party) for i in range(a.runs)]
        print("  %-22s difficulty 1: %7s damage per round over %d rounds (runs %s to %s)" % (
            label, "{:,.0f}".format(sum(v) / len(v)), a.rounds, "{:,.0f}".format(min(v)), "{:,.0f}".format(max(v))))

if __name__ == "__main__":
    main()
