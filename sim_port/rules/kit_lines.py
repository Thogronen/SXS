r"""Charms and Techniques of the Duelist, Sage and Sorcerer lines, written as events, conditions and actions (see kit.py for where numbers come from).

    CHARM[id](C) -> list of kit ops          TECH[id](C, row) -> list of kit ops, may change the row

ops: on    {ev, el?, single?, crit?, need?, no?, p, er?, every?, lim?, unit?, r?, do: [actions]}     something happens -> actions
     mod   {single?, el?, above?, near?, orbs?, need?, types?, add, flat}                              more damage of own Techniques while a condition holds
     red   {over?, need?, add, flat}                                                                   less damage taken while a condition holds
C carries rank and curves. When something fires is the decoded component or, for scripted statuses, the item text (src desc); every factor is TbEntityProp.
"""
import json
import mechanics as MC, graph as g, layout as LY, desc as DS
P = MC.P

class C:
    """readers bound to one rank"""
    def __init__(s, sid, rank, curves): s.id, s.rank, s.cv = sid, rank, curves
    def t(s, v): return P(v, "desc", "item_%d text" % s.id)
    def f(s, ent, prop, src="db"):
        return P(MC.scaled(MC.prop_row(ent), prop, s.rank, s.cv), "assumed" if "Fixed" in prop else src, "TbEntityProp(%d).%s x rank curve%s" % (ent, prop, " x level-1801 value" if "Fixed" in prop else ""))
    def hit(s, ent, el=None):
        import kit
        h = kit.hit_of(ent)
        if el: h["el"] = P(el, "desc", "item_%d text" % s.id)
        return h
    def heal(s, ent):
        pr = MC.prop_row(ent)
        return dict(by_hp=P(pr["f"].get("SkillCureByHp", 0), "db", "TbEntityProp(%d).SkillCureByHp" % ent), fixed=P(pr["f"].get("SkillFixedCure", 0), "assumed", "TbEntityProp(%d).SkillFixedCure x level-1801 value" % ent), rank_curve=pr["rank_curve"])
    def buff(s, st, me=True, p=1.0, er=False, **kw):
        b = MC.prop_buff(st, s.rank, s.cv, me, s.id, dict(BasePercent=p, AffectedByProp=er))
        for k, v in kw.items():
            if k in ("rounds", "max_stacks", "add"): b[k] = s.t(v)
            else: b[k] = v
        return b
    def mark(s, st, me=False, **kw):
        """a status that only counts (its props are used elsewhere)"""
        b = s.buff(st, me, **kw); b["mods"], b["unmodelled"] = [], []
        return b
    def dmg(s, st): return dict(add=s.f(st, "StatusDmgAddPer"), flat=s.f(st, "FixedStatusDmgAdd"))
    def less(s, st): return dict(add=s.f(st, "StatusDmgReducePer"), flat=s.f(st, "FixedStatusDmgReduce"))

def on(ev, *do, p=1.0, **kw): return dict(op="on", ev=ev, p=p if isinstance(p, dict) else P(p, "desc"), do=list(do), **kw)
def me(b, n=1): return dict(k="buff", who="self", n=n, buff=b)
def foe(b, n=1): return dict(k="buff", who="foe", n=n, buff=b)
def near(b, r): return dict(k="buff", who="near", r=r, n=1, buff=b)
def hit(h, **kw): return dict(k="hit", hit=h, **kw)
def dot(st, h, rounds=3, **kw): return dict(k="dot", id=st, hit=h, n=rounds, **kw)          # Erosion: a second one of the same kind adds its turns
def merge(a, b): a["mods"] = a["mods"] + b["mods"]; a["unmodelled"] = a["unmodelled"] + b["unmodelled"]; return a
def own_status(pid): return json.loads(g.q("select PassiveStatusIdList from TbSkillInfo where ClassId=?", pid)[0][0])
def with_prop(pid, prop):
    """the status of a Charm (or one it refers to) that carries a property"""
    todo, seen = own_status(pid), set()
    while todo:
        e = todo.pop(0)
        if e in seen or e not in g.ENT: continue
        seen.add(e); pr = MC.prop_row(e)
        if pr and prop in pr["f"]: return e
        todo += sorted(g.refs(e))
    raise KeyError((pid, prop))
own_reduction = lambda pid: with_prop(pid, "StatusDmgReducePer")
own_dmg = lambda pid: with_prop(pid, "StatusDmgAddPer")
def stack(who, b, at, *do, **kw): return dict(k="stack", who=who, buff=b, at=at, do=list(do), **kw)

