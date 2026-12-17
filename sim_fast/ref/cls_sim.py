"""Sorcerer vs Sage with the user's current stats. Uses battle_sim's damage formula and monsters; own turn loop."""
import sys, math, random, json, itertools, os
sys.path.insert(0, r"C:\Github\SXS\scripts")
import battle_sim as b

# stat screen measured today (facts B046, B047 screenshots)
b.SHEET.update(Attack=6760, Defence=4980, MaxHp=33300, Speed=3820)
b.ASSUMED.update(DarkDamageAdd=180, DarkDamageReduce=144, ElementResistance=0)
SLOT = 38
CFG = dict(newrank=None, newlevel=1, leaf=.20, ero=.4665, atk=1.0, spd=1.0, fire=0.0, allranks=None,
           mage_orange=False, partners=False, summon_rank_fix=True, orange_new=True, relic_res=1.0, noblue=False,
           mobhp=1.0, mobatk=1.0, pvp_heal=.5)

def rk(rank, curve, key, d=1.0):
    return b.CURVES.get((curve, rank), {}).get(key)
# rank curves not loaded by battle_sim
NEED = {2002, 2050, 2051, 3000, 3001, 3021, 3030, 1901, 1801, 2010, 2001, 2}
with open(b.ROOT + "/data/level_props.csv", encoding="utf-8") as f:
    next(f)
    for line in f:
        cid, lv, prop, raw, _ = line.rstrip("\n").split(",")
        if int(cid) in NEED:
            b.CURVES.setdefault((int(cid), int(lv)), {})[prop] = int(raw)

def R(curve, rank, key):
    return b.CURVES.get((curve, rank), {}).get(key, 10000) / 10000

QUAL = dict(b.q("select id, quality from items where id>=10000 and id<11000"))
BASE = {"Blue": 1, "Purple": 3, "Orange": 6}
MAGE_CUR = {10031: 6, 10036: 6, 10028: 4, 10072: 3, 10520: 3, 10555: 3, 10583: 3, 10550: 4,
            10003: 6, 10060: 6, 10513: 6, 10554: 6, 10560: 6, 10561: 6}

def rank_of(sid):
    if CFG["allranks"]:
        return CFG["allranks"]
    if sid in MAGE_CUR:
        return MAGE_CUR[sid]
    return CFG["newrank"] or BASE[QUAL[sid]]

def dmg(sid, factor, rank=None):
    """(attack fraction, fixed) of a damage entity with this factor at the skill's rank."""
    r = rank or rank_of(sid)
    return (factor * R(2010, r, "SkillAttack1"),
            b.CURVES[(1801, SLOT)]["SkillFixedAttack1"] * R(2010, r, "SkillFixedAttack1") * factor)

# ---- actives: el, factor, hits, area, cd, extras
def A(sid, el, factor, hits=1, area=1, **kw):
    cd = kw.pop("cd", 1)
    return dict(id=sid, el=el, f=factor, nhits=hits, area=area, cd=cd, kw=kw)

ACTIVE = {
    "Fashi": [A(10031, "Fire", .9828, area=4), A(10072, "Fire", .4865, 3, 2, each=True), A(10028, "Fire", .92, area=3),
              A(10036, "Wind", None, 7, 3, waves=True)],
    "Shushi": [A(10034, "Fire", .4924, 2, 5, each=True, doom=True), A(10075, "Light", .855, 2, 3, each=True, doom=True),
               A(10030, "Light", .4838, area=9, cd=0), A(10004, "Light", 1.425, area=3),
               A(10038, "Water", .984, area=3, freeze=.3), A(10041, "None", 0, burst=True)],
    "Xianzhe": [A(10025, "None", 0, treant=True, cd=3, zero=True), A(10058, "None", 0, wolves=True, cd=2, zero=True),
                A(10076, "Dark", .8787, area=4, impact=True), A(10081, "Dark", .7257, cd=0, erosion=.5),
                A(10029, "Dark", .8015, area=5, weaken=.5), A(10021, "None", 0, heal=.046, cd=2)],
}
MAGE_EXTRA = [A(10003, "Water", .6442, area=5, falloff=.25), A(10060, "None", 0, vb=True, cd=2)]
PASSIVE = {"Fashi": [10520, 10555, 10583, 10550],
           "Shushi": [10502, 10556, 10569, 10576, 10602],
           "Xianzhe": [10514, 10530, 10565, 10603]}           # Resurrection: nothing to revive when solo
