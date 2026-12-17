# ---------------------------------------------------------------- Map (real Cinder Ridge regions)
MAPDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "map")
MAPS = ["Originisle", "Verdantglade", "Cinder Ridge", "Aqualis", "Loong Haven", "Whaleback", "Aethyris", "Harpadia", "Ignis", "Aeperis"]
MAPPROG = {"Originisle": 100, "Verdantglade": 100, "Cinder Ridge": 21}


def load_map(n):
    m = json.load(open(os.path.join(MAPDIR, f"m{n}.json"), encoding="utf-8"))
    byid = {r["id"]: (int(k), r) for k, r in m["regions"].items()}
    return m, byid


def map_state(m, byid, cleared_max=44, open_max=52, keep_open=()):
    """Example progress: everything reachable up to level cleared_max is cleared."""
    st = {}
    todo = [0]
    while todo:
        i = todo.pop()
        if i in st:
            continue
        k, r = byid[i]
        if r["lvl"] <= cleared_max and i not in keep_open:
            st[i] = "cleared"
            todo += r["adj"]
    for i, (k, r) in byid.items():
        if i in st:
            continue
        if any(st.get(a) == "cleared" for a in r["adj"]) and r["lvl"] <= open_max:
            st[i] = "open"
        else:
            st[i] = "locked"
    return st


def win_pct(lvl):
    return max(4, min(97, round(100 - (lvl - 43) * 9)))


def win_col(w):
    return "#5fc58a" if w >= 70 else "#e2b54a" if w >= 40 else "#e0705c"


def map_svg(n, st, sel=None, wall=None, order=None, width="100%"):
    m, byid = load_map(n)
    w, h, g = m["w"], m["h"], m["grid"]
    key2id = {v[0]: i for i, v in byid.items()}
    runs = {}
    for y in range(h):
        x = 0
        while x < w:
            k = g[y * w + x]
            x0 = x
            while x < w and g[y * w + x] == k:
                x += 1
            if k:
                runs.setdefault(key2id[k], []).append(f"M{x0} {y}h{x - x0}v1h{x0 - x}z")
    # borders between different cells
    hs, vs = [], []
    for y in range(h + 1):
        x = 0
        while x < w:
            a = g[(y - 1) * w + x] if y > 0 else 0
            b = g[y * w + x] if y < h else 0
            if a != b:
                x0 = x
                while x < w and ((g[(y - 1) * w + x] if y > 0 else 0) != (g[y * w + x] if y < h else 0)):
                    x += 1
                hs.append(f"M{x0} {y}h{x - x0}")
            else:
                x += 1
    for x in range(w + 1):
        y = 0
        while y < h:
            a = g[y * w + x - 1] if x > 0 else 0
            b = g[y * w + x] if x < w else 0
            if a != b:
                y0 = y
                while y < h and ((g[y * w + x - 1] if x > 0 else 0) != (g[y * w + x] if x < w else 0)):
                    y += 1
                vs.append(f"M{x} {y0}v{y - y0}")
            else:
                y += 1
    fills = []
    for i, d in runs.items():
        r = byid[i][1]
        s = st[i]
        if s == "cleared":
            c, op = "#4f6a5d", 1
        elif s == "open":
            c, op = win_col(win_pct(r["lvl"])), .55
        else:
            c, op = "#232838", 1
        fills.append(f'<path d="{"".join(d)}" fill="{c}" fill-opacity="{op}"><title>{r["nm"]} · Level {r["lvl"]}</title></path>')
    labels = []
    for i, (k, r) in byid.items():
        x, y = r["cx"], r["cy"]
        s = st[i]
        if s == "open":
            wv = win_pct(r["lvl"])
            labels.append(f'<g><rect x="{x - 9:.1f}" y="{y - 4.6:.1f}" width="18" height="8" rx="4" fill="#11141b" stroke="{win_col(wv)}" stroke-width=".7"/><text x="{x:.1f}" y="{y + 1.6:.1f}" text-anchor="middle" font-size="5.2" font-weight="800" fill="{win_col(wv)}">{wv}%</text></g>')
            if r["tag"] == "Main":
                labels.append(f'<text x="{x:.1f}" y="{y + 9.5:.1f}" text-anchor="middle" font-size="3.6" font-weight="600" fill="#eee9dd" paint-order="stroke" stroke="#11141b" stroke-width="1.2">{r["nm"]}</text>')
        elif r["tag"] == "Main":
            fillc = "#c9d6cf" if s == "cleared" else "#7d8499"
            icon = "✓ " if s == "cleared" else "🔒 "
            labels.append(f'<text x="{x:.1f}" y="{y + 1.2:.1f}" text-anchor="middle" font-size="3.4" font-weight="600" fill="{fillc}" paint-order="stroke" stroke="#11141b" stroke-width="1.1">{icon}{r["nm"]}</text>')
        if order and i in order:
            labels.append(f'<g><circle cx="{x:.1f}" cy="{y - 7:.1f}" r="3.4" fill="{GOLD}"/><text x="{x:.1f}" y="{y - 5.6:.1f}" text-anchor="middle" font-size="3.8" font-weight="800" fill="#14161c">{order[i]}</text></g>')
    ring = ""
    for i, c, wdt in ((sel, "#ffffff", 1.4), (wall, "#e0705c", 1.0)):
        if i is None:
            continue
        ring += f'<path d="{"".join(runs[i])}" fill="none" stroke="{c}" stroke-width="{wdt}" stroke-dasharray="{"" if c == "#ffffff" else "2 1.4"}"/>'
    wl = ""
    if wall is not None:
        r = byid[wall][1]
        wl = f'<g><rect x="{r["cx"] - 14:.1f}" y="{r["cy"] - 15.5:.1f}" width="28" height="7" rx="3.5" fill="#e0705c"/><text x="{r["cx"]:.1f}" y="{r["cy"] - 10.6:.1f}" text-anchor="middle" font-size="4.4" font-weight="800" fill="#14161c">YOUR WALL</text></g>'
    return f'''<svg viewBox="-2 -2 {w + 4} {h + 4}" width="{width}" role="img" aria-label="Map of the regions" style="display:block;font-family:Inter,sans-serif">
<rect x="-2" y="-2" width="{w + 4}" height="{h + 4}" fill="#0c151d"/>
{"".join(fills)}
<path d="{"".join(hs + vs)}" fill="none" stroke="#0c151d" stroke-width=".55"/>
{ring}{"".join(labels)}{wl}
</svg>'''


