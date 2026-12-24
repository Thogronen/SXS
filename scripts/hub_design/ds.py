"""Design system boards. Everything here is drawn with kit.py / kit.js, the same files the pages use, so the boards cannot drift from the pages."""
import kit
from core import esc
from p_one import css, trim

F1, F2 = kit.F1, kit.F2
ST = """
.R.ds{background:var(--page)}.dw{padding:36px 40px}.ds h1{margin:0;font:900 30px/38px F1}.ds h2{margin:0 0 4px;font:700 18px/26px F1}.ds p{margin:0;font:500 15px/21px F2;color:var(--muted)}.dp{background:var(--panel);border-radius:14px;padding:22px 24px 24px}.dg{display:grid;gap:20px;margin-top:20px}
.sws{display:grid;grid-template-columns:repeat(6,1fr);gap:14px;margin-top:12px}.sws div{font:600 14px/18px F2}.sws small{display:block;font:500 13px/17px F2;color:var(--muted)}.sws i{display:block;height:52px;border-radius:9px;margin-bottom:7px;box-shadow:inset 0 0 0 1px var(--line)}
.ty{display:grid;grid-template-columns:150px 1fr;align-items:baseline;gap:0 16px;border-top:1px solid var(--line);padding:9px 0}.ty:first-of-type{border:0}.ty span{font:500 14px/18px F2;color:var(--muted)}
.tl5{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin-top:12px}.tl5>div{display:flex;align-items:center;gap:9px;font:500 13.5px/16px F2}.tl5 span{color:var(--muted)}.tl5 .tt{flex:none}
.ic{display:grid;gap:12px 6px;margin-top:12px;grid-template-columns:repeat(7,1fr);text-align:center;font:500 13.5px/17px F2;color:var(--muted)}.ic .im{display:block;width:40px;height:40px;margin:0 auto 6px}.ic.s .im{width:30px;height:30px}
.ru{display:grid;grid-template-columns:1fr 1fr;gap:12px 34px;margin-top:10px}.ru b{display:block;font:700 15px/21px F2;color:var(--ink)}
.kinds{display:grid;grid-template-columns:repeat(5,1fr);gap:18px;margin-top:14px}.an{display:grid;grid-template-columns:200px 1fr;gap:26px;margin-top:12px}.an ol{margin:0;padding:0;list-style:none}.an li{display:grid;grid-template-columns:26px 1fr;font:500 15px/20px F2;color:var(--muted);padding:6px 0}.an li b{color:var(--ink);font:700 15px/20px F1}.an li strong{color:var(--ink);font-weight:700}
.bt{display:flex;gap:12px;align-items:center;background:var(--bar);border-radius:10px;padding:0 20px;margin-top:12px;height:54px}.bt .tb{font:800 16px/54px F1;color:#c4c4bf}.bt .tb.on{color:#e4e793}.bt .tbtn{margin-left:0}
""".replace('F1', F1).replace('F2', F2)

def head(): return css() + f'<style>{kit.CSS}{ST}{kit.images()}{kit.more_images()}</style>'

def pet_images():
    from p_tree import PETS, pic
    return '<style>' + ''.join(f'.ex_{n}{{background-image:url({pic(n)})}}' for n in ('Kels', 'Nyxarchon')) + '</style>'

