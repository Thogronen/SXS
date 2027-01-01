"""Pet (Fantomon) tier model: what each pet adds to each class in the boss fights. Output: data\\pet_model.json

  python scripts\\pet_model.py          # about a minute; read-only on the tables, uses battle_sim.py and companions.py

What-if pet in the main slot (the only slot whose assist skill fires), level 30 and unupgraded skill unless stated.
Pets whose assist skill is a buff or status with no readable size are NOT given a damage model (rated "stats only").
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import battle_sim as b
import companions as comp
import tier_page as tp

ROOT = b.ROOT

def _fix_sage_ally_heal():
    """battle_sim.act() skips pet_trigger after the Sage's ally heal (Healing Touch), so Mandragora never healed a Sage.
    Patched here at run time, in this planner only (battle_sim.py is shared with the engine work)."""
    import inspect
    src = inspect.getsource(b.act)
    old = "u.heal_scale)\n            continue\n        if \"selfbuff\" in s:"
    new = "u.heal_scale)\n            pet_trigger(u, None, enemies, pvp, rng)\n            pet_fx_nondmg(u)\n            continue\n        if \"selfbuff\" in s:"
    assert old in src, "battle_sim.act changed: Sage heal patch no longer applies"
    old2 = 'u.buffs.append([s["selfbuff"]["turns"], s["selfbuff"]["stats"]])'
    assert old2 in src, "battle_sim.act changed: self-buff hook no longer applies"
    src = src.replace(old, new, 1).replace(old2, "pet_fx_nondmg(u)\n            " + old2, 1)      # a self-buff cast is a non-damaging Technique (Prismora)
    old3, old4 = 'u.amp = s["amp"]\n            continue', 'hit = cast(u, s, enemies, pvp, rng)\n'
    assert old3 in src and old4 in src, "battle_sim.act changed: amp / heal / shield hook no longer applies"
    src = src.replace(old3, 'u.amp = s["amp"]\n            pet_fx_nondmg(u)\n            continue', 1)           # amp, heal and shield casts neither damage nor summon: Prismora's Gleam (PT048)
    src = src.replace(old4, 'if "heal" in s or "shield" in s:\n            pet_fx_nondmg(u)\n        ' + old4, 1)
    exec(compile(src, "battle_sim.act(patched)", "exec"), b.__dict__)
_fix_sage_ally_heal()

def _herbote_once():
    """Planner patches of battle_sim (run time only; battle_sim.py is shared):
    - (Emergency Aid / Herbote is NOT limited: it heals every turn while HP < 80%, user-confirmed, facts.md PT047.)
    - turn_start / turn_end call the pet effect hooks (install_fx); a self-buff cast counts as a non-damaging Technique (Prismora).
    - hit_damage knows StatusDmgAddPer / FixedStatusDmgAdd / StatusDmgReducePer / FixedStatusDmgReduce (BattleFormulaHandler.Damage lines 142, 490-491)."""
    import inspect
    def patch(fn, pairs):
        src = inspect.getsource(fn)
        for old, new in pairs:
            assert old in src, "battle_sim.%s changed: planner patch no longer applies (%s)" % (fn.__name__, old[:30])
            src = src.replace(old, new, 1)
        exec(compile(src, "battle_sim.%s(patched)" % fn.__name__, "exec"), b.__dict__)
    patch(b.turn_start, [("def turn_start(u):\n", "def turn_start(u):\n    pet_fx_start(u)\n")])     # Emergency Aid heals every turn while HP < 80% (PT047); no once-per-battle limit
    patch(b.turn_end, [("def turn_end(u):\n", "def turn_end(u):\n    pet_fx_end(u)\n")])
    patch(b.hurt, [("        u.cheat, u.hp = False, u.max * .25\n", "        u.cheat, u.hp = False, u.max * .25\n    if u.hp <= 0:\n        pet_fx_lethal(u)       # Guardian Angel / Clear Heart: a lethal hit leaves 1 HP (PT049)\n")])
    patch(b.pet_trigger, [('        dmg = hit_damage(u, t, *pet["hit"], pet["el"], pvp, rng)[0]\n', '        dmg = hit_damage(u, t, *pet["hit"], pet["el"], pvp, rng)[0] * pet_fx_grow(u)      # Hexitty: Ghostfire Growth\n'),
                          ('    if "weaken" in pet:\n', '    pet_fx_hit(u, order[:pet["area"]], pvp, rng)       # extra effects: DEF cuts, Quacked, Hexitty stacks, Mumpkin heal (PT049)\n    if "weaken" in pet:\n')])
    patch(b.hit_damage, [('flat = A.get("DmgAdd", 0) - D.get("DmgReduce", 0)',
                          'flat = A.get("DmgAdd", 0) + A.get("FixedStatusDmgAdd", 0) - D.get("DmgReduce", 0) - D.get("FixedStatusDmgReduce", 0)'),
                         ('    atk, deff = A["Attack"], D["Defence"]\n', '    atk, deff = A["Attack"], D["Defence"] * (1 - d.__dict__.get("defcut", 0.0))      # DEF reduction on the target (Nyxarchon, Chomusuke, Quacked)\n'),
                         ('/ max(.1, 1 + D.get("DmgReducePercent", 0) + scale_d)\n',
                          '/ max(.1, 1 + D.get("DmgReducePercent", 0) + scale_d)\n    n *= (1 + A.get("StatusDmgAddPer", 0)) / max(.1, 1 + D.get("StatusDmgReducePer", 0))\n')])
_herbote_once()

def _count_healing():
    """battle_sim.ttk_ttd measures survival as (HP + shield) / damage taken in a run where you cannot die, so healing never counted.
    Here every HP gained (Healing Touch, Mandragora, Herbote, lifesteal, Guardian Angel's refill) is tracked on the unit and added to the
    effective HP, capped at the damage taken (you cannot heal more than you lost). Patched at run time, in this planner only."""
    import inspect
    def get(self): return self.__dict__.get("_hp", 0.0)
    def put(self, v):
        old = self.__dict__.get("_hp")
        if old is not None and v > old:
            self.__dict__["healed"] = self.__dict__.get("healed", 0.0) + (v - old)
        self.__dict__["_hp"] = v
    b.Unit.hp = property(get, put)
    def sget(self): return self.__dict__.get("_sh", 0.0)
    def sput(self, v):                         # a shield gained in the fight (Boaro, Armopi) absorbs damage like healing; the opening shield is already in ehp
        old = self.__dict__.get("_sh")
        if old is not None and v > old:
            self.__dict__["healed"] = self.__dict__.get("healed", 0.0) + (v - old)
        self.__dict__["_sh"] = v
    b.Unit.shield = property(sget, sput)
    src = inspect.getsource(b.ttk_ttd)
    old = "ttd = ehp / max(1, me.taken)"
    assert old in src, "battle_sim.ttk_ttd changed: healing patch no longer applies"
    exec(compile(src.replace(old, "ttd = (ehp + min(me.__dict__.get('healed', 0.0), me.taken)) / max(1, me.taken)", 1), "battle_sim.ttk_ttd(patched)", "exec"), b.__dict__)
_count_healing()
# Damage pets that companions.PETS lacks; limits and areas are read from the in-game descriptions (item_<skill>_func_desc).
EXTRA = {
    "Nyxarchon":  dict(id=1609, skill=16009, on="damage", el="Dark", area=5, radius=2, limit=(2, 2), xfx=dict(defdown=(0.10, 2, 3, 1.0))),     # + 100%: DEF -10% per stack, 3 stacks, 2 turns
    "Chomusuke":  dict(id=1612, skill=16012, on="damage", el="None", area=3, radius=1, limit=(1, 1), xfx=dict(defdown=(0.15, 1, 1, 0.5))),    # + 50% base chance: DEF -15% for 1 turn
    "Brave Duck": dict(id=1617, skill=16018, on="damage", el="None", area=5, radius=2, limit=(1, 1), xfx=dict(quack=24650)),    # + 100% base chance: Quacked (ATK and DEF -8% x rank curve 3001) for 1 turn
    "Hexitty":    dict(id=1620, skill=16020, on="damage", el="Fire", area=1, radius=0, limit=(1, 1), xfx=dict(grow=(0.20, 10), boost=(24824, 4))),    # Ghostfire Growth +20% per stack to 10; DMG Boost at 4 stacks
    "Mumpkin":    dict(id=1622, skill=16021, on="damage", el="None", area=3, radius=1, limit=(2, 2), xfx=dict(heal=50235)),    # + heals the Character on each trigger
}
# Skill effects read from the tables (PT047). `entity` = a battle-long stat status (TbEntityProp PropFactors x rank curve x level curve, see ent_stats),
# applied from turn 1 through the stats; the timed / stacking effects are `fx` (see install_fx). Guardian Angel and Power Unsealed: Aegiswing, skill 16010.
STATS_ONLY = {}
STATS_PET = dict(on="none")
BUFF = {"Aegiswing":       dict(id=1610, skill=16010, on="buff", entity=24413, guardian=(3, 0.5)),            # Guardian Angel 3 turns, then restore 50% of lost HP; Power Unsealed (crit + accuracy)
        "Pandarial":       dict(id=1611, skill=16011, on="buff", entity=24405, cd_cut=1),                     # Ink Burst: DMG dealt up (StatusDmgAddPer + FixedStatusDmgAdd); all Technique CDs -1 at start
        "Luminarch Steed": dict(id=1615, skill=16015, on="buff", entity=24162, timed=(24163, 3)),             # Block rate all battle; DMG taken down (StatusDmgReducePer) for 3 turns
        "Cabbage Dog":     dict(id=1613, skill=16013, on="buff", entity=None, sleep=(24421, 24422, 7)),       # +1 Sleep stack (DEF up) per turn end to 7, then Pava (ATK + DEF up)
        "Prismora":        dict(id=1614, skill=16014, on="buff", entity=None, gleam=(24138, 4))}              # Prismatic Gleam (DMG taken down) per non-damaging cast to 4, then Clear Heart (one lethal save)
comp.PETS.update(EXTRA)
comp.PETS.update(BUFF)

CLASSES = ["Fashi", "Zhanshi", "Shushi", "Xianzhe", "Huwei", "Doushi"]
BOSSES = [k for k in b.STAGES if k.startswith("boss")]


RK = [None]        # skill rank of the what-if pet (for buff pets read in _stats)
def run(cls, st, name, level=50, rank=None, share=1.0):
    return run_rust(cls, st, name, level, rank) if RUST else run_py(cls, st, name, level, rank, share)


# Prismora fires on a Technique that neither damages nor summons, Mandragora on one cast on allies (yourself included). The line loadouts of the relic page are the best
# four damaging skills, so neither would ever fire. Where the class has such a skill in battle_sim's kit (Sage: Healing Touch, Knight: its shield) the page also tries the
# loadout with that skill in place of each damaging skill in turn. The pet is credited only with what it adds on top of the SAME loadout without it (the skill alone is
# worth a lot once healing counts), and the best of that and the normal loadout is kept (PT049).
SUPPORT = {}          # off (user, PT049): no artificial skill swaps; support builds wait for team mode. Was {"Xianzhe": 10021, "Huwei": 10046} (Healing Touch, Knight shield)
SUPPORT_PETS = ("Prismora", "Mandragora")
LOAD = [None]      # skill ids replacing the class loadout for this run (None = the normal one)
KIT = {}           # (class, pet) -> skill id swapped in by the best loadout, or None
def run_best(cls, st, base, name, level=50, rank=None):
    """Fight results of the pet in its best loadout, rescaled so that delta(base, result) = the pet's gain over the same loadout without it."""
    r = run(cls, st, name, level=level, rank=rank)
    KIT[(cls, name)] = None
    if name not in SUPPORT_PETS or cls not in SUPPORT:
        return r
    best, bs = r, delta(cls, base, r)[2]
    cur = [s["id"] for s in b.LOADOUT[cls]]
    for i in range(len(cur)):
        LOAD[0] = cur[:i] + [SUPPORT[cls]] + cur[i + 1:]
        try:
            r2 = run(cls, st, name, level=level, rank=rank)
            bl = run(cls, st, None)
        finally: LOAD[0] = None
        adj = [(x[0] * s0[0] / y[0], x[1] * s0[1] / y[1]) for x, s0, y in zip(r2, base, bl)]
        sc = delta(cls, base, adj)[2]
        if sc > bs: best, bs, KIT[(cls, name)] = adj, sc, SUPPORT[cls]
    return best


# The Rust battle core (sim_port\rust, bit-identical to run_py on 594 recorded runs) does the fights; set SXS_PET_PY=1 to use the Python model instead.
RUST = bool(os.environ.get("SXS_PET_RUST"))      # Rust core matches the Python model (flat skill parts unscaled, PT047b)
SCN_IDS = [None]   # stage ids of SCN (a region's bosses), for the Rust core
_CLI = []
def _cli():
    if not _CLI:
        import subprocess
        exe = os.path.join(ROOT, "sim_port", "rust", "target", "release", "battle_cli.exe")
        _CLI.append(subprocess.Popen([exe, os.path.join(ROOT, "engine", "data", "game.json"), os.path.join(ROOT, "engine", "data", "rules.json"),
                                      os.path.join(ROOT, "sim_port", "data", "pets.json")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", cwd=ROOT))
    return _CLI[0]
def _ask(req):
    c = _cli()
    c.stdin.write(json.dumps(req) + "\n"); c.stdin.flush()
    r = json.loads(c.stdout.readline())
    if isinstance(r, dict) and "error" in r:
        raise RuntimeError(r["error"])
    return r
def run_rust(cls, st, name, level=50, rank=None):
    if not name:
        pet = None
    else:
        flat, pct = APT[0] if APT[0] else ({}, {})
        pet = dict(name=name, level=level, rank=rank, skl=SKL[0], share=SHARE[0], gs=GS[0], flat=comp.FLAT[0], buff=BUFF[0] or 0, subs=[list(x) for x in SUBS],
                   apt=[flat, pct] if APT[0] else None, mode="stats" if comp.PETS[name].get("on") == "none" else "main")
    fights = [{"boss": int(i), "level": 44, "team": False} for i in SCN_IDS[0]] if SCN[0] else [{"stage": k} for k in BOSSES]
    req = dict(op="petrun", cls=cls, stats=st, fights=fights, pet=pet)
    if LOAD[0]: req["loadout"] = LOAD[0]
    return [tuple(x) for x in _ask(req)]


def run_py(cls, st, name, level=50, rank=None, share=1.0):
    RK[0] = rank
    cfg = comp.none_config()
    if name:
        cfg["pet"] = {"name": name, "level": level, "skill_rank": rank, "skill_level": SKL[0]}
    b.use_companions(cfg)
    keep = b.LOADOUT[cls]
    if LOAD[0]: b.LOADOUT[cls] = [tp._SKILLS[i] for i in LOAD[0]]
    try: return [b.ttk_ttd(cls, st, spec, False) for spec in (SCN[0] or [b.STAGES[k] for k in BOSSES])]
    finally: b.LOADOUT[cls] = keep


def delta(cls, base, f):
    n = len(base)
    faster = math.exp(sum(math.log(x[0] / y[0]) for x, y in zip(base, f)) / n) - 1
    longer = math.exp(sum(math.log(y[1] / x[1]) for x, y in zip(base, f)) / n) - 1
    # margin = how much longer you last than the fight takes: ln(survive / kill time). No class weights: both halves count the same.
    score = sum(math.log(x[0] / y[0]) + math.log(y[1] / x[1]) for x, y in zip(base, f)) / n
    return round(100 * faster, 1), round(100 * longer, 1), round(100 * score, 2)


SHARE = [1.0]
SKL = [38]         # assist skill level (the player has 38; the table behind the fixed part ends at level 100)
SCN = [None]       # fight list override (a region's bosses, tier_page.bosses); None = the three Elite I bosses
GS = [1.0]         # pet stat scale for a region (relic page assumption: your stats grow as fast as monster stats do)
BUFF = [None]      # level curve of status entities (group 11) for the region's sub-rank; None = the Elite I curve (battle_sim.SUBRANK)
def ensure(ids):
    """Level curves outside battle_sim's own set (data\\level_props.csv, read once for the ids not yet loaded)."""
    miss = {str(i) for i in ids if (i, 1) not in b.CURVES}
    if miss:
        with open(ROOT + "/data/level_props.csv", encoding="utf-8") as f:
            next(f)
            for line in f:
                c, l, prop, raw, _ = line.rstrip("\n").split(",")
                if c in miss:
                    b.CURVES.setdefault((int(c), int(l)), {})[prop] = int(raw)
def lp(cid, lv):
    ensure([cid])
    return b.CURVES.get((cid, lv), {})
def region_curves(subrank):
    """Pet skill curves of a region (its last sub-rank): flat values (group 1) and status entities (group 11). None = Elite I defaults."""
    if subrank is None:
        comp.FLAT[0] = 1801; BUFF[0] = None; return
    f, g = (b.q("select LevelPropId from TbEntityPropGroupLevelInfo where GroupId=? and SubRank=?", gid, subrank)[0][0] for gid in (1, 11))
    ensure([f, g]); comp.FLAT[0] = f; BUFF[0] = g
def ent_stats(self, eid, skill, level, rank):
    """One status entity (TbEntityProp) at the pet's skill rank and level, as battle stats: a Fixed*/...Value key = level curve (group 11) x rank curve x factor
    (Fixed* unscaled, PT047b); any other key = factor x rank curve."""
    rp, fac = self.entity(eid)
    gl = BUFF[0] or self.one("select LevelPropId from TbEntityPropGroupLevelInfo where GroupId=11 and SubRank=?", self.bs.SUBRANK)[0]
    r, L = lp(rp, rank), lp(gl, level)
    out = {}
    for k, v in fac.items():
        if k.endswith("Value") or k.startswith("Fixed"):
            out[k] = L.get(k, 0) * r.get(k, 10000) / 10000 * v / 10000
        else:
            out[k] = v / 10000 * r.get(k, 10000) / 10000
    return out
def buff_stats(self, name, level):
    """The pet's battle-long stat status (Power Unsealed, Ink Burst, Yearward Cloud's Block) at its skill rank and level."""
    pet = comp.PETS[name]
    if not pet.get("entity"):
        return {}
    return ent_stats(self, pet["entity"], pet["skill"], level, self.skill_rank(pet["skill"], RK[0]))
_orig = comp.Companions.pet_stats
SUBS = []          # [(pet name, level)] standing in sub slots: stats only, half share
APT = [None]       # (flat props, system-percent props) of the aptitude tree for the main/what-if pet, or None
def _stats(self, name, level):
    base = dict(_orig(self, name, level))
    if APT[0]:
        flat, pct = APT[0]
        for k, v in flat.items(): base[k] = base.get(k, 0) + v
        raw = dict(base)                                                            # HN001: the percentage is on level stat + aptitude points
        for k, v in pct.items(): base[k] = base.get(k, 0) + raw.get(k, 0) * v        # System*Percent: x(1+p) on that sum (BattleFormulaHandler.HandleSystemPercentProps)
    out = {k: v * SHARE[0] * GS[0] for k, v in base.items()}
    if comp.PETS.get(name, {}).get("on") == "buff" and not comp.PETS[name].get("guardian"):      # Aegiswing: Power Unsealed arrives when Guardian Angel ends (fx)
        for k, v in buff_stats(self, name, SKL[0]).items():
            out[k] = out.get(k, 0) + v            # a skill effect, not a stat share: no slot share, no region scale
    for sn, sl in SUBS:
        for k, v in _orig(self, sn, sl).items():
            out[k] = out.get(k, 0) + v * 0.5 * GS[0]
    return out
comp.Companions.pet_stats = _stats

# ---- pet effect hooks (PT047) --------------------------------------------------------------------------------------------------------------------
def _resolve(u, st):
    """A status's props as changes to the unit's stats: AttackScale / DefenceScale = x current stat, FixedAttack / FixedDefence = flat; the rest add directly."""
    out = {}
    for k, v in st.items():
        if k in ("AttackScale", "DefenceScale"):
            t = k[:-5]; out[t] = out.get(t, 0) + u.s[t] * v
        elif k in ("FixedAttack", "FixedDefence"):
            t = k[5:]; out[t] = out.get(t, 0) + v
        else:
            out[k] = out.get(k, 0) + v
    return out
def pet_fx_start(u):
    """First turn: Pandarial's CD cut, Luminarch Steed's damage-taken cut (3 turns, as a timed buff)."""
    fx = u.pet and u.pet.get("fx")
    if not fx or u.turns != 1:
        return
    if fx.get("cd_cut"):
        for k in u.cd:
            u.cd[k] = max(0, u.cd[k] - fx["cd_cut"])
    if fx.get("timed"):
        st = _resolve(u, fx["timed"][0]); u.buffs.append([fx["timed"][1], st]); b.add_stats(u, st)
def _ga_end(u, fx):
    """Guardian Angel ends (3 turns up, or used up by a lethal hit): restore 50% of the lost HP and grant Power Unsealed for the rest of the battle (pet text)."""
    if u.uses.get("ga_end"):
        return
    u.uses["ga_end"] = 1
    u.hp = min(u.max, u.hp + fx["guardian"][1] * (u.max - u.hp))
    b.add_stats(u, fx["guardian"][2])
def pet_fx_end(u):
    """End of the player's turn: Cabbage Dog's Sleep stack (Pava at 7), Aegiswing's Guardian Angel refill after 3 turns."""
    deb = u.__dict__.get("debuffs")
    if deb:                                       # an enemy's DEF cuts tick down at the end of its own turn
        for e in deb: e[0] -= 1
        deb[:] = [e for e in deb if e[0] > 0]
        u.defcut = sum(e[1] for e in deb)
    fx = u.pet and u.pet.get("fx")
    if not fx:
        return
    if fx.get("guardian") and u.turns == fx["guardian"][0]:
        _ga_end(u, fx)                            # Guardian Angel runs out after 3 turns
    if fx.get("sleep"):
        n = u.uses.get("sleep", 0)
        if n < fx["sleep"][2]:
            st = _resolve(u, fx["sleep"][0]); u.uses.setdefault("sleepadd", []).append(st); b.add_stats(u, st); u.uses["sleep"] = n + 1
            if n + 1 == fx["sleep"][2]:                                   # 7 stacks: all removed, Pava (cannot be dispelled) for the rest of the battle
                for t in u.uses["sleepadd"]: b.add_stats(u, t, -1)
                b.add_stats(u, _resolve(u, fx["sleep"][1]))
def pet_fx_nondmg(u):
    """A Technique that neither deals damage nor summons: Prismora's Prismatic Gleam stack (DMG taken down, up to 4); Clear Heart (once) at 4."""
    fx = u.pet and u.pet.get("fx")
    if not fx or not fx.get("gleam"):
        return
    n = u.uses.get("gleam", 0)
    if n < fx["gleam"][1]:
        b.add_stats(u, _resolve(u, fx["gleam"][0])); u.uses["gleam"] = n + 1
        if n + 1 == fx["gleam"][1]:
            u.uses["clear"] = 1                                           # Clear Heart is on: the first lethal hit leaves 1 HP, restores 20% of the lost HP, advances your action 30%
def pet_fx_lethal(u):
    """A hit took you to 0 HP or less. Guardian Angel (Aegiswing): the first lethal hit leaves 1 HP and uses it up (in-game text), else it runs out after 3 turns; either way 50% of lost HP back and Power Unsealed from then on (the
    tables only give the duration). Clear Heart (Prismora): once, leaves 1 HP, restores 20% of the lost HP and advances your action by 30%, as the text says."""
    fx = u.pet and u.pet.get("fx")
    if not fx:
        return
    if fx.get("guardian") and not u.uses.get("ga_end"):
        u.hp = 1.0                                # user (in-game text): lethal damage leaves 1 HP, then Guardian Angel is used up; it has priority over other saves
        _ga_end(u, fx)
    elif u.uses.get("clear") == 1:
        u.uses["clear"] = 2
        u.hp = 1.0 + 0.2 * (u.max - 1.0)
        u.t -= 0.3 * u.interval
def pet_fx_grow(u):
    """Hexitty's Ghostfire Growth: each stack adds 20% to its hit (up to 10 stacks); a stack is gained after each hit."""
    x = u.pet and u.pet.get("fx") and u.pet["fx"].get("xfx")
    return 1 + x["grow"][0] * min(u.uses.get("gf", 0), x["grow"][1]) if x and x.get("grow") else 1.0
def _debuff(t, turns, cut, w, mx=None):
    deb = t.__dict__.setdefault("debuffs", [])
    if mx and len(deb) >= mx:
        min(deb, key=lambda e: e[0])[0] = turns          # at the stack cap: the oldest stack is refreshed
    else:
        deb.append([turns, cut * w])
    t.defcut = sum(e[1] for e in deb)
def pet_fx_hit(u, hit, pvp, rng):
    """After the pet's damage hit: its extra effects (expected values when rng is None: chance x effect)."""
    x = u.pet and u.pet.get("fx") and u.pet["fx"].get("xfx")
    if not x:
        return
    for t in hit:
        for key in ("defdown", "quack"):
            if key not in x:
                continue
            base = x[key][-1]
            p = b.effect_chance(u, t, base)
            if rng is not None and rng.random() >= p:
                continue
            w = 1.0 if rng is not None else p
            if key == "defdown":                          # Nyxarchon / Chomusuke: DEF -x% per stack
                per, turns, mx, _ = x[key]
                _debuff(t, turns, per, w, mx)
            else:                                         # Brave Duck: Quacked = ATK and DEF down for 1 turn
                atk, dfn, _ = x[key]
                t.weak = max(t.weak, w * atk)
                _debuff(t, 1, dfn, w)
    if x.get("grow"):
        n = u.uses.get("gf", 0) + 1; u.uses["gf"] = n
        if n == x["boost"][1]:
            b.add_stats(u, _resolve(u, x["boost"][0]))    # at 4 stacks: DMG Boost for the rest of the battle (cannot be dispelled)
    if x.get("heal"):
        u.hp = min(u.max, u.hp + (u.max * x["heal"][0] + x["heal"][1]) * (1 + u.s.get("CureAddPercent", 0)) * u.heal_scale)
b.pet_fx_start, b.pet_fx_end, b.pet_fx_nondmg = pet_fx_start, pet_fx_end, pet_fx_nondmg
b.pet_fx_lethal, b.pet_fx_grow, b.pet_fx_hit = pet_fx_lethal, pet_fx_grow, pet_fx_hit
_pet0 = comp.Companions.pet
def _pet(self):
    p = _pet0(self)
    if p and p.get("on") == "damage" and p.get("xfx"):
        lvl, rank = self.cfg["pet"].get("skill_level", 38), p["rank"]
        x = dict(p["xfx"])
        if "quack" in x:                                  # Quacked (24650): ATK and DEF scale by the rank curve 3001
            q = ent_stats(self, x["quack"], p["skill"], lvl, rank)
            x["quack"] = (-q.get("AttackScale", 0), -q.get("DefenceScale", 0), 1.0)
        if "boost" in x:
            x["boost"] = (ent_stats(self, x["boost"][0], p["skill"], lvl, rank), x["boost"][1])
        if "heal" in x:
            x["heal"] = self.part(x["heal"], rank, lvl, "SkillCureByHp", "SkillFixedCure")
        p["fx"] = dict(xfx=x)
    if p and p.get("on") == "buff":
        lvl, rank = self.cfg["pet"].get("skill_level", 38), p["rank"]
        fx = {}
        if p.get("cd_cut"): fx["cd_cut"] = p["cd_cut"]
        if p.get("guardian"): fx["guardian"] = (p["guardian"][0], p["guardian"][1], buff_stats(self, p["name"], lvl))
        if p.get("timed"): fx["timed"] = (ent_stats(self, p["timed"][0], p["skill"], lvl, rank), p["timed"][1])
        if p.get("sleep"): fx["sleep"] = (ent_stats(self, p["sleep"][0], p["skill"], lvl, rank), ent_stats(self, p["sleep"][1], p["skill"], lvl, rank), p["sleep"][2])
        if p.get("gleam"): fx["gleam"] = (ent_stats(self, p["gleam"][0], p["skill"], lvl, rank), p["gleam"][1])
        p["fx"] = fx
    return p
comp.Companions.pet = _pet

# Skill flat values (heal/shield/fixed hit, Fixed* entity values) are the skill-level curve value as is: no region scale (user, PT047b). Herbote's heal = share of
# YOUR max HP + the curve's flat part at the skill level.


def run_sub(cls, st, name, level=50):
    """A pet standing in a sub slot: its stats at half share, no skill."""
    keep = dict(comp.PETS[name]); comp.PETS[name]["on"] = "none"; SHARE[0] = 0.5
    try:
        return run(cls, st, name, level=level)
    finally:
        comp.PETS[name].clear(); comp.PETS[name].update(keep); SHARE[0] = 1.0


def lineup(cls, st, base, res_main, res_sub, nsub, level=50, rank=lambda n: None):
    """Exact fight run of the best lineup with nsub sub slots: subs picked by sub score, main tried over every pet."""
    best = None
    names = list(res_main)
    for m in names:
        subs = [n for n in sorted(names, key=lambda n: -res_sub[n][2]) if n != m][:nsub]
        SUBS[:] = [(n, level) for n in subs]
        try:
            sc = delta(cls, base, run_best(cls, st, base, m, level=level, rank=rank(m)))
        finally:
            SUBS[:] = []
        if best is None or sc[2] > best["score"]:
            best = dict(main=m, subs=subs, fast=sc[0], long=sc[1], score=sc[2])
    return best


def invest(cls, st, base):
    """Value of each investment step for this class: level, skill rank, slot share."""
    out = {}
    out["level"] = {p: {L: delta(cls, base, run(cls, st, p, level=L))[2] for L in (30, 40, 50, 60)}
                    for p in ("Kels", "Terragon", "Hexitty", "Nyxarchon")}
    ladders = {"Kels": range(3, 10), "Zeioletus": range(3, 10), "Terragon": range(3, 10),
               "Nyxarchon": range(6, 13), "Hexitty": range(6, 13)}
    out["rank"] = {p: {r: delta(cls, base, run(cls, st, p, rank=r))[2] for r in rs} for p, rs in ladders.items()}
    out["share"] = {}
    for q, p in (("Purple", "Boaro"), ("Orange", "Armopi"), ("Gold", "Aegiswing")):    # stats-only pets of each quality
        out["share"][q] = {}
        for sh in (1.0, .5, .2):
            SHARE[0] = sh
            out["share"][q][sh] = {L: delta(cls, base, run(cls, st, p, level=L))[2] for L in (30, 50)}
        SHARE[0] = 1.0
    # Potential (PT033): slot share += PropValue/10000 per level (cumulative: level L = L * step). Stats-only pets of each quality,
    # main (1.0) and sub (0.5) slot, at pet level 50. Shard cost per level from TbPetPotentialInfo.
    out["potential"] = {}
    for q, p, tq in (("Purple", "Boaro", "Purple"), ("Orange", "Armopi", "Orange"), ("Gold", "Aegiswing", "Gold")):
        rows = {L: (c, v) for qq, L, c, v in b.q("select Quality,Level,SkillPieceCost,PropValue from TbPetPotentialInfo") if qq == tq}
        out["potential"][q] = {"cost": {L: rows[L][0] for L in sorted(rows)}, "value": {L: rows[L][1] for L in sorted(rows)}, "score": {}}
        for slot in (1.0, .5):
            out["potential"][q]["score"][slot] = {}
            for L in (0, 5, 10, 20, 30, 40):
                SHARE[0] = slot + (rows[L][1] / 10000 if L else 0)
                out["potential"][q]["score"][slot][L] = delta(cls, base, run(cls, st, p, level=50))[2]
            SHARE[0] = 1.0
    out["aptitude_type"] = aptitude(cls, st, base)
    out["aptitude"] = out["aptitude_type"]["Tank"]          # the older planner code reads this
    out["apt_plan"] = plan(cls, st, base)
    return out


# ---- Aptitude tree (PT034): pages 1-2 (the pages open at Elite I; page 3 needs Expert I), ability class by pet, node unlock = all previous nodes at level 10.
PCT = {"AttackPercent": "SystemAttackPercent"}
SYS = {"SystemAttackPercent": "Attack", "SystemDefencePercent": "Defence", "SystemMaxHpPercent": "MaxHp", "SystemSpeedPercent": "Speed"}
_LP = {}
def level_props(pid, lv):
    if not _LP:
        want = {str(r[0]) for r in b.q("select distinct PropId from TbPetAbilityPropInfo")}
        with open(os.path.join(ROOT, "data", "level_props.csv"), encoding="utf-8") as f:
            next(f)
            for line in f:
                cid, l, prop, raw, _ = line.rstrip("\n").split(",")
                if cid in want:
                    _LP.setdefault((int(cid), int(l)), {})[prop] = b.scaled(prop, int(raw))
    return _LP.get((pid, lv), {})

def tree(abil, pages=(1, 2)):
    """Nodes of the first pages: {node: dict(prev=[...], levels=[(cost_blue_eq, flat, sys)] for levels 1..10)}."""
    nodes = {n: dict(next=json.loads(nx) if nx else [], page=pg, up=up) for n, nx, pg, up in
             b.q("select NodeId,NextNodes,PageCode,UnlockPage from TbPetAbilityInfo where ClassId=?", abil) if pg in pages}
    for n, d in nodes.items():
        d["prev"] = []
    for n, d in nodes.items():
        for m in d["next"]:
            if m in nodes: nodes[m]["prev"].append(n)
    # page 2 opens when the page-1 node with UnlockPage=2 is at level 10: model it as a prerequisite of every page 2 root
    opener = {d["up"]: n for n, d in nodes.items() if d["up"]}
    for n, d in nodes.items():
        if d["page"] == 2 and not d["prev"] and 2 in opener: d["prev"].append(opener[2])
    sf = {1: 0, 2: 1000, 3: 2000}
    for n, d in nodes.items():
        d["levels"] = []
        for lv, pid, sfid, cost in b.q("select NodeLevel,PropId,PropScaleFactorId,CostItemList from TbPetAbilityPropInfo where ClassId=? and NodeId=? order by NodeLevel", abil, n):
            cl = json.loads(cost); c = sum(cl[i + 1] * (4 ** (cl[i] % 10)) for i in range(0, len(cl), 2))
            props = {k: v * (1 + sf[sfid] / 10000) for k, v in level_props(pid, lv).items()}
            d["levels"].append((c, {k: v for k, v in props.items() if k not in SYS}, {SYS[k]: v for k, v in props.items() if k in SYS}))
    return nodes

def path(nodes, ref):
    """Greedy order of levels by proxy gain per cost (gain scaled by the player's stats); returns [(cumulative cost, flat, pct)]."""
    lv = {n: 0 for n in nodes}
    acc_f, acc_p, cost, out = {}, {}, 0.0, [(0.0, {}, {}, None)]
    def gain(f, p):
        return sum(f.get(k, 0) / ref[k] for k in ref) + sum(p.get(k, 0) * 0.1 for k in ref)
    while True:
        open_ = [n for n, d in nodes.items() if lv[n] < len(d["levels"]) and all(lv[m] >= len(nodes[m]["levels"]) for m in d["prev"])]
        if not open_: break
        # unit = finish the node; pick the best ratio, then buy its levels in order
        def unit(n):
            c = g = 0
            for l in range(lv[n], len(nodes[n]["levels"])):
                c += nodes[n]["levels"][l][0]; g = gain(nodes[n]["levels"][l][1], nodes[n]["levels"][l][2])
            return g / max(c, 1e-9)
        n = max(open_, key=unit)
        while lv[n] < len(nodes[n]["levels"]):
            c, f, p = nodes[n]["levels"][lv[n]]
            prevf, prevp = (nodes[n]["levels"][lv[n] - 1][1:] if lv[n] else ({}, {}))
            for k, v in f.items(): acc_f[k] = acc_f.get(k, 0) + v - prevf.get(k, 0)
            for k, v in p.items(): acc_p[k] = acc_p.get(k, 0) + v - prevp.get(k, 0)
            lv[n] += 1; cost += c
            out.append((cost, dict(acc_f), dict(acc_p), (n, lv[n])))
    return out

BUDGETS = (0, 250, 500, 1000, 1500, 2000, 3000)
# stats-only stand-ins per (pet type, quality): ability class = TbPetInfo.AbilityId (the three trees differ by type, scale by quality: x1.0 / 1.1 / 1.2)
REP = {"Attacker": (("Purple", "Falko"), ("Orange", "Zeioletus"), ("Gold", "Nyxarchon")),
       "Tank": (("Purple", "Boaro"), ("Orange", "Armopi"), ("Gold", "Aegiswing")),
       "Assistance": (("Purple", "Mandragora"), ("Orange", "Sylvaerie"), ("Gold", "Pandarial"))}
def stats_only(cls, st, pet, slot, pv=0.0, level=50):
    keep = dict(comp.PETS[pet]); comp.PETS[pet]["on"] = "none"; SHARE[0] = slot + pv
    try: return run(cls, st, pet, level=level)
    finally: comp.PETS[pet].clear(); comp.PETS[pet].update(keep); SHARE[0] = 1.0
def aptitude(cls, st, base, level=50):
    """Score by aptitude spend (blue-wool-equivalents; 4 blue = 1 purple = 1 orange step) for stats-only pets of each type and quality, main and sub slot, at potential 0, 20, 40.
    Returns {type: {quality: {total, score}}}."""
    ref = {k: st[k] for k in ("MaxHp", "Attack", "Defence", "Speed")}
    res = {}
    for typ, reps in REP.items():
        for q, pet in reps:
            abil = b.q("select AbilityId from TbPetInfo where ClassId=?", comp.PETS[pet]["id"])[0][0]
            pth = path(tree(abil), ref)
            r = res.setdefault(typ, {})[q] = dict(total=round(pth[-1][0]), score={})
            for slot in (1.0, .5):
                for pot in (0, 20, 40):
                    row = {}
                    pv = {"Purple": 100, "Orange": 140, "Gold": 300}[q] * pot / 10000
                    for B in BUDGETS + (round(pth[-1][0]),):
                        pick = [x for x in pth if x[0] <= B][-1]
                        APT[0] = (pick[1], pick[2])
                        try: row[B] = delta(cls, base, stats_only(cls, st, pet, slot, pv, level))[2]
                        finally: APT[0] = None
                    r["score"].setdefault(str(slot), {})[str(pot)] = row
    return res

def plan(cls, st, base):
    """Order of nodes to finish (greedy by gain per cost for this class's stats) with the score of a stats-only main-slot pet after each: {type: {quality: [[node, from, to, cum cost, score]]}}."""
    ref = {k: st[k] for k in ("MaxHp", "Attack", "Defence", "Speed")}
    res = {}
    for typ, reps in REP.items():
        for q, pet in reps:
            abil = b.q("select AbilityId from TbPetInfo where ClassId=?", comp.PETS[pet]["id"])[0][0]
            pth = path(tree(abil), ref); steps = []; i = 1
            while i < len(pth):
                n = pth[i][3][0]; j = i
                while j + 1 < len(pth) and pth[j + 1][3][0] == n: j += 1
                APT[0] = (pth[j][1], pth[j][2])
                try: sc = delta(cls, base, stats_only(cls, st, pet, 1.0))[2]
                finally: APT[0] = None
                steps.append([n, pth[i][3][1] - 1, pth[j][3][1], round(pth[j][0]), sc]); i = j + 1
            res.setdefault(typ, {})[q] = steps
    return res

def node_info():
    """Node facts per type and quality tree (same for every class): {ability: {node: [stat, page, [prev nodes]]}} and the material item of each."""
    out, mat = {}, {}
    for abil in range(1, 10):
        nd = tree(abil)
        shows = {n: json.loads(sp).get("Prop", "") for n, sp in b.q("select NodeId,NodeShowParamsObj from TbPetAbilityInfo where ClassId=?", abil)}
        out[abil] = {n: [shows.get(n, ""), d["page"], d["prev"]] for n, d in nd.items()}
        mat[abil] = sorted({json.loads(c)[0] for (c,) in b.q("select CostItemList from TbPetAbilityPropInfo where ClassId=? and NodeId in (%s)" % ",".join(str(n) for n in nd), abil)})
    return out, mat



FIRST = {"Blue": 1, "Purple": 3, "Orange": 6, "Gold": 10, "Red": 16, "Rainbow": 24}      # first rank of each skill colour (TbSkillRankInfo)
COLS = list(FIRST)
def own_col(pet):
    return b.q("select quality from items where id=?", comp.PETS[pet]["skill"])[0][0]

def region_invest(cls, st, base, level):
    """What the planner needs per island: slot worth, Potential and aptitude scores for stats-only Fantomon at the island's level cap."""
    out = {"share_cap": {}, "potential": {}, "aptitude_type": aptitude(cls, st, base, level)}
    for q, p in (("Purple", "Boaro"), ("Orange", "Armopi"), ("Gold", "Aegiswing")):
        rows = {L: (c, v) for qq, L, c, v in b.q("select Quality,Level,SkillPieceCost,PropValue from TbPetPotentialInfo") if qq == q}
        out["share_cap"][q] = {str(sh): delta(cls, base, stats_only(cls, st, p, sh, 0.0, level))[2] for sh in (1.0, .5, .2)}
        out["potential"][q] = {"cost": {L: rows[L][0] for L in sorted(rows)}, "value": {L: rows[L][1] for L in sorted(rows)}, "score": {}}
        for slot in (1.0, .5):
            out["potential"][q]["score"][slot] = {L: delta(cls, base, stats_only(cls, st, p, slot, rows[L][1] / 10000 if L else 0, level))[2] for L in (0, 5, 10, 20, 30, 40)}
    return out


# ---- skill modifiers shown on the page (PT049): what the skill actually does at the region's skill level and a colour -------------------------------------
LABEL = {"StatusDmgAddPer": "DMG dealt", "FixedStatusDmgAdd": "DMG dealt", "StatusDmgReducePer": "DMG taken", "FixedStatusDmgReduce": "DMG taken", "BlockPercent": "Block rate",
         "BlockPercentValue": "Block rating", "CritRatePercent": "Crit rate", "CritRatePercentValue": "Crit rating", "BlockAvoidPercent": "Accuracy", "BlockAvoidPercentValue": "Accuracy rating",
         "AttackScale": "ATK", "DefenceScale": "DEF", "FixedAttack": "ATK", "FixedDefence": "DEF", "SpeedScale": "SPD", "FixedSpeed": "SPD"}
def fmt_stats(d, minus=()):
    """{stat: value} as 'DMG dealt +10.0% +209, Crit rate +15%'."""
    grp = {}
    for k, v in d.items():
        lab = LABEL.get(k, k); neg = k in ("StatusDmgReducePer", "FixedStatusDmgReduce")
        pct = k.endswith(("Per", "Percent", "Scale"))
        txt = ("%+.1f%%" % (v * 100 * (-1 if neg else 1))) if pct else ("%+d" % round(v * (-1 if neg else 1)))
        grp.setdefault(lab, []).append(txt.replace(".0%", "%"))
    return ", ".join("%s %s" % (k, " ".join(v)) for k, v in grp.items())
def mods_for(name, level, rank):
    cfg = comp.none_config(); cfg["pet"] = {"name": name, "level": level, "skill_rank": rank, "skill_level": SKL[0]}
    b.use_companions(cfg)
    p = b.COMP.pet(); out = []
    pc = lambda f: ("%.1f" % (f * 100)).rstrip("0").rstrip(".")
    if p["on"] == "damage":
        out.append(["Hit", "%s%% ATK + %d" % (pc(p["hit"][0]), round(p["hit"][1]))])
        if "weaken" in p: out.append(["ATK cut", "%s%% base chance: target ATK -%s%% for 1 turn" % (pc(p["weaken"][0]), pc(p["weaken"][1]))])
        x = (p.get("fx") or {}).get("xfx", {})
        if "defdown" in x:
            per, turns, mx, base = x["defdown"]; out.append(["DEF cut", "%s%% base chance: target DEF -%s%%%s for %d turn%s" % (pc(base), pc(per), " per stack (max %d)" % mx if mx > 1 else "", turns, "s" if turns > 1 else "")])
        if "quack" in x: out.append(["Quacked", "100%% base chance: target ATK -%s%% and DEF -%s%% for 1 turn" % (pc(x["quack"][0]), pc(x["quack"][1]))])
        if "grow" in x:
            out.append(["Ghostfire Growth", "+%s%% hit damage per stack, up to %d (1 stack per turn)" % (pc(x["grow"][0]), x["grow"][1])])
            out.append(["At %d stacks" % x["boost"][1], "DMG Boost for the fight: " + fmt_stats(x["boost"][0])])
        if "heal" in x: out.append(["Heal", "%s%% max HP + %d to you each trigger" % (pc(x["heal"][0]), round(x["heal"][1]))])
    elif p["on"] in ("ally", "low_hp"):
        out.append(["Heal", "%s%% max HP + %d" % (pc(p["heal"][0]), round(p["heal"][1]))] )
    elif p["on"] == "hurt":
        fr, fl = p["amount"][0]
        out.append(["Shield", "%s%% DEF + %d each time you lose %s%% max HP, up to %d times" % (pc(fr), round(fl), pc(p["step"]), p["max"])])
    elif p.get("buff") and p["skill"] == 16005:
        out.append(["Each turn", "ATK +%s%% +%d, SPD +%s%% +%d" % (pc(p["buff"]["Attack"][0]), round(p["buff"]["Attack"][1]), pc(p["buff"]["Speed"][0]), round(p["buff"]["Speed"][1]))])
    elif p.get("buff") and p["skill"] == 16007:
        out.append(["Each turn", "DEF +%s%% +%d (stacks), then a shield of %s%% DEF + %d" % (pc(p["buff"]["Defence"][0]), round(p["buff"]["Defence"][1]), pc(p["shield_amount"][0]), round(p["shield_amount"][1]))])
    elif p["on"] == "buff":
        fx = p.get("fx") or {}; r = p["rank"]
        if p.get("entity") and not p.get("guardian"):
            out.append([{"Pandarial": "DMG Boost (whole fight)", "Luminarch Steed": "Block (whole fight)"}.get(name, "Buff"), fmt_stats(ent_stats(b.COMP, p["entity"], p["skill"], SKL[0], r))])
        if fx.get("cd_cut"): out.append(["Cooldowns", "every Technique cooldown -%d turn at the start" % fx["cd_cut"]])
        if fx.get("timed"): out.append(["First %d turns" % fx["timed"][1], fmt_stats(fx["timed"][0])])
        if fx.get("guardian"):
            out.append(["Guardian Angel", "a lethal hit leaves 1 HP once; it ends after %d turns or when used up, then heals %d%% of lost HP" % (fx["guardian"][0], round(fx["guardian"][1] * 100))])
            out.append(["Power Unsealed", fmt_stats(fx["guardian"][2]) + " (from then on)"])
        if fx.get("sleep"):
            out.append(["Sleep (each turn, to %d)" % fx["sleep"][2], fmt_stats(fx["sleep"][0]) + " per stack"])
            out.append(["Pava (at %d stacks, permanent)" % fx["sleep"][2], fmt_stats(fx["sleep"][1])])
        if fx.get("gleam"):
            out.append(["Prismatic Gleam (non-damaging cast, to %d)" % fx["gleam"][1], fmt_stats(fx["gleam"][0]) + " per stack"])
            out.append(["Clear Heart (once)", "a lethal hit leaves 1 HP, restores 20% of lost HP, advances your action 30%"])
    return out
MODS = {}

GROWTH = [1.0]
CORE = ("Attack", "Defence", "MaxHp", "Speed")
def sheet_at(st, subrank):
    """The player's sheet at a region (PT047c): Attack, Defence, Max HP and Speed grow by the player's OWN base curve (curve 1 at the level cap + curve 50 at the last rank,
    table-verified) relative to the Elite I level 45 sheet. Assumed: gear keeps pace with the level. Rating stats stay (their rate formula is fixed at level 45 in the sim)."""
    ensure([1, 50])
    lvl = b.q("select max(PlayerLevel) from TbSystemLevelLimitInfo where SubRank=?", subrank)[0][0]
    def base(l, r):
        d = dict(b.curve(1, l)); b.add(d, b.curve(50, b.SUBRANKS.index(r))); return d
    ref, now = base(b.LEVEL, b.SUBRANK), base(lvl, subrank)
    GROWTH[0] = now["BaseMaxHp"] / ref["BaseMaxHp"]
    out = dict(st)
    for k in CORE:
        out[k] = st[k] * now["Base" + k] / ref["Base" + k]
    return out

def region_model():
    """Tier numbers per island (the island's own bosses, pets at the level cap of its last rank, stats scaled like the relic page) and per skill colour."""
    out = {}
    sc_all = tp.scales()
    pets = list(comp.PETS)
    for isl in range(len(tp.ISLANDS)):
        bs = tp.bosses(isl); SCN[0] = list(bs.values()); SCN_IDS[0] = list(bs); GS[0] = 1.0        # no region scale on pets or skills (PT047c): YOUR sheet grows instead, see sheet_at
        level, skcap = b.q("select max(PetLevel), max(SkillLevel) from TbSystemLevelLimitInfo where SubRank=?", tp.ISLANDS[isl][2][2])[0]
        region_curves(tp.ISLANDS[isl][2][2])       # flat skill values and status entities from the region's own sub-rank tables, skill level up to the cap (PT047c)
        lines = list(tp.lines_at(isl)) + (["Fashi", "Zhanshi"] if isl == 1 else [])
        SKL[0] = skcap
        MODS[str(isl)] = {}
        for p in pets:
            oc = own_col(p)
            if comp.PETS[p].get("on") != "none":
                MODS[str(isl)][p] = {c: mods_for(p, level, None if c == oc else FIRST[c]) for c in COLS if FIRST[c] >= FIRST[oc]}
        for cls in lines:
            st, _ = b.character(cls)
            st = sheet_at(st, tp.ISLANDS[isl][2][2])
            SKL[0] = skcap         # pet level = pet skill level (user); the skill table ends at level 100
            base = run(cls, st, None)
            res, sub = {}, {}
            for p in pets:
                oc = own_col(p); cols = [c for c in COLS if FIRST[c] >= FIRST[oc]] if comp.PETS[p].get("on") != "none" else [oc]
                res[p] = {c: delta(cls, base, run_best(cls, st, base, p, level=level, rank=None if c == oc else FIRST[c])) for c in cols}
                sub[p] = delta(cls, base, run_sub(cls, st, p, level=level))
            res_lv = {}                          # skill level is always the region cap (user): no other levels
            SKL[0] = skcap
            lu = {}
            for ci in range(6):                      # 0 = every pet as obtained, 1..5 = at least Epic, Legendary, Mythic, Divine, Chroma colour
                c = ["own", "Purple", "Orange", "Gold", "Red", "Rainbow"][ci]
                rk = lambda n, c=c: (None if c == "own" or FIRST[c] <= FIRST[own_col(n)] else FIRST[c])
                flat = {p: res[p][own_col(p)] if c == "own" else (res[p].get(c) or res[p][own_col(p)]) for p in pets}
                lu[ci] = {n: lineup(cls, st, base, flat, sub, n, level=level, rank=rk) for n in (0, 1, 2, 3)}
            out.setdefault(str(isl), {})[cls] = dict(base=[[round(k), round(d)] for k, d in base], res=res, res_lv=res_lv, skill_level=skcap, sub=sub, lineup=lu, level=level, g=round(GROWTH[0], 3), invest=region_invest(cls, st, base, level))
            print("region", isl + 1, cls, file=sys.stderr, flush=True)
        SCN[0] = None; SCN_IDS[0] = None; GS[0] = 1.0; SKL[0] = 38; region_curves(None)
    return out

def main():
    names = {c: b.CLASSES[c] for c in CLASSES}
    pets = [n for n in comp.PETS]
    out = dict(classes=names, bosses=BOSSES, pets=pets, level=50)
    for cls in CLASSES:
        st, _ = b.character(cls)
        base = run(cls, st, None)
        res = {}
        for p in pets:
            res[p] = delta(cls, base, run(cls, st, p))
        # investment steps (class-specific): pet level 30 -> 40 -> 50, skill rank first/next colour step
        sub = {p: delta(cls, base, run_sub(cls, st, p)) for p in pets}
        lu = {n: lineup(cls, st, base, res, sub, n) for n in (0, 1, 2, 3)}
        out.setdefault("by_class", {})[cls] = dict(base=[[round(k), round(d)] for k, d in base], res=res, sub=sub, lineup=lu,
                                                   invest=invest(cls, st, base))
        print(cls, "done", file=sys.stderr)
    out["curve"] = {q: {L: {k: round(v) for k, v in b.curve(cid, L).items() if k in ("MaxHp", "Attack", "Defence", "Speed")}
                        for L in range(10, 251, 10)} for q, cid in (("Epic", 5080), ("Legendary", 5081), ("Mythic", 5082))}
    # Skill rank shard cost is CUMULATIVE per colour (SkillRankInfoParser.GetRankUpPetPiece = Cost[next] - Cost[orig]); Potential level L unlocks when
    # shards spent that way reach TbPetPotentialInfo.SkillPieceCost (PT034).
    cost = {r: c for r, c in b.q("select Rank,CostPetPiece from TbSkillRankInfo")}
    first = {"Blue": 1, "Purple": 3, "Orange": 6, "Gold": 10, "Red": 16, "Rainbow": 24}
    orig = {"Epic": "Blue", "Legendary": "Purple", "Mythic": "Orange"}          # a Fantomon's assist skill starts one colour below the Fantomon (item qualities of skills 16000+)
    out["skill"] = {q: {c: cost[first[c]] - cost[first[orig[q]]] for c in first if first[c] >= first[orig[q]]} for q in orig}
    out["apt_nodes"], out["apt_material"] = node_info()
    out["by_region"] = region_model()
    out["mods"] = MODS
    json.dump(out, open(os.path.join(ROOT, "data", "pet_model.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