def map_tabs(active):
    return "".join(f'<button type="button" style="flex:none;display:flex;flex-direction:column;align-items:flex-start;gap:2px;padding:8px 12px;border:1px solid {GOLD if n == active else LINE};border-radius:10px;background:{PANEL2 if n == active else "transparent"};color:{INK if n in MAPPROG else DIM};font:600 13px Inter;cursor:pointer">{n}<span style="font-size:11px;font-weight:500;color:{("#6cbd93" if MAPPROG.get(n) == 100 else GOLD) if n in MAPPROG else DIM}">{(str(MAPPROG[n]) + "% explored") if n in MAPPROG else "🔒 locked"}</span></button>' for n in MAPS)


def legend():
    item = lambda c, t, op=1: f'<span style="display:flex;align-items:center;gap:6px"><span style="width:14px;height:14px;border-radius:4px;background:{c};opacity:{op}"></span>{t}</span>'
    return f'<div style="display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12px;color:{DIM}">{item("#4f6a5d", "Cleared")}{item("#5fc58a", "Open: likely win", .7)}{item("#e2b54a", "Open: close", .7)}{item("#e0705c", "Open: likely loss", .7)}{item("#232838", "Locked")}<span>% = your win chance with your current setup</span></div>'


def mapboard():
    m, byid = load_map(12)
    st = map_state(m, byid)
    opens = [i for i, s in st.items() if s == "open"]
    mains = [i for i in opens if byid[i][1]["tag"] == "Main"]
    wall = min(mains, key=lambda i: win_pct(byid[i][1]["lvl"]) * 100 - i) if mains else None
    sel = 12  # Cinder Ridge V
    r = byid[sel][1]
    wv = win_pct(r["lvl"])
    here = "".join(relic_slot(i) for i in ["61205", "61007", "61108", "61805"])
    comps = "".join(f'<img src="{u(n)}" alt="{n}" title="{n}" style="width:40px;height:40px;border-radius:50%;object-fit:cover;background:{PANEL2}">' for n in ["Killian", "Hermes", "Qin"])
    ups = [("+2 Character Levels", 73), ("Gear to Level 52", 68), ("Horn of Abundance instead of Gold Seeker", 61)]
    upshtml = "".join(f'<div style="display:flex;justify-content:space-between;gap:8px;padding:6px 0;border-top:1px solid {LINE}"><span>{a}</span><b style="color:{win_col(b)}">{b}%</b></div>' for a, b in ups)
    whats = [("Elites", "2"), ("Monster camps", "2"), ("Roaming monsters", "5"), ("Gold Mining", "1"), ("Sand Mining", "2"), ("Chests", "1")]
    whatshtml = "".join(f'<span style="padding:4px 9px;border-radius:999px;background:{PANEL2};font-size:12px">{a} <b>{b}</b></span>' for a, b in whats)
    side = f'''<aside style="flex:0 0 360px;min-width:0;display:flex;flex-direction:column;gap:12px">
<section style="background:{PANEL};border:1px solid {LINE};border-radius:14px;padding:16px 18px">
<div style="display:flex;align-items:baseline;gap:8px"><h2 style="margin:0;font:700 20px Cinzel,serif">{r["nm"]}</h2><span style="margin-left:auto;font-size:12px;color:{DIM}">Main region</span></div>
<div style="display:flex;flex-wrap:wrap;gap:4px 16px;margin:6px 0 12px;font-size:13px;color:{DIM}"><span>Level <b style="color:{INK}">48</b></span><span>Rcmd Power <b style="color:{INK}">107,000</b></span><span>Progress <b style="color:{INK}">0 / 530</b></span></div>
<div style="display:flex;align-items:center;gap:14px;padding:12px;border-radius:12px;background:{win_col(wv)}1f;border:1px solid {win_col(wv)}66">
<div style="font:800 40px Cinzel,serif;color:{win_col(wv)}">{wv}%</div><div style="font-size:13px">likely to win with this setup<div style="font-size:12px;color:{DIM}">Your Power 98,400 · 1,000 simulated fights against its elites</div></div></div>
<div style="display:flex;align-items:center;gap:8px;margin-top:12px">{here}</div>
<div style="display:flex;align-items:center;gap:8px;margin-top:8px">{comps}<a href="#" style="margin-left:auto;font-size:13px">Change setup →</a></div>
</section>
{panel("What raises your chance", upshtml)}
{panel("To enter", f'<div style="display:flex;justify-content:space-between;padding:6px 0;border-top:1px solid {LINE}"><span>Character Level 44</span><b style="color:#6cbd93">✓ 45</b></div>')}
{panel("What is here", f'<div style="display:flex;flex-wrap:wrap;gap:6px">{whatshtml}</div><p style="margin:10px 0 0;font-size:12px;color:{DIM}">Drops: Detached Tail, Chalk Stone Shard</p>')}
<div style="display:flex;gap:8px"><a href="#" style="flex:1;text-align:center;padding:11px;border-radius:10px;background:{GOLD};color:#14161c;font-weight:700">Watch the fight</a><button type="button" style="flex:1;padding:11px;border:1px solid {LINE};border-radius:10px;background:{PANEL2};color:{INK};font:600 14px Inter">Mark as cleared</button></div>
</aside>'''
    body = f'''{nav("Map")}
<main style="max-width:1240px;margin:0 auto;padding:22px 24px 90px;display:flex;flex-direction:column;gap:14px">
<div style="display:flex;flex-wrap:wrap;align-items:flex-end;gap:8px 16px"><h1 style="margin:0;font:700 30px Cinzel,serif">Map</h1>
<span style="color:{DIM}">You are in <b style="color:{INK}">Cinder Ridge IV</b> · Character Level 45 · Power 98,400</span>
<a href="#" style="margin-left:auto;font-size:13px">Set where you are</a></div>
<div style="display:flex;gap:8px;overflow-x:auto;padding-bottom:2px">{map_tabs("Cinder Ridge")}</div>
<div style="display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start">
<section style="flex:1 1 640px;min-width:0;position:relative;background:#0c151d;border:1px solid {LINE};border-radius:16px;overflow:hidden">
{map_svg(12, st, sel=sel, wall=wall)}
<div style="position:absolute;right:12px;top:12px;display:flex;flex-direction:column;gap:6px">{"".join(f'<button type="button" aria-label="{t}" style="width:36px;height:36px;border:1px solid {LINE};border-radius:9px;background:{PANEL};color:{INK};font:700 18px Inter">{s}</button>' for s, t in (("+", "Zoom in"), ("−", "Zoom out")))}</div>
<div style="position:absolute;left:12px;top:12px;display:flex;gap:4px;padding:3px;border-radius:10px;background:{PANEL}">{"".join(f'<button type="button" style="padding:6px 10px;border:0;border-radius:7px;background:{INK if i == 0 else "transparent"};color:{BG if i == 0 else DIM};font:600 12px Inter">{t}</button>' for i, t in enumerate(["Win chance", "Region level", "What opens it"]))}</div>
</section>
{side}
</div>
{legend()}
<p style="margin:0;font-size:12px;color:{DIM}">Region shapes, names, levels and Rcmd Power are the game's own. Which regions are cleared, the win chances and your Power are examples.</p>
</main>
{fab()}'''
    return page("Map", body, 1280, 1120)


