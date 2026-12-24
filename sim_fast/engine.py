"""Fast SXS build engine: character description in, fights out.

* `default_character()` dumps today's assumptions (stat screen, element affinities, ranks, relic delta) as a dict.
* `configure(ch)` applies a character description to the model modules of this process (idempotent).
* `fight_job(job)` runs one fight (order, charms, stage, seed, turns) with the fast move chooser.
* `Engine` owns a warm process pool whose workers are configured with the same character.

The model itself (damage formula, class and charm effects, grid movement) is unchanged: it is the code in
sim_fast\\ref (copies of the scratchpad scripts grid4.py, mine.py, cls_sim.py, ...) and scripts\\grid_sim.py.
Only the move chooser (fastchoose.py) and the search (search.py) are new.
"""
import sys, os, time, json, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(HERE, "ref"), HERE, r"C:\Github\SXS\scripts"):
    if p not in sys.path:
        sys.path.insert(0, p)

_M = {}


def _mods():
    """Import the model lazily (about 4 s the first time in a process)."""
    if not _M:
        import grid4, ex, fastchoose          # grid4 pulls in mine -> grp -> ex -> rel -> cls_sim -> battle_sim
        _M.update(g4=grid4, ex=ex, fc=fastchoose, C=grid4.C, G=grid4.G)
    return _M


def default_character():
    m = _mods(); C, ex = m["C"], m["ex"]
    sh = C.b.SHEET; A = C.b.ASSUMED
    els = ("Wind", "Water", "Fire", "Light", "Dark")
    return dict(
        sheet={k: sh[k] for k in ("Attack", "Defence", "MaxHp", "Speed")},
        element={e: [A[e + "DamageAdd"], A[e + "DamageReduce"]] for e in els},
        ranks={C.NAME[i]: r for i, r in C.MAGE_CUR.items()},          # owned skills and charms at their rank
        relic_delta={k: v for k, v in ex.D.items()},                  # stats the relic upgrades still to come add
        monster_level=44,
        stages=dict(m["g4"].STAGES),                                  # name -> TbStageInfo id (stage list for the groups)
    )


def configure(ch):
    """Apply a character description. Missing keys keep today's values."""
    m = _mods(); C, ex, G = m["C"], m["ex"], m["G"]
    ids = {C.NAME[i]: i for i in C.NAME}
    for k, v in ch.get("sheet", {}).items():
        C.b.SHEET[k] = v
    for e, (add, red) in ch.get("element", {}).items():
        C.b.ASSUMED[e + "DamageAdd"] = add; C.b.ASSUMED[e + "DamageReduce"] = red
    if "relic_delta" in ch:
        ex.D.clear(); ex.D.update(ch["relic_delta"])
    for name, r in ch.get("ranks", {}).items():
        C.MAGE_CUR[ids[name] if isinstance(name, str) else name] = int(r)
    G.MONSTER_LEVEL = ch.get("monster_level", 44)
    m["g4"].STAGES.update(ch.get("stages", {}))               # extra stage ids: {"name": TbStageInfo id}
    m["fc"].install()
    return ids


def _init(ch):
    configure(ch)


def fight_job(job):
    return _mods()["g4"].fight(job)


def names():
    """Skill / charm names and stage names known to the model."""
    m = _mods(); g4 = m["g4"]
    return dict(ids={g4.C.NAME[i]: i for i in g4.C.NAME}, stages=dict(g4.STAGES), packs=g4.PACKS, bosses=g4.BOSSES,
                owned_skills=sorted(g4.C.NAME[i] for i in g4.ACTS), charms=sorted(g4.C.NAME[i] for i in g4.C.PAS) if hasattr(g4.C, "PAS") else None)


class Engine:
    """Persistent worker pool. workers=0 runs in-process (no pool)."""
    def __init__(self, character=None, workers=None):
        self.ch = character or default_character()
        self.ids = configure(self.ch)
        self.workers = (max(1, mp.cpu_count() - 2) if workers is None else workers)
        self.pool = mp.Pool(self.workers, initializer=_init, initargs=(self.ch,)) if self.workers > 0 else None
        self.fights = 0
        if self.pool:                                    # wait until every worker has imported the model
            self.pool.map(_ping, range(self.workers * 4), chunksize=1)

    def run(self, jobs, chunksize=None):
        self.fights += len(jobs)
        if not self.pool:
            return [fight_job(j) for j in jobs]
        cs = chunksize or max(1, len(jobs) // (self.workers * 6))
        return self.pool.map(fight_job, jobs, chunksize=cs)

    def close(self):
        if self.pool:
            self.pool.close(); self.pool.join(); self.pool = None


def _ping(i):
    """Import the model and run one fight per stage so every per-process cache (move shapes, monsters) is warm."""
    time.sleep(.2); m = _mods(); g4 = m["g4"]
    o = tuple(g4.ids[x] for x in ("Blazing Fire Ring", "Flame Jet", "Wind's Delight", "Tempest Sphere"))
    for st in g4.STAGES:
        g4.fight((o, g4.CHARMS, st, 1, 12))
    return i