CHARM = {
    # ---- Duelist line
    10594: lambda c: [dict(op="mod", lost=dict(unit=c.t(.15), max=5), **c.dmg(25095))],
    10656: lambda c: overdrive(c),
    10564: lambda c: [on("cast", me(c.buff(24221)), every=4)],
    10519: lambda c: [on("hit", dict(k="heal", heal=c.heal(10960)), crit=True)],
    10545: lambda c: [dict(op="mod", single=True, **c.dmg(24471)), on("kill", dict(k="over", frac=c.t(.6), r=2))],
    10574: lambda c: [on("hit", stack("foe", c.mark(24316), 10, hit(c.hit(11810))))],
    10543: lambda c: [on("hit", hit(c.hit(11150), r=1), crit=True)],
    10568: lambda c: [dict(op="ignore_def", frac=c.f(25081, "StatusIgnoreDefence"), fixed=c.f(25081, "FixedStatusIgnoreDefence"), per=c.t(.1), max=c.t(3))],
    10595: lambda c: [on("hit", dict(k="orb", n=1, hit=c.hit(12030)), p=c.t(.4))],
    10609: lambda c: [dict(op="mod", near=dict(r=2, max=3), **c.dmg(24394)), dict(op="red", over=dict(r=2, n=3), **c.less(24393))],
    10618: lambda c: [dict(op="orb_boost", add=c.f(25141, "StatusDmgAddPer"), flat=c.f(25141, "FixedStatusDmgAdd"), p=c.t(.7), lim=4)],
    10620: lambda c: [dict(op="mod", above=c.t(.7), **c.dmg(25036))],
    10621: lambda c: [on("lost", me(c.buff(24437)), unit=c.t(.1), reset=True)],
    10622: lambda c: [on("moved", hit(c.hit(12430), at="me", r=1))],
    10623: lambda c: [on("cast_pre", stack("self", c.buff(24438), 6, me(c.buff(24439))), no=24439)],
    10653: lambda c: [on("hit", me(c.buff(24064, rounds=1)), el="None", p=c.t(.8))],
    10654: lambda c: [dict(op="mod", orbs=10, **c.dmg(24065))],
    10655: lambda c: [dict(op="mod", single=True, types=dict(per=c.t(.1), max=5), **c.dmg(25271))],
    10670: lambda c: [on("tend", dict(k="cd", n=1), p=c.t(.4))],
    10671: lambda c: [on("tstart", me(c.buff(24168), 2)), on("cast_hit", dict(k="unstack", id=24168, n=1))],
    10674: lambda c: [on("moved", near(c.buff(24146, False), 1))],
    10675: lambda c: [on("tstart", dict(k="zeal", n=4, add=c.f(24147, "StatusDmgVulnerablePer"), flat=c.f(24147, "FixedstatusDmgVulnerable")))],
    10700: lambda c: [on("hit", dict(k="orb", n=3, hit=c.hit(14000)), el="Wind", p=c.t(.5))],
    10701: lambda c: [dict(op="orb_echo", r=4)],
    10702: lambda c: [dict(op="crown", every=c.t(7), buff=c.mark(24727, True, rounds=4)), dict(op="mod", el="Dark", need=24727, **c.dmg(24727))],
    10703: lambda c: [on("hit", stack("foe", c.mark(24722), 2, hit(c.hit(14020), r=1, sq=True)), el="Dark", p=c.t(.7))],
    10704: lambda c: [on("hit", stack("foe", c.mark(24723), 20, hit(c.hit(14030), mul=True), p=c.t(.15)), el="None")],
    10705: lambda c: [dict(op="red", need=24059, **c.less(24724))],
    10673: lambda c: [on("tend", dict(k="heal", heal=c.heal(13115)), me(c.mark(24059, True, rounds=3)), no=24059)],          # Stealth 2 turns, counted from the next one on
    10518: lambda c: [dict(op="lethal_buff", buff=c.buff(24082))],
    # ---- Sage line
    10565: lambda c: [on("hit", dot(24222, c.hit(11360)), el="Dark", p=c.t(.4), er=True)],
    10585: lambda c: [on("eroded", dot(24472, c.hit(12540), quiet=True), p=c.t(.6))],
    10643: lambda c: [on("debuffed", dot(24045, c.hit(13000)), p=c.t(.5), er=True)],
    10644: lambda c: [dict(op="red", **c.less(own_reduction(10644))), on("tend", dict(k="tick", r=5))],
    10666: lambda c: [dict(op="dot_boost", **c.dmg(own_dmg(10666))), on("hit", dict(k="tick", r=0), el="Dark")],
    10667: lambda c: [on("debuffed", hit(c.hit(13360)), p=c.t(.5))],
    10683: lambda c: [on("debuffed", me(c.buff(24684))), on("ailed", me(c.buff(24684)))],
    10630: lambda c: [on("kill", hit(c.hit(12450), r=1))],
    10631: lambda c: [on("tstart", near(c.buff(24428, False), 5), near(c.buff(24429, False, .5, True), 5))],
    10645: lambda c: [on("cast", me(merge(c.buff(24046), c.buff(24047, max_stacks=1))), el="Dark", every=8, no=24046)],
    10610: lambda c: [on("tstart", me(c.buff(24395, rounds=2)))],
    10570: lambda c: [on("tech_heal", dict(k="heal", heal=c.heal(11430)), p=c.t(.3))],
    10642: lambda c: [on("tech_heal", me(c.buff(24044, rounds=2)))],
    10601: lambda c: [on("tech_heal", dict(k="over_shield", id=24174, n=2))],
    10682: lambda c: [on("evernight", dict(k="heal", heal=c.heal(13680)), lim=30)],
    10684: lambda c: [dict(op="per_heal", max=3, buff=c.buff(24685))],
    10668: lambda c: [dict(op="potion_buff", buff=c.buff(24633, max_stacks=5))],
    10669: lambda c: [dict(op="guard", turn=3, frac=c.t(.5), unit=3933)],
    10600: lambda c: [on("unit_end", dict(k="heal", heal=c.heal(12050)))],
    # one of three buffs until the next turn: each drawn on its own with a third of a chance (same expectation)
    10611: lambda c: [on("tstart", me(c.buff(st, p=1 / 3, rounds=-1, until_start=True))) for st in (24396, 24398, 24399)],
    10633: lambda c: [on("hurt", dot(24486, c.hit(12650)), p=c.t(.5), er=True)],
    # Charms for summons
    10527: lambda c: [dict(op="sum", mods=c.buff(24070)["mods"])],
    10603: lambda c: [dict(op="sum", mods=c.buff(24072)["mods"], life=-2)],
    10640: lambda c: [dict(op="sum", mods=c.buff(24042)["mods"]), on("tstart", dict(k="adv_unit", r=5, frac=c.t(.3)))],
    10584: lambda c: [dict(op="sum", mods=c.buff(24071)["mods"], cost=c.t(.02))],
    10687: lambda c: [dict(op="sum", mods=c.buff(24688)["mods"], first=c.buff(24689)["mods"])],
    10665: lambda c: [dict(op="sum", mods=[], first=c.buff(24206)["mods"])],
    10591: lambda c: [dict(op="with_unit", buff=c.buff(24133))],
    10530: lambda c: [on("unit_end", hit(c.hit(11020), r=2))],
    10641: lambda c: [on("unit_turn", hit(c.hit(12990), r=1, sq=True))],
    10686: lambda c: [on("unit_kill", dict(k="spawn", unit=3936, n=5))],
    10664: lambda c: [on("unit_gone", dict(k="unit_shield", n=2, by_hp=c.f(24205, "ShieldByTargetHp"), fixed=c.f(24205, "SkillFixedShield"), red=c.f(24204, "StatusDmgReducePer")))],
}
def overdrive(c):
    """Hellblood Frenzy: Overdrive for turns 1-3 (status 24067), then Exhausted for turns 4-6 (status 24068: 100% more damage taken)"""
    over = c.mark(24067, True, rounds=3); over["mods"] = [dict(prop="StatusDmgAddPer", val=c.f(24067, "StatusDmgAddPer")), dict(prop="DmgAdd", val=c.f(24067, "FixedStatusDmgAdd"))]
    worn = c.mark(24068, True, rounds=3); worn["mods"] = [dict(prop="StatusDmgVulnerablePer", val=c.f(24068, "StatusDmgVulnerablePer"))]
    return [dict(op="turn_buff", first=1, count=1, buff=over), dict(op="turn_buff", first=4, count=1, buff=worn)]
