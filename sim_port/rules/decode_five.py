r"""Decode the five mechanics the rule rows could not read (second pass) with the layout-following reader (layout.py).
    python sim_port\rules\decode_five.py  ->  rules\out\decoded_five.md   (also printed)"""
import os, json, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import layout as L, graph as g, desc as DS
OUT = os.environ.get("RULES_OUT") or os.path.join(HERE, "out")
lines = []
def P(s=""): lines.append(s); print(s)
def short(v, n=900): return json.dumps(v, ensure_ascii=False)[:n]
def comp_of(e):
    cs = g.comps(e); return [c.replace("Component", "") for c in cs]
# 1 ---- Lightning Chain: the chain is a list of linked hit entities
P("## 1. Lightning Chain (skill 10030, entity 10820)")
sk = L.decode(10820, "FightSkillComponent")
P("- skill range cells: %d (diamond of radius 4 = 41 cells); HitList = %s" % (len(sk["Range"]), [h["ClassId"] for h in sk["HitList"]]))
h = sk["HitList"][0]["ClassId"]; chain = []
while h and len(chain) < 40:
    v = L.decode(h, "FightHitChainedComponent")
    chain.append((h, v["Repeat"], v["Back"], [s["Pos"] for s in v["Scope"]], v["NextHitList"]))
    h = v["NextHitList"][0]["ClassId"] if v["NextHitList"] else 0
P("- chain of hit entities: %s" % [c[0] for c in chain])
P("- hit entities in the chain: %d (first strike + %d chained jumps); Repeat=%s Back=%s on every link (each enemy once: %s)" % (len(chain), len(chain) - 1, {c[1] for c in chain}, {c[2] for c in chain}, "yes" if not any(c[1] for c in chain) else "NO"))
P("- scope cell of each link: %s" % sorted({json.dumps(c[3]) for c in chain}))
# 2 ---- Cyclone
P(""); P("## 2. Cyclone (skill 10006, entity 10580)")
sk = L.decode(10580, "FightSkillComponent")
P("- element %s, target range cells %d, hit list %s" % (sk["ElementType"], len(sk["Range"]), [(x["ClassId"], x["Delay"]) for x in sk["HitList"]]))
for hx in [x["ClassId"] for x in sk["HitList"]]:
    P("- hit %d components: %s" % (hx, comp_of(hx)))
    for c in g.comps(hx):
        try:
            v = L.decode(hx, c)
            if "Hit" in c: P("  - %s scope cells: %d, damage entity %s, next %s" % (c, len(v.get("Scope") or v.get("SummonScope") or []), v.get("DamageId"), [n["ClassId"] for n in v.get("NextHitList", [])]))
        except Exception as e: P("  - %s not decoded: %s" % (c, str(e)[:100]))
mv = [e for e in (10584,) if g.comps(e)]
for e in mv:
    P("- entity %d components: %s" % (e, comp_of(e)))
    for c in g.comps(e):
        try: P("  - %s: %s" % (c, short(L.decode(e, c), 700)))
        except Exception as x: P("  - %s not decoded: %s" % (c, str(x)[:120]))
# 3 ---- Raging Wildfire
P(""); P("## 3. Raging Wildfire (charm 10576): hit 11581 summons unit 3320, lifetime status 11582")
for e in (25045, 11580, 11581, 11582):
    P("- entity %d components: %s" % (e, comp_of(e)))
    for c in g.comps(e):
        if c in ("FightHitSummonComponent",): continue
        try: P("  - %s: %s" % (c, short(L.decode(e, c), 600)))
        except Exception as x: P("  - %s not decoded: %s" % (c, str(x)[:120]))
# 4 ---- Elemental Harmony
P(""); P("## 4. Elemental Harmony (charm 10602): status list")
r = g.q("select PassiveStatusIdList from TbSkillInfo where ClassId=10602")[0][0]
P("- PassiveStatusIdList %s" % r)
for e in sorted(set(json.loads(r) + [24388])):
    P("- entity %d components: %s" % (e, comp_of(e)))
    for c in g.comps(e):
        try:
            v = L.decode(e, c)
            P("  - %s: %s" % (c, short(v, 500)))
        except Exception as x: P("  - %s not decoded: %s" % (c, str(x)[:120]))
# 5 ---- hit mode of every modelled skill
P(""); P("## 5. Hit structure of every modelled skill (what the hit entities say)")
P("| skill | hit entities | component types | delays | scope cells per hit |"); P("|---|---|---|---|---|")
import extract_rules as x
for sid in sorted(x.HAND["actives"], key=int):
    ec = g.q("select EcEntityId from TbSkillInfo where ClassId=?", int(sid))[0][0]
    nm = g.q("select Name_en from TbItemInfo where ClassId=?", int(sid))[0][0]
    try:
        s = L.decode(ec, "FightSkillComponent")
    except Exception as e:
        P("| %s (%s) | not decoded: %s | | | |" % (nm, sid, str(e)[:60])); continue
    hl = s["HitList"]; ct = []; sc = []
    for hh in hl:
        cc = [c.replace("Component", "") for c in g.comps(hh["ClassId"]) if c.startswith("FightHit")]
        ct.append(",".join(c.replace("FightHit", "") for c in cc))
        n = "?"
        for c in g.comps(hh["ClassId"]):
            if c.startswith("FightHit"):
                try:
                    v = L.decode(hh["ClassId"], c); n = len(v.get("Scope") or v.get("BaseScopes") or v.get("SummonScope") or []) 
                except Exception: pass
        sc.append(n)
    P("| %s (%s) | %d | %s | %s | %s |" % (nm, sid, len(hl), "/".join(sorted(set(ct))), sorted(set(h["Delay"] for h in hl)), sorted(set(map(str, sc)))))
open(os.path.join(OUT, "decoded_five.md"), "w", encoding="utf-8").write("# Decoded with the layout-following reader\n\n" + "\n".join(lines) + "\n")
