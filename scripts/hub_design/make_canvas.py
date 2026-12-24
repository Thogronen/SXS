"""Write out_canvas/project/canvas.json (Design canvas index) from the board rows in gen.py."""
import json, os, sys
sys.argv = [sys.argv[0], '--canvas']
import gen, core

NOTES = {
 'Airship posters': ('pink', "Airship posters\n\nSix banner cards on the game's own art, behind the real ship frame.\n• Headline on top, details scroll in the strip\n• Strip colour: blue plan, yellow do this first, red ends or changes soon\n\nEvery line is the progression engine's own output (free-to-play Mage run). Only real cut-offs carry a time. The wording is a first draft. The poster art is a backdrop: it is not tied to the event or island named on the card."),
 'Home one screen': ('pink', "Home (newest)\n\nLeft: your picture, class, gear, and techniques beside charms like in the game.\nRight: today's targets in order. Tap one for its steps, also in order.\nTop left: search, wiki (book) and map (portal). The owl also opens the wiki.\n\n• Timers over the Cart and Bed say when to collect. At zero: a Collect button, plus the game's own bubbles or gold. Tap a timer to see its other state (night shows the Cart ready)\n• The airship takes turns: today's plan, what to leave alone for now, what ends soon\n• Names show briefly when the page opens. The tag button top right keeps them on\n• Pointing at things only lights them up. Custom animations come later\n• Airship, tree and owl move slightly. The strip on the airship loops without a gap\n\nTargets follow the engine's day 12 (free-to-play Mage). Stamina amounts assume you start with none of the material and leave out what the Cart gives. The Cart's time left is an example. Power, gear and skills are examples."),
 'Home on a phone': ('pink', "Home on a phone (new)\n\nIt opens on the airship, so today's message is the first thing you see. Swipe the island for the rest.\n\n• Names show briefly when you open the page and while you swipe. The tag button top right keeps them on\n• Targets are cards: swipe for the next one\n• Tap the bar at the bottom for gear, techniques and charms\n• Tap the sun or moon for day or night\n\nTap a timer to see its other state."),
 'Design system': ('green', "Design system (look G, dark G12)\n\n• Graphite bars, light panels, one lime accent for 'active'\n• Quality frames use the in-game names: Common, Rare, Epic, Legendary, Mythic, Divine, Chroma\n• Dish rings: 50 segments, as in the game, with a +n chip past 50\n• Only figures we guessed carry the 'assumed' marker; table values carry nothing\n• Text is 10px or larger everywhere"),
 'Classes': ('yellow', "Classes\n\nShown: tier grid of the 7 kits × 4 modes on the current island, your kit across islands, and the rank-tier stat breakpoints (Crit you need, Block Pierce) from the stage tables.\n\nAssumed: tier cells that come from placeholder sim results are marked; the stat priority order is a proposal."),
 'Relics': ('yellow', "Relics\n\nShown: relic tier list for your class (S to C), best relic per element, star curve of the selected relic; set view for the current island's pool with how many of each set you own.\n\nAssumed: relic scores are model values and are marked; ownership on the set board is example data."),
 'Pets': ('pink', "Pets\n\nTap the tree on the home and you stand in front of it, with your lineup on the grass.\n\n• Click one of the four spots on the grass to choose who stands there\n• Pets: the tier list per island. A pet only shows up once you can get it there. White cards are yours, the border is the rarity, the small icon is its food. Click a card for the full page\n• Upgrades: pick a level or an amount of materials\n• Summon: practice pulls at the real odds\n\nTiers are estimates from the fight model (Sorcerer, each island's bosses, pets at that island's level cap, skill colour as you first get it). When Pandarial, Prismora and Hexitty arrive is assumed. Your pets and their levels are examples. Upgrades doesn't follow a changed lineup yet, and the practice pulls leave out the guaranteed pulls."),
 'Gear': ('yellow', "Gear\n\nShown: sets for your kit with rank chips and your five pieces; upgrade board with an ordered priority table (Attack gain per 1,000 Raw Ore, costs from tables), resonance, 'keep up with your level', and pieces against level caps.\n\nAssumed: nothing marked; the loadout is example data."),
 'Skills': ('yellow', "Skills (same data and logic, new look)\n\nShown: Techniques and Charms you own with rank pips, level and equipped badges, a selected-skill panel with steppers; Technique sets ranked for a situation.\n\nAssumed: the Power figure is marked; win rates on the sets board are labelled example results."),
 'Map & Dishes': ('orange', "Map & Dishes\n\nThe map, gather and dish-tracking screens are already designed on the 'World map design' canvas: rows G10 (style G) and G12 (dark). They follow this design system, so they are not copied here.\n\nThe dish ring component on the Components boards is the same one."),
 'Wishes & Gachas': ('yellow', "Wishes & Gachas\n\nShown: skill wish odds for Stellatie and Covenite with shards per wish, a wish planner (expected results and Legendary chance for N wishes), other gachas; Aeonic Gacha badge odds, 17 pools by island, and pull-or-save advice.\n\nAssumed: nothing marked; all odds are from tables. Owned count is example data."),
 'Profile': ('yellow', "Profile (overview only)\n\nShown: character card, one card per page with how filled in it is (each opens its page), export and import JSON; inventory of the 22 items the hub uses; first-run setup dialog (class, kit, level, island).\n\nAssumed: island guessed from level is marked until confirmed. All counts are example data."),
}

def build():
    rows = gen.rows()
    # insert a note-only Map & Dishes row after Skills
    out_rows = []
    for t, items in rows:
        out_rows.append((t, items))
        if t == 'Skills':
            out_rows.append(('Map & Dishes', []))
    boards, order, notes, norder = {}, [], {}, []
    y = 0
    for i, (t, items) in enumerate(out_rows):
        x = 0; hmax = 0
        for f, bt, _, w, h in items:
            boards[f] = {'x': x, 'y': y, 'w': w, 'h': h, 'title': bt, 'expand': 'fill'}
            order.append(f); x += w + 80; hmax = max(hmax, h)
        fill, text = NOTES[t]
        nw = 560
        notes[f't{i}'] = {'kind': 'title1', 'text': t, 'x': 0, 'y': y - 260, 'w': 240, 'maxW': max(x, 2000)}
        notes[f'n{i}'] = {'fill': fill, 'text': text, 'x': x, 'y': y, 'w': nw}
        norder += [f't{i}', f'n{i}']
        y += max(hmax, 420) + 120 + 260
    c = {'v': 3, 'title': 'SxS hub design', 'attachments': {}, 'createdOnFiles': {'at': '2026-12-21T12:00:00Z', 'v': 1},
         'designSystems': [], 'launch': {'view': 'canvas'}, 'boards': boards, 'order': order, 'notes': notes, 'noteOrder': norder, 'pages': []}
    p = os.path.join(core.ROOT, 'out_canvas', 'project', 'canvas.json')
    json.dump(c, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(boards), 'boards,', len(notes), 'notes ->', p)

build()
