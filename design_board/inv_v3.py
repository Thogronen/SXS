# ---------------------------------------------------------------- Inventory
INV = [  # tab, name, quality colour, count, used for
    ("Currency", "Rolla", "#9a958b", "412,300", "gear and relic levels"),
    ("Currency", "Dawnium", "#72a8e0", "1,840", "shop, tools"),
    ("Currency", "Luminium", "#a66ee0", "260", ""),
    ("Material", "Raw Ore", "#9a958b", "18,600", "gear levels"),
    ("Material", "Battle Essence", "#9a958b", "52,400", "skill slots"),
    ("Material", "Chrono Sand", "#9a958b", "3,950", "relic levels"),
    ("Material", "Rare Chrono Sand", "#4a90e2", "120", "relic levels"),
    ("Material", "Depleted Core", "#9a958b", "3", "Elite II needs 5"),
    ("Material", "Copper Rose", "#9a958b", "30", "Elite II"),
    ("Material", "Stellatie", "#a66ee0", "14", ""),
    ("Item", "Iron Hammer", "#9a958b", "25", "Realm: Ironvein Pit"),
    ("Item", "Gold Pickaxe", "#9a958b", "8", "Realm"),
    ("Item", "Sand Shovel", "#9a958b", "12", "Realm"),
    ("Item", "Temporal Crystal", "#e8862e", "6", ""),
]


def inv_tile(tab, n, q, c, use):
    letters = "".join(w[0] for w in n.split()[:2])
    note = f'<span style="font-size:11px;color:{DIM};min-height:15px">{use}</span>'
    return f'''<div style="display:flex;flex-direction:column;align-items:center;gap:5px;padding:10px 8px;border:1px solid {LINE};border-radius:12px;background:{PANEL2};text-align:center">
<span aria-hidden="true" style="width:46px;height:46px;border-radius:10px;border:2px solid {q};background:{q}22;display:flex;align-items:center;justify-content:center;font:700 16px Cinzel">{letters}</span>
<span style="font:600 12px/1.2 Inter;min-height:29px;display:flex;align-items:center">{n}</span>{field(c, 104)}{note}</div>'''


def inventory():
    tabs = "".join(f'<button type="button" style="padding:10px 16px;background:none;border:0;border-bottom:3px solid {GOLD if i == 0 else "transparent"};margin-bottom:-2px;color:{INK if i == 0 else DIM};font:700 15px Inter;cursor:pointer">{t}</button>' for i, t in enumerate(["All", "Currency", "Material", "Item"]))
    tiles = "".join(inv_tile(*x) for x in INV)
    body = f'''{nav("Inventory")}
<main style="max-width:1240px;margin:0 auto;padding:22px 24px 90px;display:flex;flex-direction:column;gap:14px">
<div><h1 style="margin:0;font:700 30px Cinzel,serif">Inventory</h1><p style="margin:4px 0 0;color:{DIM}">Type in what your Inventory holds. The Stamina plan, gear and relic costs and the Map use these counts.</p></div>
<div style="display:flex;flex-wrap:wrap;align-items:center;gap:10px"><div style="display:flex;border-bottom:2px solid {LINE};flex:1 1 400px">{tabs}</div>
<input type="search" placeholder="Find an item" style="flex:0 1 260px;padding:9px 12px;border:1px solid #4a5370;border-radius:10px;background:#0f1219;color:{INK};font:14px Inter">
{chip("Only items the planner uses", True)}</div>
<section aria-label="Items" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px">{tiles}</section>
<p style="margin:0;font-size:12px;color:{DIM}">Last updated today 14:20. Counts you leave empty count as zero. Reading them from a screenshot comes later.</p>
</main>
{fab()}'''
    return page("Inventory", body, 1280, 1000)