def foundations(theme):
    dk = theme == 'dk'
    sw = lambda c, n, s: f'<div><i style="background:{c}"></i>{n}<small>{s}</small></div>'
    base = ''.join([sw('var(--page)', 'Page', 'behind everything'), sw('var(--panel)', 'Panel', 'the window'), sw('var(--kcard)', 'Card', 'what you own'), sw('var(--no)', 'Quiet', 'what you don’t own'), sw('#2a2a2a' if not dk else '#2c312d', 'Dark', 'bars and your choice'), sw('#e4e793', 'Lime', 'text on dark, and Done')])
    rar = ''.join(f'<div><i class="g{k}"></i>{n}<small>{s}</small></div>' for k, (n, s) in enumerate([('Rare', '#4f7fc4'), ('Epic', '#8a5fc0'), ('Legendary', '#d07a2c'), ('Mythic', '#c9a227'), ('Divine', '#c4473c'), ('Chroma', 'all of them')]))
    ty = ''.join(f'<div class="ty"><span>{n}</span><span style="font:{f};color:var(--ink)">{t}</span></div>' for n, f, t in [
        ('Name of a page', f'900 26px/32px {F1}', 'Kels'), ('Heading', f'800 17px/24px {F1}', 'Where to get it'), ('Name on a card', f'700 15px/20px {F1}', 'Nyxarchon'),
        ('Reading text', f'600 15px/21px {F2}', 'It adds a strong Water hit once a turn.'), ('Buttons', f'600 14.5px/20px {F2}', 'As I have them'), ('Small text', f'500 13.5px/17px {F2}', 'Water hit, one target')])
    tiers = '<div class="tl5">' + ''.join(f'<div class="lt{t}"><b class="tt tv{t}">{t}</b><span>{w}</span></div>' for t, w in (('SS', 'far ahead'), ('S', 'very good'), ('A', 'good'), ('B', 'fine for now'), ('C', 'only its stats'))) + '</div>'
    ic = lambda l, c='': f'<div class="ic {c}">' + ''.join(f'<div><i class="im {k}"></i>{n}</div>' for k, n in l) + '</div>'
    from core import ISLANDS
    icons = ic([(f'ki{i}', ISLANDS[i]) for i in range(1, 8)]) + ic([('kc0', 'Sorcerer'), ('kc1', 'Sage'), ('kc2', 'Knight'), ('kc3', 'Duelist')], 's') + ic([('i1540', 'Wool'), ('i1550', 'Eggs'), ('i1530', 'Essence'), ('i107', 'Bond Trinket'), ('i25', 'Summon Crystal'), ('i7', 'Arena Token')], 's')
    rules = [('Your choice is always a dark tile with lime text', 'Island, class, fight, and your class on a card.'), ('Lime only sits on dark', 'The one exception is the Done button.'), ('Rarity colours show what you own', 'Never how good something is. Tiers have their own five colours.'),
             ('Ratings and what you own stay apart', 'What you own is on the picture. Ratings are below it.'), ('Icons come from the game', 'Class, island, food and money, always with a name nearby.'), ('Say it like a person would', 'Short sentences. A number only when it helps you choose. Mark what is assumed.'), ('Arrows show what changes', 'Green is up, red is down, always next to the thing it is about.'), ('Looking changes nothing', 'A preview says so. Only its button changes what you own.')]
    ru = '<div class="ru">' + ''.join(f'<p><b>{a}</b>{b}</p>' for a, b in rules) + '</div>'
    return head() + (f'<div class="R ds {theme or "lt"}" style="width:1440px;height:900px"><div class="dw"><h1>Design system: the basics</h1><div class="dg" style="grid-template-columns:1fr 1fr">'
        f'<div><div class="dp"><h2>Colours</h2><div class="sws">{base}</div></div><div class="dp" style="margin-top:20px"><h2>Rarity</h2><p>The background of a picture once you own it.</p><div class="sws">{rar}</div></div><div class="dp" style="margin-top:20px"><h2>Rules</h2>{ru}</div></div>'
        f'<div><div class="dp"><h2>Text</h2>{ty}</div><div class="dp" style="margin-top:20px"><h2>Tiers</h2><p>The same five colours on every page. A small dark badge with the letter in colour, next to the name or in the corner of a picture.</p>{tiers}</div><div class="dp" style="margin-top:20px"><h2>Icons</h2>{icons}</div></div></div></div></div>')