# ---------------------------------------------------------------- Simulator: same map, clears by itself
def simboard():
    m, byid = load_map(12)
    st = map_state(m, byid, cleared_max=48, open_max=56)
    # order in which the sim cleared regions beyond level 44 (example)
    seq = sorted([i for i, s in st.items() if s == "cleared" and byid[i][1]["lvl"] > 44], key=lambda i: (byid[i][1]["lvl"], i))
    order = {i: n + 1 for n, i in enumerate(seq)}
    log = [("Day 9 · 07:10", "Cleared Cinder Ridge V", "win 71%"), ("Day 9 · 06:30", "Gear to Level 52", "18,400 Raw Ore"),
           ("Day 8 · 21:00", "Character Level 47", ""), ("Day 8 · 12:40", "Waited: Fortburg at 38%", "push tomorrow"),
           ("Day 8 · 08:15", "Cleared Cinder Ridge IV", "win 83%"), ("Day 7 · 19:30", "Relic: Blight Casket to 5★", "")]
    loghtml = "".join(f'<div style="display:grid;grid-template-columns:96px minmax(0,1fr);gap:2px 8px;padding:7px 0;border-top:1px solid {LINE};font-size:13px"><span style="color:{DIM};font-size:12px">{t}</span><span>{a}{f" <span style=color:{DIM}>· {b}</span>" if b else ""}</span></div>' for t, a, b in log)
    tiles = "".join(f'<div style="flex:1 1 120px;min-width:0;padding:10px 12px;border:1px solid {LINE};border-radius:12px;background:{PANEL}"><div style="font-size:11px;color:{DIM}">{a}</div><div style="font:700 18px Inter">{b}</div><div style="font-size:11px;color:{"#6cbd93" if c.startswith("+") else DIM}">{c}</div></div>' for a, b, c in [("Day", "9 of 30", ""), ("Character Level", "47", "+2"), ("Power", "104,800", "+6,400"), ("Stamina", "86 / 300", "+5 an hour"), ("Raw Ore", "2,150", "−16,450"), ("Rolla", "198,600", "−213,700")])
    controls = f'''<div style="display:flex;flex-wrap:wrap;align-items:center;gap:10px;padding:12px 14px;background:{PANEL};border:1px solid {LINE};border-radius:14px">
<button type="button" aria-label="Back one day" style="width:40px;height:40px;border:1px solid {LINE};border-radius:10px;background:{PANEL2};color:{INK};font-size:16px">⏮</button>
<button type="button" aria-label="Pause" style="width:48px;height:48px;border:0;border-radius:50%;background:{GOLD};color:#14161c;font-size:18px">❚❚</button>
<button type="button" aria-label="Forward one day" style="width:40px;height:40px;border:1px solid {LINE};border-radius:10px;background:{PANEL2};color:{INK};font-size:16px">⏭</button>
<div style="flex:1 1 300px;min-width:0;position:relative;height:8px;border-radius:4px;background:{PANEL2}"><div style="width:30%;height:100%;border-radius:4px;background:{GOLD}"></div><div style="position:absolute;left:30%;top:50%;transform:translate(-50%,-50%);width:18px;height:18px;border-radius:50%;background:{INK};border:3px solid {GOLD}"></div><div style="position:absolute;left:20%;top:-6px;width:2px;height:20px;background:#72a8e0" title="You today"></div></div>
<span style="font-size:13px;color:{DIM}">Speed</span>{"".join(chip(s, s == "1 day/s") for s in ["1 day/s", "1 week/s"])}
<label style="display:flex;align-items:center;gap:6px;font-size:13px;color:{DIM}">Plan {select("Balanced", 130)}</label></div>'''
    body = f'''{nav("Simulator")}
<main style="max-width:1240px;margin:0 auto;padding:22px 24px 40px;display:flex;flex-direction:column;gap:14px">
<div style="display:flex;flex-wrap:wrap;align-items:flex-end;gap:8px 16px"><h1 style="margin:0;font:700 30px Cinzel,serif">Simulator</h1>
<span style="color:{DIM}">Your character plays itself from today with the chosen plan. Watch only.</span></div>
{controls}
<div style="display:flex;gap:10px;flex-wrap:wrap">{tiles}</div>
<div style="display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start">
<section style="flex:1 1 640px;min-width:0;background:#0c151d;border:1px solid {LINE};border-radius:16px;overflow:hidden">{map_svg(12, st, order=order)}</section>
<aside style="flex:0 0 360px;min-width:0;display:flex;flex-direction:column;gap:12px">
{panel("What happened", loghtml)}
{panel("Compared with you", f'<p style="margin:0;font-size:13px">The blue mark on the timeline is you today (day 6). By day 6 the plan had cleared <b>2 more regions</b> than you have.</p>')}
</aside></div>
{legend()}
<p style="margin:0;font-size:12px;color:{DIM}">Gold numbers: the order the plan cleared regions in. Same map and same win chances as the Map page. All numbers are examples.</p>
</main>'''
    return page("Simulator", body, 1280, 1120)


