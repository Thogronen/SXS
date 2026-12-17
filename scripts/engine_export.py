"""Record fights from battle_sim.py as test cases for the JavaScript engine (engine\\).

  python scripts\\engine_export.py            # writes engine\\test\\cases.json and engine\\data\\rules.json

Every call to battle_sim.run() is captured: the units as they enter the fight, the random state (seeded runs),
and each unit's result. engine\\test\\compare.mjs replays them and must match to the last bit.
Read-only on the data.
"""
import contextlib, io, json, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import battle_sim as b
import companions
import engine_data

ROOT = b.ROOT
OUT = os.path.join(ROOT, "engine")
CASES = []
INITS = []
RESULT_KEYS = ("hp", "shield", "dealt", "taken", "t", "turns", "casts", "stacks", "skip", "ctrl_acc", "pet_shields")


def heal_ready(skills):
    """Work out the lazy heal coefficient now (battle_sim does it on first cast, from the tables)."""
    for s in skills:
        if "heal" in s and "_heal" not in s:
            fake = types.SimpleNamespace(hp=0.0, max=1.0, s={}, heal_scale=1.0)
            b.cast(fake, s, [], False, None)


def snap(u):
    heal_ready(u.skills)
    d = dict(u.__dict__)
    return json.loads(json.dumps(d, allow_nan=False))


_run = b.run
def run(units, pvp, rng=None, max_turns=30, immortal=()):
    case = dict(pvp=pvp, max_turns=max_turns, immortal=list(immortal), units=[snap(u) for u in units],
                rng=list(rng.getstate()[1]) if rng else None)
    out = _run(units, pvp, rng, max_turns, immortal)
    case["result"] = [{k: getattr(u, k) for k in RESULT_KEYS} for u in units]
    CASES.append(case)
    return out
b.run = run

_init = b.Unit.__init__
def init(self, stats, skills, level, side, player, procs=None, heal_scale=1.0):
    _init(self, stats, skills, level, side, player, procs, heal_scale)
    if len(INITS) < 300:
        heal_ready(skills)
        INITS.append(dict(args=json.loads(json.dumps(dict(stats=stats, skills=skills, level=level, side=side,
                          player=player, procs=procs, heal_scale=heal_scale), allow_nan=False)), state=snap(self)))
b.Unit.__init__ = init


def rules():
    return dict(FIXED_LIMIT=b.FIXED_LIMIT, MIN_CRIT=b.MIN_CRIT, MIN_BLOCK=b.MIN_BLOCK, PVP_GAP=b.PVP_GAP,
                ELEMENTS=b.ELEMENTS, LEVEL_OFFSET=sorted(b.LEVEL_OFFSET.items()),
                PLAYER_RANK_SCALE=b.rank_scale(b.SUBRANK_IDX), READY_AT_START=sorted(b.READY_AT_START))


def clean(x):
    return json.loads(json.dumps(x, allow_nan=False))


