from core import *
import p_mapphone, p_threephone, p_calphone, p_eventphone, p_eventpages, p_gachaphone, p_classes, p_relics, p_pets, p_gear, p_skills, p_wish, p_profile

L, D = '', 'dk'

def note_card(title, text, style=''):
    return f'<div class="card" style="padding:10px 12px;{style}"><b style="font:800 13.5px \'M PLUS Rounded 1c\'">{title}</b><div class="sm mut" style="margin-top:3px">{text}</div></div>'

def shell_desktop(theme):
    isl_menu = ''
    for k, n in enumerate(ISLANDS):
        state = 'Current' if k == 2 else ('Done' if k < 2 else 'Later')
        on = 'background:var(--sel);box-shadow:inset 0 0 0 2px var(--selRing);' if k == 2 else ''
        isl_menu += (f'<button style="display:flex;align-items:center;gap:10px;padding:7px 10px;border-radius:10px;text-align:left;{on}">'
                     f'<span class="t tB" style="min-width:24px;height:24px;font-size:12px;border-radius:7px;background:var(--bar);color:var(--lime1)">{k + 1}</span>'
                     f'<b style="font:800 14px \'M PLUS Rounded 1c\';flex:1">{n}</b><span class="xs">{state}</span></button>')
    isl_pop = (f'<div style="position:absolute;left:24px;top:110px;width:250px;background:var(--raised);border-radius:14px;padding:8px;box-shadow:0 14px 34px #0005;border:1px solid var(--hair);z-index:5;display:flex;flex-direction:column;gap:2px">'
               f'<span class="lab" style="padding:4px 10px">Island · sets level range and pools</span>{isl_menu}</div>')
    kits = [('Fire', 'Fireball, Blazing Fire Ring', True), ('Light', 'Lightning Chain, Light of Dawn', False), ('No kit yet', 'before promotion', False)]
    kit_rows = ''.join(f'<button style="display:flex;flex-direction:column;align-items:flex-start;padding:7px 10px;border-radius:10px;text-align:left;{"background:var(--sel);box-shadow:inset 0 0 0 2px var(--selRing);" if on else ""}">'
                       f'<b style="font:800 14px \'M PLUS Rounded 1c\'">{n}</b><span class="xs">{d}</span></button>' for n, d, on in kits)
    kit_pop = (f'<div style="position:absolute;left:640px;top:110px;width:230px;background:var(--raised);border-radius:14px;padding:8px;box-shadow:0 14px 34px #0005;border:1px solid var(--hair);z-index:5;display:flex;flex-direction:column;gap:2px">'
               f'<span class="lab" style="padding:4px 10px">Sorcerer kit (promoted variant)</span>{kit_rows}</div>')
    notes = ''.join([
        note_card('Top bar', 'Seven pages, the active one as a lime pill. Theme switch and the profile chip sit on the right; the chip opens Profile.'),
        note_card('Shared selectors', 'Island, Class (+ kit) and Mode are one shared state. Switching pages keeps them. Stored as class + optional kit.'),
        note_card('Pages hide what they do not use', 'Wishes & Gachas hides Mode and Class; Profile hides all three. Map & Dishes keeps only Island.'),
        note_card('Footer', 'One line: planning tool, the assumed marker key, data version. No verified or measured badges anywhere.'),
    ])
    sample = ''.join(f'<div class="card" style="height:{h}px;display:flex;align-items:center;justify-content:center"><span class="xs">{t}</span></div>' for t, h in [('Page content (panels)', 220), ('Page content', 170)])
    main = (f'<div class="ph1" style="margin-left:300px"><h1>Page title</h1><div class="tabs"><button class="on">Sub-view one</button><button>Sub-view two</button></div><span class="sub">Each page: title, then sub-view tabs</span></div>'
            f'<div class="row" style="margin-left:300px;flex:1"><div class="col" style="flex:1">{sample}</div><div class="col" style="flex:0 0 380px">{notes}</div></div>')
    return shell('Classes', theme, main + isl_pop + kit_pop, note='Shell')

