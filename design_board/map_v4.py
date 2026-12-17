REQ = json.load(open("C:/Github/SXS/data/entities/region_requirements.json", encoding="utf-8"))["regions"]
POWER = 98400   # example Power of the player
LEVEL = 45      # example Character Level
CLEARED, OPEN, HIDDEN = "#62c77e", "#2c5a40", "#2a2e39"


def map_state(m, byid, cleared_max=46):
    """Example progress: reachable regions up to cleared_max are cleared, their neighbours are visible but not cleared."""
    st, todo = {}, [0]
    while todo:
        i = todo.pop()
        if i in st:
            continue
        if byid[i][1]["lvl"] <= cleared_max:
            st[i] = "cleared"
            todo += byid[i][1]["adj"]
    for i, (k, r) in byid.items():
        if i not in st:
            st[i] = "open" if any(st.get(a) == "cleared" for a in r["adj"]) else "hidden"
    return st


def rinfo(n, i):
    q = REQ.get(f"{n}:{i}", {})
    cr = q.get("recommended_cr")
    block = ""
    if q.get("limit_level", 0) > LEVEL:
        block = f"Needs Lv {q['limit_level']}"
    elif q.get("open_requirement", "").startswith("story"):
        block = "Needs story"
    g = q.get("gates", "")
    if "Gateway Key" in g:
        block = block or "Needs Gateway Key"
    elif "Golden Beetle" in g:
        block = block or "Needs Golden Beetle"
    return cr, block


def win_of(cr):
    if not cr:
        return 100
    ratio = POWER / cr
    return 100 if ratio >= .97 else max(3, round(100 * (ratio - .6) / .37))


def kfmt(v):
    return f"{v / 1000:.1f}K".replace(".0K", "K") if v < 100000 else f"{v / 1000:.0f}K"


def map_svg(n, st, sel=None, order=None, width="100%"):
    m, byid = load_map(n)
    w, h, g = m["w"], m["h"], m["grid"]
    key2id = {v[0]: i for i, v in byid.items()}
    cell = lambda x, y: g[y * w + x] if 0 <= x < w and 0 <= y < h else 0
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
    segs = []
    for y in range(h + 1):
        x = 0
        while x < w:
            if cell(x, y - 1) != cell(x, y):
                x0 = x
                while x < w and cell(x, y - 1) != cell(x, y):
                    x += 1
                segs.append(f"M{x0} {y}h{x - x0}")
            else:
                x += 1
    for x in range(w + 1):
        y = 0
        while y < h:
            if cell(x - 1, y) != cell(x, y):
                y0 = y
                while y < h and cell(x - 1, y) != cell(x, y):
                    y += 1
                segs.append(f"M{x} {y0}v{y - y0}")
            else:
                y += 1
    col = {"cleared": CLEARED, "open": OPEN, "hidden": HIDDEN}
    fills = "".join(f'<path d="{"".join(d)}" fill="{col[st[i]]}"><title>{byid[i][1]["nm"]}</title></path>' for i, d in runs.items())
    # connections between regions (from the game's region adjacency)
    links, seen = [], set()
    for i, (k, r) in byid.items():
        for a in r["adj"]:
            if a not in byid or (a, i) in seen:
                continue
            seen.add((i, a))
            b = byid[a][1]
            lit = st[i] != "hidden" and st[a] != "hidden"
            links.append(f'<line x1="{r["cx"]:.1f}" y1="{r["cy"]:.1f}" x2="{b["cx"]:.1f}" y2="{b["cy"]:.1f}" stroke="{"#fff3c4" if lit else "#ffffff"}" stroke-opacity="{.75 if lit else .22}" stroke-width="{.55 if lit else .35}" stroke-dasharray="{"" if lit else "1.2 1"}"/>')
    labels = []
    for i, (k, r) in byid.items():
        x, y = r["cx"], r["cy"]
        cr, block = rinfo(n, i)
        dot = {"cleared": "#eafff0", "open": GOLD, "hidden": "#8a90a3"}[st[i]]
        lines = [(r["nm"], 2.5, 700, "#ffffff")]
        if cr:
            lines.append(("⚔ " + kfmt(cr), 2.1, 600, "#e9e4d6"))
        if st[i] != "cleared":
            if block:
                lines.append((block, 2.0, 700, "#ff9a86"))
            else:
                wv = win_of(cr)
                if wv < 100:
                    lines.append((f"{wv}% to win", 2.1, 800, "#ffcf6a" if wv >= 40 else "#ff9a86"))
        t = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.1" fill="{dot}" stroke="#0c151d" stroke-width=".4"/>'
        yy = y + 3.6
        for txt, fs, fw, c in lines:
            t += f'<text x="{x:.1f}" y="{yy:.1f}" text-anchor="middle" font-size="{fs}" font-weight="{fw}" fill="{c}" paint-order="stroke" stroke="#0c151d" stroke-width=".8">{txt}</text>'
            yy += fs + .5
        if order and i in order:
            t += f'<g><circle cx="{x - 3.2:.1f}" cy="{y - 2.4:.1f}" r="2" fill="{GOLD}"/><text x="{x - 3.2:.1f}" y="{y - 1.6:.1f}" text-anchor="middle" font-size="2.3" font-weight="800" fill="#14161c">{order[i]}</text></g>'
        labels.append(t)
    ring = ""
    if sel is not None:
        kk = byid[sel][0]
        seg = [f"M{x} {y}h1" for y in range(h + 1) for x in range(w) if (cell(x, y - 1) == kk) != (cell(x, y) == kk)]
        seg += [f"M{x} {y}v1" for x in range(w + 1) for y in range(h) if (cell(x - 1, y) == kk) != (cell(x, y) == kk)]
        ring = f'<path d="{"".join(seg)}" fill="none" stroke="#ffffff" stroke-width=".9" stroke-linecap="square"/>'
    r0 = byid[0][1]
    entry = f'<g><text x="{r0["cx"]:.1f}" y="{r0["cy"] - 6:.1f}" text-anchor="middle" font-size="2.4" font-weight="800" fill="{GOLD}" paint-order="stroke" stroke="#0c151d" stroke-width=".8">▼ from Verdantglade</text></g>'
    return f'''<svg viewBox="-2 -2 {w + 4} {h + 4}" width="{width}" role="img" aria-label="Map of the regions" style="display:block;font-family:Inter,sans-serif">
<rect x="-2" y="-2" width="{w + 4}" height="{h + 4}" fill="#0c151d"/>
{fills}
<path d="{"".join(segs)}" fill="none" stroke="#0c151d" stroke-width=".5"/>
{"".join(links)}{ring}{"".join(labels)}{entry}
</svg>'''