PASSIVE_EXTRA = [10513, 10554, 10560, 10561]

def available(cls, stage):
    """stage: 'none' = only class stats; 'cheap' = Blue/Purple new skills; 'full' = all."""
    act = list(ACTIVE["Fashi"]); pas = list(PASSIVE["Fashi"])
    if CFG["mage_orange"]:
        act += MAGE_EXTRA; pas += PASSIVE_EXTRA
    if cls != "Fashi" and stage != "none":
        ok = lambda sid: (stage == "full" or QUAL[sid] != "Orange") and not (CFG["noblue"] and QUAL[sid] == "Blue")
        act += [s for s in ACTIVE[cls] if ok(s["id"])]
        pas += [p for p in PASSIVE[cls] if ok(p)]
    return act, pas

def stats_for(cls, passives, actives):
    b.CLASS2_LEVEL = CFG["newlevel"]
    s, eff = b.character(cls)
    if cls == "Fashi":
        b.add(s, b.MAGE_CHARMS, -1)                   # charms are added from the chosen passives below
    for p in passives:
        if p in (10520, 10555, 10583, 10550, 10554, 10514):
            b.add(s, b.COMP.passive_stats(p, rank_of(p), SLOT))
    if 10602 in passives:
        els = {a["el"] for a in actives if a["el"] != "None"}
        per = .32 * R(3021, rank_of(10602), "ElementMaster") * b.CURVES[(1801, SLOT)].get("ElementMaster", 225)
        s["ElementMaster"] += per * min(4, len(els))
    s["Attack"] *= CFG["atk"]; s["Speed"] *= CFG["spd"]
    s["FireDamageAdd"] += CFG["fire"]; s["LightDamageAdd"] += CFG.get("light",0); s["DarkDamageAdd"] += CFG.get("dark",0)
    return s

class U:
    def __init__(self, name, stats, level, side, player, actives=(), passives=(), summon=False):
        self.name, self.s, self.level, self.side, self.player = name, dict(stats), level, side, player
        self.actives, self.passives, self.summon = list(actives), set(passives), summon
        self.max = self.hp = stats["MaxHp"]
        self.rank_scale = stats.get("RankScale", b.rank_scale(b.SUBRANK_IDX))
        self.shield = 0.0
        self.interval = 100000 / math.sqrt(max(1, stats["Speed"])); self.t = self.interval
        self.cd = {a["id"]: a["cd"] + 1 for a in actives if a["cd"] and not a["kw"].get("zero")}
        self.turns = 0; self.dealt = 0.0; self.taken = 0.0; self.skip = False
        self.ctrl_acc = self.ctrl_p = 0.0
        self.erosion = []      # [turns, (frac, fixed), source unit]
        self.burn = None       # [turns, (frac, fixed), source]
        self.weak = [0, 0.0]; self.burst = 0.0; self.windhits = 0.0; self.bubble = False; self.dodge = 0
        self.life = None; self.owner = None; self.treant_el = None
        if 10513 in self.passives:
            self.shield = self.max * .10 * R(3000, rank_of(10513), "ShieldByTargetHp")