def builds(cfg):
    """Outputs of the Python unit builders and scoring, for engine\\test\\compare_build.mjs."""
    out = {}
    b.use_companions(cfg)
    out["characters"] = {c: list(b.character(c)) for c in b.CLASSES}
    for lst in b.LOADOUT.values():
        heal_ready(lst)
    out["loadouts"] = b.LOADOUT
    mons = []
    for key in engine_data.bundle()["monster_groups"]:
        mid, grp = map(int, key.split("_"))
        for level in (40, 44):
            mons.append([mid, grp, level, b.monster(mid, grp, level)])
    out["monsters"] = mons
    relics = []
    for level, star in ((1, 0), (5, 0), (10, 3), (20, 5)):
        b.RELIC_LEVEL, b.RELIC_STAR = level, star
        for tasks in (False, True):
            relics.append([level, star, tasks, b.load_relics(tasks=tasks)])
    b.RELIC_LEVEL, b.RELIC_STAR = 5, 0
    out["relics"] = relics
    pool = b.load_relics()
    withs = []
    for c in b.CLASSES:
        st, eff = b.character(c)
        for i in range(0, len(pool), 17):
            ids = [r["id"] for r in pool[i:i + 4]]
            withs.append([c, ids, b.with_relics(st, eff, pool[i:i + 4])])
    out["with_relics"] = withs
    partners = []
    for level in (20, 30, 44, 50):
        comp = companions.Companions(b, dict(cfg, partner_level=level))
        for name in companions.PARTNER_IDS:
            try:
                stats, d = comp.partner_base(name)
                sk = comp.partner_skills(name, d)
                heal_ready(sk)
                partners.append([level, name, stats, d, sk])
            except (IndexError, KeyError, SystemExit) as e:
                print("skipped partner", name, level, repr(e))
    out["partners"] = partners
    pets = []
    for name in companions.PETS:
        comp = companions.Companions(b, dict(cfg, pet=dict(cfg["pet"], name=name)))
        pets.append([name, comp.pet(), comp.add_to_player(b.character("Fashi")[0], None)])
    out["pets"] = pets
    scores = []
    bosses = []                  # four region bosses, built like tier_page.bosses()
    for sid in sorted(engine_data.boss_stage_ids())[:4]:
        waves, group = b.q("select WaveMonsterIds, MonsterGroupNo from TbStageInfo where Id=?", sid)[0]
        bosses.append((sid, [(b.monster(m, group, 44), 44) for m in json.loads(waves)[0]]))
    for c in b.CLASSES:
        st, eff = b.character(c)
        for i in (0, 40, 90):
            s = b.with_relics(st, eff, pool[i:i + 4])
            ids = [r["id"] for r in pool[i:i + 4]]
            for name, spec in b.STAGES.items():
                scores.append(dict(cls=c, relics=ids, stage=name, pvp=False,
                                   ttk_ttd=b.ttk_ttd(c, s, spec, False), win=b.winrate(c, s, spec, False, 20)))
            for sid, spec in bosses:
                scores.append(dict(cls=c, relics=ids, boss=int(sid), pvp=False,
                                   ttk_ttd=b.ttk_ttd(c, s, spec, False), win=b.winrate(c, s, spec, False, 10)))
            for opp in b.CLASSES:
                spec = (opp, b.character(opp)[0])
                scores.append(dict(cls=c, relics=ids, opp=opp, pvp=True,
                                   ttk_ttd=b.ttk_ttd(c, s, spec, True), win=b.winrate(c, s, spec, True, 10)))
        scores.append(dict(cls=c, relics=[], score=b.score(c, st, b.STAGES, False)))
    out["scores"] = scores
    return clean(out)


def main():
    cfg = companions.load()
    b.use_companions(cfg)
    with contextlib.redirect_stdout(io.StringIO()):
        for cls in b.CLASSES:
            st = b.character(cls)[0]
            for spec in b.STAGES.values():
                b.ttk_ttd(cls, st, spec, False)
                b.winrate(cls, st, spec, False, n=6)
            for opp in b.CLASSES:
                spec = (opp, b.character(opp)[0])
                b.ttk_ttd(cls, st, spec, True)
                b.winrate(cls, st, spec, True, n=3)
        st = b.character("Fashi")[0]
        for pet in companions.PETS:
            b.use_companions(dict(cfg, pet=dict(cfg["pet"], name=pet)))
            for name, spec in b.STAGES.items():
                if name.startswith("boss"):
                    b.ttk_ttd("Fashi", st, spec, False)
                    b.winrate("Fashi", st, spec, False, n=3)
        b.use_companions(cfg)
        b.battle_test()
    os.makedirs(os.path.join(OUT, "test"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "data"), exist_ok=True)
    with open(os.path.join(OUT, "test", "cases.json"), "w", encoding="utf-8") as f:
        json.dump(dict(cases=CASES, inits=INITS), f, allow_nan=False, separators=(",", ":"))
    with open(os.path.join(OUT, "data", "rules.json"), "w", encoding="utf-8") as f:
        json.dump(rules(), f, indent=1)
    b.run, b.Unit.__init__ = _run, _init
    with open(os.path.join(OUT, "data", "game.json"), "w", encoding="utf-8") as f:
        json.dump(dict(engine_data.bundle(), player=engine_data.player(), model=engine_data.model()), f,
                  allow_nan=False, separators=(",", ":"))
    with open(os.path.join(OUT, "test", "builds.json"), "w", encoding="utf-8") as f:
        json.dump(builds(cfg), f, separators=(",", ":"))
    seeded = sum(1 for c in CASES if c["rng"])
    print("cases: %d (%d seeded), unit inits: %d" % (len(CASES), seeded, len(INITS)))


if __name__ == "__main__":
    main()
