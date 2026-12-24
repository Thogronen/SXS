"""notes\\skill_coverage.md: every Technique and Charm of the four class lines, what the rules engine does with it, and why not when it does not.   python coverage.py [old rules folder]
Reads out\\rules_surv.json (run extract_rules.py first). Class ranks 1 to 8 only: rank 9 belongs to content newer than release 160_157112 and stays out. The optional old folder gives the "before" counts."""
import json, os, sys, sqlite3, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
R = json.load(open(os.path.join(HERE, "out", "rules_surv.json"), encoding="utf-8")); PATCH = json.load(open(os.path.join(HERE, "patched_rows.json"), encoding="utf-8"))
OLD = json.load(open(os.path.join(sys.argv[1], "rules_surv.json"), encoding="utf-8")) if len(sys.argv) > 1 else None
con = sqlite3.connect("file:" + os.path.join(ROOT, "data", "sxs.db") + "?mode=ro", uri=True); NAME = dict(con.execute("select id, name from items")); FL = {f["id"]: f for f in R["meta"]["flagged"]}
P = {p: (r, json.loads(s or "[]"), pre) for p, r, s, pre in con.execute("select Profession, Rank, Skills, PrePro from TbProfessionBaseInfo")}
def line(top):
    o = []
    while top in P and top != "None": o.append(top); top = P[top][2]
    return o[::-1]
LINES = {}
for p, (r, _, _) in P.items():
    if r == 8: l = line(p); LINES[l[1]] = l
TITLE = dict(Huwei="Knight", Doushi="Duelist", Xianzhe="Sage", Shushi="Sorcerer")
val = lambda x: x["v"] if isinstance(x, dict) and "v" in x else x
# what a row leaves out or assumes (beyond the assumptions that hold for every skill, listed in the head of the note)
PARTLY = {
 10097: "the clone stands on the grid and passes its lost HP on; that allies aim at it first has nothing to act on, and its strength at the front of the caster is assumed",
 10575: "the healing after a won battle is not in a single fight",
 10637: "how much each further stack of Cold adds is read from the text (assumed)", 10699: "the Physical resistance cut does nothing against enemies that have none, which is all of them here",
 10078: "assumed: all remaining Erosion turns fire at once and are used up", 10188: "assumed: each of the three waves deals the skill's full damage",
 10105: "assumed not to be cast without a shield"}
for _done in (10188, 10078, 10699, 10637, 10575, 10581): PARTLY.pop(_done, None)
NOTHING = {10580: "protects another ally; a fight here has one character", 10661: "protects another ally; a fight here has one character", 10531: "revives an ally; a fight here has one character"}
for _i in (10580, 10661, 10531):
    NOTHING.pop(_i, None); PARTLY[_i] = "acts only with the pretend teammate switched on; alone it does nothing, as in the game"
for _i in (10097, 10105): PARTLY.pop(_i, None)
WHY = [("tick without damage", "only heals or removes statuses; not built"), ("scripted status", "scripted; not built"), ("not plain FightHit", "it has no in-game text and its hit area cannot be read"), ("ExtApplyDamage", "acts on the damage value of a hit; not built"), ("TriggerSkill", "a hit sets off a second skill; not built"), ("PropBySkill", "stat change tied to a skill; not built"), (": HitSkill", "effect on a hit; not built for this one"), ("Summon", "needs summoned units, which are not simulated"), ("summon", "calls a unit to fight for you; units are not simulated"), ("RoleSummonCount", "needs summoned units, which are not simulated"), ("Move", "depends on movement or distance on the grid; not built"), ("AgentRate", "changes how often someone acts; not built"),
 ("StatusApplyTarget", "changes statuses as they are applied; not built"), ("HitDmgAddPer", "damage bonus with a condition; the condition is not built"), ("PropUpBy", "damage bonus with a condition; the condition is not built"), ("PropDiff", "damage from a stat difference; not built for this one"), ("HitApplyDamage", "acts on the damage value of a hit; not built"), ("Hemophagia", "drains HP by damage; not built for this one"),
 ("KillSkill", "effect on a kill; not built for this one"), ("RoleDie", "effect on a death; not built"), ("stack mark", "puts a stacking mark on the enemy; not built for this one"), ("SkillExtSkill", "casts a second skill; not built"), ("Combo", "several skills in one; not built"), ("AttachOperate", "scripted extra step; not decoded"),
 ("DamageReducePer", "lowers damage by the enemy's statuses; not built"), ("DamageProcess", "changes incoming damage; not built for this one"), ("CustomProps", "changes the damage formula for one hit; not built"), ("HpAccDecrease", "fires after a share of HP is lost; not built"), ("DoDamageHandle", "acts on the damage value of a hit; not built"), ("CustomCure", "healing with a condition; not built"),
 ("no damage factor", "the triggered skill has no damage number in the tables"), ("hit trigger", "effect on a hit; not built for this one"), ("Logic", "scripted; not built"), ("SkillEnd", "effect after a cast; not built"), ("SkillStart", "effect before a cast; not built"), ("SelectBy", "needs a choice between equipped skills; not built"), ("RoundCheckSkill", "effect tied to what was cast in the turn; not built"), ("DamageSkill", "reaction to being hit; not built for this one"),
 ("ActionEnd", "effect when a state ends; not built for this one"), ("polymorp", "part of its data cannot be read"), ("no component", "part of its data cannot be read"), ("max()", "calls a unit to fight for you; units are not simulated"), ("Round", "effect at the start or end of a turn; not built for this one"), ("HpLessThan", "effect at low HP; not built for this one"), ("shield", "shield with a condition; not built"), ("buff", "stat change with a condition; not built")]