class Fight:
    def __init__(self, ours, theirs, pvp, rng=None):
        self.units = ours + theirs; self.pvp, self.rng = pvp, rng; self.now = 0.0; self.immortal = set()
    def alive(self, u):
        return u.hp > 0 or u.side in self.immortal
    def enemies(self, u):
        foes = [e for e in self.units if e.side != u.side and self.alive(e)]
        main = [e for e in foes if not e.summon]          # summons are stealthed while a character stands
        return main or foes
    def summons_of(self, side):
        return [e for e in self.units if e.side == side and e.summon and self.alive(e)]
    def p(self, prob):
        return prob if self.rng is None else float(self.rng.random() < prob)

    def hit(self, a, d, frac, fixed, el, tech=True, doom=False, mult=1.0, block=None):
        n = b.hit_damage(a, d, frac, fixed, el, self.pvp, self.rng)[0] * mult
        if d.dodge > 0:
            n *= 0.5 if self.rng is None else float(self.rng.random() >= .5)
        if doom and (d.summon or d.shield > 0):
            n *= 2
        owner = a.owner or a
        soak = min(d.shield, n); had = d.shield
        d.shield -= soak; d.hp -= n - soak; d.taken += n; owner.dealt += n
        if had > 0 and d.shield <= 0 and 10513 in d.passives:
            fr, fx = dmg(10513, .40)
            for e in self.enemies(d):
                self.hit(d, e, fr, fx, "Wind", tech=False)
        if 10556 in d.passives and not d.bubble and d.hp < .5 * d.max and d.hp > 0:
            d.bubble = True; d.shield += d.max * .095 * R(3000, rank_of(10556), "ShieldByTargetHp"); d.dodge = 2
        if not tech or a.owner:
            return n
        # charm procs on technique hits
        if 10502 in a.passives:
            pr = self.p(.3)
            if pr:
                fr, fx = dmg(10502, .6525); self.hit(a, d, fr, fx, "Light", tech=False, mult=pr)
        if 10560 in a.passives and el == "Water":
            pr = self.p(.5)
            if pr:
                fr, fx = dmg(10560, .39); self.hit(a, d, fr, fx, "Water", tech=False, mult=pr)
                self.control(a, d, .3 * pr)
        if 10569 in a.passives and el == "Wind":
            a.windhits += 1
            if a.windhits >= 3:
                a.windhits -= 3; pr = self.p(.3)
                if pr:
                    fr, fx = dmg(10569, .342); self.hit(a, d, fr, fx, "Wind", tech=False, mult=pr)
                if not d.s.get("Resilience"):
                    d.t += .2 * d.interval * self.p(b.effect_chance(a, d, .5)) * .3
        if 10565 in a.passives and el == "Dark":
            self.add_erosion(a, d, .4, 10565)
        return n

    def add_erosion(self, a, d, base, sid):
        pr = b.effect_chance(a, d, base)
        if self.rng is not None:
            if self.rng.random() >= pr: return
            pr = 1.0
        for e in d.erosion:
            if e[3] == sid and e[2] is a:
                e[0] += 3 * pr; e[4] = 1 - (1 - e[4]) * (1 - pr); return   # same source: duration stacks
        d.erosion.append([3.0, dmg(sid, CFG["ero"]), a, sid, pr])

    def trigger_erosion(self, d, times=1):
        for e in list(d.erosion):
            (fr, fx), a, pr = e[1], e[2], e[4]
            for _ in range(times):
                self.hit(a, d, fr, fx, "Dark", tech=False, mult=pr)

    def control(self, a, d, base):
        if d.s.get("Resilience"): return
        p = b.effect_chance(a, d, base)
        if self.rng is None:
            d.ctrl_p = 1 - (1 - d.ctrl_p) * (1 - p)
        elif self.rng.random() < p:
            d.skip = True

    def summon(self, u, kind):
        mid = 3183 if kind == "treant" else 3182
        sid = 10025 if kind == "treant" else 10058
        rank = rank_of(sid)
        add = json.loads(b.q("select PropAdditions from TbSummonMonsterAdditive where ClassId=?", mid)[0][0])
        rf = json.loads(b.q("select PropFactors from TbSummonRankAdditiveFactor where RankGroup=1000 and Rank=?", rank)[0][0])
        s = dict(u.s)
        for k, v in add.items():
            if k in s:
                s[k] = s[k] * v / 10000 * rf.get(k, 10000) / 10000
        s["MaxHp"] = u.max * add.get("MaxHp", 800) / 10000
        life = 5 if kind == "treant" else 2
        if 10603 in u.passives:
            s["Attack"] *= 1 + .45 * R(3030, rank_of(10603), "AttackScale"); life = max(1, life - 2)
        n = 1 if kind == "treant" else 2
        for i in range(n):
            m = U(kind, s, u.level, u.side, True, summon=True)
            m.owner = u; m.life = life; m.kind = kind; m.t = self.now; m.rank_scale = u.rank_scale
            self.units.append(m)

    def summon_turn(self, m):
        foes = self.enemies(m)
        if not foes: return
        m.turns += 1
        if m.kind == "treant":
            self.hit(m, foes[0], .3049, 0, "Wind")
            if m.turns % 2 == 1:                          # Leaf Arrow: 5 hits, -45% per repeat on a target
                seen = {}
                for i in range(5):
                    t = foes[i % len(foes)]; k = .55 ** seen.get(id(t), 0); seen[id(t)] = seen.get(id(t), 0) + 1
                    self.hit(m, t, CFG["leaf"], 0, "Wind", mult=k)
        else:
            for t in foes[:3]:
                for i in range(4):
                    self.hit(m, t, .1066, 0, "Fire")
            if m.turns % 2 == 0:
                for fr in (.1626, .1626, .2453):
                    self.hit(m, foes[0], fr, 0, "Fire")
        m.life -= 1
        if m.life <= 0:
            m.hp = 0; self.units.remove(m); self.soul_impact(m.owner)

    def soul_impact(self, o):
        if 10530 in o.passives:
            fr, fx = dmg(10530, .75)
            for t in self.enemies(o)[:4]:
                self.hit(o, t, fr, fx, "Dark", tech=False)

    def cast(self, u, a):
        kw = a["kw"]; sid = a["id"]; foes = self.enemies(u)
        if kw.get("treant"): return self.summon(u, "treant")
        if kw.get("wolves"): return self.summon(u, "wolf")
        if kw.get("burst"):
            u.burst = .5; return
        if kw.get("heal"):
            r = rank_of(sid)
            fx = b.CURVES[(1801, SLOT)]["SkillFixedCure"] * R(2010, r, "SkillFixedCure") * kw["heal"]
            heal = (u.max * kw["heal"] * R(2010, r, "SkillCureByHp") + fx) * (1 + u.s.get("CureAddPercent", 0)) * (CFG["pvp_heal"] if self.pvp else 1)
            allies = [x for x in self.units if x.side == u.side and not x.summon and self.alive(x)]
            for x in allies:
                x.hp = min(x.max, x.hp + heal)
            return
        if kw.get("vb"):
            for x in [x for x in self.units if x.side == u.side and not x.summon]:
                x.shield = max(x.shield, u.max * .16 * R(3000, rank_of(sid), "StatusAdd1") * (CFG["pvp_heal"] if self.pvp else 1))
            return
        if not foes: return
        order = list(foes)
        if self.rng: self.rng.shuffle(order)
        targets = order[:max(1, min(a["area"], len(order)))]
        boost = 1 + u.burst; u.burst = 0.0
        if kw.get("waves"):
            fr, fx = dmg(sid, b.WIND_WAVE)
            plan = [(targets[i % len(targets)], fr, fx) for i in range(7)]; fall = .35
        else:
            fr, fx = dmg(sid, a["f"])
            if kw.get("each"):
                plan = [(t, fr, fx) for _ in range(a["nhits"]) for t in targets]
            else:
                plan = [(t, fr, fx) for t in targets]
            fall = kw.get("falloff", 0)
        seen = {}; ctl = set()
        for t, fr, fx in plan:
            k = (1 - fall) ** seen.get(id(t), 0); seen[id(t)] = seen.get(id(t), 0) + 1
            self.hit(u, t, fr, fx, a["el"], doom=kw.get("doom", False), mult=k * boost)
            if kw.get("freeze") and id(t) not in ctl:
                ctl.add(id(t)); self.control(u, t, kw["freeze"])
            if kw.get("erosion"):
                self.add_erosion(u, t, kw["erosion"], sid)
        if kw.get("impact"):
            for t in targets:
                self.trigger_erosion(t, 2)
        if kw.get("weaken"):
            for t in targets:
                pr = b.effect_chance(u, t, kw["weaken"])
                if self.rng is None: t.weak = [2, max(t.weak[1], .15 * pr)]
                elif self.rng.random() < pr: t.weak = [2, .15]
        if a["el"] == "Fire" and 10576 in u.passives:
            pr = self.p(.2)
            if pr:
                fr, fx = dmg(10576, .443)
                for t in targets:
                    self.burn_apply(u, t, (fr, fx), pr)

    def burn_apply(self, a, d, val, pr):
        self.hit(a, d, *val, "Fire", tech=False, mult=pr)
        old = d.burn
        d.burn = [3, val, a, 1 - (1 - (old[3] if old and old[0] > 0 else 0)) * (1 - pr)]

    def turn(self, u):
        if u.summon:
            return self.summon_turn(u)
        u.turns += 1
        # start of turn: damage over time on this unit
        if u.erosion:
            self.trigger_erosion(u)
            for e in u.erosion: e[0] -= 1
            u.erosion = [e for e in u.erosion if e[0] > 0]
        if u.burn and u.burn[0] > 0:
            self.hit(u.burn[2], u, *u.burn[1], "Fire", tech=False, mult=u.burn[3]); u.burn[0] -= 1
        if u.dodge: u.dodge -= 1
        if not self.alive(u): return
        u.ctrl_acc += u.ctrl_p; u.ctrl_p = 0.0
        if u.skip or u.ctrl_acc >= 1:
            if u.ctrl_acc >= 1: u.ctrl_acc -= 1
            u.skip = False; return
        if 10561 in u.passives:
            pr = self.p(.3)
            if pr:
                near = [t for t in self.enemies(u) if not t.player][:2]
                for t in near:
                    self.burn_apply(u, t, dmg(10561, .60), pr)
        weak = u.weak[1] if u.weak[0] > 0 else 0
        atk = u.s["Attack"]; u.s["Attack"] = atk * (1 - weak)
        for k in u.cd: u.cd[k] -= 1
        ready = [a for a in u.actives if u.cd.get(a["id"], 0) <= 0]
        if any(a["kw"].get("treant") for a in ready) and any(m.kind == "treant" for m in self.summons_of(u.side)):
            ready = [a for a in ready if not a["kw"].get("treant")]
        order = lambda a: 0 if a["kw"].get("treant") or a["kw"].get("wolves") or a["kw"].get("vb") else 1 if a["kw"].get("burst") else 3 if a["kw"].get("impact") else 2
        for a in sorted(ready, key=order):
            if a["cd"]: u.cd[a["id"]] = a["cd"] + 1
            self.cast(u, a)
        u.s["Attack"] = atk
        if u.weak[0] > 0:
            u.weak[0] -= 1
            if u.weak[0] <= 0: u.weak = [0, 0.0]

    def run(self, until, max_turns=60):
        me = self.units[0]
        while me.turns < max_turns:
            live = [u for u in self.units if self.alive(u)]
            if len({u.side for u in live}) < 2: break
            u = min(live, key=lambda x: x.t)
            self.now = u.t
            u.t += u.interval
            self.turn(u)
            if until(self): break
            if self.rng is not None and me.hp <= 0: break
        return self