CHARM[10599] = lambda c: [on("cast", me(rating(c.buff(24386, rounds=2, max_stacks=8))), el="Fire")]
TECH = {}
def tech(*ids):
    def w(f):
        for i in ids: TECH[i] = f
        return f
    return w

def st_of(row):
    import kit
    return [s["StatusId"] for s in kit.hit_statuses(row["entity"])]
# ---- Duelist line
@tech(10042)
def _(c, row): return [dict(op="next_vul", add=c.f(24052, "StatusDmgVulnerablePer"))]
@tech(10061)
def _(c, row): return [dict(op="aura", hit=c.hit(10860), buff=c.mark(24210, True))]
@tech(10063)
def _(c, row): row["buffs"] = [c.buff(24227, next_cast=True)]; return []
@tech(10068)
def _(c, row):
    i = st_of(row)[0]; row["buffs"] = [c.mark(i, True, rounds=3)]          # heals at the start of the next two turns
    return [on("tstart", dict(k="heal", heal=c.heal(11700)), dict(k="dispel", n=2), need=i)]
@tech(10089)
def _(c, row): return [dict(op="suck", frac=c.t(.1))]
@tech(10175)
def _(c, row): return [dict(op="suck", frac=c.t(.2))]
@tech(10100)
def _(c, row): return [dict(op="recast", p=c.t(.6), n=2)]
@tech(10111)
def _(c, row): return [dict(op="also", hit=c.hit(12275), at="me", r=2)]
@tech(10153)
def _(c, row): return [dict(op="def_diff", prop="Speed", unit=c.t(.05), per=c.t(.05), max=c.t(.5))]
@tech(10154)
def _(c, row):
    R = [[x, y] for x in range(-3, 4) for y in range(-3, 4) if abs(x) + abs(y) <= 3]
    row["shape"] = c.t(dict(range=[[0, 0]], near=True, anchor=0, reset=False, waves=0, areas=[R])); row["mode"] = c.t("hop"); row["hits_db"] = c.t(6); row["falloff"] = c.t(.5)
    return [dict(op="hop", r=3)]
