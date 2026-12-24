"""Rust badge advice with sets and slotting off, against scripts/hub_design/relic_pulls2.py. From C:\\Github\\SXS: python sim_port\\badge_check\\compare_prototype.py [1] [3]
Same collection (empty), same stats and levels; only the simulation is separate. Both are averages of random runs.
The prototype takes a relic's strength from the relic page, which counts only the 20% a slot adds. Owning a relic gives its stats in full, so the strength
of whole relics is measured here with real fights (one relic at a time, every star) and handed to the prototype."""
import json, math, os, random, statistics as st, subprocess, sys, time
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HUB = os.path.join(ROOT, "scripts", "hub_design")
sys.path[:0] = [HUB, os.path.join(ROOT, "scripts")]; os.chdir(HUB)
import relic_pulls2 as P
page = P.load("relics")["page"]; os.chdir(ROOT)
import region_characters
reg = region_characters.build(); game = json.load(open("engine/data/game.json", encoding="utf-8"))
N, R, AT = 320, 1500, (0, 30, 100, 200, 300)
def call(reqs):
    r = subprocess.run([os.environ.get("BATTLE_CLI", r"sim_port\rust\target\release\battle_cli.exe"), r"engine\data\game.json", r"engine\data\rules.json"], input="\n".join(map(json.dumps, reqs)) + "\n", capture_output=True, text=True, encoding="utf-8"); assert r.returncode == 0, r.stderr[-500:]
    a = [json.loads(x) for x in r.stdout.splitlines()]; assert not any(isinstance(x, dict) and "error" in x for x in a), a[-1]; return a
def whole(player, base, bosses, level, relic_level, ids):
    """{relic: strength of owning it at stars 0-5}; with_relics multiplies by the slot's 20%, so the stats go in divided by it"""
    w, share = game["model"]["survive_w"]["Shushi"], game["model"]["slot_bonus"]; a = call([x for k in range(6) for x in (dict(op="player", player={**player, "relic_star": k}), dict(op="relics", level=relic_level), dict(op="relics", level=relic_level, tasks=True))] + [dict(op="character", cls="Shushi")])
    rel = [{r["id"]: r["stats"] for r in a[j + 1] + a[j + 2]} for j in range(0, 18, 3)]; sheet, keys = a[18][0], [(i, k) for i in ids for k in range(6) if i in rel[k]]; assert all(i in rel[0] for i in ids), "relic without stats"
    sheets = [sheet] + call([dict(op="with_relics", stats=sheet, eff=base, relics=[dict(stats={p: v / share for p, v in rel[k][i].items()})]) for i, k in keys])
    t = call([dict(op="player", player=player)] + [dict(op="ttkttd", cls="Shushi", stats=s, pvp=False, fight=dict(boss=b, level=level, team=False), skills=[10072, 10036, 10075, 10034]) for s in sheets for b in bosses])[1:]; n = len(bosses)
    v = [1e4 * sum(-math.log(k) + w * math.log(d) for k, d in t[j * n:j * n + n]) / n for j in range(len(sheets))]; out = {i: [0.0] * 6 for i in ids}
    for (i, k), x in zip(keys, v[1:]): out[i][k] = x - v[0]
    return out
jobs = [(1, 0), (1, 1), (3, 3), (3, 4)]; bad = 0
for i in map(int, sys.argv[1:] or (1, 3)):
    c = reg.get(i) or reg[str(i)]; isl = page["islands"][i] if isinstance(page["islands"], list) else page["islands"][str(i)]
    player = {**game["player"], "sheet": {**game["player"]["sheet"], **c["stats"]}, "companions": {"pet": {"name": None}, "party": [], "partners": {}, "partner_level": 44}, **{k: c[k] for k in ("level", "subrank", "subrank_idx", "skill_rank", "skill_level")}}
    ps = [p for j, p in jobs if j == i]; ids = [P.G["pools"][p]["id"] for p in ps]
    ask = dict(op="badges", cls="Shushi", relics=[], regions=ids, slots={e: [isl["level"]] * 4 for e in ("Wind", "Water", "Fire", "Light", "Dark")}, first=[302], sets=False, slotting=False, by="power", stats_out=False,
               base=dict(zip(("BaseAttack", "BaseDefence", "BaseMaxHp", "BaseSpeed"), P.C["eff"][i][0])), fights=[dict(boss=int(b), level=c["level"]) for b in isl["bosses"]], horizon=20, far=300, runs=3000)
    t = time.time(); a = call([dict(op="player", player=player), ask])[1]; print(f"island {i}: engine {time.time() - t:.1f} s, relic level {isl['level']}, bosses {isl['bosses']}")
    rows = {x["region"]: x for x in next(b for b in a["badges"] if b["badge"] == 302)["regions"]}
    for p, gid in zip(ps, ids):
        T = P.table(p, i, "Shushi"); full = whole(player, ask["base"], [int(b) for b in isl["bosses"]], c["level"], isl["level"], list(T)); T = {k: (v[0], full[k]) for k, v in T.items()}; rng = random.Random(p * 7 + i); runs = [P.run(p, T, "Epic", N, rng)[0] for _ in range(R)]; curve = {k: (a, b) for k, a, b in rows[gid]["curve"]}
        for n in AT:
            for z, name in ((0, "Power"), (1, "strength")):
                v = [(x[n + 20][z] - x[n][z]) / 20 for x in runs]; m = st.mean(v); se = st.stdev(v) / math.sqrt(R); g = curve[n][z]; s = (g - m) / (se * math.hypot(1, (R / 3000) ** .5)); off = abs(s) > 3.5 and (z == 0 or abs(g / m - 1) > .15); bad += off
                print(f"  {rows[gid]['name']:<17} after {n:>3} {name:<8} prototype {m:8.2f} +- {se:5.2f}   engine {g:8.2f}   {100 * (g / m - 1):+5.1f}%  {s:+.1f} sigma{'  OFF' if off else ''}")
print("Agrees: Power within noise, strength within noise or 15%" if not bad else f"{bad} values differ"); sys.exit(bool(bad))
