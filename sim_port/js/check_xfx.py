"""PT049 reference check: Rust petrun vs pet_xfx_reference.json (Python pet_model, SKL 50, own-colour rank, level 50, Elite I boss stages)."""
import json, subprocess, os, sys
R = os.getcwd()
ref = json.load(open(sys.argv[1]))
cmd = [R + r'\sim_port\rust\target\release\battle_cli.exe', R + r'\engine\data\game.json', R + r'\engine\data\rules.json', R + r'\sim_port\data\pets.json']
p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=R)
def ask(r): p.stdin.write(json.dumps(r) + "\n"); p.stdin.flush(); return json.loads(p.stdout.readline())
fl = [{"stage": "boss Golem lv44"}, {"stage": "boss Geocrusher (dungeon)"}, {"stage": "boss Golem lv50"}]
bad = 0
for e in ref:
    st = ask({"op": "character", "cls": e["cls"]})[0]
    req = {"op": "petrun", "cls": e["cls"], "stats": st, "fights": fl, "pet": ({"name": e["pet"], "level": 50, "skl": 50, "share": 1.0, "gs": 1.0} if e["pet"] else None)}
    if e["loadout"]: req["loadout"] = e["loadout"]
    got = ask(req)
    if got != e["result"]:
        bad += 1
        print("DIFF", e["cls"], e["pet"], e["loadout"], "\n  rust", got, "\n  py  ", e["result"])
print(f"xfx reference: {len(ref) - bad}/{len(ref)} identical")
p.kill(); sys.exit(1 if bad else 0)
