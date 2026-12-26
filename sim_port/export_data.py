r"""Export everything the JS / Rust ports of the SXS fast simulation need, ONCE, from the Python model.

    python sim_port\export_data.py            ->  sim_port\data\sxs_sim.json  (model inputs)
                                                  sim_port\data\reference.json (Python results the ports are checked against)

Nothing is hand-copied: every number is read from the live Python model (sim_fast\ref + scripts\grid_sim.py), so
re-run this after the tables or the character change.  Read-only with respect to sim_fast and scripts.
"""
import sys, os, json, math, random, itertools, pickle, time
HERE = os.path.dirname(os.path.abspath(__file__))
SIMFAST = os.path.join(os.path.dirname(HERE), "sim_fast")
sys.path.insert(0, SIMFAST)
import engine as E            # noqa  (adds sim_fast\ref and scripts to sys.path)
import search as S

OUT = os.path.join(HERE, "data"); os.makedirs(OUT, exist_ok=True)

# python sim_port\export_data.py --scen  ->  sim_port\data\sxs_sim_scen.json ONLY: the same model plus scenario stages (real stage rows from TbStageInfo, wave 1, monster level 44 like the five stages).
# sxs_sim.json and reference.json are not touched, so the existing ports / web pages / parity tests keep their five stages.
SCEN = "--scen" in sys.argv
DROPPED = {}      # stage id -> monster skills grid_sim cannot decode (summons, random-target hits with unsupported sub-hits): left out of that monster's skill list, listed in the scen data meta


def tolerant_monsters(G, bs, json):
    """scripts/grid_sim.monsters, but: GroupNo 1 falls back to 0 (the 'minion' monsters), and a skill whose hit entities grid_sim cannot read is dropped and recorded instead of failing the stage."""
    def monsters(stage_id):
        waves, arrays = bs.q("select WaveMonsterIds, WaveArrayIds from TbStageInfo where Id=?", stage_id)[0]
        ids, places = json.loads(waves)[0], G.ARRAYS[str(json.loads(arrays)[0])]["Monsters"]
        out = []
        for place in places:
            mid = ids[place["GroupId"] - 1]
            grp = 1 if bs.q("select 1 from TbMonsterGroupInfo where MonsterId=? and GroupNo=1", mid) else 0
            m = bs.monster(mid, grp, G.MONSTER_LEVEL)
            temp = bs.q("select TempEntityId from TbMonsterInfo where Id=?", mid)[0][0]
            skills = []
            for sid in json.loads(bs.q("select ActiveSkills from TbMonsterGroupInfo where MonsterId=? and GroupNo=?", mid, grp)[0][0]):
                try:
                    c, cd = bs.coef(sid)
                    skills.append(G.skill_entry(sid, c[:1], cd, "None", 0, False))
                except Exception as e:
                    DROPPED.setdefault(stage_id, {})[sid] = "%s (monster %d): %s" % (type(e).__name__, mid, "no readable hit entity")
            unit = bs.Unit(m["stats"], [], G.MONSTER_LEVEL, 1, False)
            name = bs.q("select Memo_en from TbMonsterInfo where Id=?", mid)[0][0]
            pos = G.add(G.PLAYER, (place["Pos"]["X"], place["Pos"]["Y"]))
            face = {"Up": G.UP, "Down": (0, -1), "Left": (-1, 0), "Right": (1, 0)}[place["Rot"]]
            out.append(G.G(name, unit, pos, G.body(temp), int(m["stats"]["MoveDist"]), skills, (G.AI["MonsterAiPriorityId"], G.AI["MonsterAiPriorityId"]), face))
        return out
    return monsters