# ---------------- characters and fights
def me(cls, act, pas, pvp=False, side=0):
    s = stats_for(cls, pas, act)
    return U(cls, s, b.LEVEL, side, True, act, pas)

def mobs(spec):
    out = []
    for m, lv in spec:
        st = dict(m["stats"]); st["MaxHp"] *= CFG["mobhp"]; st["Attack"] *= CFG["mobatk"]
        acts = []
        for s in m["skills"]:
            acts.append(dict(id=s["id"], el=s["el"], mon=s["hits"][0], nhits=1, area=1, cd=s["cd"], f=None, kw={}))
        u = U(m["name"], st, lv, 1, False, acts)
        out.append(u)
    return out

_orig_cast = Fight.cast
def cast(self, u, a):
    if "mon" in a:
        foes = self.enemies(u)
        if foes:
            t = foes[u.turns % len(foes)]
            self.hit(u, t, *a["mon"], a["el"], tech=False)
        return
    return _orig_cast(self, u, a)
Fight.cast = cast

def party(cls, act, pas, spec_slots):
    units = [me(cls, act, pas)]
    if spec_slots and CFG["partners"]:
        for n in ("Killian", "Hermes", "Qin")[:spec_slots]:
            stats, d = b.COMP.partner_base(n)
            acts = []
            for s in b.COMP.partner_skills(n, d):
                if s["hits"] and s["hits"][0][0] > 0:
                    acts.append(dict(id=s["id"], el=s["el"], mon=s["hits"][0], nhits=len(s["hits"]), area=1, cd=s["cd"], f=None, kw={}))
            p = U(n, stats, d["level"], 0, True, acts)
            units.append(p)
    return units

