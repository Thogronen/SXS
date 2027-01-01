"""Is everything upgraded as far as the season allows? From C:\\Github\\SXS: python plans/checks/maxed.py plan.json out.json [days before the season's end]
Per season: level reached / highest level the season allows, and how many more levels what is left over could buy (each system on its own)."""
import sys,json;sys.path.insert(0,"scripts")
import year
from year_calc.tables import M,RANKS
o=json.load(open(sys.argv[1],encoding="utf-8"));D=json.load(open(sys.argv[2],encoding="utf-8"))["days"];back=int(sys.argv[3]) if len(sys.argv)>3 else 0
c=year.build(o["base"],o["cfg"]);sid={s["season"]:s for s in M["seasons"]}
NAMES={"1":"Rolla","41400":"Chrono Sand","41300":"Raw Ore","42200":"Battle Essence","1500":"Treats"}
def more(lad,at,top,have):
    have=dict(have);n=0;short=None
    for st in lad.steps[at-lad.start:top-lad.start]:
        bad=[k for k,v in st.cost.items() if have.get(str(k),0)<v]
        if bad: short=bad[0];break
        for k,v in st.cost.items(): have[str(k)]-=v
        n+=1
    return n,short
def val(x,i): return x[min(max(i,0),len(x)-1)]
for s,(a,e) in sorted(year.tables.season_bounds().items()):
    if e>c.last: break
    d=e-back;x=D[str(d)];L=x["levels"];r=next(q for q in RANKS if q["sub"]==sid[s]["sub"])
    sl=int(L.get(f"season {s} level",0))
    print(f"season {s} day {d}: rank {RANKS[int(L['rank'])]['name']} (season's last {r['name']}), Power {x['power']/1e6:.1f}M | "+", ".join(f"{n} {x['have'].get(k,0):,.0f}" for k,n in NAMES.items()))
    for key,cap in (("level",r["level_limit"]),("gear",r["equip_cap"]),("skill",r["skill_cap"]),("relic",r["relic_cap"]),("pet",r["pet_cap"])):
        name=next((n for n in (key,"companion","treats") if n in c.ladders),None);t=""
        if name:
            at=int(L[name]);n,sh=more(c.ladders[name],at,cap,x["have"]);t=f"{at}/{cap} (+{n}, short of {sh})"
        k=f"season {s} {key}";at=int(L[k])
        lim=len(c.ladders[k].steps) if key=="level" else min(len(c.ladders[k].steps),int(val(sid[s][{"gear":"equip"}.get(key,key)+"_cap"],sl)))
        n,sh=more(c.ladders[k],at,lim,x["have"]);print(f"   {key:6s} base {t:42s} season {at}/{lim} (+{n}, short of {sh})")
c.strength.close()