def plain(ws):
    t = "; ".join(map(str, ws))
    return next((v for k, v in WHY if k in t), "not built (%s)" % t[:60])
def state(i, R=R, now=True):
    k = str(i); r = R["skills"].get(k) or R["charms"].get(k)
    if not r: return "missing", plain(FL[i]["why"]) if now and i in FL else "no row"
    if k in PATCH["skills"] and not (R["skills"].get(k) or {}).get("units"): return "partly", "all summons share one guessed strength; not table values"
    if k in PATCH["charms"] and not r.get("kit"): return "partly", "burns after a cast at your turn start; its place on the grid is not simulated"
    if now and i in NOTHING: return "nothing", NOTHING[i]
    uns = list(r.get("unsupported") or []); un = [u["prop"] for b in r.get("buffs") or [] for u in b.get("unmodelled") or []]
    if val(r.get("noop")): return "nothing", (plain(r.get("noop_reasons") or []) if now else "")
    if now and i in PARTLY: return "partly", PARTLY[i]
    if uns: return ("partly" if any(any(v.values()) for v in (val(r.get("stat")) or {}).values()) or r.get("heals") or r.get("triggers") else "nothing"), ("only its stat or healing counts: " if now else "") + plain(uns)
    hl = [h["unmodelled"] for h in r.get("heals") or [] if h.get("unmodelled")]
    if hl: return "partly", "healing works; left out: " + "; ".join(map(str, hl))
    if un and not r.get("kit"): return "partly", "its status leaves out: " + ", ".join(sorted(set({"FixedMoveDist": "movement", "FixedCritPower": "flat Crit damage", "StatusAdd1": "a stat share taken from another stat", "StatusFixedAdd2": "flat stat points"}.get(u, u) for u in un)))
    if any(p.get("fixed_unmodelled") for p in r.get("post") or []): return "partly", "the flat part of its bonus on the next Technique is left out"
    return "works", ""
WORD = dict(works="works", partly="partly", nothing="does nothing", missing="missing"); KEYS = ["works", "partly", "nothing", "missing"]
out, tot = [], []
for base in ("Huwei", "Doushi", "Xianzhe", "Shushi"):
    rows, seen = [], set()
    for p in LINES[base]:
        for i in P[p][1]:
            if i in seen or not NAME.get(i) or not str(NAME[i]).isascii(): continue
            seen.add(i); s, w = state(i); rows.append((P[p][0], i, NAME[i], "Charm" if i >= 10500 else "Technique", s, w))
    c = collections.Counter(r[4] for r in rows); o = collections.Counter(state(r[1], OLD, False)[0] for r in rows) if OLD else None
    tot.append((TITLE[base], len(rows), c, o)); out.append("\n## %s line (%d skills)\n\n| Class rank | Skill | Kind | State | Why |\n|---|---|---|---|---|" % (TITLE[base], len(rows)))
    out += ["| %d | %s | %s | %s | %s |" % (r[0], r[2], r[3], WORD[r[4]], r[5]) for r in rows]
head = """# What the rules fight engine does with every Technique and Charm

Written by `sim_port\\rules\\coverage.py` from the extracted rules; run it again after `extract_rules.py`. Class ranks 1 to 8 (Mage and Warrior skills are listed under the lines that carry them). Rank 9 is newer than the released game and is left out.

**The engine has not been checked against the real game.** "Works" means: everything the in-game text says is computed, with numbers from the game's tables. It does not mean the result was compared with a real fight. The Knight, Duelist and Sage lines were read skill by skill against their text. The Sorcerer line has no one-by-one test fights yet, so a "works" there is less certain. What is still marked partly or does nothing needs allies, enemies that debuff or push you, or a figure the tables do not have.

Assumed for every skill: flat damage, shield and stat points are read on the level curve of the first skill group (later groups have steeper curves, so late skills are probably too weak); one character against monsters that hit only that character; the order in which several effects of one hit fire.

| Line | Skills | Works | Partly | Does nothing | Missing |
|---|---|---|---|---|---|
"""
for t, n, c, o in tot: head += "| %s | %d | %s |\n" % (t, n, " | ".join("%d%s" % (c[k], " (was %d)" % o[k] if o else "") for k in KEYS))
if OLD: head += "\n\"Was\" is the state before 24 December 2026 by the same rules, except that known gaps in a playing skill were not listed then (they counted as works).\n"
open(os.path.join(ROOT, "notes", "skill_coverage.md"), "w", encoding="utf-8").write(head + "\n".join(out) + "\n")
for t, n, c, o in tot: print(t, n, dict(c), "was", dict(o) if o else "-")