@tech(10158)
def _(c, row): return [dict(op="hex", add=c.f(24062, "StatusDmgAddPer"), flat=c.f(24062, "FixedStatusDmgAdd"), frac=c.t(.3), rounds=1)]
@tech(10172)
def _(c, row): return [dict(op="orbs", n=4, hit=c.hit(13390))]
@tech(10208)
def _(c, row): return [dict(op="suck", frac=c.t(.5), need=24727)]
@tech(10209)
def _(c, row): return [dict(op="state_add", need=24727, add=c.t(.5))]
@tech(10211)
def _(c, row):
    i = st_of(row)[0]; row["buffs"] = [c.mark(i, True, rounds=2)]
    return [on("hit", hit(c.hit(13995)), need=i, p=c.t(.5))]

@tech(10113)          # FightSkillComponent: ReplayMaxCountEachRound 4; the text: a kill triggers the skill again
def _(c, row): return [dict(op="again", when="kill", p=P(1.0, "desc", "item_10113 text"), n=P(4, "db-entity", "ReplayMaxCountEachRound of entity 12290"))]
@tech(10206)          # ReplayMaxCountEachRound 2; chance and SPD condition from the text
def _(c, row): return [dict(op="again", when="faster", p=c.t(.6), n=P(2, "db-entity", "ReplayMaxCountEachRound of entity 13940"))]