def shell_mobile(theme):
    nav = ''.join(f'<a href="#" style="padding:7px 12px;border-radius:999px;font:700 13px \'M PLUS Rounded 1c\';white-space:nowrap;{"background:linear-gradient(var(--lime1),var(--lime2));color:#262626" if n == "Relics" else "color:var(--barInk);opacity:.85"}">{esc(n)}</a>' for n in NAV)
    ctx = ''.join(f'<button class="chip" style="height:34px;flex:1;justify-content:center">{a}<span class="mut">▾</span></button>' for a in [
        f'<span class="lab">Isl</span>Aqualis', f'{class_disc("Shushi", 22, "Sorcerer")}Fire', 'Bosses'])
    rows = ''
    for t, items in [('S', [('relics/61405', 'Gold', 'Everburn Throne', 'Fire'), ('relics/61201', 'Gold', 'Wind Pouch', 'Wind'), ('relics/61004', 'Gold', 'Yata Luminary Mirror', 'Light'), ('relics/61001', 'Gold', 'Prime Dynamo', 'Light')]),
                     ('A', [('relics/61101', 'Gold', "Soulkeeper's Armor", 'Dark'), ('relics/61401', 'Gold', 'Sunblade', 'Fire'), ('relics/61501', 'Orange', 'Crown of Unbinding', 'Light'), ('relics/61901', 'Orange', 'Crimson Agate', 'Fire')])]:
        rows += f'<div class="card" style="display:flex;align-items:center;gap:8px;padding:8px">{tier(t, 34)}' + ''.join(frame(k, qq, a, 54, el=e) for k, qq, a, e in items) + '</div>'
    sheet = (f'<div style="position:absolute;left:0;right:0;bottom:0;background:var(--raised);border-radius:18px 18px 0 0;padding:10px 14px 18px;box-shadow:0 -10px 30px #0005;border-top:1px solid var(--hair);display:flex;flex-direction:column;gap:6px">'
             f'<div style="width:40px;height:4px;border-radius:9px;background:var(--line);align-self:center"></div><span class="lab">Island</span>'
             + ''.join(f'<button style="display:flex;justify-content:space-between;padding:9px 10px;border-radius:10px;{"background:var(--sel);box-shadow:inset 0 0 0 2px var(--selRing)" if k == 2 else ""}"><b style="font:800 14px \'M PLUS Rounded 1c\'">{k + 1} · {n}</b><span class="xs">{"Current" if k == 2 else ("Done" if k < 2 else "")}</span></button>' for k, n in enumerate(ISLANDS[:5]))
             + '</div>')
    return (f'<div class="R {theme}" style="width:390px;height:844px">'
            f'<header class="top" style="height:52px;padding:0 10px 0 14px;gap:8px"><div class="brand" style="flex:1"><i></i>SxS Hub</div>'
            f'<span class="ts"><span class="sw" style="width:40px"><span class="kn"></span></span></span>{class_disc("Shushi", 34, "Profile")}</header>'
            f'<nav style="background:var(--bar);display:flex;gap:2px;padding:0 8px 8px;overflow:hidden" aria-label="Pages">{nav}</nav>'
            f'<div style="display:flex;gap:6px;padding:10px 12px;border-bottom:1px solid var(--line)">{ctx}</div>'
            f'<div style="padding:12px;display:flex;flex-direction:column;gap:10px"><div style="display:flex;align-items:center;justify-content:space-between"><h1 style="margin:0;font:900 22px \'M PLUS Rounded 1c\'">Relics</h1>'
            f'<div class="tabs"><button class="on">Tiers</button><button>Sets</button></div></div>{rows}'
            f'<div class="xs">Under 640 px: nav scrolls sideways, selectors become three chips that open bottom sheets.</div></div>{sheet}</div>')

import p_today, p_phonehome, p_class, p_spell, p_tierlist, p_pray, p_people, p_relics3, p_cabinet, p_cards, p_shelf, p_case, p_vault, p_onebar, p_pets3, p_meadow, p_petcase, p_map, p_wardrobe, p_life, p_growth, p_home, p_phone, p_one, p_airship, p_setup, p_event, p_shrine, p_book, p_forge, p_chest, p_market, p_wiki
ROWS = p_phonehome.BOARDS + p_today.BOARDS + [("Map on the phone", p_mapphone.BOARDS), ("You, Companions and Prayer on the phone", p_threephone.BOARDS), ("Calendar on the phone", p_calphone.BOARDS), ("Event page on the phone", p_eventphone.BOARDS), ("Event pages from the tables, phone", p_eventpages.PHONE), ("Event pages from the tables", p_eventpages.DESK), ("Relic gacha on the phone", p_gachaphone.BOARDS), ("Storage chest", p_chest.BOARDS), ("Market", p_market.BOARDS), ("Wiki", p_wiki.BOARDS)] + p_setup.ROWS + p_event.ROWS + p_airship.ROWS + p_phone.ROWS + p_classes.ROWS + [('Relics', p_onebar.BOARDS)] + p_relics.ROWS + p_pets3.ROWS + [('Pets meadow', p_meadow.BOARDS), ('Pets case', p_petcase.BOARDS), ('Map', p_map.BOARDS), ("Wardrobe", p_wardrobe.BOARDS), ("You", p_life.BOARDS), ("Growth", p_growth.BOARDS), ("Skills shrine", p_shrine.BOARDS + p_book.BOARDS), ("Classes page", p_class.BOARDS + p_pray.BOARDS + p_spell.BOARDS + p_tierlist.BOARDS), ("Companions", p_people.BOARDS), ("Armory", p_forge.BOARDS)] + p_gear.ROWS + p_skills.ROWS + p_wish.ROWS + p_profile.ROWS
