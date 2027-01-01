"""The wiki's look on a wide screen: each page stands in one of the game's painted scenes, the front has one piece per page, the topic tabs sit in the top bar."""
import os
from PIL import Image, ImageEnhance, ImageFilter
import p_one as ONE
HERE = os.path.dirname(os.path.abspath(__file__)); SC = os.path.join(HERE, '..', '..', 'data', 'icons', 'scenes'); GR = os.path.join(HERE, 'out', 'ground')
MAPS = [11, 12, 13, 14, 17, 19, 21, 23]; TOP = ['relics', 'gear', 'gems', 'skills', 'pets', 'dishes', 'items']; ELS = ['Fire', 'Water', 'Wind', 'Light', 'Dark', 'Physical']
TINT = ['#8fcfae', '#e6ae73', '#ab9ee2', '#e2b65c', '#7fcbd6', '#ef9a8c', '#92b2ee', '#d7a6dc']
SOFT = dict(zip(MAPS, ['Forest', 'Mountain', 'Sea', 'Dragon', 'Yu', 'YouXi', 'BingHuo', 'BaoShi']))      # the companions' own landscapes, one per island
s = lambda n: os.path.join(SC, n + '.png')


def cut(name, src, size, y=.5, q=82):
    """-> url: the picture filled to size, y says which height of it to keep."""
    f = f'wart_{name}.webp'; o = os.path.join(ONE.SPRITES, f)
    if not os.path.exists(o):
        a = src() if callable(src) else Image.open(src); a = a.convert('RGBA'); bg = Image.new('RGBA', a.size, '#fbfbf9'); bg.alpha_composite(a); a = bg.convert('RGB'); w, h = size
        z = max(w / a.width, h / a.height); a = a.resize((round(a.width * z), round(a.height * z)), Image.LANCZOS); t = round((a.height - h) * y); l = (a.width - w) // 2; a.crop((l, t, l + w, t + h)).save(o, quality=q, method=5)
    return ONE.url(f)


def soft(m, n=None): return ImageEnhance.Contrast(ImageEnhance.Color(Image.open(s('BG_NPCFavor_' + (n or SOFT[m]))).convert('RGB')).enhance(1.45)).enhance(1.18)


def goddess():
    a = Image.open(s('BG_GoddessSeniorl')).convert('RGBA').resize((1440, 1905), Image.LANCZOS).crop((0, 300, 1440, 1200)); c = Image.open(s('ImgGoddess_Senior')).convert('RGBA'); a.alpha_composite(c, (560, 20)); return a


def crystals():
    a = Image.open(s('BgGameS6')).convert('RGBA').crop((0, 300, 1016, 1344)).resize((1440, 1480), Image.LANCZOS)
    for n, x, y, z in (('ImgGameS6_Ornament1', 960, 250, .85), ('ImgGameS6_Ornament2', 40, 380, .8)):
        c = Image.open(s(n)).convert('RGBA'); c = c.resize((round(c.width * z), round(c.height * z)), Image.LANCZOS); a.alpha_composite(c, (x, y))
    return a


def room(t):      # (picture, height of it to keep)
    sp = lambda n: os.path.join(ONE.SPRITES, n)
    return dict(relics=(lambda: soft(0, 'Special'), .3), gear=(sp('forge_room.webp'), .4), gems=(crystals, .45), skills=(goddess, 0), pets=(s('ImgBg_PetsDrawCards'), .45), dishes=(sp('kitchen.webp'), .2), items=(s('GoldmineBg_2'), .2))[t]


# one strong piece per page, each from something the wiki lists (the statue, the crystals and the wardrobe of the game itself)
PIECE = dict(monsters='monsters:Gem Mimic', relics='relics:Everburn Throne', gear='gear:Crystalweave Armor', gems='ImgGameS6_Ornament1', skills='ImgGoddess_Senior', pets='pets:Aegiswing', dishes='dishes:Royal Meat Pizza', items='items:Summon Crystal')


def piece(t, src):
    """-> url of the piece on its own, see-through, cut to its outline."""
    f = f'wart_piece_{t}.webp'; o = os.path.join(ONE.SPRITES, f)
    if not os.path.exists(o):
        a = Image.open(src or s(PIECE[t])).convert('RGBA'); a = a.crop(a.getchannel('A').point(lambda v: 255 if v > 30 else 0).getbbox()); z = min(1.6, 460 / max(a.size)); a.resize((round(a.width * z), round(a.height * z)), Image.LANCZOS).save(o, quality=86, method=5)
    return ONE.url(f)