def components(theme):
    an = [('1', 'Rating', 'for the class you picked, with its icon'), ('2', 'Picture', 'takes the colour of the rank you own'), ('3', 'What you have', 'rank, stars or pieces. Opens while editing'), ('4', 'Name', 'with a small icon for what it eats, if it eats'),
          ('5', 'What it does', 'two short lines, no figures you can’t place'), ('6', 'Every class', 'yours is the dark tile'), ('7', 'Where to get it', 'icon first, then a word or a price')]
    ol = '<ol>' + ''.join(f'<li><b>{a}</b><span><strong>{b}</strong>: {c}</span></li>' for a, b, c in an) + '</ol>'
    body = (f'<div class="R ds {theme or "lt"}" style="width:1440px;height:1210px"><div class="dw"><h1>Design system: the parts</h1>'
        f'<div class="dg" style="grid-template-columns:900px 1fr"><div class="dp" style="padding:0;overflow:hidden"><div class="flt" style="border:0">{kit.TOP}{kit.LOW}</div></div>'
        '<div class="dp"><h2>Filters</h2><p>Same order on every page: island, class, fight, how it is rated. Your island and class are remembered everywhere.</p><h2 style="margin-top:12px">Buttons</h2><div class="bt" style="padding:0 16px"><span class="tb on">Pets</span><span class="tb">Upgrades</span><button class="tbtn" style="margin-left:auto">Edit</button><button class="tbtn dn">Done</button></div></div></div>'
        f'<div class="dg" style="grid-template-columns:470px 1fr"><div class="dp"><h2>One card for every list</h2><div class="an"><div>{kit.card("one")}</div>{ol}</div></div>'
        f'<div class="dp"><h2>While editing</h2><p>The bar on the picture opens and the two lines make room, so nothing moves. Try it.</p><div class="kinds" style="grid-template-columns:repeat(4,1fr)"><sc-for list="{{{{open}}}}" as="c">{kit.card("c")}</sc-for></div></div></div>'
        f'<div class="dp" style="margin-top:20px"><h2>Pets, relics, skills and gear</h2><div class="kinds"><sc-for list="{{{{shut}}}}" as="c">{kit.card("c")}</sc-for></div></div></div></div>')
    js = kit.JS() + """
class Component extends DCLogic {
  constructor(props) { super(props); this.state = { isl: 1, cls: 2, f: 3, view: 1, kels: 4, nyx: null, relic: 1, skill: 3, gear: [0, 2] }; }
  renderVals() {
    const s = this.state, set = (k, v) => () => this.setState({ [k]: v }), on = (a, b) => a === b ? 'on' : '';
    const flip = k => this.setState({ gear: s.gear.includes(k) ? s.gear.filter(x => x !== k) : s.gear.concat(k) });
    const base = { cls: s.cls }, C = [
      { n: 'Kels', im: 'ex_Kels', food: 'i1540', l1: 'Water hit, one target', l2: 'Removes 1 buff', kind: 'rank', c0: 1, own: s.kels, rates: [['A', 'S', 'S', 'S'], ['S', 'S', 'S', 'S'], ['S', 'SS', 'S', 'SS'], ['S', 'SS', 'SS', 'SS'], ['S', 'SS', 'SS', 'SS']][s.kels == null ? 0 : s.kels - 1], where: [['i7', 'Arena Shop'], ['i25', '18']], pick: v => this.setState({ kels: v }), remove: set('kels', null) },
      { n: 'Nyxarchon', im: 'ex_Nyxarchon', food: 'i1540', l1: 'Dark hit, wide area', l2: 'Cuts DEF by 10%', kind: 'rank', c0: 2, own: s.nyx, rates: ['S', 'S', 'S', 'S'], where: [['i25', '60, Summon Shop']], pick: v => this.setState({ nyx: v }), remove: set('nyx', null) },
      { n: 'Truestrike Arrow', im: 'ex_relic', l1: 'ATK', l2: 'Wind DMG', kind: 'stars', q: 2, own: s.relic, rates: [['S', 'A', 'A', 'S'], ['S', 'S', 'S', 'S'], ['S', 'S', 'S', 'SS'], ['SS', 'S', 'S', 'SS'], ['SS', 'SS', 'SS', 'SS'], ['SS', 'SS', 'SS', 'SS'], ['SSS', 'SSS', 'SSS', 'SSS']][s.relic || 0], where: [['', 'Aeonic Gacha']], pick: v => this.setState({ relic: v }), remove: set('relic', null) },
      { n: 'Heavy Impact', im: 'ex_skill', l1: 'Physical hit', l2: '2 turn cooldown', kind: 'rank', c0: 2, own: s.skill, rates: ['–', '–', 'S', 'S'], where: [['i2', '1,350']], pick: v => this.setState({ skill: v }), remove: set('skill', null) },
      { n: 'Barrier gear set', im: 'ge3', l1: '2 pieces: base HP, SPD +20%', l2: '4 pieces: Wind Shield', kind: 'gear', q: 2, own: s.gear, rates: null, where: [['', 'Expert gear']], pick: flip }].map(o => ({ ...base, ...o }));
    const cls = ['Sorcerer', 'Sage', 'Knight', 'Duelist'], isl = [['Cinder Ridge', 70], ['Aqualis', 100], ['Loong Haven', 130], ['Aethyris', 160], ['Harpadia', 190], ['Ignis', 220], ['Aeperis', 250]];
    return { islands: isl.map((x, k) => ({ n: x[0], max: 'max ' + x[1], im: 'ki' + (k + 1), cls: on(s.isl, k + 1), go: set('isl', k + 1) })), classes: cls.map((n, c) => ({ n, im: 'kc' + c, cls: on(s.cls, c), go: set('cls', c) })),
      fights: ['Bosses', 'Packs', 'Events', 'Arena'].map((n, f) => ({ n, cls: on(s.f, f), go: set('f', f) })), views: ['As they come', 'As I have them', 'Fully upgraded'].map((n, v) => ({ n, cls: on(s.view, v), go: set('view', v) })),
      one: kitCard(C[0]), shut: C.map(o => kitCard(o)), open: [C[0], C[2], C[3], C[4]].map(o => kitCard({ ...o, edit: true })) };
  }
}"""
    return head() + pet_images() + body + '<!--SCRIPT-->' + js