# ---- Sage line
@tech(10076)
def _(c, row): return [dict(op="ero_tick", n=c.t(2))]
@tech(10168)
def _(c, row): return [dict(op="ero_tick", n=c.t(12))]
@tech(10078)          # 'triggers all Erosion stacks immediately': read as every turn still left goes off now and is used up (assumed)
def _(c, row): return [dict(op="ero_burst")]
@tech(10060)
def _(c, row): row["buffs"] = [c.buff(24190)]; return [dict(op="low_heal", below=c.t(.3), heal=c.heal(11620))]
@tech(10077)
def _(c, row): return [dict(op="ward", above=P(.04, "db-entity", "DmgGreaterMaxHpPer of status 24181"), **c.less(24181))]
@tech(10096)
def _(c, row): return [dict(op="heal_boost", below=c.t(.5), add=c.t(.2))]
@tech(10204)
def _(c, row): return [dict(op="heal_boost", below=c.t(0), add=c.t(0))]
@tech(10121)
def _(c, row): return [dict(op="per_debuff", hit=c.hit(12420), max=3)]
@tech(10124)
def _(c, row): row["buffs"] = [c.mark(24475, True, rounds=2)]; return [on("foe_cast", hit(c.hit(12580)), dict(k="tick", r=0), need=24475, r=5)]
@tech(10169)
def _(c, row): row["buffs"] = [c.buff(24198, False, .5, True)]; return []
@tech(10202)
def _(c, row): return [dict(op="leave", do=[dot(24679, c.hit(13625), 8, late=c.t(4), ev="evernight", stacks=True)], p=c.t(.5))]
@tech(10203)
def _(c, row): return [dict(op="leave", do=[dot(24680, c.hit(13635), 8, late=c.t(4), ev="evernight", stacks=True)], p=c.t(.4))]
@tech(10205)
def _(c, row): return [dict(op="etch", per=P(.1, "db", "TbEntityProp(24681).StatusDmgVulnerablePer"), max=P(5, "db-entity", "MaxStackedCount of status 24681"))]
@tech(10097)
def _(c, row): row["mode"] = c.t("self"); return [dict(op="clone", rounds=c.t(3), dfn=c.t(.6), share=CLONE()[0], grp=CLONE()[1], fix=CLONE()[2])]
# ---- Sorcerer line: damage Techniques whose extra (Blind, Wet, a bonus per burning grid) is left out
@tech(10002, 10195, 10147, 10092)
def _(c, row): return []
@tech(10062)
def _(c, row): row["post"].append(dict(op="pull", radius=c.t(2)["v"], skip_resilient=True, src="desc", ref="item_10062 text")); return []
def as_shape(row, like):
    """the hit is a summoned patch of ground, whose area cannot be decoded: take the area of a Technique whose text describes the same one"""
    import extract_rules as X
    sh = X.shape_of(g.q("select EcEntityId from TbSkillInfo where ClassId=?", like)[0][0], {})
    row["shape"] = P(dict(sh["v"], areas=sh["v"]["areas"][:1]), "desc", "item_%d text: same area as Technique %d" % (row["id"], like))
def burn_ground(c, row, ent, p, like):
    as_shape(row, like)
    return [dict(op="burn_ground", p=p if isinstance(p, dict) else c.t(p), hit=c.hit(ent, "Fire"), turns=P(DS.num(DS.entry(9), r"Burn for (\d+) turns", conv=int), "desc", "entry_9 text"))]
@tech(10070)
def _(c, row): return burn_ground(c, row, 11600, .6, 10028)
@tech(10149)
def _(c, row): return burn_ground(c, row, 13055, 1.0, 10028)
@tech(10179)
def _(c, row): return burn_ground(c, row, 13485, .4, 10034)
@tech(10194)         # '1 to 3 times at random': the middle count
def _(c, row):
    row["mode"] = c.t("single"); row["hits_db"] = c.t(2); row["hits_rand"] = c.t(3)
    row.setdefault("buffs", []).append(lac(c, 24692, 13760, .4)); return []
# ---- Sorcerer line, event Charms
def myshield(c, st, rounds): return dict(k="myshield", id=st, n=rounds, by_hp=c.f(st, "ShieldByTargetHp"), fixed=c.f(st, "SkillFixedShield"))
def knock(n, p=1.0, r=0): return dict(k="knock", n=n, r=r, p=P(p, "desc"))
CHARM[10573] = lambda c: [on("lost", myshield(c, 24240, 2), unit=c.t(.15), reset=True)]
CHARM[10692] = lambda c: [on("lost", hit(c.hit(13800), at="me", r=2), knock(1, r=2), unit=c.t(.1))]
CHARM[10624] = lambda c: [on("foe_cast", hit(c.hit(12520)), p=c.t(.5), r=5, sure=24441, sure2=24012)]          # Wet is not put on anyone by the engine; Electro is
CHARM[10625] = lambda c: [on("hit", dict(k="consume", id=24441, do=[hit(c.hit(12530)), hit(c.hit(12530), pick=2)]), el="Light"),
                          on("hit", foe(c.mark(24441, p=.65, er=True)), el="Light")]
CHARM[10626] = lambda c: [dict(op="red", **c.less(25148)), on("hurt", dict(k="warp", r=4), p=c.t(.5), lim=1)]
CHARM[10557] = lambda c: [on("thaw", hit(c.hit(11410)))]
CHARM[10566] = lambda c: [on("enter", hit(c.hit(11370)), knock(2), p=c.t(.75), r=2)]
CHARM[10693] = lambda c: [on("enter", hit(c.hit(13810)), foe(blind(c, c.t(.2))), p=c.t(.5), r=6, moving=True)]
@tech(10102)
def _(c, row):
    b = c.buff(24201, rounds=3); b["red_boost"] = P(.2, "db-entity", "NotActiveSkillScale 1.2 of status 24201"); row["buffs"] = [b]; return []
