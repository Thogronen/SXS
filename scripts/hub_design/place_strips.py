"""Little pictures of the places in the day list on the phone home (p_phonehome.py): one tall sheet, a 748 x 80 strip per place.
Everything is the game's own art: the home panorama and data/icons/scenes (extract_wiki_art.py); the Trading House from the same script with UI/Trade/TradingPost/BgTrade_1."""
import os, sys
from PIL import Image
from p_one import EXTRA, LAYOUT, SPRITES, HS
HERE = os.path.dirname(os.path.abspath(__file__)); SC = os.path.join(HERE, '..', '..', 'data', 'icons', 'scenes'); W, H = 748, 80
home, scn, spr = (lambda p: ('home', p)), (lambda n: os.path.join(SC, n + '.png')), (lambda n: os.path.join(SPRITES, n))
# place: picture, middle across, middle down, how much of its width
WANT = {'bed': (home('BedFull'), .5, .5, 1500), 'trade': (scn('BgTrade_1'), .5, .5, .8), 'booth': (home('VendingMachine'), .5, .5, 1100), 'guild': (scn('ImgBg_Guildwindow'), .4, .2, .9), 'aqualis': (spr('relic_place2.jpg'), .6, .55, .8),
        'dungeon': (scn('DetailBg_Map_14_1'), .5, .44, 1), 'realms': (scn('ImgInletBg2_Bg'), .5, .5, .62), 'loong': (spr('relic_place3.jpg'), .55, .55, .8), 'wheel': (scn('BgLight'), .5, .3, 1), 'gacha': (home('GachaChest'), .5, .5, 1100),
        'pray': (home('StatueOfGod'), .5, .5, 1300), 'pray2': (scn('BG_GoddessSeniorl'), .5, .7, .8), 'skills': (spr('wd_bg_hall.jpg'), .5, .5, .9), 'friend': (scn('BG_NPCFavor_Mountain'), .5, .42, .9), 'cook': (scn('BgCooking'), .5, .42, .8)}
ORDER = list(WANT)


def build():
    p = Image.open(os.path.join(HS, 'panorama.png')).convert('RGBA'); pan = Image.new('RGB', p.size, '#7fb4dc'); pan.paste(p, (0, 0), p); out = Image.new('RGB', (W, H * len(WANT)))
    for i, (k, (src, cx, cy, w)) in enumerate(WANT.items()):
        if src[0] == 'home': x0, y0, x1, y1 = EXTRA[src[1]] if src[1] in EXTRA else LAYOUT['pieces'][src[1]]['box']; im, mx, my, cw = pan, (x0 + x1) / 2 - .13 * w, (y0 + y1) / 2, w      # the thing itself right of the middle: the title stands on the left
        else: a = Image.open(src).convert('RGBA'); im = Image.new('RGB', a.size, '#8d8478'); im.paste(a, (0, 0), a); mx, my, cw = cx * im.width, cy * im.height, w * im.width
        ch = cw * H / W; x = max(0, min(im.width - cw, mx - cw / 2)); y = max(0, min(im.height - ch, my - ch / 2)); out.paste(im.crop((round(x), round(y), round(x + cw), round(y + ch))).resize((W, H), Image.LANCZOS), (0, i * H))
    a = Image.open(spr('npc_f8423.webp')).convert('RGBA').crop((90, 40, 480, 330)); a = a.resize((250, 186), Image.LANCZOS).crop((0, 50, 250, 130)); m = a.getchannel('A'); m = Image.composite(m, Image.new('L', m.size), Image.linear_gradient('L').rotate(-90).resize(m.size).point(lambda v: max(0, min(255, (255 - v) * 4)))); a.putalpha(m); out.paste(a, (370, ORDER.index('friend') * H), a)      # Naira, who gets the gift
    out.save(os.path.join(SPRITES, 'home_places.webp'), quality=82, method=6); return out


if __name__ == '__main__': print(build().size, os.path.getsize(os.path.join(SPRITES, 'home_places.webp')))