def kill_time(cls, act, pas, spec, pvp=False, slots=0):
    ours = party(cls, act, pas, slots); theirs = mobs(spec)
    f = Fight(ours, theirs, pvp); f.immortal = {0}
    total = sum(u.max for u in theirs)
    def done(f): return all(t.hp <= 0 for t in theirs)
    f.run(done, 60)
    if not done(f):
        return f.now * total / max(1, total - sum(max(0, t.hp) for t in theirs))
    return f.now

def die_time(cls, act, pas, spec, slots=0):
    ours = party(cls, act, pas, slots); theirs = mobs(spec)
    f = Fight(ours, theirs, False); f.immortal = {1}
    m = ours[0]
    f.run(lambda f: m.hp <= 0, 60)
    if m.hp > 0:
        return f.now * m.max / max(1.0, m.max - m.hp)
    return f.now

def winrate(cls, act, pas, spec, n=200, slots=0):
    w = 0
    for i in range(n):
        ours = party(cls, act, pas, slots); theirs = mobs(spec)
        f = Fight(ours, theirs, False, random.Random(1000 + i))
        f.run(lambda f: all(t.hp <= 0 for t in theirs), 40)
        w += ours[0].hp > 0 and all(t.hp <= 0 for t in theirs)
    return w / n

def duel(c1, l1, c2, l2, n=600):
    w = 0.0
    for i in range(n):
        rng = random.Random(5000 + i)
        a = me(c1, *l1); c = me(c2, *l2, side=1)
        if rng.random() < .5: a.t += 1e-6
        f = Fight([a], [c], True, rng)
        f.run(lambda f: a.hp <= 0 or c.hp <= 0, 25)
        if c.hp <= 0 and a.hp > 0: w += 1
        elif a.hp > 0 and c.hp > 0: w += .5 if abs(a.hp / a.max - c.hp / c.max) < .01 else float(a.hp / a.max > c.hp / c.max)
    return w / n