@tech(10183)         # 8 balls (FightHitRandomTarget HitList, NotSameGrid) over its 3x5 scope; each triggers skill 13523: one enemy within 2 grids
def _(c, row):
    r = LY.decode(13521, "FightHitRandomTargetComponent")
    row["mode"] = c.t("balls"); row["hits_db"] = P(len(r["HitList"]), "db-entity", "HitList of FightHitRandomTarget 13521"); row["ball_r"] = P(2, "db-entity", "Range of skill 13523")
    row["shape"] = P(dict(range=[[0, 0]], near=True, anchor=1, waves=0, areas=[[[q["Pos"]["X"], q["Pos"]["Y"]] for q in r["Scope"]]]), "db-entity", "Scope of 13521 around the caster"); return []
def rating(b):          # element damage and crit ratings the status carries: the engine turns points into a share itself
    keep = []
    for u in b["unmodelled"]:
        if u["prop"] in MC.POINT_PROPS: b["mods"].append(dict(prop=u["prop"], val=P(u["v"], "db", "TbEntityProp of status %d" % b["id"])))
        else: keep.append(u)
    b["unmodelled"] = keep
    return b
# ---- Sorcerer line: Wet, Blind, Rimebound and the last two Techniques
def wet(c, p): d = c.mark(24012, False, p=p, er=True, rounds=2, max_stacks=1); d["wet"] = True; return d
def rootb(c, p): d = c.mark(24149, False, p=p, er=True, rounds=1, max_stacks=1); d["root"] = True; d["ail"] = True; return d
def blind(c, p): d = c.mark(24234, False, p=p, er=True, rounds=-1, max_stacks=1); d["blind"] = c.f(24234, "BlindingPercent"); return d
ALSO = {}            # rules of the text on top of what the general decoder already builds (Techniques and Charms)
def also(i):
    def w(f): ALSO[i] = f; return f
    return w
def _leaves(make, p):
    def f(c, row): row.setdefault("buffs", []).append(make(c, p)); return []
    return f
for _i, _m, _p in ((10062, wet, .4), (10147, wet, .4), (10002, blind, .3), (10195, blind, .3), (10190, rootb, .5)): ALSO[_i] = _leaves(_m, _p)
@also(10182)
def _(c, row): row["fall_skip"] = c.t(1); return []          # the damage falls from the 3rd hit on a target, not the 2nd
@also(10092)
def _(c, row): return [dict(op="self_adv", p=c.t(.5), frac=c.t(.2))]
ALSO[10577] = lambda c: [on("hit", foe(blind(c, .3)), p=c.t(.5))]
ALSO[10676] = lambda c: [on("hit", foe(rootb(c, .3)), p=c.t(.5), el="Water")]
ALSO[10596] = lambda c: [on("hurt", foe(wet(c, .7)))]
# ---- Sorcerer line: Laceration, Blast Spirit, Tideform, Runes and the remaining Charms
def lac(c, st, ent, p): d = c.mark(st, False, p=p, er=True, rounds=1, max_stacks=99); d["lac"] = c.hit(ent, "Wind"); return d
def mine_hit(c): return c.hit(12820, "Fire")
CHARM[10598] = lambda c: [on("hit", foe(lac(c, 24488, 12660, .35)), el="Wind")]
def _lacerating(st, ent, p):
    def f(c, row):
        row.setdefault("buffs", []).append(lac(c, st, ent, p)); return []
    return f
tech(10091)(_lacerating(24376, 11950, .4))
tech(10180)(_lacerating(24148, 13498, .8))
CHARM[10650] = lambda c: [dict(op="lac_boost", add=c.t(.45), flat=c.t(.4173), cast=[10006, 10057, 10151])]
CHARM[10627] = lambda c: [on("kill", dict(k="mine", n=3, p=1, hit=mine_hit(c)), p=c.t(.3))]
# Scorching Flint: its own kill chance (status 25149, explosion 12590) places the same Blast Spirit as Ember Flare (the spirit being the same one is assumed)
CHARM[10134] = lambda c: [on("kill", dict(k="mine", n=3, p=1, hit=mine_hit(c)), p=c.t(.3))]
CHARM[10648] = lambda c: [dict(op="pyre", every=c.t(3), add=c.f(24197, "StatusDmgAddPer"), flat=c.f(24197, "FixedStatusDmgAdd"), max=c.t(2), r=c.t(3))]
@tech(10094)
def _(c, row):
    row["mode"] = c.t("self")
    return [dict(op="mines", n=c.t(2), turns=c.t(3), hit=mine_hit(c))]