SCEN_STAGES = {
    # packs of small monsters (+ elite), the common map fights at levels 30-60
    "pack: Water Slime + King": 56100, "pack: Mechosaurus minions": 71030, "pack: Feywolf riders": 56310, "pack: Feywolf pair": 56300,
    "pack: Rockwolf pair": 206, "pack: Rockwolf shield pair": 144, "pack: Frogmon + Fox Spirit": 56250, "pack: Steam Lobster + Mech Eagle": 145,
    "pack: Mineborn Scorpion + Mechosaurus": 30152, "pack: Scorpion + Fire Gem Bull": 30103,
    # bosses (one NormalBoss / HolyBeast alone)
    "boss: Dimensional Golem": 4106, "boss: Sylvanwolf Chieftain": 4107, "boss: Spider Queen": 4108, "boss: Fallen Hero": 4754, "boss: Chaos Hound": 4755,
    "boss: Yamata no Orochi": 7002, "boss: Lord of Decay": 4757,
    # the user's in-game test targets (shielded elite wolves, wave 1 of the Stone Castle stages)
    "shield: Shielded Wolf Warrior": 171, "shield: Wolf Shaman": 172,
}


def J(x):
    """tuples/sets -> lists, numpy -> python, recursively (JSON friendly)."""
    if isinstance(x, dict):
        return {str(k): J(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [J(v) for v in x]
    if isinstance(x, (set, frozenset)):
        return sorted(J(v) for v in x)
    if hasattr(x, "item"):
        return x.item()
    return x


def main():
    ch = E.default_character()
    ids = E.configure(ch)                       # applies sheet, element, ranks, relic delta; installs the fast chooser
    m = E._mods(); C, G, g4, ex = m["C"], m["G"], m["g4"], m["ex"]
    b = C.b
    names = {v: k for k, v in ids.items()}
    SLOT = C.SLOT

    # ---------------- grid
    ground = sorted(G.GROUND)
    ai = {k: G.AI[k] for k in ("PlayerAiPriorityId", "PlayerLastAiPriorityId", "MonsterAiPriorityId", "MonsterNearAiPriorityId", "CureSkillAiPriorityId", "CureSkillLastAiPriorityId")}
    prio = {int(k): v for k, v in G.PRIO.items()}

    # ---------------- damage inputs
    ranks_t = {}
    for r in range(1, 8):
        d = b.CURVES.get((2010, r))
        if d:
            ranks_t[r] = dict(SkillAttack1=C.R(2010, r, "SkillAttack1"), SkillFixedAttack1=C.R(2010, r, "SkillFixedAttack1"))
    fixed_base = b.CURVES[(1801, SLOT)]["SkillFixedAttack1"]
    ACTS = g4.ACTS
    skills = {}
    for sid in [ids[x] for x in S.POOL]:
        a = ACTS[sid]
        wave = bool(a["kw"].get("waves"))
        factor = b.WIND_WAVE if wave else a["f"]
        fr, fx = C.dmg(sid, factor)
        sh = g4.shape(sid)
        skills[sid] = dict(id=sid, name=names[sid], el=a["el"], factor=factor, nhits=a["nhits"], cd=a["cd"], kw=a["kw"],
                           rank=C.rank_of(sid), fr=fr, fx=fx, shape=J(sh))
    procs = {}
    for pid, f in ((10576, .443), (10502, .6525), (10569, .342)):
        fr, fx = C.dmg(pid, f)
        procs[pid] = dict(factor=f, rank=C.rank_of(pid), fr=fr, fx=fx)

    # ---------------- stats: base (all four charm slots empty) + per-charm, per-rank deltas
    base = C.stats_for("Shushi", [], [])
    STAT_CHARMS = (10520, 10555, 10583, 10550, 10554, 10514, 10521, 10522, 10559)
    charm_stats, charm_rank = {}, {}
    for n in S.ALL_CHARMS:
        pid = ids[n]
        charm_rank[pid] = C.rank_of(pid)
        if pid in STAT_CHARMS:
            charm_stats[pid] = {r: J(b.COMP.passive_stats(pid, r, SLOT)) for r in range(1, 7)}
    hid = ids["Elemental Harmony"]
    harmony = {r: .32 * C.R(3021, r, "ElementMaster") * b.CURVES[(1801, SLOT)].get("ElementMaster", 225) for r in range(1, 7)}
    # self-check: additivity of the stat model over random charm sets
    rng = random.Random(5)
    for _ in range(40):
        cs = [ids[n] for n in rng.sample(S.ALL_CHARMS, 4)]
        acts = [ACTS[i] for i in rng.sample([ids[x] for x in S.POOL], 4)]
        want = C.stats_for("Shushi", cs, acts)
        got = dict(base)
        for p in cs:
            if p in charm_stats:
                for k, v in charm_stats[p][charm_rank[p]].items():
                    got[k] = got.get(k, 0) + v
        if hid in cs:
            els = {a["el"] for a in acts if a["el"] != "None"}
            got["ElementMaster"] = got.get("ElementMaster", 0) + harmony[charm_rank[hid]] * min(4, len(els))
        for k in set(want) | set(got):
            assert abs(want.get(k, 0) - got.get(k, 0)) < 1e-6 * max(1, abs(want.get(k, 0))), ("stat model not additive", k, want.get(k), got.get(k))

    # ---------------- player + formula constants
    status_per = .075 * C.R(3000, 3, "StatusDmgAddPer")
    player = dict(pos=G.PLAYER, face=G.UP, body=G.body(3100), move=int(b.curve(50, b.SUBRANK_IDX)["MoveDist"]), level=b.LEVEL,
                  rank_scale=b.rank_scale(b.SUBRANK_IDX), stats=base, charm_stats=charm_stats, charm_rank=charm_rank,
                  harmony=harmony, harmony_id=hid, interval_k=100000)
    formula = dict(MIN_CRIT=b.MIN_CRIT, MIN_BLOCK=b.MIN_BLOCK, FIXED_LIMIT=b.FIXED_LIMIT, LEVEL_OFFSET=b.LEVEL_OFFSET,
                   status_per=status_per, monster_level=G.MONSTER_LEVEL, elements=b.ELEMENTS)

    # ---------------- stages: monster kinds and layout
    shapes, stages = {}, {}
    stage_map = dict(g4.STAGES); stage_map.update(SCEN_STAGES if SCEN else {})
    skipped = {}
    if SCEN: G.monsters = tolerant_monsters(G, G.bs, json)
    for stname, stid in stage_map.items():
        try: mons = g4.monsters(stid)
        except Exception as e:
            skipped[stname] = "%s: %s" % (type(e).__name__, str(e)[:80]); continue
        kinds, kidx, units = [], {}, []
        for g in mons:
            key = (g.name, json.dumps(J(g.u.s), sort_keys=True), tuple(s["id"] for s in g.skills))
            if key not in kidx:
                kidx[key] = len(kinds)
                for s in g.skills:
                    shapes[s["id"]] = J({k: s[k] for k in ("range", "near", "anchor", "reset", "waves", "pick", "areas") if k in s})
                kinds.append(dict(name=g.name, stats=J(g.u.s), move=g.move, body=J(g.offsets), prio=J(g.prio),
                                  skills=[dict(id=s["id"], cd=s["cd"], last=s["last"], near=s["near"]) for s in g.skills]))
            units.append(dict(kind=kidx[key], pos=J(g.pos), face=J(g.face)))
        stages[stname] = dict(id=stid, kinds=kinds, units=units, level=G.MONSTER_LEVEL)
        status, stages[stname]["type"] = G.bs.q("select Status, Type from TbStageInfo where Id=?", stid)[0]
        if status: stages[stname]["stage_set"] = status          # the engines apply this stage's rules (rules.stage_sets) on their own

    data = dict(
        meta=dict(generated=time.strftime("%Y-%m-%d %H:%M:%S"), source="sim_fast (Python), exported by sim_port/export_data.py"),
        ground=ground, ai=ai, prio=prio, skills=skills, procs=procs, ranks=ranks_t, fixed_base=fixed_base, formula=formula,
        player=player, shapes=shapes, stages=stages,
        search=dict(pool=S.POOL, equipped=S.EQUIPPED_CHARMS, charm_pool=S.ALL_CHARMS, groups=S.GROUPS, group_seeds=S.GROUP_SEEDS,
                    modes=S.MODES, cost=S.COST, ids={k: v for k, v in ids.items() if k in S.POOL or k in S.ALL_CHARMS}),
        wind_wave=b.WIND_WAVE,
    )
    if SCEN: data["scen_dropped"] = {str(k): {str(a): b2 for a, b2 in v.items()} for k, v in DROPPED.items()}
    json.dump(J(data), open(os.path.join(OUT, "sxs_sim_scen.json" if SCEN else "sxs_sim.json"), "w"), separators=(",", ":"))
    if SCEN:
        print("wrote sxs_sim_scen.json:", len(stages), "stages; skipped (grid_sim cannot build their monster skills):", skipped or "none")
        json.dump(skipped, open(os.path.join(OUT, "scen_skipped.json"), "w"), indent=1); return

    # ---------------- reference results from Python
    ref = {}
    for label, f in (("ref_full", "ref_full.pkl"), ("fast_full_3", "fast_full_3.pkl")):
        d = pickle.load(open(os.path.join(SIMFAST, "results", f), "rb"))
        ref[label] = {g: [[list(k), v[0]] for k, v in d[g].items()] for g in ("PACKS", "BOSSES")}
    # chooser cases: states recorded from real Python fights, with the fast chooser's full tie set
    import fastchoose as F
    cases, seen = [], set()
    class R0:
        def random(self): return .5
    orig = F.choose_fast
    crng = random.Random(11)
    def rec(g, s, units, budget, prio_id, rng, _want_all=False):
        r = orig(g, s, units, budget, prio_id, rng, _want_all)
        if _want_all or crng.random() > .12:
            return r
        tie = orig(g, s, units, budget, prio_id, R0(), _want_all=True)
        gi = units.index(g)
        key = (gi, s["id"], budget, prio_id, tuple(o.pos for o in units), g.face)
        if key in seen:
            return r
        seen.add(key)
        cases.append(dict(stage=cur[0], g=gi, skill=s["id"], budget=budget, prio=prio_id, face=g.face,
                          pos=[o.pos for o in units], hp=[o.u.hp for o in units],
                          tie=None if tie is None else sorted([list(p), list(c)] for p, c in tie)))
        return r
    G.choose = rec
    cur = [None]
    o1 = tuple(ids[x] for x in ["Blazing Fire Ring", "Flame Jet", "Wind's Delight", "Tempest Sphere"])
    o2 = tuple(ids[x] for x in ["Fiery Star Trail", "Lightning Chain", "Cyclone", "Light of Dawn"])
    o3 = tuple(ids[x] for x in ["Energy Burst", "Water Shot", "Ice Spike", "Fireball"])
    for st in g4.STAGES:
        cur[0] = st
        for ordr in (o1, o2, o3):
            for seed in range(3):
                g4.fight((ordr, g4.CHARMS, st, seed, 8))
    G.choose = orig
    F.install()
    json.dump(dict(tables=ref, chooser_cases=cases, expected=dict(
        packs_best=["Blazing Fire Ring", "Fiery Star Trail", "Light of Dawn", "Wind's Delight"],
        bosses_best=["Light of Dawn", "Flame Jet", "Wind's Delight", "Tempest Sphere"],
        charm_swaps=dict(packs="Raging Wildfire", bosses="Elemental Harmony")),
        python_fights=python_fights(g4, ids)), open(os.path.join(OUT, "reference.json"), "w"), separators=(",", ":"))
    print("wrote", os.path.getsize(os.path.join(OUT, "sxs_sim.json")), "bytes model;", len(cases), "chooser cases")


def python_fights(g4, ids):
    """Mean damage of a few fixed builds per stage over 30 seeds with the Python fast engine: distribution check for the ports."""
    out = []
    builds = [["Blazing Fire Ring", "Fiery Star Trail", "Light of Dawn", "Wind's Delight"],
              ["Light of Dawn", "Flame Jet", "Wind's Delight", "Tempest Sphere"],
              ["Energy Burst", "Lightning Chain", "Cyclone", "Fireball"]]
    for bld in builds:
        o = tuple(ids[x] for x in bld)
        for st in g4.STAGES:
            v = [g4.fight((o, g4.CHARMS, st, 100 + k, 12))[0] for k in range(30)]
            mu = sum(v) / len(v); sd = (sum((x - mu) ** 2 for x in v) / (len(v) - 1)) ** .5
            out.append(dict(build=bld, charms=g4.CHARMS, stage=st, turns=12, seeds=30, mean=mu, sd=sd))
    return out


if __name__ == "__main__":
    main()