def map_tabs(active):
    return "".join(f'<button type="button" style="flex:none;display:flex;flex-direction:column;align-items:flex-start;gap:2px;padding:8px 12px;border:1px solid {GOLD if n == active else LINE};border-radius:10px;background:{PANEL2 if n == active else "transparent"};color:{INK if n in MAPPROG else DIM};font:600 13px Inter;cursor:pointer">{n}<span style="font-size:11px;font-weight:500;color:{("#6cbd93" if MAPPROG.get(n) == 100 else GOLD) if n in MAPPROG else DIM}">{(str(MAPPROG[n]) + "% explored") if n in MAPPROG else "not reached"}</span></button>' for n in MAPS)


def legend():
    item = lambda c, t: f'<span style="display:flex;align-items:center;gap:6px"><span style="width:14px;height:14px;border-radius:4px;background:{c}"></span>{t}</span>'
    return f'''<div style="display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12px;color:{DIM}">{item(CLEARED, "Cleared")}{item(OPEN, "Reachable, not cleared")}{item(HIDDEN, "Not reached yet")}
<span>⚔ Rcmd Power</span><span style="color:#ff9a86">Needs …: what blocks it</span><span style="color:#ffcf6a">% to win: only shown when you would not clear it for sure</span><span>Lines: which regions connect</span></div>'''


def region_panel(n, i, byid, st):
    r = byid[i][1]
    cr, block = rinfo(n, i)
    q = REQ.get(f"{n}:{i}", {})
    wv = win_of(cr)
    sup = r.get("sup", {})
    names = {"elite": "Elites", "boss": "Bosses", "camp": "Monster camps", "public_mob": "Roaming monsters", "tap_small_gold": "Gold Mining", "tap_small_iron": "Iron Mining", "tap_small_sand": "Sand Mining", "chest_S": "Chests", "chest_M": "Chests", "minion": "Monster groups"}
    whats = "".join(f'<span style="padding:4px 9px;border-radius:999px;background:{PANEL2};font-size:12px">{names[k]} <b>{v[0]}</b></span>' for k, v in sup.items() if k in names)
    verdict = (f'<b style="color:#6cbd93">You clear this</b> with your current setup.' if wv == 100 else f'<b style="color:#ffcf6a">{wv}% to win</b> with your current setup. <a href="#">What raises it →</a>')
    neigh = ", ".join(byid[a][1]["nm"] for a in r["adj"] if a in byid)
    return f'''<div style="display:flex;flex-wrap:wrap;gap:16px">
<section style="flex:2 1 460px;min-width:0;background:{PANEL};border:1px solid {LINE};border-radius:14px;padding:16px 18px">
<div style="display:flex;align-items:baseline;gap:10px"><h2 style="margin:0;font:700 20px Cinzel,serif">{r["nm"]}</h2><span style="font-size:12px;color:{DIM}">{r["tag"]} region</span></div>
<div style="display:flex;flex-wrap:wrap;gap:4px 18px;margin:6px 0 10px;font-size:13px;color:{DIM}"><span>Level <b style="color:{INK}">{r["lvl"]}</b></span><span>Rcmd Power <b style="color:{INK}">{cr:,}</b></span><span>Your Power <b style="color:{INK}">{POWER:,}</b></span><span>Progress <b style="color:{INK}">0 / {q.get("progress_total", 0)}</b></span></div>
<p style="margin:0 0 10px;font-size:14px">{verdict}</p>
<div style="display:flex;flex-wrap:wrap;gap:6px">{whats}</div>
<p style="margin:10px 0 0;font-size:12px;color:{DIM}">Connects to: {neigh}</p></section>
<section style="flex:1 1 300px;min-width:0;display:flex;flex-direction:column;gap:8px;background:{PANEL};border:1px solid {LINE};border-radius:14px;padding:16px 18px">
<b>To enter</b><div style="display:flex;justify-content:space-between;padding:6px 0;border-top:1px solid {LINE}"><span>Character Level {q.get("limit_level") or "-"}</span><b style="color:#6cbd93">✓ {LEVEL}</b></div>
<div style="display:flex;gap:8px;margin-top:auto"><a href="#" style="flex:1;text-align:center;padding:11px;border-radius:10px;background:{GOLD};color:#14161c;font-weight:700">Watch the fight</a><button type="button" style="flex:1;padding:11px;border:1px solid {LINE};border-radius:10px;background:{PANEL2};color:{INK};font:600 14px Inter">Mark as cleared</button></div></section>
</div>'''


