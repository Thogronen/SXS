r"""Summoned units of the Sage line (and Mage's Stonechief): what they are made of, for the rules engine.

    units(active_row) -> {unit id: definition}        written to rules["units"]; a summoning Technique's row points at one with row["units"]

Stats = the caster's stats x TbSummonMonsterAdditive (share per stat) x TbSummonRankAdditiveFactor (rank group, skill rank) + TbSummonMonsterFix x rank curve 3030 x level-1801 value.
Their Techniques and passives are the unit's own rows in TbMonsterGroupInfo, decoded like a player's Technique. Numbers: tables. When a passive fires: item text.
ASSUMED: the caster's timed statuses are not inherited; a unit's Technique has the rank of the Technique that summoned it; every ready Technique is cast each turn, like the player's;
a unit appears on the free cell closest to where the text puts it; its "turns" are its own turns.
"""
import json, graph as g, mechanics as MC, desc as DS, layout as LY
P = MC.P
MAIN = ("MaxHp", "Attack", "Defence", "Speed")
# Technique -> unit, how many, turns (-1 = no limit), where; from the item text and FightHitSummonMonsterCfg
CAST = {
    10019: dict(unit=3181, n=1, at="front"), 10058: dict(unit=3182, n=2, at="front"), 10025: dict(unit=3183, n=1, at="back"), 10071: dict(unit=3184, n=1, at="back"),
    10080: dict(unit=3190, n=1, at="back"), 10095: dict(unit=3196, n=1, at="front", wait=True), 10119: dict(unit=3198, n=1, at="front"), 10141: dict(unit=3917, n=1, at="front"),
    10142: dict(unit=3918, n=1, at="front"), 10166: dict(unit=3931, n=1, at="back"), 10167: dict(unit=3932, n=1, at="foe"), 10189: dict(unit=3935, n=1, at="foe"),
}
def hit(ent, el=None):
    import kit
    h = kit.hit_of(ent)
    return h

def special(i, C):
    """passives and Techniques the general decoder does not carry"""
    f = lambda e, p: C.f(e, p)
    if i == 3190: return dict(advance=dict(frac=P(.2, "desc", "item_14472 text"), r=4), aura=dict(id=24193, r=4, attack=P(MC.prop_row(24193)["f"]["AttackScale"], "db", "TbEntityProp(24193).AttackScale")))
    if i == 3196: return dict(enter=dict(hit=hit(56810), r=3, taunt=P(.6, "desc", "item_15076 text"), pull=False), shell=dict(turns=3, red=P(MC.prop_row(25110)["f"]["StatusDmgReducePer"], "db", "TbEntityProp(25110).StatusDmgReducePer")))
    if i == 3917: return dict(stats=dict(CritRatePercent=P(.2, "db-entity", "passive 15093")), crit=dict(hit=hit(59020), r=1, el="Dark"))
    if i == 3931: return dict(follow=dict(hit=hit(61610), r=1, max=16, turns=2))
    if i == 3932: return dict(stats=dict(BlockPercent=P(.5, "db-entity", "passive 15111"), BlockValuePercent=P(.75, "db-entity", "passive 15111"), BeCureAddPercent=P(-.5, "db-entity", "passive 15111")), enter=dict(hit=hit(61645), r=3, taunt=P(0, "desc", ""), pull=True))
    if i == 3935: return dict(again=dict(skill=17377, p=P(.6, "desc", "item_17377 text")), sure=dict(skill=17378, crit=P(.25, "desc", "item_17378 text"), acc=P(.25, "desc", "item_17378 text")), vigil=P(1.0, "db-entity", "passive 15147: StatusDmgReducePer 1.0 every other turn"))
    return {}

def units(active_row, C, curves):
    out = {}
    for i in (3181, 3182, 3183, 3184, 3190, 3196, 3198, 3917, 3918, 3931, 3932, 3935, 3936, 3933, 3199):
        add = g.q("select RankGroup, PropAdditions from TbSummonMonsterAdditive where ClassId=?", i)[0]; share = json.loads(add[1])
        fix = json.loads(g.q("select PropFactors from TbSummonMonsterFix where EntityId=?", i)[0][0])
        grp = {str(r): {k: v / 1e4 for k, v in json.loads(p).items() if k in MAIN and v != 10000} for r, p in g.q("select Rank, PropFactors from TbSummonRankAdditiveFactor where RankGroup=?", add[0])}
        cfg = json.loads(g.q("select PropCfg from TbMonsterGroupInfo where MonsterId=? order by GroupNo", i)[0][0]); name = g.q("select Memo_en, AiType from TbMonsterInfo where Id=?", i)[0]
        skills = []
        for s in json.loads(g.q("select ActiveSkills from TbMonsterGroupInfo where MonsterId=?", i)[0][0] or "[]"):
            r = active_row(s, str(s)); txt = DS.func(s) or ""
            if s == 14058:          # five hits on random enemies; the damage sits in the child skill
                r["factor"] = P(MC.prop_row(16240)["f"]["SkillAttack1"], "db", "TbEntityProp(16240).SkillAttack1, the child skill of 16230")
                r["shape"]["v"]["waves"] = 5
            q = dict(id=s, el=r["el"], cd=r["cd"], mode=r["mode"], hits_db=r["hits_db"], falloff=r["falloff"], factor=r["factor"], rank_curve=r["rank_curve"], shape=r["shape"], buffs=r.get("buffs") or [], on_strike=r["on_strike"])
            if r.get("slices"): q["slices"] = r["slices"]
            if r.get("zero_cd") or "Zero Initial CD" in txt: q["zero_cd"] = True
            if r.get("leap"): q["leap"] = True
            if r.get("heal"): q["heal"] = r["heal"]; q["heal_all"] = "all allies" in txt; q["heal_r"] = 3 if "within 3 grids" in txt else 5
            skills.append(q)
        out[str(i)] = dict(name=name[0] if i != 3936 else "Shadeborn", far=name[1] == "FarWeak", move=P(cfg["PropFactors"].get("MoveDist", 40000) / 1e4, "db", "TbMonsterGroupInfo.PropCfg MoveDist"), body=BODY(i),
            share=P({k: share[k] / 1e4 for k in MAIN}, "db", "TbSummonMonsterAdditive(%d); every other stat 100%%" % i), rank_share=P(grp, "db", "TbSummonRankAdditiveFactor group %d" % add[0]),
            fix=P({k: v / 1e4 * curves["1801"][MC.SLOT_LV][k] for k, v in fix.items() if v}, "assumed", "TbSummonMonsterFix(%d) x level-1801 value; x rank curve 3030" % i), skills=skills, **special(i, C))
    return out
def BODY(i):
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
    try:
        import grid_sim as G
        return [list(c) for c in G.body(i)] or [[0, 0]]
    except Exception: return [[0, 0]]

def cast_row(sid, text):
    c = CAST[sid]; life = DS.num(text, r"(?:up to|for) (\d+) turns?", conv=int)
    return P(dict(c, life=life or -1, once="once per battle" in text, stealth="Stealth" in text), "desc", "item_%d text; unit from its summon entity" % sid)