CHARM[10647] = lambda c: [on("cast", dict(k="recast"), need=24053, p=c.t(.3), lim=2, el="Water"), on("cast", me(c.buff(24053, rounds=2)), el="Water", every=5, no=24053)]
RUNES = [("Water", 24054, 24022), ("Fire", 24055, 24023), ("Wind", 24056, 24024), ("Light", 24057, 24025)]
def runes(c):
    out = []
    for el, plain, res in RUNES:
        out.append(on("cast", me(rating(c.buff(plain, rounds=-1, max_stacks=1))), el=el, no=25300))
        out.append(on("cast", dict(k="capbuff", n=5, ids=[r for _, _, r in RUNES], buff=rating(c.buff(res, rounds=-1, max_stacks=2))), el=el, need=25300))
    return out
CHARM[10649] = runes
CHARM[10681] = lambda c: [on("tstart", me(c.mark(25300, True, rounds=-1, max_stacks=1)))]
CHARM[10688] = lambda c: [dict(op="red", **c.less(25308)), dict(op="store", pct=c.t(.1), per=c.t(.05), n=c.t(3))]
CHARM[10604] = lambda c: [dict(op="precharge", n=c.t(1))]
CHARM[10605] = lambda c: [dict(op="frost", buff=c.buff(24390, rounds=-1), heal=c.heal(12190))]
CHARM[10646] = lambda c: [dict(op="surge", per=c.t(.05), frac=c.t(.2), lim=c.t(2))]
CHARM[10651] = lambda c: [on("cast_pre", dict(k="fusion", add=.08, n=4, r=12), el="Light")]
CHARM[10679] = lambda c: [on("hit", dict(k="knock", n=1, p=1), p=c.t(.1), er=True)]
CHARM[10689] = lambda c: [on("hit", dict(k="rime", n=4, buff=rootb(c, 1.0)), el="Water")]
# ---- Sorcerer line, burning ground and survival
def act_heal(c, ent): return dict(c.heal(ent))
def fire(k, **kw): return dict(k=k, **kw)
CHARM[10561] = lambda c: [on(ev, fire("ground", r=1, n=3, hit=c.hit(11320, "Fire")), p=c.t(.3)) for ev in ("tstart", "moved")]
CHARM[10597] = lambda c: [on("tend", fire("fire_heal", r=2, add=c.t(.1), unit=5, heal=c.heal(12040)))]
CHARM[10678] = lambda c: [on(ev, fire("fire_stacks", r=4, buff=rating(c.buff(24156, rounds=-1, max_stacks=10)))) for ev in ("tstart", "cast")]
CHARM[10691] = lambda c: [dict(op="red", **c.less(25311))] + [on(ev, fire("fire_stacks", r=4, buff=c.buff(24696, rounds=-1, max_stacks=15))) for ev in ("tstart", "cast")]
CHARM[10690] = lambda c: [dict(op="burn_more", n=c.t(2)), on("burn_end", hit(c.hit(13790), r=2))]
CHARM[10677] = lambda c: [dict(op="phoenix", id=24155, by_hp=c.f(24155, "ShieldByTargetHp"), fixed=c.f(24155, "SkillFixedShield"), r=c.t(3), turns=P(2, "db-entity", "DurationRound of 24155"), heal=P(.5, "assumed", "entry_24154: restores HP with 50% healing effectiveness; read as half of max HP"))]
CHARM[10628] = lambda c: [dict(op="rhythm", above=P(.3, "db-entity", "TargetHpPer of 25150"), buff=c.mark(24477, True, rounds=-1, max_stacks=5), heal=c.heal(12610))]
CHARM[10513] = lambda c: [dict(op="start_shield", id=24175, hp=c.f(24175, "ShieldByTargetHp"), fixed=c.f(24175, "SkillFixedShield")),
                          dict(op="shield_break", r=c.t(1), sq=True, knock=1, hit=c.hit(10870), buffs=[])]