def css(art, dark):
    """The rules of the look; art gives the picture file of a piece."""
    page = (1440, 900); out = []; put = lambda sel, u: out.append(f'{sel}{{--art:url({u})}}')
    for i, m in enumerate(MAPS):
        u = cut(f'page{m}', os.path.join(GR, f'NpcAdventureMap_{m}_{dict(zip(MAPS, (2, 3, 2, 1, 2))).get(m)}.png') if m < 19 else lambda m=m: soft(m), page, .12 if m < 19 else .5)
        sel = f'.wk[data-t=isles][data-i="{i}"],.wk[data-t=monsters][data-i="{i}"],.cd[data-t=isles][data-i="{i}"],.cd[data-t=monsters][data-i="{i}"]'
        put(f'{sel},.cd[data-t=relics][data-i="{i}"]', u); out.append(f'{sel}{{--tc:{TINT[i]}}}')
    for t in TOP:
        f, p = room(t); put(f'.wk[data-t={t}],.cd[data-t={t}]', cut('full_' + t, f, page, p))
    for e in ELS: put(f'.cd.cd[data-t][data-el={e}]', cut('el_' + e, s('Bg' + {'Physical': 'Nor'}.get(e, e)), (840, 360), .5))
    put('.wk.front,.wk[data-t=news]', cut('front', os.path.join(GR, 'NpcAdventureMap_17_1.png'), page, .55))
    out += [f'.wpc-{t}{{background-image:url({piece(t, art(PIECE[t]))})}}' for t in PIECE]
    return ''.join(out) + PAGE + FRONT + BAR


PAGE = """
.wk .hero{padding:0}.hero .isle{display:none}.wk .hero .wq{display:flex;width:auto;padding:16px 28px 0}
.wk::before{content:"";position:absolute;inset:0;background:var(--art) center/cover}.dk.wk::before{background-color:#5a6592;background-blend-mode:multiply}
.wk .sbar .tb{padding:0 14px 0 0}.wk .sbar .tabs{position:static;flex:1;min-width:0;height:44px;gap:2px;background:none;box-shadow:none;border:0;padding:0;margin:0;border-radius:0}.wk .tabs button{flex:1 1 auto;gap:5px;padding:0 6px;font-size:15px;color:#e8e8e2;border:0;border-radius:11px;height:38px;margin-top:3px}.wk .tabs .im{width:26px;height:26px}.wk .tabs button:hover{background:#ffffff22}.wk .tabs button.on{background:#e4e793;color:#262626}
.wk .sht{top:182px;border-radius:16px 16px 0 0;box-shadow:0 6px 24px #0005}.wk .whd{background:var(--w);padding-top:4px;border-bottom:1px solid var(--line)}.wk .cd{top:90px;box-shadow:0 6px 24px #0005}
.wtop{position:absolute;left:40px;width:930px;top:86px;height:88px;display:flex;align-items:center;padding:0 8px;box-sizing:border-box}.wtop h1{font-size:44px!important;line-height:48px!important;color:#fff;text-shadow:0 2px 10px #000b,0 0 2px #000}.wtop p{color:#fff!important;text-shadow:0 1px 5px #000,0 0 2px #000}
.wk .ch{background:linear-gradient(90deg,#0009,#0004),var(--art) center/cover;padding:30px 20px 18px}.ch .ct h2,.ch .ct p{color:#fff;text-shadow:0 1px 4px #000c}
"""
FRONT = """
.wpc{display:block;background-repeat:no-repeat;background-position:center bottom;background-size:contain}
.wisl{display:flex;justify-content:center;gap:6px}.wisl button{display:flex;align-items:center;gap:8px;height:48px;padding:0 13px 0 6px;border-radius:24px;font:700 15.5px/20px F2;color:#f2f2ec;white-space:nowrap}.wisl .im{width:36px;height:36px;flex:none}.wisl button:hover{background:#ffffff26}
.wk.front::before{filter:blur(16px) brightness(.9);inset:-30px}.wk.front{overflow:hidden}.wk.front .fr{left:40px;right:40px;top:0;bottom:0}
.f2{display:grid;grid-template-columns:repeat(4,1fr);gap:86px 22px;padding-top:162px}.f2 button{position:relative;height:240px;border-radius:22px;background:linear-gradient(160deg,color-mix(in srgb,var(--tc) 34%,var(--w)),var(--w) 78%);box-shadow:0 6px 20px #0004}.f2 .wpc{position:absolute;left:24px;right:24px;bottom:62px;height:228px;filter:drop-shadow(0 6px 6px #0004);transition:transform .16s}.f2 button:hover .wpc{transform:translateY(-6px)}.f2 button:hover{box-shadow:0 0 0 3px var(--tc),0 6px 20px #0004}.f2 b{position:absolute;left:0;right:0;bottom:15px;text-align:center;font:800 24px/32px F1;color:var(--ink)}
.wisl{position:absolute;left:0;right:0;bottom:24px;justify-content:space-between;background:#2a2a2ae6;border-radius:22px;padding:8px 12px}.wisl button{height:64px;padding:0 10px 0 6px;border-radius:16px;font-size:16px}.wisl .im{width:48px;height:48px}
"""
BAR = """
.wk .sbar .fnd{width:380px}.wk:not(.front) .sbar .fnd{width:230px;margin-left:12px}.wk.front .sbar .fnd{visibility:visible}.wk .sbar .any{flex:none;height:40px;margin-left:10px;padding:0 18px;border-radius:11px;background:#e4e793;color:#262626;font:800 15px/40px F1}.wk .sbar .any:hover{background:#f1f3b4}
"""
