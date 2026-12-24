r"""Cross-check the game's own English skill text against the rule rows.
    python sim_port\rules\check_desc.py   ->  rules\out\desc_check.md
Evidence labels: table = number read from sxs.db / decoded entity; text = number stated in the game's description
(strings item_<id>_func_desc / entry_<id>_desc). Text cannot give damage factors (it has none); it gives chances, areas, counts, durations, caps."""
import os, sys, json, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import extract_rules as x, desc as DS
R = x.build(False)
S, C = R["skills"], R["charms"]
rows = []
def chk(label, item, text_v, rule_v, rule_src, note=""):
    ok = None if (text_v is None or rule_v is None) else abs(float(text_v) - float(rule_v)) < 1e-6
    rows.append((label, item, text_v, rule_v, rule_src, "n/a" if ok is None else ("agree" if ok else "**DISAGREE**"), note))
pc = lambda t, p: (lambda v: None if v is None else v / 100)(DS.num(t, p))
for sid, s in S.items():
    t = DS.func(sid); n = "%s (%s)" % (s["name"], sid)
    if "dec" in t or True:
        v = DS.num(t, r"decreases by (\d+)% for each subsequent hit")
        if v is not None: chk("falloff per repeat hit", n, v / 100, s["falloff"]["v"], s["falloff"]["src"])
    m = re.search(r"(?:Deals|Deal)\s+[A-Za-z]+(?: Doom)? DMG (\d+) times", t)
    if m: chk("hit count", n, int(m.group(1)), (s.get("waves") or {}).get("v") or s["hits_db"]["v"], "db-entity", "skill text 'N times' vs hit entities")
    m = re.search(r"Launches (\d+) waves", t)
    if m: chk("waves", n, int(m.group(1)), (s.get("waves") or {}).get("v"), "db-entity")
    m = re.search(r"(\d+)% base chance to inflict", t)
    if m and s["statuses_db"]: chk("control base chance", n, int(m.group(1)) / 100, s["statuses_db"][0]["chance"], "db-entity")
    m = re.search(r"(\d+)% more DMG", t)
    if m:
        for o in s["post"]:
            if o["op"] == "buff_next_cast": chk("next-cast bonus", n, int(m.group(1)) / 100, o["mult"], o["src"], "table: StatusDmgAddPer x rank curve")
    for o in s["post"]:
        if o["op"] == "chain":
            chk("chain jumps", n, DS.num(t, r"up to (\d+) times"), o["jumps"], o["src"])
            chk("chain reach", n, DS.num(t, r"within (\d+) grids of the target,"), o["range"], o["src"], "reach is not in the chained-hit scope: text only")
        if o["op"] == "pull":
            chk("pull radius around target grid", n, DS.num(t, r"within (\d+) grids of the target grid"), o["radius"], o["src"], "the Python sim types %s" % (o.get("typed") or {}).get("radius"))
    if "summon" in s: chk("summon lifetime (turns)", n, DS.num(t, r"up to (\d+) turns"), s["summon"]["v"]["life"], s["summon"]["src"])
for pid, c in C.items():
    t = DS.func(pid); n = "%s (%s)" % (c["name"], pid)
    for tr in c["triggers"]:
        chk("proc chance", n, pc(t, r"(\d+)% chance"), tr["chance"]["v"], tr["chance"]["src"])
        for d in tr["do"]:
            if d["op"] == "knockback": chk("knockback base chance", n, pc(t, r"(\d+)% base chance to knock"), d["chance_factor"]["v"], d["chance_factor"]["src"])
            if d["op"] == "delay":
                chk("delay base chance", n, pc(t, r"(\d+)% base chance to delay"), d["base"]["v"], d["base"]["src"])
                chk("delay fraction", n, pc(t, r"delay the target.s action by (\d+)%"), d["frac"]["v"], d["frac"]["src"])
        if "counter" in tr: chk("every n-th hit", n, DS.num(t, r"dealt (\d+) times"), tr["counter"]["v"], tr["counter"]["src"])
    for m_ in c["modifiers"]: chk("stack cap", n, DS.num(t, r"Stacks up to (\d+) times"), m_["max"]["v"], m_["max"]["src"])
    for m_ in c["stat_mods"]: chk("stack cap (elements)", n, DS.num(t, r"Stacks up to (\d+) times"), m_["max"]["v"], m_["max"]["src"])
bt = [d for d in c["triggers"] if False]
rw = C["10576"]["triggers"][0]["do"][0]
chk("burn duration (turns), text of the Burn entry", "Raging Wildfire (10576)", DS.num(DS.entry(9), r"Burn for (\d+) turns"), rw["turns"]["v"], rw["turns"]["src"])
chk("burn factor vs the number the game shows (ViewPropEntities 11590)", "Raging Wildfire (10576)", None, rw["factor"]["v"], rw["factor"]["src"])
L = ["# Skill description text vs the rule rows", "",
     "Text = the game's own English description; it states chances, areas, counts, durations and caps but never a damage factor. 'agree' means the text number equals the number in the rule row.", "",
     "| what | skill | text says | rule row has | rule source | result |", "|---|---|---|---|---|---|"]
for lab, it, tv, rv, src, res, note in rows:
    L.append("| %s | %s | %s | %s | %s | %s%s |" % (lab, it, tv, rv, src, res, (" (" + note + ")") if note else ""))
ag = sum(r[5] == "agree" for r in rows); dis = sum("DISAGREE" in r[5] for r in rows)
L += ["", "Where the Python sim's typed number differs from both table and text: Cyclone pull radius (typed 3, table and text 2); no effect on the five test stages (test_pull.mjs: 0.000%).", "", "Agree: %d. Disagree: %d. Not comparable: %d." % (ag, dis, len(rows) - ag - dis)]
open(os.path.join(x.OUT, "desc_check.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
