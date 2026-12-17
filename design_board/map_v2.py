# ---------------------------------------------------------------- Map
def mapboard():
    state = ["Cleared", "Current", "Next", "Locked", "Locked", "Locked", "Locked", "Locked"]
    col = {"Cleared": "#6cbd93", "Current": GOLD, "Next": "#72a8e0", "Locked": "#5a6078"}
    def reg(i):
        n, es, lv = REGIONS[i]
        s = state[i]
        on = i == 2
        icons = "".join(elic(e, 12) for e in es)
        return f'''<button type="button" style="display:flex;align-items:center;gap:10px;width:100%;padding:10px 12px;border:1px solid {GOLD if on else LINE};border-radius:12px;background:{PANEL2 if on else "transparent"};color:{INK};font:14px Inter;text-align:left;cursor:pointer">
<span style="width:30px;height:30px;flex:none;border-radius:50%;border:2px solid {col[s]};display:flex;align-items:center;justify-content:center;font:700 13px Cinzel">{i + 1}</span>
<span style="flex:1;min-width:0"><b style="display:block">{n}</b><span style="font-size:12px;color:{col[s]}">{s}</span></span><span style="display:flex;gap:2px">{icons}</span></button>'''
    regions = "".join(reg(i) for i in range(len(REGIONS)))
    req = [("Character Level", "50", "45", False), ("Rank", "Elite II", "Elite I", False), ("Cinder Ridge story", "cleared", "cleared", True)]
    reqhtml = "".join(f'<div style="display:grid;grid-template-columns:minmax(0,1fr) 90px 90px 24px;gap:8px;align-items:center;padding:8px 0;border-top:1px solid {LINE}"><span>{a}</span><span>{b}</span><span style="color:{DIM}">{c}</span><span style="color:{"#6cbd93" if ok else GOLD};font-weight:800">{"✓" if ok else "✗"}</span></div>' for a, b, c, ok in req)
    bosses = [("Tidewarden", "Water", "52,000", 71), ("Reef Colossus", "Physical", "58,500", 44), ("Abyssal Maw", "Dark", "61,000", 30)]
    grid = "display:grid;grid-template-columns:26px minmax(0,1fr) 100px 120px;gap:10px;align-items:center"
    bar = lambda w: f'<span style="display:flex;align-items:center;gap:6px"><span style="flex:1;height:8px;border-radius:4px;background:{PANEL2};overflow:hidden"><span style="display:block;width:{w}%;height:100%;background:{"#6cbd93" if w >= 60 else GOLD if w >= 40 else "#e0705c"}"></span></span><b style="width:36px;text-align:right">{w}%</b></span>'
    bhtml = "".join(f'<div style="{grid};padding:9px 0;border-top:1px solid {LINE}">{elic(e, 17)}<span>{n}</span><span>{p}</span>{bar(w)}</div>' for n, e, p, w in bosses)
    bring = "".join(relic_slot(i) for i in ["61007", "61205", "61108", "61405"])
    party = "".join(f'<span style="display:flex;flex-direction:column;align-items:center;gap:3px;font-size:11px"><img src="{u(n)}" alt="" style="width:46px;height:46px;border-radius:50%;object-fit:cover;background:{PANEL2}">{n}</span>' for n in ["Killian", "Hermes", "Qin"])
    body = f'''{nav("Map")}
<main style="max-width:1240px;margin:0 auto;padding:22px 24px 90px;display:flex;flex-direction:column;gap:16px">
<div><h1 style="margin:0;font:700 30px Cinzel,serif">Map</h1><p style="margin:4px 0 0;color:{DIM}">Pick a region to see what it takes to enter and how your character does against its bosses.</p></div>
<div style="display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start">
<nav aria-label="Regions" style="flex:0 1 300px;min-width:240px;display:flex;flex-direction:column;gap:6px">{regions}</nav>
<div style="flex:1 1 560px;min-width:0;display:flex;flex-direction:column;gap:16px">
{panel("3 · Aqualis", f'<div style="display:grid;grid-template-columns:minmax(0,1fr) 90px 90px 24px;gap:8px;font-size:12px;color:{DIM}"><span>To enter</span><span>Needed</span><span>You</span><span></span></div>{reqhtml}')}
{panel("Bosses", f'<div style="{grid};font-size:12px;color:{DIM}"><span></span><span>Boss</span><span>Rcmd Power</span><span>Your win chance</span></div>{bhtml}<p style="margin:10px 0 0;font-size:12px;color:{DIM}">Win chance: how often you win in 1,000 simulated fights with your stats, relics and companions below. Crits, blocks and dodges are rolled, so it is a percentage.</p>')}
{panel("Best setup for these bosses", f'<div style="display:flex;flex-wrap:wrap;gap:24px;align-items:flex-end"><div><div style="font-size:12px;color:{DIM};margin-bottom:6px">Relics</div><div style="display:flex;gap:8px">{bring}</div></div><div><div style="font-size:12px;color:{DIM};margin-bottom:6px">Companions</div><div style="display:flex;gap:12px">{party}</div></div><a href="#" style="margin-left:auto;padding:11px 16px;border-radius:10px;background:{GOLD};color:#14161c;font-weight:700">Watch the fight</a></div>')}
</div></div>
<p style="margin:0;font-size:12px;color:{DIM}">Boss names here are placeholders; the real page uses the game's monster names.</p>
</main>
{fab()}'''
    return page("Map", body, 1280, 1000)


# ---------------------------------------------------------------- Stamina pop-up on a phone
def daily():
    body = f'''{nav("Relics", True)}
<main style="padding:16px;display:flex;flex-direction:column;gap:12px;opacity:.35">
<h1 style="margin:0;font:700 24px Cinzel,serif">Relic tier list</h1>
<div style="height:120px;border-radius:14px;background:{PANEL}"></div><div style="height:300px;border-radius:14px;background:{PANEL}"></div></main>
{popover(True)}{fab(True)}'''
    return page("Stamina pop-up (phone)", body, 390, 844, fluid=False)


