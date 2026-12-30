"""Lifetime Primostars at every season end of saved plans. From C:\\Github\\SXS: python plans/checks/stars.py plan.json [last day]
For a file of win.py (no account in it) the account of plans/sorcerer_plan.json is used."""
import sys,json;sys.path.insert(0,"scripts")
import year
from year_calc.tables import M
f=sys.argv[1];o=json.load(open(f,encoding="utf-8"));b=o if "base" in o else {**json.load(open("plans/sorcerer_plan.json",encoding="utf-8")),"asks":o["asks"]}
p=o.get("plan",o);last=int(sys.argv[2]) if len(sys.argv)>2 else o["last"]
c=year.build(b["base"],{**b["cfg"],"days":last});year.raise_gates(c,b["asks"]);c.checking=False
q=c.play(year.search.carry(p,c))["path"];cost=[x[1] for x in M["astral_ladder"]]
for s,(a,e) in sorted(year.tables.season_bounds().items()):
    if e>last: break
    al=int(q[e]["levels"]["astral"]);print(f.split("/")[-1],f"season {s} day {e}: Primostars {sum(cost[:al])+q[e]['have'].get(61,0):.0f}, Astral Pact {al}, Season Level {q[e]['levels'].get(f'season {s} level')}, Power {q[e]['power']/1e6:.2f}M",flush=True)
c.strength.close()