# ---------------- scenarios
import tier_page as tp
FARM = {k: b.STAGES[k] for k in b.STAGES if k.startswith("farm")}
BOSS = {k: b.STAGES[k] for k in ("boss Golem lv44", "boss Geocrusher (dungeon)", "boss Golem lv50")}
REG2 = tp.bosses(1)
REG3 = tp.bosses(2)

def gmean(xs): return math.exp(sum(map(math.log, xs)) / len(xs))

def evaluate(cls, act, pas, scen):
    k = gmean([kill_time(cls, act, pas, s) for s in scen.values()])
    d = gmean([die_time(cls, act, pas, s) for s in scen.values()])
    return k, d

def score(cls, act, pas, scen, w=.35):
    k, d = evaluate(cls, act, pas, scen)
    return -math.log(k) + w * math.log(d)

ALLSCEN = dict(FARM, **BOSS, **{"r2 " + k: v for k, v in REG2.items()})

def best(cls, stage, scen=None, w=.35, key=None):
    """Greedy + swap search for the best 4 techniques and 4 charms."""
    scen = scen or ALLSCEN
    act, pas = available(cls, stage)
    key = key or (lambda A_, P_: score(cls, A_, P_, scen, w))
    cur_a, cur_p = act[:4], pas[:4]
    val = key(cur_a, cur_p)
    changed = True
    while changed:
        changed = False
        for pool, cur, is_a in ((act, cur_a, True), (pas, cur_p, False)):
            for i in range(4):
                for c in pool:
                    if c in cur: continue
                    trial = cur[:i] + [c] + cur[i + 1:]
                    v = key(trial, cur_p) if is_a else key(cur_a, trial)
                    if v > val + 1e-9:
                        val = v; cur[i] = c; changed = True
    return list(cur_a), list(cur_p)

NAME = dict(b.q("select id, name from items where id>=10000 and id<11000"))
def names(l):
    return " | ".join(NAME[a["id"]] for a in l[0]) + "  ||  " + " | ".join(NAME[p] for p in l[1])

# ---- hardest monster multiplier a setup still beats at 50%
def clear_level(cls, act, pas, spec, n=40, slots=0):
    lo, hi = .3, 12.0
    old = CFG["mobhp"], CFG["mobatk"]
    for _ in range(9):
        mid = math.sqrt(lo * hi)
        CFG["mobhp"], CFG["mobatk"] = old[0] * mid, old[1] * mid
        if winrate(cls, act, pas, spec, n, slots) >= .5: lo = mid
        else: hi = mid
    CFG["mobhp"], CFG["mobatk"] = old
    return lo
_dt = die_time
def die_time(cls, act, pas, spec, slots=0):
    return min(_dt(cls, act, pas, spec, slots), 40000.0)