def bubble(c):
    d = c.mark(24209, True, rounds=2); d["dodge"] = c.f(24209, "DodgePercent")
    sh = dict(id=24213, rounds=P(2, "db-entity", "DurationRound of 24213"), by_def=P(0, "db"), fixed=c.f(24213, "SkillFixedShield"), by_hp=c.f(24213, "ShieldByTargetHp"))
    return [dict(op="low_hp_shield", below=c.t(.5), once=True, shields=[sh], buffs=[d])]
CHARM[10556] = bubble
@tech(10150)         # one strike (the second listed hit is the large-target form); takes in the Burn around the target first
def _(c, row):
    row["mode"] = c.t("once"); row["hits_db"] = c.t(1); row.pop("slices", None); row["shape"]["v"]["areas"] = row["shape"]["v"]["areas"][:1]
    return [dict(op="fire_absorb", r=c.t(3), add=c.t(.1), max=c.t(10))]
@tech(10192)
def _(c, row): return [dict(op="fire_bonus", r=c.t(2), add=c.t(.05))]
@tech(10193)
def _(c, row): return [dict(op="fire_extra", r=c.t(1), hit=c.hit(13745, "Fire"))]
def CLONE():
    a = g.q("select RankGroup, PropAdditions from TbSummonMonsterAdditive where ClassId=4600")[0]
    grp = {str(r): json.loads(p)["MaxHp"] / 1e4 for r, p in g.q("select Rank, PropFactors from TbSummonRankAdditiveFactor where RankGroup=?", a[0])}
    fix = json.loads(g.q("select PropFactors from TbSummonMonsterFix where EntityId=4600")[0][0])["MaxHp"] / 1e4
    import extract_rules as X
    return P(json.loads(a[1])["MaxHp"] / 1e4, "db", "TbSummonMonsterAdditive(4600).MaxHp"), grp, P(fix * X.CURVES["1801"][MC.SLOT_LV]["MaxHp"], "assumed", "TbSummonMonsterFix(4600).MaxHp x level-1801 value")

# ---- 24 Dec, the last Knight, Duelist and Sage effects
tech(10083)(lambda c, row: [dict(op="counter_tech")])          # 'sword DMG counts as DMG dealt by the caster's Technique': the swords set off on-hit effects
@tech(10090)          # Blood Source (status 24375): 3% of Technique damage the bearer takes heals the attacker, up to 50% of max HP
def _(c, row):
    b = c.mark(24375, False, p=.8, er=True, rounds=1, max_stacks=1); b["leech"] = P(.03, "desc", "entry_24375 text"); row.setdefault("buffs", []).append(b); return []
@tech(10199)          # the next damaging Technique: more damage (status 24698) and it deals Water damage
def _(c, row):
    row["post"] = []; return [dict(op="next_cast", add=c.f(24698, "StatusDmgAddPer"), flat=c.f(24698, "FixedStatusDmgAdd"), el="Water")]
tech(10210)(lambda c, row: [dict(op="jump", need=24059, r=7)])          # in Stealth: jumps to the enemy with the lowest DEF within 7 grids
CHARM[10579] = lambda c: [dict(op="red", add=c.f(25048, "StatusDmgReducePer"), flat=c.f(25048, "FixedStatusDmgReduce"), foe_debuffed=True)]
CHARM[10586] = lambda c: [dict(op="shadow", buff=c.buff(24300, rounds=-1), cd=2)]          # Shadow Form: immune, stronger, shorter cooldowns, over at the end of the caster's next turn
CHARM[10629] = lambda c: [dict(op="fiend", n=3, unit=3199)]

# 24 Dec, enemy knockback and the boss counterattack stance are in the fights: the Charms that answer them
CHARM[10608] = lambda c: [dict(op="red", ownTurn=True, **c.less(24392))]
CHARM[10659] = lambda c: [dict(op="push_immune", p=c.t(.5))]
# Blight Armor: less damage taken for each kind of ailment or debuff on the caster, up to 5 (item_10657_func_desc)
CHARM[10657] = lambda c: [dict(op="red", own_types=5, **c.less(25273))]

# Charms that act on another player character: read only by the engines' pretend teammate (off by default, so a solo fight is unchanged)
CHARM[10580] = lambda c: [dict(op="ally_vigil", share=c.f(24304, "FinalDamageReducePercent"))]
CHARM[10661] = lambda c: [dict(op="ally_aegis", below=c.t(.4), red=c.f(24157, "StatusDmgReducePer"))]
CHARM[10531] = lambda c: [dict(op="ally_revive", heal=c.f(11490, "SkillCureByHp"), cut=c.f(24083, "FinalDamageReducePercent"), turns=c.t(2))]