def mapboard():
    m, byid = load_map(12)
    st = map_state(m, byid)
    sel = 12
    body = f'''{nav("Map")}
<main style="max-width:1240px;margin:0 auto;padding:22px 24px 90px;display:flex;flex-direction:column;gap:14px">
<div style="display:flex;flex-wrap:wrap;align-items:flex-end;gap:8px 16px"><h1 style="margin:0;font:700 30px Cinzel,serif">Map</h1>
<span style="color:{DIM}">You are in <b style="color:{INK}">Cinder Ridge IV</b> · Character Level {LEVEL} · Power {POWER:,}</span>
<a href="#" style="margin-left:auto;font-size:13px">Set where you are</a></div>
<div style="display:flex;gap:8px;overflow-x:auto;padding-bottom:2px">{map_tabs("Cinder Ridge")}</div>
<section style="position:relative;background:#0c151d;border:1px solid {LINE};border-radius:16px;overflow:hidden">
{map_svg(12, st, sel=sel)}
<div style="position:absolute;right:12px;top:12px;display:flex;flex-direction:column;gap:6px">{"".join(f'<button type="button" aria-label="{t}" style="width:36px;height:36px;border:1px solid {LINE};border-radius:9px;background:{PANEL};color:{INK};font:700 18px Inter">{s}</button>' for s, t in (("+", "Zoom in"), ("−", "Zoom out")))}</div>
</section>
{legend()}
{region_panel(12, sel, byid, st)}
<p style="margin:0;font-size:12px;color:{DIM}">Region shapes, names, links, levels, Rcmd Power and blocks are the game's own. Which regions are cleared and the win chances are examples.</p>
</main>
{fab()}'''
    return page("Map", body, 1280, 1500)


def simboard():
    m, byid = load_map(12)
    st = map_state(m, byid, cleared_max=50)
    seq = sorted([i for i, s in st.items() if s == "cleared" and byid[i][1]["lvl"] > 46], key=lambda i: (byid[i][1]["lvl"], i))
    order = {i: n + 1 for n, i in enumerate(seq)}
    log = [("Day 9 · 07:10", "Cleared Cinder Ridge VI", ""), ("Day 9 · 06:30", "Gear to Level 52", "18,400 Raw Ore"),
           ("Day 8 · 21:00", "Character Level 47", ""), ("Day 8 · 12:40", "Waited: Cinder Ridge VII at 38%", "push tomorrow"),
           ("Day 8 · 08:15", "Cleared Cinder Ridge V", ""), ("Day 7 · 19:30", "Relic: Blight Casket to 5★", "")]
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
<section style="background:#0c151d;border:1px solid {LINE};border-radius:16px;overflow:hidden">{map_svg(12, st, order=order)}</section>
{legend()}
<div style="display:flex;flex-wrap:wrap;gap:16px">
<div style="flex:2 1 460px;min-width:0">{panel("What happened", loghtml)}</div>
<div style="flex:1 1 300px;min-width:0">{panel("Compared with you", f'<p style="margin:0;font-size:13px">The blue mark on the timeline is you today (day 6). By day 6 the plan had cleared <b>2 more regions</b> than you have.</p>')}</div>
</div>
<p style="margin:0;font-size:12px;color:{DIM}">Gold numbers: the order the plan cleared regions in. Same map as the Map page. All numbers are examples.</p>
</main>'''
    return page("Simulator", body, 1280, 1500)


